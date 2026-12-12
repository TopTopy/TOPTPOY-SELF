"""
Saved notes / snippets.  `#name` anywhere in a message sends the note back.
"""
from __future__ import annotations

import re
from typing import Any

from telethon import events

from core.context import CommandError
from core.decorators import command
from core.utils import esc, fa_num

NOTE_RE = re.compile(r"^#([\w\u0600-\u06FF-]{1,40})$")


def setup(bot: Any) -> None:
    @bot.client.on(events.NewMessage(outgoing=True))
    async def note_trigger(event: Any) -> None:
        if event.id in bot._own_set:
            return
        text = (event.raw_text or "").strip()
        match = NOTE_RE.match(text)
        if not match:
            return
        content = await bot.db.note_get(bot.owner_id, match.group(1))
        if content is None:
            return
        sent = await event.reply(content, parse_mode="html", link_preview=False)
        bot.mark_own(sent)


@command("سیو", "save", category="نوت", description="ذخیره متن/ریپلای با اسم")
async def note_save(ctx) -> None:
    if not ctx.args_str:
        raise CommandError("مثال: <code>سیو آدرس</code> (روی پیام ریپلای کن)")
    name = ctx.args[0]
    reply = await ctx.reply_message()
    content = reply.raw_text if reply is not None and reply.raw_text else " ".join(ctx.args[1:])
    if not content:
        raise CommandError("متنی برای ذخیره پیدا نشد.")
    await ctx.bot.db.note_set(ctx.bot.owner_id, name, content)
    await ctx.reply(f"💾 نوت <code>{esc(name)}</code> ذخیره شد.\n<i>بعداً با #{esc(name)} صداش کن.</i>")


@command("نوت", "note", "get", category="نوت", description="خواندن نوت")
async def note_get(ctx) -> None:
    if not ctx.args_str:
        raise CommandError("اسم نوت را بده.")
    name = ctx.args[0]
    content = await ctx.bot.db.note_get(ctx.bot.owner_id, name)
    if content is None:
        raise CommandError(f"نوتی با اسم <code>{esc(name)}</code> نیست.")
    await ctx.reply(content)


@command("حذف نوت", "delnote", category="نوت", description="حذف نوت")
async def note_delete(ctx) -> None:
    if not ctx.args_str:
        raise CommandError("اسم نوت را بده.")
    removed = await ctx.bot.db.note_delete(ctx.bot.owner_id, ctx.args[0])
    await ctx.reply("🗑 حذف شد." if removed else "❓ چنین نوتی نبود.")


@command("لیست نوت", "notes", category="نوت", description="همه نوت‌ها")
async def note_list(ctx) -> None:
    names = await ctx.bot.db.note_list(ctx.bot.owner_id)
    if not names:
        await ctx.reply("📭 نوتی ذخیره نشده.")
        return
    body = "\n".join(f"  ▫️ <code>#{esc(name)}</code>" for name in names)
    await ctx.reply(f"🗂 <b>نوت‌ها</b> ({fa_num(len(names))})\n{body}")
