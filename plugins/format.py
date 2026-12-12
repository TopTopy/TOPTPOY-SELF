"""
Auto formatting for outgoing messages + poker (emoji echo).

Supports: bold, italic, strike, underline, code, spoiler, emoji frame.
Global mode applies to every chat; otherwise only chats listed in settings.
"""
from __future__ import annotations

import logging
import re
from typing import Any

from telethon import events
from telethon.tl.types import MessageEntityBold, MessageEntityItalic, MessageEntityStrike
from telethon.tl.types import MessageEntityUnderline, MessageEntityCode, MessageEntitySpoiler

from core.decorators import command
from core.utils import esc

log = logging.getLogger("nexus.format")

# entity constructors that take (offset, length)
_ENTITY_MAP = {
    "fmt_bold": MessageEntityBold,
    "fmt_italic": MessageEntityItalic,
    "fmt_strike": MessageEntityStrike,
    "fmt_underline": MessageEntityUnderline,
    "fmt_code": MessageEntityCode,
    "fmt_spoiler": MessageEntitySpoiler,
}


def _wrap_markdown(text: str, bot: Any) -> str:
    """Fallback markdown wrapping when entities are hard."""
    if bot.feature("fmt_codeblock"):
        return f"```\n{text}\n```"
    if bot.feature("fmt_quote"):
        # simple blockquote style
        lines = text.splitlines() or [text]
        text = "\n".join(f"> {line}" for line in lines)
    if bot.feature("fmt_code"):
        text = f"`{text}`"
    if bot.feature("fmt_spoiler"):
        text = f"||{text}||"
    if bot.feature("fmt_bold"):
        text = f"**{text}**"
    if bot.feature("fmt_italic"):
        text = f"__{text}__"
    if bot.feature("fmt_strike"):
        text = f"~~{text}~~"
    if bot.feature("fmt_underline"):
        text = f"--{text}--"
    return text


async def _should_format(bot: Any, chat_id: int) -> bool:
    if bot.feature("fmt_global"):
        return True
    chats = await bot.db.get_setting("fmt_chats", []) or []
    return str(chat_id) in [str(c) for c in chats]


async def _apply_format(event, bot: Any) -> None:
    if not event.out or not event.message or not event.raw_text:
        return
    if event.message.media or event.fwd_from:
        return
    # skip commands
    text = event.raw_text
    prefix = bot.config.prefix or "."
    if text.startswith(prefix) or text.startswith("/"):
        return
    if not await _should_format(bot, event.chat_id):
        return

    active = [k for k in _ENTITY_MAP if bot.feature(k)]
    frame = bot.feature("fmt_emoji_frame")
    extra = bot.feature("fmt_quote") or bot.feature("fmt_codeblock")
    if not active and not frame and not extra:
        return

    new_text = text
    if frame:
        left = await bot.db.get_setting("fmt_frame_left", "🤍") or "🤍"
        right = await bot.db.get_setting("fmt_frame_right", "🤍") or "🤍"
        new_text = f"{left} {text} {right}"

    # Use markdown edit as simple reliable path
    md = _wrap_markdown(new_text, bot)
    if md != text:
        try:
            await event.edit(md, parse_mode="md")
        except Exception as exc:
            log.debug("format edit failed: %s", exc)


async def _poker_handler(event, bot: Any) -> None:
    if not bot.feature("fmt_poker") or event.out:
        return
    text = (event.raw_text or "").strip()
    # only pure emoji / short reaction-like messages
    if not text or len(text) > 8:
        return
    # crude emoji check
    if re.search(r"[a-zA-Z0-9\u0600-\u06FF]", text):
        return
    try:
        await event.respond(text)
    except Exception:
        pass


@command("بولد روشن", "bold on", category="قالب", description="بولد خروجی")
async def bold_on(ctx):
    await ctx.bot.set_feature("fmt_bold", True)
    await ctx.reply("𝐁 بولد روشن شد.")


@command("بولد خاموش", "bold off", category="قالب", description="خاموش بولد")
async def bold_off(ctx):
    await ctx.bot.set_feature("fmt_bold", False)
    await ctx.reply("بولد خاموش شد.")


@command("کج روشن", "italic on", category="قالب")
async def italic_on(ctx):
    await ctx.bot.set_feature("fmt_italic", True)
    await ctx.reply("𝐼 کج‌نویس روشن شد.")


@command("کج خاموش", "italic off", category="قالب")
async def italic_off(ctx):
    await ctx.bot.set_feature("fmt_italic", False)
    await ctx.reply("کج‌نویس خاموش شد.")


