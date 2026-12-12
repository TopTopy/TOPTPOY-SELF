# -*- coding: utf-8 -*-
"""node — سرویس Node برای MeowAce (الهام‌گرفته از TOPTPOY).

اجرا:
  NODE_ID=1 python node.py
  یا:  python node1.py   (اگر لینک/کپی بسازی)

هر Node فقط کاربران تخصیص‌یافته به خودش را اجرا می‌کند.
در این نسخهٔ سازگار با MeowAce، سلف‌ها داخل همان پروسهٔ Node با asyncio اجرا می‌شوند
(ظرفیت NODE_CAPACITY). برای ایزولهٔ کامل پروسه‌ای می‌توان بعداً subprocess اضافه کرد.

متغیرهای محیطی مهم:
  NODE_ID          شناسه این Node (پیش‌فرض ۱)
  NODE_CAPACITY    حداکثر کاربر همزمان (پیش‌فرض ۱۵)
  DATA_DIR         مسیر داده (پیش‌فرض data)
  CLUSTER_DB       مسیر فایل SQLite (اختیاری)
"""
from __future__ import annotations

import asyncio
import logging
import os
import signal
import socket
import sys
import time
from pathlib import Path

# اطمینان از مسیر پروژه
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s node: %(message)s",
)
log = logging.getLogger("meowace.node")

NODE_ID = int(os.getenv("NODE_ID", "1"))
CAPACITY = int(os.getenv("NODE_CAPACITY", "15"))
STABLE_AFTER = 600
MAX_RESTARTS = 5
HB_INTERVAL = 20


class NodeRunner:
    def __init__(self, node_id: int, capacity: int):
        self.id = int(node_id)
        self.cap = int(capacity)
        import cluster
        self.cluster = cluster
        self.db = cluster.database()
        self.clients = {}          # uid -> TelegramClient
        self.restarts = {}         # uid -> (count, window_start)
        self.base = Path(os.getenv("DATA_DIR", "data")) / "nodes" / str(self.id)
        self.base.mkdir(parents=True, exist_ok=True)
        self._stop = False

    def _should_run(self, uid, rec, now) -> bool:
        st = self.cluster.user_state(rec, now)
        if st not in ("active", "paused"):
            return False
        if rec.get("node") is not None and int(rec["node"]) != self.id:
            return False
        return True

    async def _start_client(self, uid: int, rec: dict):
        """شروع کلاینت کاربر با استفاده از منطق موجود multisession."""
        if uid in self.clients:
            return
        try:
            from multisession import start_user_client, load_bot_config, get_owner_api
            bot_cfg = load_bot_config()
            api_id, api_hash = get_owner_api(bot_cfg)
            if not api_id or not api_hash:
                log.error("owner api_id/api_hash missing — cannot start user %s", uid)
                return
            # پروکسی و تنظیمات از bot_data یا پیش‌فرض
            ok, msg = await start_user_client(uid, api_id, api_hash)
            if ok:
                from multisession import active_user_clients
                client = active_user_clients.get(uid)
                if client:
                    self.clients[uid] = client
                    self.db.put("runtime", str(uid), {
                        "node": self.id,
                        "pid": os.getpid(),
                        "started": time.time(),
                        "status": "running",
                    })
                    log.info("started selfbot for user %s", uid)
            else:
                log.warning("failed to start user %s: %s", uid, msg)
                self.db.put("runtime", str(uid), {
                    "node": self.id,
                    "status": "error",
                    "error": str(msg),
                    "ts": time.time(),
                })
        except Exception as e:
            log.exception("start_client %s: %s", uid, e)
            self.db.put("runtime", str(uid), {
                "node": self.id,
                "status": "error",
                "error": f"{type(e).__name__}: {e}",
                "ts": time.time(),
            })

    async def _stop_client(self, uid: int):
        if uid not in self.clients:
            return
        try:
            from multisession import stop_user_client
            await stop_user_client(uid)
        except Exception as e:
            log.warning("stop_client %s: %s", uid, e)
        self.clients.pop(uid, None)
        self.db.put("runtime", str(uid), {
            "node": self.id,
            "status": "stopped",
            "ts": time.time(),
        })
        log.info("stopped selfbot for user %s", uid)

    async def _reconcile(self):
        """همگام‌سازی وضعیت مطلوب (از DB) با کلاینت‌های در حال اجرا."""
        now = time.time()
        users = self.cluster.all_users()
        desired = set()
        for uid, rec in users.items():
            if self._should_run(uid, rec, now):
                desired.add(int(uid))

        # توقف اضافی‌ها
        for uid in list(self.clients.keys()):
            if uid not in desired:
                await self._stop_client(uid)

        # شروع مورد نیاز (تا ظرفیت)
        running = len(self.clients)
        for uid in desired:
            if uid in self.clients:
                continue
            if running >= self.cap:
                log.warning("node %s at capacity (%s) — skip user %s", self.id, self.cap, uid)
                break
            await self._start_client(uid, users.get(uid, {}))
            running = len(self.clients)

    async def _handle_cmds(self):
        cmds = self.cluster.pop_cmds(self.id)
        for c in cmds:
            uid = int(c.get("uid", 0))
            action = (c.get("action") or "").lower()
            if action == "restart":
                await self._stop_client(uid)
                await asyncio.sleep(1)
                rec = self.cluster.get_user(uid)
                if self._should_run(uid, rec, time.time()):
                    await self._start_client(uid, rec)
            elif action == "stop":
                await self._stop_client(uid)
            elif action == "start":
                rec = self.cluster.get_user(uid)
                if self._should_run(uid, rec, time.time()):
                    await self._start_client(uid, rec)

    async def run(self):
        log.info("Node %s starting (capacity=%s, host=%s)", self.id, self.cap, socket.gethostname())
        self.cluster.heartbeat(self.id, running=0, host=socket.gethostname())

        while not self._stop:
            try:
                await self._reconcile()
                await self._handle_cmds()
                self.cluster.heartbeat(self.id, running=len(self.clients), host=socket.gethostname())
            except Exception as e:
                log.exception("node loop: %s", e)
            await asyncio.sleep(HB_INTERVAL)

        # خاموشی تمیز
        for uid in list(self.clients.keys()):
            await self._stop_client(uid)
        log.info("Node %s stopped", self.id)

    def request_stop(self):
        self._stop = True


async def main():
    runner = NodeRunner(NODE_ID, CAPACITY)

    def _sig(*_):
        log.info("signal received — shutting down node %s", NODE_ID)
        runner.request_stop()

    try:
        loop = asyncio.get_running_loop()
        for s in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(s, _sig)
            except NotImplementedError:
                pass
    except Exception:
        pass

    await runner.run()


if __name__ == "__main__":
    asyncio.run(main())
