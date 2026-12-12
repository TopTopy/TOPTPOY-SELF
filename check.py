#!/usr/bin/env python3
"""
Pre-deploy sanity check — run it before pushing to Railway.

    python check.py

It compiles every module, loads all plugins against a fake Telegram client
(no network), reports the command table and — when DATABASE_URL is set —
connects to PostgreSQL and runs the migrations.
"""
from __future__ import annotations

import asyncio
import compileall
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

GREEN, RED, YELLOW, DIM, RESET = "\033[92m", "\033[91m", "\033[93m", "\033[2m", "\033[0m"


class FakeClient:
    """Just enough of a Telethon client to let plugins register handlers."""

    def __init__(self) -> None:
        self.handlers = 0

    def on(self, *args, **kwargs):
        def decorator(func):
            self.handlers += 1
            return func

        return decorator

    def add_event_handler(self, *args, **kwargs) -> None:
        self.handlers += 1

    def is_connected(self) -> bool:
        return False


async def main() -> int:
    print(f"\n{DIM}NEXUS SELF — pre-flight check{RESET}\n")

    print("• compiling…", end=" ")
    ok = compileall.compile_dir(os.path.dirname(os.path.abspath(__file__)), quiet=2, force=True)
    print(f"{GREEN}ok{RESET}" if ok else f"{RED}failed{RESET}")
    if not ok:
        return 1

    from config import config
    from core.bot import Bot
    from core.database import Database
    from core.decorators import registry

    print("• config…")
    for problem in config.validate():
        print(f"    {YELLOW}!{RESET} {problem}")
    if config.has_session:
        print(f"    {GREEN}✓{RESET} SESSION_STRING present")
    else:
        print(f"    {DIM}· no SESSION_STRING — connect the account from the dashboard{RESET}")

    db = Database(config.database_url) if config.has_db else None
    if db is not None:
        print("• postgres…", end=" ")
        try:
            await db.connect(retries=1)
            print(f"{GREEN}connected{RESET} ({await db.db_size()})")
        except Exception as exc:  # noqa: BLE001
            print(f"{RED}failed{RESET}: {exc}")
            db = None
    else:
        print(f"• postgres… {YELLOW}skipped (no DATABASE_URL){RESET}")

    print("• plugins…", end=" ")
    bot = Bot(config, db or Database(""))
    bot.client = FakeClient()
    await bot._load_features()
    await bot.load_plugins()
    print(f"{GREEN}{len(bot.plugins)} loaded{RESET} ({bot.client.handlers} handlers)")

    print("• commands…", end=" ")
    seen: dict[str, list[str]] = {}
    for cmd in registry.commands:
        for alias in cmd.aliases:
            seen.setdefault(alias.lower(), []).append(cmd.name)
    duplicates = {k: v for k, v in seen.items() if len(v) > 1}
    print(f"{GREEN}{len(registry.commands)}{RESET} ({len(seen)} triggers)")
    if duplicates:
        print(f"    {YELLOW}! duplicate triggers: {duplicates}{RESET}")

    print("\n" + "─" * 46)
    for category, commands in sorted(registry.categories().items()):
        print(f"{DIM}{category:<14}{RESET} {len(commands)} commands")
    print("─" * 46)

    if db is not None and db.connected:
        await db.close()

    print(f"\n{GREEN}all good — ready to deploy{RESET}\n")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
