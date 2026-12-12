"""Core commands: health, identity, diagnostics, maintenance."""
from __future__ import annotations

import asyncio
import json
import os
import platform
import tempfile
import time
from datetime import datetime, timezone

from telethon import functions
from telethon.tl.functions.users import GetFullUserRequest

from core import __version__
from core import logbuffer
from core.context import CommandError, entity_kind
from core.decorators import command, registry
from core.utils import (
    clock_str,
    display_name,
    esc,
    fa_num,
    format_bytes,
    jalali_long,
    now,
    truncate,
    weekday_fa,
)


@command("پینگ", "ping", "سرعت", category="هسته", description="تست سرعت و سلامت اتصال")
async def ping(ctx) -> None:
    started = time.perf_counter()
    me = await ctx.client.get_me()
    latency = (time.perf_counter() - started) * 1000
    db_started = time.perf_counter()
    await ctx.bot.db.fetchval("SELECT 1")
    db_latency = (time.perf_counter() - db_started) * 1000

    icon = "🟢" if latency < 400 else "🟡" if latency < 900 else "🔴"
    await ctx.reply(
        f"{icon} <b>PONG</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"📡 تلگرام: <code>{latency:.0f} ms</code>\n"
        f"🗄 دیتابیس: <code>{db_latency:.0f} ms</code>\n"
        f"⏱ آپتایم: <code>{ctx.bot.uptime()}</code>\n"
        f"🖥 سرور: <code>{platform.system()} {platform.release()}</code>\n"
        f"🐍 پایتون: <code>{platform.python_version()}</code>\n"
        f"👤 اکانت: {esc(me.first_name)} <code>{me.id}</code>"
    )


@command("آپتایم", "uptime", category="هسته", description="مدت زمان روشن بودن ربات")
async def uptime_cmd(ctx) -> None:
    await ctx.reply(f"⏱ ربات <b>{ctx.bot.uptime()}</b> است که روشن مانده.")


@command("ورژن", "version", category="هسته", description="نسخه ربات")
async def version_cmd(ctx) -> None:
    await ctx.reply(
        f"🧬 <b>NEXUS SELF</b> v{__version__}\n"
        f"🔌 پلاگین: <b>{fa_num(len(ctx.bot.plugins))}</b>\n"
        f"⌨️ دستور: <b>{fa_num(len(registry.commands))}</b>"
    )


@command("ریستارت", "restart", "ریس", category="هسته", description="ری‌استارت کامل پروسه")
async def restart_cmd(ctx) -> None:
    await ctx.reply("♻️ در حال ری‌استارت… چند ثانیه صبر کن.")
    asyncio.create_task(ctx.bot.restart_process(1.5))


@command("پلاگین", "plugins", "ماژول", category="هسته", description="لیست پلاگین‌های لودشده")
async def plugins_cmd(ctx) -> None:
    loaded = ctx.bot.plugins
    text = (
        "🔌 <b>پلاگین‌های فعال</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        + "\n".join(f"  ✅ <code>{esc(name)}</code>" for name in loaded)
        + f"\n\n📦 مجموع: <b>{fa_num(len(loaded))}</b>"
    )
    await ctx.reply(text)


@command("آیدی", "id", "ایدی", category="هسته", description="آیدی چت، کاربر و پیام")
async def id_cmd(ctx) -> None:
    lines = ["🆔 <b>شناسه‌ها</b>", "━━━━━━━━━━━━━━━━━━"]
    lines.append(f"👤 تو: <code>{ctx.sender_id}</code>")
    lines.append(f"💬 چت: <code>{ctx.chat_id}</code>")
    lines.append(f"✉️ پیام: <code>{ctx.message.id}</code>")
    reply = await ctx.reply_message()
    if reply is not None:
        lines.append(f"↩️ ریپلای: <code>{reply.sender_id}</code> (پیام <code>{reply.id}</code>)")
    if ctx.args:
        try:
            entity = await ctx.target(0)
            lines.append(f"🎯 هدف: <code>{entity.id}</code> — {esc(display_name(entity))}")
        except CommandError:
            pass
    await ctx.reply("\n".join(lines))


