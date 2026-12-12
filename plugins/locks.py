"""
Privacy & presence: PV lock, auto-signature, always-online, read receipts, typing.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import secrets
import time
from typing import Any

from telethon import events, functions
from telethon.tl.functions.contacts import BlockRequest, UnblockRequest

from core.context import CommandError
from core.decorators import command
from core.utils import display_name, esc, fa_num

log = logging.getLogger("nexus.locks")

_wrong_attempts: dict[int, int] = {}
_last_warn: dict[int, float] = {}
WARN_COOLDOWN = 90
MAX_ATTEMPTS = 3


def _hash(password: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{password}".encode()).hexdigest()


def setup(bot: Any) -> None:
    # ---------------------------------------------------- content locks (PV)
    @bot.client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
    async def content_locks(event: Any) -> None:
        if event.sender_id == bot.owner_id:
            return
        if getattr(event.sender, "bot", False):
            return
        if await bot.db.exempt_has("pvlock", event.sender_id):
            return

        reason = None
        msg = event.message

        if bot.feature("lock_forward") and event.fwd_from:
            reason = "فوروارد"
        elif bot.feature("lock_sticker") and msg.sticker:
            reason = "استیکر"
        elif bot.feature("lock_voice") and (msg.voice or msg.video_note):
            reason = "ویس/ویدیومسیج"
        elif bot.feature("lock_file") and msg.document and not (msg.sticker or msg.voice or msg.video_note or msg.gif or msg.video or msg.photo):
            reason = "فایل"
        elif bot.feature("lock_contact") and (msg.contact or msg.geo or msg.venue):
            reason = "مخاطب/لوکیشن"
        elif bot.feature("lock_media") and (msg.photo or msg.video or msg.gif or msg.animation):
            reason = "مدیا"
        elif bot.feature("lock_link") and event.raw_text:
            import re as _re
            if _re.search(r"(https?://|t\.me/|www\.|@\w{4,})", event.raw_text, _re.I):
                reason = "لینک"

        if reason:
            try:
                await event.delete()
            except Exception:
                pass
            last = _last_warn.get(event.sender_id, 0.0)
            if time.monotonic() - last > WARN_COOLDOWN:
                _last_warn[event.sender_id] = time.monotonic()
                try:
                    sent = await event.respond(f"🚫 ارسال <b>{reason}</b> در این چت مجاز نیست.")
                    bot.mark_own(sent)
                except Exception:
                    pass
            return

    # ------------------------------------------------------------ PV lock (password)
    @bot.client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
    async def pv_guard(event: Any) -> None:
        if not bot.feature("pvlock"):
            return
        if not event.raw_text or event.sender_id == bot.owner_id:
            return
        if getattr(event.sender, "bot", False):
            return

        password_hash = await bot.db.get_setting("pvlock_hash", "")
        if not password_hash:
            return
        if await bot.db.exempt_has("pvlock", event.sender_id):
            return

        salt = await bot.db.get_setting("pvlock_salt", "")
        text = event.raw_text.strip()
        if _hash(text, salt) == password_hash:
            await bot.db.exempt_add("pvlock", event.sender_id)
            _wrong_attempts.pop(event.sender_id, None)
            try:
                await event.delete()
            except Exception:  # noqa: BLE001
                pass
            sent = await event.respond("🔓 قفل باز شد. حالا می‌توانی پیام بدهی.")
            bot.mark_own(sent)
            await bot.notify(f"🔓 <b>{esc(display_name(event.sender))}</b> رمز پیوی را زد.")
            return

        attempts = _wrong_attempts.get(event.sender_id, 0) + 1
        _wrong_attempts[event.sender_id] = attempts

        if attempts >= MAX_ATTEMPTS:
            try:
                await bot.client(BlockRequest(id=event.sender_id))
                await bot.notify(
                    f"🚫 <b>{esc(display_name(event.sender))}</b> بعد از {fa_num(attempts)} "
                    "تلاش ناموفق بلاک شد."
                )
            except Exception as exc:  # noqa: BLE001
                log.warning("block failed: %s", exc)
            return

        last = _last_warn.get(event.sender_id, 0.0)
        if time.monotonic() - last < WARN_COOLDOWN:
            return
        _last_warn[event.sender_id] = time.monotonic()
        sent = await event.respond(
            "🔐 <b>این چت قفل است</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "برای ادامه، رمز را ارسال کن.\n"
            f"<i>تلاش {fa_num(attempts)} از {fa_num(MAX_ATTEMPTS)}</i>"
        )
        bot.mark_own(sent)

    # ------------------------------------------------------- read receipts
    @bot.client.on(events.NewMessage(incoming=True))
    async def receipts(event: Any) -> None:
        if not bot.feature("read_receipts"):
            return
        try:
            await bot.client.send_read_acknowledge(event.chat_id)
        except Exception:  # noqa: BLE001
            pass

    # ------------------------------------------------------------- typing
    @bot.client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
    async def typing(event: Any) -> None:
        if not bot.feature("typing_sim"):
            return
        if event.sender_id == bot.owner_id:
            return
        try:
            async with bot.client.action(event.chat_id, "typing"):
                await asyncio.sleep(1.5)
        except Exception:  # noqa: BLE001
            pass

    # ---------------------------------------------------------- signature + hashtag
    @bot.client.on(events.NewMessage(outgoing=True))
    async def signer(event: Any) -> None:
        if event.id in bot._own_set or not event.raw_text:
            return
        if event.message.media or event.fwd_from:
            return
        cmd, _, _ = bot.parse(event.raw_text)
        if cmd is not None:
            return

        text = event.raw_text
        changed = False

        # --- hashtag ---
        if bot.feature("hashtag"):
            tags = await bot.db.get_setting("hashtags", "") or ""
            if tags and tags not in text:
                text = f"{text}\n\n{tags}"
                changed = True

        # --- signature (global or local) ---
        use_sign = bot.feature("sign")
        if not use_sign and bot.feature("sign_local"):
            chats = await bot.db.get_setting("sign_chats", []) or []
            use_sign = str(event.chat_id) in [str(c) for c in chats]
        if use_sign:
            signature = await bot.db.get_setting("signature", "") or ""
            if signature and not text.strip().endswith(signature.strip()):
                text = f"{text}\n\n{signature}"
                changed = True

        if changed:
            try:
                await event.edit(text, parse_mode=None)
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------------- always online
    async def online_tick() -> None:
        if not bot.feature("always_online"):
            return
        try:
            await bot.client(functions.account.UpdateStatusRequest(offline=False))
        except Exception:  # noqa: BLE001
            pass

    bot.add_interval("always_online", online_tick, 60, run_now=False)


# --------------------------------------------------------------------- commands
@command("قفل پیوی روشن", "pvlock on", category="امنیت", description="قفل کردن چت خصوصی با رمز")
async def pvlock_on(ctx) -> None:
    password = ctx.args_str
    if not password:
        current = await ctx.bot.db.get_setting("pvlock_hash", "")
        if current:
            await ctx.bot.set_feature("pvlock", True)
            await ctx.reply("🔐 قفل پیوی فعال شد (رمز قبلی).")
            return
        raise CommandError("یک رمز بده. مثال: <code>قفل پیوی روشن 1234</code>")
    salt = secrets.token_hex(8)
    await ctx.bot.db.set_setting("pvlock_salt", salt)
    await ctx.bot.db.set_setting("pvlock_hash", _hash(password, salt))
    await ctx.bot.set_feature("pvlock", True)
    await ctx.reply(
        "🔐 <b>قفل پیوی فعال شد</b>\n"
        "هر کسی پیام بدهد باید رمز را بفرستد.\n"
        "<i>رمز را برای امنیت بیشتر بعداً حذف کن.</i>"
    )
    try:
        await ctx.delete()
    except Exception:  # noqa: BLE001
        pass


@command("قفل پیوی خاموش", "pvlock off", category="امنیت", description="خاموش کردن قفل پیوی")
async def pvlock_off(ctx) -> None:
    await ctx.bot.set_feature("pvlock", False)
    await ctx.reply("🔓 قفل پیوی خاموش شد.")


# ---- content lock toggles ----
_LOCK_CMDS = [
    ("قفل مدیا", "lock_media", "مدیا (عکس/ویدیو/گیف)"),
    ("قفل لینک", "lock_link", "لینک"),
    ("قفل فوروارد", "lock_forward", "فوروارد"),
    ("قفل استیکر", "lock_sticker", "استیکر"),
    ("قفل ویس", "lock_voice", "ویس و ویدیومسیج"),
    ("قفل فایل", "lock_file", "فایل"),
    ("قفل مخاطب", "lock_contact", "مخاطب و لوکیشن"),
]


def _make_lock_cmds():
    for fa_name, key, label in _LOCK_CMDS:
        async def _on(ctx, _key=key, _label=label):
            await ctx.bot.set_feature(_key, True)
            await ctx.reply(f"🔒 قفل {_label} روشن شد.")

        async def _off(ctx, _key=key, _label=label):
            await ctx.bot.set_feature(_key, False)
            await ctx.reply(f"🔓 قفل {_label} خاموش شد.")

        _on.__name__ = f"{key}_on"
        _off.__name__ = f"{key}_off"
        command(f"{fa_name} روشن", f"{key} on", category="امنیت", description=f"قفل {_label}")(_on)
        command(f"{fa_name} خاموش", f"{key} off", category="امنیت", description=f"خاموش قفل {_label}")(_off)


_make_lock_cmds()


@command("وضعیت قفل", "locks status", category="امنیت", description="وضعیت همه قفل‌های پیوی")
async def locks_status(ctx) -> None:
    lines = ["🔐 <b>وضعیت قفل‌های پیوی</b>", "━━━━━━━━━━━━━━━━━━"]
    items = [("قفل رمز", "pvlock")] + [(label, key) for _, key, label in _LOCK_CMDS]
    for label, key in items:
        on = ctx.bot.feature(key)
        lines.append(f"{'🟢' if on else '⚪️'} {label}")
    await ctx.reply("\n".join(lines))


@command("لیست سفید", "whitelist", category="امنیت", description="کاربران آزادشده از قفل پیوی")
async def whitelist(ctx) -> None:
    if ctx.args and ctx.args[0].lower() in {"add", "افزودن"}:
        user = await ctx.target(1)
        await ctx.bot.db.exempt_add("pvlock", user.id)
        await ctx.reply(f"✅ {esc(display_name(user))} به لیست سفید اضافه شد.")
        return
    if ctx.args and ctx.args[0].lower() in {"del", "remove", "حذف"}:
        user = await ctx.target(1)
        await ctx.bot.db.exempt_remove("pvlock", user.id)
        await ctx.reply(f"🗑 {esc(display_name(user))} از لیست سفید حذف شد.")
        return

    ids = await ctx.bot.db.exempt_list("pvlock")
    if not ids:
        await ctx.reply("📭 لیست سفید خالی است.")
        return
    lines = ["🤍 <b>لیست سفید</b>", "━━━━━━━━━━━━━━━━━━"]
    for user_id in ids[:40]:
        try:
            user = await ctx.client.get_entity(user_id)
            lines.append(f"  ▫️ {esc(display_name(user))} — <code>{user_id}</code>")
        except Exception:  # noqa: BLE001
            lines.append(f"  ▫️ <code>{user_id}</code>")
    await ctx.reply("\n".join(lines))


@command("آنبلاک", "unblock", category="امنیت", description="آنبلاک کردن کاربر")
async def unblock(ctx) -> None:
    user = await ctx.target(0)
    await ctx.client(UnblockRequest(id=user.id))
    await ctx.bot.db.exempt_add("pvlock", user.id)
    _wrong_attempts.pop(user.id, None)
    await ctx.reply(f"✅ {esc(display_name(user))} آنبلاک شد.")


@command("امضا", "setsign", category="امضا", description="تعیین امضای خودکار")
async def set_sign(ctx) -> None:
    if not ctx.args_str:
        current = await ctx.bot.db.get_setting("signature", "")
        await ctx.reply(f"🖊 امضای فعلی:\n<code>{esc(current or '—')}</code>")
        return
    await ctx.bot.db.set_setting("signature", ctx.args_str)
    await ctx.bot.set_feature("sign", True)
    await ctx.reply(f"🖊 امضا ثبت شد:\n<code>{esc(ctx.args_str)}</code>")


@command("حذف امضا", "delsign", category="امضا", description="حذف امضا")
async def del_sign(ctx) -> None:
    await ctx.bot.db.set_setting("signature", "")
    await ctx.bot.set_feature("sign", False)
    await ctx.bot.set_feature("sign_local", False)
    await ctx.reply("🗑 امضا حذف شد.")


@command("امضا همگانی روشن", "sign global on", category="امضا", description="امضا روی همه چت‌ها")
async def sign_global_on(ctx) -> None:
    await ctx.bot.set_feature("sign", True)
    await ctx.bot.set_feature("sign_local", False)
    await ctx.reply("🖊 امضای همگانی روشن شد.")


@command("امضا همگانی خاموش", "sign global off", category="امضا")
async def sign_global_off(ctx) -> None:
    await ctx.bot.set_feature("sign", False)
    await ctx.reply("امضای همگانی خاموش شد.")


@command("امضا اینجا", "sign here", category="امضا", description="امضا فقط در این چت")
async def sign_here(ctx) -> None:
    chats = list(await ctx.bot.db.get_setting("sign_chats", []) or [])
    cid = str(ctx.chat_id)
    if cid not in chats:
        chats.append(cid)
        await ctx.bot.db.set_setting("sign_chats", chats)
    await ctx.bot.set_feature("sign_local", True)
    await ctx.reply("✅ امضا برای این چت فعال شد.")


@command("هشتگ", "sethashtag", "hashtag", category="امضا", description="تنظیم هشتگ خودکار")
async def set_hashtag(ctx) -> None:
    if not ctx.args_str:
        current = await ctx.bot.db.get_setting("hashtags", "") or ""
        await ctx.reply(f"#️⃣ هشتگ فعلی:\n<code>{esc(current or '—')}</code>")
        return
    await ctx.bot.db.set_setting("hashtags", ctx.args_str)
    await ctx.bot.set_feature("hashtag", True)
    await ctx.reply(f"#️⃣ هشتگ ثبت شد:\n<code>{esc(ctx.args_str)}</code>")


@command("هشتگ روشن", "hashtag on", category="امضا")
async def hashtag_on(ctx) -> None:
    await ctx.bot.set_feature("hashtag", True)
    await ctx.reply("#️⃣ هشتگ خودکار روشن شد.")


@command("هشتگ خاموش", "hashtag off", category="امضا")
async def hashtag_off(ctx) -> None:
    await ctx.bot.set_feature("hashtag", False)
    await ctx.reply("هشتگ خودکار خاموش شد.")


@command("آنلاین روشن", "online on", category="وضعیت", description="همیشه آنلاین")
async def online_on(ctx) -> None:
    await ctx.bot.set_feature("always_online", True)
    await ctx.client(functions.account.UpdateStatusRequest(offline=False))
    await ctx.reply("🟢 حالت همیشه آنلاین روشن شد.")


@command("آنلاین خاموش", "online off", category="وضعیت", description="خاموش کردن آنلاین دائمی")
async def online_off(ctx) -> None:
    await ctx.bot.set_feature("always_online", False)
    await ctx.client(functions.account.UpdateStatusRequest(offline=True))
    await ctx.reply("⚪️ حالت همیشه آنلاین خاموش شد.")


@command("خواندن روشن", "read on", category="وضعیت", description="خواندن خودکار پیام‌ها")
async def read_on(ctx) -> None:
    await ctx.bot.set_feature("read_receipts", True)
    await ctx.reply("👀 خواندن خودکار روشن شد.")


@command("خواندن خاموش", "read off", category="وضعیت", description="خاموش کردن خواندن خودکار")
async def read_off(ctx) -> None:
    await ctx.bot.set_feature("read_receipts", False)
    await ctx.reply("👀 خواندن خودکار خاموش شد.")


@command("تایپ روشن", "typing on", category="وضعیت", description="شبیه‌سازی تایپ")
async def typing_on(ctx) -> None:
    await ctx.bot.set_feature("typing_sim", True)
    await ctx.reply("⌨️ شبیه‌سازی تایپ روشن شد.")


@command("تایپ خاموش", "typing off", category="وضعیت", description="خاموش کردن شبیه‌سازی تایپ")
async def typing_off(ctx) -> None:
    await ctx.bot.set_feature("typing_sim", False)
    await ctx.reply("⌨️ شبیه‌سازی تایپ خاموش شد.")
