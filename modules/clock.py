"""ماژول تنظیم ساعت و زمان‌بندی (Clock)."""

# -*- coding: utf-8 -*-
"""
⏰ ساعت خودکار روی نام خانوادگی برای هر کاربر
- ۱۵ فونت مختلف
- حالت تصادفی
- ذخیره‌سازی per-user
"""
import asyncio
import random
from datetime import datetime
from telethon import functions
from telethon.errors import FloodWaitError
from modules.utils import load_json_setting, save_json_setting


FONTS = [
    ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
    ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"],
    ["𝟎", "𝟏", "𝟐", "𝟑", "𝟒", "𝟓", "𝟔", "𝟕", "𝟖", "𝟗"],
    ["𝟘", "𝟙", "𝟚", "𝟛", "𝟜", "𝟝", "𝟞", "𝟟", "𝟠", "𝟡"],
    ["𝟢", "𝟣", "𝟤", "𝟥", "𝟦", "𝟧", "𝟨", "𝟩", "𝟪", "𝟫"],
    ["𝟬", "𝟭", "𝟮", "𝟯", "𝟰", "𝟱", "𝟲", "𝟳", "𝟴", "𝟵"],
    ["𝟶", "𝟷", "𝟸", "𝟹", "𝟺", "𝟻", "𝟼", "𝟽", "𝟾", "𝟿"],
    ["０", "１", "２", "３", "４", "５", "６", "７", "８", "９"],
    ["⁰", "¹", "²", "³", "⁴", "⁵", "⁶", "⁷", "⁸", "⁹"],
    ["₀", "₁", "₂", "₃", "₄", "₅", "₆", "₇", "₈", "₉"],
    ["⓪", "①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨"],
    ["0️⃣", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"],
    ["٠", "١", "٢", "٣", "٤", "٥", "٦", "٧", "٨", "٩"],
    ["०", "१", "२", "३", "४", "५", "६", "७", "८", "९"],
    ["০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯"],
]

FONT_NAMES = [
    "🔢 انگلیسی", "🇮🇷 فارسی", "🅱️ بولد ریاضی", "🎲 دوخطی",
    "✨ ساده", "💪 بولد", "💻 مونو", "🔲 عرض کامل",
    "⬆️ بالا", "⬇️ پایین", "⭕ دایره", "😀 ایموجی",
    "🇸🇦 عربی", "🇮🇳 هندی", "🇧🇩 بنگالی",
]

_clock_tasks = {}


def _get_styled_time(font_idx: int) -> str:
    from modules.extras import now_local
    now = now_local()
    t = now.strftime("%H:%M")
    f = FONTS[font_idx % len(FONTS)]
    out = ""
    for ch in t:
        out += f[int(ch)] if ch.isdigit() else ch
    return out


def _pick_font(uid: int) -> int:
    cfg = load_json_setting(f"clock_{uid}.json", default={"font": "random"})
    choice = cfg.get("font", "random")
    if choice == "random":
        return random.randint(0, len(FONTS) - 1)
    try:
        return int(choice) % len(FONTS)
    except Exception:
        return random.randint(0, len(FONTS) - 1)


def get_font(uid: int):
    cfg = load_json_setting(f"clock_{uid}.json", default={"font": "random"})
    return cfg.get("font", "random")


def set_font(uid: int, val):
    cfg = load_json_setting(f"clock_{uid}.json", default={"font": "random"})
    cfg["font"] = val
    save_json_setting(f"clock_{uid}.json", cfg)
    return True


def get_bio_font(uid: int):
    cfg = load_json_setting(f"clock_{uid}.json", default={"font": "random"})
    return cfg.get("bio_font", 0)


def set_bio_font(uid: int, val):
    cfg = load_json_setting(f"clock_{uid}.json", default={"font": "random"})
    cfg["bio_font"] = val
    save_json_setting(f"clock_{uid}.json", cfg)


def style_time(text: str, choice) -> str:
    """اعداد متن را با فونت انتخابی (یا تصادفی) برمی‌گرداند."""
    if choice == "random":
        choice = random.randint(0, len(FONTS) - 1)
    try:
        f = FONTS[int(choice) % len(FONTS)]
    except (TypeError, ValueError):
        f = FONTS[0]
    return "".join(f[int(ch)] if ch in "0123456789" else ch for ch in text)


def font_sample(choice) -> str:
    return "🎲" if choice == "random" else style_time("12:45", choice)


def is_active(uid: int) -> bool:
    t = _clock_tasks.get(int(uid))
    return t is not None and not t.done()


async def _clock_loop(client, uid: int):
    last_min = -1
    print(f"⏰ [CLOCK] uid {uid}: شروع شد.")
    try:
        while True:
            try:
                now = datetime.now()
                if now.minute != last_min:
                    last_min = now.minute
                    fi = _pick_font(uid)
                    styled = _get_styled_time(fi)
                    await client(functions.account.UpdateProfileRequest(
                        last_name=f"| {styled}"
                    ))
                    print(f"⏰ [CLOCK] uid {uid}: {FONT_NAMES[fi]} → {styled}")
                # فقط تا شروع دقیقه‌ی بعد بخواب؛ polling هر ۱۵ ثانیه لازم نیست.
                now_sleep = datetime.now()
                wait_seconds = max(1, 60 - now_sleep.second)
                await asyncio.sleep(wait_seconds)
            except asyncio.CancelledError:
                raise
            except FloodWaitError as e:
                # تلگرام زمان مشخصی خواسته؛ همان را صبر می‌کنیم و تلاش تکراری نمی‌کنیم
                await asyncio.sleep(e.seconds + 1)
            except Exception as e:
                print(f"❌ [CLOCK] uid {uid}: {e}")
                await asyncio.sleep(60)
    except asyncio.CancelledError:
        print(f"🛑 [CLOCK] uid {uid}: متوقف شد.")
    finally:
        _clock_tasks.pop(uid, None)


async def start(client, uid: int, save: bool = True) -> str:
    uid = int(uid)
    if uid in _clock_tasks and not _clock_tasks[uid].done():
        return "⚠️ ساعت از قبل فعاله."
    task = asyncio.create_task(_clock_loop(client, uid))
    _clock_tasks[uid] = task
    if save:
        cfg = load_json_setting(f"clock_{uid}.json", default={"font": "random"})
        cfg["active"] = True
        save_json_setting(f"clock_{uid}.json", cfg)
    return "✅ **ساعت روشن شد.**"


async def stop(uid: int, client=None, save: bool = True) -> str:
    uid = int(uid)
    if uid not in _clock_tasks:
        return "❌ ساعت فعال نبود."
    task = _clock_tasks.pop(uid, None)
    if task and not task.done():
        task.cancel()
    if client:
        try:
            await client(functions.account.UpdateProfileRequest(last_name=""))
        except Exception:
            pass
    if save:
        cfg = load_json_setting(f"clock_{uid}.json", default={"font": "random"})
        cfg["active"] = False
        save_json_setting(f"clock_{uid}.json", cfg)
    return "🛑 **ساعت خاموش شد.**"
