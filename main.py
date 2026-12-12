"""
NEXUS SELF — entrypoint.

ROLE=single (default): owner selfbot + web dashboard
ROLE=main:             owner/management process + assignment (no hosted pool)
ROLE=node:             NodeRunner loads assigned StringSessions (NODE_ID required)
"""
from __future__ import annotations

import asyncio
import logging
import os
import signal
import sys
from typing import Optional

import uvicorn

import core.logbuffer as logbuffer
from config import config
from core import __version__
from core.bot import Bot, SessionNotAuthorized
from core.database import Database
from core.node_runner import NodeRunner
from core.hosting_bot import HostingBot
from core.web import create_app

BANNER = r"""
    _   __  _____  ___  ___  ___
   / | / / / __/ |/ / |/ / / _ \
  /  |/ / / _/  /    / /_/ // , /
 /_/|/_/ /___/ /_/|_/\____//_/|_|   v{version}
"""


def setup_logging() -> None:
    level = getattr(logging, config.log_level, logging.INFO)
    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        root.removeHandler(handler)
    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)-18s | %(message)s", "%H:%M:%S")
    )
    root.addHandler(stream)
    logbuffer.install(level)

    for noisy in ("telethon", "httpx", "uvicorn.access", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


log = logging.getLogger("nexus")


def _role() -> str:
    return (os.getenv("ROLE") or "single").strip().lower()


def _node_id() -> Optional[int]:
    raw = os.getenv("NODE_ID")
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


async def db_watchdog(db: Database, bootstrap, stopping: asyncio.Event) -> None:
    while not db.connected and not stopping.is_set():
        try:
            await db.connect(retries=1)
            await bootstrap()
            return
        except Exception as exc:  # noqa: BLE001
            log.error("database unavailable: %s — retrying in 15s", exc)
            await asyncio.sleep(15)


async def amain() -> int:
    setup_logging()
    role = _role()
    nid = _node_id()
    log.info(BANNER.format(version=__version__))
    log.info("role=%s node_id=%s", role, nid)

    problems = config.validate()
    for problem in problems:
        log.warning("config: %s", problem)

    db = Database(config.database_url, config.db_pool_min, config.db_pool_max)
    bot = Bot(config, db)
    runner: Optional[NodeRunner] = None
    hosting: Optional[HostingBot] = None
    stopping = asyncio.Event()

    async def bootstrap() -> None:
        # Node-only workers do not need the owner selfbot session
        if role == "node":
            return
        if bot.me is not None:
            return
        try:
            await bot.start()
        except SessionNotAuthorized as exc:
            log.warning("no active session (%s)", exc)
            log.warning("→ open the dashboard and connect the account: /login/session")
        except Exception:  # noqa: BLE001
            log.exception("bot failed to start")

    app = create_app(bot, config, bootstrap)
    # expose runner snapshot for dashboard
    app.state.node_runner = None  # type: ignore[attr-defined]
    app.state.role = role  # type: ignore[attr-defined]
    app.state.node_id = nid  # type: ignore[attr-defined]

    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="0.0.0.0",
            port=config.port,
            log_level="warning",
            access_log=False,
            timeout_keep_alive=15,
        )
    )
    server.install_signal_handlers = lambda: None  # type: ignore[assignment]

    web_task = asyncio.create_task(server.serve(), name="nexus-web")
    log.info("dashboard listening on :%s", config.port)

    async def main_cluster_loop() -> None:
        from core import cluster as cluster_mod
        while not stopping.is_set():
            try:
                if db.connected:
                    await cluster_mod.ensure_cluster_tables(db)
                    n = await cluster_mod.assign_pending(db)
                    m = await cluster_mod.failover(db)
                    if n or m:
                        log.info("cluster loop: assigned=%s failover=%s", n, m)
            except Exception as exc:  # noqa: BLE001
                log.warning("cluster loop: %s", exc)
            try:
                await asyncio.wait_for(stopping.wait(), timeout=20)
            except asyncio.TimeoutError:
                pass

    if config.has_db:
        try:
            await db.connect(retries=5, delay=3)
            await bootstrap()
            if role == "node":
                if nid is None:
                    log.error("ROLE=node requires NODE_ID — prefer: python node.py")
                elif not config.api_id or not config.api_hash:
                    log.error("API_ID/API_HASH required for node runner")
                else:
                    runner = NodeRunner(config.api_id, config.api_hash, db, nid)
                    await runner.start()
                    app.state.node_runner = runner  # type: ignore[attr-defined]
            elif role in {"main", "single"}:
                asyncio.create_task(main_cluster_loop(), name="cluster-loop")
                if config.bot_token and config.api_id and config.api_hash:
                    try:
                        hosting = HostingBot(
                            config.api_id, config.api_hash, config.bot_token, db
                        )
                        await hosting.start()
                        app.state.hosting_bot = hosting  # type: ignore[attr-defined]
                        log.info("management bot (OTP login / panelbot) started")
                    except Exception as exc:  # noqa: BLE001
                        log.error("hosting bot failed: %s", exc)
                if nid is not None and config.api_id and config.api_hash:
                    runner = NodeRunner(config.api_id, config.api_hash, db, nid)
                    await runner.start()
                    app.state.node_runner = runner  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001
            log.error("initial database connection failed: %s", exc)
            asyncio.create_task(db_watchdog(db, bootstrap, stopping))
    else:
        log.error("DATABASE_URL is not set — the dashboard runs, the bot cannot persist anything")

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stopping.set)
        except NotImplementedError:
            pass

    log.info("ready ✓  dashboard: http://0.0.0.0:%s  role=%s", config.port, role)
    await stopping.wait()

    log.info("shutting down…")
    server.should_exit = True
    try:
        await asyncio.wait_for(web_task, timeout=10)
    except (asyncio.TimeoutError, asyncio.CancelledError):
        web_task.cancel()
    if runner is not None:
        await runner.stop()
    if hosting is not None:
        await hosting.stop()
    await bot.stop()
    log.info("bye 👋")
    return 0


def main() -> None:
    try:
        sys.exit(asyncio.run(amain()))
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
