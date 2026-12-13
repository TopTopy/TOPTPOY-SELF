"""TOPY SELF — ماژول قابلیت‌های اضافه (v4).

از selfbot.py با extras.setup(module) فراخوانی می‌شود و دستورها را در همان
رجیستری قبلی (cmd) ثبت می‌کند.

بخش‌ها: هوش مصنوعی، دانلودر، اطلاعات (IP/کیف پول/ترب)، ابزار (یونیکس/نقل‌قول/امضا/هشتگ)،
بله، کامنت و بنر، کیف پول، ذخیره تگ، کانال شخصی، لیست چت، کاربران ویژه،
درخواست عضویت و خوشامد، تولد، انقضا/تمدید، پشتیبان/ریست، گزارش فعالیت.
"""
import asyncio
import base64
import hashlib
import ipaddress
import json
import logging
import mimetypes
import os
import random
import re
import shutil
import socket
import time
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from telethon import events, functions, types

try:
    import jdatetime
except ImportError:
    jdatetime = None
try:
    from deep_translator import GoogleTranslator
except ImportError:
    GoogleTranslator = None

log = logging.getLogger("topy.extras")

# ───────────────────────── تنظیمات از .env ─────────────────────────
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
BALE_TOKEN = os.getenv("BALE_TOKEN", "")
BALE_CHAT_ID = os.getenv("BALE_CHAT_ID", "")
DL_MAX_MB = int(os.getenv("DL_MAX_MB", "400"))
GFILE_MAX_MB = int(os.getenv("GFILE_MAX_MB", "20"))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) TopySelf/4.0"}

NEW_DEFAULTS = {
    "sig_on": False, "sig_text": "", "tags_on": False, "tags_text": "",
    "quote_on": False, "tr_out": "", "tr_in": "",
    "sched_range": [], "banner_range": [20, 40], "banner_next": 0,
    "banners": [], "banner_chats": [],
    "comments": [], "comment_channels": [],
    "wallets": {},
    "savetag_on": False,
    "rand_channels": [], "rand_on": False, "rand_idx": 0, "rand_next": 0,
    "bale_auto": False,
    "approve_chats": [], "welcome_chats": [], "welcome_text": "👋 خوش آمدی {name}!",
    "bday_text": "🎂 تولدت مبارک {name}! 🎉", "bday_last": "",
    "expire_at": 0, "expire_warned": 0,
    "activity": {},
}

HIST: dict = {}          # تاریخچهٔ گفتگوی GPT (در حافظه)
_commented: set = set()  # جلوگیری از کامنت تکراری

HELP_NEW = {
    "تبدیل و ارز": """🔤 تبدیل متن و نرخ ارز
.فینگیلیش متن (یا ریپلای) — تبدیل فینگیلیش به فارسی
.کیبورد فارسی متن — تبدیل حروف کیبورد انگلیسی به فارسی
.کیبورد انگلیسی متن — برعکسِ قبل
.نرخ ارز [USD|EUR|...] — نرخ ارزها بر اساس پایهٔ دلار (پیشفرض)""",
    "هوش": """🧠 هوش مصنوعی (نیاز به AI_API_KEY در .env)
.mygpt متن  — گفتگوی پیوسته  |  .gpt متن — تک‌پاسخ
.mybadgpt متن — حالت بی‌تعارف (پیوسته)  |  .badgpt متن — تک‌پاسخ
.پاک mygpt — پاک‌کردن تاریخچهٔ این چت
(ریپلای هم پشتیبانی می‌شود)""",
    "دانلود": """⬇️ دانلودر (نیاز به pip install -U yt-dlp)
.gmedia لینک — TikTok / Instagram / SoundCloud / Pinterest / استوری تلگرام
.gvideo لینک [sub] — ویدیو تا 1080p (sub = زیرنویس)
.gmusic نام یا لینک  |  .searchmusic نام — جستجو و دانلود MP3
.gfile لینک — فایل مستقیم (محدودیت حجم در .env)
.copycontent (ری‌پلای) — کپی رسانهٔ پیام در چت فعلی

🍪 کوکی یوتیوب (خطای Sign in to confirm you are not a bot):
.کوکی — وضعیت کوکی، نسخهٔ yt-dlp و JS runtime
.کوکی تنظیم — روی فایل cookies.txt ری‌پلای کن (بدون SSH و ری‌استارت)
.کوکی تست — سالم‌بودن کوکی را از خود یوتیوب بپرس
.کوکی حذف — پاک‌کردن کوکی ذخیره‌شده
اکسپورت با افزونهٔ Get cookies.txt LOCALLY و فرمت Netscape (JSON قبول نیست).
اگر یوتیوب بلاک باشد، .gmusic خودکار از ساندکلاد دانلود می‌کند.""",
    "استوری": """📖 استوری
.استوری (ریپلای یا @یوزر) — دریافت استوری‌های فعال کاربر
.استوری همه (ریپلای/@یوزر) — همه استوری‌ها (فعال + آرشیو در صورت دسترسی)
.استوری پین (ریپلای/@یوزر) — استوری‌های پین‌شده
.استوری کپشن (ریپلای روی استوری یا لینک) — کپی کپشن
.استوری ارسال (ریپلای روی عکس/ویدئو) [کپشن] — انتشار استوری جدید
.استوری مقصد — تنظیم چت ذخیره خودکار (چت فعلی)
.استوری خودکار روشن/خاموش — ذخیره خودکار استوری مخاطبین ویژه/نظارت
نکته: فقط استوری‌هایی که دسترسی داری قابل دریافت‌اند.""",
    "مرجع": """📚 فرمان‌های هم‌نام با راهنمای مرجع ارسالی
.دریافت آهنگ نام — دریافت آهنگ با جست‌وجوی یوتیوب
.دریافت ویدئو لینک — دانلود ویدئو
.دریافت لیست عنوان — نمایش ۱۰ نتیجه ویدئو
.دریافت فایل لینک — دانلود لینک مستقیم با سقف حجم تنظیم‌شده
.دریافت گیت لینک — دریافت ZIP مخزن عمومی GitHub
.دریافت استوری‌ها @user — استوری‌های در دسترس کاربر
.دریافت همه استوری‌ها @user — استوری‌های فعال و پین‌شده در صورت دسترسی
.دریافت استوری‌های پین @user — استوری‌های پین‌شده
.استوری جدید — انتشار استوری از رسانه ریپلای‌شده

برخی موارد راهنمای مرجع به ربات‌های ثالث، سطح دسترسی حساب، Premium یا API جداگانه وابسته‌اند و در این نسخه تضمین نشده‌اند.""",
    "اطلاعات": """🔎 اطلاعات
.سرچ ترب نام کالا  |  .getip 8.8.8.8
.checkwallet آدرس (TRON/TON)  |  .getowner [آیدی گروه]
.mychats [تعداد]
.ununix 1700000000  |  .tounix 2025-01-01 12:00""",
    "ابزار۳": """🛠 ابزار کاربردی
.qr متن — ساخت QR Code
.قیمت btc / eth / ton / usdt / doge ...
.هش sha256|md5 متن
.ساعت جهانی London / Tokyo / New_York
.vmess لینک — بررسی کانفیگ VMess
.عدد تصادفی 1-100 (در selfbot هم هست)""",
    "رسانه۲": """🎬 رسانه و فایل
.تبدیل ویس (ریپلای ویدئو) — ویدئو به ویس
.تبدیل آهنگ (ریپلای ویدئو/ویس) — استخراج MP3
.استخراج زیپ (ریپلای فایل zip)
.spotify لینک یا نام — دانلود از اسپاتیفای/جستجو (yt-dlp)
.bind نام | دستور اصلی — ساخت دستور سفارشی
.bind لیست  |  .unbind نام""",
    "ابزار۲": """🛠 ابزار ویرایش پیام
.امضا تنظیم متن  |  .امضا روشن/خاموش
.هشتگ تنظیم #a #b  |  .هشتگ روشن/خاموش
.quote on / .quote off — نقل‌قول
.ترجمه خودکار en — ترجمهٔ پیام‌های خودت  |  .ترجمه خودکار خاموش
.ترجمه ورودی fa — ترجمهٔ پیوی ورودی به ذخیره‌شده  |  .ترجمه ورودی خاموش
(امضا/هشتگ/نقل‌قول فقط روی پیام‌های متنی ساده اعمال می‌شود)
.منو — منوی سریع""",
    "بنر": """📣 بنر و کامنت
.بنر افزودن متن  |  .بنر لیست  |  .بنر حذف N  |  .بنر پاک
.بنر چت (چت فعلی را اضافه/حذف می‌کند)  |  .بنر روشن/خاموش
.setbanertime 20-40  |  .setautotime 20-40 (زمانبندی‌ها)
.کامنت جدید متن  |  .کامنت لیست  |  .کامنت حذف N  |  .کامنت پاک
.کامنت کانال افزودن @کانال  |  .کامنت کانال حذف @کانال  |  .کامنت روشن/خاموش""",
    "کیف": """👛 کیف پول
.wpanel / .کیف لیست  |  .کیف افزودن نام آدرس  |  .کیف حذف نام
.کیف ارسال [نام] — خالی = همه\n.لینک پرداخت نام [مبلغ] — ساخت لینک پرداخت TRON/TON""",
    "اجتماعی": """🎉 اجتماعی
.تولد تنظیم 1380/5/12 (ریپلای)  |  .تولد لیست  |  .تولد حذف
.تولد روشن/خاموش (تبریک خودکار) |  .تولد متن متن
.ویژه / .حذف ویژه (ریپلای)  |  .لیست ویژه  |  .لیست سفید
.درخواست لیست  |  .درخواست تایید [N|همه]  |  .درخواست رد همه
.تایید خودکار روشن/خاموش (چت فعلی)
.خوشامد روشن/خاموش  |  .خوشامد متن سلام {name}
.savetag روشن/خاموش
.کانال تصادفی افزودن @کانال | .کانال تصادفی روشن/خاموش | .کانال تصادفی لیست
.کانال ارسال @کانال متن  |  .کانال لینک @کانال  |  .کانال آمار @کانال
.بله ارسال (ریپلای/متن)  |  .بله خودکار روشن/خاموش""",
    "امکانات جدید": """🆕 امکانات افزوده
.برش رسانه 00:00:10-00:00:30 — برش ویدئو/صوت با ریپلای
.تبدیل فرمت mp4|mkv|webm|mp3|wav|ogg|m4a|gif — تبدیل رسانه
.زیرنویس جدا fa,en — دریافت زیرنویس مستقل از لینک
.کپشن ویدئو — تبدیل گفتار ویدئو به متن (نیازمند AI_API_KEY و API سازگار با transcription)
.مقایسه صرافی BTCUSDT — مقایسه قیمت Binance/KuCoin/OKX
.هش ترون HASH — بررسی تراکنش TRON
.اذان Berlin — اوقات شرعی شهر
.فال | .جوک
.دیجی کالا لینک — اطلاعات صفحه محصول
.دامنه اینستاگرام username — بررسی تقریبی نام کاربری
.نام دستور old | new — افزودن نام جایگزین (Bind مستثنا)
.نام دستورها — فهرست نام‌های جایگزین""",
    "مدیریت": """🗂 مدیریت سلف
.انقضا — وضعیت  |  .انقضا تنظیم 30 (روز)  |  .انقضا حذف
.تمدید 30
.پشتیبان — پشتیبان تنظیمات به Saved
.بازیابی (ریپلای روی فایل json)
.خروجی json|txt|csv [تعداد] — خروجی پیام‌های چت فعلی
.ریست تنظیمات تایید
.گزارش [روز] — گزارش فعالیت""",
}


