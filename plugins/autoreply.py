"""
Auto-responder: per-chat keyword filters + a "secretary" for private chats.
"""
from __future__ import annotations

import time
from typing import Any

from telethon import events

from core.context import CommandError
from core.decorators import command
from core.utils import esc, fa_num, truncate

_secretary_cooldown: dict[int, float] = {}
SECRETARY_COOLDOWN = 900


def setup(bot: Any) -> None:
    @bot.client.on(events.NewMessage(incoming=True))
    async def responder(event: Any) -> None:
        if not event.raw_text:
            return
        if event.sender_id and bot.is_owner(event.sender_id):
            return
        if getattr(event.sender, "bot", False):
            return

        # 1) keyword filters work in every chat
        reply = await bot.db.filter_lookup(event.chat_id, event.raw_text)
        if reply:
            try:
                sent = await event.reply(reply, parse_mode="html", link_preview=False)
                bot.mark_own(sent)
            except Exception:  # noqa: BLE001
                pass
            return

        # 2) secretary only answers private chats
        if not event.is_private or not bot.feature("secretary"):
            return
        last = _secretary_cooldown.get(event.sender_id or 0, 0.0)
        if time.monotonic() - last < SECRETARY_COOLDOWN:
            return
        _secretary_cooldown[event.sender_id or 0] = time.monotonic()

        template = await bot.db.get_setting(
            "secretary_text",
            "سلام 👋 الان نیستم. پیامت را دیدم، در اولین فرصت جواب می‌دهم.",
        )
        try:
            sent = await event.reply(template, parse_mode="html", link_preview=False)
            bot.mark_own(sent)
        except Exception:  # noqa: BLE001
            pass


@command("فیلتر", "filter", category="اتوماسیون", description="پاسخ خودکار: فیلتر کلمه | پاسخ")
async def filter_add(ctx) -> None:
    raw = ctx.args_str
    if not raw:
        raise CommandError("مثال: <code>فیلتر سلام | سلام علیکم</code>")
    if "|" in raw:
        keyword, response = [part.strip() for part in raw.split("|", 1)]
    else:
        reply = await ctx.reply_message()
        if reply is None or not reply.raw_text:
            raise CommandError("یا از <code>|</code> استفاده کن یا روی پیام پاسخ ریپلای کن.")
        keyword, response = raw.strip(), reply.raw_text
    if not keyword or not response:
        raise CommandError("کلیدواژه و پاسخ نمی‌توانند خالی باشند.")
    await ctx.bot.db.filter_add(ctx.chat_id, keyword, response)
    await ctx.reply(
        f"✅ فیلتر ثبت شد.\n🔑 <code>{esc(keyword)}</code>\n💬 {esc(truncate(response, 80))}"
    )


@command("حذف فیلتر", "delfilter", "unfilter", category="اتوماسیون", description="حذف فیلتر")
async def filter_del(ctx) -> None:
    if not ctx.args_str:
        raise CommandError("کلیدواژه را بده.")
    removed = await ctx.bot.db.filter_delete(ctx.chat_id, ctx.args_str)
    await ctx.reply("🗑 حذف شد." if removed else "❓ چنین فیلتری نبود.")


@command("لیست فیلتر", "filters", category="اتوماسیون", description="فیلترهای این چت")
async def filter_list(ctx) -> None:
    rows = await ctx.bot.db.filter_list(ctx.chat_id)
    if not rows:
        await ctx.reply("📭 فیلتری برای این چت ثبت نشده.")
        return
    lines = [f"🎛 <b>فیلترهای این چت</b> ({fa_num(len(rows))})", "━━━━━━━━━━━━━━━━━━"]
    for row in rows:
        lines.append(
            f"🔑 <code>{esc(row['keyword'])}</code>\n    ↳ {esc(truncate(row['reply'], 70))}"
        )
    await ctx.reply("\n".join(lines))


@command("منشی روشن", "secretary on", category="اتوماسیون", description="پاسخ خودکار به پیوی")
async def secretary_on(ctx) -> None:
    await ctx.bot.set_feature("secretary", True)
    await ctx.reply("🤵 منشی روشن شد. هر پیوی جدید پاسخ خودکار می‌گیرد.")


@command("منشی خاموش", "secretary off", category="اتوماسیون", description="خاموش کردن منشی")
async def secretary_off(ctx) -> None:
    await ctx.bot.set_feature("secretary", False)
    await ctx.reply("🤵 منشی خاموش شد.")


@command("متن منشی", "secretarytext", category="اتوماسیون", description="تغییر متن منشی")
async def secretary_text(ctx) -> None:
    if not ctx.args_str:
        current = await ctx.bot.db.get_setting("secretary_text", "")
        await ctx.reply(f"📝 متن فعلی:\n<code>{esc(current)}</code>")
        return
    await ctx.bot.db.set_setting("secretary_text", ctx.args_str)
    await ctx.reply("✅ متن منشی ذخیره شد.")
