"""
Hosted selfbot process — one Telegram account.

Started by NodeRunner:
  HOSTED=1 SESSION_STRING=... DATA_DIR=... python hosted.py

Runs the full MeowNexus Bot + plugins for that single user.
Does not start the public dashboard (Node already has its own optional health port).
"""
from __future__ import annotations

import asyncio
import logging
import os
import signal
import sys

import core.logbuffer as logbuffer
from config import Config
from core.bot import Bot, SessionNotAuthorized
from core.database import Database


def setup_logging() -> None:
    level = getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO)
    root = logging.getLogger()
    root.setLevel(level)
    for h in list(root.handlers):
        root.removeHandler(h)
    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)-18s | %(message)s", "%H:%M:%S")
    )
    root.addHandler(stream)
    logbuffer.install(level)
    for noisy in ("telethon", "httpx", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


log = logging.getLogger("nexus.hosted")


async def amain() -> int:
    setup_logging()
    if os.getenv("HOSTED") != "1":
        log.error("hosted.py is only for Node-spawned processes (set HOSTED=1)")
        return 2

    cfg = Config.load()
    # force session from env (Node injects decrypted string)
    cfg.session_string = os.getenv("SESSION_STRING", "").strip()
    if not cfg.session_string:
        log.error("SESSION_STRING missing")
        return 2
    if not cfg.api_id or not cfg.api_hash:
        log.error("API_ID/API_HASH missing")
        return 2

    uid = os.getenv("HOSTED_UID", "?")
    log.info("hosted self starting uid=%s data=%s", uid, os.getenv("DATA_DIR"))

    db = Database(cfg.database_url, 1, 3)
    bot = Bot(cfg, db)
    stopping = asyncio.Event()

    if cfg.has_db:
        try:
            await db.connect(retries=5, delay=2)
        except Exception as exc:  # noqa: BLE001
            log.warning("db connect failed (continuing without shared db): %s", exc)

    try:
        await bot.start()
    except SessionNotAuthorized as exc:
        log.error("session not authorized: %s", exc)
        return 3
    except Exception:
        log.exception("bot start failed")
        return 4

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stopping.set)
        except NotImplementedError:
            pass

    log.info("hosted uid=%s online as %s", uid, getattr(bot.me, "id", None))
    # panel bot (if BOT_TOKEN injected by Node)
    try:
        from core.panel_bot import start_panel_bot
        await start_panel_bot(bot)
    except Exception as exc:  # noqa: BLE001
        log.warning("panel bot: %s", exc)
    await stopping.wait()
    await bot.stop()
    if db.connected:
        await db.close()
    log.info("hosted uid=%s stopped", uid)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(amain()))
    except KeyboardInterrupt:
        sys.exit(0)
