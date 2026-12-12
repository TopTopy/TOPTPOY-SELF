"""Scheduled / delayed messages (reminders)."""
from __future__ import annotations

import re
from datetime import timedelta

from core.context import CommandError
from core.decorators import command
from core.utils import clock_str, esc, fa_num, human_delta, jalali_date, now, parse_duration

# matches a duration written at the very start of the text:
# "10m", "1h30m", "2 ساعت", "1 روز و..." (the "و" is treated as a separator)
_DURATION_HEAD = re.compile(
    r"^\s*((?:\d+\s*(?:d|day|days|روز|h|hour|hours|ساعت|m|min|mins|دقیقه|s|sec|secs|ثانیه)\s*)+)",
    re.IGNORECASE,
)


def _split_duration(raw: str) -> tuple[int, str]:
    """'1h coffee' -> (3600, 'coffee'); '10 دقیقه چای' -> (600, 'چای')."""
    raw = (raw or "").strip()
    if not raw:
        raise CommandError("مثال: <code>یادآور 10m چای</code>")

    match = _DURATION_HEAD.match(raw)
    if match:
        seconds = parse_duration(match.group(1))
        if seconds:
            return seconds, raw[match.end():].strip()

    # bare number = minutes: "یادآور 30 جلسه"
    parts = raw.split(None, 1)
    if parts and parts[0].isdigit():
        return int(parts[0]) * 60, (parts[1] if len(parts) > 1 else "").strip()

    raise CommandError("زمان را درست بده. مثال: <code>یادآور 30m جلسه</code>")


@command("یادآور", "remind", "reminder", category="زمان‌بندی", description="یادآور زمان‌دار")
async def remind_cmd(ctx) -> None:
    seconds, text = _split_duration(ctx.args_str)
    if not text:
        reply = await ctx.reply_message()
        text = reply.raw_text if reply is not None and reply.raw_text else "یادآوری!"
    run_at = now(ctx.bot.config.timezone) + timedelta(seconds=seconds)
    job_id = await ctx.bot.db.schedule_add(ctx.chat_id, text, run_at)
    await ctx.reply(
        "⏰ <b>یادآور ثبت شد</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"🆔 <code>#{fa_num(job_id)}</code>\n"
        f"📝 {esc(text[:200])}\n"
        f"⏱ بعد از <b>{human_delta(seconds)}</b>\n"
        f"📅 {jalali_date(run_at)} — {clock_str(run_at)}"
    )


@command("یادآورها", "reminders", "scheduled", category="زمان‌بندی", description="لیست یادآورها")
async def list_reminders(ctx) -> None:
    rows = await ctx.bot.db.schedule_pending(ctx.chat_id)
    if not rows:
        await ctx.reply("📭 یادآوری در این چت نداری.")
        return
    lines = [f"⏰ <b>یادآورهای این چت</b> ({fa_num(len(rows))})", "━━━━━━━━━━━━━━━━━━"]
    for row in rows:
        lines.append(
            f"  ▫️ <code>#{fa_num(row['id'])}</code> — {esc(row['body'][:50])}\n"
            f"      {jalali_date(row['run_at'])} · {clock_str(row['run_at'])}"
        )
    await ctx.reply("\n".join(lines))


@command("حذف یادآور", "delreminder", category="زمان‌بندی", description="لغو یادآور با آیدی")
async def cancel_reminder(ctx) -> None:
    if not ctx.args or not ctx.args[0].lstrip("#").isdigit():
        raise CommandError("آیدی یادآور را بده. مثال: <code>حذف یادآور 3</code>")
    job_id = int(ctx.args[0].lstrip("#"))
    removed = await ctx.bot.db.schedule_cancel(job_id, ctx.chat_id)
    await ctx.reply("🗑 لغو شد." if removed else "❓ چنین یادآوری نبود.")