@command("کیستی", "whois", "کاربر", category="هسته", description="اطلاعات کامل یک کاربر")
async def whois_cmd(ctx) -> None:
    user = await ctx.target(0)
    if user is None:
        raise CommandError("کاربر را ریپلای کن یا آیدی بده.")

    lines = [
        f"👤 <b>{esc(display_name(user))}</b>",
        "━━━━━━━━━━━━━━━━━━",
        f"🆔 آیدی: <code>{user.id}</code>",
    ]
    if getattr(user, "username", None):
        lines.append(f"🔗 یوزرنیم: @{esc(user.username)}")
    if getattr(user, "phone", None):
        lines.append(f"📱 شماره: <code>+{esc(user.phone)}</code>")
    lines.append(f"🤖 ربات: {'بله' if getattr(user, 'bot', False) else 'خیر'}")
    if getattr(user, "premium", False):
        lines.append("💎 پرمیوم: بله")
    if getattr(user, "verified", False):
        lines.append("✅ تأییدشده: بله")
    if getattr(user, "restricted", False):
        lines.append("🚫 محدود: بله")

    try:
        full = await ctx.client(GetFullUserRequest(user.id))
        about = getattr(full.full_user, "about", None)
        if about:
            lines.append(f"📝 بیو: {esc(truncate(about, 120))}")
        common = getattr(full.full_user, "common_chats_count", 0)
        if common:
            lines.append(f"👥 گروه مشترک: <b>{fa_num(common)}</b>")
    except Exception:  # noqa: BLE001
        pass

    await ctx.reply("\n".join(lines))


@command("چت", "گروه", "chat", "groupinfo", category="هسته", description="اطلاعات چت فعلی")
async def chat_cmd(ctx) -> None:
    entity = await ctx.target_chat(0, required=False) or await ctx.client.get_entity(ctx.chat_id)
    lines = [
        f"💬 <b>{esc(display_name(entity))}</b>",
        "━━━━━━━━━━━━━━━━━━",
        f"🧩 نوع: {entity_kind(entity)}",
        f"🆔 آیدی: <code>{entity.id}</code>",
    ]
    if getattr(entity, "username", None):
        lines.append(f"🔗 لینک: @{esc(entity.username)}")
    try:
        full = await ctx.client(functions.channels.GetFullChannelRequest(entity))
        about = getattr(full.full_chat, "about", None)
        if about:
            lines.append(f"📝 توضیح: {esc(truncate(about, 150))}")
        lines.append(f"👥 اعضا: <b>{fa_num(full.full_chat.participants_count or 0)}</b>")
    except Exception:  # noqa: BLE001
        pass
    try:
        created = getattr(entity, "date", None)
        if created:
            lines.append(f"📅 ساخته‌شده: {jalali_long(created)}")
    except Exception:  # noqa: BLE001
        pass
    await ctx.reply("\n".join(lines))


@command("آمار", "stats", category="هسته", description="آمار مصرف و دیتابیس")
async def stats_cmd(ctx) -> None:
    db = ctx.bot.db
    commands_used = await db.counter("commands")
    messages = await db.counter("messages")
    top = await db.top_commands(5)
    top_text = "\n".join(
        f"  {i}. <code>{esc(row['name'])}</code> → {fa_num(row['uses'])}"
        for i, row in enumerate(top, 1)
    ) or "  —"
    await ctx.reply(
        "📊 <b>آمار</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"⏱ آپتایم: <code>{ctx.bot.uptime()}</code>\n"
        f"⌨️ دستور: <b>{fa_num(commands_used)}</b>\n"
        f"💬 پیام: <b>{fa_num(messages)}</b>\n"
        f"🗑 آرشیو حذف: <b>{fa_num(await db.table_size('nx_deleted'))}</b>\n"
        f"✏️ آرشیو ویرایش: <b>{fa_num(await db.table_size('nx_edited'))}</b>\n"
        f"📝 نوت‌ها: <b>{fa_num(await db.table_size('nx_notes'))}</b>\n"
        f"🎛 فیلترها: <b>{fa_num(await db.table_size('nx_filters'))}</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"🏆 پرکاربردترین:\n{top_text}"
    )


@command("دیتابیس", "db", "postgres", category="هسته", description="وضعیت PostgreSQL")
async def db_cmd(ctx) -> None:
    db = ctx.bot.db
    if not db.connected:
        await ctx.reply("❌ دیتابیس متصل نیست.")
        return
    version = await db.fetchval("SHOW server_version")
    tables = await db.fetch(
        """
        SELECT relname AS name, n_live_tup AS rows
        FROM pg_stat_user_tables
        WHERE relname LIKE 'nx_%'
        ORDER BY relname
        """
    )
    table_lines = "\n".join(
        f"  ▫️ <code>{esc(row['name'])}</code> → {fa_num(row['rows'])}" for row in tables
    )
    await ctx.reply(
        "🗄 <b>PostgreSQL</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"🔖 نسخه: <code>{esc(version)}</code>\n"
        f"💾 حجم: <b>{await db.db_size()}</b>\n"
        f"🔗 استخر اتصال: <code>{db.pool_min}-{db.pool_max}</code>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"{table_lines}"
    )


