"""
Anti-login, advanced PV lock helpers, forced channel join.
"""
from __future__ import annotations

import logging
from typing import Any

from telethon import events
from telethon.tl.functions.account import GetAuthorizationsRequest
from telethon.tl.functions.auth import ResetAuthorizationsRequest

from core.decorators import command
from core.utils import esc

log = logging.getLogger("nexus.security")


@command("آنتی‌لاگین روشن", "antilogin on", category="امنیت", description="فوروارد کد ورود")
async def antilogin_on(ctx):
    await ctx.bot.set_feature("antilogin", True)
    await ctx.reply("🔐 آنتی‌لاگین روشن شد.\nکدهای ورود تلگرام به Saved Messages فوروارد می‌شوند.")


@command("آنتی‌لاگین خاموش", "antilogin off", category="امنیت")
async def antilogin_off(ctx):
    await ctx.bot.set_feature("antilogin", False)
    await ctx.reply("آنتی‌لاگین خاموش شد.")


@command("تنظیم ربات آنتی", "set antilogin bot", category="امنیت", usage=".تنظیم ربات آنتی @bot")
async def set_anti_bot(ctx):
    arg = (ctx.args or "").strip().lstrip("@")
    if not arg:
        await ctx.reply("یوزرنیم ربات را بفرست.")
        return
    await ctx.bot.db.set_setting("antilogin_bot", arg)
    await ctx.reply(f"ربات آنتی‌لاگین: @{esc(arg)}")


@command("عضویت اجباری روشن", "forcejoin on", category="امنیت")
async def force_on(ctx):
    await ctx.bot.set_feature("force_join", True)
    await ctx.reply("📢 عضویت اجباری روشن شد. کانال‌ها را با `.تنظیم عضویت @channel` اضافه کن.")


@command("عضویت اجباری خاموش", "forcejoin off", category="امنیت")
async def force_off(ctx):
    await ctx.bot.set_feature("force_join", False)
    await ctx.reply("عضویت اجباری خاموش شد.")


@command("تنظیم عضویت", "set force channel", category="امنیت", usage=".تنظیم عضویت @channel")
async def set_force_ch(ctx):
    arg = (ctx.args or "").strip()
    if not arg:
        await ctx.reply("یوزرنیم یا آیدی کانال را بفرست.")
        return
    channels = list(await ctx.bot.db.get_setting("force_channels", []) or [])
    if arg not in channels:
        channels.append(arg)
        await ctx.bot.db.set_setting("force_channels", channels)
    await ctx.reply(f"✅ کانال اضافه شد. لیست: {', '.join(channels)}")


@command("لیست عضویت اجباری", "force list", category="امنیت")
async def force_list(ctx):
    channels = await ctx.bot.db.get_setting("force_channels", []) or []
    status = "🟢" if ctx.bot.feature("force_join") else "⚪️"
    await ctx.reply(f"{status} عضویت اجباری\nکانال‌ها:\n" + ("\n".join(channels) or "—"))


@command("فونت ساعت", "clock font", category="پروفایل", usage=".فونت ساعت bold|sans|mono|double|fa|fullwidth")
async def clock_font(ctx):
    style = (ctx.args or "bold").strip().lower()
    allowed = {"normal", "bold", "sans", "mono", "double", "circled", "fullwidth", "fa"}
    if style not in allowed:
        await ctx.reply("استایل‌ها: " + " · ".join(sorted(allowed)))
        return
    await ctx.bot.db.set_setting("clock_style", style)
    await ctx.reply(f"🕰 فونت ساعت: `{style}`")


def setup(bot: Any) -> None:
    client = bot.client
    if not client:
        return

    @client.on(events.NewMessage(from_users=777000))
    async def _login_code(event):
        if not bot.feature("antilogin"):
            return
        text = event.raw_text or ""
        if "code" not in text.lower() and "کد" not in text:
            return
        target = await bot.db.get_setting("antilogin_bot", "") or "me"
        try:
            if target == "me" or not target:
                await event.forward_to("me")
            else:
                await event.forward_to(target)
            log.info("login code forwarded")
        except Exception as exc:
            log.warning("antilogin forward failed: %s", exc)

    log.info("security_extra loaded")
