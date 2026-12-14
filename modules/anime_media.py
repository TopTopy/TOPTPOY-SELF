# -*- coding: utf-8 -*-
"""Anime GIF assets with lazy local caching and persistent Telethon file_id reuse.

بعد از اولین ارسال موفق، ارجاع Document تلگرام (file_id معادل) روی دیسک ذخیره می‌شود
تا بعد از ری‌استارت هم بدون آپلود مجدد قابل استفاده باشد.
"""
import asyncio
import base64
import os
import json
import random
import tempfile
import time
import urllib.request
from pathlib import Path

ASSETS = {
    # چند منبع جایگزین برای welcome تا احتمال موفقیت بالاتر برود
    "welcome": "https://media1.tenor.com/m/Z2-F9Bdaa9QAAAAd/anime-girl.gif",
    "welcome2": "https://media1.tenor.com/m/Z2-F9Bdaa9QAAAAd/anime-girl.gif",
    "clock": "https://media1.tenor.com/m/fb55DRMMKR8AAAAd/anime-clock.gif",
    "automation": "https://media1.tenor.com/m/iMUKJ0TEeOkAAAAd/anime-keyboard.gif",
    "meow": "https://media1.tenor.com/m/1Po5rIThXfQAAAAd/anime-cat-girl.gif",
    "fish": "https://media1.tenor.com/m/rYmFBq4wRekAAAAd/tsuritama-anime.gif",
    "fridge": "https://media1.tenor.com/m/cLKi5LT51twAAAAd/shokugeki-no.gif",
    "guard": "https://media1.tenor.com/m/5e2-v0u8b0sAAAAd/anime-shield.gif",
    "tools": "https://media1.tenor.com/m/iMUKJ0TEeOkAAAAd/anime-keyboard.gif",
}
ASSET_FALLBACKS = {
    "welcome": ["welcome2", "meow", "automation"],
    "guard": ["automation", "clock"],
    "tools": ["automation", "clock"],
}
CACHE_DIR = Path("data/anime_gifs")
_UPLOAD_COOLDOWN_UNTIL = 0.0

MEDIA_INDEX = CACHE_DIR / "tg_media_index.json"  # ذخیره دائمی file_id / Document
MAX_DOWNLOAD_BYTES = 5 * 1024 * 1024
_LOCKS = {}

# کلید تنظیم ادمین در bot_config.json. اگر این کلید وجود داشته باشد، همیشه معتبر است و
# هیچ متغیر محیطی آن را نادیده نمی‌گیرد. متغیر محیطی فقط مقدار پیش‌فرض را وقتی کلید نیست تعیین می‌کند.
_ENV_DEFAULT = "ENABLE_ANIME_GIF"
_TG_MEDIA = {}  # key -> ارجاع رسانه‌ی ذخیره‌شده در تلگرام (حافظه + دیسک)


def _read_bot_config() -> dict:
    try:
        with open("bot_config.json", "r", encoding="utf-8") as f:
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except Exception:
        return {}


def gifs_enabled() -> bool:
    cfg = _read_bot_config()
    if "anime_gif_enabled" in cfg:
        return bool(cfg["anime_gif_enabled"])
    # پیش‌فرض روشن اگر env ست نشده (بهتر برای پنل)
    return os.environ.get(_ENV_DEFAULT, "1") == "1"


def reset_failures() -> None:
    """بعد از روشن‌شدن GIFها، شکست‌های قبلی دانلود پاک می‌شوند تا بلافاصله دوباره تلاش شود."""
    _FAIL_UNTIL.clear()


def _b64(data: bytes | None) -> str | None:
    if data is None:
        return None
    return base64.b64encode(data).decode("ascii")


def _unb64(s: str | None) -> bytes | None:
    if not s:
        return None
    try:
        return base64.b64decode(s)
    except Exception:
        return None


def _doc_to_dict(doc) -> dict | None:
    """تبدیل Document تلگرام به دیکشنری قابل ذخیره‌سازی JSON."""
    if doc is None:
        return None
    try:
        return {
            "id": int(getattr(doc, "id", 0) or 0),
            "access_hash": int(getattr(doc, "access_hash", 0) or 0),
            "file_reference": _b64(getattr(doc, "file_reference", None)),
            "mime_type": getattr(doc, "mime_type", None) or "image/gif",
            "size": int(getattr(doc, "size", 0) or 0),
            "dc_id": int(getattr(doc, "dc_id", 0) or 0),
        }
    except Exception:
        return None


