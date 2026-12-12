"""
Bot core: Telethon client, plugin loader, command dispatcher, background jobs.

One process runs everything: the userbot, the scheduler and the web dashboard.
"""
from __future__ import annotations

import asyncio
import importlib
import logging
import os
import pkgutil
import sys
import time
import traceback
from collections import deque
from pathlib import Path
from typing import Any, Awaitable, Callable, Optional

from telethon import TelegramClient, events
from telethon.errors import FloodWaitError, RPCError
from telethon.sessions import StringSession
from telethon.tl.functions.account import UpdateStatusRequest

from . import __version__
from .context import CommandError, Context
from .database import Database
from .decorators import Command, registry
from .features import FEATURE_MAP, defaults as feature_defaults
from .utils import chunks, esc, uptime_str

log = logging.getLogger("nexus.bot")

PLUGIN_DIR = Path(__file__).resolve().parent.parent / "plugins"


class SessionNotAuthorized(RuntimeError):
    """SESSION_STRING is missing / expired / revoked."""


class Job:
    __slots__ = ("name", "func", "interval", "last", "running")

    def __init__(self, name: str, func: Callable[[], Awaitable[None]], interval: float) -> None:
        self.name = name
        self.func = func
        self.interval = interval
        self.last = 0.0
        self.running = False


