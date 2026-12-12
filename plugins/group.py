"""
Group administration: purge, mute, ban, promote, tagall, welcome, warns, locks.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from telethon import events, functions
from telethon.tl.types import ChannelParticipantsAdmins

from core.context import CommandError
from core.decorators import command
from core.utils import (
    display_name,
    esc,
    fa_num,
    human_delta,
    link_user,
    now,
    parse_duration,
)

log = logging.getLogger("nexus.group")
WARN_LIMIT = 3


def _require_group(ctx) -> None:
    if not ctx.is_group:
        raise CommandError("این دستور فقط داخل گروه کار می‌کند.")


async def _chat(ctx) -> Any:
    return await ctx.client.get_entity(ctx.chat_id)


async def _admin_or_die(ctx, chat: Any) -> None:
    try:
        rights = await ctx.client.get_permissions(chat, "me")
    except Exception:  # noqa: BLE001
        return
    if not getattr(rights, "is_admin", False):
        raise CommandError("برای این کار باید در گروه ادمین باشی.")


# ------------------------------------------------------------------ messaging
@command("پاک", "purge", "پاکسازی پیام", category="گروه", description="حذف آخرین پیام‌های خودت")
async def purge(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    count = 20
    if ctx.args and ctx.args[0].isdigit():
        count = max(1, min(200, int(ctx.args[0])))
    deleted = 0
    async for message in ctx.client.iter_messages(chat, limit=count, from_user="me"):
        try:
            ctx.bot.mark_deleted(message.id)
            await message.delete()
            deleted += 1
        except Exception:  # noqa: BLE001
            continue
    note = await ctx.respond(f"🧹 {fa_num(deleted)} پیام پاک شد.")
    await asyncio.sleep(4)
    try:
        await note.delete()
    except Exception:  # noqa: BLE001
        pass


@command("حذف", "del", "delete", category="گروه", description="حذف پیام ریپلای‌شده")
async def delete_reply(ctx) -> None:
    reply = await ctx.reply_message()
    if reply is None:
        raise CommandError("روی پیامی که می‌خواهی حذف شود ریپلای کن.")
    ctx.bot.mark_deleted(reply.id)
    await reply.delete()
    try:
        await ctx.delete()
    except Exception:  # noqa: BLE001
        pass


@command("پین", "pin", category="گروه", description="پین کردن پیام ریپلای")
async def pin_cmd(ctx) -> None:
    _require_group(ctx)
    reply = await ctx.reply_message()
    if reply is None:
        raise CommandError("روی پیام مورد نظر ریپلای کن.")
    await ctx.client.pin_message(await _chat(ctx), reply, notify=True)
    await ctx.reply("📌 پین شد.")


@command("آنپین", "unpin", category="گروه", description="برداشتن پین")
async def unpin_cmd(ctx) -> None:
    _require_group(ctx)
    reply = await ctx.reply_message()
    await ctx.client.unpin_message(await _chat(ctx), reply.id if reply else None)
    await ctx.reply("📌 پین برداشته شد.")


# --------------------------------------------------------------------- members
@command("سکوت", "mute", category="گروه", description="سکوت کاربر (با مدت اختیاری)")
async def mute_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    user = await ctx.target(0)
    duration = None
    if len(ctx.args) > 1:
        duration = parse_duration(" ".join(ctx.args[1:]))
    until = now() + timedelta(seconds=duration) if duration else None
    await ctx.client.edit_permissions(chat, user, until_date=until, send_messages=False)
    suffix = f" برای {human_delta(duration)}" if duration else " برای همیشه"
    await ctx.reply(f"🔇 {esc(display_name(user))}{suffix} سکوت شد.")


@command("آزاد", "unmute", category="گروه", description="رفع سکوت کاربر")
async def unmute_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    user = await ctx.target(0)
    await ctx.client.edit_permissions(chat, user, send_messages=True)
    await ctx.reply(f"🔊 سکوت {esc(display_name(user))} برداشته شد.")


@command("بن", "ban", category="گروه", description="بن کردن کاربر")
async def ban_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    user = await ctx.target(0)
    await ctx.client.edit_permissions(chat, user, view_messages=False)
    await ctx.reply(f"🚫 {esc(display_name(user))} بن شد.")


@command("آنبن", "unban", category="گروه", description="آنبن کردن کاربر")
async def unban_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    user = await ctx.target(0)
    await ctx.client.edit_permissions(chat, user, view_messages=True)
    await ctx.reply(f"✅ {esc(display_name(user))} آنبن شد.")


@command("اخراج", "kick", category="گروه", description="اخراج کاربر از گروه")
async def kick_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    user = await ctx.target(0)
    await ctx.client.kick_participant(chat, user)
    await ctx.reply(f"👢 {esc(display_name(user))} اخراج شد.")


@command("ادمین", "promote", category="گروه", description="ادمین کردن کاربر")
async def promote_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    user = await ctx.target(0)
    await ctx.client.edit_admin(
        chat,
        user,
        change_info=True,
        delete_messages=True,
        ban_users=True,
        invite_users=True,
        pin_messages=True,
        manage_call=True,
        add_admins=False,
    )
    await ctx.reply(f"👑 {esc(display_name(user))} ادمین شد.")


@command("عزل", "demote", category="گروه", description="عزل ادمین")
async def demote_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    user = await ctx.target(0)
    await ctx.client.edit_admin(chat, user)
    await ctx.reply(f"⬇️ {esc(display_name(user))} عزل شد.")


@command("تاگال", "tagall", "همه", category="گروه", description="منشن کردن همه اعضا")
async def tagall_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    text = ctx.args_str or "📢 توجه!"
    participants = await ctx.client.get_participants(chat, limit=120)
    mentions = [
        link_user(user.id, display_name(user))
        for user in participants
        if not getattr(user, "bot", False) and user.id != ctx.sender_id
    ]
    if not mentions:
        await ctx.reply("👥 عضوی پیدا نشد.")
        return

    header = await ctx.respond(f"📢 <b>{esc(text)}</b>")
    sent = 0
    batch: list[str] = []
    for mention in mentions:
        batch.append(mention)
        if len(batch) == 5:
            await ctx.respond("، ".join(batch))
            sent += 1
            batch = []
            await asyncio.sleep(1.5)
    if batch:
        await ctx.respond("، ".join(batch))
        sent += 1
    try:
        await header.delete()
    except Exception:  # noqa: BLE001
        pass
    await ctx.bot.log_event(f"📢 tagall در {esc(display_name(chat))} — {fa_num(sent)} پیام")


@command("ادمینها", "admins", category="گروه", description="لیست ادمین‌های گروه")
async def admins_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    admins = await ctx.client.get_participants(chat, filter=ChannelParticipantsAdmins)
    lines = [f"👑 <b>ادمین‌های {esc(display_name(chat))}</b>", "━━━━━━━━━━━━━━━━━━"]
    for user in admins[:40]:
        badge = "👤" if not getattr(user, "bot", False) else "🤖"
        lines.append(f"  {badge} {esc(display_name(user))} — <code>{user.id}</code>")
    await ctx.reply("\n".join(lines))


@command("اعضا", "members", category="گروه", description="تعداد و لیست اعضا")
async def members_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    total = 0
    try:
        full = await ctx.client(functions.channels.GetFullChannelRequest(chat))
        total = full.full_chat.participants_count or 0
    except Exception:  # noqa: BLE001
        pass
    sample = await ctx.client.get_participants(chat, limit=15)
    lines = [
        f"👥 <b>{esc(display_name(chat))}</b>",
        f"📊 تعداد: <b>{fa_num(total or len(sample))}</b>",
        "━━━━━━━━━━━━━━━━━━",
    ]
    for user in sample:
        lines.append(f"  ▫️ {esc(display_name(user))} — <code>{user.id}</code>")
    await ctx.reply("\n".join(lines))


@command("لینک", "link", "invite", category="گروه", description="ساخت لینک دعوت")
async def invite_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    try:
        result = await ctx.client(functions.messages.ExportChatInviteRequest(peer=chat))
        await ctx.reply(f"🔗 لینک دعوت:\n<code>{esc(result.link)}</code>")
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"ساخت لینک ممکن نشد: {esc(exc)}") from exc


@command("باطل لینک", "revoke invite", category="گروه", description="باطل کردن لینک دعوت فعلی")
async def revoke_invite_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    try:
        result = await ctx.client(functions.messages.ExportChatInviteRequest(peer=chat, revoked=True))
        await ctx.reply(
            "♻️ لینک قبلی باطل شد.\n"
            f"🔗 لینک جدید:\n<code>{esc(getattr(result, 'link', '—'))}</code>"
        )
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"باطل‌سازی لینک ناموفق: {esc(exc)}") from exc


@command("عنوان", "settitle", category="گروه", description="تغییر عنوان گروه")
async def set_title_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    if not ctx.args_str:
        raise CommandError("عنوان جدید را بنویس. مثال: <code>.عنوان گروه من</code>")
    title = ctx.args_str[:128]
    await ctx.client(functions.messages.EditChatTitleRequest(chat_id=chat.id, title=title))
    # also try channels API for supergroups
    try:
        await ctx.client(functions.channels.EditTitleRequest(channel=chat, title=title))
    except Exception:  # noqa: BLE001
        pass
    # keep locked title in sync
    locks = dict(await ctx.bot.db.get_setting("group_title_locks", {}) or {})
    if str(ctx.chat_id) in locks:
        locks[str(ctx.chat_id)] = title
        await ctx.bot.db.set_setting("group_title_locks", locks)
    await ctx.reply(f"✅ عنوان گروه شد: <b>{esc(title)}</b>")


@command("بیو گروه", "setchatbio", category="گروه", description="تنظیم توضیحات گروه")
async def set_chat_bio_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    if not ctx.args_str:
        raise CommandError("متن بیو/توضیحات را بنویس.")
    about = ctx.args_str[:255]
    try:
        await ctx.client(functions.messages.EditChatAboutRequest(peer=chat, about=about))
        await ctx.reply("✅ توضیحات گروه به‌روز شد.")
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"تنظیم توضیحات ناموفق: {esc(exc)}") from exc


@command("قفل عنوان", "lock title", category="گروه", description="قفل عنوان گروه (برگشت خودکار)")
async def lock_title_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    title = getattr(chat, "title", None) or display_name(chat)
    locks = dict(await ctx.bot.db.get_setting("group_title_locks", {}) or {})
    locks[str(ctx.chat_id)] = title
    await ctx.bot.db.set_setting("group_title_locks", locks)
    await ctx.reply(f"🔐 عنوان قفل شد روی:\n<b>{esc(title)}</b>")


@command("باز عنوان", "unlock title", category="گروه", description="برداشتن قفل عنوان")
async def unlock_title_cmd(ctx) -> None:
    _require_group(ctx)
    locks = dict(await ctx.bot.db.get_setting("group_title_locks", {}) or {})
    if str(ctx.chat_id) in locks:
        del locks[str(ctx.chat_id)]
        await ctx.bot.db.set_setting("group_title_locks", locks)
        await ctx.reply("🔓 قفل عنوان برداشته شد.")
    else:
        await ctx.reply("قفل عنوان برای این گروه فعال نبود.")


@command("اسلومود", "slowmode", category="گروه", description="فاصله ارسال پیام اعضا (ثانیه)")
async def slowmode_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    if not ctx.args or not ctx.args[0].isdigit():
        raise CommandError("ثانیه را بده. مثال: <code>.اسلومود 10</code> (۰ = خاموش)")
    seconds = max(0, min(3600, int(ctx.args[0])))
    try:
        await ctx.client(
            functions.channels.ToggleSlowModeRequest(channel=chat, seconds=seconds)
        )
        if seconds == 0:
            await ctx.reply("⏱ اسلومود خاموش شد.")
        else:
            await ctx.reply(f"⏱ اسلومود روی <b>{fa_num(seconds)}</b> ثانیه تنظیم شد.")
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"اسلومود فقط در سوپرگروه کار می‌کند: {esc(exc)}") from exc


# ---------------------------------------------------------------------- locks
@command("قفل", "lock", category="گروه", description="بستن ارسال پیام برای اعضا")
async def lock_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    await ctx.client.edit_permissions(chat, send_messages=False)
    await ctx.reply("🔒 گروه قفل شد؛ فقط ادمین‌ها می‌توانند پیام بدهند.")


@command("بازکردن", "unlock", category="گروه", description="باز کردن ارسال پیام")
async def unlock_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    await ctx.client.edit_permissions(chat, send_messages=True)
    await ctx.reply("🔓 گروه باز شد.")


# --------------------------------------------------------------------- warns
@command("سقف اخطار", "warnlimit", category="گروه", description="تعیین سقف اخطار این گروه")
async def warn_limit_cmd(ctx) -> None:
    _require_group(ctx)
    if not ctx.args or not ctx.args[0].isdigit():
        current = int((await ctx.bot.db.get_setting(f"warn_limit_{ctx.chat_id}", WARN_LIMIT)) or WARN_LIMIT)
        await ctx.reply(f"⚠️ سقف فعلی: <b>{fa_num(current)}</b>\nمثال: <code>.سقف اخطار 5</code>")
        return
    limit = max(1, min(20, int(ctx.args[0])))
    await ctx.bot.db.set_setting(f"warn_limit_{ctx.chat_id}", limit)
    await ctx.reply(f"✅ سقف اخطار این گروه: <b>{fa_num(limit)}</b>")


@command("اخطار", "warn", category="گروه", description="اخطار دادن به کاربر")
async def warn_cmd(ctx) -> None:
    _require_group(ctx)
    chat = await _chat(ctx)
    await _admin_or_die(ctx, chat)
    user = await ctx.target(0)
    reason = " ".join(ctx.args[1:]) or "بدون دلیل"
    limit = int((await ctx.bot.db.get_setting(f"warn_limit_{chat.id}", WARN_LIMIT)) or WARN_LIMIT)
    count = await ctx.bot.db.warn_add(chat.id, user.id, reason)
    action = (await ctx.bot.db.get_setting(f"warn_action_{chat.id}", "mute")) or "mute"
    if count >= limit:
        if action == "ban":
            await ctx.client.edit_permissions(chat, user, view_messages=False)
            penalty = "بن شد"
        elif action == "kick":
            await ctx.client.kick_participant(chat, user)
            penalty = "اخراج شد"
        else:
            await ctx.client.edit_permissions(
                chat, user, until_date=now() + timedelta(hours=1), send_messages=False
            )
            penalty = "۱ ساعت سکوت شد"
        await ctx.bot.db.warn_reset(chat.id, user.id)
        await ctx.reply(
            f"⛔️ {esc(display_name(user))} به سقف {fa_num(limit)} اخطار رسید و {penalty}."
        )
    else:
        await ctx.reply(
            f"⚠️ اخطار {fa_num(count)} از {fa_num(limit)} برای "
            f"{esc(display_name(user))}\n📝 {esc(reason)}"
        )


@command("اقدام اخطار", "warnaction", category="گروه", description="اقدام سقف: mute|kick|ban")
async def warn_action_cmd(ctx) -> None:
    _require_group(ctx)
    choice = (ctx.args[0].lower() if ctx.args else "").strip()
    mapping = {
        "mute": "mute", "سکوت": "mute",
        "kick": "kick", "اخراج": "kick",
        "ban": "ban", "بن": "ban",
    }
    if choice not in mapping:
        current = (await ctx.bot.db.get_setting(f"warn_action_{ctx.chat_id}", "mute")) or "mute"
        await ctx.reply(
            f"اقدام فعلی: <b>{esc(current)}</b>\n"
            "مثال: <code>.اقدام اخطار mute</code> یا <code>kick</code> یا <code>ban</code>"
        )
        return
    await ctx.bot.db.set_setting(f"warn_action_{ctx.chat_id}", mapping[choice])
    await ctx.reply(f"✅ اقدام سقف اخطار: <b>{esc(mapping[choice])}</b>")


@command("اخطارها", "warns", category="گروه", description="تعداد اخطارهای کاربر")
async def warns_cmd(ctx) -> None:
    _require_group(ctx)
    user = await ctx.target(0)
    limit = int((await ctx.bot.db.get_setting(f"warn_limit_{ctx.chat_id}", WARN_LIMIT)) or WARN_LIMIT)
    count = await ctx.bot.db.warn_count(ctx.chat_id, user.id)
    await ctx.reply(f"⚠️ {esc(display_name(user))}: {fa_num(count)} اخطار از {fa_num(limit)}")


@command("پاک اخطار", "resetwarn", category="گروه", description="صفر کردن اخطارها")
async def reset_warn(ctx) -> None:
    _require_group(ctx)
    user = await ctx.target(0)
    await ctx.bot.db.warn_reset(ctx.chat_id, user.id)
    await ctx.reply(f"🧹 اخطارهای {esc(display_name(user))} پاک شد.")


# ------------------------------------------------------------------- welcome
@command("خوشامد", "setwelcome", category="گروه", description="متن خوش‌آمد: {name} {chat}")
async def set_welcome(ctx) -> None:
    _require_group(ctx)
    if not ctx.args_str:
        raise CommandError(
            "متن را بده. متغیرها: <code>{name}</code> و <code>{chat}</code>\n"
            "مثال: <code>خوشامد {name} به {chat}</code>"
        )
    await ctx.bot.db.welcome_set(ctx.chat_id, ctx.args_str)
    await ctx.bot.set_feature("auto_welcome", True)
    await ctx.reply("✅ پیام خوش‌آمد ثبت و فعال شد.")


@command("خوشامد روشن", "welcome on", category="گروه", description="فعال کردن خوش‌آمد")
async def welcome_on(ctx) -> None:
    _require_group(ctx)
    await ctx.bot.db.welcome_toggle(ctx.chat_id, True)
    await ctx.bot.set_feature("auto_welcome", True)
    await ctx.reply("👋 خوش‌آمد فعال شد.")


@command("خوشامد خاموش", "welcome off", category="گروه", description="خاموش کردن خوش‌آمد")
async def welcome_off(ctx) -> None:
    _require_group(ctx)
    await ctx.bot.db.welcome_toggle(ctx.chat_id, False)
    await ctx.reply("👋 خوش‌آمد خاموش شد.")


def setup(bot: Any) -> None:
    @bot.client.on(events.ChatAction())
    async def on_join(event: Any) -> None:
        if not bot.feature("auto_welcome"):
            return
        if not (event.user_joined or event.user_added):
            return
        row = await bot.db.welcome_get(event.chat_id)
        if row is None or not row["enabled"]:
            return
        try:
            user = await event.get_user()
            text = row["body"].replace("{name}", display_name(user)).replace(
                "{chat}", display_name(event.chat)
            )
            sent = await event.respond(
                f"👋 {text}", parse_mode="html", link_preview=False
            )
            bot.mark_own(sent)
        except Exception as exc:  # noqa: BLE001
            log.warning("welcome failed: %s", exc)

    # restore locked group titles
    @bot.client.on(events.ChatAction())
    async def on_title_change(event: Any) -> None:
        if not getattr(event, "new_title", None):
            return
        try:
            locks = await bot.db.get_setting("group_title_locks", {}) or {}
            locked = locks.get(str(event.chat_id))
            if not locked:
                return
            if event.new_title == locked:
                return
            chat = await event.get_chat()
            try:
                await bot.client(functions.channels.EditTitleRequest(channel=chat, title=locked))
            except Exception:
                try:
                    await bot.client(
                        functions.messages.EditChatTitleRequest(chat_id=chat.id, title=locked)
                    )
                except Exception as exc:  # noqa: BLE001
                    log.warning("title restore failed: %s", exc)
                    return
            try:
                await event.respond(
                    f"🔐 عنوان قفل است و به <b>{esc(locked)}</b> برگشت.",
                    parse_mode="html",
                )
            except Exception:  # noqa: BLE001
                pass
        except Exception as exc:  # noqa: BLE001
            log.warning("title lock handler: %s", exc)
