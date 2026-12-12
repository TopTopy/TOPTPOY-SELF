# -*- coding: utf-8 -*-
"""مدیریت مرکزی ویرایش پیام‌ها: کنترل FloodWait، حذف ویرایش تکراری و قفل هر پیام.

هدف: هیچ ویرایشی در زمان محدودیت تلگرام تکرار نشود، هیچ پیام جایگزینی
به‌خاطر FloodWait ساخته نشود و خطای FloodWait فقط یک بار لاگ شود.
"""
import asyncio
import hashlib
import time
from collections import OrderedDict

from telethon.errors import FloodWaitError, MessageNotModifiedError

OK = "ok"              # ویرایش انجام شد
UNCHANGED = "unchanged"  # محتوا تغییری نکرده بود (ویرایش لازم نبود)
THROTTLED = "throttled"  # هنوز در زمان انتظار FloodWait هستیم؛ ویرایشی انجام نشد
FLOOD = "flood"          # همین الان FloodWait گرفتیم
ERROR = "error"          # خطای دیگری رخ داد (info = exception)

_cooldown_until = OrderedDict()  # key -> زمان پایان انتظار (time.time)
_last_signature = OrderedDict()  # key -> امضای آخرین ویرایش موفق
_locks = OrderedDict()           # key -> asyncio.Lock
_announced_until = OrderedDict() # key -> تا کی لاگ FloodWait تکرار نشود
_last_seen = OrderedDict()       # کلیدها برای پاک‌سازی LRU
_MAX_TRACKED = 2000


def _touch(key) -> None:
    _last_seen[key] = time.monotonic()
    _last_seen.move_to_end(key)


def _prune(now: float) -> None:
    # داده‌های موقت منقضی را در هر نوبت پاک کن، نه فقط وقتی cooldown بزرگ شده باشد.
    for key, until in list(_cooldown_until.items()):
        if until <= now:
            _cooldown_until.pop(key, None)
    for key, until in list(_announced_until.items()):
        if until <= now:
            _announced_until.pop(key, None)

    # محدودیت سخت برای امضاها/قفل‌ها؛ قفل در حال استفاده هرگز حذف نمی‌شود.
    while len(_last_seen) > _MAX_TRACKED:
        key = next(iter(_last_seen))
        lock = _locks.get(key)
        if lock is not None and lock.locked():
            _last_seen.move_to_end(key)
            # اگر همه‌ی قفل‌ها مشغول باشند، پاک‌سازی را برای نوبت بعد بگذار.
            if all(item is not None and item.locked() for item in _locks.values()):
                break
            continue
        _last_seen.pop(key, None)
        _cooldown_until.pop(key, None)
        _last_signature.pop(key, None)
        _announced_until.pop(key, None)
        _locks.pop(key, None)


def edit_key_for_event(ev) -> tuple:
    """کلید پایدار برای یک پیام کلیک‌شده (پیام معمولی یا پیام Inline)."""
    query = getattr(ev, "query", None)
    inline_id = getattr(query, "msg_id", None) if query is not None else None
    if inline_id is not None and not isinstance(inline_id, int):
        return ("inline", repr(inline_id))
    if inline_id is not None:
        return ("message", getattr(ev, "chat_id", None), inline_id)
    return ("message", getattr(ev, "chat_id", None),
            getattr(ev, "message_id", None) or getattr(ev, "id", None))


def cooldown_remaining(key) -> float:
    return max(0.0, _cooldown_until.get(key, 0.0) - time.time())


def register_flood(key, seconds, tag: str = "edit") -> float:
    """ثبت FloodWait برای این پیام. زمان انتظار (ثانیه) را برمی‌گرداند."""
    now = time.time()
    wait = max(1, int(seconds or 1)) + 1
    _cooldown_until[key] = max(_cooldown_until.get(key, 0.0), now + wait)
    if now >= _announced_until.get(key, 0.0):
        print(f"[EDIT-GUARD] {tag}: FloodWait {wait}s; ویرایش این پیام موقتاً متوقف شد.")
        _announced_until[key] = now + wait
    _prune(now)
    return wait


def signature(*parts) -> str:
    raw = "\x1f".join(repr(p) for p in parts)
    return hashlib.sha1(raw.encode("utf-8", "replace")).hexdigest()


def wait_notice(seconds) -> str:
    """متن کوتاه برای نمایش به کاربر (حداکثر ۲۰۰ کاراکتر برای answer)."""
    return f"⏳ تلگرام {int(seconds or 0)} ثانیه صبر خواست؛ چند لحظه بعد دوباره امتحان کنید."


async def guarded_edit(key, do_edit, sig=None, tag: str = "edit"):
    """اجرای یک ویرایش زیر کنترل FloodWait با نگهداری محدود وضعیت هر پیام."""
    now = time.time()
    _touch(key)
    _prune(now)
    remaining = cooldown_remaining(key)
    if remaining > 0:
        return THROTTLED, remaining

    lock = _locks.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _locks[key] = lock
    _locks.move_to_end(key)

    result = None
    status = None
    info = None
    async with lock:
        _touch(key)
        remaining = cooldown_remaining(key)
        if remaining > 0:
            status, info = THROTTLED, remaining
        elif sig is not None and _last_signature.get(key) == sig:
            status, info = UNCHANGED, None
        else:
            try:
                result = await do_edit()
                if sig is not None:
                    _last_signature[key] = sig
                    _last_signature.move_to_end(key)
                status, info = OK, result
            except MessageNotModifiedError:
                if sig is not None:
                    _last_signature[key] = sig
                    _last_signature.move_to_end(key)
                status, info = UNCHANGED, None
            except FloodWaitError as exc:
                status, info = FLOOD, register_flood(key, exc.seconds, tag)
            except Exception as exc:
                status, info = ERROR, exc

    # حالا قفل آزاد است؛ در صورت فشار حافظه می‌توان آن را ایمن حذف کرد.
    _prune(time.time())
    return status, info


def _media_token(file) -> str:
    if file is None:
        return ""
    if isinstance(file, str):
        return file
    return str(getattr(file, "id", type(file).__name__))


async def edit_callback(ev, text, *, buttons=None, file=None, link_preview=False,
                        tag: str = "callback", **extra):
    """ویرایش پیام یک CallbackQuery (پیام معمولی یا Inline) با کنترل FloodWait."""
    key = edit_key_for_event(ev)
    sig = signature(text, repr(buttons), _media_token(file), repr(sorted(extra.items())))

    async def _do():
        kwargs = {"buttons": buttons, "link_preview": link_preview, **extra}
        if file is not None:
            return await ev.edit(text, file=file, **kwargs)
        return await ev.edit(text, **kwargs)

    return await guarded_edit(key, _do, sig, tag)