@command("اسپویلر روشن", "spoiler on", category="قالب")
async def spoiler_on(ctx):
    await ctx.bot.set_feature("fmt_spoiler", True)
    await ctx.reply("اسپویلر روشن شد.")


@command("اسپویلر خاموش", "spoiler off", category="قالب")
async def spoiler_off(ctx):
    await ctx.bot.set_feature("fmt_spoiler", False)
    await ctx.reply("اسپویلر خاموش شد.")


@command("نقل قول روشن", "quote on", "نقل‌قول روشن", category="قالب")
async def quote_on(ctx):
    await ctx.bot.set_feature("fmt_quote", True)
    await ctx.reply("❝ نقل‌قول روشن شد.")


@command("نقل قول خاموش", "quote off", "نقل‌قول خاموش", category="قالب")
async def quote_off(ctx):
    await ctx.bot.set_feature("fmt_quote", False)
    await ctx.reply("نقل‌قول خاموش شد.")


@command("کدبلاک روشن", "codeblock on", category="قالب")
async def codeblock_on(ctx):
    await ctx.bot.set_feature("fmt_codeblock", True)
    await ctx.reply("``` کدبلاک روشن شد.")


@command("کدبلاک خاموش", "codeblock off", category="قالب")
async def codeblock_off(ctx):
    await ctx.bot.set_feature("fmt_codeblock", False)
    await ctx.reply("کدبلاک خاموش شد.")


@command("شکلک روشن", "frame on", category="قالب")
async def frame_on(ctx):
    await ctx.bot.set_feature("fmt_emoji_frame", True)
    await ctx.reply("🤍 شکلک (قاب) روشن شد. با `.تنظیم شکلک 🔥-🔥` عوض کن.")


@command("شکلک خاموش", "frame off", category="قالب")
async def frame_off(ctx):
    await ctx.bot.set_feature("fmt_emoji_frame", False)
    await ctx.reply("شکلک خاموش شد.")


@command("تنظیم شکلک", "set frame", category="قالب", usage=".تنظیم شکلک 🤍-🤍")
async def set_frame(ctx):
    arg = (ctx.args or "").strip()
    if "-" in arg:
        left, right = arg.split("-", 1)
        await ctx.bot.db.set_setting("fmt_frame_left", left.strip() or "🤍")
        await ctx.bot.db.set_setting("fmt_frame_right", right.strip() or "🤍")
        await ctx.reply(f"قاب تنظیم شد: {left.strip()} ... {right.strip()}")
    else:
        await ctx.reply("فرمت: `.تنظیم شکلک 🔥-🔥`")


@command("پوکر روشن", "poker on", category="قالب")
async def poker_on(ctx):
    await ctx.bot.set_feature("fmt_poker", True)
    await ctx.reply("😐 پوکر روشن شد (تکرار ایموجی طرف مقابل).")


@command("پوکر خاموش", "poker off", category="قالب")
async def poker_off(ctx):
    await ctx.bot.set_feature("fmt_poker", False)
    await ctx.reply("پوکر خاموش شد.")


@command("قالب همگانی روشن", "fmt global on", category="قالب")
async def global_on(ctx):
    await ctx.bot.set_feature("fmt_global", True)
    await ctx.reply("🌐 قالب روی همه چت‌ها اعمال می‌شود.")


@command("قالب همگانی خاموش", "fmt global off", category="قالب")
async def global_off(ctx):
    await ctx.bot.set_feature("fmt_global", False)
    await ctx.reply("قالب همگانی خاموش شد (فقط چت‌های ثبت‌شده).")


@command("قالب اینجا", "fmt here", category="قالب", description="فعال‌سازی قالب فقط در این چت")
async def fmt_here(ctx):
    chats = list(await ctx.bot.db.get_setting("fmt_chats", []) or [])
    cid = str(ctx.chat_id)
    if cid not in chats:
        chats.append(cid)
        await ctx.bot.db.set_setting("fmt_chats", chats)
    await ctx.reply("✅ قالب برای این چت فعال شد.")


def setup(bot: Any) -> None:
    client = bot.client
    if not client:
        return

    @client.on(events.NewMessage(outgoing=True))
    async def _out(event):
        try:
            await _apply_format(event, bot)
        except Exception as exc:
            log.debug("format: %s", exc)

    @client.on(events.NewMessage(incoming=True))
    async def _in(event):
        try:
            await _poker_handler(event, bot)
        except Exception:
            pass

    log.info("format plugin loaded")
