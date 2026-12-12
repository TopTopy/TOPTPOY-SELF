"""Small, dependency-free helpers shared by every plugin."""
from __future__ import annotations

import html
import math
import random
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Optional

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    from pytz import timezone as ZoneInfo  # type: ignore

# --------------------------------------------------------------------------- time
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
EN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

JALALI_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]
FA_WEEKDAYS = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]


def now(tz_name: str = "Asia/Tehran") -> datetime:
    try:
        return datetime.now(ZoneInfo(tz_name))
    except Exception:  # noqa: BLE001 - bad tz string should never kill the bot
        return datetime.now(timezone.utc)


def gregorian_to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    """Standard jalaali-js port — no external dependency needed."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621
    gy2 = gy + 1 if gm > 2 else gy
    days = (
        365 * gy
        + (gy2 + 3) // 4
        - (gy2 + 99) // 100
        + (gy2 + 399) // 400
        - 80
        + gd
        + g_d_m[gm - 1]
    )
    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return jy, jm, jd


def jalali_parts(dt: datetime) -> tuple[int, int, int]:
    return gregorian_to_jalali(dt.year, dt.month, dt.day)


def jalali_date(dt: Optional[datetime] = None, fa: bool = True) -> str:
    dt = dt or now()
    jy, jm, jd = jalali_parts(dt)
    text = f"{jy:04d}/{jm:02d}/{jd:02d}"
    return text.translate(FA_DIGITS) if fa else text


def jalali_long(dt: Optional[datetime] = None, fa: bool = True) -> str:
    dt = dt or now()
    jy, jm, jd = jalali_parts(dt)
    text = f"{jd} {JALALI_MONTHS[jm - 1]} {jy}"
    return text.translate(FA_DIGITS) if fa else text


def weekday_fa(dt: Optional[datetime] = None) -> str:
    dt = dt or now()
    return FA_WEEKDAYS[dt.weekday()]


def clock_str(dt: Optional[datetime] = None) -> str:
    dt = dt or now()
    return dt.strftime("%H:%M")


def human_delta(delta: timedelta | float, lang: str = "fa") -> str:
    seconds = int(delta.total_seconds() if isinstance(delta, timedelta) else delta)
    if seconds < 0:
        seconds = 0
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)

    if lang == "fa":
        parts = []
        if days:
            parts.append(f"{days} روز")
        if hours:
            parts.append(f"{hours} ساعت")
        if minutes and not days:
            parts.append(f"{minutes} دقیقه")
        if not parts:
            parts.append(f"{secs} ثانیه")
        return " و ".join(parts[:2])

    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes and not days:
        parts.append(f"{minutes}m")
    if not parts:
        parts.append(f"{secs}s")
    return " ".join(parts[:2])


def uptime_str(seconds: float) -> str:
    seconds = int(seconds)
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    chunks = []
    if days:
        chunks.append(f"{days}d")
    chunks.append(f"{hours:02d}:{minutes:02d}:{secs:02d}")
    return " ".join(chunks)


_DURATION_RE = re.compile(r"(\d+)\s*(d|day|days|روز|h|hour|hours|ساعت|m|min|mins|دقیقه|s|sec|secs|ثانیه)", re.I)
_UNIT_SECONDS = {
    "d": 86400, "day": 86400, "days": 86400, "روز": 86400,
    "h": 3600, "hour": 3600, "hours": 3600, "ساعت": 3600,
    "m": 60, "min": 60, "mins": 60, "دقیقه": 60,
    "s": 1, "sec": 1, "secs": 1, "ثانیه": 1,
}


def parse_duration(text: str) -> Optional[int]:
    """'1h 30m' / '۲ ساعت' / '45' -> seconds."""
    if not text:
        return None
    text = text.translate(EN_DIGITS).strip()
    total = 0
    for value, unit in _DURATION_RE.findall(text):
        total += int(value) * _UNIT_SECONDS.get(unit.lower(), 0)
    if total:
        return total
    if text.isdigit():
        return int(text) * 60  # bare number means minutes
    return None


# --------------------------------------------------------------------------- text
def fa_num(value: Any) -> str:
    return str(value).translate(FA_DIGITS)


def en_num(value: Any) -> str:
    return str(value).translate(EN_DIGITS)


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=False)


def truncate(text: str, limit: int = 60) -> str:
    text = (text or "").replace("\n", " ").strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


def chunks(text: str, size: int = 3800) -> list[str]:
    if len(text) <= size:
        return [text]
    parts, current = [], ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > size:
            parts.append(current)
            current = ""
        current += line
    if current:
        parts.append(current)
    return parts


def code(text: Any) -> str:
    return f"<code>{esc(text)}</code>"


def mono(text: Any) -> str:
    return f"<pre>{esc(text)}</pre>"


def link_user(user_id: int, name: str) -> str:
    return f'<a href="tg://user?id={user_id}">{esc(name)}</a>'


def display_name(entity: Any) -> str:
    if entity is None:
        return "?"
    title = getattr(entity, "title", None)
    if title:
        return str(title)
    first = getattr(entity, "first_name", "") or ""
    last = getattr(entity, "last_name", "") or ""
    name = f"{first} {last}".strip()
    return name or (getattr(entity, "username", None) or str(getattr(entity, "id", "?")))


def media_kind(message: Any) -> str:
    if message is None:
        return ""
    for attr in (
        "photo", "video", "voice", "audio", "sticker", "gif",
        "video_note", "document", "poll", "geo", "contact",
    ):
        if getattr(message, attr, None):
            return attr
    return ""


# --------------------------------------------------------------------------- misc
def bar(percent: float, width: int = 10) -> str:
    percent = max(0.0, min(100.0, percent))
    filled = int(round(width * percent / 100))
    return "█" * filled + "░" * (width - filled)


def pct(part: float, whole: float) -> float:
    if not whole:
        return 0.0
    return max(0.0, min(100.0, part * 100 / whole))


def pick(items: Iterable[Any]) -> Any:
    items = list(items)
    return random.choice(items) if items else None


def format_bytes(num: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(num) < 1024.0:
            return f"{num:3.1f} {unit}"
        num /= 1024.0
    return f"{num:.1f} PB"


def human_number(value: float) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return str(int(value))


def is_rtl(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF]", text or ""))


def bool_icon(flag: bool, on: str = "🟢", off: str = "🔴") -> str:
    return on if flag else off


def round_up(value: float, step: int = 10) -> int:
    return int(math.ceil(value / step) * step)


# --------------------------------------------------------------------------- fancy clock fonts (TOP TOPY / ONYX style)
CLOCK_FONTS = {
    "normal":     "0123456789",
    "bold":       "𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗",
    "sans":       "𝟢𝟣𝟤𝟥𝟦𝟧𝟨𝟩𝟪𝟫",
    "sansbold":   "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵",
    "mono":       "𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿",
    "double":     "𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡",
    "circled":    "⓪①②③④⑤⑥⑦⑧⑨",
    "circledneg": "⓿❶❷❸❹❺❻❼❽❾",
    "fullwidth":  "０１２３４５６７８９",
    "fa":         "۰۱۲۳۴۵۶۷۸۹",
    "paren":      "0⑴⑵⑶⑷⑸⑹⑺⑻⑼",
    "wide":       "０１２３４５６７８９",
    "sup":        "⁰¹²³⁴⁵⁶⁷⁸⁹",
    "sub":        "₀₁₂₃₄₅₆₇₈₉",
    "arab":       "٠١٢٣٤٥٦٧٨٩",
}

# Ordered list for random rotation (exclude limited ones)
CLOCK_FONT_KEYS = [
    "bold", "sans", "sansbold", "mono", "double", "circled",
    "circledneg", "fullwidth", "fa", "wide", "sup", "sub", "arab", "normal",
]


def style_digits(text: str, style: str = "bold") -> str:
    """Replace ASCII digits with a fancy font style."""
    src = "0123456789"
    dst = CLOCK_FONTS.get(style, CLOCK_FONTS["bold"])
    if len(dst) < 10:
        dst = CLOCK_FONTS["bold"]
    table = str.maketrans(src, dst[:10])
    return text.translate(table)


def fancy_clock(dt: Optional[datetime] = None, style: str = "bold", tz_name: str = "Asia/Tehran") -> str:
    dt = dt or now(tz_name)
    base = dt.strftime("%H:%M")
    return style_digits(base, style)


def moon_or_sun(dt: Optional[datetime] = None, tz_name: str = "Asia/Tehran") -> str:
    dt = dt or now(tz_name)
    h = dt.hour
    if 6 <= h < 18:
        return "☀️"
    return "🌙"


def list_clock_fonts() -> str:
    """Return a human-readable list of available clock fonts with samples."""
    lines = []
    for key in CLOCK_FONT_KEYS:
        sample = style_digits("12:38", key)
        lines.append(f"• <code>{key}</code> → {sample}")
    return "\n".join(lines)
