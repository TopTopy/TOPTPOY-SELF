# -*- coding: utf-8 -*-
"""گیف‌های پنل: هر فایل فقط یک‌بار آپلود می‌شود و بعد ارجاع تلگرام استفاده می‌شود.

فایل دلخواه هر دکمه: assets/panel/<key>.mp4 یا .gif
  صفحه‌های ۱ تا ۵ : pages
  زیرمنو و دکمه‌های صفحه N : subN  (sub1 تا sub5)
  استثنا برای یک دکمه      : f_<id>  (مثلاً f_ping)
"""
import asyncio
from pathlib import Path
from types import SimpleNamespace

from modules import anime_media

ASSET_DIR = Path("assets/panel")
# هر صفحه یک گیف مشترک برای زیرمنوها و دکمه‌های خودش
_SUBMENU_PAGE = {"ss": 1, "ax": 2, "rx": 2, "mg": 3, "en": 3, "tl": 4, "mk": 5}
_PAGE_FEATURES = {
    1: "clock bio_clock autoreply show secretary info ping stats reset",
    2: "joinqueue autodelete tabchi first_comment stay_online fake_action react_channels react_chat",
    3: "anti_delete anti_edit pm_lock force_join feed_cat meow fish catch fridge autobat mute enemy",
    4: "word_filter anti_login friend watch read_all welcome calc weather translate news story stats",
    5: "rates crypto textmode fun_edit wallet gifts digikala",
}
# اگر subN.mp4 / subN.gif نباشد
_PAGE_DEFAULTS = {1: "clock", 2: "automation", 3: "meow", 4: "guard", 5: "tools"}

_LAST = {}   # پیام -> کلید گیفی که الان روی آن است
_LOCKS = {}
_MAX = 500


def _local(key):
    for ext in (".mp4", ".gif"):
        p = ASSET_DIR / f"{key}{ext}"
        if p.is_file():
            return p
    return None


def panel_key(cmd, a=""):
    if cmd in ("mn", "acc"):
        return "welcome"
    if cmd in ("sm", "sp"):
        return "pages"
    page = _SUBMENU_PAGE.get(cmd)
    if cmd in ("desc", "tog"):
        if a.isidentifier() and _local(f"f_{a}"):
            return f"f_{a}"
        pages = [n for n, ids in _PAGE_FEATURES.items() if a in ids.split()]
        # دکمه‌ای که در دو صفحه هست (stats) گیف فعلی را نگه می‌دارد
        page = pages[0] if len(pages) == 1 else None
    if page:
        return f"sub{page}" if _local(f"sub{page}") else _PAGE_DEFAULTS[page]
    return None  # مدیا دست نمی‌خورد


async def _upload_once(client, cache_key, path):
    """آپلود بدون ارسال پیام، تا برای پیام Inline هم ارجاع قابل استفاده داشته باشیم."""
    from telethon.tl import functions, types
    async with _LOCKS.setdefault(cache_key, asyncio.Lock()):
        anime_media._ensure_loaded()
        ref = anime_media._TG_MEDIA.get(cache_key)
        if ref is not None:
            return ref
        if anime_media.is_upload_cooling_down():
            return None
        try:
            handle = await client.upload_file(str(path))
            result = await client(functions.messages.UploadMediaRequest(
                peer=types.InputPeerSelf(),
                media=types.InputMediaUploadedDocument(
                    file=handle,
                    mime_type="video/mp4" if path.suffix == ".mp4" else "image/gif",
                    attributes=[types.DocumentAttributeAnimated(),
                                types.DocumentAttributeFilename(path.name)],
                    nosound_video=True,
                )))
        except Exception as exc:
            seconds = getattr(exc, "seconds", None)
            if seconds:
                anime_media.note_upload_flood(seconds)
            print(f"[PANEL-GIF] upload failed ({path.name}): {type(exc).__name__}: {exc}")
            return None
        anime_media.remember_telegram_media(cache_key, SimpleNamespace(media=result))
        return anime_media._TG_MEDIA.get(cache_key)


async def prepare(ev, slot, cmd, a=""):
    """(media, cache_key) ؛ media=None یعنی گیف عوض نشود."""
    key = panel_key(cmd, a)
    if not key or not anime_media.gifs_enabled():
        return None, None
    path = _local(key)
    # اندازه‌ی فایل در کلید: با عوض‌کردن فایل، کش قبلی استفاده نمی‌شود
    cache_key = f"{key}:{path.stat().st_size}" if path else key
    if _LAST.get(slot) == cache_key:
        return None, None
    anime_media._ensure_loaded()
    media = anime_media._TG_MEDIA.get(cache_key)
    if media is None:
        if path is None:
            found = await anime_media.media_for_send(key)
            if isinstance(found, str):
                path = Path(found)
            else:
                media = found
        if path is not None:
            if path.suffix in (".mp4", ".gif"):
                media = await _upload_once(ev.client, cache_key, path)
            else:
                media = str(path)
    return media, cache_key


def commit(slot, cache_key):
    if cache_key:
        _LAST[slot] = cache_key
        while len(_LAST) > _MAX:
            _LAST.pop(next(iter(_LAST)))


def forget(cache_key):
    """ارجاع منقضی‌شده را پاک کن تا دفعه‌ی بعد دوباره آپلود شود."""
    anime_media.clear_persisted_media(cache_key)