def _dict_to_input_document(d: dict):
    """بازسازی InputDocument از دیکشنری ذخیره‌شده."""
    if not d or not d.get("id") or not d.get("access_hash"):
        return None
    try:
        from telethon.tl.types import InputDocument
        return InputDocument(
            id=int(d["id"]),
            access_hash=int(d["access_hash"]),
            file_reference=_unb64(d.get("file_reference")) or b"",
        )
    except Exception:
        return None


def _load_media_index() -> dict:
    """بارگذاری ایندکس دائمی از دیسک."""
    try:
        if MEDIA_INDEX.exists():
            with open(MEDIA_INDEX, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return {}


def _save_media_index(index: dict) -> None:
    """ذخیره اتمی ایندکس روی دیسک."""
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = MEDIA_INDEX.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, MEDIA_INDEX)
    except Exception as exc:
        print(f"[ANIME-MEDIA] failed to save media index: {type(exc).__name__}: {exc}")


def _ensure_loaded() -> None:
    """یک‌بار ایندکس دیسک را به حافظه بارگذاری می‌کند."""
    if _TG_MEDIA:
        return
    index = _load_media_index()
    for key, payload in index.items():
        obj = _dict_to_input_document(payload)
        if obj is not None:
            _TG_MEDIA[key] = obj


def remember_telegram_media(key: str, message) -> None:
    """بعد از اولین ارسال موفق، ارجاع تلگرام را در حافظه و روی دیسک نگه می‌داریم."""
    if not key or message is None:
        return
    media = getattr(message, "media", None)
    doc = getattr(media, "document", None) or getattr(message, "document", None)
    if doc is None:
        return
    _TG_MEDIA[key] = doc
    payload = _doc_to_dict(doc)
    if payload:
        index = _load_media_index()
        index[key] = payload
        _save_media_index(index)
        print(f"[ANIME-MEDIA] persisted file_id for '{key}' (id={payload.get('id')})")


def note_upload_flood(seconds: int = 300) -> None:
    """بعد از FloodWait روی UploadMedia/SendMedia، تا پایان انتظار فایل خام نفرست."""
    global _UPLOAD_COOLDOWN_UNTIL
    import time as _time
    try:
        seconds = max(60, int(seconds) + 15)  # حاشیه امن کمی بیشتر از خود FloodWait
    except Exception:
        seconds = 300
    until = _time.time() + seconds
    if until > _UPLOAD_COOLDOWN_UNTIL + 5:
        _UPLOAD_COOLDOWN_UNTIL = until
        print(f"[ANIME-MEDIA] upload cooldown {seconds}s (avoid FloodWait spam)")


def is_upload_cooling_down() -> bool:
    import time as _time
    return _time.time() < _UPLOAD_COOLDOWN_UNTIL


def upload_cooldown_remaining() -> int:
    import time as _time
    return max(0, int(_UPLOAD_COOLDOWN_UNTIL - _time.time()))


async def media_for_send(key):
    """ارجاع تلگرام (file_id دائمی) اگر در دسترس باشد؛ وگرنه مسیر فایل محلی؛ اگر GIF خاموش است None.

    در زمان cooldown فقط file_id ذخیره‌شده برمی‌گردد تا UploadMedia/SendMedia تکراری نشود.
    مسیر فایل محلی هرگز در cooldown برنمی‌گردد (چون باعث آپلود دوباره و FloodWait می‌شود).
    """
    if not gifs_enabled():
        return None
    _ensure_loaded()
    # file_id ذخیره‌شده — بدون آپلود مجدد
    ref = _TG_MEDIA.get(key)
    if ref is not None:
        return ref
    if is_upload_cooling_down():
        return None
    # دانلود / کش محلی (اولین آپلود)
    path = await get_media(key)
    if path:
        return path
    # fallback keys
    for alt in ASSET_FALLBACKS.get(key, []):
        ref = _TG_MEDIA.get(alt)
        if ref is not None:
            return ref
        path = await get_media(alt)
        if path:
            return path
    # بنر/ولکام فقط برای خودِ کلید ولکام
    if key in ("welcome", "welcome2"):
        for local in (Path("assets/panel_banner.jpg"), Path("assets/welcome.gif"), Path("assets/welcome.jpg")):
            if local.is_file() and local.stat().st_size > 0:
                return str(local)
    return None


