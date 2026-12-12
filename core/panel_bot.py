"""
Panel bot bridge — when BOT_TOKEN is set (hosted or owner helper):

- Starts a Telegram bot client next to the userbot
- Serves inline results for query "panel" / "پنل"
- Handles the same nx:* callback buttons as plugins/panel.py
- Only the hosted owner (userbot me.id) can open/use it

Shared NODE_PANEL_TOKEN: if SHARED_PANEL=1, skip starting here
(only one process can own a bot token; use personal /panelbot instead).
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Optional

from telethon import TelegramClient, events
from telethon.tl.custom import Button
from telethon.tl.types import InputBotInlineMessageText, InputBotInlineResult

log = logging.getLogger("nexus.panel_bot")


async def start_panel_bot(bot: Any) -> Optional[TelegramClient]:
    token = (os.getenv("BOT_TOKEN") or getattr(bot.config, "bot_token", "") or "").strip()
    if not token:
        log.info("BOT_TOKEN not set → inline panel bot disabled")
        return None

    if os.getenv("SHARED_PANEL", "").strip() in {"1", "true", "yes", "on"}:
        # Many hosted processes would fight over one bot session.
        log.warning(
            "SHARED_PANEL=1: not binding panel bot inside hosted process "
            "(use personal /panelbot TOKEN for stable inline panel)"
        )
        return None

    api_id = bot.config.api_id
    api_hash = bot.config.api_hash
    data_dir = Path(os.getenv("DATA_DIR", "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    session_path = str(data_dir / "panel_bot")

    client = TelegramClient(session_path, api_id, api_hash)
    try:
        await client.start(bot_token=token)
    except Exception as exc:
        log.error("panel bot start failed: %s", exp := exc)
        return None

    me = await client.get_me()
    username = (me.username or "").lstrip("@")
    bot.panel_bot = client
    bot.panel_username = username
    log.info("panel bot online @%s (owner=%s)", username, bot.owner_id)

    # Import views from panel plugin (same keyboards)
    from plugins import panel as panel_mod

    owner_id = int(bot.owner_id or 0)

    @client.on(events.InlineQuery)
    async def on_inline(event: Any) -> None:
        if owner_id and event.sender_id != owner_id:
            await event.answer([], switch_pm="فقط مالک سلف", switch_pm_param="start")
            return
        q = (event.text or "").strip().lower()
        if q and not any(x in q for x in ("panel", "پنل", "menu", "nx")):
            await event.answer([])
            return
        try:
            text, rows = await panel_mod._main_view(bot)
        except Exception as exc:
            log.exception("panel view failed: %s", exc)
            await event.answer([])
            return
        # Telethon inline builder
        builder = event.builder
        try:
            result = builder.article(
                title="⚙️ NEXUS Control Panel",
                description="باز کردن پنل کنترل سلف",
                text=text,
                buttons=rows,
                parse_mode="html",
                link_preview=False,
            )
            await event.answer([result], cache_time=1, private=True)
        except Exception:
            log.exception("inline answer failed")
            await event.answer([])

    @client.on(events.CallbackQuery(pattern=rb"^nx:"))
    async def on_cb(event: Any) -> None:
        if owner_id and event.sender_id != owner_id:
            await event.answer("فقط مالک سلف.", alert=True)
            return
        data = event.data.decode()
        parts = data.split(":")
        action = parts[1] if len(parts) > 1 else "m"

        if action == "close":
            await event.answer("بسته شد")
            try:
                await event.delete()
            except Exception:
                pass
            return

        await event.answer()
        try:
            if action == "g" and len(parts) > 2:
                text, buttons = await panel_mod._group_view(bot, parts[2])
            elif action == "t" and len(parts) > 2:
                key = parts[2]
                await bot.toggle_feature(key)
                from core.features import FEATURE_MAP
                feature = FEATURE_MAP.get(key)
                text, buttons = await panel_mod._group_view(
                    bot, feature.group if feature else "profile"
                )
            elif action == "stats":
                text, buttons = await panel_mod._stats_view(bot)
            elif action == "help":
                text, buttons = await panel_mod._help_view(bot)
            elif action == "h":
                text, buttons = panel_mod._help_page(int(parts[2]) if len(parts) > 2 else 0)
            else:
                text, buttons = await panel_mod._main_view(bot)
            await event.edit(text, buttons=buttons, parse_mode="html", link_preview=False)
        except Exception:
            # message not modified, etc.
            pass

    @client.on(events.NewMessage(pattern=r"^/(start|panel|پنل)"))
    async def on_start(event: Any) -> None:
        if owner_id and event.sender_id != owner_id:
            await event.respond("این ربات پنل سلف شخص دیگری است.")
            return
        text, buttons = await panel_mod._main_view(bot)
        await event.respond(text, buttons=buttons, parse_mode="html", link_preview=False)

    return client


async def open_panel_inline(bot: Any, event_or_ctx: Any) -> bool:
    """
    Try to open panel via inline query to panel bot (TOP TOPY style).
    Returns True if sent, False to fall back to normal reply buttons.
    """
    username = getattr(bot, "panel_username", None) or os.getenv("BOT_USERNAME", "").lstrip("@")
    client = bot.client
    if not username or not client:
        return False
    try:
        results = await client.inline_query(username, "panel")
        if not results:
            return False
        # Prefer reply in same chat
        chat = None
        reply_to = None
        if hasattr(event_or_ctx, "event"):
            ev = event_or_ctx.event
            chat = ev.chat_id
            reply_to = ev.id
        elif hasattr(event_or_ctx, "chat_id"):
            chat = event_or_ctx.chat_id
        await results[0].click(chat, reply_to=reply_to)
        return True
    except Exception as exc:
        log.info("inline panel open failed: %s", exc)
        return False
