# -*- coding: utf-8 -*-
"""cluster_db — لایهٔ دادهٔ مشترک Main و Nodeها (سازگار با MeowAce).

یک جدول کلید-مقدار JSON روی SQLite (یا PostgreSQL اگر DATABASE_URL تنظیم شود).

فضاهای نام (ns):
  users      رکورد هر کاربر (سشن، انقضا، node، banned، paused)
  runtime    وضعیت اجرای سلف هر کاربر (pid، شروع، خطا)
  nodes      ضربان قلب و ظرفیت هر Node
  cmds       دستورهای Main → Node (restart / stop / start)
  media      ایندکس file_id پنل (اختیاری، مکمل anime_media)
  config     تنظیمات سراسری

استفاده:
  from cluster_db import get_db
  db = get_db()
  db.put("users", "123456", {...})
  rec = db.get("users", "123456", {})
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
from pathlib import Path

log = logging.getLogger("meowace.cluster_db")
_inst = None
_inst_lock = threading.Lock()


class ClusterDB:
    def __init__(self):
        self.url = (
            os.getenv("DATABASE_PUBLIC_URL")
            or os.getenv("DATABASE_URL")
            or os.getenv("POSTGRES_URL")
            or ""
        ).strip()
        self.lock = threading.RLock()
        self.conn = None
        if self.url:
            self.kind = "pg"
            if self.url.startswith("postgres://"):
                self.url = "postgresql://" + self.url[len("postgres://"):]
            self._connect_pg()
        else:
            self.kind = "sqlite"
            data_dir = Path(os.getenv("DATA_DIR", "data"))
            data_dir.mkdir(parents=True, exist_ok=True)
            self.path = os.getenv("CLUSTER_DB") or str(data_dir / "cluster.db")
            self.conn = sqlite3.connect(self.path, check_same_thread=False, timeout=30)
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=NORMAL")
        self._init_schema()
        log.info("cluster DB ready (%s)", self.kind)

    def _connect_pg(self):
        import psycopg
        self.conn = psycopg.connect(
            self.url,
            autocommit=True,
            connect_timeout=15,
            keepalives=1,
            keepalives_idle=30,
            keepalives_interval=10,
            keepalives_count=3,
        )

    def _init_schema(self):
        with self.lock:
            if self.kind == "sqlite":
                self.conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS kv (
                        ns  TEXT NOT NULL,
                        k   TEXT NOT NULL,
                        v   TEXT NOT NULL,
                        PRIMARY KEY (ns, k)
                    )
                    """
                )
                self.conn.commit()
            else:
                with self.conn.cursor() as cur:
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS kv (
                            ns  TEXT NOT NULL,
                            k   TEXT NOT NULL,
                            v   JSONB NOT NULL,
                            PRIMARY KEY (ns, k)
                        )
                        """
                    )

    # ─── API ───────────────────────────────────────────────────────
    def get(self, ns: str, key: str, default=None):
        with self.lock:
            if self.kind == "sqlite":
                row = self.conn.execute(
                    "SELECT v FROM kv WHERE ns=? AND k=?", (ns, str(key))
                ).fetchone()
                if not row:
                    return default
                try:
                    return json.loads(row[0])
                except Exception:
                    return default
            else:
                with self.conn.cursor() as cur:
                    cur.execute("SELECT v FROM kv WHERE ns=%s AND k=%s", (ns, str(key)))
                    row = cur.fetchone()
                    return row[0] if row else default

    def put(self, ns: str, key: str, value) -> None:
        payload = json.dumps(value, ensure_ascii=False, default=str)
        with self.lock:
            if self.kind == "sqlite":
                self.conn.execute(
                    "INSERT OR REPLACE INTO kv (ns, k, v) VALUES (?, ?, ?)",
                    (ns, str(key), payload),
                )
                self.conn.commit()
            else:
                with self.conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO kv (ns, k, v) VALUES (%s, %s, %s::jsonb)
                        ON CONFLICT (ns, k) DO UPDATE SET v = EXCLUDED.v
                        """,
                        (ns, str(key), payload),
                    )

    def delete(self, ns: str, key: str) -> None:
        with self.lock:
            if self.kind == "sqlite":
                self.conn.execute("DELETE FROM kv WHERE ns=? AND k=?", (ns, str(key)))
                self.conn.commit()
            else:
                with self.conn.cursor() as cur:
                    cur.execute("DELETE FROM kv WHERE ns=%s AND k=%s", (ns, str(key)))

    def items(self, ns: str) -> dict:
        out = {}
        with self.lock:
            if self.kind == "sqlite":
                rows = self.conn.execute(
                    "SELECT k, v FROM kv WHERE ns=?", (ns,)
                ).fetchall()
                for k, v in rows:
                    try:
                        out[k] = json.loads(v)
                    except Exception:
                        pass
            else:
                with self.conn.cursor() as cur:
                    cur.execute("SELECT k, v FROM kv WHERE ns=%s", (ns,))
                    for k, v in cur.fetchall():
                        out[k] = v
        return out

    def keys(self, ns: str) -> list:
        return list(self.items(ns).keys())


def get_db() -> ClusterDB:
    global _inst
    with _inst_lock:
        if _inst is None:
            _inst = ClusterDB()
        return _inst
