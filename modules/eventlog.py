# -*- coding: utf-8 -*-
"""لاگ سبک رویدادها برای وب‌پنل (حلقهٔ محدود روی دیسک)."""
from __future__ import annotations

import json
import os
import threading
import time
from collections import deque

_lock = threading.Lock()
_mem: dict[int, deque] = {}
MAX_PER_USER = 200
MAX_GLOBAL = 300
_global: deque = deque(maxlen=MAX_GLOBAL)

DATA_DIR = os.getenv("DATA_DIR", "data")
LOG_DIR = os.path.join(DATA_DIR, "eventlog")


def _ensure():
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
    except OSError:
        pass


def log_event(uid: int | None, kind: str, message: str, extra: dict | None = None):
    """ثبت رویداد برای کاربر (و سراسری)."""
    rec = {
        "ts": time.time(),
        "uid": int(uid) if uid is not None else None,
        "kind": kind,
        "msg": str(message)[:500],
        "extra": extra or {},
    }
    with _lock:
        if uid is not None:
            uid = int(uid)
            if uid not in _mem:
                _mem[uid] = deque(maxlen=MAX_PER_USER)
            _mem[uid].append(rec)
        _global.append(rec)
    try:
        _ensure()
        path = os.path.join(LOG_DIR, f"{uid if uid is not None else 'global'}.jsonl")
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def get_events(uid: int | None = None, limit: int = 50) -> list:
    limit = max(1, min(int(limit), 200))
    with _lock:
        if uid is None:
            items = list(_global)
        else:
            items = list(_mem.get(int(uid), []))
            if not items:
                # try disk
                try:
                    path = os.path.join(LOG_DIR, f"{int(uid)}.jsonl")
                    if os.path.isfile(path):
                        lines = open(path, encoding="utf-8").read().splitlines()[-limit:]
                        items = [json.loads(x) for x in lines if x.strip()]
                except Exception:
                    items = []
    return list(reversed(items[-limit:]))
