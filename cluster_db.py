# -*- coding: utf-8 -*-
"""cluster_db — لایهٔ داده (SQLite محلی یا PostgreSQL با DATABASE_URL).

فضاهای نام (ns):
  users, runtime, nodes, cmds, media, config, bot_data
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
            or os.getenv("POSTGRESQL_URL")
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
        try:
            import psycopg
        except ImportError as e:
            raise SystemExit(
                "[!] PostgreSQL انتخاب شده (DATABASE_URL) ولی psycopg نصب نیست.\n"
                "    pip install 'psycopg[binary]'"
            ) from e
        self.conn = psycopg.connect(
            self.url,
            autocommit=True,
            connect_timeout=15,
            keepalives=1,
            keepalives_idle=30,
            keepalives_interval=10,
            keepalives_count=3,
        )

    def _ensure_pg(self):
        """اگر اتصال PG قطع شده باشد دوباره وصل شو."""
        if self.kind != "pg":
            return
        try:
            if self.conn is not None and not self.conn.closed:
                with self.conn.cursor() as cur:
                    cur.execute("SELECT 1")
                return
        except Exception:
            pass
        try:
            if self.conn is not None:
                try:
                    self.conn.close()
                except Exception:
                    pass
        except Exception:
            pass
        log.warning("PostgreSQL reconnecting...")
        self._connect_pg()

    def _repair_pg_users(self, cur) -> None:
        """اگر جدول users از نسخهٔ قبلی ستون user_id / session_string نداشته باشد، مثل Onyx درستش کن."""
        cur.execute(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'users'
            """
        )
        cols = {row[0] for row in cur.fetchall()}
        if not cols:
            return
        if "user_id" not in cols:
            cur.execute("ALTER TABLE users RENAME TO users_legacy_shape")
            cur.execute(
                """
                CREATE TABLE users (
                    user_id BIGINT PRIMARY KEY,
                    phone TEXT DEFAULT '',
                    first_name TEXT DEFAULT '',
                    last_name TEXT DEFAULT '',
                    session_string TEXT DEFAULT '',
                    settings JSONB DEFAULT '{}'::jsonb,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                )
                """
            )
            log.warning("users table had no user_id; recreated (old table kept as users_legacy_shape)")
            return
        alters = {
            "phone": "TEXT DEFAULT ''",
            "first_name": "TEXT DEFAULT ''",
            "last_name": "TEXT DEFAULT ''",
            "session_string": "TEXT DEFAULT ''",
            "settings": "JSONB DEFAULT '{}'::jsonb",
            "is_active": "BOOLEAN DEFAULT TRUE",
            "created_at": "TIMESTAMPTZ DEFAULT NOW()",
        }
        for name, ddl in alters.items():
            if name not in cols:
                cur.execute(f"ALTER TABLE users ADD COLUMN {name} {ddl}")
                log.info("users.%s added", name)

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
                self._ensure_pg()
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
                    cur.execute(
                        "CREATE INDEX IF NOT EXISTS kv_ns_idx ON kv (ns)"
                    )
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS users (
                            user_id BIGINT PRIMARY KEY,
                            phone TEXT DEFAULT '',
                            first_name TEXT DEFAULT '',
                            last_name TEXT DEFAULT '',
                            session_string TEXT DEFAULT '',
                            settings JSONB DEFAULT '{}'::jsonb,
                            is_active BOOLEAN DEFAULT TRUE,
                            created_at TIMESTAMPTZ DEFAULT NOW()
                        )
                        """
                    )
                    self._repair_pg_users(cur)
            if self.kind == "sqlite":
                self.conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY,
                        phone TEXT DEFAULT '',
                        first_name TEXT DEFAULT '',
                        last_name TEXT DEFAULT '',
                        session_string TEXT DEFAULT '',
                        settings TEXT DEFAULT '{}',
                        is_active INTEGER DEFAULT 1,
                        created_at TEXT DEFAULT ''
                    )
                    """
                )
                self.conn.commit()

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
            self._ensure_pg()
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
                return
            self._ensure_pg()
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
                return
            self._ensure_pg()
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
                self._ensure_pg()
                with self.conn.cursor() as cur:
                    cur.execute("SELECT k, v FROM kv WHERE ns=%s", (ns,))
                    for k, v in cur.fetchall():
                        out[k] = v
        return out

    def keys(self, ns: str) -> list:
        return list(self.items(ns).keys())

    def upsert_user(self, user_id: int, *, phone=None, first_name=None, last_name=None,
                    session_string=None, settings_key=None, settings_value=None, is_active=None) -> None:
        """مثل Onyx: یک ردیف users با session_string خام و settings JSON."""
        uid = int(user_id)
        with self.lock:
            if self.kind == "sqlite":
                row = self.conn.execute(
                    "SELECT phone, first_name, last_name, session_string, settings, is_active FROM users WHERE user_id=?",
                    (uid,),
                ).fetchone()
                cur = {
                    "phone": row[0] if row else "",
                    "first_name": row[1] if row else "",
                    "last_name": row[2] if row else "",
                    "session_string": row[3] if row else "",
                    "settings": json.loads(row[4]) if row and row[4] else {},
                    "is_active": bool(row[5]) if row else True,
                }
                if phone is not None:
                    cur["phone"] = phone
                if first_name is not None:
                    cur["first_name"] = first_name
                if last_name is not None:
                    cur["last_name"] = last_name
                if session_string is not None:
                    cur["session_string"] = session_string
                if is_active is not None:
                    cur["is_active"] = bool(is_active)
                if settings_key is not None:
                    if not isinstance(cur["settings"], dict):
                        cur["settings"] = {}
                    cur["settings"][settings_key] = settings_value
                self.conn.execute(
                    """
                    INSERT OR REPLACE INTO users
                    (user_id, phone, first_name, last_name, session_string, settings, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, COALESCE((SELECT created_at FROM users WHERE user_id=?), ''))
                    """,
                    (
                        uid, cur["phone"], cur["first_name"], cur["last_name"],
                        cur["session_string"], json.dumps(cur["settings"], ensure_ascii=False),
                        1 if cur["is_active"] else 0, uid,
                    ),
                )
                self.conn.commit()
                return
            self._ensure_pg()
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (user_id, phone, first_name, last_name, session_string, settings, is_active)
                    VALUES (%s, %s, %s, %s, %s, '{}'::jsonb, COALESCE(%s, TRUE))
                    ON CONFLICT (user_id) DO NOTHING
                    """,
                    (uid, phone or "", first_name or "", last_name or "", session_string or "", is_active),
                )
                sets = []
                vals = []
                if phone is not None:
                    sets.append("phone = %s")
                    vals.append(phone)
                if first_name is not None:
                    sets.append("first_name = %s")
                    vals.append(first_name)
                if last_name is not None:
                    sets.append("last_name = %s")
                    vals.append(last_name)
                if session_string is not None:
                    sets.append("session_string = %s")
                    vals.append(session_string)
                if is_active is not None:
                    sets.append("is_active = %s")
                    vals.append(bool(is_active))
                if settings_key is not None:
                    sets.append("settings = COALESCE(settings, '{}'::jsonb) || %s::jsonb")
                    vals.append(json.dumps({settings_key: settings_value}, ensure_ascii=False))
                if sets:
                    vals.append(uid)
                    cur.execute(f"UPDATE users SET {', '.join(sets)} WHERE user_id = %s", vals)

    def get_user_row(self, user_id: int):
        uid = int(user_id)
        with self.lock:
            if self.kind == "sqlite":
                row = self.conn.execute(
                    "SELECT user_id, phone, first_name, last_name, session_string, settings, is_active FROM users WHERE user_id=?",
                    (uid,),
                ).fetchone()
                if not row:
                    return None
                try:
                    settings = json.loads(row[5] or "{}")
                except Exception:
                    settings = {}
                return {
                    "user_id": row[0], "phone": row[1], "first_name": row[2], "last_name": row[3],
                    "session_string": row[4], "settings": settings, "is_active": bool(row[6]),
                }
            self._ensure_pg()
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT user_id, phone, first_name, last_name, session_string, settings, is_active FROM users WHERE user_id=%s",
                    (uid,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                settings = row[5] if isinstance(row[5], dict) else {}
                return {
                    "user_id": row[0], "phone": row[1], "first_name": row[2], "last_name": row[3],
                    "session_string": row[4] or "", "settings": settings, "is_active": bool(row[6]),
                }

    def list_users(self) -> list:
        with self.lock:
            if self.kind == "sqlite":
                rows = self.conn.execute(
                    "SELECT user_id, phone, first_name, last_name, session_string, settings, is_active FROM users"
                ).fetchall()
                out = []
                for row in rows:
                    try:
                        settings = json.loads(row[5] or "{}")
                    except Exception:
                        settings = {}
                    out.append({
                        "user_id": row[0], "phone": row[1], "first_name": row[2], "last_name": row[3],
                        "session_string": row[4] or "", "settings": settings, "is_active": bool(row[6]),
                    })
                return out
            self._ensure_pg()
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT user_id, phone, first_name, last_name, session_string, settings, is_active FROM users"
                )
                out = []
                for row in cur.fetchall():
                    settings = row[5] if isinstance(row[5], dict) else {}
                    out.append({
                        "user_id": row[0], "phone": row[1], "first_name": row[2], "last_name": row[3],
                        "session_string": row[4] or "", "settings": settings, "is_active": bool(row[6]),
                    })
                return out

    def clear_user_session(self, user_id: int) -> None:
        self.upsert_user(int(user_id), session_string="", is_active=False)


def get_db() -> ClusterDB:
    global _inst
    with _inst_lock:
        if _inst is None:
            _inst = ClusterDB()
        return _inst


def using_postgres() -> bool:
    url = (
        os.getenv("DATABASE_PUBLIC_URL")
        or os.getenv("DATABASE_URL")
        or os.getenv("POSTGRES_URL")
        or os.getenv("POSTGRESQL_URL")
        or ""
    ).strip()
    return bool(url)
