"""
Self admins + per-command prefix control (from TOP TOPY inventory).
"""
from __future__ import annotations

import logging
from typing import Any

from core.decorators import command
from core.utils import esc, fa_num

log = logging.getLogger("nexus.admin_prefix")


async def _admins(bot) -> list:
    return list(await bot.db.get_setting("self_admins", []) or [])


async def _set_admins(bot, admins: list) -> None:
    await bot.db.set_setting("self_admins", [int(a) for a in admins])


@command("تنظیم ادمین", "add admin", category="مدیریت", usage=".تنظیم ادمین @user|id|reply")
async def add_admin(ctx):
    uid = None
    if ctx.event.is_reply:
        r = await ctx.event.get_reply_message()
        uid = r.sender_id if r else None
    arg = (ctx.args or "").strip().lstrip("@")
    if arg.isdigit():
        uid = int(arg)
    elif arg and not uid:
        try:
            ent = await ctx.client.get_entity(arg)
            uid = ent.id
        except Exception:
            pass
    if not uid:
        await ctx.reply("آیدی / یوزرنیم / ریپلای لازم است.")
        return
    admins = await _admins(ctx.bot)
    if uid not in admins:
        admins.append(uid)
        await _set_admins(ctx.bot, admins)
    await ctx.reply(f"✅ ادمین اضافه شد: `{uid}`\nتعداد: {fa_num(len(admins))}")


@command("حذف ادمین", "del admin", category="مدیریت", usage=".حذف ادمین id|reply")
async def del_admin(ctx):
    uid = None
    if ctx.event.is_reply:
        r = await ctx.event.get_reply_message()
        uid = r.sender_id if r else None
    arg = (ctx.args or "").strip()
    if arg.isdigit():
        uid = int(arg)
    if not uid:
        await ctx.reply("آیدی یا ریپلای لازم است.")
        return
    admins = [a for a in await _admins(ctx.bot) if a != uid]
    await _set_admins(ctx.bot, admins)
    await ctx.reply(f"حذف شد: `{uid}`")


@command("لیست ادمین ها", "list admins", category="مدیریت")
async def list_admins(ctx):
    admins = await _admins(ctx.bot)
    if not admins:
        await ctx.reply("لیست ادمین خالی است.")
        return
    await ctx.reply("👑 ادمین‌ها:\n" + "\n".join(f"• `{a}`" for a in admins))


@command("پاکسازی لیست ادمین", "clear admins", category="مدیریت")
async def clear_admins(ctx):
    await _set_admins(ctx.bot, [])
    await ctx.reply("لیست ادمین پاک شد.")


@command("پرفیکس روشن", "prefix on", category="مدیریت")
async def prefix_on(ctx):
    await ctx.bot.db.set_setting("require_prefix", True)
    await ctx.reply("پرفیکس اجباری شد (دستورات با نقطه).")


@command("پرفیکس خاموش", "prefix off", category="مدیریت")
async def prefix_off(ctx):
    await ctx.bot.db.set_setting("require_prefix", False)
    await ctx.reply("پرفیکس اختیاری شد.")


@command("تنظیم پرفیکس ادمین", "admin prefix", category="مدیریت", usage=".تنظیم پرفیکس ادمین !")
async def admin_prefix(ctx):
    p = (ctx.args or "").strip() or "."
    if p.lower() == "x":
        p = ""
    await ctx.bot.db.set_setting("admin_prefix", p)
    await ctx.reply(f"پرفیکس ادمین: `{p or '(بدون)'}`")


def setup(bot: Any) -> None:
    log.info("admin_prefix loaded")
