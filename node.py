"""
Node entrypoint (TOP TOPY style).

  NODE_ID=1 python node.py
  python node1.py   # wrappers set NODE_ID

Requires: API_ID, API_HASH, DATABASE_URL, HOST_KEY
"""
from __future__ import annotations

import asyncio
import logging
import os
import signal
import sys

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s node: %(message)s",
)
log = logging.getLogger("nexus.node.entry")


async def amain() -> int:
    nid = os.getenv("NODE_ID")
    if not nid or not str(nid).isdigit():
        sys.exit("NODE_ID لازم است (مثلاً NODE_ID=1)")
    if not (os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or os.getenv("DATABASE_PUBLIC_URL")):
        sys.exit("DATABASE_URL تنظیم نشده؛ Node باید به PostgreSQL مرکزی وصل شود")
    if not os.getenv("HOST_KEY", "").strip():
        sys.exit("HOST_KEY تنظیم نشده؛ دقیقاً همان کلید Main را قرار دهید")

    os.environ.setdefault("ROLE", "node")
    os.environ.setdefault("REQUIRE_HOST_KEY", "1")

    from config import config
    from core import cluster
    from core.database import Database
    from core.node_runner import NodeRunner

    if not config.api_id or not config.api_hash:
        sys.exit("API_ID / API_HASH لازم است")

    db = Database(config.database_url, 1, 5)
    await db.connect(retries=8, delay=3)
    cluster.fernet()  # validate key early
    await cluster.ensure_cluster_tables(db)

    runner = NodeRunner(config.api_id, config.api_hash, db, int(nid))
    await runner.start()

    stopping = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stopping.set)
        except NotImplementedError:
            pass

    log.info("node %s ready", nid)
    await stopping.wait()
    await runner.stop()
    await db.close()
    return 0


def main() -> None:
    try:
        sys.exit(asyncio.run(amain()))
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