@command("لاگ", "logs", "log", category="هسته", description="آخرین خطوط لاگ")
async def logs_cmd(ctx) -> None:
    count = 40
    if ctx.args and ctx.args[0].isdigit():
        count = max(5, min(120, int(ctx.args[0])))
    lines = logbuffer.tail(count)
    if not lines:
        await ctx.reply("📭 لاگی ثبت نشده.")
        return
    body = "\n".join(lines)
    for part in [body[i:i + 3500] for i in range(0, len(body), 3500)]:
        await ctx.respond(f"<pre>{esc(part)}</pre>")


@command("سودو", "sudo", category="هسته", description="مدیریت کاربران سودو")
async def sudo_cmd(ctx) -> None:
    action = (ctx.args[0].lower() if ctx.args else "list")
    if action in {"list", "لیست"}:
        ids = ctx.bot.config.sudo_ids
        body = "\n".join(f"  ▫️ <code>{i}</code>" for i in ids) or "  —"
        await ctx.reply(f"👑 <b>سودوها</b>\n{body}")
        return
    if len(ctx.args) < 2:
        raise CommandError("مثال: <code>سودو add 123456</code>")
    try:
        user_id = int(ctx.args[1])
    except ValueError as exc:
        raise CommandError("آیدی باید عدد باشد.") from exc
    if action in {"add", "افزودن"}:
        if user_id not in ctx.bot.config.sudo_ids:
            ctx.bot.config.sudo_ids.append(user_id)
        await ctx.reply(f"✅ <code>{user_id}</code> سودو شد.")
    elif action in {"del", "remove", "حذف"}:
        if user_id in ctx.bot.config.sudo_ids:
            ctx.bot.config.sudo_ids.remove(user_id)
        await ctx.reply(f"🗑 <code>{user_id}</code> از سودو حذف شد.")
    else:
        raise CommandError("عملیات نامعتبر. add / del / list")


@command("بکاپ", "backup", "export", category="هسته", description="خروجی JSON از دیتابیس")
async def backup_cmd(ctx) -> None:
    db = ctx.bot.db
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "version": __version__,
        "settings": await db.all_settings(),
        "notes": [dict(row) for row in await db.fetch("SELECT owner_id, name, content FROM nx_notes")],
        "filters": [dict(row) for row in await db.fetch("SELECT chat_id, keyword, reply, exact FROM nx_filters")],
        "welcome": [dict(row) for row in await db.fetch("SELECT chat_id, body, enabled FROM nx_welcome")],
        "counters": [dict(row) for row in await db.fetch("SELECT name, value FROM nx_counters")],
    }
    path = os.path.join(tempfile.gettempdir(), f"nexus-backup-{int(time.time())}.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, default=str)
    size = format_bytes(os.path.getsize(path))
    await ctx.send_file(path, caption=f"🗃 بکاپ NEXUS — {size}")
    try:
        os.remove(path)
    except OSError:
        pass


@command("پاکسازی", "clearcache", "flush", category="هسته", description="پاک کردن کش لاگ")
async def flush_cmd(ctx) -> None:
    logbuffer.clear()
    await ctx.reply("🧹 کش لاگ پاک شد.")


@command("ساعت", "time", "تاریخ", "date", category="هسته", description="ساعت و تاریخ شمسی")
async def time_cmd(ctx) -> None:
    dt = now(ctx.bot.config.timezone)
    await ctx.reply(
        "🕒 <b>زمان</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"⏰ ساعت: <code>{clock_str(dt)}</code>\n"
        f"📅 شمسی: <code>{jalali_long(dt)}</code>\n"
        f"🗓 میلادی: <code>{dt.strftime('%Y-%m-%d')}</code>\n"
        f"📆 روز: {weekday_fa(dt)}\n"
        f"🌍 منطقه: <code>{esc(ctx.bot.config.timezone)}</code>"
    )


@command("خاموشی", "shutdown", "stop", category="هسته", description="خاموش کردن کامل ربات", hidden=True)
async def shutdown_cmd(ctx) -> None:
    await ctx.reply("🛑 خاموش می‌شوم…")
    asyncio.create_task(ctx.bot.stop())
