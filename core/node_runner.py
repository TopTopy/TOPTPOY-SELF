"""
Node runner — TOP TOPY style: one independent process per hosted user.

Desired state comes from DB (assignments + active session).
Each user:  python hosted.py   with SESSION_STRING + DATA_DIR + HOSTED=1
"""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import socket
import sys
import time
from pathlib import Path
from typing import Any, Optional

from core import cluster

log = logging.getLogger("nexus.node")

ROOT = Path(__file__).resolve().parent.parent
STABLE_AFTER = 600
MAX_RESTARTS = 5
TICK_EVERY = 10
CAPACITY = int(os.getenv("NODE_CAPACITY", str(cluster.DEFAULT_CAPACITY)))


class NodeRunner:
    def __init__(self, api_id: int, api_hash: str, db: Any, nid: int) -> None:
        self.api_id = api_id
        self.api_hash = api_hash
        self.db = db
        self.nid = nid
        self.cap = CAPACITY
        self.procs: dict[int, tuple[asyncio.subprocess.Process, float]] = {}
        self.restarts: dict[int, tuple[int, float]] = {}
        self.base = Path(os.getenv("DATA_DIR", "data")) / "nodes" / str(nid)
        self.base.mkdir(parents=True, exist_ok=True)
        self._stop = asyncio.Event()
        self._task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        await cluster.ensure_cluster_tables(self.db)
        log.info("node %s up (capacity %s, host=%s)", self.nid, self.cap, socket.gethostname())
        self._task = asyncio.create_task(self._loop(), name=f"node-{self.nid}")

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        for uid in list(self.procs):
            await self._stop_user(uid, reason="shutdown")
        log.info("node %s stopped", self.nid)

    async def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                await self.tick()
            except Exception:
                log.exception("tick failed")
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=TICK_EVERY)
            except asyncio.TimeoutError:
                pass

    async def tick(self) -> None:
        desired = await self._desired_users()
        for cmd in await cluster.pop_cmds(self.db, self.nid):
            uid, act = cmd["user_id"], cmd["action"]
            if act in ("restart", "wipe"):
                await self._stop_user(uid, reason=f"({act})")
                self.restarts.pop(uid, None)
                if act == "wipe":
                    shutil.rmtree(self.base / str(uid), ignore_errors=True)

        for uid in [u for u in self.procs if u not in desired]:
            await self._stop_user(uid, reason="(not desired)")

        now = time.time()
        for uid, rec in desired.items():
            entry = self.procs.get(uid)
            if entry and entry[0].returncode is None:
                n, t0 = self.restarts.get(uid, (0, now))
                if n and now - entry[1] > STABLE_AFTER:
                    self.restarts.pop(uid, None)
                continue
            if entry:
                code = entry[0].returncode
                self.procs.pop(uid, None)
                try:
                    lp = self.base / str(uid) / "run.log"
                    tail = lp.read_bytes()[-3000:].decode("utf-8", "replace") if lp.exists() else "(no log)"
                    log.error("self of %s exited code=%s\n--- log ---\n%s\n---", uid, code, tail)
                except Exception:
                    log.exception("could not read log of %s", uid)

            n, t0 = self.restarts.get(uid, (0, now))
            if now - t0 > STABLE_AFTER:
                n, t0 = 0, now
            if n >= MAX_RESTARTS:
                await cluster.set_runtime(
                    self.db, uid, self.nid, False, error="too many restarts", restarts=n
                )
                continue
            if len(self.procs) >= self.cap:
                log.warning("capacity full (%s); skip %s", self.cap, uid)
                continue
            self.restarts[uid] = (n + 1 if entry else n, t0)
            try:
                await self._start_user(uid, rec)
            except Exception:
                log.exception("start failed for %s", uid)

        running = sum(1 for p, _ in self.procs.values() if p.returncode is None)
        await cluster.heartbeat(
            self.db, self.nid, self.cap, running=running, host=socket.gethostname()
        )
        await cluster.refresh_load(self.db, self.nid)

    async def _desired_users(self) -> dict[int, dict[str, Any]]:
        uids = await cluster.users_for_node(self.db, self.nid)
        if not uids:
            return {}
        try:
            rows = await self.db.fetch(
                """
                SELECT user_id, session_str, status, expires_at, pbot_token, pbot_user
                FROM nx_users
                WHERE user_id = ANY($1::bigint[])
                  AND status = 'active'
                  AND session_str IS NOT NULL AND session_str <> ''
                  AND (expires_at IS NULL OR expires_at > NOW())
                """,
                uids,
            )
        except Exception:
            rows = await self.db.fetch(
                """
                SELECT user_id, session_str, status, expires_at
                FROM nx_users
                WHERE user_id = ANY($1::bigint[])
                  AND status = 'active'
                  AND session_str IS NOT NULL AND session_str <> ''
                  AND (expires_at IS NULL OR expires_at > NOW())
                """,
                uids,
            )
        out: dict[int, dict[str, Any]] = {}
        self._panel_cache = {}
        for r in rows:
            d = dict(r)
            out[int(r["user_id"])] = d
            self._panel_cache[int(r["user_id"])] = d
        return out

    def _prepare_env(self, uid: int, session_plain: str) -> tuple[Path, dict[str, str]]:
        d = self.base / str(uid)
        d.mkdir(parents=True, exist_ok=True)
        env = {
            k: v
            for k, v in os.environ.items()
            if k
            not in {
                "BOT_TOKEN",
                "SESSION_STRING",
                "HOST_KEY",
                "NODE_ID",
                "NODE_CAPACITY",
                "ROLE",
                "DASHBOARD_PASSWORD",
            }
        }
        env.update(
            {
                "API_ID": str(self.api_id),
                "API_HASH": self.api_hash,
                "SESSION_STRING": session_plain,
                "DATA_DIR": str(d),
                "SESSION_NAME": f"u{uid}",
                "HOSTED": "1",
                "HOSTED_UID": str(uid),
                "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
                "PREFIX": os.getenv("PREFIX", "."),
                "TZ": os.getenv("TZ", os.getenv("TIMEZONE", "Asia/Tehran")),
                "ROLE": "hosted",
                "PORT": str(18000 + (uid % 1000)),
            }
        )
        if getattr(self.db, "dsn", None):
            env["DATABASE_URL"] = self.db.dsn

        # Personal panel bot (encrypted on user row) or shared NODE_PANEL_*
        pbot_token = ""
        pbot_user = ""
        try:
            # rec may be attached by caller via self._last_rec
            rec = getattr(self, "_panel_cache", {}).get(uid) or {}
            if rec.get("pbot_token"):
                pbot_token = cluster.dec(rec["pbot_token"])
                pbot_user = rec.get("pbot_user") or ""
        except Exception:
            pbot_token = ""
        if not pbot_token:
            pbot_token = os.getenv("NODE_PANEL_TOKEN", "").strip()
            pbot_user = os.getenv("NODE_PANEL_USERNAME", "").strip().lstrip("@")
            if pbot_token and pbot_user:
                env["SHARED_PANEL"] = "1"
        if pbot_token and pbot_user:
            env["BOT_TOKEN"] = pbot_token
            env["BOT_USERNAME"] = pbot_user
        return d, env

    async def _start_user(self, uid: int, rec: dict[str, Any]) -> None:
        raw = rec.get("session_str") or ""
        try:
            session_plain = cluster.dec(raw)
        except Exception as exc:
            log.error("decrypt session %s failed: %s", uid, exc)
            return
        d, env = await asyncio.to_thread(self._prepare_env, uid, session_plain)
        log_path = d / "run.log"
        logf = open(log_path, "ab")
        hosted_entry = str(ROOT / "hosted.py")
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            hosted_entry,
            env=env,
            cwd=str(ROOT),
            stdout=logf,
            stderr=logf,
        )
        self.procs[uid] = (proc, time.time())
        await cluster.set_runtime(
            self.db,
            uid,
            self.nid,
            True,
            pid=proc.pid,
            restarts=self.restarts.get(uid, (0, 0))[0],
        )
        log.info("started self of %s (pid %s)", uid, proc.pid)

    async def _stop_user(self, uid: int, reason: str = "") -> None:
        entry = self.procs.pop(uid, None)
        if entry and entry[0].returncode is None:
            entry[0].terminate()
            try:
                await asyncio.wait_for(entry[0].wait(), 10)
            except asyncio.TimeoutError:
                entry[0].kill()
        await cluster.set_runtime(self.db, uid, self.nid, False)
        if entry:
            log.info("stopped self of %s %s", uid, reason)

    def snapshot(self) -> dict[str, Any]:
        running = sum(1 for p, _ in self.procs.values() if p.returncode is None)
        return {
            "node_id": self.nid,
            "capacity": self.cap,
            "running": running,
            "user_ids": [u for u, (p, _) in self.procs.items() if p.returncode is None],
        }
