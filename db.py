# -*- coding: utf-8 -*-
"""PostgreSQL adapter for Railway (DATABASE_URL).

Tables of the main bot and helper share one Postgres database.
Helper tables are prefixed with helper_ when using a single DATABASE_URL.
If HELPER_DATABASE_URL is set, helper uses that connection instead.
"""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from urllib.parse import urlparse, unquote

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError as e:
    raise SystemExit(
        "psycopg is required. pip install 'psycopg[binary]'\n" + str(e)
    )


def _normalize_url(url: str) -> str:
    url = (url or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


def _from_parts(name, user, password, host="localhost", port=5432) -> str:
    host = host or "localhost"
    port = port or 5432
    return f"postgresql://{user}:{password}@{host}:{port}/{name}"


MAIN_URL = _normalize_url(
    os.environ.get("DATABASE_URL")
    or os.environ.get("DATABASE_PUBLIC_URL")
    or os.environ.get("POSTGRES_URL")
    or ""
)
HELPER_URL = _normalize_url(
    os.environ.get("HELPER_DATABASE_URL")
    or os.environ.get("DATABASE_URL")
    or os.environ.get("DATABASE_PUBLIC_URL")
    or ""
)

# Legacy MySQL-style env (optional fallbacks if no DATABASE_URL)
if not MAIN_URL:
    n = os.environ.get("DB_NAME") or os.environ.get("DBName") or ""
    u = os.environ.get("DB_USER") or os.environ.get("DBUser") or ""
    p = os.environ.get("DB_PASS") or os.environ.get("DBPass") or ""
    h = os.environ.get("DB_HOST", "localhost")
    if n and u:
        MAIN_URL = _from_parts(n, u, p, h)

if not HELPER_URL:
    n = os.environ.get("HELPER_DB_NAME") or os.environ.get("HelperDBName") or ""
    u = os.environ.get("HELPER_DB_USER") or os.environ.get("HelperDBUser") or ""
    p = os.environ.get("HELPER_DB_PASS") or os.environ.get("HelperDBPass") or ""
    h = os.environ.get("HELPER_DB_HOST") or os.environ.get("DB_HOST", "localhost")
    if n and u:
        HELPER_URL = _from_parts(n, u, p, h)
    else:
        HELPER_URL = MAIN_URL

# When helper shares the same DB, prefix helper table names
_SAME_DB = bool(MAIN_URL and HELPER_URL and MAIN_URL == HELPER_URL)


def _mysql_to_pg(sql: str, *, helper: bool = False) -> str:
    s = sql.strip()
    # strip mysql charset clauses
    s = re.sub(r"\s*default\s+charset\s*=\s*\w+", "", s, flags=re.I)
    s = re.sub(r"\s*engine\s*=\s*\w+", "", s, flags=re.I)
    # INSERT INTO bot() VALUES() -> INSERT INTO bot DEFAULT VALUES
    s = re.sub(
        r"INSERT\s+INTO\s+(\w+)\s*\(\s*\)\s*VALUES\s*\(\s*\)",
        lambda m: f"INSERT INTO {m.group(1)} DEFAULT VALUES",
        s,
        flags=re.I,
    )
    # backtick identifiers
    s = s.replace("`", '"')
    if helper and _SAME_DB:
        # prefix known helper tables
        for t in ("ownerlist", "adminlist", "user"):
            s = re.sub(rf"\b{t}\b", f"helper_{t}", s, count=0)
        s = s.replace("helper_helper_", "helper_")
    # `user` is reserved in PostgreSQL; quote it only as a table name.
    # Runs after the helper prefix so helper_user is left alone, and
    # string literals like step = 'userblock' are not touched.
    s = re.sub(
        r"\b((?:CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?|FROM|JOIN|INTO|UPDATE|TABLE))\s+user\b",
        lambda m: m.group(1) + ' "user"',
        s,
        flags=re.I,
    )
    # MySQL allows LIMIT on UPDATE/DELETE; PostgreSQL does not.
    if re.match(r"\s*(UPDATE|DELETE)\b", s, re.I):
        s = re.sub(r"\s+LIMIT\s+\d+\s*;?\s*$", "", s, flags=re.I)
    return s


@contextmanager
def _conn(url: str, dict_cursor: bool = False):
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Add a PostgreSQL plugin on Railway and set DATABASE_URL."
        )
    conn = psycopg.connect(url, autocommit=True, connect_timeout=15)
    try:
        if dict_cursor:
            yield conn.cursor(row_factory=dict_row)
        else:
            yield conn.cursor()
    finally:
        conn.close()


def get_data(query: str):
    q = _mysql_to_pg(query, helper=False)
    with _conn(MAIN_URL, dict_cursor=True) as cur:
        cur.execute(q)
        return cur.fetchone()


def get_datas(query: str):
    q = _mysql_to_pg(query, helper=False)
    with _conn(MAIN_URL, dict_cursor=False) as cur:
        cur.execute(q)
        return cur.fetchall()


def update_data(query: str):
    q = _mysql_to_pg(query, helper=False)
    # DEFAULT VALUES on empty bot table: ensure at least status column insert works
    if re.search(r"INSERT\s+INTO\s+bot\s+DEFAULT\s+VALUES", q, re.I):
        q = "INSERT INTO bot (status) SELECT 'ON' WHERE NOT EXISTS (SELECT 1 FROM bot LIMIT 1)"
    with _conn(MAIN_URL) as cur:
        cur.execute(q)


def helper_getdata(query: str):
    q = _mysql_to_pg(query, helper=True)
    with _conn(HELPER_URL, dict_cursor=True) as cur:
        cur.execute(q)
        return cur.fetchone()


def helper_updata(query: str):
    q = _mysql_to_pg(query, helper=True)
    # rewrite CREATE TABLE for helper_ prefix when same db
    if _SAME_DB:
        q = re.sub(
            r"CREATE TABLE IF NOT EXISTS\s+(ownerlist|adminlist|user)\b",
            r"CREATE TABLE IF NOT EXISTS helper_\1",
            q,
            flags=re.I,
        )
    with _conn(HELPER_URL) as cur:
        cur.execute(q)
