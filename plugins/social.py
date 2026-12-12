"""
Tabchi (mass banner), first-comment on channels, auto-reaction.

Storage: PostgreSQL via bot.db settings.
"""
from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import Any, Optional

from telethon import events
from telethon.errors import FloodWaitError, UserAlreadyParticipantError
from telethon.tl.functions.messages import GetDiscussionMessageRequest

from core.decorators import command
from core.utils import esc, fa_num

log = logging.getLogger("nexus.social")

# --------------------------------------------------------------------------- helpers
async def _cfg(bot, key: str, default=None):
    v = await bot.db.get_setting(key, default)
    return v if v is not None else default


async def _set(bot, key: str, value) -> None:
    await bot.db.set_setting(key, value)


# =========================================================================== Auto Reaction
@command("ری‌اکشن روشن", "auto react on", category="اجتماعی")
async def react_on(ctx):
    await ctx.bot.set_feature("auto_react", True)
    await ctx.reply("❤️ ری‌اکشن خودکار روشن شد.\nبا `.تنظیم ری‌اکشن 👍` (ریپلای یا آیدی) هدف بگذار.")


@command("ری‌اکشن خاموش", "auto react off", category="اجتماعی")
async def react_off(ctx):
    await ctx.bot.set_feature("auto_react", False)
    await ctx.reply("ری‌اکشن خودکار خاموش شد.")


@command("تنظیم ری‌اکشن", "set react", category="اجتماعی", usage=".تنظیم ری‌اکشن 👍 [@user|reply]")
async def set_react(ctx):
    parts = (ctx.args or "").strip().split(maxsplit=1)
    emoji = parts[0] if parts else "👍"
    target_id = None
    if ctx.event.is_reply:
        reply = await ctx.event.get_reply_message()
        if reply and reply.sender_id:
            target_id = reply.sender_id
    if len(parts) > 1:
        arg = parts[1].lstrip("@")
        try:
            entity = await ctx.client.get_entity(arg)
            target_id = entity.id
        except Exception:
            if arg.isdigit():
                target_id = int(arg)
    if not target_id:
        await ctx.reply("ریپلای کن یا آیدی/یوزرنیم بده.")
        return
    mapping = dict(await _cfg(ctx.bot, "react_map", {}) or {})
    mapping[str(target_id)] = emoji
    await _set(ctx.bot, "react_map", mapping)
    await ctx.reply(f"✅ ری‌اکشن {emoji} برای `{target_id}` ثبت شد.")


@command("لیست ری‌اکشن", "react list", category="اجتماعی")
async def react_list(ctx):
    mapping = await _cfg(ctx.bot, "react_map", {}) or {}
    if not mapping:
        await ctx.reply("لیست خالی است.")
        return
    lines = [f"• `{uid}` → {em}" for uid, em in mapping.items()]
    await ctx.reply("❤️ لیست ری‌اکشن:\n" + "\n".join(lines))


@command("پاکسازی ری‌اکشن", "react clear", category="اجتماعی")
async def react_clear(ctx):
    await _set(ctx.bot, "react_map", {})
    await ctx.reply("لیست ری‌اکشن پاک شد.")


async def _handle_auto_react(event, bot) -> None:
    if not bot.feature("auto_react") or event.out:
        return
    mapping = await _cfg(bot, "react_map", {}) or {}
    if not mapping:
        return
    sid = str(getattr(event, "sender_id", None) or 0)
    # also match channel posts (chat_id)
    cid = str(event.chat_id)
    emoji = mapping.get(sid) or mapping.get(cid)
    if not emoji:
        return
    try:
        await event.message.react(emoji)
    except Exception as exc:
        log.debug("react failed: %s", exp := exc)


# =========================================================================== First Comment
@command("کامنت اول روشن", "first comment on", category="اجتماعی")
async def fc_on(ctx):
    await ctx.bot.set_feature("first_comment", True)
    await ctx.reply("💬 کامنت اول روشن شد.\nکانال: `.تنظیم کامنت اول @channel`\nمتن: ریپلای + `.تنظیم متن کامنت`")


@command("کامنت اول خاموش", "first comment off", category="اجتماعی")
async def fc_off(ctx):
    await ctx.bot.set_feature("first_comment", False)
    await ctx.reply("کامنت اول خاموش شد.")


