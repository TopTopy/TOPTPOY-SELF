"""
PostgreSQL layer (asyncpg).

Everything the bot remembers lives here: settings, notes, filters, AFK state,
deleted/edited message archive, counters, warnings, scheduled messages.

The DSN is normalised for Railway (postgres:// -> postgresql://) and the
statement cache is disabled so it also works behind Railway's connection
pooler / pgbouncer.
"""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Optional

import asyncpg

log = logging.getLogger("nexus.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS nx_settings (
    key        TEXT PRIMARY KEY,
    value      JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS nx_notes (
    id         BIGSERIAL PRIMARY KEY,
    owner_id   BIGINT NOT NULL,
    name       TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, name)
);

CREATE TABLE IF NOT EXISTS nx_filters (
    id         BIGSERIAL PRIMARY KEY,
    chat_id    BIGINT NOT NULL,
    keyword    TEXT NOT NULL,
    reply      TEXT NOT NULL,
    exact      BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (chat_id, keyword)
);

CREATE TABLE IF NOT EXISTS nx_afk (
    user_id BIGINT PRIMARY KEY,
    reason  TEXT NOT NULL DEFAULT '',
    since   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    enabled BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS nx_deleted (
    id          BIGSERIAL PRIMARY KEY,
    chat_id     BIGINT,
    chat_title  TEXT,
    sender_id   BIGINT,
    sender_name TEXT,
    message_id  BIGINT,
    body        TEXT,
    media       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS nx_edited (
    id         BIGSERIAL PRIMARY KEY,
    chat_id    BIGINT,
    message_id BIGINT,
    before     TEXT,
    after      TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS nx_counters (
    name  TEXT PRIMARY KEY,
    value BIGINT NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS nx_commands (
    name      TEXT PRIMARY KEY,
    uses      BIGINT NOT NULL DEFAULT 0,
    last_used TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS nx_welcome (
    chat_id BIGINT PRIMARY KEY,
    body    TEXT NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS nx_warns (
    id         BIGSERIAL PRIMARY KEY,
    chat_id    BIGINT NOT NULL,
    user_id    BIGINT NOT NULL,
    reason     TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS nx_scheduled (
    id      BIGSERIAL PRIMARY KEY,
    chat_id BIGINT NOT NULL,
    body    TEXT NOT NULL,
    run_at  TIMESTAMPTZ NOT NULL,
    sent    BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS nx_exempt (
    kind  TEXT NOT NULL,
    value BIGINT NOT NULL,
    PRIMARY KEY (kind, value)
);

CREATE INDEX IF NOT EXISTS nx_deleted_created_idx ON nx_deleted (created_at DESC);
CREATE INDEX IF NOT EXISTS nx_edited_created_idx  ON nx_edited  (created_at DESC);
CREATE INDEX IF NOT EXISTS nx_scheduled_due_idx   ON nx_scheduled (run_at) WHERE sent = FALSE;
CREATE INDEX IF NOT EXISTS nx_warns_lookup_idx    ON nx_warns (chat_id, user_id);

CREATE TABLE IF NOT EXISTS nx_users (
    user_id      BIGINT PRIMARY KEY,
    phone        TEXT,
    session_str  TEXT,
    plan         TEXT NOT NULL DEFAULT 'none',
    expires_at   TIMESTAMPTZ,
    balance      BIGINT NOT NULL DEFAULT 0,
    status       TEXT NOT NULL DEFAULT 'inactive',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS nx_payments (
    id           BIGSERIAL PRIMARY KEY,
    user_id      BIGINT NOT NULL,
    amount       BIGINT NOT NULL,
    days         INT NOT NULL,
    receipt_file TEXT,
    status       TEXT NOT NULL DEFAULT 'pending',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS nx_whitelist (
    user_id BIGINT PRIMARY KEY,
    note    TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


class Database:
    """Thin, typed wrapper around an asyncpg pool."""

    def __init__(self, dsn: str, pool_min: int = 1, pool_max: int = 8) -> None:
        self.dsn = dsn
        self.pool_min = pool_min
        self.pool_max = pool_max
        self.pool: Optional[asyncpg.Pool] = None
        self._settings: dict[str, Any] = {}
        self.connected = False

    # ------------------------------------------------------------------ core
    async def connect(self, retries: int = 6, delay: float = 3.0) -> None:
        if not self.dsn:
            raise RuntimeError("DATABASE_URL is not configured")

        last_error: Optional[Exception] = None
        for attempt in range(1, retries + 1):
            try:
                self.pool = await asyncpg.create_pool(
                    dsn=self.dsn,
                    min_size=self.pool_min,
                    max_size=self.pool_max,
                    command_timeout=30,
                    # pgbouncer / Railway proxy friendly:
                    statement_cache_size=0,
                    init=self._init_connection,
                )
                async with self.pool.acquire() as conn:
                    await conn.execute(SCHEMA)
                await self._load_settings()
                self.connected = True
                log.info("PostgreSQL connected (%s)", self._safe_dsn())
                return
            except Exception as exc:  # noqa: BLE001 - retry on anything
                last_error = exc
                log.warning("DB connect attempt %s/%s failed: %s", attempt, retries, exc)
                await asyncio.sleep(delay)

        raise RuntimeError(f"could not connect to PostgreSQL: {last_error}")

    async def _init_connection(self, conn: asyncpg.Connection) -> None:
        await conn.set_type_codec(
            "jsonb",
            encoder=json.dumps,
            decoder=json.loads,
            schema="pg_catalog",
        )

    def _safe_dsn(self) -> str:
        dsn = self.dsn
        if "@" in dsn and "//" in dsn:
            head, tail = dsn.split("//", 1)
            creds, host = tail.split("@", 1)
            user = creds.split(":", 1)[0]
            return f"{head}//{user}:***@{host}"
        return dsn

    async def close(self) -> None:
        if self.pool:
            await self.pool.close()
            self.pool = None
        self.connected = False

    # --------------------------------------------------------------- queries
    async def execute(self, query: str, *args: Any) -> str:
        assert self.pool, "database is not connected"
        async with self.pool.acquire() as conn:
            return await conn.execute(query, *args)

    async def fetch(self, query: str, *args: Any) -> list[asyncpg.Record]:
        assert self.pool, "database is not connected"
        async with self.pool.acquire() as conn:
            return await conn.fetch(query, *args)

    async def fetchrow(self, query: str, *args: Any) -> Optional[asyncpg.Record]:
        assert self.pool, "database is not connected"
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(query, *args)

    async def fetchval(self, query: str, *args: Any) -> Any:
        assert self.pool, "database is not connected"
        async with self.pool.acquire() as conn:
            return await conn.fetchval(query, *args)

    async def table_size(self, table: str) -> int:
        try:
            return int(await self.fetchval(f"SELECT COUNT(*) FROM {table}") or 0)
        except Exception:  # noqa: BLE001
            return 0

    async def db_size(self) -> str:
        try:
            size = await self.fetchval("SELECT pg_size_pretty(pg_database_size(current_database()))")
            return str(size)
        except Exception:  # noqa: BLE001
            return "?"

    # -------------------------------------------------------------- settings
    async def _load_settings(self) -> None:
        rows = await self.fetch("SELECT key, value FROM nx_settings")
        self._settings = {row["key"]: row["value"] for row in rows}

    def cached(self, key: str, default: Any = None) -> Any:
        return self._settings.get(key, default)

    async def get_setting(self, key: str, default: Any = None) -> Any:
        if key in self._settings:
            return self._settings[key]
        row = await self.fetchrow("SELECT value FROM nx_settings WHERE key = $1", key)
        if row is None:
            return default
        self._settings[key] = row["value"]
        return row["value"]

    async def set_setting(self, key: str, value: Any) -> None:
        self._settings[key] = value
        await self.execute(
            """
            INSERT INTO nx_settings (key, value, updated_at)
            VALUES ($1, $2, NOW())
            ON CONFLICT (key) DO UPDATE
                SET value = EXCLUDED.value, updated_at = NOW()
            """,
            key,
            value,
        )

    async def all_settings(self) -> dict[str, Any]:
        return dict(self._settings)

    # ---------------------------------------------------------------- notes
    async def note_set(self, owner_id: int, name: str, content: str) -> None:
        await self.execute(
            """
            INSERT INTO nx_notes (owner_id, name, content)
            VALUES ($1, $2, $3)
            ON CONFLICT (owner_id, name) DO UPDATE SET content = EXCLUDED.content
            """,
            owner_id,
            name.lower(),
            content,
        )

    async def note_get(self, owner_id: int, name: str) -> Optional[str]:
        return await self.fetchval(
            "SELECT content FROM nx_notes WHERE owner_id = $1 AND name = $2",
            owner_id,
            name.lower(),
        )

    async def note_delete(self, owner_id: int, name: str) -> bool:
        status = await self.execute(
            "DELETE FROM nx_notes WHERE owner_id = $1 AND name = $2", owner_id, name.lower()
        )
        return status.endswith("1")

    async def note_list(self, owner_id: int) -> list[str]:
        rows = await self.fetch(
            "SELECT name FROM nx_notes WHERE owner_id = $1 ORDER BY name", owner_id
        )
        return [row["name"] for row in rows]

    # -------------------------------------------------------------- filters
    async def filter_add(self, chat_id: int, keyword: str, reply: str, exact: bool = False) -> None:
        await self.execute(
            """
            INSERT INTO nx_filters (chat_id, keyword, reply, exact)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (chat_id, keyword) DO UPDATE
                SET reply = EXCLUDED.reply, exact = EXCLUDED.exact
            """,
            chat_id,
            keyword.lower(),
            reply,
            exact,
        )

    async def filter_delete(self, chat_id: int, keyword: str) -> bool:
        status = await self.execute(
            "DELETE FROM nx_filters WHERE chat_id = $1 AND keyword = $2", chat_id, keyword.lower()
        )
        return status.endswith("1")

    async def filter_list(self, chat_id: int) -> list[asyncpg.Record]:
        return await self.fetch(
            "SELECT keyword, reply, exact FROM nx_filters WHERE chat_id = $1 ORDER BY keyword",
            chat_id,
        )

    async def filter_lookup(self, chat_id: int, text: str) -> Optional[str]:
        rows = await self.fetch(
            "SELECT keyword, reply, exact FROM nx_filters WHERE chat_id = $1", chat_id
        )
        lowered = text.lower().strip()
        best: Optional[str] = None
        best_len = 0
        for row in rows:
            keyword = row["keyword"]
            if row["exact"]:
                if lowered == keyword:
                    return row["reply"]
                continue
            if keyword in lowered and len(keyword) > best_len:
                best, best_len = row["reply"], len(keyword)
        return best

    # ------------------------------------------------------------------ afk
    async def afk_set(self, user_id: int, reason: str) -> None:
        await self.execute(
            """
            INSERT INTO nx_afk (user_id, reason, since, enabled)
            VALUES ($1, $2, NOW(), TRUE)
            ON CONFLICT (user_id) DO UPDATE
                SET reason = EXCLUDED.reason, since = NOW(), enabled = TRUE
            """,
            user_id,
            reason,
        )

    async def afk_clear(self, user_id: int) -> Optional[datetime]:
        row = await self.fetchrow(
            "SELECT since FROM nx_afk WHERE user_id = $1 AND enabled = TRUE", user_id
        )
        await self.execute("UPDATE nx_afk SET enabled = FALSE WHERE user_id = $1", user_id)
        return row["since"] if row else None

    async def afk_get(self, user_id: int) -> Optional[asyncpg.Record]:
        return await self.fetchrow(
            "SELECT reason, since FROM nx_afk WHERE user_id = $1 AND enabled = TRUE", user_id
        )

    # ------------------------------------------------------- deleted/edited
    async def log_deleted(self, **kw: Any) -> None:
        await self.execute(
            """
            INSERT INTO nx_deleted (chat_id, chat_title, sender_id, sender_name,
                                    message_id, body, media)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            """,
            kw.get("chat_id"),
            kw.get("chat_title"),
            kw.get("sender_id"),
            kw.get("sender_name"),
            kw.get("message_id"),
            kw.get("body"),
            kw.get("media"),
        )
        await self.execute("DELETE FROM nx_deleted WHERE id <= (SELECT MAX(id) - 3000 FROM nx_deleted)")

    async def log_edited(self, chat_id: int, message_id: int, before: str, after: str) -> None:
        await self.execute(
            "INSERT INTO nx_edited (chat_id, message_id, before, after) VALUES ($1, $2, $3, $4)",
            chat_id,
            message_id,
            before,
            after,
        )
        await self.execute("DELETE FROM nx_edited WHERE id <= (SELECT MAX(id) - 3000 FROM nx_edited)")

    async def recent_deleted(self, limit: int = 10) -> list[asyncpg.Record]:
        return await self.fetch(
            "SELECT * FROM nx_deleted ORDER BY id DESC LIMIT $1", limit
        )

    # ------------------------------------------------------------ counters
    async def bump(self, name: str, amount: int = 1) -> int:
        return int(
            await self.fetchval(
                """
                INSERT INTO nx_counters (name, value) VALUES ($1, $2)
                ON CONFLICT (name) DO UPDATE SET value = nx_counters.value + $2
                RETURNING value
                """,
                name,
                amount,
            )
        )

    async def counter(self, name: str) -> int:
        return int(await self.fetchval("SELECT value FROM nx_counters WHERE name = $1", name) or 0)

    async def log_command(self, name: str) -> None:
        await self.execute(
            """
            INSERT INTO nx_commands (name, uses, last_used) VALUES ($1, 1, NOW())
            ON CONFLICT (name) DO UPDATE
                SET uses = nx_commands.uses + 1, last_used = NOW()
            """,
            name,
        )

    async def top_commands(self, limit: int = 8) -> list[asyncpg.Record]:
        return await self.fetch(
            "SELECT name, uses FROM nx_commands ORDER BY uses DESC LIMIT $1", limit
        )

    # -------------------------------------------------------------- welcome
    async def welcome_set(self, chat_id: int, body: str) -> None:
        await self.execute(
            """
            INSERT INTO nx_welcome (chat_id, body, enabled) VALUES ($1, $2, TRUE)
            ON CONFLICT (chat_id) DO UPDATE SET body = EXCLUDED.body, enabled = TRUE
            """,
            chat_id,
            body,
        )

    async def welcome_toggle(self, chat_id: int, enabled: bool) -> None:
        await self.execute(
            "UPDATE nx_welcome SET enabled = $2 WHERE chat_id = $1", chat_id, enabled
        )

    async def welcome_get(self, chat_id: int) -> Optional[asyncpg.Record]:
        return await self.fetchrow(
            "SELECT body, enabled FROM nx_welcome WHERE chat_id = $1", chat_id
        )

    # ---------------------------------------------------------------- warns
    async def warn_add(self, chat_id: int, user_id: int, reason: str) -> int:
        await self.execute(
            "INSERT INTO nx_warns (chat_id, user_id, reason) VALUES ($1, $2, $3)",
            chat_id,
            user_id,
            reason,
        )
        return int(
            await self.fetchval(
                "SELECT COUNT(*) FROM nx_warns WHERE chat_id = $1 AND user_id = $2",
                chat_id,
                user_id,
            )
            or 0
        )

    async def warn_count(self, chat_id: int, user_id: int) -> int:
        return int(
            await self.fetchval(
                "SELECT COUNT(*) FROM nx_warns WHERE chat_id = $1 AND user_id = $2",
                chat_id,
                user_id,
            )
            or 0
        )

    async def warn_reset(self, chat_id: int, user_id: int) -> None:
        await self.execute(
            "DELETE FROM nx_warns WHERE chat_id = $1 AND user_id = $2", chat_id, user_id
        )

    # ------------------------------------------------------------ scheduled
    async def schedule_add(self, chat_id: int, body: str, run_at: datetime) -> int:
        return int(
            await self.fetchval(
                "INSERT INTO nx_scheduled (chat_id, body, run_at) VALUES ($1, $2, $3) RETURNING id",
                chat_id,
                body,
                run_at,
            )
        )

    async def schedule_due(self) -> list[asyncpg.Record]:
        return await self.fetch(
            "SELECT id, chat_id, body FROM nx_scheduled WHERE sent = FALSE AND run_at <= NOW() ORDER BY run_at"
        )

    async def schedule_pending(self, chat_id: int) -> list[asyncpg.Record]:
        return await self.fetch(
            "SELECT id, body, run_at FROM nx_scheduled WHERE sent = FALSE AND chat_id = $1 ORDER BY run_at",
            chat_id,
        )

    async def schedule_mark(self, job_id: int) -> None:
        await self.execute("UPDATE nx_scheduled SET sent = TRUE WHERE id = $1", job_id)

    async def schedule_cancel(self, job_id: int, chat_id: int) -> bool:
        status = await self.execute(
            "DELETE FROM nx_scheduled WHERE id = $1 AND chat_id = $2 AND sent = FALSE",
            job_id,
            chat_id,
        )
        return status.endswith("1")

    # --------------------------------------------------------------- exempt
    async def exempt_add(self, kind: str, value: int) -> None:
        await self.execute(
            "INSERT INTO nx_exempt (kind, value) VALUES ($1, $2) ON CONFLICT DO NOTHING",
            kind,
            value,
        )

    async def exempt_remove(self, kind: str, value: int) -> None:
        await self.execute("DELETE FROM nx_exempt WHERE kind = $1 AND value = $2", kind, value)

    async def exempt_list(self, kind: str) -> list[int]:
        rows = await self.fetch("SELECT value FROM nx_exempt WHERE kind = $1", kind)
        return [int(row["value"]) for row in rows]

    async def exempt_has(self, kind: str, value: int) -> bool:
        return bool(
            await self.fetchval(
                "SELECT 1 FROM nx_exempt WHERE kind = $1 AND value = $2", kind, value
            )
        )