async def random_feature_media():
    """یک گیف رندوم از مجموعه مدیریت سلف؛ welcome و welcome2 هرگز انتخاب نمی‌شوند."""
    keys = [k for k in FEATURE_GIF_KEYS if k not in ("welcome", "welcome2")]
    random.shuffle(keys)
    for key in keys:
        media = await media_for_send(key)
        if media is not None:
            return media
    return None


# بعد از شکست دانلود، تا این مدت (ثانیه) دوباره تلاش نمی‌کنه تا پنل کند نشه
FAIL_COOLDOWN = 300
DOWNLOAD_TIMEOUT = 15
_FAIL_UNTIL = {}


def _valid_gif(path):
    try:
        if path.stat().st_size <= 0 or path.stat().st_size > MAX_DOWNLOAD_BYTES:
            return False
        with path.open("rb") as f:
            return f.read(6) in (b"GIF87a", b"GIF89a")
    except OSError:
        return False


def _download_gif(url, destination):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MeowAce/AnimeMediaCache (Telegram client)"},
    )
    total = 0
    with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT) as response, open(destination, "wb") as out:
        content_type = (response.headers.get("Content-Type") or "").lower()
        if content_type and "gif" not in content_type and "octet-stream" not in content_type:
            raise ValueError(f"Unexpected media type: {content_type}")
        while True:
            chunk = response.read(64 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_DOWNLOAD_BYTES:
                raise ValueError("GIF exceeds the 5 MB safety limit")
            out.write(chunk)
    if not _valid_gif(Path(destination)):
        raise ValueError("Downloaded asset is not a valid GIF")
    return total


async def get_media(key):
    """Return a local GIF path, downloading each asset only once on demand."""
    if not gifs_enabled():
        return None
    url = ASSETS.get(key)
    if not url:
        return None
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    destination = CACHE_DIR / f"{key}.gif"
    if _valid_gif(destination):
        return str(destination)
    if time.time() < _FAIL_UNTIL.get(key, 0):
        return None

    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        if _valid_gif(destination):
            return str(destination)
        if time.time() < _FAIL_UNTIL.get(key, 0):
            return None
        fd, temp_path = tempfile.mkstemp(prefix=f".{key}-", suffix=".gif", dir=str(CACHE_DIR))
        os.close(fd)
        try:
            size = await asyncio.to_thread(_download_gif, url, temp_path)
            os.replace(temp_path, destination)
            print(f"[ANIME-MEDIA] cached {key} locally ({size} bytes)")
            return str(destination)
        except Exception as exc:
            _FAIL_UNTIL[key] = time.time() + FAIL_COOLDOWN
            print(f"[ANIME-MEDIA] unable to cache {key}: {type(exc).__name__}: {exc} (retry in {FAIL_COOLDOWN // 60} min)")
            return None
        finally:
            try:
                os.remove(temp_path)
            except OSError:
                pass


# گیف‌هایی که داخل مدیریت سلف رندوم می‌شوند؛ دو گیف صفحه ولکام جدا هستند
FEATURE_GIF_KEYS = ("clock", "automation", "meow", "fish", "fridge")


def random_feature_gif() -> str:
    return random.choice(FEATURE_GIF_KEYS)


def panel_media_key(command, a="", b=""):
    """هر بخش مدیریت سلف یک گیف ثابت. داخل همان بخش گیف عوض نمی‌شود."""
    if command in ("mn", "acc", "cl"):
        return "welcome"
    page = str(a or "1")
    if command == "sm" or (command == "sp" and page == "1") or command == "ss":
        return "clock"
    if command == "sp" and page == "2" or command in ("ax", "rx"):
        return "automation"
    if command == "sp" and page == "3" or command == "mg":
        return "meow"
    if command == "sp" and page == "4" or command == "en":
        return "guard"
    if command == "sp" and page == "5" or command in ("tl", "mk"):
        return "tools"
    if command in ("desc", "tog", "cg", "cf"):
        return None
    return None


def clear_persisted_media(key: str | None = None) -> None:
    """پاک‌کردن کش file_id (یک کلید یا همه). بعد از تغییر فایل‌های GIF مفید است."""
    global _TG_MEDIA
    index = _load_media_index()
    if key is None:
        _TG_MEDIA.clear()
        index.clear()
    else:
        _TG_MEDIA.pop(key, None)
        index.pop(key, None)
    _save_media_index(index)