@command("تنظیم کامنت اول", "set first channel", category="اجتماعی", usage=".تنظیم کامنت اول @channel")
async def set_fc_ch(ctx):
    arg = (ctx.args or "").strip()
    if not arg:
        await ctx.reply("یوزرنیم کانال را بفرست.")
        return
    chs = list(await _cfg(ctx.bot, "fc_channels", []) or [])
    if arg not in chs:
        chs.append(arg)
        await _set(ctx.bot, "fc_channels", chs)
    await ctx.reply(f"✅ کانال کامنت اول: {', '.join(chs)}")


@command("تنظیم متن کامنت", "set comment text", category="اجتماعی")
async def set_fc_text(ctx):
    text = None
    if ctx.event.is_reply:
        reply = await ctx.event.get_reply_message()
        text = reply.raw_text if reply else None
    if not text:
        text = (ctx.args or "").strip()
    if not text:
        await ctx.reply("ریپلای کن یا متن را بنویس.")
        return
    await _set(ctx.bot, "fc_text", text)
    await ctx.reply(f"متن کامنت ذخیره شد:\n{esc(text[:200])}")


@command("لیست کامنت اول", "fc list", category="اجتماعی")
async def fc_list(ctx):
    chs = await _cfg(ctx.bot, "fc_channels", []) or []
    text = await _cfg(ctx.bot, "fc_text", "") or "—"
    st = "🟢" if ctx.bot.feature("first_comment") else "⚪️"
    await ctx.reply(f"{st} کامنت اول\nکانال‌ها: {', '.join(chs) or '—'}\nمتن: {esc(str(text)[:150])}")


async def _handle_first_comment(event, bot) -> None:
    if not bot.feature("first_comment") or event.out:
        return
    if not event.is_channel or event.is_group:
        return
    chs = await _cfg(bot, "fc_channels", []) or []
    if not chs:
        return
    # match by username or id
    chat = await event.get_chat()
    uname = getattr(chat, "username", None)
    cid = str(event.chat_id)
    matched = False
    for c in chs:
        c = str(c).lstrip("@")
        if c == uname or c == cid or (c.lstrip("-").isdigit() and abs(int(c)) == abs(event.chat_id)):
            matched = True
            break
    if not matched:
        return
    text = await _cfg(bot, "fc_text", "") or ""
    if not text:
        return
    try:
        disc = await bot.client(GetDiscussionMessageRequest(event.chat_id, event.message.id))
        if disc and disc.messages:
            peer = disc.messages[0].peer_id
            reply_to = disc.messages[0].id
            await bot.client.send_message(peer, text, reply_to=reply_to)
            log.info("first comment posted on %s", event.chat_id)
    except Exception as exc:
        log.debug("first comment failed: %s", exc)


# =========================================================================== Tabchi
_tabchi_task: Optional[asyncio.Task] = None


@command("تبچی روشن", "tabchi on", category="اجتماعی")
async def tabchi_on(ctx):
    await ctx.bot.set_feature("tabchi", True)
    await ctx.reply("📣 تبچی روشن شد.\nبنر: ریپلای + `.تنظیم بنر تبچی`\nبازه ثانیه: `.تنظیم زمان تبچی 120`")


@command("تبچی خاموش", "tabchi off", category="اجتماعی")
async def tabchi_off(ctx):
    await ctx.bot.set_feature("tabchi", False)
    global _tabchi_task
    if _tabchi_task and not _tabchi_task.done():
        _tabchi_task.cancel()
    await ctx.reply("تبچی خاموش شد.")


@command("تنظیم بنر تبچی", "set tabchi banner", category="اجتماعی")
async def set_banner(ctx):
    if not ctx.event.is_reply:
        await ctx.reply("روی پیام بنر ریپلای کن.")
        return
    reply = await ctx.event.get_reply_message()
    data = {
        "text": reply.raw_text or "",
        "chat_id": reply.chat_id,
        "msg_id": reply.id,
    }
    await _set(ctx.bot, "tabchi_banner", data)
    await ctx.reply("✅ بنر تبچی ذخیره شد.")


