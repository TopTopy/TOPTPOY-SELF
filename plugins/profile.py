"""
Profile automation: live clock in bio/name, Jalali date, rotating bios.
Also the manual profile commands (name, bio, photo).
"""
from __future__ import annotations

import logging
import os
import random
import tempfile
import time
from typing import Any

from telethon import functions
from telethon.tl.functions.photos import DeletePhotosRequest, UploadProfilePhotoRequest

from core.context import CommandError
from core.decorators import command
from core.utils import (
    clock_str, esc, fa_num, jalali_date, now, fancy_clock,
    moon_or_sun, style_digits, list_clock_fonts, CLOCK_FONT_KEYS,
)

log = logging.getLogger("nexus.profile")

RANDOM_BIOS = [
    "« هرچه پیش آید، خوش آید »",
    "آرام باش، همه چیز درست می‌شود.",
    "زندگی کوتاه‌تر از آن است که بخواهی نگران باشی.",
    "سکوت، بهترین جواب بعضی‌هاست.",
    "در حال ساختن چیزی که دوستش دارم.",
    "امروز بهتر از دیروز.",
    "بی‌خیالِ دنیا، ما کارِ خودمان را می‌کنیم.",
    "هر روز یک شروع تازه است.",
    "خوب باش، حتی اگر دنیا خوب نباشد.",
    "به امید روزهای روشن‌تر.",
]

_MIN_UPDATE_GAP = 55  # seconds — Telegram dislikes rapid profile edits


