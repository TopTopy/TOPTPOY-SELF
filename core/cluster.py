"""
Main + Node cluster helpers — aligned with TOP TOPY v6 style.

- Shared PostgreSQL
- Session encryption via HOST_KEY (Fernet)
- Node heartbeat / capacity / pick least-loaded
- assign_pending + failover
- Optional command bus (restart/wipe)
"""
from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger("nexus.cluster")

DEFAULT_CAPACITY = int(os.getenv("NODE_CAPACITY", "15"))
NODE_TTL = int(os.getenv("NODE_TTL", "90"))
FAILOVER_AFTER = int(os.getenv("FAILOVER_AFTER", "240"))

_fern = None


def role() -> str:
    return (os.getenv("ROLE") or "single").strip().lower()


def node_id() -> Optional[int]:
    raw = os.getenv("NODE_ID")
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def fernet():
    global _fern
    if _fern is not None:
        return _fern
    try:
        from cryptography.fernet import Fernet
    except ImportError as exc:
        raise RuntimeError("cryptography package is required for HOST_KEY") from exc

    key = os.getenv("HOST_KEY", "").strip().encode()
    if not key:
        if os.getenv("REQUIRE_HOST_KEY", "").strip().lower() in {"1", "true", "yes", "on"}:
            raise RuntimeError("HOST_KEY is required and must match on Main and every Node")
        kf = Path(os.getenv("DATA_DIR", "data")) / "host.key"
        if kf.exists():
            key = kf.read_bytes()
        else:
            key = Fernet.generate_key()
            kf.parent.mkdir(parents=True, exist_ok=True)
            kf.write_bytes(key)
            log.warning("generated local HOST_KEY at %s — do not use across services", kf)
    _fern = Fernet(key)
    return _fern


def enc(s: str) -> str:
    if not s:
        return s
    return fernet().encrypt(s.encode()).decode()


def dec(s: str) -> str:
    if not s:
        return s
    try:
        return fernet().decrypt(s.encode()).decode()
    except Exception:
        return s