# ───────────────────────── ابزارهای کمکی ─────────────────────────
def _http(url, data=None, headers=None, timeout=45, raw=False):
    h = dict(UA)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    req = urllib.request.Request(url, data=body, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        content = r.read()
    return content if raw else json.loads(content.decode("utf-8", "replace"))


def _public_url(url: str) -> bool:
    """جلوگیری از دانلود از آدرس‌های داخلی/لوکال."""
    try:
        p = urllib.parse.urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            return False
        for info in socket.getaddrinfo(p.hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        return True
    except Exception:
        return False


def _utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def _parse_range(arg: str):
    import re as _re
    a = arg.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    m = _re.fullmatch(r"\s*(\d+)\s*[-–]\s*(\d+)\s*", a)
    if not m:
        raise ValueError("مثال: 20-40 (دقیقه)")
    lo, hi = sorted((int(m.group(1)), int(m.group(2))))
    if lo < 5:
        raise ValueError("حداقل ۵ دقیقه.")
    return [lo, hi]


def setup(m):
    """m = ماژول selfbot (برای دسترسی به client/store/cmd و غیره)."""
    store = m.store
    cmd = m.cmd
    say = m.say
    norm = m.norm
    PREFIX = m.PREFIX
    TZ = m.TZ
    DATA = m.DATA

    store.ensure_defaults(NEW_DEFAULTS)
    store.save()
    m.HELP.update(HELP_NEW)

    def C():
        return m.client

    def active():
        return m.is_active()

    async def run(fn, *a):
        return await asyncio.get_running_loop().run_in_executor(None, lambda: fn(*a))

    async def arg_or_reply(event, arg):
        return (await m.text_arg(event, arg)).strip()

    # ═════════════════════ ۰. ابزار متن و نرخ ارز (درخواستی SELF) ═════════════════════
    # نگاشت فینگیلیش ← فارسی (طولانیترها اول، تا sh/ch/gh درست تجزیه شوند)
    _FING = {
        "sh": "ش", "ch": "چ", "gh": "غ", "kh": "خ", "aa": "آ", "ee": "ه",
        "oo": "و", "ii": "ی", "ss": "ص", "zz": "ظ", "tt": "ط", "hh": "ح",
        "a": "ا", "b": "ب", "c": "چ", "d": "د", "e": "ه", "f": "ف", "g": "گ",
        "h": "ه", "i": "ی", "j": "ج", "k": "ک", "l": "ل", "m": "م", "n": "ن",
        "o": "و", "p": "پ", "q": "ق", "r": "ر", "s": "س", "t": "ت", "u": "و",
        "v": "و", "w": "و", "x": "خ", "y": "ی", "z": "ز",
    }
    # چیدمان کیبورد انگلیسی ← حروف فارسی (همان مکانی که وقتی کیبورد فارسی است)
    _KB_EN_TO_FA = dict(zip(
        "qwertyuiopasdfghjklzxcvbnm",
        "ضصثقفغعهخحجدشسیبلاتنمکگظطزرذدپو",
    ))
    _KB_FA_TO_EN = {v: k for k, v in _KB_EN_TO_FA.items()}

    def _convert(text: str, table: dict) -> str:
        out, i, s = [], 0, text.lower()
        while i < len(s):
            ch = s[i]
            if ch.isspace():
                out.append(ch); i += 1; continue
            pair = s[i:i + 2]
            if pair in table and len(pair) == 2:
                out.append(table[pair]); i += 2; continue
            out.append(table.get(ch, ch)); i += 1
        return "".join(out)

    @cmd("فینگیلیش", "فینگلیش", args=True)
    async def _fingilish(event, arg):
        q = await arg_or_reply(event, arg)
        if not q:
            return await say(event, "❌ متن بده یا ریپلای کن.")
        await say(event, _convert(q, _FING))

    @cmd("کیبورد فارسی", args=True)
    async def _kb_fa(event, arg):
        q = await arg_or_reply(event, arg)
        if not q:
            return await say(event, "❌ متن بده یا ریپلای کن.")
        await say(event, _convert(q, _KB_EN_TO_FA))

    @cmd("کیبورد انگلیسی", args=True)
    async def _kb_en(event, arg):
        q = await arg_or_reply(event, arg)
        if not q:
            return await say(event, "❌ متن بده یا ریپلای کن.")
        out = []
        for ch in q:
            out.append(_KB_FA_TO_EN.get(ch, ch))
        await say(event, "".join(out))

    @cmd("نرخ ارز", "نرخ", args=True)
    async def _rate(event, arg):
        base = (arg or "USD").strip().upper() or "USD"
        try:
            data = await run(_http, f"https://open.er-api.com/v6/latest/{urllib.parse.quote(base)}",
                             None, None, 20)
            if data.get("result") != "success":
                raise RuntimeError("سرویس نرخ پاسخ ناموفق داد.")
            rates = data.get("rates") or {}
            keys = ["IRR", "USD", "EUR", "GBP", "TRY", "AED", "BTC", "USDT", "TON"]
            lines = [f"💱 نرخ ارز —پایهٔ {base}"]
            for k in keys:
                if k in rates and rates[k]:
                    v = rates[k]
                    lines.append(f"• {k}: {v:,.2f}".replace(",", "٬"))
            await say(event, "\n".join(lines))
        except Exception as e:
            await say(event, f"❌ نرخ ارز در دسترس نیست: {type(e).__name__}")

    # ═════════════════════ ۱. هوش مصنوعی ═════════════════════
    SYS_NORMAL = ("You are a helpful assistant inside a Telegram chat. Answer concisely, "
                  "in the same language as the user (default Persian).")
    SYS_BLUNT = ("You are a blunt, informal, no-fluff assistant in a Telegram chat. Skip pleasantries "
                 "and disclaimers, give direct answers in the user's language (default Persian). "
                 "You still follow the law and basic safety rules.")

    def _chat_api(messages):
        if not AI_API_KEY:
            raise RuntimeError("AI_API_KEY در .env تنظیم نشده.")
        res = _http(f"{AI_BASE_URL}/chat/completions",
                    {"model": AI_MODEL, "messages": messages, "max_tokens": 1000},
                    {"Authorization": f"Bearer {AI_API_KEY}"}, timeout=90)
        return res["choices"][0]["message"]["content"].strip()

    async def _ai(event, arg, bad: bool, keep: bool):
        q = await arg_or_reply(event, arg)
        if not q:
            return await say(event, "❌ متن بده یا ریپلای کن.")
        await say(event, "🤖 ...")
        key = (event.chat_id, bad)
        hist = HIST.setdefault(key, []) if keep else []
        msgs = [{"role": "system", "content": SYS_BLUNT if bad else SYS_NORMAL}] + hist + \
               [{"role": "user", "content": q}]
        try:
            ans = await run(_chat_api, msgs)
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__}: {e}")
        if keep:
            hist += [{"role": "user", "content": q}, {"role": "assistant", "content": ans}]
            del hist[:-20]
        await say(event, f"🤖 {ans}")

    @cmd("mygpt", args=True)
    async def c_mygpt(event, arg):
        await _ai(event, arg, False, True)

    @cmd("mybadgpt", args=True)
    async def c_mybadgpt(event, arg):
        await _ai(event, arg, True, True)

    @cmd("gpt", "sgpt", args=True)
    async def c_gpt(event, arg):
        await _ai(event, arg, False, False)

    @cmd("badgpt", "sbadgpt", args=True)
    async def c_badgpt(event, arg):
        await _ai(event, arg, True, False)

    @cmd("پاک mygpt", "clean mygpt", "پاک gpt")
    async def c_clean_gpt(event, arg):
        HIST.pop((event.chat_id, False), None)
        HIST.pop((event.chat_id, True), None)
        await say(event, "🧹 تاریخچهٔ GPT این چت پاک شد.")

    # ═════════════════════ ۲. دانلودر ═════════════════════
    # ── ۲.۱ کوکی یوتیوب: مسیر، ذخیره از تلگرام/ENV، اعتبارسنجی ──
    YTDLP_COOKIE_HINT = (
        "🍪 یوتیوب کوکی تازه می‌خواهد (کوکی فعلی منقضی شده یا در مرورگر چرخیده است).\n"
        "۱) در مرورگر با همان اکانت وارد youtube.com شو\n"
        "۲) با افزونهٔ Get cookies.txt LOCALLY فایل را با فرمت Netscape اکسپورت کن (JSON قبول نیست)\n"
        "۳) فایل cookies.txt را در همین چت برای سلف بفرست و رویش ریپلای کن:\n"
        "     .کوکی تنظیم\n"
        "۴) با «.کوکی تست» سالم‌بودنش را چک کن\n"
        "بدون SSH و بدون ری‌استارت اعمال می‌شود."
    )

    # کوکی یوتیوب جاسازی‌شده در سورس؛ برای تغییر، همین مقدار را به‌روزرسانی کنید.
    EMBEDDED_YOUTUBE_COOKIES = r"""# Netscape HTTP Cookie File
# https://curl.haxx.se/rfc/cookie_spec.html
# This is a generated file! Do not edit.

.youtube.com	TRUE	/	TRUE	1811860427	VISITOR_PRIVACY_METADATA	CgJOTBImEiISIAsMDg8QERITFBUWFxgZGhscHR4fICEiIyQlJicoKSosIAs%3D
.youtube.com	TRUE	/	TRUE	1830868426	PREF	tz=Asia.Tehran&f6=40000000
.youtube.com	TRUE	/	TRUE	1811846801	__Secure-YNID	CpECCAUSwwEBDB6PDF7UkSTeqacHJQVBz9feVR4NNFnesOy_XnCocVuRpwJ0o0yHz51-d28pzm4IxeVpa-10TW8gpZJ84Gi32nwFRye7U68IEmjdjrDyDdcVaDRK45BA5wcomXEoEvK75qwIA2sGHeNCPMqV3vUE9dTZOAnPuPPK7vAEZ9b7maan3fgdAlYWum2ftkcv_TwPvA39SpMwmlhMqO9M-QuON5CEpe9p00w4YpkGl7F3VgKjiSL-MpLmzLbExJ5BVpUqXdYoBTJFARxY9WojHY0gXJRU168B9qLiMnWgiZXSeXQC5gwmgwDtqTpUpqVeP0_XpXV4mMG9lEik-olj3_5eByeiyMrM5WCOEwcH
.youtube.com	TRUE	/	TRUE	1827761972	SOCS	CAISFAgDEgoxMDA5Mzc4NjQ5GgJlbiABGgYIgKWf1wY
.youtube.com	TRUE	/	FALSE	1830864281	SID	g.a000FAlCxAtXShMlCut9NXT7_qlMQezL3hZkp5R0fmiqEqUO_Sw6iYVq1FOp31VrO73Y3Bj28wACgYKAb4SARESFQHGX2MiV7W0qhtzk1RsuylkfzlYrhoVAUF8yKrIJhqAOSSOcFvUxlq9CCJf0076
.youtube.com	TRUE	/	TRUE	1827840281	__Secure-1PSIDTS	sidts-CjQBnJZzarnJAkTYiGOKIoKbVtZ6MjY03VieNCFnO09-e95EFk2AzNl_ZXYj4Cypu60Vt1cfEAA
.youtube.com	TRUE	/	TRUE	1827840281	__Secure-3PSIDTS	sidts-CjQBnJZzarnJAkTYiGOKIoKbVtZ6MjY03VieNCFnO09-e95EFk2AzNl_ZXYj4Cypu60Vt1cfEAA
.youtube.com	TRUE	/	TRUE	1830864281	__Secure-1PSID	g.a000FAlCxAtXShMlCut9NXT7_qlMQezL3hZkp5R0fmiqEqUO_Sw62I6hGYjmvzU4wDK0XzTsbQACgYKAeASARESFQHGX2MilX674OLeX_Tbw0OnXki_-RoVAUF8yKqV0nge_7TPHIvGGPtpMolt0076
.youtube.com	TRUE	/	TRUE	1830864281	__Secure-3PSID	g.a000FAlCxAtXShMlCut9NXT7_qlMQezL3hZkp5R0fmiqEqUO_Sw6HioDPdiKWEADg2_0BLIHvQACgYKAQ8SARESFQHGX2Mi_WynFxFtGNduAL8gDOM06RoVAUF8yKqsUrz3aadcGcG4PudJrr8o0076
.youtube.com	TRUE	/	FALSE	1830864281	HSID	AIA4f2l_wcbYWrVY6
.youtube.com	TRUE	/	TRUE	1830864281	SSID	AderODZbHR8Gmrh03
.youtube.com	TRUE	/	FALSE	1830864281	APISID	8E4TLQD9lLYzQ2Ly/Aa05eRy2v98-gcNcw
.youtube.com	TRUE	/	TRUE	1830864281	SAPISID	5IULngXnFJ2F491m/AtLMbxvwft1786Zev
.youtube.com	TRUE	/	TRUE	1830864281	__Secure-1PAPISID	5IULngXnFJ2F491m/AtLMbxvwft1786Zev
.youtube.com	TRUE	/	TRUE	1830864281	__Secure-3PAPISID	5IULngXnFJ2F491m/AtLMbxvwft1786Zev
.youtube.com	TRUE	/	FALSE	1827844429	SIDCC	APD_SKEhmOfl7LZayONkRXCQ-QE6Y75bVcv_dCQNspGd3RCW1ydqYVFkt_eqAF0ecFKFtq8O4g
.youtube.com	TRUE	/	TRUE	1827844429	__Secure-1PSIDCC	APD_SKF3ZKLbsPHgDBl0XSdbfWVP57NNIZfVXD1TEK1-d7G7vgiTLHH55PQNPUL1ge3NJhzJeMk
.youtube.com	TRUE	/	TRUE	1827844429	__Secure-3PSIDCC	APD_SKG4b3KKuPOltTv2H0Kxc9em7avPDfalzkrkMDj2NSsMb1-CxX2Dbj6h0KszXtgMLP1clQ
.youtube.com	TRUE	/	TRUE	1828359004	LOGIN_INFO	AFmmF2swRAIgEIb-m2WfiRcrtZrIoAWpbqlU7gWhjj8oaoYhIHnJTAECIBeUahVc1xan3UEIgK3u6xrOmL6BNjkjOJuWQ27d2lSe:QUQ3MjNmeVdPdzlYVGdtMzZ5aEF3S21qOUdOQWw3SjBkQ1FXbWhUQWpoY1IxZGNPSTBlQjItbW9KYnlVdVhPY2RBa3ZjUHR6aGtIUGIzOFJBaGdtM3BPNVVGYkRRMDhVZGx4VDhNZ0pxTHNabUlTYXJScVp2Nm5VbFhuUEZXUmVzemVkU2k1UTNUSXhuTXFuYVBkOEMzSnd2UVRCZDRicy1n
.youtube.com	TRUE	/	TRUE	1811860427	VISITOR_INFO1_LIVE	uFd7GsGLBwo
.youtube.com	TRUE	/	TRUE	0	YSC	e6X1nJ3ZU90
.youtube.com	TRUE	/	FALSE	1796308430	ST-1supwba	session_logininfo=AFmmF2swRAIgEIb-m2WfiRcrtZrIoAWpbqlU7gWhjj8oaoYhIHnJTAECIBeUahVc1xan3UEIgK3u6xrOmL6BNjkjOJuWQ27d2lSe%3AQUQ3MjNmeVdPdzlYVGdtMzZ5aEF3S21qOUdOQWw3SjBkQ1FXbWhUQWpoY1IxZGNPSTBlQjItbW9KYnlVdVhPY2RBa3ZjUHR6aGtIUGIzOFJBaGdtM3BPNVVGYkRRMDhVZGx4VDhNZ0pxTHNabUlTYXJScVp2Nm5VbFhuUEZXUmVzemVkU2k1UTNUSXhuTXFuYVBkOEMzSnd2UVRCZDRicy1n
.youtube.com	TRUE	/	FALSE	1796308431	ST-pi9i8c	session_logininfo=AFmmF2swRAIgEIb-m2WfiRcrtZrIoAWpbqlU7gWhjj8oaoYhIHnJTAECIBeUahVc1xan3UEIgK3u6xrOmL6BNjkjOJuWQ27d2lSe%3AQUQ3MjNmeVdPdzlYVGdtMzZ5aEF3S21qOUdOQWw3SjBkQ1FXbWhUQWpoY1IxZGNPSTBlQjItbW9KYnlVdVhPY2RBa3ZjUHR6aGtIUGIzOFJBaGdtM3BPNVVGYkRRMDhVZGx4VDhNZ0pxTHNabUlTYXJScVp2Nm5VbFhuUEZXUmVzemVkU2k1UTNUSXhuTXFuYVBkOEMzSnd2UVRCZDRicy1n
.youtube.com	TRUE	/	FALSE	1796308431	ST-l3hjtt	session_logininfo=AFmmF2swRAIgEIb-m2WfiRcrtZrIoAWpbqlU7gWhjj8oaoYhIHnJTAECIBeUahVc1xan3UEIgK3u6xrOmL6BNjkjOJuWQ27d2lSe%3AQUQ3MjNmeVdPdzlYVGdtMzZ5aEF3S21qOUdOQWw3SjBkQ1FXbWhUQWpoY1IxZGNPSTBlQjItbW9KYnlVdVhPY2RBa3ZjUHR6aGtIUGIzOFJBaGdtM3BPNVVGYkRRMDhVZGx4VDhNZ0pxTHNabUlTYXJScVp2Nm5VbFhuUEZXUmVzemVkU2k1UTNUSXhuTXFuYVBkOEMzSnd2UVRCZDRicy1n
.youtube.com	TRUE	/	TRUE	1811846804	__Secure-ROLLOUT_TOKEN	CIGY9dem86za4AEQlPzXm8_plwMYk4mxzYe3mAM%3D"""

    def _cookie_target():
        return DATA / "cookies.txt"

    def _cookie_write(text):
        """نوشتن اتمیک فایل کوکی با دسترسی ۶۰۰."""
        p = _cookie_target()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name("cookies.txt.tmp")
        tmp.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except Exception:
            pass
        tmp.replace(p)
        return p

    def _cookie_from_env():
        """کوکی از ENV (base64 یا متن خام) را در DATA/cookies.txt می‌نویسد.

        اگر فایل روی دیسک از ENV تازه‌تر باشد (مثلاً با «.کوکی تنظیم» آپلود شده)
        دست‌نخورده می‌ماند؛ با تغییر مقدار ENV دوباره نوشته می‌شود.
        """
        b64 = (os.getenv("YTDLP_COOKIES_B64") or "").strip()
        raw = (os.getenv("YTDLP_COOKIES_TEXT") or "").strip()
        # اگر ENV تنظیم نشده باشد، از کوکی جاسازی‌شده در همین سورس استفاده کن.
        if not b64 and not raw:
            raw = EMBEDDED_YOUTUBE_COOKIES
        try:
            if b64:
                txt = base64.b64decode(b64 + "=" * (-len(b64) % 4)).decode("utf-8", "replace")
            else:
                txt = raw.replace("\\n", "\n")
            if "\t" not in txt:
                log.warning("YTDLP_COOKIES_B64/TEXT فرمت Netscape ندارد؛ نادیده گرفته شد")
                return None
            dst, stamp = _cookie_target(), DATA / ".cookies.env.sha256"
            sha = hashlib.sha256(txt.encode("utf-8", "replace")).hexdigest()
            old = ""
            try:
                old = stamp.read_text(encoding="utf-8").strip()
            except Exception:
                pass
            if (dst.is_file() and stamp.is_file() and old == sha
                    and dst.stat().st_mtime > stamp.stat().st_mtime):
                return dst
            _cookie_write(txt)
            stamp.write_text(sha, encoding="utf-8")
            log.info("کوکی یوتیوب از ENV در %s نوشته شد", dst)
            return dst
        except Exception as e:
            log.warning("خواندن کوکی از ENV ناموفق: %s", e)
            return None

    def _ydl_cookie_path():
        """مسیر فایل کوکی: YTDLP_COOKIES ← DATA/cookies.txt ← کنار پروژه ← cwd."""
        env_path = (os.getenv("YTDLP_COOKIES") or "").strip()
        candidates = []
        if env_path:
            candidates.append(Path(env_path).expanduser())
        try:
            candidates.append(_cookie_target())
        except Exception:
            pass
        candidates.append(Path(__file__).resolve().parent / "cookies.txt")
        candidates.append(Path.cwd() / "cookies.txt")
        for p in candidates:
            try:
                if p.is_file() and p.stat().st_size > 20:
                    return str(p)
            except Exception:
                continue
        return None

    _AUTH_COOKIES = {
        "SID", "SAPISID", "APISID", "LOGIN_INFO",
        "__Secure-1PSID", "__Secure-3PSID",
        "__Secure-1PAPISID", "__Secure-3PAPISID",
    }

    def _cookie_health():
        """خلاصهٔ وضعیت فایل کوکی برای نمایش و عیب‌یابی."""
        path = _ydl_cookie_path()
        h = {"path": path, "total": 0, "auth": 0, "expired": 0,
             "mtime": None, "has_google": False, "names": set()}
        if not path:
            return h
        try:
            p = Path(path)
            h["mtime"] = datetime.fromtimestamp(p.stat().st_mtime)
            now = time.time()
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                f = line.split("\t")
                if len(f) < 7:
                    continue
                h["total"] += 1
                h["names"].add(f[5])
                if "google.com" in f[0]:
                    h["has_google"] = True
                try:
                    exp = int(float(f[4]))
                except Exception:
                    exp = 0
                if exp and exp < now:
                    h["expired"] += 1
                elif f[5] in _AUTH_COOKIES:
                    h["auth"] += 1
        except Exception as e:
            log.warning("خواندن کوکی ناموفق: %s", e)
        return h

    def _js_runtimes():
        """yt-dlp جدید برای حل nsig به یک JS runtime نیاز دارد (deno/node/bun)."""
        env = (os.getenv("YTDLP_JS_RUNTIME") or "").strip().lower()
        order = [env] if env else ["deno", "node", "bun"]
        for name in order:
            if name not in ("deno", "node", "bun"):
                continue
            exe = shutil.which(name)
            if exe:
                return {name: {"path": exe}}
        return {}

    def _client_chain():
        """نردبان کلاینت‌های یوتیوب؛ با YTDLP_PLAYER_CLIENTS قابل تغییر است.

        مثال: YTDLP_PLAYER_CLIENTS="default,tv,web_safari+web"
        """
        env = (os.getenv("YTDLP_PLAYER_CLIENTS") or "").strip()
        if env:
            chain = []
            for grp in env.split(","):
                grp = grp.strip()
                if not grp:
                    continue
                if grp.lower() in ("default", "auto"):
                    chain.append(None)
                else:
                    chain.append([c for c in re.split(r"[+ ]+", grp) if c])
            if chain:
                return chain
        return [None, ["tv"], ["web_safari", "web"]]

    class _YdlLog:
        """هشدارهای yt-dlp را جمع می‌کند تا خطای «کوکی مرده» قابل تشخیص شود."""

        def __init__(self):
            self.warnings = []

        def debug(self, msg):
            return

        def info(self, msg):
            return

        def warning(self, msg):
            self.warnings.append(str(msg))

        def error(self, msg):
            self.warnings.append(str(msg))

    def _ydl_base_opts():
        opts = {
            "quiet": True, "no_warnings": False, "noprogress": True,
            "noplaylist": True, "socket_timeout": 30, "retries": 3,
            "http_headers": {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9,fa;q=0.8",
            },
        }
        cf = _ydl_cookie_path()
        if cf:
            opts["cookiefile"] = cf
        js = _js_runtimes()
        if js:
            opts["js_runtimes"] = js
            opts["remote_components"] = {"ejs:github"}
        return opts

    _BLOCK_KEYS = (
        "sign in to confirm", "not a bot", "cookies are no longer valid",
        "login required", "confirm your age", "http error 403",
        "no video formats found", "po token", "missing pot",
    )

    def _is_bot_block(exc, warns=()):
        blob = (str(exc) + " " + " ".join(warns)).lower()
        return any(k in blob for k in _BLOCK_KEYS)

    def _ydl_format_opts(opts, mode, subs=False):
        if mode == "video":
            opts["format"] = "best[height<=1080][ext=mp4]/best[height<=1080]/best"
            if subs:
                opts.update({"writesubtitles": True, "writeautomaticsub": True,
                             "subtitleslangs": ["fa", "en"], "subtitlesformat": "srt"})
        elif mode == "audio":
            opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
            if shutil.which("ffmpeg"):
                opts["format"] = "bestaudio/best"
                opts["postprocessors"] = [{"key": "FFmpegExtractAudio",
                                           "preferredcodec": "mp3",
                                           "preferredquality": "192"}]
        else:
            opts["format"] = "best"
        return opts

    def _ydl_download(url, outdir, mode, subs=False):
        """دانلود با نردبان کلاینت‌ها؛ اگر یوتیوب بلاک کند کلاینت بعدی امتحان می‌شود."""
        import yt_dlp
        last_err, last_warns = None, []
        for clients in _client_chain():
            lg = _YdlLog()
            opts = _ydl_format_opts(_ydl_base_opts(), mode, subs)
            opts["logger"] = lg
            opts["outtmpl"] = str(outdir / "%(title).80s.%(ext)s")
            opts["max_filesize"] = DL_MAX_MB * 1024 * 1024
            if clients:
                opts["extractor_args"] = {"youtube": {"player_client": clients}}
            try:
                with yt_dlp.YoutubeDL(opts) as y:
                    info = y.extract_info(url, download=True)
                if info is None:
                    raise RuntimeError("نتیجه‌ای از yt-dlp برنگشت (احتمالاً بلاک یوتیوب یا بدون نتیجه).")
                if "entries" in info:
                    entries = [e for e in (info.get("entries") or []) if e]
                    if not entries:
                        raise RuntimeError("جستجو نتیجه‌ای نداشت یا یوتیوب بلاک کرده.")
                    info = entries[0]
                return info
            except Exception as e:
                last_err, last_warns = e, list(lg.warnings)
                dead = any("no longer valid" in w.lower() for w in last_warns)
                log.warning("yt-dlp (clients=%s) ناموفق: %s%s", clients, e,
                            " [کوکی منقضی]" if dead else "")
                for f in outdir.glob("*"):
                    try:
                        f.unlink()
                    except Exception:
                        pass
                if not _is_bot_block(e, last_warns):
                    raise
        msg = str(last_err) if last_err else "دانلود ناموفق بود."
        extra = [w for w in last_warns[-3:] if w]
        if extra:
            msg += " | " + " | ".join(extra)
        raise RuntimeError(msg)

    def _ydl_probe(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ"):
        """فقط متادیتا می‌گیرد تا سالم‌بودن کوکی/دسترسی یوتیوب سنجیده شود."""
        import yt_dlp
        lg = _YdlLog()
        opts = _ydl_base_opts()
        opts.update({"logger": lg, "skip_download": True})
        try:
            with yt_dlp.YoutubeDL(opts) as y:
                info = y.extract_info(url, download=False) or {}
            return {"ok": True, "title": info.get("title") or "-",
                    "uploader": info.get("uploader") or "-", "warns": lg.warnings}
        except Exception as e:
            return {"ok": False, "error": f"{type(e).__name__}: {e}", "warns": lg.warnings}

    # کوکی ENV همان لحظهٔ راه‌اندازی روی دیسک نوشته می‌شود
    try:
        _cookie_from_env()
    except Exception as _e:  # noqa: BLE001
        log.warning("materialize cookie from env failed: %s", _e)

    async def _send_downloaded(event, outdir, info):
        files = sorted(p for p in outdir.iterdir() if p.is_file())
        if not files:
            await say(event, f"❌ فایلی دریافت نشد (شاید بزرگ‌تر از {DL_MAX_MB}MB است).")
            return False
        await say(event, "⬆️ در حال ارسال...")
        main = [p for p in files if p.suffix.lower() not in (".srt", ".vtt")]
        caption = (info.get("title") or "")[:200]
        for p in main[:1]:
            await C().send_file(event.chat_id, str(p), caption=caption, parse_mode=None,
                                supports_streaming=True,
                                reply_to=event.reply_to_msg_id or None)
        for p in files:
            if p.suffix.lower() in (".srt", ".vtt"):
                await C().send_file(event.chat_id, str(p), caption="📝 زیرنویس", parse_mode=None)
        return True

    async def _download_and_send(event, url, mode, subs=False, fallback_query=None):
        try:
            import yt_dlp  # noqa: F401
        except ImportError:
            return await say(event, "❌ pip install yt-dlp")
        if not url.startswith(("ytsearch", "scsearch")) and not _public_url(url):
            return await say(event, "❌ لینک نامعتبر یا غیرمجاز.")
        await say(event, "⏬ در حال دانلود...")
        outdir = DATA / "dl" / uuid.uuid4().hex[:8]
        outdir.mkdir(parents=True, exist_ok=True)
        try:
            try:
                info = await run(_ydl_download, url, outdir, mode, subs)
            except Exception as e:
                # یوتیوب بلاک کرد؟ برای موزیک از ساندکلاد (بدون کوکی) بگیر
                if fallback_query and mode == "audio" and _is_bot_block(e):
                    await say(event, "🔁 یوتیوب بلاک کرد؛ از ساندکلاد امتحان می‌کنم...")
                    info = await run(_ydl_download, f"scsearch1:{fallback_query}", outdir, "audio")
                else:
                    raise
            if await _send_downloaded(event, outdir, info):
                try:
                    await event.delete()
                except Exception:
                    pass
        except Exception as e:
            msg = str(e)
            if _is_bot_block(e):
                await say(event, f"❌ {msg[:200]}\n\n{YTDLP_COOKIE_HINT}")
            else:
                await say(event, f"❌ {type(e).__name__}: {msg[:300]}")
        finally:
            shutil.rmtree(outdir, ignore_errors=True)

    # ── ۲.۲ مدیریت کوکی یوتیوب از تلگرام (بدون SSH) ──
    @cmd("کوکی", "cookies", "کوکی یوتیوب", args=True)
    async def c_cookies(event, arg):
        words = norm(arg).lower().strip().lstrip(".").split()
        action = words[0] if words else ""
        rest = " ".join(words[1:]).strip()

        if action in ("تنظیم", "ذخیره", "set", "save"):
            r = await event.get_reply_message()
            doc = getattr(r, "document", None) if r else None
            if not doc:
                return await say(
                    event,
                    "📄 فایل cookies.txt را برای سلف بفرست، رویش ری‌پلای کن و بنویس:\n"
                    ".کوکی تنظیم",
                )
            if (getattr(doc, "size", 0) or 0) > 2 * 1024 * 1024:
                return await say(event, "❌ فایل کوکی باید کمتر از ۲ مگابایت باشد.")
            try:
                raw = await r.download_media(bytes)
                txt = (raw or b"").decode("utf-8", "replace")
            except Exception as e:
                return await say(event, f"❌ خواندن فایل ناموفق: {e}")
            if "\t" not in txt or ("youtube" not in txt.lower() and "google" not in txt.lower()):
                return await say(
                    event,
                    "❌ این فایل فرمت Netscape کوکی نیست.\n"
                    "با افزونهٔ Get cookies.txt LOCALLY و گزینهٔ Netscape اکسپورت کن (خروجی JSON قبول نیست).",
                )
            try:
                _cookie_write(txt)
            except Exception as e:
                return await say(event, f"❌ ذخیرهٔ کوکی ناموفق: {e}\nمسیر DATA_DIR قابل نوشتن نیست.")
            h = _cookie_health()
            return await say(
                event,
                f"✅ کوکی ذخیره شد: {h['path']}\n"
                f"🧾 {h['total']} کوکی | 🔑 {h['auth']} کوکی ورود | ⌛ {h['expired']} منقضی\n"
                "حالا «.کوکی تست» را بزن.",
            )

        if action in ("تست", "test", "چک"):
            target = rest if rest.startswith("http") else "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
            h = _cookie_health()
            await say(event, "🔎 در حال تست کوکی...")
            res = await run(_ydl_probe, target)
            warns = res.get("warns", [])
            dead = any("no longer valid" in w.lower() for w in warns)
            note = f"🍪 کوکی: {h['path']}" if h["path"] else "⚠️ کوکی‌ای تنظیم نشده (دسترسی ناشناس)"
            if res.get("ok") and not dead:
                return await say(
                    event,
                    f"✅ یوتیوب پاسخ داد.\n🎬 {res['title']} — {res['uploader']}\n{note}\n"
                    f"🧾 {h['total']} کوکی | 🔑 {h['auth']} ورود | ⌛ {h['expired']} منقضی\n"
                    "برای تست دقیق، همان لینکی که خطا می‌دهد را بده: .کوکی تست <لینک>",
                )
            if dead:
                return await say(
                    event,
                    "❌ یوتیوب خودش می‌گوید این کوکی معتبر نیست (چرخیده/منقضی).\n"
                    f"{note}\n"
                    "ویدیوهای معمولی ناشناس باز می‌شوند، ولی آهنگ‌ها و ویدیوهای نیازمند ورود خطا می‌دهند.\n\n"
                    + YTDLP_COOKIE_HINT,
                )
            return await say(
                event,
                f"❌ یوتیوب پاسخ نداد.\n{str(res.get('error', ''))[:250]}\n{note}\n\n{YTDLP_COOKIE_HINT}",
            )

        if action in ("حذف", "پاک", "del", "delete", "remove"):
            gone = []
            for f in (_cookie_target(), DATA / ".cookies.env.sha256"):
                try:
                    if f.is_file():
                        f.unlink()
                        gone.append(f.name)
                except Exception:
                    pass
            msg = "🗑 " + ("، ".join(gone) + " حذف شد." if gone else "فایلی برای حذف نبود.")
            return await say(event, msg + "\n(اگر cookies.txt کنار پروژه هم باشد، از آن استفاده می‌شود.)")

        # پیش‌فرض: وضعیت
        h = _cookie_health()
        out = ["🍪 وضعیت کوکی یوتیوب"]
        if h["path"]:
            out.append(f"📁 {h['path']}")
            out.append(f"🧾 {h['total']} کوکی | 🔑 {h['auth']} ورود | ⌛ {h['expired']} منقضی")
            if h["mtime"]:
                out.append(f"🕒 آخرین تغییر: {h['mtime']:%Y-%m-%d %H:%M}")
            if h["auth"] == 0:
                out.append("⚠️ کوکی ورود (SID) ندارد → فقط دسترسی ناشناس")
            if not h["has_google"]:
                out.append("ℹ️ کوکی دامنهٔ google.com ندارد (اختیاری)")
        else:
            out.append("❌ فایل کوکی پیدا نشد")
        js = _js_runtimes()
        out.append("⚙️ JS runtime: " + ("، ".join(js) if js else "❌ نیست (deno یا node نصب کن)"))
        try:
            import yt_dlp
            out.append("📦 yt-dlp: " + getattr(yt_dlp.version, "__version__", "?"))
        except Exception:
            out.append("📦 yt-dlp: ❌ نصب نیست (pip install -U yt-dlp)")
        out.append("\n.کوکی تنظیم (ری‌پلای روی فایل) | .کوکی تست | .کوکی حذف")
        await say(event, "\n".join(out))

    STORY_RE = re.compile(r"(?:t\.me|telegram\.me)/([A-Za-z0-9_]+)/s/(\d+)")

    async def _download_story(event, user, sid):
        peer = await C().get_input_entity(user)
        res = await C()(functions.stories.GetStoriesByIDRequest(peer=peer, id=[int(sid)]))
        if not res.stories:
            return await say(event, "❌ استوری پیدا نشد (حذف‌شده یا دسترسی نداری).")
        st = res.stories[0]
        outdir = DATA / "dl" / uuid.uuid4().hex[:8]
        outdir.mkdir(parents=True, exist_ok=True)
        try:
            path = await C().download_media(st.media, file=str(outdir / "story"))
            await C().send_file(event.chat_id, path, caption=f"📖 استوری @{user}", parse_mode=None)
            await event.delete()
        finally:
            shutil.rmtree(outdir, ignore_errors=True)

    @cmd("gmedia", args=True)
    async def c_gmedia(event, arg):
        url = (await arg_or_reply(event, arg)).split()[0] if await arg_or_reply(event, arg) else ""
        if not url:
            return await say(event, "❌ لینک بده.")
        sm = STORY_RE.search(url)
        if sm:
            try:
                return await _download_story(event, sm.group(1), sm.group(2))
            except Exception as e:
                return await say(event, f"❌ {type(e).__name__}: {e}")
        await _download_and_send(event, url, "media")

    @cmd("gvideo", "دریافت ویدئو", args=True)
    async def c_gvideo(event, arg):
        parts = (await arg_or_reply(event, arg)).split()
        if not parts:
            return await say(event, "❌ لینک بده.")
        await _download_and_send(event, parts[0], "video", subs="sub" in parts[1:] or "زیرنویس" in parts[1:])

    @cmd("دریافت لیست", "لیست ویدئو", args=True)
    async def c_video_search_list(event, arg):
        query = (await arg_or_reply(event, arg)).strip()
        if not query:
            return await say(event, "❌ عنوان ویدئو را بنویس. مثال: .دریافت لیست آموزش پایتون")
        try:
            import yt_dlp
            def search_videos():
                opts = _ydl_base_opts()
                opts.update({"skip_download": True, "extract_flat": True})
                with yt_dlp.YoutubeDL(opts) as ydl:
                    return ydl.extract_info("ytsearch10:" + query, download=False) or {}
            info = await asyncio.to_thread(search_videos)
            entries = [e for e in (info.get("entries") or []) if e]
            if not entries:
                return await say(event, "❌ نتیجه‌ای پیدا نشد یا یوتیوب بلاک کرده.\n\n" + YTDLP_COOKIE_HINT)
            lines = ["🎬 ۱۰ نتیجه جست‌وجوی ویدئو:"]
            for i, item in enumerate(entries[:10], 1):
                url = item.get("url") or item.get("webpage_url")
                if url and not str(url).startswith("http"):
                    url = "https://www.youtube.com/watch?v=" + str(url)
                title = (item.get("title") or "بدون عنوان").replace("\n", " ")[:100]
                if url:
                    lines.append(f"{i}. {title}\n{url}\nبرای دانلود: .دریافت ویدئو {url}")
            await say(event, "\n\n".join(lines))
        except Exception as exc:
            await say(event, f"❌ جست‌وجوی ویدئو ناموفق بود: {type(exc).__name__}: {exc}")

    @cmd("gmusic", "searchmusic", "جستجوی موزیک", "موزیک", "دریافت اهنگ", "دریافت آهنگ", args=True)
    async def c_gmusic(event, arg):
        q = await arg_or_reply(event, arg)
        if not q:
            return await say(event, "❌ نام آهنگ یا لینک بده.")
        url = q if re.match(r"https?://", q) else f"ytsearch1:{q}"
        # اگر یوتیوب کوکی/ربات را رد کرد، همان نام از ساندکلاد گرفته می‌شود
        await _download_and_send(event, url, "audio",
                                 fallback_query=None if url.startswith("http") else q)

    @cmd("gfile", "دریافت فایل", args=True)
    async def c_gfile(event, arg):
        url = (await arg_or_reply(event, arg)).split()[0] if await arg_or_reply(event, arg) else ""
        if not url or not _public_url(url):
            return await say(event, "❌ لینک مستقیم معتبر بده.")
        await say(event, "⏬ در حال دانلود...")
        outdir = DATA / "dl" / uuid.uuid4().hex[:8]
        outdir.mkdir(parents=True, exist_ok=True)
        limit = GFILE_MAX_MB * 1024 * 1024

        def fetch():
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                size = int(r.headers.get("Content-Length") or 0)
                if size > limit:
                    raise ValueError(f"حجم بیشتر از {GFILE_MAX_MB}MB")
                name = Path(urllib.parse.unquote(urllib.parse.urlparse(r.geturl()).path)).name or "file"
                if "." not in name:
                    name += mimetypes.guess_extension(r.headers.get_content_type() or "") or ""
                dest = outdir / name[:100]
                got = 0
                with open(dest, "wb") as f:
                    while chunk := r.read(1 << 16):
                        got += len(chunk)
                        if got > limit:
                            raise ValueError(f"حجم بیشتر از {GFILE_MAX_MB}MB")
                        f.write(chunk)
            return dest

        try:
            dest = await run(fetch)
            await C().send_file(event.chat_id, str(dest), caption=dest.name, parse_mode=None)
            await event.delete()
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")
        finally:
            shutil.rmtree(outdir, ignore_errors=True)


    # ═════════════════════ استوری ═════════════════════
    async def _resolve_story_peer(event, arg):
        """Get peer from reply, arg username/id, or current chat user."""
        arg = (arg or "").strip()
        r = await event.get_reply_message()
        if r and r.sender_id:
            try:
                return await C().get_input_entity(r.sender_id)
            except Exception:
                pass
        if arg:
            try:
                return await C().get_input_entity(arg.lstrip("@"))
            except Exception as e:
                raise ValueError(f"کاربر پیدا نشد: {e}")
        # try chat if private
        if event.is_private:
            try:
                return await C().get_input_entity(event.chat_id)
            except Exception:
                pass
        raise ValueError("ریپلای کن یا @یوزر بده.")

    async def _send_stories(event, peer, stories, title="استوری"):
        if not stories:
            return await say(event, "❌ استوری‌ای پیدا نشد (یا دسترسی نداری).")
        count = 0
        for st in stories:
            try:
                caption = getattr(st, "caption", None) or ""
                media = getattr(st, "media", None)
                if not media:
                    continue
                path = await C().download_media(media, file=str(DATA / "dl" / f"story_{st.id}"))
                cap = f"📖 {title} #{getattr(st, 'id', '')}\n{caption}"[:1000]
                await C().send_file(event.chat_id, path, caption=cap, parse_mode=None)
                count += 1
                try:
                    Path(path).unlink(missing_ok=True)
                except Exception:
                    pass
            except Exception as e:
                log.warning("story send failed: %s", e)
        if count == 0:
            await say(event, "❌ دانلود استوری‌ها ناموفق بود.")
        else:
            try:
                await event.delete()
            except Exception:
                pass

    @cmd("استوری", "دریافت استوری ها", "دریافت استوری‌ها", args=True)
    async def c_story(event, arg):
        arg = (arg or "").strip()
        low = arg.lower()
        # subcommands routed here if no space command match
        if low.startswith("همه") or low.startswith("all"):
            return await c_story_all(event, arg.split(None, 1)[1] if " " in arg else "")
        if low.startswith("پین") or low.startswith("pin"):
            return await c_story_pinned(event, arg.split(None, 1)[1] if " " in arg else "")
        if low.startswith("کپشن") or low.startswith("caption"):
            return await c_story_caption(event, arg.split(None, 1)[1] if " " in arg else "")
        if low.startswith("ارسال") or low.startswith("post"):
            return await c_story_post(event, arg.split(None, 1)[1] if " " in arg else "")
        if low.startswith("مقصد"):
            return await c_story_dest(event, "")
        if low.startswith("خودکار"):
            return await c_story_auto(event, arg.split(None, 1)[1] if " " in arg else "")

        try:
            peer = await _resolve_story_peer(event, arg)
        except ValueError as e:
            return await say(event, f"❌ {e}")
        try:
            res = await C()(functions.stories.GetPeerStoriesRequest(peer=peer))
            stories = list(getattr(getattr(res, "stories", None), "stories", None) or [])
            await _send_stories(event, peer, stories, "استوری فعال")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    @cmd("استوری همه", "دریافت همه استوری ها", "دریافت همه استوری‌ها", args=True)
    async def c_story_all(event, arg):
        try:
            peer = await _resolve_story_peer(event, arg)
        except ValueError as e:
            return await say(event, f"❌ {e}")
        try:
            # active
            res = await C()(functions.stories.GetPeerStoriesRequest(peer=peer))
            stories = list(getattr(getattr(res, "stories", None), "stories", None) or [])
            # try pinned / archive if available
            try:
                pinned = await C()(functions.stories.GetPinnedStoriesRequest(peer=peer, offset_id=0, limit=50))
                stories.extend(list(getattr(pinned, "stories", None) or []))
            except Exception:
                pass
            await _send_stories(event, peer, stories, "استوری")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    @cmd("استوری پین", "دریافت استوری های پین", "دریافت استوری‌های پین", args=True)
    async def c_story_pinned(event, arg):
        try:
            peer = await _resolve_story_peer(event, arg)
        except ValueError as e:
            return await say(event, f"❌ {e}")
        try:
            res = await C()(functions.stories.GetPinnedStoriesRequest(peer=peer, offset_id=0, limit=50))
            stories = list(getattr(res, "stories", None) or [])
            await _send_stories(event, peer, stories, "استوری پین")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    @cmd("استوری کپشن", args=True)
    async def c_story_caption(event, arg):
        r = await event.get_reply_message()
        text = ""
        if r:
            text = r.message or r.raw_text or ""
            if not text and r.media:
                text = "[بدون کپشن متنی]"
        if not text and arg.strip():
            # try as story link
            sm = STORY_RE.search(arg)
            if sm:
                try:
                    peer = await C().get_input_entity(sm.group(1))
                    res = await C()(functions.stories.GetStoriesByIDRequest(peer=peer, id=[int(sm.group(2))]))
                    if res.stories:
                        text = getattr(res.stories[0], "caption", None) or "[بدون کپشن]"
                except Exception as e:
                    return await say(event, f"❌ {e}")
        if not text:
            return await say(event, "❌ ریپلای روی پیام/استوری یا لینک استوری بده.")
        await say(event, f"📝 کپشن:\n{text}")

    @cmd("استوری ارسال", "استوری جدید", args=True)
    async def c_story_post(event, arg):
        r = await event.get_reply_message()
        if not r or not r.media:
            return await say(event, "❌ روی یک عکس یا ویدئو ریپلای کن.")
        caption = (arg or "").strip() or (r.message or "")
        try:
            # Telethon: SendStoryRequest
            media = await C().upload_file(await r.download_media(file=bytes))
            # Prefer photo/document input
            from telethon.tl.types import InputMediaUploadedPhoto, InputMediaUploadedDocument
            if r.photo:
                input_media = InputMediaUploadedPhoto(file=media)
            else:
                input_media = InputMediaUploadedDocument(
                    file=media,
                    mime_type=r.file.mime_type if r.file else "video/mp4",
                    attributes=[],
                )
            await C()(functions.stories.SendStoryRequest(
                peer="me",
                media=input_media,
                caption=caption[:2048] if caption else "",
                privacy_rules=[types.InputPrivacyValueAllowAll()],
            ))
            await say(event, "✅ استوری ارسال شد.")
        except Exception as e:
            await say(event, f"❌ ارسال استوری: {type(e).__name__}: {e}")

    @cmd("استوری مقصد")
    async def c_story_dest(event, arg):
        store = m.store
        store["story_dest"] = event.chat_id
        store.save()
        await say(event, f"✅ مقصد ذخیره خودکار استوری: این چت ({event.chat_id})")

    @cmd("استوری خودکار", args=True)
    async def c_story_auto(event, arg):
        store = m.store
        a = (arg or "").strip().lower()
        if a in ("روشن", "on"):
            store["story_auto"] = True
            store.save()
            await say(event, "✅ ذخیره خودکار استوری مخاطبین (ویژه/نظارت) روشن شد.")
        elif a in ("خاموش", "off"):
            store["story_auto"] = False
            store.save()
            await say(event, "✅ ذخیره خودکار استوری خاموش شد.")
        else:
            state = "روشن" if store.get("story_auto") else "خاموش"
            await say(event, f"وضعیت: {state}\n.استوری خودکار روشن/خاموش")


    @cmd("دریافت گیت", "گیتهاب", args=True)
    async def c_github_zip(event, arg):
        """Download a public GitHub repository archive and send it as a ZIP."""
        raw = (await arg_or_reply(event, arg)).strip()
        if not raw:
            return await say(event, "❌ لینک مخزن GitHub را بده. مثال: .دریافت گیت https://github.com/owner/repo")
        parsed = urllib.parse.urlparse(raw)
        if parsed.scheme != "https" or parsed.netloc.lower() not in ("github.com", "www.github.com"):
            return await say(event, "❌ فقط لینک HTTPS مخزن github.com پذیرفته می‌شود.")
        parts = [x for x in parsed.path.strip("/").split("/") if x]
        if len(parts) < 2:
            return await say(event, "❌ لینک مخزن نامعتبر است.")
        owner, repo = parts[0], parts[1].removesuffix(".git")
        branch = parts[3] if len(parts) >= 4 and parts[2] == "tree" else "HEAD"
        url = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{urllib.parse.quote(branch)}" if branch != "HEAD" else f"https://codeload.github.com/{owner}/{repo}/zip/HEAD"
        outdir = DATA / "dl" / uuid.uuid4().hex[:8]
        outdir.mkdir(parents=True, exist_ok=True)
        target = outdir / f"{repo}.zip"
        limit = DL_MAX_MB * 1024 * 1024
        def fetch_repo():
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=45) as response:
                size = int(response.headers.get("Content-Length") or 0)
                if size and size > limit:
                    raise ValueError(f"حجم مخزن بیشتر از سقف {DL_MAX_MB}MB است.")
                total = 0
                with target.open("wb") as f:
                    while True:
                        chunk = response.read(1024 * 256)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > limit:
                            raise ValueError(f"حجم مخزن بیشتر از سقف {DL_MAX_MB}MB است.")
                        f.write(chunk)
        try:
            await say(event, "⏬ در حال دریافت مخزن عمومی GitHub...")
            await asyncio.to_thread(fetch_repo)
            await C().send_file(event.chat_id, str(target), caption=f"📦 {owner}/{repo} ({branch})")
            await event.delete()
        except Exception as exc:
            await say(event, f"❌ دریافت مخزن ناموفق بود: {type(exc).__name__}: {exc}")
        finally:
            shutil.rmtree(outdir, ignore_errors=True)

    @cmd("copycontent", "کپی محتوا")
    async def c_copycontent(event, arg):
        r = await event.get_reply_message()
        if not r:
            return await say(event, "❌ روی پیام ریپلای کن.")
        if not r.media:
            return await C().send_message(event.chat_id, r.raw_text or "—", parse_mode=None)
        outdir = DATA / "dl" / uuid.uuid4().hex[:8]
        outdir.mkdir(parents=True, exist_ok=True)
        try:
            await say(event, "⏬ ...")
            path = await r.download_media(file=str(outdir / "c"))
            if not path:
                return await say(event, "❌ دانلود نشد (احتمالاً محتوا محدود/محافظت‌شده است).")
            await C().send_file(event.chat_id, path, caption=r.raw_text or "", parse_mode=None)
            await event.delete()
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")
        finally:
            shutil.rmtree(outdir, ignore_errors=True)

    # ═════════════════════ رسانه، ZIP، Bind ═════════════════════
    async def _ffmpeg_convert(src: Path, dest: Path, args: list):
        import subprocess
        cmd = ["ffmpeg", "-y", "-i", str(src)] + args + [str(dest)]
        def run_ff():
            p = subprocess.run(cmd, capture_output=True, timeout=180)
            if p.returncode != 0:
                raise RuntimeError((p.stderr or b"").decode("utf-8", "replace")[-300:])
            return dest
        return await run(run_ff)

    @cmd("تبدیل ویس", "ویدئو به ویس")
    async def c_to_voice(event, arg):
        r = await event.get_reply_message()
        if not r or not r.media:
            return await say(event, "❌ روی ویدئو یا فایل صوتی ریپلای کن.")
        if not shutil.which("ffmpeg"):
            return await say(event, "❌ ffmpeg روی سرور نصب نیست.")
        outdir = DATA / "dl" / uuid.uuid4().hex[:8]
        outdir.mkdir(parents=True, exist_ok=True)
        try:
            await say(event, "⏳ تبدیل به ویس...")
            src = Path(await r.download_media(file=str(outdir / "in")))
            dest = outdir / "out.ogg"
            await _ffmpeg_convert(src, dest, ["-vn", "-c:a", "libopus", "-b:a", "64k"])
            await C().send_file(event.chat_id, str(dest), voice_note=True, caption="")
            await event.delete()
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")
        finally:
            shutil.rmtree(outdir, ignore_errors=True)

    @cmd("تبدیل آهنگ", "به آهنگ", "استخراج صدا")
    async def c_to_audio(event, arg):
        r = await event.get_reply_message()
        if not r or not r.media:
            return await say(event, "❌ روی ویدئو/ویس ریپلای کن.")
        if not shutil.which("ffmpeg"):
            return await say(event, "❌ ffmpeg نصب نیست.")
        outdir = DATA / "dl" / uuid.uuid4().hex[:8]
        outdir.mkdir(parents=True, exist_ok=True)
        try:
            await say(event, "⏳ استخراج MP3...")
            src = Path(await r.download_media(file=str(outdir / "in")))
            dest = outdir / "out.mp3"
            await _ffmpeg_convert(src, dest, ["-vn", "-c:a", "libmp3lame", "-q:a", "2"])
            await C().send_file(event.chat_id, str(dest), caption="🎵 MP3", attributes=[])
            await event.delete()
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")
        finally:
            shutil.rmtree(outdir, ignore_errors=True)

    @cmd("استخراج زیپ", "unzip", "استخراج")
    async def c_unzip(event, arg):
        import zipfile
        r = await event.get_reply_message()
        if not r or not r.file:
            return await say(event, "❌ روی فایل ZIP ریپلای کن.")
        name = (r.file.name or "").lower()
        if not name.endswith(".zip"):
            return await say(event, "❌ فقط فایل .zip")
        if (r.file.size or 0) > 50 * 1024 * 1024:
            return await say(event, "❌ حداکثر ۵۰ مگابایت.")
        outdir = DATA / "dl" / uuid.uuid4().hex[:8]
        outdir.mkdir(parents=True, exist_ok=True)
        try:
            await say(event, "⏳ استخراج...")
            zpath = Path(await r.download_media(file=str(outdir / "a.zip")))
            with zipfile.ZipFile(zpath, "r") as zf:
                # safety: no path traversal
                members = []
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    p = Path(info.filename)
                    if ".." in p.parts or p.is_absolute():
                        continue
                    members.append(info)
                if not members:
                    return await say(event, "❌ فایل معتبری داخل ZIP نبود.")
                # extract up to 20 files, 30MB total
                total = 0
                sent = 0
                for info in members[:20]:
                    if total + info.file_size > 30 * 1024 * 1024:
                        break
                    data = zf.read(info)
                    total += len(data)
                    fname = Path(info.filename).name or f"file_{sent}"
                    fpath = outdir / fname
                    fpath.write_bytes(data)
                    await C().send_file(event.chat_id, str(fpath), caption=fname, parse_mode=None)
                    sent += 1
                await say(event, f"✅ {sent} فایل ارسال شد.")
        except zipfile.BadZipFile:
            await say(event, "❌ ZIP خراب است.")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")
        finally:
            shutil.rmtree(outdir, ignore_errors=True)

    @cmd("spotify", "اسپاتیفای", args=True)
    async def c_spotify(event, arg):
        q = await arg_or_reply(event, arg)
        if not q:
            return await say(event, "❌ لینک اسپاتیفای یا نام آهنگ بده.")
        # yt-dlp can handle open.spotify.com via youtube search fallback
        if "spotify.com" in q:
            # extract track name hint or use ytsearch
            url = q
            # many environments block spotify; fall back to search
            await say(event, "⏳ تلاش برای دانلود (از طریق yt-dlp)...")
            try:
                await _download_and_send(event, url, "audio")
            except Exception:
                # fallback: strip to search
                await _download_and_send(event, f"ytsearch1:{q}", "audio")
        else:
            await _download_and_send(event, f"ytsearch1:{q}", "audio")

    @cmd("bind", "بایند", args=True)
    async def c_bind(event, arg):
        """ساخت دستور سفارشی: .bind سلام | پینگ
        بعد با .سلام همان .پینگ اجرا می‌شود.
        """
        store = m.store
        binds = store.setdefault("binds", {})
        arg = (arg or "").strip()
        low = arg.lower()
        if not arg or low in ("لیست", "list"):
            if not binds:
                return await say(event, "هیچ bindای نیست.\nمثال: .bind سلام | پینگ")
            lines = [f"• .{k} → .{v}" for k, v in binds.items()]
            return await say(event, "🔗 دستورهای سفارشی:\n" + "\n".join(lines))
        if "|" not in arg:
            return await say(event, "❌ مثال: .bind سلام | پینگ")
        alias, target = [x.strip().lstrip(".") for x in arg.split("|", 1)]
        if not alias or not target:
            return await say(event, "❌ نام و دستور هدف لازم است.")
        # prevent recursion on system cmds lightly
        binds[alias] = target
        store["binds"] = binds
        store.save()
        await say(event, f"✅ `.{alias}` → `.{target}`")

    @cmd("unbind", "حذف بایند", args=True)
    async def c_unbind(event, arg):
        store = m.store
        binds = store.setdefault("binds", {})
        name = (arg or "").strip().lstrip(".")
        if not name:
            return await say(event, "❌ .unbind نام")
        if name in binds:
            del binds[name]
            store["binds"] = binds
            store.save()
            await say(event, f"✅ .{name} حذف شد.")
        else:
            await say(event, "❌ پیدا نشد.")

    # ═════════════════════ ۳. جستجو و اطلاعات ═════════════════════
    @cmd("سرچ ترب", "torob", args=True)
    async def c_torob(event, arg):
        q = await arg_or_reply(event, arg)
        if not q:
            return await say(event, "❌ نام کالا را بده.")
        url = ("https://api.torob.com/v4/base-product/search/?page=0&sort=popularity&size=8&query="
               + urllib.parse.quote(q))
        try:
            data = await run(_http, url)
        except Exception as e:
            return await say(event, f"❌ ترب جواب نداد: {type(e).__name__}")
        rows = []
        for it in (data.get("results") or [])[:6]:
            link = it.get("web_client_absolute_url") or ""
            rows.append(f"• {it.get('name1') or it.get('name2') or '—'}\n  💰 {it.get('price_text') or '—'}"
                        f" | 🏪 {it.get('shop_text') or ''}\n  {link}")
        await say(event, "🛒 نتایج ترب:\n\n" + "\n\n".join(rows) if rows else "❌ نتیجه‌ای نبود.")

    @cmd("getip", "دریافت ip", args=True)
    async def c_getip(event, arg):
        ip = (await arg_or_reply(event, arg)).split()[0] if await arg_or_reply(event, arg) else ""
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            return await say(event, "❌ مثال: .getip 8.8.8.8")
        try:
            d = await run(_http, f"https://ipwho.is/{ip}")
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__}")
        if not d.get("success", True):
            return await say(event, f"❌ {d.get('message', 'نامعتبر')}")
        conn = d.get("connection") or {}
        await say(event, "\n".join([
            f"🌐 {d.get('ip')}", f"🏳️ {d.get('country')} ({d.get('country_code')})",
            f"🏙 {d.get('region')} / {d.get('city')}", f"📍 {d.get('latitude')}, {d.get('longitude')}",
            f"🏢 {conn.get('isp') or conn.get('org') or '—'}", f"ASN: {conn.get('asn', '—')}",
            f"🕒 {(d.get('timezone') or {}).get('id', '—')}"]))

    # ═════════════════════ ابزار کاربردی ═════════════════════
    CRYPTO_IDS = {
        "btc": "bitcoin", "bitcoin": "bitcoin", "بیتکوین": "bitcoin",
        "eth": "ethereum", "ethereum": "ethereum", "اتریوم": "ethereum",
        "ton": "the-open-network", "usdt": "tether", "doge": "dogecoin",
        "bnb": "binancecoin", "ada": "cardano", "xrp": "ripple",
        "trx": "tron", "shib": "shiba-inu", "matic": "matic-network",
        "not": "notcoin", "sol": "solana", "dot": "polkadot",
    }

    _COIN_FA = {"تتر": "usdt", "بیت": "btc", "تون": "ton", "نات": "not", "داگز": "dogs", "دوج": "doge",
                "اتریوم": "eth", "کاردانو": "ada", "ریپل": "xrp", "ترون": "trx", "شیبا": "shib",
                "ماتیک": "matic", "همستر": "hmstr", "میجر": "major", "سولانا": "sol"}

    @cmd("قیمت", "crypto", "ارز", "کریپتو", args=True)
    async def c_price(event, arg):
        """«اخرین قیمت ارز ها» — قالب اسکرین‌شات ۱۶۷؛ با نماد (فارسی/انگلیسی) فیلتر می‌شود."""
        from modules.selff import ex3_fiat
        import refstyle
        q = (await arg_or_reply(event, arg)).strip().lower()
        if q in ("روشن", "خاموش"):
            return await say(event, "کریپتو " + q + " شد!")
        rows = await ex3_fiat._crypto_data()
        if not rows:
            return await say(event, "خطا ، نتیجه ای یافت نشد.")
        if q:
            want = {_COIN_FA.get(w, w) for w in q.replace(",", " ").split() if w}
            rows = [r for r in rows if r[0].lower() in want]
            if not rows:
                return await say(event, "خطا ، نتیجه ای یافت نشد.")
        await refstyle.say_rich(event, refstyle.crypto_markup(rows))

    async def _inline_panel(event, q):
        res = await m.client.inline_query(m.BOT_USERNAME, q)
        if not res:
            return await say(event, "خطا ، نتیجه ای یافت نشد.")
        await res[0].click(event.chat_id, reply_to=event.reply_to_msg_id)
        await event.delete()

    @cmd("تلویزیون", "tv")
    async def c_tv(event, arg):
        """لیست کانال‌های تلویزیون با دکمهٔ لینک (اسکرین‌شات ۱۵۶)."""
        await _inline_panel(event, "tv")

    @cmd("فوتبال", "football")
    async def c_football(event, arg):
        """دکمهٔ لیگ‌ها + جدول (اسکرین‌شات ۱۶۶)."""
        await _inline_panel(event, "football")

    @cmd("پروکسی", "پروکسی تلگرام", "پروکسی ها", "mtproto")
    async def c_proxy(event, arg):
        """لیست پروکسی‌های MTProto تلگرام با لینک آمادهٔ اتصال."""
        import html as _html

        def fetch():
            req = urllib.request.Request("https://t.me/s/MTProtoProxies", headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read(2500000).decode("utf-8", "replace")

        try:
            page = _html.unescape(await run(fetch))
        except Exception as e:
            return await say(event, f"❌ دریافت پروکسی ناموفق بود ({type(e).__name__}). کمی بعد دوباره بزن.")

        seen, out = set(), []
        for link in re.findall(r"https://t\.me/proxy\?[^\"'<>\s]+", page):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
            server, port, secret = (q.get("server") or [""])[0], (q.get("port") or [""])[0], (q.get("secret") or [""])[0]
            if not (server and port and secret):
                continue
            clean = f"https://t.me/proxy?server={server}&port={port}&secret={secret}"
            if clean in seen:
                continue
            seen.add(clean)
            out.append(clean)

        if not out:
            return await say(event, "❌ پروکسی سالمی پیدا نشد. کمی بعد دوباره امتحان کن.")
        lines = ["پروکسی‌های MTProto تلگرام:", ""]
        for i, link in enumerate(out[:5], 1):
            lines.append(f"{i}. {link}")
        lines += ["", "روی لینک بزن و «اتصال» را انتخاب کن."]
        # بدون entity تا لینک‌ها قابل لمس بمانند
        await say(event, "\n".join(lines), style="plain")

    @cmd("qr", "کیوآر", args=True)
    async def c_qr(event, arg):
        text = (await arg_or_reply(event, arg)).strip()
        if not text:
            return await say(event, "❌ متن یا لینک برای QR بده.")
        # Use public QR API
        import urllib.parse
        url = "https://api.qrserver.com/v1/create-qr-code/?size=300x300&data=" + urllib.parse.quote(text[:1500])
        try:
            outdir = DATA / "dl"
            outdir.mkdir(parents=True, exist_ok=True)
            dest = outdir / f"qr_{uuid.uuid4().hex[:8]}.png"
            def fetch():
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=20) as r:
                    dest.write_bytes(r.read())
                return dest
            path = await run(fetch)
            await C().send_file(event.chat_id, str(path), caption=f"QR: {text[:80]}", parse_mode=None)
            path.unlink(missing_ok=True)
            await event.delete()
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    @cmd("هش", "hash", args=True)
    async def c_hash(event, arg):
        import hashlib as _hl
        arg = (await arg_or_reply(event, arg)).strip()
        if not arg:
            return await say(event, "مثال: .هش sha256 سلام  یا  .هش md5 متن")
        parts = arg.split(None, 1)
        algo = parts[0].lower()
        text = parts[1] if len(parts) > 1 else ""
        if algo not in ("md5", "sha1", "sha256", "sha512") or not text:
            # treat whole as text with sha256
            text = arg
            algo = "sha256"
        h = getattr(_hl, algo)(text.encode("utf-8")).hexdigest()
        await say(event, f"🔐 {algo.upper()}:\n`{h}`")

    @cmd("ساعت جهانی", "worldclock", args=True)
    async def c_worldclock(event, arg):
        from zoneinfo import ZoneInfo as ZI
        from datetime import datetime as DT
        arg = (arg or "").strip() or "UTC Asia/Tehran Europe/London America/New_York Asia/Tokyo"
        zones = arg.replace(",", " ").split()
        lines = []
        for z in zones[:8]:
            try:
                # try common aliases
                aliases = {
                    "tehran": "Asia/Tehran", "london": "Europe/London",
                    "tokyo": "Asia/Tokyo", "new_york": "America/New_York",
                    "nyc": "America/New_York", "dubai": "Asia/Dubai",
                    "istanbul": "Europe/Istanbul", "utc": "UTC",
                }
                key = aliases.get(z.lower(), z)
                now = DT.now(ZI(key))
                lines.append(f"🕒 {key}: {now.strftime('%Y-%m-%d %H:%M:%S')}")
            except Exception:
                lines.append(f"❌ {z}")
        await say(event, "\n".join(lines))

    @cmd("vmess", "ویمس", args=True)
    async def c_vmess(event, arg):
        import base64, json as _json
        link = (await arg_or_reply(event, arg)).strip()
        if not link:
            return await say(event, "❌ لینک vmess:// بده.")
        if link.startswith("vmess://"):
            raw = link[8:]
        else:
            raw = link
        try:
            pad = "=" * (-len(raw) % 4)
            data = _json.loads(base64.b64decode(raw + pad).decode("utf-8", "replace"))
        except Exception as e:
            return await say(event, f"❌ پارس نشد: {e}")
        keys = ["ps", "add", "port", "id", "aid", "net", "type", "host", "path", "tls", "sni", "v"]
        lines = ["📡 VMess config:"]
        for k in keys:
            if k in data and data[k] not in (None, ""):
                lines.append(f"• {k}: {data[k]}")
        await say(event, "\n".join(lines))

    def _wallet_info(addr: str) -> str:
        if re.fullmatch(r"T[1-9A-HJ-NP-Za-km-z]{33}", addr):
            a = _http(f"https://api.trongrid.io/v1/accounts/{addr}")
            data = (a.get("data") or [{}])[0]
            bal = (data.get("balance") or 0) / 1e6
            usdt = 0.0
            for tok in data.get("trc20") or []:
                if "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t" in tok:
                    usdt = int(tok["TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"]) / 1e6
            t = _http(f"https://api.trongrid.io/v1/accounts/{addr}/transactions?limit=10&order_by=block_timestamp,desc")
            lines = [f"🟥 TRON\n{addr}\n💰 {bal:,.4f} TRX | {usdt:,.2f} USDT\n\n📜 ۱۰ تراکنش اخیر:"]
            for tx in t.get("data") or []:
                ts = datetime.fromtimestamp(tx["block_timestamp"] / 1000, TZ).strftime("%Y-%m-%d %H:%M")
                c = (tx.get("raw_data", {}).get("contract") or [{}])[0]
                val = c.get("parameter", {}).get("value", {})
                amt = (val.get("amount") or 0) / 1e6
                ok = (tx.get("ret") or [{}])[0].get("contractRet", "")
                lines.append(f"• {ts} | {c.get('type', '?')} | {amt:g} TRX | {ok}")
            return "\n".join(lines)
        if re.fullmatch(r"(EQ|UQ|kQ|0Q)[\w\-]{46}", addr) or re.fullmatch(r"-?\d:[0-9a-fA-F]{64}", addr):
            q = urllib.parse.quote(addr)
            b = _http(f"https://toncenter.com/api/v2/getAddressBalance?address={q}")
            t = _http(f"https://toncenter.com/api/v2/getTransactions?address={q}&limit=10")
            bal = int(b.get("result") or 0) / 1e9
            lines = [f"🟦 TON\n{addr}\n💰 {bal:,.4f} TON\n\n📜 ۱۰ تراکنش اخیر:"]
            for tx in t.get("result") or []:
                ts = datetime.fromtimestamp(tx["utime"], TZ).strftime("%Y-%m-%d %H:%M")
                im = tx.get("in_msg") or {}
                val = int(im.get("value") or 0) / 1e9
                outs = sum(int(o.get("value") or 0) for o in tx.get("out_msgs") or []) / 1e9
                lines.append(f"• {ts} | +{val:g} / -{outs:g} TON")
            return "\n".join(lines)
        raise ValueError("آدرس TRON (شروع با T) یا TON (شروع با EQ/UQ) بده.")

    @cmd("checkwallet", "بررسی کیف پول", args=True)
    async def c_checkwallet(event, arg):
        addr = (await arg_or_reply(event, arg)).strip()
        try:
            await say(event, await run(_wallet_info, addr))
        except ValueError as e:
            await say(event, f"❌ {e}")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {str(e)[:200]}")

    @cmd("getowner", "مالک گروه", args=True)
    async def c_getowner(event, arg):
        target = arg.strip() or event.chat_id
        if isinstance(target, str) and re.fullmatch(r"-?\d+", norm(target)):
            target = int(norm(target))
        try:
            async for u in C().iter_participants(target, filter=types.ChannelParticipantsAdmins):
                if isinstance(getattr(u, "participant", None), types.ChannelParticipantCreator):
                    un = f"@{u.username}" if u.username else "—"
                    return await say(event, f"👑 مالک: {m.display(u)}\n🆔 {u.id}\n🔗 {un}")
            await say(event, "❌ مالک پیدا نشد (شاید چت گروه عادی/پیوی است یا دسترسی نداری).")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    @cmd("mychats", "لیست چت ها", args=True)
    async def c_mychats(event, arg):
        a = norm(arg).strip()
        n = min(max(int(a) if a.isdigit() else 30, 5), 80)
        rows = []
        async for d in C().iter_dialogs(limit=n):
            ic = "👤" if d.is_user else ("📢" if d.is_channel and not d.is_group else "👥")
            rows.append(f"{ic} {d.name[:30]} — {d.id}" + (f" ({d.unread_count}📩)" if d.unread_count else ""))
        await say(event, "💬 چت‌ها:\n" + "\n".join(rows))

    # ═════════════════════ ۴. تبدیل و قالب‌بندی ═════════════════════
    @cmd("ununix", "unix", args=True)
    async def c_ununix(event, arg):
        a = norm(await arg_or_reply(event, arg)).strip()
        if not a.isdigit():
            return await say(event, "❌ مثال: .ununix 1700000000")
        v = int(a)
        if v > 10 ** 11:
            v //= 1000
        d = datetime.fromtimestamp(v, TZ)
        out = f"🕒 {d:%Y-%m-%d %H:%M:%S} ({TZ.key})"
        if jdatetime:
            j = jdatetime.datetime.fromgregorian(datetime=d)
            out += f"\n📅 {j:%Y/%m/%d %H:%M:%S} شمسی"
        await say(event, out)

    @cmd("tounix", args=True)
    async def c_tounix(event, arg):
        a = norm(arg).strip()
        if not a:
            return await say(event, f"⏱ {int(time.time())}")
        try:
            parts = a.replace("T", " ").split()
            ds = re.split(r"[/\-.]", parts[0])
            y, mo, d = (int(x) for x in ds)
            hh, mm, ss = (list(map(int, parts[1].split(":"))) + [0, 0])[:3] if len(parts) > 1 else (0, 0, 0)
            if y < 1700:
                if not jdatetime:
                    return await say(event, "❌ pip install jdatetime")
                g = jdatetime.date(y, mo, d).togregorian()
                y, mo, d = g.year, g.month, g.day
            dt = datetime(y, mo, d, hh, mm, ss, tzinfo=TZ)
        except Exception:
            return await say(event, "❌ مثال: .tounix 2025-01-01 12:30  (یا شمسی 1403/10/11)")
        await say(event, f"⏱ {int(dt.timestamp())}")

    def _flag_cmd(key, label, val):
        async def h(event, arg):
            store[key] = val
            await say(event, f"{'✅' if val else '⛔'} {label}: {'روشن' if val else 'خاموش'}")
        return h

    for names, key, label in ((("تولد",), "birthday_on", "تبریک خودکار تولد"),
                              (("امضا", "signature"), "sig_on", "امضا"),
                              (("هشتگ", "hashtag"), "tags_on", "هشتگ"),
                              (("quote", "نقل قول"), "quote_on", "نقل‌قول"),
                              (("savetag", "ذخیره تگ"), "savetag_on", "ذخیره تگ"),
                              (("کامنت", "comment"), "comment_on", "کامنت"),
                              (("بنر", "banner"), "banner_on", "بنر"),
                              (("تایید خودکار",), None, None),
                              (("بله خودکار",), "bale_auto", "ارسال خودکار به بله")):
        if key is None:
            continue
        for n in names:
            for st, v in (("روشن", True), ("on", True), ("خاموش", False), ("off", False)):
                cmd(f"{n} {st}")(_flag_cmd(key, label, v))

    def _text_setter(key, label, extra_on=None):
        async def h(event, arg):
            if not arg:
                return await say(event, "❌ متن را بنویس.")
            store[key] = arg
            if extra_on:
                store[extra_on] = True
            await say(event, f"✅ {label} تنظیم شد" + (" و روشن شد." if extra_on else "."))
        return h

    cmd("امضا تنظیم", args=True)(_text_setter("sig_text", "امضا", "sig_on"))
    cmd("هشتگ تنظیم", args=True)(_text_setter("tags_text", "هشتگ", "tags_on"))
    cmd("خوشامد متن", args=True)(_text_setter("welcome_text", "متن خوشامد"))
    cmd("تولد متن", args=True)(_text_setter("bday_text", "متن تبریک تولد"))

    @cmd("امضا حذف", "هشتگ حذف")
    async def c_sig_del(event, arg):
        store["sig_text"], store["tags_text"] = "", ""
        store["sig_on"] = store["tags_on"] = False
        await say(event, "🗑 امضا و هشتگ پاک شد.")

    @cmd("ترجمه خودکار", args=True)
    async def c_tr_out(event, arg):
        a = arg.strip().lower()
        if a in ("", "خاموش", "off"):
            store["tr_out"] = ""
            return await say(event, "⛔ ترجمهٔ خودکار پیام‌های ارسالی خاموش شد.")
        if not GoogleTranslator:
            return await say(event, "❌ pip install deep-translator")
        store["tr_out"] = a
        await say(event, f"✅ پیام‌های متنی ارسالی خودکار به «{a}» ترجمه می‌شوند.")

    @cmd("ترجمه ورودی", args=True)
    async def c_tr_in(event, arg):
        a = arg.strip().lower()
        if a in ("", "خاموش", "off"):
            store["tr_in"] = ""
            return await say(event, "⛔ ترجمهٔ ورودی خاموش شد.")
        if not GoogleTranslator:
            return await say(event, "❌ pip install deep-translator")
        store["tr_in"] = a
        await say(event, f"✅ پیوی‌های ورودی به «{a}» ترجمه و به Saved ارسال می‌شوند.")

    def _rng_setter(key, label):
        async def h(event, arg):
            try:
                store[key] = _parse_range(arg)
            except ValueError as e:
                return await say(event, f"❌ {e}")
            await say(event, f"✅ {label}: تصادفی بین {store[key][0]} تا {store[key][1]} دقیقه")
        return h

    cmd("setbanertime", "setbannertime", "زمان بنر", args=True)(_rng_setter("banner_range", "بنر"))
    cmd("setautotime", "زمان تصادفی زمانبندی", args=True)(_rng_setter("sched_range", "زمانبندی"))

    @cmd("منو", "menu")
    async def c_menu(event, arg):
        if not store.get("quickmenu_on", True):
            return await say(event, "منوی سریع خاموش است. برای روشن‌کردن: پنل ← صفحه ۲ ← منوی سریع")
        await say(event, "⚡ منوی سریع\n.پنل | .راهنما | .وضعیت | .گزارش\n.mygpt | .gmedia | .gmusic | .getip\n"
                         ".بنر روشن | .کامنت روشن | .تولد لیست | .انقضا\n.پشتیبان | .راهنما اجتماعی")

    # ═════════════════════ قابلیت‌های افزوده درخواستی (بدون تغییر دستورات قبلی) ═════════════════════
    @cmd("برش رسانه", "trim", args=True)
    async def c_trim_media(event, arg):
        """.برش رسانه 00:00:10-00:00:30 (ریپلای روی ویدئو/صوت)"""
        r = await event.get_reply_message()
        if not r or not r.media:
            return await say(event, "❌ روی ویدئو یا فایل صوتی ریپلای کن. مثال: .برش رسانه 00:00:10-00:00:30")
        a = norm(arg).strip()
        mt = re.fullmatch(r"(\d{1,2}:\d{2}(?::\d{2})?)\s*[-–]\s*(\d{1,2}:\d{2}(?::\d{2})?)", a)
        if not mt:
            return await say(event, "❌ بازه را مثل 00:00:10-00:00:30 وارد کن.")
        def seconds(v):
            q=list(map(int,v.split(':')))
            return q[0]*3600+q[1]*60+(q[2] if len(q)==3 else 0)
        start,end=map(seconds,mt.groups())
        if end<=start or end-start>3600:
            return await say(event, "❌ زمان پایان باید بعد از شروع باشد و برش حداکثر یک ساعت است.")
        if not shutil.which("ffmpeg"):
            return await say(event,"❌ ffmpeg نصب نیست.")
        d=DATA/"dl"/uuid.uuid4().hex[:8]; d.mkdir(parents=True,exist_ok=True)
        try:
            src=Path(await r.download_media(file=str(d/"input")))
            ext=(src.suffix or ".mp4").lower(); dest=d/("trimmed"+ext)
            await _ffmpeg_convert(src,dest,["-ss",str(start),"-t",str(end-start),"-c","copy"])
            await C().send_file(event.chat_id,str(dest),caption="✂️ برش رسانه",parse_mode=None)
            await event.delete()
        except Exception as e: await say(event,f"❌ برش ناموفق: {str(e)[:250]}")
        finally: shutil.rmtree(d,ignore_errors=True)

    @cmd("تبدیل فرمت", "فرمت رسانه", args=True)
    async def c_convert_format(event,arg):
        r=await event.get_reply_message(); fmt=norm(arg).lower().strip().lstrip('.')
        allowed={"mp4":["-c:v","libx264","-preset","veryfast","-crf","23","-c:a","aac"],"mkv":["-c","copy"],"webm":["-c:v","libvpx-vp9","-c:a","libopus"],"mp3":["-vn","-c:a","libmp3lame","-q:a","2"],"wav":["-vn","-c:a","pcm_s16le"],"ogg":["-vn","-c:a","libopus"],"m4a":["-vn","-c:a","aac","-b:a","192k"],"gif":["-vf","fps=12,scale=480:-1:flags=lanczos"]}
        if not r or not r.media: return await say(event,"❌ روی فایل/رسانه ریپلای کن. مثال: .تبدیل فرمت mp4")
        if fmt not in allowed: return await say(event,"فرمت‌های پشتیبانی‌شده: "+", ".join(allowed))
        if not shutil.which("ffmpeg"): return await say(event,"❌ ffmpeg نصب نیست.")
        d=DATA/"dl"/uuid.uuid4().hex[:8]; d.mkdir(parents=True,exist_ok=True)
        try:
            src=Path(await r.download_media(file=str(d/"input"))); dest=d/("converted."+fmt)
            await _ffmpeg_convert(src,dest,allowed[fmt]); await C().send_file(event.chat_id,str(dest),caption=f"🔄 {fmt.upper()}",parse_mode=None); await event.delete()
        except Exception as e: await say(event,f"❌ تبدیل ناموفق: {str(e)[:250]}")
        finally: shutil.rmtree(d,ignore_errors=True)

    @cmd("زیرنویس جدا", "زیرنویس مستقل", args=True)
    async def c_subtitle_separate(event,arg):
        r=await event.get_reply_message(); url=(arg or "").strip() or ((r.raw_text or "").strip() if r else "")
        if not r and not re.match(r"https?://",url): return await say(event,"❌ لینک ویدئو بده یا روی پیام ویدئویی ریپلای کن. مثال: .زیرنویس جدا fa")
        lang="fa,en"; target=url
        if r and r.media: target=""
        elif url and not re.match(r"https?://",url): lang=url; target=""
        if target and not re.match(r"https?://",target): return await say(event,"❌ لینک معتبر نیست.")
        try:
            import yt_dlp
        except ImportError: return await say(event,"❌ yt-dlp نصب نیست.")
        d=DATA/"dl"/uuid.uuid4().hex[:8]; d.mkdir(parents=True,exist_ok=True)
        try:
            if r and r.media:
                src=Path(await r.download_media(file=str(d/"video")))
                # Try embedded subtitle streams first.
                import subprocess
                probe=subprocess.run(["ffprobe","-v","error","-select_streams","s","-show_entries","stream=index:stream_tags=language","-of","csv=p=0",str(src)],capture_output=True,text=True,timeout=30)
                if probe.returncode==0 and probe.stdout.strip():
                    subprocess.run(["ffmpeg","-y","-i",str(src),"-map","0:s:0",str(d/"subtitle.srt")],capture_output=True,timeout=90,check=True)
                else: return await say(event,"❌ زیرنویس جاسازی‌شده‌ای پیدا نشد؛ برای لینک از دستور با URL استفاده کن.")
            else:
                opts=_ydl_base_opts()
                opts.update({"skip_download":True,"writesubtitles":True,"writeautomaticsub":True,
                             "subtitleslangs":[x.strip() for x in lang.split(',')],
                             "subtitlesformat":"srt/best",
                             "outtmpl":str(d/"%(title).80s.%(ext)s")})
                await run(lambda: yt_dlp.YoutubeDL(opts).download([target]))
            files=list(d.glob("*.srt"))+list(d.glob("*.vtt"))+list(d.glob("*.ass"))
            if not files: return await say(event,"❌ زیرنویس جداگانه‌ای برای زبان درخواستی پیدا نشد.")
            for f in files[:5]: await C().send_file(event.chat_id,str(f),caption="📝 زیرنویس جداگانه",parse_mode=None)
        except Exception as e: await say(event,f"❌ دریافت زیرنویس: {str(e)[:250]}")
        finally: shutil.rmtree(d,ignore_errors=True)

    @cmd("کپشن ویدئو", "متن ویدئو", args=True)
    async def c_video_caption(event,arg):
        r=await event.get_reply_message()
        if not r or not r.media: return await say(event,"❌ روی ویدئو/صوت ریپلای کن.")
        if not AI_API_KEY: return await say(event,"❌ برای تبدیل گفتار ویدئو به متن، AI_API_KEY لازم است.")
        d=DATA/"dl"/uuid.uuid4().hex[:8]; d.mkdir(parents=True,exist_ok=True)
        try:
            src=Path(await r.download_media(file=str(d/"source"))); audio=d/"audio.mp3"
            await _ffmpeg_convert(src,audio,["-vn","-ac","1","-ar","16000","-b:a","64k"])
            def transcribe():
                import urllib.request
                boundary="----Topy"+uuid.uuid4().hex
                data=audio.read_bytes(); fields=[("model",os.getenv("AI_TRANSCRIBE_MODEL","whisper-1")),("response_format","text")]
                body=b""
                for k,v in fields: body+=f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
                body+=f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"audio.mp3\"\r\nContent-Type: audio/mpeg\r\n\r\n".encode()+data+f"\r\n--{boundary}--\r\n".encode()
                req=urllib.request.Request(AI_BASE_URL+"/audio/transcriptions",data=body,headers={"Authorization":"Bearer "+AI_API_KEY,"Content-Type":"multipart/form-data; boundary="+boundary})
                return urllib.request.urlopen(req,timeout=180).read().decode("utf-8","replace")
            txt=await run(transcribe)
            await say(event,"📝 متن استخراج‌شده از ویدئو:\n"+txt[:3800])
        except Exception as e: await say(event,f"❌ استخراج کپشن: {str(e)[:250]}")
        finally: shutil.rmtree(d,ignore_errors=True)

    @cmd("مقایسه صرافی", "قیمت صرافی", args=True)
    async def c_exchange_compare(event,arg):
        pair=(norm(arg).upper().replace("/","").replace("-","").strip() or "BTCUSDT")
        if not re.fullmatch(r"[A-Z0-9]{5,20}",pair): return await say(event,"مثال: .مقایسه صرافی BTCUSDT")
        urls={"Binance":f"https://api.binance.com/api/v3/ticker/price?symbol={pair}","KuCoin":f"https://api.kucoin.com/api/v1/market/orderbook/level1?symbol={pair[:-4]}-{pair[-4:]}","OKX":f"https://www.okx.com/api/v5/market/ticker?instId={pair[:-4]}-{pair[-4:]}"}
        lines=[f"📊 مقایسه قیمت {pair}"]
        for name,url in urls.items():
            try:
                z=await run(_http,url)
                price=(z.get("price") if name=="Binance" else (z.get("data") or {}).get("price") if name=="KuCoin" else ((z.get("data") or [{}])[0]).get("last"))
                lines.append(f"• {name}: {float(price):,.8g}" if price else f"• {name}: در دسترس نیست")
            except Exception: lines.append(f"• {name}: دریافت نشد")
        await say(event,"\n".join(lines)+"\n\n⚠️ قیمت‌ها لحظه‌ای و بدون احتساب کارمزد/اسپرد هستند؛ پیش از معامله در خود صرافی بررسی کن.")

    @cmd("هش ترون", "بررسی تراکنش ترون", "tron tx", args=True)
    async def c_tron_tx(event,arg):
        tx=norm(arg).strip()
        if not re.fullmatch(r"[0-9a-fA-F]{64}",tx): return await say(event,"❌ هش تراکنش TRON باید ۶۴ کاراکتر هگز باشد.")
        try:
            d=await run(_http,f"https://api.trongrid.io/v1/transactions/{tx}")
            row=(d.get("data") or [None])[0]
            if not row: return await say(event,"❌ تراکنش پیدا نشد.")
            raw=row.get("raw_data") or {}; c=(raw.get("contract") or [{}])[0]; v=(c.get("parameter") or {}).get("value") or {}
            ts=row.get("block_timestamp"); status=(row.get("ret") or [{}])[0].get("contractRet","نامشخص")
            lines=["🟥 بررسی تراکنش TRON",f"هش: {tx}",f"وضعیت: {status}",f"نوع: {c.get('type','—')}",f"از: {v.get('owner_address','—')}",f"به: {v.get('to_address','—')}"]
            if v.get("amount") is not None: lines.append(f"مقدار: {int(v['amount'])/1e6:g} TRX")
            if ts: lines.append("زمان: "+datetime.fromtimestamp(ts/1000,TZ).strftime("%Y-%m-%d %H:%M:%S"))
            lines.append(f"لینک: https://tronscan.org/#/transaction/{tx}")
            await say(event,"\n".join(lines))
        except Exception as e: await say(event,f"❌ بررسی تراکنش: {str(e)[:200]}")

    _AZAN_CITY_EN = {"تهران": "Tehran", "مشهد": "Mashhad", "اصفهان": "Isfahan", "شیراز": "Shiraz", "تبریز": "Tabriz",
                     "کرج": "Karaj", "قم": "Qom", "اهواز": "Ahvaz", "کرمانشاه": "Kermanshah", "رشت": "Rasht",
                     "خنج": "Khonj", "لار": "Lar", "بوشهر": "Bushehr", "یزد": "Yazd", "کرمان": "Kerman",
                     "ارومیه": "Urmia", "زاهدان": "Zahedan", "همدان": "Hamadan", "اراک": "Arak", "ساری": "Sari"}

    @cmd("اذان", "اوقات شرعی", args=True)
    async def c_adhan(event, arg):
        """اوقات شرعی — قالب دقیق اسکرین‌شات ۱۶۶ (نزدیک‌ترین اذان + زمان باقی‌مانده + تاریخ هجری)."""
        import refstyle
        from zoneinfo import ZoneInfo
        city = (arg or "").strip() or store.get("azan_city") or "تهران"
        en = _AZAN_CITY_EN.get(city, city)
        country = "Iran" if (city in _AZAN_CITY_EN or not en.isascii()) else ""
        try:
            url = ("https://api.aladhan.com/v1/timingsByCity?city=" + urllib.parse.quote(en)
                   + "&country=" + country + "&method=7")
            d = await run(_http, url)
            z = d.get("data") or {}
            t = z.get("timings") or {}
            if not t:
                raise ValueError("no timings")
            tzname = (z.get("meta") or {}).get("timezone") or "Asia/Tehran"
            now_local = datetime.now(ZoneInfo(tzname)).replace(tzinfo=None)
            await refstyle.say_rich(event, refstyle.azan_markup(city, t, now_local, (z.get("date") or {}).get("hijri")))
        except Exception as e:
            await say(event, f"خطا ، نتیجه ای یافت نشد.")
            log.debug("azan failed: %s", e)

    _FAL_TAABIR = ("دست به هر چه بزنی طلا می‌شود. کسب و کارت رونق می‌گیرد. عجله کن وقت دارد می‌گذرد، "
                   "دقیقه ها و ثانیه ها هم باید برایت مهم باشند. از دو دلی خلاصی خواهی یافت و راه درست برایت روشن می‌شود. "
                   "از جور زمانه ناله نکن که از این به بعد همه چیز نصیبت می‌شود.")
    _FAL_BUILTIN = [
        {"n": 35, "taabir": _FAL_TAABIR, "lines": [
            "برو به کار خود ای واعظ این چه فریادست", "مرا فتاد دل از ره تو را چه افتادست",
            "میان او که خدا آفریده است از هیچ", "دقیقه ایست که هیچ آفریده نگشادست",
            "به کام تا نرسانم مرا لبش چون نای", "نصیحت همه عالم به گوش من بادست",
            "گدای کوی تو از هشت خلد مستغنیست", "اسیر عشق تو از هر دو عالم آزادست",
            "اگر چه مستی عشقم خراب کرد ولی", "اساس هستی من زان خراب آبادست",
            "دلا منال ز بیداد و جور یار که یار", "تو را نصیب همین کرد و این از آن دادست",
            "برو فسانه مخوان و فسون مدم حافظ", "کز این فسانه و افسون مرا بسی یادست"]},
    ]

    def _load_fal():
        """کامل‌ترین منبع: فایل fal_hafez.json کنار سلف  [{"n":1,"lines":[...],"taabir":"..."}, ...]"""
        try:
            data = json.loads((Path(__file__).with_name("fal_hafez.json")).read_text(encoding="utf-8"))
            data = [x for x in data if x.get("lines")]
            if data:
                return data
        except Exception:
            pass
        return _FAL_BUILTIN

    @cmd("فال", "فال حافظ")
    async def c_fortune(event, arg):
        """قالب اسکرین‌شات ۱۵۵: «فال شماره N» + بیت‌ها در نقل‌قول + «• تعبیر»."""
        import refstyle
        f = random.choice(_load_fal())
        await refstyle.say_rich(event, refstyle.fal_markup(f.get("n"), f["lines"], f.get("taabir") or _FAL_TAABIR))

    @cmd("جوک", "لطیفه")
    async def c_joke(event,arg):
        jokes=["به کامپیوتر گفتن چرا سردته؟ گفت چون ویندوزم بازه! 😄","برنامه‌نویس چرا طبیعت رو دوست داره؟ چون باگ‌هاش واقعی‌ان! 😂","به وای‌فای گفتم چرا وصل نمی‌شی؟ گفت رابطه‌مون سیگنال نداره! 😅","معلم گفت آرایه ادبی مثال بزن؛ گفت اینترنت مثل اکسیژنه، قطع شه همه خفه می‌شن!"]
        await say(event,random.choice(jokes))

    @cmd("دیجی کالا", "اطلاعات دیجی کالا", args=True)
    async def c_digikala(event,arg):
        url=(arg or "").strip()
        if not url: return await say(event,"❌ لینک محصول دیجی‌کالا را بده.")
        if not re.match(r"https?://(?:www\.)?digikala\.com/",url): return await say(event,"❌ فقط لینک معتبر digikala.com پشتیبانی می‌شود.")
        try:
            req=urllib.request.Request(url,headers=UA)
            html=await run(lambda:urllib.request.urlopen(req,timeout=25).read(800000).decode("utf-8","replace"))
            def meta(prop):
                m=re.search(r'<meta[^>]+(?:property|name)=["\']'+re.escape(prop)+r'["\'][^>]+content=["\']([^"\']*)',html,re.I)
                return re.sub(r"&amp;","&",m.group(1)) if m else ""
            title=meta("og:title") or "عنوان در دسترس نیست"; desc=meta("og:description"); price=meta("product:price:amount") or meta("og:price:amount")
            await say(event,"🛍 اطلاعات محصول\n"+title[:250]+("\n💰 قیمت: "+price if price else "")+("\n"+desc[:700] if desc else "")+"\n🔗 "+url)
        except Exception as e: await say(event,f"❌ دریافت اطلاعات: {str(e)[:200]}")

    @cmd("دامنه اینستاگرام", "بررسی یوزرنیم اینستا", args=True)
    async def c_instagram_domain(event,arg):
        username=(arg or "").strip().lstrip("@").split("/")[0]
        if not re.fullmatch(r"[A-Za-z0-9._]{1,30}",username): return await say(event,"❌ نام کاربری معتبر بده. مثال: .دامنه اینستاگرام username")
        try:
            req=urllib.request.Request("https://www.instagram.com/"+username+"/",headers=UA)
            def check():
                try:
                    with urllib.request.urlopen(req,timeout=20) as x: return x.status
                except urllib.error.HTTPError as e: return e.code
            status=await run(check)
            if status==404: msg="صفحه پیدا نشد؛ احتمالاً نام آزاد است، اما آزادبودن قطعی را فقط داخل اینستاگرام بررسی کن."
            elif status==200: msg="این نام صفحه فعال/قابل مشاهده دارد یا پاسخ عمومی دریافت شد."
            else: msg=f"وضعیت HTTP {status}; نتیجه قطعی نیست (محدودیت ضدربات ممکن است دخیل باشد)."
            await say(event,f"📷 @{username}\n{msg}\nhttps://www.instagram.com/{username}/")
        except Exception as e: await say(event,f"❌ بررسی ناموفق؛ اینستاگرام ممکن است درخواست را محدود کرده باشد: {str(e)[:150]}")

    @cmd("نام دستور", "تغییر نام دستور", args=True)
    async def c_rename_command(event,arg):
        # Custom names are only aliases; built-in commands remain available. Bind is deliberately excluded.
        bits=[x.strip().lstrip('.').lower() for x in (arg or '').split('|',1)]
        if len(bits)!=2 or not all(bits): return await say(event,"مثال: .نام دستور قیمت | نرخ")
        old,new=map(norm,bits); old=old.lower(); new=new.lower()
        if old in ("bind","بایند") or new in ("bind","بایند"): return await say(event,"❌ تغییر نام Bind مجاز نیست.")
        if old not in m.COMMANDS: return await say(event,"❌ دستور اصلی شناخته نشد.")
        if new in m.COMMANDS: return await say(event,"❌ این نام از قبل متعلق به یک دستور است.")
        names=store.setdefault("system_command_names",{})
        names[new]=old; store["system_command_names"]=names; store.save()
        await say(event,f"✅ نام جایگزین .{new} برای دستور .{old} ثبت شد. نام اصلی هم فعال می‌ماند.")

    @cmd("نام دستورها", "لیست نام دستورها")
    async def c_list_command_names(event,arg):
        names=store.get("system_command_names",{})
        await say(event,"📝 نام‌های جایگزین دستورها\n"+("\n".join(f"• .{k} → .{v}" for k,v in names.items()) if names else "هنوز نامی تغییر نکرده.") )

    # ═════════════════════ ۵. بله ═════════════════════
    def _bale_text(text):
        return _http(f"https://tapi.bale.ai/bot{BALE_TOKEN}/sendMessage",
                     {"chat_id": BALE_CHAT_ID, "text": text[:4000]})

    def _bale_file(path, caption=""):
        boundary = uuid.uuid4().hex
        fname = Path(path).name
        body = b""
        for k, v in (("chat_id", BALE_CHAT_ID), ("caption", caption[:1000])):
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode()
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"document\"; filename=\"{fname}\"\r\n"
                 "Content-Type: application/octet-stream\r\n\r\n").encode()
        body += Path(path).read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        req = urllib.request.Request(f"https://tapi.bale.ai/bot{BALE_TOKEN}/sendDocument", data=body,
                                     headers={**UA, "Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())

    @cmd("sendbale", "بله ارسال", args=True)
    async def c_bale(event, arg):
        if not (BALE_TOKEN and BALE_CHAT_ID):
            return await say(event, "❌ BALE_TOKEN و BALE_CHAT_ID را در .env بگذار.")
        r = await event.get_reply_message()
        try:
            if r and r.media and not isinstance(r.media, types.MessageMediaWebPage):
                if r.file and (r.file.size or 0) > 20 * 1024 * 1024:
                    return await say(event, "❌ فایل بزرگ‌تر از ۲۰MB است.")
                outdir = DATA / "dl" / uuid.uuid4().hex[:8]
                outdir.mkdir(parents=True, exist_ok=True)
                try:
                    path = await r.download_media(file=str(outdir / "b"))
                    await run(_bale_file, path, r.raw_text or arg)
                finally:
                    shutil.rmtree(outdir, ignore_errors=True)
            else:
                text = arg or (r.raw_text if r else "")
                if not text:
                    return await say(event, "❌ متن بده یا ریپلای کن.")
                await run(_bale_text, text)
            await say(event, "✅ به بله ارسال شد.")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {str(e)[:200]}")

    # ═════════════════════ ۶. کامنت و بنر ═════════════════════
    def _list_cmds(prefix_fa, key, title):
        @cmd(f"{prefix_fa} جدید", f"{prefix_fa} افزودن", args=True)
        async def add(event, arg):
            if not arg:
                return await say(event, "❌ متن را بنویس.")
            store[key].append(arg)
            store.save()
            await say(event, f"✅ {title} #{len(store[key])} ذخیره شد.")

        @cmd(f"{prefix_fa} لیست")
        async def lst(event, arg):
            items = store[key]
            await say(event, f"📋 {title}‌ها:\n" + "\n".join(f"{i}. {t[:80]}" for i, t in enumerate(items, 1))
                      if items else f"— {title}ی نیست.")

        @cmd(f"{prefix_fa} حذف", args=True)
        async def rm(event, arg):
            a = norm(arg).strip()
            if not a.isdigit() or not 1 <= int(a) <= len(store[key]):
                return await say(event, "❌ شمارهٔ معتبر بده.")
            store[key].pop(int(a) - 1)
            store.save()
            await say(event, "🗑 حذف شد.")

        @cmd(f"{prefix_fa} پاک")
        async def clean(event, arg):
            store[key] = []
            await say(event, f"🧹 همهٔ {title}‌ها پاک شد.")

    _list_cmds("کامنت", "comments", "کامنت")
    _list_cmds("بنر", "banners", "بنر")
    cmd("newcomment", args=True)(lambda e, a: _alias_call("کامنت جدید", e, a))
    cmd("delcomment", args=True)(lambda e, a: _alias_call("کامنت حذف", e, a))
    cmd("clean comments")(lambda e, a: _alias_call("کامنت پاک", e, a))

    async def _alias_call(name, event, arg):
        f, _ = m.COMMANDS[norm(name).lower()]
        return await f(event, arg)

    async def _resolve_channel(ref):
        ent = await C().get_entity(int(ref) if re.fullmatch(r"-?\d+", norm(ref)) else ref)
        return ent

    def _chan_flag(add):
        async def h(event, arg):
            if not arg:
                return await say(event, "❌ @کانال یا آیدی بده.")
            try:
                ent = await _resolve_channel(arg.strip())
            except Exception as e:
                return await say(event, f"❌ {type(e).__name__}: {e}")
            lst = store["comment_channels"]
            if add and ent.id not in lst:
                lst.append(ent.id)
            if not add and ent.id in lst:
                lst.remove(ent.id)
            store.save()
            await say(event, f"{'✅ افزوده' if add else '🗑 حذف'}: {getattr(ent, 'title', ent.id)}")
        return h

    cmd("کامنت کانال افزودن", args=True)(_chan_flag(True))
    cmd("کامنت کانال حذف", args=True)(_chan_flag(False))

    @cmd("بنر چت")
    async def c_banner_chat(event, arg):
        lst = store["banner_chats"]
        if event.chat_id in lst:
            lst.remove(event.chat_id)
            msg = "⛔ این چت از بنر حذف شد."
        else:
            lst.append(event.chat_id)
            msg = "✅ این چت به بنر اضافه شد."
        store.save()
        await say(event, msg)

    # ═════════════════════ ۷. کیف پول‌ها ═════════════════════
    @cmd("wpanel", "کیف لیست")
    async def c_wlist(event, arg):
        w = store["wallets"]
        await say(event, "👛 کیف پول‌ها:\n" + "\n".join(f"• {k}: {v}" for k, v in w.items()) if w else "— خالی")

    @cmd("کیف افزودن", args=True)
    async def c_wadd(event, arg):
        parts = arg.split(None, 1)
        if len(parts) != 2:
            return await say(event, "❌ .کیف افزودن نام آدرس")
        store["wallets"][parts[0]] = parts[1].strip()
        store.save()
        await say(event, f"✅ {parts[0]} ذخیره شد.")

    @cmd("کیف حذف", args=True)
    async def c_wdel(event, arg):
        if store["wallets"].pop(arg.strip(), None) is None:
            return await say(event, "❌ پیدا نشد.")
        store.save()
        await say(event, "🗑 حذف شد.")

    @cmd("کیف ارسال", "sendwallet", args=True)
    async def c_wsend(event, arg):
        w = store["wallets"]
        names = [arg.strip()] if arg.strip() else list(w)
        out = [f"{n}:\n{w[n]}" for n in names if n in w]
        if not out:
            return await say(event, "❌ کیف پولی پیدا نشد.")
        await say(event, "\n\n".join(out))

    @cmd("لینک پرداخت", "لینک کیف", args=True)
    async def c_wallet_payment_link(event, arg):
        parts=(arg or "").split()
        if not parts: return await say(event,"❌ نام کیف را بده. مثال: .لینک پرداخت main")
        name=parts[0]; amount=parts[1] if len(parts)>1 else ""
        addr=store.get("wallets",{}).get(name)
        if not addr: return await say(event,"❌ کیف پولی با این نام پیدا نشد.")
        if amount and not re.fullmatch(r"\d+(?:\.\d{1,6})?",amount): return await say(event,"❌ مبلغ نامعتبر است.")
        if re.fullmatch(r"T[1-9A-HJ-NP-Za-km-z]{33}",addr):
            link=f"https://tronscan.org/#/address/{addr}"
            uri=f"tron:{addr}"+(f"?amount={amount}" if amount else "")
            network="TRON"
        elif re.fullmatch(r"(EQ|UQ|kQ|0Q)[\w\-]{46}",addr):
            link=f"https://tonviewer.com/{addr}"; uri=f"ton://transfer/{addr}"+(f"?amount={amount}" if amount else ""); network="TON"
        else: return await say(event,"❌ نوع آدرس پشتیبانی نمی‌شود؛ فقط TRON و TON.")
        await say(event,f"💳 لینک پرداخت ({network})\nکیف: {name}\nآدرس: {addr}\n"+(f"مبلغ درخواستی: {amount}\n" if amount else "")+f"لینک بررسی آدرس: {link}\nURI کیف پول: {uri}\n\n⚠️ این لینک فقط آدرس/مبلغ پیشنهادی را منتقل می‌کند؛ پرداخت را خودکار تأیید نمی‌کند.")

    # ═════════════════════ ۸. کانال شخصی تصادفی / مدیریت کانال ═════════════════════
    @cmd("کانال تصادفی افزودن", args=True)
    async def c_rc_add(event, arg):
        try:
            ent = await _resolve_channel(arg.strip())
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__}: {e}")
        if ent.id not in store["rand_channels"]:
            store["rand_channels"].append(ent.id)
            store.save()
        await say(event, f"✅ {getattr(ent, 'title', ent.id)} اضافه شد ({len(store['rand_channels'])} کانال).")

    @cmd("کانال تصادفی لیست")
    async def c_rc_list(event, arg):
        await say(event, "📢 " + ", ".join(map(str, store["rand_channels"])) if store["rand_channels"] else "— خالی")

    @cmd("کانال تصادفی پاک")
    async def c_rc_clear(event, arg):
        store["rand_channels"], store["rand_on"] = [], False
        await say(event, "🧹 پاک شد.")

    for _n, _v in (("روشن", True), ("خاموش", False)):
        cmd(f"کانال تصادفی {_n}")(_flag_cmd("rand_on", "چرخش کانال شخصی", _v))
        cmd(f"randomchannel {'on' if _v else 'off'}")(_flag_cmd("rand_on", "چرخش کانال شخصی", _v))

    @cmd("کانال ارسال", args=True)
    async def c_ch_send(event, arg):
        parts = arg.split(None, 1)
        if len(parts) != 2:
            return await say(event, "❌ .کانال ارسال @کانال متن")
        try:
            ent = await _resolve_channel(parts[0])
            await C().send_message(ent, parts[1], parse_mode=None)
            await say(event, "✅ ارسال شد.")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    @cmd("کانال لینک", args=True)
    async def c_ch_link(event, arg):
        try:
            ent = await _resolve_channel(arg.strip() or event.chat_id)
            res = await C()(functions.messages.ExportChatInviteRequest(peer=ent))
            await say(event, f"🔗 {res.link}")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    @cmd("کانال آمار", args=True)
    async def c_ch_stats(event, arg):
        try:
            ent = await _resolve_channel(arg.strip() or event.chat_id)
            full = await C()(functions.channels.GetFullChannelRequest(ent))
            fc = full.full_chat
            await say(event, f"📊 {getattr(ent, 'title', '')}\n👥 اعضا: {fc.participants_count}\n"
                             f"👮 ادمین: {fc.admins_count}\n🚫 بن‌شده: {fc.kicked_count}\n"
                             f"📨 درخواست عضویت: {fc.requests_pending or 0}")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    # ═════════════════════ ۹. کاربران ویژه / لیست سفید ═════════════════════
    @cmd("ویژه")
    async def c_special(event, arg):
        uid, _ = await m.get_target(event)
        if not uid:
            return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
        for k in ("special", "pv_ok"):
            if uid not in store[k]:
                store[k].append(uid)
        store.save()
        await say(event, "⭐ کاربر ویژه شد (قفل پیوی را رد می‌کند و پیامش اعلان می‌شود).")

    @cmd("حذف ویژه")
    async def c_unspecial(event, arg):
        uid, _ = await m.get_target(event)
        if not uid:
            return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
        for k in ("special", "pv_ok"):
            if uid in store[k]:
                store[k].remove(uid)
        store.save()
        await say(event, "✅ از ویژه‌ها حذف شد.")

    @cmd("لیست ویژه")
    async def c_special_list(event, arg):
        await say(event, "⭐ " + "\n".join(map(str, store["special"])) if store["special"] else "— خالی")

    @cmd("لیست سفید")
    async def c_white(event, arg):
        await say(event, "⚪ لیست سفید (مجاز در قفل پیوی):\n" + "\n".join(map(str, store["pv_ok"]))
                  if store["pv_ok"] else "— خالی")

    # ═════════════════════ ۱۰. درخواست عضویت و خوشامد ═════════════════════
    async def _importers(chat, limit=100):
        # Fix: PeerIdInvalidError — این درخواست فقط برای گروه/کانال معنا دارد (نه پیوی/ربات)
        peer = await C().get_input_entity(chat)
        if isinstance(peer, (types.InputPeerUser, types.InputPeerSelf)):
            raise ValueError("این دستور فقط داخل گروه یا کانال (با دسترسی ادمین) کار می‌کند، نه در پیوی.")
        res = await C()(functions.messages.GetChatInviteImportersRequest(
            peer=peer, requested=True, limit=limit, offset_date=0,
            offset_user=types.InputUserEmpty(), q=""))
        return res

    @cmd("درخواست لیست")
    async def c_req_list(event, arg):
        try:
            res = await _importers(event.chat_id, 30)
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__}: {e}")
        users = {u.id: u for u in res.users}
        rows = [f"{i}. {m.display(users[i_.user_id])} ({i_.user_id})"
                for i, i_ in enumerate(res.importers, 1) if i_.user_id in users]
        await say(event, f"📥 درخواست‌ها ({res.count}):\n" + "\n".join(rows) if rows else "— درخواستی نیست.")

    async def _decide(event, arg, approve):
        a = norm(arg).strip()
        try:
            if a in ("همه", "all"):
                await C()(functions.messages.HideAllChatJoinRequestsRequest(
                    peer=event.chat_id, approved=approve))
                return await say(event, "✅ همه " + ("تایید" if approve else "رد") + " شدند.")
            n = int(a) if a.isdigit() else 1
            res = await _importers(event.chat_id, n)
            done = 0
            for it in res.importers[:n]:
                await C()(functions.messages.HideChatJoinRequestRequest(
                    peer=event.chat_id, user_id=it.user_id, approved=approve))
                done += 1
                await asyncio.sleep(0.5)
            await say(event, f"✅ {done} درخواست " + ("تایید" if approve else "رد") + " شد.")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {e}")

    @cmd("درخواست تایید", args=True)
    async def c_req_ok(event, arg):
        await _decide(event, arg, True)

    @cmd("درخواست رد", args=True)
    async def c_req_no(event, arg):
        await _decide(event, arg, False)

    def _chat_list_flag(key, label, val):
        async def h(event, arg):
            lst = store[key]
            if val and event.chat_id not in lst:
                lst.append(event.chat_id)
            if not val and event.chat_id in lst:
                lst.remove(event.chat_id)
            store.save()
            await say(event, f"{'✅' if val else '⛔'} {label} این چت: {'روشن' if val else 'خاموش'}")
        return h

    def _approve_global(val):
        async def h(event, arg):
            store["auto_approve"] = bool(val)
            _approve_scan["next"] = 0.0
            _approve_scan["tick"] = 0.0
            store.save()
            await say(event, f"{'✅' if val else '⛔'} تأیید خودکار درخواست (همگانی): {'روشن' if val else 'خاموش'}")
        return h

    for _n, _v in (("روشن", True), ("خاموش", False)):
        cmd(f"تایید خودکار {_n}")(_chat_list_flag("approve_chats", "تأیید خودکار درخواست", _v))
        cmd(f"تایید خودکار همگانی {_n}")(_approve_global(_v))
        cmd(f"خوشامد {_n}")(_chat_list_flag("welcome_chats", "خوشامدگویی", _v))

    # ═════════════════════ ۱۱. تولد ═════════════════════
    def _parse_date(s: str):
        s = norm(s).strip()
        mm = re.fullmatch(r"(\d{4})[/\-.](\d{1,2})[/\-.](\d{1,2})", s)
        if not mm:
            raise ValueError("مثال: 1380/5/12 یا 2001-08-03")
        y, mo, d = map(int, mm.groups())
        if y < 1700:
            if not jdatetime:
                raise ValueError("pip install jdatetime")
            g = jdatetime.date(y, mo, d).togregorian()
            y, mo, d = g.year, g.month, g.day
        datetime(y, mo, d)
        return f"{y:04d}-{mo:02d}-{d:02d}"

    @cmd("تولد تنظیم", args=True)
    async def c_bday_set(event, arg):
        uid, _ = await m.get_target(event)
        if not uid:
            return await say(event, "❌ روی پیام کاربر ریپلای کن یا در پیوی بزن.")
        try:
            store["birthdays"][str(uid)] = _parse_date(arg)
        except Exception as e:
            return await say(event, f"❌ {e}")
        store.save()
        await say(event, f"🎂 ثبت شد: {store['birthdays'][str(uid)]}")

    @cmd("تولد لیست")
    async def c_bday_list(event, arg):
        rows = []
        for uid, d in store["birthdays"].items():
            rows.append(f"• {uid}: {d}")
        await say(event, "🎂 تولدها:\n" + "\n".join(rows) if rows else "— خالی")

    @cmd("تولد حذف")
    async def c_bday_del(event, arg):
        uid, _ = await m.get_target(event)
        if store["birthdays"].pop(str(uid), None) is None:
            return await say(event, "❌ برای این کاربر تولدی ثبت نشده.")
        store.save()
        await say(event, "🗑 حذف شد.")

    # ═════════════════════ ۱۲. انقضا، لایسنس و لاگین ═════════════════════
    # قانون تجاری:
    #   • فعال‌سازی (activation) = همیشه بستهٔ ثابت ۳۰ روز از همین الان
    #   • تمدید (renew)         = ۳۰ روز به زمان باقی‌مانده اضافه می‌شود
    #     (اگر منقضی شده باشد، از الان حساب می‌شود)
    PACKAGE_DAYS = 30

    def _days_left():
        e = store.get("expire_at") or 0
        if not e:
            return None  # unlimited
        return max(0, int((e - time.time()) // 86400))

    def _expire_delta(seconds):
        """مثل پایتون: «18 days, 0:04:17» (۱ روز → «1 day, ...»)."""
        from datetime import timedelta
        return str(timedelta(seconds=max(0, int(seconds))))

    def _fmt_expire():
        e = store.get("expire_at") or 0
        bound = store.get("license_bound")
        name = store.get("product_name") or "TOP TOPY SELF"
        lines = [f"🏷 {name}"]
        if bound:
            lines.append(f"🔐 احراز هویت: `{bound}`")
        if not e:
            lines.append("♾ بدون انقضا (لایسنس دائمی)")
        else:
            left = e - time.time()
            d = datetime.fromtimestamp(e, TZ).strftime("%Y-%m-%d %H:%M")
            if left <= 0:
                lines.append(f"⛔ منقضی شده ({d})")
                lines.append("❈ Your Expire is : ( 0:00:00 )")
                lines.append("برای تمدید از کد تمدید استفاده کن: `.فعالسازی کد`")
            else:
                days = int(left // 86400)
                hours = int(left % 86400 // 3600)
                lines.append(f"❈ Your Expire is : ( {_expire_delta(left)} )")
                lines.append(f"⏳ {days} روز و {hours} ساعت مانده")
                lines.append(f"📅 تا: {d}")
        act = store.get("license_activated_at") or 0
        if act:
            lines.append(f"🟢 آخرین فعال‌سازی: {datetime.fromtimestamp(act, TZ).strftime('%Y-%m-%d %H:%M')}")
        return "\n".join(lines)

    def _gen_code(kind: str = "activate") -> str:
        """kind: activate | renew — همیشه PACKAGE_DAYS روز."""
        import secrets
        import string
        alphabet = string.ascii_uppercase + string.digits
        prefix = "TOPY" if kind == "activate" else "RENEW"
        code = f"{prefix}-" + "".join(secrets.choice(alphabet) for _ in range(4)) + "-" + "".join(secrets.choice(alphabet) for _ in range(4))
        codes = store.setdefault("license_codes", {})
        codes[code] = {
            "days": PACKAGE_DAYS,
            "kind": kind,
            "created": time.time(),
            "used_by": None,
            "used_at": None,
            "note": "",
        }
        store["license_codes"] = codes
        store.save()
        return code

    @cmd("انقضا")
    async def c_expire(event, arg):
        # قالب: ❈ Your Expire is : ( `18 days, 0:04:17` )  ← مقدار داخل پرانتز مونو است
        e = store.get("expire_at") or 0
        head = "❈ Your Expire is : ( "
        if not e:
            val = "Unlimited"
        else:
            val = _expire_delta(e - time.time())
        text = f"{head}{val} )"
        n = len(text.encode("utf-16-le")) // 2
        a = len(head.encode("utf-16-le")) // 2
        ents = [types.MessageEntityBold(offset=0, length=n),
                types.MessageEntityItalic(offset=0, length=n),
                types.MessageEntityCode(offset=a, length=len(val.encode("utf-16-le")) // 2)]
        try:
            await event.edit(text, parse_mode=None, formatting_entities=ents)
        except Exception:
            await event.edit(text, parse_mode=None)

    @cmd("انقضا تنظیم", args=True)
    async def c_expire_set(event, arg):
        """فقط مالک — تنظیم دستی روز باقی‌مانده."""
        a = norm(arg).strip()
        if not a.isdigit() or int(a) <= 0:
            return await say(event, "❌ مثال: .انقضا تنظیم 30")
        store["expire_at"] = time.time() + int(a) * 86400
        store["expire_warned"] = 0
        store.save()
        await say(event, "✅ " + _fmt_expire())

    @cmd("انقضا حذف")
    async def c_expire_off(event, arg):
        store["expire_at"] = 0
        store.save()
        await say(event, "♾ انقضا حذف شد (دائمی).")

    @cmd("تمدید", args=True)
    async def c_renew(event, arg):
        """تمدید دستی مالک: به زمان باقی‌مانده اضافه می‌کند (پیش‌فرض ۳۰ روز).
        اگر منقضی باشد از الان حساب می‌شود. مشتری‌ها باید از کد تمدید استفاده کنند.
        """
        a = norm(arg).strip()
        days = int(a) if a.isdigit() and int(a) > 0 else PACKAGE_DAYS
        base = max(time.time(), store.get("expire_at") or 0)
        store["expire_at"] = base + days * 86400
        store["expire_warned"] = 0
        store["self_on"] = True
        store["self_off_chats"] = []
        store.save()
        await say(event, f"✅ تمدید شد: +{days} روز به باقی‌مانده اضافه شد.\n" + _fmt_expire())

    @cmd("کد ساخت", args=True)
    async def c_code_make(event, arg):
        """ساخت کد.
        .کد ساخت           → کد فعال‌سازی ۳۰ روزه (بستهٔ تازه از الان)
        .کد ساخت تمدید     → کد تمدید ۳۰ روزه (اضافه به باقی‌مانده)
        """
        a = norm(arg or "").strip().lower()
        if a in ("تمدید", "renew", "تمدیدی"):
            kind = "renew"
            label = "تمدید"
            hint = "با `.فعالسازی کد` روی اشتراک فعلی ۳۰ روز اضافه می‌شود."
        else:
            kind = "activate"
            label = "فعال‌سازی"
            hint = "با `.فعالسازی کد` یک بستهٔ تازهٔ ۳۰ روزه از همین الان شروع می‌شود."
        code = _gen_code(kind)
        await say(event,
            f"🎫 کد {label} ساخته شد\n\n"
            f"`{code}`\n\n"
            f"⏱ اعتبار: {PACKAGE_DAYS} روز ثابت\n"
            f"نوع: {label}\n"
            f"{hint}"
        )

    @cmd("کد تمدید")
    async def c_code_renew_make(event, arg):
        code = _gen_code("renew")
        await say(event,
            f"🎫 کد تمدید ساخته شد\n\n"
            f"`{code}`\n\n"
            f"⏱ +{PACKAGE_DAYS} روز به باقی‌مانده\n"
            f"فعال‌سازی با:\n`.فعالسازی {code}`"
        )

    @cmd("کد لیست")
    async def c_code_list(event, arg):
        codes = store.get("license_codes") or {}
        if not codes:
            return await say(event, "📭 هیچ کدی نیست.\n`.کد ساخت` یا `.کد تمدید`")
        lines = []
        for code, info in list(codes.items())[-20:]:
            used = info.get("used_by")
            kind = "فعال" if info.get("kind", "activate") == "activate" else "تمدید"
            status = f"✅ `{used}`" if used else "🟢 آزاد"
            lines.append(f"• `{code}` — {kind} {info.get('days', PACKAGE_DAYS)}ر — {status}")
        await say(event, "🎫 آخرین کدها:\n" + "\n".join(lines))

    @cmd("فعالسازی", "فعال‌سازی", args=True)
    async def c_activate(event, arg):
        """اعمال کد خریداری‌شده.

        • کد فعال‌سازی (TOPY-...): همیشه بستهٔ ثابت ۳۰ روز از همین الان
        • کد تمدید (RENEW-...): ۳۰ روز به باقی‌مانده اضافه می‌شود
        """
        code = (arg or "").strip().upper().replace(" ", "")
        if not code:
            return await say(event, "❌ کد را وارد کن.\nمثال: `.فعالسازی TOPY-A1B2-C3D4`")
        codes = store.setdefault("license_codes", {})
        info = codes.get(code)
        if not info:
            return await say(event, "❌ کد نامعتبر است.")
        if info.get("used_by"):
            return await say(event, f"⛔ این کد قبلاً استفاده شده (آیدی `{info['used_by']}`).")

        days = int(info.get("days") or PACKAGE_DAYS)
        kind = info.get("kind") or ("renew" if code.startswith("RENEW") else "activate")
        uid = event.sender_id
        now = time.time()

        if kind == "renew":
            if not store.get("license_bound") and not store.get("expire_at"):
                return await say(event,
                    "❌ کد تمدید فقط برای کسی است که قبلاً فعال‌سازی کرده.\n"
                    "اول با کد فعال‌سازی شروع کن."
                )
            base = max(now, store.get("expire_at") or 0)
            store["expire_at"] = base + days * 86400
            action_msg = f"✅ تمدید موفق\n⏱ +{days} روز به باقی‌مانده اضافه شد."
        else:
            # فعال‌سازی: همیشه بستهٔ تازه از الان (۳۰ روز ثابت)
            store["expire_at"] = now + days * 86400
            store["license_bound"] = uid
            store["license_activated_at"] = now
            action_msg = (
                f"✅ فعال‌سازی موفق\n"
                f"⏱ بستهٔ ثابت {days} روزه از همین الان شروع شد.\n"
                f"🔐 احراز هویت روی آیدی شما ثبت شد."
            )

        store["expire_warned"] = 0
        store["self_on"] = True
        info["used_by"] = uid
        info["used_at"] = now
        codes[code] = info
        store["license_codes"] = codes
        store.save()
        await say(event, f"{action_msg}\n🎫 `{code}`\n\n" + _fmt_expire())

    @cmd("احراز", "احراز هویت")
    async def c_identity(event, arg):
        bound = store.get("license_bound")
        me = event.sender_id
        if not bound:
            return await say(event, "🔓 هنوز احراز هویت نشده.\nبا `.فعالسازی کد` لایسنس را فعال کن.")
        ok = "✅ شما صاحب لایسنس هستید." if bound == me else f"⚠️ لایسنس به آیدی `{bound}` وصل است."
        await say(event, f"🔐 احراز هویت\nآیدی ثبت‌شده: `{bound}`\n{ok}\n\n" + _fmt_expire())

    @cmd("پشتیبانی تنظیم", args=True)
    async def c_set_support(event, arg):
        a = (arg or "").strip().lstrip("@")
        store["support_user"] = a
        store.save()
        await say(event, f"✅ پشتیبانی: @{a}" if a else "✅ پشتیبانی پاک شد.")

    @cmd("کانال تنظیم", args=True)
    async def c_set_channel(event, arg):
        a = (arg or "").strip().lstrip("@")
        store["channel_user"] = a
        store.save()
        await say(event, f"✅ کانال: @{a}" if a else "✅ کانال پاک شد.")

    @cmd("کارت تنظیم", args=True)
    async def c_set_card(event, arg):
        """تنظیم اطلاعات فروش.
        .کارت تنظیم 6037... | نام صاحب | 70 هزار | 50 هزار
        ترتیب: شماره کارت | نام | مبلغ خرید | مبلغ تمدید
        """
        parts = [p.strip() for p in (arg or "").split("|")]
        if not parts or not parts[0]:
            card = store.get("payment_card") or "—"
            owner = store.get("payment_card_owner") or "—"
            amt = store.get("payment_amount") or "—"
            amtr = store.get("payment_amount_renew") or "—"
            return await say(event,
                f"💳 کارت فعلی:\n`{card}`\n👤 {owner}\n💰 خرید: {amt}\n🔄 تمدید: {amtr}\n\n"
                f"تنظیم:\n`.کارت تنظیم شماره | نام | مبلغ خرید | مبلغ تمدید`"
            )
        store["payment_card"] = parts[0].replace(" ", "")
        if len(parts) > 1 and parts[1]:
            store["payment_card_owner"] = parts[1]
        if len(parts) > 2 and parts[2]:
            store["payment_amount"] = parts[2]
        if len(parts) > 3 and parts[3]:
            store["payment_amount_renew"] = parts[3]
        store.save()
        await say(event,
            f"✅ اطلاعات پرداخت ذخیره شد\n"
            f"💳 `{store['payment_card']}`\n"
            f"👤 {store.get('payment_card_owner') or '—'}\n"
            f"💰 خرید: {store.get('payment_amount')}\n"
            f"🔄 تمدید: {store.get('payment_amount_renew')}"
        )

    @cmd("پرداخت خودکار", args=True)
    async def c_pay_auto(event, arg):
        a = norm(arg or "").strip().lower()
        if a in ("روشن", "on"):
            store["payment_auto_activate"] = True
        elif a in ("خاموش", "off"):
            store["payment_auto_activate"] = False
        else:
            return await say(event, f"پرداخت خودکار: {'روشن' if store.get('payment_auto_activate', True) else 'خاموش'}\n`.پرداخت خودکار روشن/خاموش`")
        store.save()
        await say(event, f"✅ پرداخت خودکار: {'روشن' if store['payment_auto_activate'] else 'خاموش'}")


    # ═════════════════════ ۱۳. پشتیبان، بازیابی، ریست ═════════════════════
    @cmd("پشتیبان", "backup")
    async def c_backup(event, arg):
        store.save()
        name = f"topy-backup-{datetime.now(TZ):%Y%m%d-%H%M}.json"
        data = json.dumps(store.d, ensure_ascii=False, indent=2).encode()
        import io
        bio = io.BytesIO(data)
        bio.name = name
        await C().send_file("me", bio, caption="💾 پشتیبان تنظیمات TOPY SELF", parse_mode=None)
        await say(event, "✅ فایل پشتیبان به Saved Messages ارسال شد.")

    @cmd("خروجی", "export", args=True)
    async def c_export_chat(event, arg):
        """خروجی پیام‌های چت فعلی.
        .خروجی json [تعداد]
        .خروجی txt [تعداد]
        .خروجی csv [تعداد]   (قابل باز شدن در Excel)
        پیش‌فرض تعداد: 200  — حداکثر: 2000
        """
        import io, csv
        parts = (arg or "").strip().split()
        fmt = (parts[0] if parts else "json").lower()
        if fmt in ("جیسون",):
            fmt = "json"
        if fmt in ("متن", "text"):
            fmt = "txt"
        if fmt in ("اکسل", "excel", "xlsx"):
            fmt = "csv"
        limit = 200
        if len(parts) > 1 and parts[1].isdigit():
            limit = min(int(parts[1]), 2000)
        if fmt not in ("json", "txt", "csv"):
            return await say(event, "❌ فرمت: json | txt | csv\nمثال: .خروجی csv 500")

        await say(event, f"⏳ در حال آماده‌سازی خروجی ({fmt}, تا {limit} پیام)...")
        rows = []
        async for m in C().iter_messages(event.chat_id, limit=limit):
            sender = ""
            try:
                s = await m.get_sender()
                if s:
                    sender = " ".join(x for x in (getattr(s, "first_name", None), getattr(s, "last_name", None)) if x) or str(s.id)
                    if getattr(s, "username", None):
                        sender += f" (@{s.username})"
            except Exception:
                sender = str(m.sender_id or "")
            date = m.date.astimezone(TZ).strftime("%Y-%m-%d %H:%M:%S") if m.date else ""
            text = m.raw_text or ""
            media = ""
            if m.media:
                media = type(m.media).__name__
            rows.append({
                "id": m.id,
                "date": date,
                "sender": sender,
                "sender_id": m.sender_id,
                "text": text,
                "media": media,
            })
        rows.reverse()  # chronological

        chat_title = "chat"
        try:
            ent = await event.get_chat()
            chat_title = getattr(ent, "title", None) or getattr(ent, "username", None) or str(event.chat_id)
        except Exception:
            pass
        safe = re.sub(r"[^\w\-]+", "_", str(chat_title))[:40]
        stamp = datetime.now(TZ).strftime("%Y%m%d-%H%M")

        if fmt == "json":
            payload = json.dumps(rows, ensure_ascii=False, indent=2).encode("utf-8")
            name = f"export-{safe}-{stamp}.json"
        elif fmt == "txt":
            lines = []
            for r in rows:
                lines.append(f"[{r['date']}] {r['sender']}:")
                lines.append(r["text"] or f"({r['media'] or 'empty'})")
                lines.append("-" * 40)
            payload = "\n".join(lines).encode("utf-8")
            name = f"export-{safe}-{stamp}.txt"
        else:  # csv
            buf = io.StringIO()
            w = csv.DictWriter(buf, fieldnames=["id", "date", "sender", "sender_id", "text", "media"])
            w.writeheader()
            for r in rows:
                w.writerow(r)
            payload = buf.getvalue().encode("utf-8-sig")  # BOM for Excel
            name = f"export-{safe}-{stamp}.csv"

        bio = io.BytesIO(payload)
        bio.name = name
        await C().send_file(
            event.chat_id,
            bio,
            caption=f"📦 خروجی {fmt.upper()} — {len(rows)} پیام\n{chat_title}",
            parse_mode=None,
        )
        try:
            await event.delete()
        except Exception:
            pass

    @cmd("بازیابی", "restore")
    async def c_restore(event, arg):
        r = await event.get_reply_message()
        if not r or not r.file or not (r.file.name or "").endswith(".json"):
            return await say(event, "❌ روی فایل پشتیبان (.json) ریپلای کن.")
        if (r.file.size or 0) > 5 * 1024 * 1024:
            return await say(event, "❌ فایل بزرگ است.")
        raw = await r.download_media(file=bytes)
        try:
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError
        except Exception:
            return await say(event, "❌ فایل JSON معتبر نیست.")
        known = {k: v for k, v in data.items() if k in store.d}
        # keep a safety copy (prefer Postgres if available, else local file)
        try:
            if getattr(store, "_use_pg", False) and store._pg is not None:
                with store._pg.cursor() as cur:
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS settings_history (
                            id BIGSERIAL PRIMARY KEY,
                            data JSONB NOT NULL,
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            note TEXT
                        );
                    """)
                    cur.execute(
                        "INSERT INTO settings_history (data, note) VALUES (%s::jsonb, %s)",
                        (json.dumps(store.d, ensure_ascii=False), "before-restore"),
                    )
            else:
                DATA.mkdir(parents=True, exist_ok=True)
                (DATA / "settings.before-restore.json").write_text(
                    json.dumps(store.d, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            log = __import__("logging").getLogger("topy")
            log.warning("Could not write safety snapshot: %s", e)
        store.d.update(known)
        store.save()
        backend = store.backend() if hasattr(store, "backend") else "unknown"
        await say(event, f"✅ {len(known)} تنظیم بازیابی شد.\nذخیره‌سازی: {backend}")

    @cmd("ریست تنظیمات", args=True)
    async def c_reset(event, arg):
        if arg.strip() != "تایید":
            return await say(event, "⚠️ همهٔ تنظیمات پاک می‌شود. برای ادامه: .ریست تنظیمات تایید\n(پیشنهاد: اول .پشتیبان)")
        fresh = json.loads(json.dumps(m.Store.DEFAULTS))
        for k, v in NEW_DEFAULTS.items():
            fresh.setdefault(k, json.loads(json.dumps(v)))
        store.d = fresh
        store.save()
        await say(event, "♻️ تنظیمات به پیش‌فرض برگشت.")

    # ═════════════════════ ۱۴. گزارش فعالیت ═════════════════════
    def _bump(kind):
        day = datetime.now(TZ).strftime("%Y-%m-%d")
        act = store["activity"]
        row = act.setdefault(day, {"in": 0, "out": 0, "cmd": 0})
        row[kind] = row.get(kind, 0) + 1
        if len(act) > 35:
            for k in sorted(act)[:-30]:
                act.pop(k, None)

    @cmd("گزارش", "report", args=True)
    async def c_report(event, arg):
        a = norm(arg).strip()
        n = min(max(int(a) if a.isdigit() else 7, 1), 30)
        act = store["activity"]
        days = sorted(act)[-n:]
        if not days:
            return await say(event, "— هنوز گزارشی ثبت نشده.")
        tot = {"in": 0, "out": 0, "cmd": 0}
        lines = []
        for d in days:
            r = act[d]
            lines.append(f"{d}: 📥{r.get('in', 0)} 📤{r.get('out', 0)} ⌨️{r.get('cmd', 0)}")
            for k in tot:
                tot[k] += r.get(k, 0)
        await say(event, f"📈 گزارش {len(days)} روز اخیر\n" + "\n".join(lines) +
                  f"\n\nجمع: 📥{tot['in']} 📤{tot['out']} ⌨️{tot['cmd']}\n"
                  f"🚫 لیست سیاه: {len(store['blacklist'])} | ⭐ ویژه: {len(store['special'])}\n"
                  f"{_fmt_expire()}")

    # ═════════════════════ هندلرها ═════════════════════
    async def on_any_in(event):
        _bump("in")

    async def on_out(event):
        """شمارش + تزئین پیام‌های متنی خروجی (امضا/هشتگ/نقل‌قول/ترجمه)."""
        text = event.raw_text or ""
        if (m.PREFIX and text.startswith(m.PREFIX)) or (not m.PREFIX and m._is_command_text(text)):
            _bump("cmd")
            return
        _bump("out")
        if not active() or event.media or not text or event.message.entities or event.via_bot_id:
            return
        if event.chat_id == getattr(m.ME, "id", None):
            return
        new = text
        if store["tr_out"] and GoogleTranslator:
            try:
                new = await run(lambda: GoogleTranslator(source="auto", target=store["tr_out"]).translate(new)) or new
            except Exception:
                log.warning("tr_out failed", exc_info=True)
        for _f in getattr(m, "out_filters", []):
            try:
                new = _f(event, new)
            except Exception:
                log.debug("out filter failed", exc_info=True)
        if (store["sig_on"] or event.chat_id in store.get("sig_chats", [])) and store["sig_text"]:
            new += "\n\n" + store["sig_text"]
        if store["tags_on"] and store["tags_text"]:
            new += "\n" + store["tags_text"]
        quote = store["quote_on"]
        if new == text and not quote:
            return
        ents = [types.MessageEntityBlockquote(offset=0, length=_utf16_len(new))] if quote else None
        try:
            await event.edit(new[:4000], parse_mode=None, formatting_entities=ents)
        except Exception:
            log.warning("decorate failed", exc_info=True)

    async def on_in_extra(event):
        """ویژه‌ها، ترجمهٔ ورودی، ارسال به بله (فقط پیوی)."""
        if not active():
            return
        try:
            sender = await event.get_sender()
        except Exception:
            return
        if sender is None or getattr(sender, "bot", False) or sender.id == 777000:
            return
        if sender.id in store["special"] and m.allowed(sender.id, "special_note", 60):
            await m.notify(f"❈ پیام از کاربر ویژه  ( {m.display(sender)} - {sender.id} )\n{(event.raw_text or '[مدیا]')[:300]}")
        text = event.raw_text or ""
        if store["tr_in"] and text and GoogleTranslator and sender.id not in store["blacklist"]:
            try:
                res = await run(lambda: GoogleTranslator(source="auto", target=store["tr_in"]).translate(text))
                if res and res.strip() != text.strip():
                    await m.notify(f"❈ ترجمه  ( {m.display(sender)} - {sender.id} )\n\n{text[:500]}\n\n{res}")
            except Exception:
                pass
        if store["bale_auto"] and BALE_TOKEN and BALE_CHAT_ID and text:
            try:
                await run(_bale_text, f"📩 {m.display(sender)} ({sender.id}):\n{text}")
            except Exception:
                log.warning("bale auto failed", exc_info=True)

    async def on_group_extra(event):
        if not active():
            return
        msg = event.message
        # ── ذخیره تگ ──
        if store["savetag_on"] and msg.mentioned and m.allowed(event.chat_id, f"tag{msg.id}", 1):
            try:
                chat = await event.get_chat()
                sender = await event.get_sender()
                title = getattr(chat, "title", "") or str(event.chat_id)
                head = f"🏷 تگ شدی در «{title}» توسط {m.display(sender) if sender else '?'}:\n\n{event.raw_text or '[مدیا]'}"
                r = await event.get_reply_message()
                if r:
                    head += f"\n\n↩️ در پاسخ به:\n{(r.raw_text or '[مدیا]')[:1000]}"
                _rs = getattr(m, "realm_send", None)
                await (_rs("save_tag", head) if _rs else m.notify(head))
            except Exception:
                log.warning("savetag failed", exc_info=True)
        # ── کامنت خودکار روی پست کانال در گروه بحث ──
        if (store["comment_on"] and store["comments"] and msg.fwd_from
                and getattr(msg.fwd_from, "channel_post", None)
                and isinstance(msg.fwd_from.from_id, types.PeerChannel)
                and msg.fwd_from.from_id.channel_id in store["comment_channels"]):
            key = (event.chat_id, msg.id)
            if key in _commented:
                return
            _commented.add(key)
            if len(_commented) > 2000:
                _commented.clear()
            await asyncio.sleep(random.uniform(1, 3))
            try:
                await C().send_message(event.chat_id, random.choice(store["comments"]),
                                       reply_to=msg.id, parse_mode=None)
            except Exception:
                log.warning("comment failed", exc_info=True)

    async def on_join(event):
        if not active() or not store.get("welcome_on", True):
            return
        if event.chat_id not in store["welcome_chats"]:
            return
        if not (event.user_joined or event.user_added):
            return
        try:
            user = await event.get_user()
            if user and not user.bot and user.id != m.ME.id:
                text = store["welcome_text"].replace("{name}", m.display(user))
                await C().send_message(event.chat_id, text, parse_mode=None)
        except Exception:
            log.warning("welcome failed", exc_info=True)

    c = C()
    c.add_event_handler(on_any_in, events.NewMessage(incoming=True))
    c.add_event_handler(on_out, events.NewMessage(outgoing=True))
    c.add_event_handler(on_in_extra, events.NewMessage(incoming=True, func=lambda e: e.is_private))
    c.add_event_handler(on_group_extra, events.NewMessage(incoming=True, func=lambda e: e.is_group))
    c.add_event_handler(on_join, events.ChatAction())

    # ═════════════════════ حلقهٔ پس‌زمینه ═════════════════════
    # کش اسکن چتهای دارای درخواست عضویت (هر ۵ دقیقه یکبار، نه هر ۵ ثانیه)
    from modules.selff.autoapprove import AutoApprover
    approver = AutoApprover(C(), store, active)
    _approve_scan = {"next": 0.0, "tick": 0.0, "ids": []}  # legacy command timer references

    async def on_pending_join(update):
        try:
            await approver.pending(update)
        except Exception:
            log.warning("Pending join-request update failed", exc_info=True)

    C().add_event_handler(on_pending_join, events.Raw(types.UpdatePendingJoinRequests))

    async def loops():
        while True:
            try:
                if not active():
                    await asyncio.sleep(5)
                    continue
                now = time.time()
                # بنر
                if store["banner_on"] and store["banners"] and store["banner_chats"] and now >= store["banner_next"]:
                    lo, hi = store["banner_range"] or [20, 40]
                    store["banner_next"] = now + random.randint(lo, hi) * 60
                    for ch in list(store["banner_chats"]):
                        try:
                            await C().send_message(ch, random.choice(store["banners"]), parse_mode=None)
                            await asyncio.sleep(2)
                        except Exception:
                            log.warning("banner send failed in %s", ch, exc_info=True)
                # چرخش کانال شخصی (هر ۱۵ دقیقه)
                if store["rand_on"] and store["rand_channels"] and now >= store["rand_next"]:
                    store["rand_next"] = now + 15 * 60
                    store["rand_idx"] = (store["rand_idx"] + 1) % len(store["rand_channels"])
                    cid = store["rand_channels"][store["rand_idx"]]
                    try:
                        if hasattr(functions.account, "UpdatePersonalChannelRequest"):
                            await C()(functions.account.UpdatePersonalChannelRequest(
                                channel=await C().get_input_entity(types.PeerChannel(cid))))
                        else:
                            log.warning("Telethon قدیمی است؛ UpdatePersonalChannelRequest وجود ندارد.")
                    except Exception:
                        log.warning("personal channel rotate failed", exc_info=True)
                await approver.poll()
                # تولد (بعد از ساعت ۸ صبح، یک‌بار در روز)
                today = datetime.now(TZ)
                if today.hour >= 8 and store["bday_last"] != today.strftime("%Y-%m-%d"):
                    store["bday_last"] = today.strftime("%Y-%m-%d")
                    for uid, d in list(store["birthdays"].items()):
                        try:
                            _, mo, dd = map(int, d.split("-"))
                        except Exception:
                            continue
                        if (mo, dd) == (today.month, today.day):
                            try:
                                u = await C().get_entity(int(uid))
                                name = m.display(u)
                            except Exception:
                                name = uid
                            await m.notify(f"❈ امروز تولد کاربر است  ( {name} - {uid} )")
                            if store["birthday_on"]:
                                try:
                                    _t = random.choice(store.get("bday_texts") or [store["bday_text"]])
                                    await C().send_message(int(uid), _t.replace("{name}", name), parse_mode=None)
                                except Exception:
                                    log.warning("bday send failed", exc_info=True)
                # هشدار انقضا (یک روز مانده)
                e = store["expire_at"]
                if e and 0 < e - now < 86400 and now - store["expire_warned"] > 6 * 3600:
                    store["expire_warned"] = now
                    await m.notify("❈ هشدار  ( کمتر از ۲۴ ساعت تا انقضای سلف مانده | تمدید: تمدید 30 )")
            except Exception:
                log.exception("extras loop failed")
            await asyncio.sleep(5)

    return loops
