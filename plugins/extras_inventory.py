"""
High-value features from the FULL inventory not yet covered:
- Auto-seen (PV / group / channel / bot)
- Keyword auto-reply
- Sessions list / terminate
- Enemy list (ignore + optional react)
- Fun edit animations (subset of RP)
- Ping / uptime already in core — keep helpers here
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Optional

from telethon import events, functions
from telethon.tl.functions.account import GetAuthorizationsRequest, ResetAuthorizationRequest

from core.decorators import command
from core.utils import esc, fa_num

log = logging.getLogger("nexus.extras_inv")


# ---------- auto seen ----------
@command("سین خودکار پیوی روشن", "autoseen pv on", category="اتوماسیون")
async def seen_pv_on(ctx):
    await ctx.bot.db.set_setting("seen_pv", True)
    await ctx.reply("👀 سین خودکار پیوی روشن.")


@command("سین خودکار پیوی خاموش", "autoseen pv off", category="اتوماسیون")
async def seen_pv_off(ctx):
    await ctx.bot.db.set_setting("seen_pv", False)
    await ctx.reply("سین پیوی خاموش.")


@command("سین خودکار گروه روشن", "autoseen gp on", category="اتوماسیون")
async def seen_gp_on(ctx):
    await ctx.bot.db.set_setting("seen_gp", True)
    await ctx.reply("👀 سین خودکار گروه روشن.")


@command("سین خودکار گروه خاموش", "autoseen gp off", category="اتوماسیون")
async def seen_gp_off(ctx):
    await ctx.bot.db.set_setting("seen_gp", False)
    await ctx.reply("سین گروه خاموش.")


@command("سین خودکار کانال روشن", "autoseen ch on", category="اتوماسیون")
async def seen_ch_on(ctx):
    await ctx.bot.db.set_setting("seen_ch", True)
    await ctx.reply("👀 سین خودکار کانال روشن.")


@command("سین خودکار کانال خاموش", "autoseen ch off", category="اتوماسیون")
async def seen_ch_off(ctx):
    await ctx.bot.db.set_setting("seen_ch", False)
    await ctx.reply("سین کانال خاموش.")


async def _auto_seen(event, bot) -> None:
    if event.out:
        return
    try:
        if event.is_private and await bot.db.get_setting("seen_pv", False):
            await event.mark_read()
        elif event.is_group and await bot.db.get_setting("seen_gp", False):
            await event.mark_read()
        elif event.is_channel and await bot.db.get_setting("seen_ch", False):
            await event.mark_read()
    except Exception:
        pass


# ---------- keyword auto reply ----------
@command("پاسخ خودکار روشن", "autoreply on", category="اتوماسیون")
async def ar_on(ctx):
    await ctx.bot.db.set_setting("kw_reply_on", True)
    await ctx.reply("پاسخ خودکار کلمه‌ای روشن شد.")


@command("پاسخ خودکار خاموش", "autoreply off", category="اتوماسیون")
async def ar_off(ctx):
    await ctx.bot.db.set_setting("kw_reply_on", False)
    await ctx.reply("پاسخ خودکار خاموش شد.")


@command("پاسخ خودکار جدید", "ar add", category="اتوماسیون", usage=".پاسخ خودکار جدید کلمه")
async def ar_add(ctx):
    kw = (ctx.args or "").strip()
    if not kw:
        await ctx.reply("کلمه کلیدی را بنویس.")
        return
    await ctx.bot.db.set_setting("kw_pending", kw)
    await ctx.reply(f"حالا روی پیام پاسخ ریپلای کن و بفرست:\n`.ذخیره پاسخ خودکار {esc(kw)}`")


@command("ذخیره پاسخ خودکار", "ar save", category="اتوماسیون", usage=".ذخیره پاسخ خودکار کلمه")
async def ar_save(ctx):
    kw = (ctx.args or "").strip() or await ctx.bot.db.get_setting("kw_pending", "")
    if not kw:
        await ctx.reply("کلمه را مشخص کن.")
        return
    if not ctx.event.is_reply:
        await ctx.reply("روی پیام پاسخ ریپلای کن.")
        return
    reply = await ctx.event.get_reply_message()
    mapping = dict(await ctx.bot.db.get_setting("kw_replies", {}) or {})
    mapping[kw.lower()] = reply.raw_text or ""
    await ctx.bot.db.set_setting("kw_replies", mapping)
    await ctx.reply(f"✅ پاسخ برای «{esc(kw)}» ذخیره شد.")


@command("لیست پاسخ خودکار", "ar list", category="اتوماسیون")
async def ar_list(ctx):
    mapping = await ctx.bot.db.get_setting("kw_replies", {}) or {}
    if not mapping:
        await ctx.reply("خالی است.")
        return
    lines = [f"• <b>{esc(k)}</b> → {esc(str(v)[:80])}" for k, v in mapping.items()]
    await ctx.reply("پاسخ‌های خودکار:\n" + "\n".join(lines))


@command("حذف پاسخ خودکار", "ar del", category="اتوماسیون", usage=".حذف پاسخ خودکار کلمه")
async def ar_del(ctx):
    kw = (ctx.args or "").strip().lower()
    mapping = dict(await ctx.bot.db.get_setting("kw_replies", {}) or {})
    mapping.pop(kw, None)
    await ctx.bot.db.set_setting("kw_replies", mapping)
    await ctx.reply("حذف شد.")


async def _kw_reply(event, bot) -> None:
    if event.out or not await bot.db.get_setting("kw_reply_on", False):
        return
    if not event.is_private:
        return
    text = (event.raw_text or "").strip().lower()
    if not text:
        return
    mapping = await bot.db.get_setting("kw_replies", {}) or {}
    for kw, ans in mapping.items():
        if kw in text:
            try:
                await event.respond(ans)
            except Exception:
                pass
            break


# ---------- sessions ----------
@command("نشست ها", "sessions", category="امنیت")
async def sessions_cmd(ctx):
    try:
        result = await ctx.client(GetAuthorizationsRequest())
        lines = []
        for i, a in enumerate(result.authorizations, 1):
            current = " «فعلی»" if a.current else ""
            lines.append(
                f"{i}. {esc(a.device_model or '?')} · {esc(a.platform or '')} · "
                f"{esc(a.country or '')}{current}\n   hash=`{a.hash}`"
            )
        await ctx.reply("📱 نشست‌های فعال:\n\n" + "\n".join(lines))
    except Exception as exc:
        await ctx.reply(f"خطا: {esc(str(exc))}")


@command("قطع نشست", "kill session", category="امنیت", usage=".قطع نشست HASH")
async def kill_session(ctx):
    h = (ctx.args or "").strip()
    if not h.lstrip("-").isdigit():
        await ctx.reply("hash نشست را از `.نشست ها` کپی کن.")
        return
    try:
        await ctx.client(ResetAuthorizationRequest(hash=int(h)))
        await ctx.reply("نشست قطع شد.")
    except Exception as exc:
        await ctx.reply(f"خطا: {esc(str(exc))}")


# ---------- lists helpers ----------
async def _resolve_uid(ctx) -> Optional[int]:
    if ctx.event.is_reply:
        r = await ctx.event.get_reply_message()
        if r and r.sender_id:
            return int(r.sender_id)
    arg = (ctx.args or "").strip().split()
    if arg and arg[0].lstrip("@").isdigit():
        return int(arg[0].lstrip("@"))
    if arg and arg[0].startswith("@"):
        try:
            ent = await ctx.bot.client.get_entity(arg[0])
            return int(ent.id)
        except Exception:
            return None
    return None


async def _list_get(bot, key: str) -> list:
    return list(await bot.db.get_setting(key, []) or [])


async def _list_add(bot, key: str, uid: int) -> bool:
    items = await _list_get(bot, key)
    if uid in items:
        return False
    items.append(uid)
    await bot.db.set_setting(key, items)
    return True


async def _list_del(bot, key: str, uid: int) -> bool:
    items = await _list_get(bot, key)
    if uid not in items:
        return False
    items = [x for x in items if x != uid]
    await bot.db.set_setting(key, items)
    return True


# ---------- enemy ----------
@command("دشمن", "set enemy", category="مدیریت", usage=".دشمن (reply|id)")
async def set_enemy(ctx):
    uid = await _resolve_uid(ctx)
    if not uid:
        await ctx.reply("ریپلای کن یا آیدی/یوزرنیم بفرست.")
        return
    if uid == ctx.bot.owner_id:
        await ctx.reply("نمی‌تونی خودت رو دشمن کنی.")
        return
    added = await _list_add(ctx.bot, "enemies", uid)
    # remove from friends if present
    await _list_del(ctx.bot, "friends", uid)
    await ctx.reply(f"{'⚔️ اضافه شد به دشمن' if added else 'از قبل دشمن بود'}: `{uid}`")


@command("حذف دشمن", "del enemy", "دوست کن", category="مدیریت")
async def del_enemy(ctx):
    uid = await _resolve_uid(ctx)
    if not uid:
        await ctx.reply("ریپلای یا آیدی.")
        return
    ok = await _list_del(ctx.bot, "enemies", uid)
    await ctx.reply("حذف شد از دشمن." if ok else "در لیست دشمن نبود.")


@command("لیست دشمن", "list enemy", category="مدیریت")
async def list_enemy(ctx):
    enemies = await _list_get(ctx.bot, "enemies")
    if not enemies:
        await ctx.reply("📭 لیست دشمن خالی است.")
        return
    lines = ["⚔️ <b>لیست دشمن</b>", "━━━━━━━━━━━━━━━━"]
    for e in enemies[:40]:
        lines.append(f"• <code>{e}</code>")
    await ctx.reply("\n".join(lines))


@command("پاکسازی دشمن", "clear enemy", category="مدیریت")
async def clear_enemy(ctx):
    await ctx.bot.db.set_setting("enemies", [])
    await ctx.reply("لیست دشمن پاک شد.")


# ---------- friend ----------
@command("دوست", "set friend", category="مدیریت", usage=".دوست (reply|id)")
async def set_friend(ctx):
    uid = await _resolve_uid(ctx)
    if not uid:
        await ctx.reply("ریپلای یا آیدی.")
        return
    added = await _list_add(ctx.bot, "friends", uid)
    await _list_del(ctx.bot, "enemies", uid)
    await ctx.reply(f"{'💚 دوست اضافه شد' if added else 'از قبل دوست بود'}: `{uid}`")


@command("حذف دوست", "del friend", category="مدیریت")
async def del_friend(ctx):
    uid = await _resolve_uid(ctx)
    if not uid:
        await ctx.reply("ریپلای یا آیدی.")
        return
    ok = await _list_del(ctx.bot, "friends", uid)
    await ctx.reply("حذف شد از دوست." if ok else "در لیست دوست نبود.")


@command("لیست دوست", "list friend", category="مدیریت")
async def list_friend(ctx):
    friends = await _list_get(ctx.bot, "friends")
    if not friends:
        await ctx.reply("📭 لیست دوست خالی است.")
        return
    lines = ["💚 <b>لیست دوست</b>", "━━━━━━━━━━━━━━━━"]
    for e in friends[:40]:
        lines.append(f"• <code>{e}</code>")
    await ctx.reply("\n".join(lines))


@command("پاکسازی دوست", "clear friend", category="مدیریت")
async def clear_friend(ctx):
    await ctx.bot.db.set_setting("friends", [])
    await ctx.reply("لیست دوست پاک شد.")


# ---------- mute (global ignore in PV) ----------
@command("میوت", "set mute", category="مدیریت", usage=".میوت (reply|id)")
async def set_mute(ctx):
    uid = await _resolve_uid(ctx)
    if not uid:
        await ctx.reply("ریپلای یا آیدی.")
        return
    if uid == ctx.bot.owner_id:
        await ctx.reply("نمی‌تونی خودت رو میوت کنی.")
        return
    added = await _list_add(ctx.bot, "muted", uid)
    await ctx.reply(f"{'🔇 میوت شد' if added else 'از قبل میوت بود'}: `{uid}`")


@command("حذف میوت", "del mute", "آزاد میوت", category="مدیریت")
async def del_mute(ctx):
    uid = await _resolve_uid(ctx)
    if not uid:
        await ctx.reply("ریپلای یا آیدی.")
        return
    ok = await _list_del(ctx.bot, "muted", uid)
    await ctx.reply("از میوت خارج شد." if ok else "میوت نبود.")


@command("لیست میوت", "list mute", category="مدیریت")
async def list_mute(ctx):
    muted = await _list_get(ctx.bot, "muted")
    if not muted:
        await ctx.reply("📭 لیست میوت خالی است.")
        return
    lines = ["🔇 <b>لیست میوت</b>", "━━━━━━━━━━━━━━━━"]
    for e in muted[:40]:
        lines.append(f"• <code>{e}</code>")
    await ctx.reply("\n".join(lines))


@command("پاکسازی میوت", "clear mute", category="مدیریت")
async def clear_mute(ctx):
    await ctx.bot.db.set_setting("muted", [])
    await ctx.reply("لیست میوت پاک شد.")


# ---------- fun animations (safe subset) ----------
FUN = {
    "موشک": ["🌍🚀          🛸", "🌍🚀     🛸", "🌍🚀  🛸", "🌍🚀🛸", "🌍💥"],
    "عشق": ["🚶‍♀________🏃‍♂", "🚶‍♀____🏃‍♂", "🚶‍♀_🏃‍♂", "💞"],
    "خخخ": ["😂", "🤣", "😆", "😅", "🥳"],
    "قلب": ["❤️", "🧡", "💛", "💚", "💙", "💜", "❣"],
    "پول": ["🔥          💵", "🔥    💵", "🔥 💵", "💸"],
    "جن": ["👻        🙀", "👻   🙀", "👻🙀", "☠"],
}


@command("موشک", "عشق", "خخخ", "قلب", "پول", "جن", category="فان", description="انیمیشن ویرایشی")
async def fun_anim(ctx):
    key = (ctx.trigger or "").strip()
    frames = FUN.get(key)
    if not frames:
        return
    msg = ctx.event
    for frame in frames:
        try:
            await msg.edit(frame)
            await asyncio.sleep(0.25)
        except Exception:
            break


def setup(bot: Any) -> None:
    client = bot.client
    if not client:
        return

    @client.on(events.NewMessage(incoming=True))
    async def _in(event):
        try:
            await _auto_seen(event, bot)
        except Exception:
            pass
        try:
            await _kw_reply(event, bot)
        except Exception:
            pass

        sid = event.sender_id
        if not sid or sid == bot.owner_id:
            return

        # muted: delete their messages in PV
        try:
            muted = await bot.db.get_setting("muted", []) or []
            if sid in muted and event.is_private:
                try:
                    await event.delete()
                except Exception:
                    pass
                return
        except Exception:
            pass

        # enemies: mark read only (no auto-insult)
        try:
            enemies = await bot.db.get_setting("enemies", []) or []
            if event.is_private and sid in enemies:
                try:
                    await event.mark_read()
                except Exception:
                    pass
        except Exception:
            pass

        # friends: skip secretary / auto-reply noise is handled elsewhere via friends list

    log.info("extras_inventory loaded")