async def ensure_cluster_tables(db: Any) -> None:
    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS nx_nodes (
            node_id     INT PRIMARY KEY,
            capacity    INT NOT NULL DEFAULT 15,
            load_count  INT NOT NULL DEFAULT 0,
            last_seen   TIMESTAMPTZ,
            host        TEXT DEFAULT '',
            meta        JSONB NOT NULL DEFAULT '{}'::jsonb
        );
        """
    )
    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS nx_assignments (
            user_id     BIGINT PRIMARY KEY,
            node_id     INT NOT NULL,
            assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            status      TEXT NOT NULL DEFAULT 'active'
        );
        """
    )
    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS nx_node_cmds (
            id          BIGSERIAL PRIMARY KEY,
            node_id     INT NOT NULL,
            user_id     BIGINT NOT NULL,
            action      TEXT NOT NULL,
            created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )
    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS nx_runtime (
            user_id     BIGINT PRIMARY KEY,
            node_id     INT,
            running     BOOLEAN NOT NULL DEFAULT FALSE,
            pid         INT,
            since       TIMESTAMPTZ,
            error       TEXT,
            restarts    INT NOT NULL DEFAULT 0
        );
        """
    )


async def heartbeat(db: Any, nid: int, capacity: int = DEFAULT_CAPACITY, running: int = 0, host: str = "") -> None:
    now = datetime.now(timezone.utc)
    await db.execute(
        """
        INSERT INTO nx_nodes (node_id, capacity, load_count, last_seen, host)
        VALUES ($1, $2, $3, $4, $5)
        ON CONFLICT (node_id) DO UPDATE
        SET last_seen = EXCLUDED.last_seen,
            capacity = EXCLUDED.capacity,
            load_count = EXCLUDED.load_count,
            host = EXCLUDED.host
        """,
        nid,
        capacity,
        running,
        now,
        host or "",
    )


async def refresh_load(db: Any, nid: int) -> int:
    row = await db.fetchrow(
        "SELECT COUNT(*) AS c FROM nx_assignments WHERE node_id=$1 AND status='active'",
        nid,
    )
    count = int(row["c"]) if row else 0
    await db.execute("UPDATE nx_nodes SET load_count=$1 WHERE node_id=$2", count, nid)
    return count


async def pick_node(db: Any, exclude: Optional[int] = None) -> Optional[int]:
    rows = await db.fetch(
        """
        SELECT node_id, capacity, load_count, last_seen
        FROM nx_nodes
        WHERE last_seen > NOW() - make_interval(secs => $1)
          AND load_count < capacity
        ORDER BY load_count ASC, node_id ASC
        """,
        NODE_TTL,
    )
    for r in rows:
        nid = int(r["node_id"])
        if exclude is not None and nid == exclude:
            continue
        return nid
    return None


async def assign_user(db: Any, user_id: int, preferred: Optional[int] = None) -> Optional[int]:
    nid = preferred or await pick_node(db)
    if nid is None:
        return None
    await db.execute(
        """
        INSERT INTO nx_assignments (user_id, node_id, status)
        VALUES ($1, $2, 'active')
        ON CONFLICT (user_id) DO UPDATE
        SET node_id = EXCLUDED.node_id,
            status = 'active',
            assigned_at = NOW()
        """,
        user_id,
        nid,
    )
    try:
        await db.execute("UPDATE nx_users SET updated_at = NOW() WHERE user_id = $1", user_id)
    except Exception:
        pass
    await refresh_load(db, nid)
    return nid


async def release_user(db: Any, user_id: int) -> None:
    row = await db.fetchrow("SELECT node_id FROM nx_assignments WHERE user_id=$1", user_id)
    await db.execute("DELETE FROM nx_assignments WHERE user_id=$1", user_id)
    await db.execute("DELETE FROM nx_runtime WHERE user_id=$1", user_id)
    if row:
        await refresh_load(db, int(row["node_id"]))


async def users_for_node(db: Any, nid: int) -> list[int]:
    rows = await db.fetch(
        "SELECT user_id FROM nx_assignments WHERE node_id=$1 AND status='active'",
        nid,
    )
    return [int(r["user_id"]) for r in rows]


async def assign_pending(db: Any) -> int:
    rows = await db.fetch(
        """
        SELECT u.user_id
        FROM nx_users u
        LEFT JOIN nx_assignments a ON a.user_id = u.user_id AND a.status = 'active'
        WHERE u.status = 'active'
          AND u.session_str IS NOT NULL AND u.session_str <> ''
          AND (u.expires_at IS NULL OR u.expires_at > NOW())
          AND a.user_id IS NULL
        ORDER BY u.updated_at
        LIMIT 50
        """
    )
    n = 0
    for r in rows:
        nid = await assign_user(db, int(r["user_id"]))
        if nid is None:
            break
        n += 1
        log.info("pending user %s → node %s", r["user_id"], nid)
    return n


async def dead_nodes(db: Any) -> list[int]:
    rows = await db.fetch(
        """
        SELECT node_id FROM nx_nodes
        WHERE last_seen < NOW() - make_interval(secs => $1)
        """,
        max(FAILOVER_AFTER, NODE_TTL + 30),
    )
    return [int(r["node_id"]) for r in rows]


async def failover(db: Any) -> int:
    if FAILOVER_AFTER <= 0:
        return 0
    moved = 0
    for dead in await dead_nodes(db):
        users = await users_for_node(db, dead)
        for uid in users:
            new_node = await pick_node(db, exclude=dead)
            if new_node is None:
                break
            await db.execute(
                "UPDATE nx_assignments SET node_id=$1, assigned_at=NOW() WHERE user_id=$2",
                new_node,
                uid,
            )
            moved += 1
            log.warning("failover: user %s → node %s", uid, new_node)
            await refresh_load(db, new_node)
        await refresh_load(db, dead)
    return moved


async def send_cmd(db: Any, nid: int, user_id: int, action: str) -> None:
    await db.execute(
        "INSERT INTO nx_node_cmds (node_id, user_id, action) VALUES ($1,$2,$3)",
        nid,
        user_id,
        action,
    )


async def pop_cmds(db: Any, nid: int) -> list[dict[str, Any]]:
    rows = await db.fetch(
        """
        DELETE FROM nx_node_cmds
        WHERE id IN (
            SELECT id FROM nx_node_cmds WHERE node_id=$1 ORDER BY id LIMIT 50
        )
        RETURNING id, user_id, action
        """,
        nid,
    )
    return [{"id": int(r["id"]), "user_id": int(r["user_id"]), "action": r["action"]} for r in rows]


async def set_runtime(
    db: Any,
    user_id: int,
    node_id: int,
    running: bool,
    pid: Optional[int] = None,
    error: str = "",
    restarts: int = 0,
) -> None:
    await db.execute(
        """
        INSERT INTO nx_runtime (user_id, node_id, running, pid, since, error, restarts)
        VALUES ($1,$2,$3,$4,NOW(),$5,$6)
        ON CONFLICT (user_id) DO UPDATE
        SET node_id=EXCLUDED.node_id, running=EXCLUDED.running, pid=EXCLUDED.pid,
            since=EXCLUDED.since, error=EXCLUDED.error, restarts=EXCLUDED.restarts
        """,
        user_id,
        node_id,
        running,
        pid,
        error or None,
        restarts,
    )


async def nodes_info(db: Any) -> list[dict[str, Any]]:
    rows = await db.fetch(
        "SELECT node_id, capacity, load_count, last_seen, host FROM nx_nodes ORDER BY node_id"
    )
    now = time.time()
    out = []
    for r in rows:
        last = r["last_seen"]
        age = (now - last.timestamp()) if last else 99999
        out.append(
            {
                "id": int(r["node_id"]),
                "capacity": int(r["capacity"] or DEFAULT_CAPACITY),
                "load": int(r["load_count"] or 0),
                "last_seen": str(last) if last else "—",
                "host": r["host"] or "",
                "alive": age < NODE_TTL,
            }
        )
    return out
