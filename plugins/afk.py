"""AFK mode — auto-answer while you are away."""
from __future__ import annotations

import time
from typing import Any

from telethon import events

from core.decorators import command
from core.utils import esc, human_delta, now

_reply_cooldown: dict[int, float] = {}
COOLDOWN = 600  # one auto-answer per chat every 10 minutes


def setup(bot: Any) -> None:
    @bot.client.on(events.NewMessage(incoming=True))
    async def auto_reply(event: Any) -> None:
        if not event.raw_text:
            return
        if event.sender_id == bot.owner_id or (event.sender_id and bot.is_owner(event.sender_id)):
            return
        if getattr(event.sender, "bot", False):
            return

        state = await bot.db.afk_get(bot.owner_id)
        if state is None:
            return

        is_private = bool(event.is_private)
        mentioned = bool(event.mentioned)
        if not is_private and not mentioned:
            return

        last = _reply_cooldown.get(event.chat_id, 0.0)
        if time.monotonic() - last < COOLDOWN:
            return
        _reply_cooldown[event.chat_id] = time.monotonic()

        reason = state["reason"] or "دسترسی ندارم"
        since = state["since"]
        away_for = human_delta(now() - since) if since else "چند لحظه"
        text = (
            "🌙 <b>الان در دسترس نیستم</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"📝 {esc(reason)}\n"
            f"⏱ مدت: <b>{away_for}</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "<i>پیامت را می‌بینم، بعداً جواب می‌دهم.</i>"
        )
        try:
            sent = await event.reply(text, parse_mode="html", link_preview=False)
            bot.mark_own(sent)
        except Exception:  # noqa: BLE001
            pass


@command("afk", "بروم", "دور از رایانه", "غایب", category="اتوماسیون",
         description="حالت غایب با پاسخ خودکار")
async def afk_on(ctx) -> None:
    reason = ctx.args_str or "دسترسی ندارم"
    await ctx.bot.db.afk_set(ctx.sender_id, reason[:120])
    await ctx.reply(
        "🌙 حالت AFK روشن شد.\n"
        f"📝 دلیل: <b>{esc(reason[:120])}</b>\n"
        "<i>هر کسی پیام بدهد، پاسخ خودکار می‌گیرد.</i>"
    )


@command("back", "برگشتم", "حاضر", category="اتوماسیون", description="خروج از حالت غایب")
async def afk_off(ctx) -> None:
    since = await ctx.bot.db.afk_clear(ctx.sender_id)
    if since is None:
        await ctx.reply("ℹ️ در حالت AFK نبودی.")
        return
    await ctx.reply(f"👋 برگشتی! مدت غیبت: <b>{human_delta(now() - since)}</b>")


@command("وضعیت من", "myafk", category="اتوماسیون", description="وضعیت AFK فعلی")
async def afk_status(ctx) -> None:
    state = await ctx.bot.db.afk_get(ctx.sender_id)
    if state is None:
        await ctx.reply("🟢 در دسترس هستی.")
        return
    await ctx.reply(
        "🌙 AFK هستی\n"
        f"📝 {esc(state['reason'] or '—')}\n"
        f"⏱ {human_delta(now() - state['since'])}"
    )