class Bot:
    def __init__(self, config: Any, db: Database) -> None:
        self.config = config
        self.db = db
        self.client: Optional[TelegramClient] = None
        self.me: Any = None
        self.owner_id: int = int(config.owner_id or 0)
        self.started_at: float = time.time()
        self.plugins: list[str] = []
        self.jobs: list[Job] = []
        self._features: dict[str, bool] = feature_defaults()
        self._own_ids: deque[int] = deque(maxlen=800)
        self._own_set: set[int] = set()
        self._own_deleted: deque[int] = deque(maxlen=500)
        self._own_deleted_set: set[int] = set()
        self._cooldowns: dict[str, float] = {}
        self._triggers: list[str] = []
        self._stopping = False
        self._tick_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self.panel_bot = None
        self.panel_username: str = ""

    # ================================================================== setup
    async def start(self) -> None:
        if self.client is not None:
            log.warning("start() called twice — ignoring")
            return

        session_string = self.config.session_string
        if not session_string and self.db.connected:
            session_string = await self.db.get_setting("session_string", "") or ""
        if not session_string:
            raise SessionNotAuthorized("SESSION_STRING is empty")

        try:
            session = StringSession(session_string)
        except Exception as exc:  # noqa: BLE001
            raise SessionNotAuthorized(f"invalid SESSION_STRING: {exc}") from exc

        self.client = TelegramClient(
            session,
            self.config.api_id,
            self.config.api_hash,
            connection_retries=None,
            request_retries=5,
            retry_delay=2,
            auto_reconnect=self.config.auto_reconnect,
            flood_sleep_threshold=120,
            device_model="Nexus Self",
            system_version="Railway",
            app_version=__version__,
            lang_code="fa",
            system_lang_code="fa",
        )
        await self.client.connect()

        if not await self.client.is_user_authorized():
            await self.client.disconnect()
            raise SessionNotAuthorized("session is not authorized (revoked or wrong)")

        self.me = await self.client.get_me()
        if not self.owner_id:
            self.owner_id = int(self.me.id)
        log.info("logged in as %s (id=%s)", self.me.first_name, self.me.id)

        await self._load_features()
        await self.load_plugins()
        self._install_handlers()
        self._start_jobs()
        try:
            from core.panel_bot import start_panel_bot
            await start_panel_bot(self)
        except Exception as _pb_exc:  # noqa: BLE001
            log.warning("panel bot: %s", _pb_exc)
        self._start_tick_loop()

        if self.config.startup_notice:
            await self.notify(
                "🚀 <b>NEXUS SELF</b> روشن شد\n"
                f"▫️ نسخه: <code>{__version__}</code>\n"
                f"▫️ اکانت: {esc(self.me.first_name)} <code>{self.me.id}</code>\n"
                f"▫️ پلاگین: <b>{len(self.plugins)}</b> | دستور: <b>{len(registry.commands)}</b>\n"
                f"▫️ دیتابیس: {'متصل ✅' if self.db.connected else 'قطع ❌'}\n"
                "📋 منو: <code>پنل</code>"
            )

    async def _load_features(self) -> None:
        stored = await self.db.get_setting("features", {})
        merged = feature_defaults()
        if isinstance(stored, dict):
            for key, value in stored.items():
                if key in merged:
                    merged[key] = bool(value)
        self._features = merged

    def _install_handlers(self) -> None:
        assert self.client is not None
        self.client.add_event_handler(self._on_message, events.NewMessage())
        log.info("dispatcher installed")

    async def load_plugins(self) -> None:
        if not PLUGIN_DIR.exists():
            log.warning("plugin directory not found: %s", PLUGIN_DIR)
            return

        for info in sorted(pkgutil.iter_modules([str(PLUGIN_DIR)]), key=lambda m: m.name):
            if info.name.startswith("_"):
                continue
            module_name = f"plugins.{info.name}"
            try:
                module = importlib.import_module(module_name)
                setup = getattr(module, "setup", None)
                if setup is not None:
                    result = setup(self)
                    if asyncio.iscoroutine(result):
                        await result
                self.plugins.append(info.name)
                log.info("plugin loaded: %s", info.name)
            except Exception:  # noqa: BLE001 - one broken plugin must not kill the bot
                log.error("plugin failed: %s\n%s", module_name, traceback.format_exc())

        self._triggers = sorted(registry.by_trigger.keys(), key=len, reverse=True)
        log.info("%s plugins, %s commands", len(self.plugins), len(registry.commands))

    # ================================================================ helpers
    def feature(self, key: str) -> bool:
        return bool(self._features.get(key, False))

    async def set_feature(self, key: str, value: bool) -> bool:
        if key not in FEATURE_MAP:
            return False
        self._features[key] = bool(value)
        await self.db.set_setting("features", dict(self._features))
        return True

    async def toggle_feature(self, key: str) -> bool:
        new_value = not self.feature(key)
        await self.set_feature(key, new_value)
        return new_value

    def is_owner(self, user_id: int) -> bool:
        return int(user_id) in ({self.owner_id} | set(self.config.sudo_ids))

    def mark_own(self, message: Any) -> None:
        try:
            msg_id = int(getattr(message, "id", 0))
        except Exception:  # noqa: BLE001
            return
        if not msg_id:
            return
        if len(self._own_ids) == self._own_ids.maxlen:
            oldest = self._own_ids[0]
            self._own_set.discard(oldest)
        self._own_ids.append(msg_id)
        self._own_set.add(msg_id)

    def mark_deleted(self, message_id: Any) -> None:
        """Remember messages we deleted on purpose so anti-delete stays quiet."""
        try:
            msg_id = int(message_id)
        except (TypeError, ValueError):
            return
        if len(self._own_deleted) == self._own_deleted.maxlen:
            self._own_deleted_set.discard(self._own_deleted[0])
        self._own_deleted.append(msg_id)
        self._own_deleted_set.add(msg_id)

    def add_interval(
        self, name: str, func: Callable[[], Awaitable[None]], seconds: float, run_now: bool = False
    ) -> None:
        job = Job(name, func, seconds)
        if run_now:
            job.last = 0.0
        self.jobs.append(job)

    def _start_jobs(self) -> None:
        # Housekeeping jobs that every deployment needs.
        self.add_interval("scheduled_messages", self._flush_scheduled, 20, run_now=True)
        self.add_interval("connection_guard", self._guard_connection, 120, run_now=False)

    async def _guard_connection(self) -> None:
        """Telethon reconnects on its own; this is the belt-and-braces check."""
        if self.client is None or self._stopping:
            return
        if self.client.is_connected():
            return
        log.warning("client is offline — reconnecting…")
        try:
            await self.client.connect()
            if not await self.client.is_user_authorized():
                log.error("session is no longer authorized (revoked?)")
                return
            log.info("reconnected ✓")
        except Exception as exc:  # noqa: BLE001
            log.error("reconnect failed: %s", exc)

    def _start_tick_loop(self) -> None:
        self._tick_task = asyncio.create_task(self._tick(), name="nexus-tick")

    async def _tick(self) -> None:
        while not self._stopping:
            now_mono = time.monotonic()
            for job in list(self.jobs):
                if job.running or (now_mono - job.last) < job.interval:
                    continue
                job.last = now_mono
                job.running = True
                asyncio.create_task(self._run_job(job))
            await asyncio.sleep(1.0)

    async def _run_job(self, job: Job) -> None:
        try:
            await job.func()
        except FloodWaitError as exc:
            log.warning("job %s flood wait %ss", job.name, exc.seconds)
            await asyncio.sleep(exc.seconds)
        except Exception:  # noqa: BLE001
            log.error("job %s failed\n%s", job.name, traceback.format_exc())
        finally:
            job.running = False

    async def _flush_scheduled(self) -> None:
        if not self.db.connected:
            return
        for row in await self.db.schedule_due():
            try:
                sent = await self.client.send_message(row["chat_id"], row["body"], parse_mode="html")
                self.mark_own(sent)
            except Exception as exc:  # noqa: BLE001
                log.warning("scheduled #%s failed: %s", row["id"], exc)
            finally:
                await self.db.schedule_mark(row["id"])

    async def notify(self, text: str) -> None:
        """Send a message to Saved Messages (best effort)."""
        if not self.client:
            return
        try:
            sent = await self.client.send_message("me", text, parse_mode="html", link_preview=False)
            self.mark_own(sent)
        except Exception as exc:  # noqa: BLE001
            log.warning("notify failed: %s", exc)

    async def log_event(self, text: str) -> None:
        if not self.config.log_channel or not self.client:
            return
        try:
            sent = await self.client.send_message(
                self.config.log_channel, text, parse_mode="html", link_preview=False
            )
            self.mark_own(sent)
        except Exception as exc:  # noqa: BLE001
            log.warning("log channel failed: %s", exc)

    def uptime(self) -> str:
        return uptime_str(time.time() - self.started_at)

    # ============================================================= dispatcher
    def parse(self, text: str) -> tuple[Optional[Command], list[str], str]:
        stripped = (text or "").strip()
        if not stripped:
            return None, [], ""

        prefixes = {".", "/", "!", self.config.prefix}
        for prefix in prefixes:
            if prefix and stripped.startswith(prefix) and len(stripped) > len(prefix):
                body = stripped[len(prefix):].lstrip()
                head, _, rest = body.partition(" ")
                cmd = registry.lookup(head)
                if cmd:
                    return cmd, rest.split(), rest.strip()

        lowered = stripped.lower()
        for trigger in self._triggers:
            if lowered == trigger:
                return registry.lookup(trigger), [], ""
            if lowered.startswith(trigger + " "):
                rest = stripped[len(trigger):].strip()
                return registry.lookup(trigger), rest.split(), rest
        return None, [], ""

    async def _on_message(self, event: Any) -> None:
        if self._stopping:
            return
        if event.id in self._own_set:
            return
        if not event.raw_text:
            return

        # Our own messages (any device) always count; other people only when
        # they are listed in SUDO_IDS.
        if event.outgoing:
            if event.sender_id and not self.is_owner(event.sender_id):
                return
        elif not event.sender_id or int(event.sender_id) not in self.config.sudo_ids:
            return

        cmd, args, rest = self.parse(event.raw_text)
        if cmd is None:
            return

        # cooldown per command
        if cmd.cooldown:
            last = self._cooldowns.get(cmd.name, 0.0)
            if time.monotonic() - last < cmd.cooldown:
                return
            self._cooldowns[cmd.name] = time.monotonic()

        ctx = Context(self, event, cmd, args, rest)
        asyncio.create_task(self._run_command(ctx))

    async def _run_command(self, ctx: Context) -> None:
        cmd = ctx.command
        started = time.perf_counter()
        try:
            await cmd.func(ctx)
            elapsed = (time.perf_counter() - started) * 1000
            log.info("✓ %s (%.0fms) %s", cmd.name, elapsed, ctx.describe())
            if self.db.connected:
                await self.db.log_command(cmd.name)
                await self.db.bump("commands")
        except CommandError as exc:
            try:
                await ctx.reply(f"⚠️ {exc}")
            except Exception:  # noqa: BLE001
                pass
        except FloodWaitError as exc:
            log.warning("flood wait %ss on %s", exc.seconds, cmd.name)
            await asyncio.sleep(min(exc.seconds, 300))
        except RPCError as exc:
            log.warning("rpc error on %s: %s", cmd.name, exc)
            try:
                await ctx.reply(f"❌ خطای تلگرام: <code>{esc(exc)}</code>")
            except Exception:  # noqa: BLE001
                pass
        except Exception as exc:  # noqa: BLE001
            log.error("command %s crashed\n%s", cmd.name, traceback.format_exc())
            try:
                await ctx.reply(f"💥 خطا در <code>{cmd.name}</code>:\n<code>{esc(exc)}</code>")
            except Exception:  # noqa: BLE001
                pass

    # ================================================================== stop
    async def stop(self) -> None:
        self._stopping = True
        if self._tick_task:
            self._tick_task.cancel()
            try:
                await self._tick_task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        if getattr(self, "panel_bot", None):
            try:
                await self.panel_bot.disconnect()
            except Exception:  # noqa: BLE001
                pass
            self.panel_bot = None
        if self.client:
            try:
                await self.client(UpdateStatusRequest(offline=True))
            except Exception:  # noqa: BLE001
                pass
            try:
                await self.client.disconnect()
            except Exception:  # noqa: BLE001
                pass
        await self.db.close()
        log.info("bot stopped")

    async def restart_process(self, delay: float = 1.0) -> None:
        await asyncio.sleep(delay)
        log.info("restarting process…")
        entry = str(Path(__file__).resolve().parent.parent / "main.py")
        try:
            await self.stop()
        finally:
            os.execv(sys.executable, [sys.executable, "-u", entry])

    # ============================================================== long text
    async def send_long(self, ctx: Context, text: str) -> None:
        for part in chunks(text):
            await ctx.respond(part)
