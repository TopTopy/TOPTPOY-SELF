# -*- coding: utf-8 -*-
"""cluster — منطق مشترک Main و Nodeها برای MeowAce.

- رمزنگاری نشست (اختیاری با HOST_KEY)
- انتخاب Node با کم‌بارترین ظرفیت
- ضربان قلب، failover، دستورها
"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path

from cluster_db import get_db

log = logging.getLogger("meowace.cluster")

NODE_TTL = int(os.getenv("NODE_TTL", "90"))          # ثانیه بدون ضربان = مرده
FAILOVER_AFTER = int(os.getenv("FAILOVER_AFTER", "240"))
DEFAULT_CAPACITY = int(os.getenv("NODE_CAPACITY", "15"))


def database():
    return get_db()


# ───────── رمزنگاری نشست (اختیاری) ─────────
_fern = None


def fernet():
    global _fern
    if _fern is not None:
        return _fern
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        return None
    key = os.getenv("HOST_KEY", "").encode()
    if not key:
        kf = Path(os.getenv("DATA_DIR", "data")) / "host.key"
        if kf.exists():
            key = kf.read_bytes()
        else:
            key = Fernet.generate_key()
            kf.parent.mkdir(parents=True, exist_ok=True)
            kf.write_bytes(key)
            log.warning("Local HOST_KEY generated at %s (dev only)", kf)
    _fern = Fernet(key)
    return _fern


def enc(s: str) -> str:
    f = fernet()
    if f is None:
        return s
    return f.encrypt(s.encode()).decode()


def dec(s: str) -> str:
    f = fernet()
    if f is None:
        return s
    try:
        return f.decrypt(s.encode()).decode()
    except Exception:
        return s


# ───────── کاربران ─────────
def user_state(rec: dict, now=None) -> str:
    now = now or time.time()
    if rec.get("banned"):
        return "banned"
    if rec.get("expire_at", 0) and rec.get("expire_at", 0) <= now:
        return "expired"
    if rec.get("paused"):
        return "paused"
    if not rec.get("sess") and not rec.get("session_file"):
        return "pending"
    return "active"


def put_user(uid, rec: dict) -> None:
    database().put("users", str(uid), rec)


def get_user(uid) -> dict:
    return database().get("users", str(uid), {}) or {}


def all_users() -> dict:
    return {int(k) if str(k).isdigit() else k: v for k, v in database().items("users").items()}


# ───────── Nodeها ─────────
def nodes_info(now=None) -> dict:
    now = now or time.time()
    dbh = database()
    users = dbh.items("users")
    out = {}
    for nid, n in dbh.items("nodes").items():
        try:
            nid_i = int(nid)
        except Exception:
            continue
        alive = now - n.get("hb", 0) < NODE_TTL
        out[nid_i] = {
            "cap": n.get("cap", DEFAULT_CAPACITY),
            "running": n.get("running", 0),
            "hb": n.get("hb", 0),
            "alive": alive,
            "host": n.get("host", ""),
            "assigned": 0,
        }
    for u in users.values():
        n = u.get("node")
        if n is not None and int(n) in out and user_state(u, now) in ("active", "paused", "pending"):
            out[int(n)]["assigned"] += 1
    return out


def pick_node(exclude=None, now=None):
    """کم‌بارترین Node زنده با جای خالی."""
    cands = []
    for nid, n in nodes_info(now).items():
        if not n["alive"] or nid == exclude:
            continue
        if n["assigned"] >= n["cap"]:
            continue
        load = n["assigned"] / max(1, n["cap"])
        cands.append((load, nid))
    return min(cands)[1] if cands else None


def heartbeat(node_id: int, running: int = 0, host: str = "") -> None:
    database().put("nodes", str(node_id), {
        "cap": int(os.getenv("NODE_CAPACITY", DEFAULT_CAPACITY)),
        "running": int(running),
        "hb": time.time(),
        "host": host or os.getenv("HOSTNAME", ""),
    })


def send_cmd(node_id: int, uid: int, action: str) -> None:
    key = f"{node_id}:{int(time.time() * 1000)}:{uid}"
    database().put("cmds", key, {
        "node": int(node_id),
        "uid": int(uid),
        "action": action,
        "ts": time.time(),
    })


def pop_cmds(node_id: int) -> list:
    """دستورهای مربوط به این Node را برداشته و حذف می‌کند."""
    dbh = database()
    items = dbh.items("cmds")
    out = []
    for k, v in list(items.items()):
        if int(v.get("node", -1)) == int(node_id):
            out.append(v)
            dbh.delete("cmds", k)
    return out


def assign_pending(now=None) -> int:
    now = now or time.time()
    n_done = 0
    for uid, rec in all_users().items():
        if rec.get("banned") or (rec.get("expire_at") and rec["expire_at"] <= now):
            continue
        if rec.get("node") is not None:
            continue
        if not rec.get("sess") and not rec.get("session_file"):
            continue
        nid = pick_node(now=now)
        if nid is None:
            break
        rec["node"] = nid
        put_user(uid, rec)
        n_done += 1
        log.info("user %s → node %s", uid, nid)
    return n_done


def failover(now=None) -> int:
    if FAILOVER_AFTER <= 0:
        return 0
    now = now or time.time()
    info = nodes_info(now)
    dead = {nid for nid, n in info.items() if now - n["hb"] > FAILOVER_AFTER}
    moved = 0
    for uid, rec in all_users().items():
        if rec.get("node") and int(rec["node"]) in dead and user_state(rec, now) == "active":
            nid = pick_node(exclude=int(rec["node"]), now=now)
            if nid is None:
                break
            rec["node"] = nid
            put_user(uid, rec)
            moved += 1
            log.warning("failover: user %s → node %s", uid, nid)
    return moved