@command("تنظیم زمان تبچی", "set tabchi interval", category="اجتماعی", usage=".تنظیم زمان تبچی 120")
async def set_interval(ctx):
    try:
        sec = max(30, int((ctx.args or "120").strip()))
    except ValueError:
        await ctx.reply("عدد ثانیه بفرست (حداقل ۳۰).")
        return
    await _set(ctx.bot, "tabchi_interval", sec)
    await ctx.reply(f"بازه تبچی: {fa_num(sec)} ثانیه")


@command("تبچی پیوی روشن", "tabchi pv on", category="اجتماعی")
async def tabchi_pv_on(ctx):
    await _set(ctx.bot, "tabchi_pv", True)
    await ctx.reply("ارسال تبچی به پیوی‌ها روشن شد.")


@command("تبچی پیوی خاموش", "tabchi pv off", category="اجتماعی")
async def tabchi_pv_off(ctx):
    await _set(ctx.bot, "tabchi_pv", False)
    await ctx.reply("ارسال تبچی به پیوی‌ها خاموش شد.")


@command("تبچی گروه روشن", "tabchi gp on", category="اجتماعی")
async def tabchi_gp_on(ctx):
    await _set(ctx.bot, "tabchi_gp", True)
    await ctx.reply("ارسال تبچی به گروه‌ها روشن شد.")


@command("تبچی گروه خاموش", "tabchi gp off", category="اجتماعی")
async def tabchi_gp_off(ctx):
    await _set(ctx.bot, "tabchi_gp", False)
    await ctx.reply("ارسال تبچی به گروه‌ها خاموش شد.")


@command("وضعیت تبچی", "tabchi status", category="اجتماعی")
async def tabchi_status(ctx):
    st = "🟢" if ctx.bot.feature("tabchi") else "⚪️"
    interval = await _cfg(ctx.bot, "tabchi_interval", 120)
    pv = await _cfg(ctx.bot, "tabchi_pv", False)
    gp = await _cfg(ctx.bot, "tabchi_gp", True)
    banner = await _cfg(ctx.bot, "tabchi_banner", {}) or {}
    await ctx.reply(
        f"{st} <b>تبچی</b>\n"
        f"بازه: {fa_num(interval)} ثانیه\n"
        f"پیوی: {'🟢' if pv else '⚪️'} · گروه: {'🟢' if gp else '⚪️'}\n"
        f"بنر: {'✅' if banner else '❌'}"
    )


async def _tabchi_loop(bot: Any) -> None:
    client = bot.client
    while bot.feature("tabchi"):
        try:
            interval = int(await _cfg(bot, "tabchi_interval", 120) or 120)
            banner = await _cfg(bot, "tabchi_banner", {}) or {}
            if not banner:
                await asyncio.sleep(interval)
                continue
            do_pv = bool(await _cfg(bot, "tabchi_pv", False))
            do_gp = bool(await _cfg(bot, "tabchi_gp", True))
            dialogs = await client.get_dialogs(limit=200)
            for d in dialogs:
                if not bot.feature("tabchi"):
                    break
                entity = d.entity
                is_user = getattr(entity, "bot", None) is False and hasattr(entity, "first_name")
                is_group = d.is_group or d.is_channel
                if is_user and not do_pv:
                    continue
                if is_group and not do_gp:
                    continue
                if getattr(entity, "bot", False):
                    continue
                try:
                    # copy banner message
                    await client.forward_messages(entity, banner["msg_id"], from_peer=banner["chat_id"])
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 1)
                except Exception:
                    try:
                        if banner.get("text"):
                            await client.send_message(entity, banner["text"])
                    except Exception:
                        pass
                await asyncio.sleep(random.uniform(1.5, 3.5))
            await asyncio.sleep(interval)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            log.warning("tabchi loop: %s", exc)
            await asyncio.sleep(60)


def setup(bot: Any) -> None:
    client = bot.client
    if not client:
        return

    @client.on(events.NewMessage)
    async def _on_msg(event):
        try:
            await _handle_auto_react(event, bot)
        except Exception:
            pass
        try:
            await _handle_first_comment(event, bot)
        except Exception:
            pass

    async def _watch_tabchi():
        global _tabchi_task
        while True:
            if bot.feature("tabchi"):
                if _tabchi_task is None or _tabchi_task.done():
                    _tabchi_task = asyncio.create_task(_tabchi_loop(bot))
            await asyncio.sleep(15)

    bot.add_interval("tabchi_watch", _watch_tabchi, 20, run_now=True)
    log.info("social plugin loaded")