async def _pick_clock_style(bot: Any) -> str:
    """Return current clock font style (supports random rotation)."""
    if await bot.db.get_setting("clock_random", False):
        # change font roughly every minute
        minute_key = int(time.time() // 60)
        last_key = int(await bot.db.get_setting("clock_random_key", -1) or -1)
        if minute_key != last_key:
            from core.utils import CLOCK_FONT_KEYS
            style = random.choice(CLOCK_FONT_KEYS)
            await bot.db.set_setting("clock_style", style)
            await bot.db.set_setting("clock_random_key", minute_key)
            return style
    return (await bot.db.get_setting("clock_style", "bold") or "bold")


async def _apply_profile(bot: Any, force: bool = False) -> None:
    """Recompute the profile strings and push them if something changed.
    ONYX style: first_name stays fixed, clock sits next to original last_name.
    """
    state = bot._profile_state  # type: ignore[attr-defined]
    if not force and time.monotonic() - state["last_update"] < _MIN_UPDATE_GAP:
        return

    dt = now(bot.config.timezone)
    style = await _pick_clock_style(bot)
    clock = fancy_clock(dt, style=style)

    # ---- BIO ----
    base_bio = await bot.db.get_setting("base_bio", "") or ""
    parts: list[str] = []
    if bot.feature("clock_bio"):
        parts.append(clock)
    if bot.feature("jalali_bio"):
        parts.append(jalali_date(dt, fa=True))
    if base_bio:
        parts.append(base_bio)
    desired_bio = " | ".join(parts) if parts else ""

    if desired_bio != state["bio"]:
        try:
            # Telegram bio limit: 70 normal / 140 premium — we keep 70 safe
            await bot.client(functions.account.UpdateProfileRequest(about=desired_bio[:70]))
            state["bio"] = desired_bio
            state["last_update"] = time.monotonic()
        except Exception as exc:  # noqa: BLE001
            log.warning("bio update failed: %s", exc)

    # ---- LAST NAME (ONYX style) ----
    # Keep original last name and append clock: "رضایی 𝟏𝟐:𝟑𝟖"
    if bot.feature("clock_name"):
        base_last = await bot.db.get_setting("base_last_name", "") or ""
        # Strip any previous clock that might have been left
        # (simple heuristic: remove trailing fancy time patterns)
        desired_last = f"{base_last} {clock}".strip() if base_last else clock
        if desired_last != state["last_name"]:
            try:
                await bot.client(functions.account.UpdateProfileRequest(last_name=desired_last[:64]))
                state["last_name"] = desired_last
                state["last_update"] = time.monotonic()
            except Exception:  # noqa: BLE001
                pass
    elif state["last_name"]:
        # clock_name was switched off — restore the stored last name
        restore = await bot.db.get_setting("base_last_name", "") or ""
        try:
            await bot.client(functions.account.UpdateProfileRequest(last_name=restore))
            state["last_name"] = ""
        except Exception:  # noqa: BLE001
            pass


async def _random_bio_loop(bot: Any) -> None:
    last = float(await bot.db.get_setting("random_bio_at", 0) or 0)
    if time.time() - last < 6 * 3600:
        return
    base_bio = random.choice(RANDOM_BIOS)
    await bot.db.set_setting("base_bio", base_bio)
    await bot.db.set_setting("random_bio_at", time.time())
    await _apply_profile(bot, force=True)


def setup(bot: Any) -> None:
    bot._profile_state = {"bio": None, "last_name": "", "last_update": 0.0}  # type: ignore[attr-defined]

    async def profile_tick() -> None:
        if bot.feature("random_bio"):
            await _random_bio_loop(bot)
        if bot.feature("clock_bio") or bot.feature("clock_name") or bot.feature("jalali_bio"):
            await _apply_profile(bot)
        elif bot._profile_state["bio"]:  # type: ignore[attr-defined]
            # all automation turned off → clean the bio once
            base_bio = await bot.db.get_setting("base_bio", "") or ""
            try:
                await bot.client(functions.account.UpdateProfileRequest(about=base_bio[:70]))
                bot._profile_state["bio"] = base_bio  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001
                pass

    bot.add_interval("profile_clock", profile_tick, 30, run_now=True)


# --------------------------------------------------------------------- commands
@command("ساعت روشن", "time on", "ساعت بیو روشن", "time bio on", category="پروفایل",
         description="ساعت زنده روی بیو")
async def clock_on(ctx) -> None:
    await ctx.bot.set_feature("clock_bio", True)
    await _apply_profile(ctx.bot, force=True)
    await ctx.reply("🕒 ساعت روی بیو روشن شد.")


@command("ساعت خاموش", "time off", "ساعت بیو خاموش", "time bio off", category="پروفایل",
         description="خاموش کردن ساعت بیو")
async def clock_off(ctx) -> None:
    await ctx.bot.set_feature("clock_bio", False)
    await _apply_profile(ctx.bot, force=True)
    await ctx.reply("🕒 ساعت بیو خاموش شد.")


@command("ساعت نام روشن", "name clock on", category="پروفایل", description="ساعت روی فامیلی (سبک ONYX)")
async def clock_name_on(ctx) -> None:
    me = await ctx.client.get_me()
    # Save original last name (strip any previous clock if present)
    original = me.last_name or ""
    await ctx.bot.db.set_setting("base_last_name", original)
    await ctx.bot.set_feature("clock_name", True)
    await _apply_profile(ctx.bot, force=True)
    await ctx.reply("🕰 ساعت روی نام روشن شد (نام خانوادگی اصلی + ساعت).")


@command("ساعت نام خاموش", "name clock off", category="پروفایل", description="خاموش کردن ساعت نام")
async def clock_name_off(ctx) -> None:
    await ctx.bot.set_feature("clock_name", False)
    await _apply_profile(ctx.bot, force=True)
    await ctx.reply("🕰 ساعت نام خاموش شد.")


@command("فونت لیست", "font list", "clock fonts", category="پروفایل",
         description="لیست فونت‌های ساعت")
async def font_list(ctx) -> None:
    await ctx.reply(
        "🔤 <b>فونت‌های ساعت</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"{list_clock_fonts()}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "تنظیم: <code>.فونت ساعت bold</code>\n"
        "تصادفی: <code>.ساعت تصادفی روشن</code>"
    )


@command("فونت ساعت", "clock font", "set font", category="پروفایل",
         description="انتخاب فونت ساعت", usage=".فونت ساعت bold")
async def set_clock_font(ctx) -> None:
    style = (ctx.args_str or "").strip().lower()
    if not style:
        current = await ctx.bot.db.get_setting("clock_style", "bold") or "bold"
        await ctx.reply(f"فونت فعلی: <code>{esc(current)}</code>\nلیست: <code>.فونت لیست</code>")
        return
    if style not in CLOCK_FONT_KEYS and style not in {"normal", "paren"}:
        await ctx.reply(f"فونت ناشناخته. لیست را ببین: <code>.فونت لیست</code>")
        return
    await ctx.bot.db.set_setting("clock_style", style)
    await ctx.bot.db.set_setting("clock_random", False)
    await _apply_profile(ctx.bot, force=True)
    sample = fancy_clock(style=style)
    await ctx.reply(f"✅ فونت ساعت روی <code>{esc(style)}</code> تنظیم شد → {sample}")


@command("ساعت تصادفی روشن", "clock random on", category="پروفایل",
         description="هر دقیقه یک فونت تصادفی")
async def clock_random_on(ctx) -> None:
    await ctx.bot.db.set_setting("clock_random", True)
    await ctx.bot.db.set_setting("clock_random_key", -1)
    await _apply_profile(ctx.bot, force=True)
    await ctx.reply("🎲 ساعت تصادفی روشن شد (هر دقیقه فونت عوض می‌شود).")


@command("ساعت تصادفی خاموش", "clock random off", category="پروفایل",
         description="خاموش کردن فونت تصادفی")
async def clock_random_off(ctx) -> None:
    await ctx.bot.db.set_setting("clock_random", False)
    await ctx.reply("🎲 ساعت تصادفی خاموش شد.")


@command("تاریخ شمسی روشن", "شمسی روشن", "jalali on", category="پروفایل",
         description="تاریخ شمسی روی بیو")
async def jalali_on(ctx) -> None:
    await ctx.bot.set_feature("jalali_bio", True)
    await _apply_profile(ctx.bot, force=True)
    await ctx.reply("📅 تاریخ شمسی روشن شد.")


@command("تاریخ شمسی خاموش", "شمسی خاموش", "jalali off", category="پروفایل",
         description="خاموش کردن تاریخ شمسی")
async def jalali_off(ctx) -> None:
    await ctx.bot.set_feature("jalali_bio", False)
    await _apply_profile(ctx.bot, force=True)
    await ctx.reply("📅 تاریخ شمسی خاموش شد.")


@command("بیو رندوم روشن", "random bio on", category="پروفایل", description="بیو تصادفی هر ۶ ساعت")
async def random_bio_on(ctx) -> None:
    await ctx.bot.set_feature("random_bio", True)
    await ctx.bot.db.set_setting("random_bio_at", 0)
    await ctx.reply("🎲 بیو رندوم روشن شد.")


@command("بیو رندوم خاموش", "random bio off", category="پروفایل", description="خاموش کردن بیو رندوم")
async def random_bio_off(ctx) -> None:
    await ctx.bot.set_feature("random_bio", False)
    await ctx.reply("🎲 بیو رندوم خاموش شد.")


@command("تنظیم بیو", "set bio", category="پروفایل", description="ثبت بیوی پایه")
async def set_bio(ctx) -> None:
    if not ctx.args_str:
        raise CommandError("متن بیو را بده. مثال: <code>تنظیم بیو سلام دنیا</code>")
    text = ctx.args_str.strip()
    await ctx.bot.db.set_setting("base_bio", text[:70])
    await _apply_profile(ctx.bot, force=True)
    await ctx.reply(f"✅ بیو ثبت شد:\n<code>{esc(text[:70])}</code>")


@command("پاکسازی بیو", "clear bio", "clear profile", category="پروفایل", description="حذف بیو")
async def clear_bio(ctx) -> None:
    await ctx.bot.db.set_setting("base_bio", "")
    await ctx.client(functions.account.UpdateProfileRequest(about=""))
    ctx.bot._profile_state["bio"] = ""  # type: ignore[attr-defined]
    await ctx.reply("🧹 بیو پاک شد.")


@command("تنظیم نام", "set name", category="پروفایل", description="تغییر نام: نام | فامیلی")
async def set_name(ctx) -> None:
    if not ctx.args_str:
        raise CommandError("مثال: <code>تنظیم نام علی | محمدی</code>")
    raw = ctx.args_str
    if "|" in raw:
        first, last = [part.strip() for part in raw.split("|", 1)]
    else:
        first, last = raw.strip(), ""
    if not first:
        raise CommandError("نام نمی‌تواند خالی باشد.")
    await ctx.client(functions.account.UpdateProfileRequest(first_name=first, last_name=last))
    await ctx.bot.db.set_setting("base_last_name", last)
    await ctx.reply(f"✅ نام تغییر کرد به <b>{esc(first)} {esc(last)}</b>")


@command("عکس پروفایل", "setpic", "set photo", category="پروفایل", description="عکس پروفایل بگذار")
async def set_photo(ctx) -> None:
    reply = await ctx.reply_message()
    if reply is None or not reply.media:
        raise CommandError("روی یک عکس ریپلای کن.")
    path = await reply.download_media(file=tempfile.gettempdir())
    if not path:
        raise CommandError("دانلود عکس ناموفق بود.")
    try:
        uploaded = await ctx.client.upload_file(path)
        await ctx.client(UploadProfilePhotoRequest(file=uploaded))
        await ctx.reply("🖼 عکس پروفایل تغییر کرد.")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


@command("حذف عکس", "delpic", "del photo", category="پروفایل", description="حذف عکس‌های پروفایل")
async def del_photo(ctx) -> None:
    photos = await ctx.client.get_profile_photos("me", limit=10)
    if not photos:
        await ctx.reply("📭 عکسی برای حذف نیست.")
        return
    await ctx.client(DeletePhotosRequest(id=[photo.id for photo in photos]))
    await ctx.reply(f"🗑 {fa_num(len(photos))} عکس حذف شد.")


@command("پروفایل", "profile", "من", category="پروفایل", description="نمایش پروفایل فعلی")
async def profile_cmd(ctx) -> None:
    me = await ctx.client.get_me(full=True)
    full_user = getattr(me, "full_user", None)
    about = getattr(full_user, "about", "") or "—"
    photos = await ctx.client.get_profile_photos("me", limit=1)
    features = [
        ("ساعت بیو", ctx.bot.feature("clock_bio")),
        ("ساعت نام", ctx.bot.feature("clock_name")),
        ("تاریخ شمسی", ctx.bot.feature("jalali_bio")),
        ("بیو رندوم", ctx.bot.feature("random_bio")),
    ]
    state = "\n".join(f"  {'🟢' if flag else '⚪️'} {label}" for label, flag in features)
    await ctx.reply(
        "👤 <b>پروفایل من</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"📛 نام: <b>{esc(me.first_name or '')} {esc(me.last_name or '')}</b>\n"
        f"🔗 یوزرنیم: {'@' + esc(me.username) if me.username else '—'}\n"
        f"🆔 آیدی: <code>{me.id}</code>\n"
        f"📱 شماره: <code>+{esc(me.phone or '')}</code>\n"
        f"📝 بیو: {esc(about[:120])}\n"
        f"🖼 عکس: {'دارد' if photos else 'ندارد'}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"{state}"
    )
