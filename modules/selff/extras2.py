"""TOPY SELF — extras2 (v5.3): قابلیت‌های اضافه‌شده بر پایهٔ اسکرین‌شات‌های پنل و راهنما.

از selfbot.py با extras2.setup(module) فراخوانی می‌شود و دستورها را در همان رجیستری cmd ثبت می‌کند.

بخش‌ها:
  ۱. قالب‌بندی خودکار پیام‌های خروجی (بولد / کج‌نویس / خط‌نویس / اندرلاین / کد / اسپویلر) + همگانی
  ۲. شکلک (قاب ایموجی دور پیام) و پوکر (تکرار ایموجی طرف مقابل)
  ۳. تیک (خواندن خودکار)، تگ (پاک‌کردن منشن)، اکشن (تقلید تایپینگ/ضبط ویس/...)
  ۴. محافظت پیوی (ضد اسپم با هشدار / محدود / مسدود) و عضویت اجباری
  ۵. مدیریت گروه: قفل عنوان، حالت آرام، دعوت، سکوت کاربر، خروج خودکار، جوین/خروج
  ۶. پروفایل: افزودن / حذف / نمایش، تنظیم نام‌کاربری
  ۷. ابری (ذخیرهٔ نام‌دار محتوا)، آماده (پاسخ‌های آماده)
  ۸. ابزار: مورس، به حروف، تقویم، کارت، ویکیپدیا، گوگل، ریپورتی، تبدیل رسانه، فونت ساعت
"""
import asyncio
import calendar
import io
import json
import logging
import random
import re
import tempfile
import time
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path

from telethon import events, functions, types

try:
    import jdatetime
except ImportError:
    jdatetime = None
try:
    from PIL import Image
except ImportError:
    Image = None

log = logging.getLogger("topy.extras2")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) TopySelf/5.3"}

NEW_DEFAULTS = {
    # قالب‌بندی خودکار
    "fmt_global": [], "fmt_chats": {},
    # شکلک / پوکر
    "wrap_global": False, "wrap_chats": [], "wrap_text": "🤍-🤍",
    "poker_global": False, "poker_chats": [], "poker_emoji": "😐",
    # تیک / تگ / اکشن
    "tick_global": False, "tick_chats": [], "tick_groups": False, "tick_pvs": False,
    "tick_channels": False, "tick_delay": 0,
    "tag_global": False, "tag_chats": [],
    "action_global": False, "action_chats": [],
    # فیلترهای اکشن (صفحهٔ ۶ پنل) — هرکدام به صورت تیک روشن/خاموش
    "action_random": False, "action_upload": False, "action_voice": False,
    "action_game": False, "action_video": False, "action_videonote": False,
    "action_talk": False,
    # تیک‌های جدا مطابق صفحهٔ ۶ پنل SELF2017m (action_upload و action_voice قدیمی هم سازگار می‌مانند)
    "action_photo": False, "action_file": False, "action_same": False,
    "action_voice_send": False, "action_video_send": False,
    "action_sticker": False, "action_round_send": False,
    # محافظت پیوی
    "prot_on": False, "prot_limit": 7, "prot_window": 20, "prot_cool": 1, "prot_mode": "limit",
    "prot_warn": True, "prot_del_warn": True,
    "prot_text": "⚠️ لطفاً اسپم نکنید؛ پیام‌های شما موقتاً نادیده گرفته می‌شود.",
    # عضویت اجباری
    "fj_on": False, "fj_channel": "", "fj_text": "برای ارسال پیام ابتدا در کانال {channel} عضو شوید.",
    # گروه
    "leave_auto": False, "title_lock": {}, "gmute": {},
    # ابری
    "cloud": {},
}

MORSE = {
    "a": ".-", "b": "-...", "c": "-.-.", "d": "-..", "e": ".", "f": "..-.", "g": "--.", "h": "....",
    "i": "..", "j": ".---", "k": "-.-", "l": ".-..", "m": "--", "n": "-.", "o": "---", "p": ".--.",
    "q": "--.-", "r": ".-.", "s": "...", "t": "-", "u": "..-", "v": "...-", "w": ".--", "x": "-..-",
    "y": "-.--", "z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-", "5": ".....",
    "6": "-....", "7": "--...", "8": "---..", "9": "----.",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "!": "-.-.--", "/": "-..-.", "@": ".--.-.",
}
MORSE_REV = {v: k for k, v in MORSE.items()}

IR_BANKS = {
    "603799": "ملی", "589210": "سپه", "627648": "توسعه صادرات", "627961": "صنعت و معدن",
    "603770": "کشاورزی", "639217": "کشاورزی", "628023": "مسکن", "627760": "پست بانک",
    "502908": "توسعه تعاون", "627412": "اقتصاد نوین", "622106": "پارسیان", "639194": "پارسیان",
    "502229": "پاسارگاد", "639347": "پاسارگاد", "627488": "کارآفرین", "621986": "سامان",
    "639346": "سینا", "639607": "سرمایه", "636214": "آینده", "502806": "شهر", "504706": "شهر",
    "502938": "دی", "603769": "صادرات", "610433": "ملت", "991975": "ملت", "589463": "رفاه",
    "627353": "تجارت", "585983": "تجارت", "639370": "مهر اقتصاد", "606373": "قرض‌الحسنه مهر ایران",
    "628157": "اعتباری توسعه", "505416": "گردشگری", "505785": "ایران زمین", "636795": "مرکزی",
    "606256": "ملل", "507677": "مؤسسهٔ نور", "504172": "رسالت", "505801": "کوثر",
    "636949": "حکمت ایرانیان", "627381": "انصار", "585947": "خاورمیانه",
}

_ONES = ["", "یک", "دو", "سه", "چهار", "پنج", "شش", "هفت", "هشت", "نه"]
_TEENS = ["ده", "یازده", "دوازده", "سیزده", "چهارده", "پانزده", "شانزده", "هفده", "هجده", "نوزده"]
_TENS = ["", "", "بیست", "سی", "چهل", "پنجاه", "شصت", "هفتاد", "هشتاد", "نود"]
_HUND = ["", "صد", "دویست", "سیصد", "چهارصد", "پانصد", "ششصد", "هفتصد", "هشتصد", "نهصد"]
_SCALES = ["", "هزار", "میلیون", "میلیارد", "تریلیون", "کوادریلیون"]

FMT_NAMES = {
    "بولد": "bold", "کج نویس": "italic", "ایتالیک": "italic", "خط نویس": "strike",
    "خط خورده": "strike", "اندرلاین": "underline", "زیرخط": "underline",
    "کد": "code", "اسپویلر": "spoiler", "نقل قول": "quote", "کد بلاک": "codeblock",
    "فونت انگلیسی": "font_en", "فونت فارسی": "font_fa",
}
FMT_LABEL = {"bold": "بولد", "italic": "کج‌نویس", "strike": "خط‌نویس",
             "underline": "اندرلاین", "code": "کد", "spoiler": "اسپویلر",
             "quote": "نقل‌قول", "codeblock": "کد بلاک",
             "font_en": "فونت انگلیسی", "font_fa": "فونت فارسی"}

# ── فونت پیام‌های ارسالی ──
# انگلیسی: fσηтєη  (هر حرف یک‌به‌یک جایگزین می‌شود؛ طول UTF-16 تغییر نمی‌کند)
_EN_FONT = {}
for _a, _b in zip("abcdefghijklmnopqrstuvwxyz", "αв¢∂єfgнιנкℓмησρqяѕтυνωχуz"):
    _EN_FONT[ord(_a)] = _b
    _EN_FONT[ord(_a.upper())] = _b
# فارسی: بعد از هر حرف دو اعراب (تنوین فتح + کسره) می‌آید:  فًِوًِنًِتًِ
_FA_MARKS = "\u064b\u0650"
_FA_LETTERS = set("آابپتثجچحخدذرزژسشصضطظعغفقکكگلمنوهةیيئؤأإ")
_PROTECT_RE = re.compile(r"(https?://\S+|t\.me/\S+|www\.\S+|@\w+|\{\w+\}|`[^`]*`)", re.I)
_PROTECT_ENT = (types.MessageEntityUrl, types.MessageEntityTextUrl, types.MessageEntityMention,
                types.MessageEntityMentionName, types.MessageEntityCode, types.MessageEntityPre,
                types.MessageEntityCustomEmoji, types.MessageEntityEmail, types.MessageEntityBotCommand)


def _u16len(ch):
    return 2 if ord(ch) > 0xFFFF else 1


def apply_msg_fonts(text, ents, en=False, fa=False):
    """فونت انگلیسی/فارسی روی متن پیام؛ entityها هم جابه‌جا می‌شوند. خروجی: (متن جدید، entityهای جدید)."""
    if not (en or fa) or not text:
        return text, ents
    n16 = _u16(text)
    prot = [False] * (n16 + 1)
    for mm in _PROTECT_RE.finditer(text):
        a = _u16(text[:mm.start()])
        for i in range(a, a + _u16(mm.group(0))):
            prot[i] = True
    for e in ents or []:
        if isinstance(e, _PROTECT_ENT):
            for i in range(e.offset, min(n16, e.offset + e.length)):
                prot[i] = True
    out, newpos, pos16, cur = [], [0] * (n16 + 2), 0, 0
    for ch in text:
        w = _u16len(ch)
        for k in range(w):
            newpos[pos16 + k] = cur
        piece = ch
        if not prot[pos16]:
            if en and ord(ch) in _EN_FONT:
                piece = _EN_FONT[ord(ch)]
            elif fa and ch in _FA_LETTERS:
                piece = ch + _FA_MARKS
        out.append(piece)
        cur += _u16(piece)
        pos16 += w
    newpos[pos16] = cur
    new_ents = []
    for e in ents or []:
        a, b = e.offset, min(n16, e.offset + e.length)
        e.offset, e.length = newpos[a], max(0, newpos[b] - newpos[a])
        new_ents.append(e)
    return "".join(out), new_ents
FMT_ENT = {
    "bold": types.MessageEntityBold, "italic": types.MessageEntityItalic,
    "strike": types.MessageEntityStrike, "underline": types.MessageEntityUnderline,
    "code": types.MessageEntityCode, "spoiler": types.MessageEntitySpoiler,
    "quote": types.MessageEntityBlockquote,
    "codeblock": lambda offset, length: types.MessageEntityPre(offset=offset, length=length, language=""),
    "font_en": None, "font_fa": None,   # فونت‌ها با تغییر متن اعمال می‌شوند، نه entity
}

# نام اکشن‌های تلگرام که می‌توان تقلید کرد (کلاس اکشن مستقیماً کپی می‌شود)
MIRROR_ACTIONS = (
    "SendMessageTypingAction", "SendMessageRecordAudioAction", "SendMessageRecordVideoAction",
    "SendMessageRecordRoundAction", "SendMessageGamePlayAction", "SendMessageUploadPhotoAction",
    "SendMessageUploadVideoAction", "SendMessageUploadAudioAction",
    "SendMessageUploadDocumentAction", "SendMessageUploadRoundAction",
    "SendMessageChooseContactAction", "SendMessageGeoLocationAction",
    "SendMessageChooseStickerAction", "SpeakingInGroupCallAction",
)

HELP2 = {
    "قالب": """🎨 قالب‌بندی خودکار پیام‌های خروجی
.بولد روشن / خاموش  (این چت)  |  .بولد همگانی روشن / خاموش (همه چت‌ها)
همین ساختار برای: کج نویس · خط نویس · اندرلاین · کد · اسپویلر · نقل قول · کد بلاک
(کد بلاک با قالب‌های دیگر ترکیب نمی‌شود)
(می‌توانی چند قالب را هم‌زمان روشن کنی؛ فقط روی متن ساده اعمال می‌شود)
.شکلک روشن / خاموش  |  .شکلک همگانی روشن / خاموش  |  .تنظیم شکلک 🤍-🤍
.پوکر روشن / خاموش  |  .پوکر همگانی روشن / خاموش — تکرار ایموجی طرف مقابل
.فونت لیست — فونت‌های ساعت  |  .فونت دایره / دوخطی / مونو / سنس / بالانویس / ...""",
    "اکشن": """⚡ تیک / تگ / اکشن
.تیک روشن / خاموش  (این چت)  |  .تیک همگانی روشن / خاموش
.تیک گروه ها / پیوی ها / کانال ها  روشن / خاموش
.تیک زمانی 5 (خواندن بعد از ۵ دقیقه)  |  .حذف تیک زمانی
.تگ روشن / خاموش  |  .تگ همگانی روشن / خاموش — منشن‌ها خوانده می‌شوند
.اکشن روشن / خاموش  |  .اکشن همگانی روشن / خاموش
 (هر اکشنی که طرف مقابل بزند — تایپینگ، ضبط ویس، ارسال فایل... — تقلید می‌شود)""",
    "محافظت": """🛡 محافظت پیوی (ضد اسپم)
.محافظت روشن / خاموش  |  .محافظت وضعیت
.محافظت تعداد 7 — حداکثر پیام در بازهٔ زمانی
.محافظت بازه 20 — طول بازه (ثانیه)
.محافظت زمان 1 — زمان آرام (دقیقه)
.محافظت حالت محدود / مسدود
.خطای محافظت روشن / خاموش  |  .تنظیم خطای محافظت متن
.حذف پیام خطا روشن / خاموش
.عضویت اجباری روشن / خاموش  |  .عضویت اجباری تنظیم @channel""",
    "گروه۲": """👥 مدیریت گروه (نیاز به ادمین بودن)
.قفل عنوان روشن / خاموش — برگرداندن عنوان تغییرکرده
.حالت آرام 30 | .حالت آرام خاموش  (ثانیه: 10/30/60/300/900/3600)
.دعوت — ساخت لینک دعوت  |  .خروج خودکار روشن / خاموش
.سکوت کاربر (ریپلای) | .حذف سکوت کاربر | .لیست سکوت کاربر
.جوین لینک یا @یوزر  |  .خروج [@یوزر]""",
    "پروفایل۲": """👤 پروفایل (بیشتر)
.افزودن پروفایل (ریپلای روی عکس)  |  .حذف پروفایل [N | همه]
.پروفایل من  |  .پروفایل بقیه [N] (ریپلای یا آیدی)
.تنظیم نام کاربری نام""",
    "ابری": """☁️ ابری (ذخیرهٔ نام‌دار)
.ابری ذخیره نام (ریپلای)  |  .ابری دریافت نام
.ابری حذف نام  |  .ابری لیست  |  .ابری پاکسازی  |  .ابری پشتیبان
.آماده افزودن نام | متن  |  .آماده نام  |  .آماده لیست  |  .آماده حذف نام""",
    "ابزار۳": """🧰 ابزار (بیشتر)
.مورس متن  — تبدیل به/از کد مورس (لاتین و عدد)
.به حروف 1250  |  .تقویم [میلادی]  |  .کارت 6037...
.ویکیپدیا عبارت [en]  |  .گوگل عبارت
.ریپورتی — بررسی محدودیت حساب با @SpamBot
.تکرار 3 متن  |  .ارسال پیام @user | متن
.دریافت کاور (ریپلای روی آهنگ)
.به استیکر / .به تصویر (ریپلای)  |  .به ویدیو سلفی / .به گیف (ریپلای روی ویدیو)""",
}


def _u16(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def num_to_words(n: int) -> str:
    if n == 0:
        return "صفر"
    if n < 0:
        return "منفی " + num_to_words(-n)

    def three(x):
        parts = []
        h, r = divmod(x, 100)
        if h:
            parts.append(_HUND[h])
        if r >= 20:
            t, o = divmod(r, 10)
            parts.append(_TENS[t])
            if o:
                parts.append(_ONES[o])
        elif r >= 10:
            parts.append(_TEENS[r - 10])
        elif r:
            parts.append(_ONES[r])
        return " و ".join(parts)

    groups = []
    while n:
        n, g = divmod(n, 1000)
        groups.append(g)
    if len(groups) > len(_SCALES):
        raise ValueError("عدد خیلی بزرگ است.")
    out = []
    for i in range(len(groups) - 1, -1, -1):
        if groups[i]:
            w = three(groups[i])
            if i == 1 and groups[i] == 1:
                w = "یک"
            out.append((w + " " + _SCALES[i]).strip())
    return " و ".join(out)


def luhn_ok(num: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(num)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def morse_encode(text: str) -> str:
    words = []
    for w in text.lower().split():
        words.append(" ".join(MORSE.get(c, "?") for c in w))
    return " / ".join(words)


def morse_decode(code: str) -> str:
    words = re.split(r"\s*/\s*|\s{3,}", code.strip())
    return " ".join("".join(MORSE_REV.get(c, "?") for c in w.split()) for w in words)


def is_emoji_only(t: str) -> bool:
    t = (t or "").strip()
    if not t or len(t) > 12:
        return False
    body = [c for c in t if not c.isspace()]
    if any(c.isalnum() for c in body):
        return False
    return any(ord(c) >= 0x2190 for c in body)


def _get_json(url: str, timeout: int = 20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def setup(m):
    """m = ماژول selfbot (برای دسترسی به client/store/cmd و غیره)."""
    store = m.store
    cmd = m.cmd
    say = m.say
    PREFIX = m.PREFIX
    TZ = m.TZ

    store.ensure_defaults(NEW_DEFAULTS)
    store.save()
    m.HELP.update(HELP2)

    _tasks = set()

    def spawn(coro):
        t = asyncio.create_task(coro)
        _tasks.add(t)
        t.add_done_callback(_tasks.discard)

    def C():
        return m.client

    def active():
        return m.is_active()

    async def run(fn, *a):
        return await asyncio.get_running_loop().run_in_executor(None, lambda: fn(*a))

    async def say_code(event, text):
        text = text[:3900]
        await event.edit(text, parse_mode=None,
                         formatting_entities=[types.MessageEntityCode(offset=0, length=_u16(text))])

    def _state(val):
        return "روشن" if val else "خاموش"

    # ═════════════════════ سازندهٔ کلیدهای روشن/خاموش ═════════════════════
    def _mk_chat(list_key, label, val):
        async def h(event, arg):
            lst = store[list_key]
            cid = event.chat_id
            previous = cid in lst
            if val and cid not in lst:
                lst.append(cid)
            if not val and cid in lst:
                lst.remove(cid)
            store.save()
            from modules.selff.runtime_support import confirmation
            await say(event, confirmation(label, val, previous, lang=store.get("lang", "fa"), scope="chat"))
        return h

    def _mk_glob(key, label, val):
        async def h(event, arg):
            from modules.selff.runtime_support import confirmation
            previous = bool(store.get(key))
            store[key] = val
            await say(event, confirmation(label, val, previous, lang=store.get("lang", "fa")))
        return h

    def scoped(names, label, glob_key, list_key):
        for name in names:
            for val in (True, False):
                cmd(f"{name} {_state(val)}")(_mk_chat(list_key, label, val))
                cmd(f"{name} همگانی {_state(val)}")(_mk_glob(glob_key, f"{label} همگانی", val))

    def flag(names, label, key):
        for name in names:
            for val in (True, False):
                cmd(f"{name} {_state(val)}")(_mk_glob(key, label, val))

    # ═════════════════════ ۱. قالب‌بندی خودکار ═════════════════════
    def _fmt_toggle(style, scope_global, val):
        async def h(event, arg):
            if scope_global:
                lst = store["fmt_global"]
            else:
                lst = store["fmt_chats"].setdefault(str(event.chat_id), [])
            previous = style in lst
            if val and style not in lst:
                lst.append(style)
            if not val and style in lst:
                lst.remove(style)
            store.save()
            from modules.selff.runtime_support import confirmation
            await say(event, confirmation(FMT_LABEL[style], val, previous, lang=store.get("lang", "fa"), scope="global" if scope_global else "chat"))
        return h

    for _name, _style in FMT_NAMES.items():
        for _val in (True, False):
            cmd(f"{_name} {_state(_val)}")(_fmt_toggle(_style, False, _val))
            cmd(f"{_name} همگانی {_state(_val)}")(_fmt_toggle(_style, True, _val))

    def _styles_for(cid):
        s = list(store["fmt_global"])
        for x in store["fmt_chats"].get(str(cid), []):
            if x not in s:
                s.append(x)
        return s

    def _wrap_active(cid):
        return store["wrap_global"] or cid in store["wrap_chats"]

    scoped(["شکلک"], "شکلک", "wrap_global", "wrap_chats")

    @cmd("تنظیم شکلک", args=True)
    async def c_set_wrap(event, arg):
        arg = arg.strip()
        if not arg:
            return await say(event, "❌ مثال: .تنظیم شکلک 🤍-🤍")
        store["wrap_text"] = arg
        await say(event, f"✅ شکلک: {arg}\nبرای روشن‌کردن: .شکلک روشن  یا  .شکلک همگانی روشن")

    async def on_out2(event):
        """قالب‌بندی و شکلک روی پیام‌های متنی ساده‌ی خروجی."""
        if not active():
            return
        text = event.raw_text or ""
        if (not text or (m.PREFIX and text.startswith(m.PREFIX))
                or (not m.PREFIX and m._is_command_text(text)) or event.media or event.via_bot_id):
            return
        if event.chat_id == getattr(m.ME, "id", None):
            return
        styles = _styles_for(event.chat_id)
        wrap = _wrap_active(event.chat_id)
        if not styles and not wrap:
            return
        await asyncio.sleep(1.2)  # بگذار تزئین‌های extras.py (امضا/هشتگ/ترجمه) اول تمام شوند
        try:
            msg = await C().get_messages(event.chat_id, ids=event.id)
        except Exception:
            return
        if not msg or not msg.message:
            return
        new = msg.message
        ents = list(msg.entities or [])
        if "font_en" in styles or "font_fa" in styles:
            new, ents = apply_msg_fonts(new, ents, en="font_en" in styles, fa="font_fa" in styles)
        if wrap:
            wt = store["wrap_text"]
            left, right = ([x.strip() for x in wt.split("-", 1)] if "-" in wt else [wt.strip(), wt.strip()])
            prefix = f"{left} "
            shift = _u16(prefix)
            for e in ents:
                e.offset += shift
            new = f"{prefix}{new} {right}"
        if "codeblock" in styles:  # مثل ONYX: کدبلاک با هیچ قالب دیگری ترکیب نمی‌شود
            styles = ["codeblock"]
        for st in styles:
            if FMT_ENT.get(st) is None:
                continue
            ents.append(FMT_ENT[st](offset=0, length=_u16(new)))
        try:
            await event.client.edit_message(event.chat_id, event.id, new[:4000],
                                            parse_mode=None, formatting_entities=ents or None)
        except Exception:
            log.warning("format edit failed", exc_info=True)

    # ═════════════════════ ۲. پوکر ═════════════════════
    scoped(["پوکر"], "پوکر", "poker_global", "poker_chats")
    _poker_last = {}

    def _poker_emojis():
        """فقط ایموجی پوکر (پیشفرض 😐)، نه هر ایموجی دیگری."""
        raw = store.get("poker_emoji") or "😐"
        return {e.strip() for e in str(raw).replace("،", ",").split(",") if e.strip()} or {"😐"}

    @cmd("تنظیم پوکر", args=True)
    async def c_poker_emoji(event, arg):
        e = (arg or "").strip()
        if not e:
            return await say(event, f"❌ مثال: {PREFIX}تنظیم پوکر 😐  (چند ایموجی را با کاما جدا کن)")
        store["poker_emoji"] = e.replace("،", ",")
        await say(event, f"✅ ایموجی پوکر: {e}\nحالا فقط همین ایموجی تقلید میشود.")

    async def _poker(event):
        cid = event.chat_id
        if not (store["poker_global"] or cid in store["poker_chats"]):
            return
        if event.out or (event.is_channel and not event.is_group):
            return
        t = (event.raw_text or "").strip()
        # Bug fix: پوکر باید فقط روی ایموجی پوکر واکنش بدهد، نه روی تمام ایموجیها.
        if t not in _poker_emojis():
            return
        now = time.time()
        if now - _poker_last.get(cid, 0) < 3:
            return
        _poker_last[cid] = now
        await asyncio.sleep(0.8)
        await C().send_message(cid, t, parse_mode=None)

    # ═════════════════════ ۳. تیک / تگ / اکشن ═════════════════════
    scoped(["تیک"], "تیک", "tick_global", "tick_chats")
    flag(["تیک گروه ها"], "تیک گروه‌ها", "tick_groups")
    flag(["تیک پیوی ها"], "تیک پیوی‌ها", "tick_pvs")
    flag(["تیک کانال ها"], "تیک کانال‌ها", "tick_channels")
    scoped(["تگ"], "تگ", "tag_global", "tag_chats")
    scoped(["اکشن"], "اکشن", "action_global", "action_chats")

    @cmd("تیک زمانی", args=True)
    async def c_tick_delay(event, arg):
        try:
            n = int(m.norm(arg.strip()))
            assert 1 <= n <= 1440
        except Exception:
            return await say(event, "❌ مثال: .تیک زمانی 5  (دقیقه، ۱ تا ۱۴۴۰)")
        store["tick_delay"] = n
        await say(event, f"✅ خواندن خودکار با {n} دقیقه تأخیر انجام می‌شود.\nفعال‌سازی: .تیک همگانی روشن")

    @cmd("حذف تیک زمانی")
    async def c_tick_delay_off(event, arg):
        store["tick_delay"] = 0
        await say(event, "✅ تیک زمانی حذف شد؛ خواندن فوری است.")

    def _tick_scope(event):
        cid = event.chat_id
        if store["tick_global"] or cid in store["tick_chats"]:
            return True
        if event.is_private and store["tick_pvs"]:
            return True
        if event.is_group and store["tick_groups"]:
            return True
        return bool(event.is_channel and not event.is_group and store["tick_channels"])

    async def _tick(event):
        if event.out or event.chat_id == getattr(m.ME, "id", None) or not _tick_scope(event):
            return
        delay = store["tick_delay"] * 60

        async def go():
            await asyncio.sleep(delay or 0.5)
            try:
                await C().send_read_acknowledge(event.chat_id, max_id=event.id, clear_mentions=True)
            except Exception:
                log.debug("tick failed", exc_info=True)
        spawn(go())

    async def _tag(event):
        if not event.is_group or event.out:
            return
        if not (store["tag_global"] or event.chat_id in store["tag_chats"]):
            return
        if getattr(event.message, "mentioned", False):
            await asyncio.sleep(0.5)
            try:
                await C().send_read_acknowledge(event.chat_id, max_id=event.id, clear_mentions=True)
            except Exception:
                log.debug("tag clear failed", exc_info=True)

    async def on_incoming2(event):
        if not active():
            return
        for fn in (_tick, _tag, _poker, _fake_action):
            try:
                await fn(event)
            except Exception:
                log.debug("%s failed", fn.__name__, exc_info=True)

    _action_last = {}

    def _make_action(name):
        """ساخت اکشن تلگرام؛ اکشن‌های آپلود پارامتر progress لازم دارند."""
        cls = getattr(types, name)
        if name.startswith("SendMessageUpload"):
            return cls(progress=random.randint(5, 95))
        return cls()

    # اکشنی که هر تیک صفحهٔ ۶ نمایش می‌دهد (فقط نمایش: مثل تایپینگ، با آمدن پیام)
    FAKE_ACTIONS = {
        "action_talk": ("SendMessageTypingAction", "SpeakingInGroupCallAction"),
        "action_voice": ("SendMessageRecordAudioAction",),
        "action_voice_send": ("SendMessageUploadAudioAction",),
        "action_photo": ("SendMessageUploadPhotoAction",),
        "action_file": ("SendMessageUploadDocumentAction",),
        "action_upload": ("SendMessageUploadPhotoAction", "SendMessageUploadDocumentAction"),
        "action_game": ("SendMessageGamePlayAction",),
        "action_sticker": ("SendMessageChooseStickerAction",),
        "action_video": ("SendMessageRecordVideoAction",),
        "action_video_send": ("SendMessageUploadVideoAction",),
        "action_videonote": ("SendMessageRecordRoundAction",),
        "action_round_send": ("SendMessageUploadRoundAction",),
    }

    async def _fake_action(event):
        """با آمدن پیام در چتِ فعال، اکشن‌های انتخاب‌شده در صفحهٔ ۶ را نمایش بده."""
        if event.out or not (store["action_global"] or event.chat_id in store["action_chats"]):
            return
        names = []
        if store.get("action_random"):
            names = [n for n in MIRROR_ACTIONS if hasattr(types, n)]
        else:
            for key, acts in FAKE_ACTIONS.items():
                if store.get(key):
                    names += [n for n in acts if hasattr(types, n)]
        if not names:
            return
        key = (event.chat_id, "fake")
        now = time.time()
        if now - _action_last.get(key, 0) < 3:
            return
        _action_last[key] = now
        try:
            await C()(functions.messages.SetTypingRequest(
                peer=await event.get_input_chat(), action=_make_action(random.choice(names))))
        except Exception:
            log.debug("fake action failed", exc_info=True)

    # نگاشت اکشنها به تیکهای صفحهٔ ۶ پنل
    ACTION_FILTER = {
        "SendMessageTypingAction": ("action_talk",),
        "SpeakingInGroupCallAction": ("action_talk",),
        "SendMessageChooseContactAction": ("action_game",),
        "SendMessageGeoLocationAction": ("action_game",),
        "SendMessageGamePlayAction": ("action_game",),
        "SendMessageChooseStickerAction": ("action_sticker",),
        "SendMessageRecordAudioAction": ("action_voice",),
        "SendMessageUploadAudioAction": ("action_voice_send", "action_voice"),
        "SendMessageUploadPhotoAction": ("action_photo", "action_upload"),
        "SendMessageUploadDocumentAction": ("action_file", "action_upload"),
        "SendMessageRecordVideoAction": ("action_video",),
        "SendMessageUploadVideoAction": ("action_video_send", "action_video"),
        "SendMessageRecordRoundAction": ("action_videonote",),
        "SendMessageUploadRoundAction": ("action_round_send", "action_videonote"),
    }
    _ACTION_KEYS = sorted({k for ks in ACTION_FILTER.values() for k in ks})

    def _action_allowed(name):
        # «همان»: دقیقاً همان اکشنی که طرف مقابل می‌زند تقلید شود
        if store.get("action_same"):
            return True
        # اگر هیچ تیکی روشن نباشد، رفتار قبلی حفظ می‌شود (همه اکشن‌ها تقلید شوند)
        if not any(store.get(k) for k in _ACTION_KEYS):
            return True
        return any(store.get(k) for k in ACTION_FILTER.get(name, ()))

    async def on_action(event):
        """تقلید اکشن (تایپینگ، ضبط ویس، ارسال فایل ...) طرف مقابل."""
        if not active():
            return
        act = getattr(event, "action", None)
        name = type(act).__name__ if act is not None else ""
        if name not in MIRROR_ACTIONS:
            return
        cid = event.chat_id
        if cid is None or not (store["action_global"] or cid in store["action_chats"]):
            return
        if event.user_id == getattr(m.ME, "id", None):
            return
        if not _action_allowed(name):
            return
        if store.get("action_random"):
            name = random.choice(MIRROR_ACTIONS)
            act = _make_action(name)
        key = (cid, name)
        now = time.time()
        if now - _action_last.get(key, 0) < 3:
            return
        _action_last[key] = now
        try:
            await C()(functions.messages.SetTypingRequest(peer=await event.get_input_chat(), action=act))
        except Exception:
            log.debug("action mirror failed", exc_info=True)

    # ═════════════════════ ۴. محافظت پیوی + عضویت اجباری ═════════════════════
    flag(["محافظت"], "محافظت", "prot_on")
    flag(["خطای محافظت"], "خطای محافظت", "prot_warn")
    flag(["حذف پیام خطا"], "حذف پیام خطا", "prot_del_warn")

    def _int_setter(key, label, lo, hi, unit):
        async def h(event, arg):
            try:
                n = int(m.norm(arg.strip()))
                assert lo <= n <= hi
            except Exception:
                return await say(event, f"❌ عددی بین {lo} تا {hi} بده.")
            store[key] = n
            await say(event, f"✅ {label}: {n} {unit}")
        return h

    cmd("محافظت تعداد", args=True)(_int_setter("prot_limit", "تعداد مجاز پیام", 2, 100, "پیام"))
    cmd("محافظت بازه", args=True)(_int_setter("prot_window", "بازهٔ زمانی", 3, 600, "ثانیه"))
    cmd("محافظت زمان", args=True)(_int_setter("prot_cool", "زمان آرام", 1, 1440, "دقیقه"))

    @cmd("محافظت حالت", args=True)
    async def c_prot_mode(event, arg):
        a = arg.strip()
        if a in ("محدود", "limit"):
            store["prot_mode"] = "limit"
        elif a in ("مسدود", "block"):
            store["prot_mode"] = "block"
        else:
            return await say(event, "❌ .محافظت حالت محدود | مسدود")
        await say(event, f"✅ حالت محافظت: {'محدود (نادیده‌گرفتن موقت)' if store['prot_mode'] == 'limit' else 'مسدود (بلاک)'}")

    @cmd("تنظیم خطای محافظت", args=True)
    async def c_prot_text(event, arg):
        if not arg.strip():
            return await say(event, "❌ متن هشدار را بنویس.")
        store["prot_text"] = arg.strip()
        await say(event, "✅ متن خطای محافظت تنظیم شد.")

    @cmd("محافظت وضعیت")
    async def c_prot_status(event, arg):
        s = store
        await say(event,
                  f"🛡 محافظت پیوی: {_state(s['prot_on'])}\n"
                  f"حد مجاز: {s['prot_limit']} پیام در {s['prot_window']} ثانیه\n"
                  f"زمان آرام: {s['prot_cool']} دقیقه | حالت: {'محدود' if s['prot_mode'] == 'limit' else 'مسدود'}\n"
                  f"خطای محافظت: {_state(s['prot_warn'])} | حذف پیام خطا: {_state(s['prot_del_warn'])}\n"
                  f"عضویت اجباری: {_state(s['fj_on'])} {s['fj_channel'] or ''}")

    _hits = defaultdict(deque)
    _quiet_until = {}
    _warned_at = {}

    def _exempt(uid):
        return (uid in store["special"] or uid in store["whitelist"] or uid in store["pv_ok"]
                or uid == getattr(m.ME, "id", None))

    async def _protect(event):
        uid = event.sender_id
        if not store["prot_on"] or uid is None or _exempt(uid):
            return
        sender = await event.get_sender()
        if sender is None or getattr(sender, "bot", False) or uid == 777000:
            return
        now = time.time()
        if store.get("prot_soft") and now - getattr(m, "last_out_to", {}).get(uid, 0) < store.get("prot_soft_min", 5) * 60:
            return
        if now < _quiet_until.get(uid, 0):
            try:
                await event.delete(revoke=False)
            except Exception:
                pass
            return
        dq = _hits[uid]
        dq.append(now)
        while dq and now - dq[0] > store["prot_window"]:
            dq.popleft()
        if len(dq) <= store["prot_limit"]:
            if (store.get("prot_early") and store.get("prot_early_text") and store["prot_limit"] > 1
                    and len(dq) == store["prot_limit"] - 1 and now - _warned_at.get(uid, 0) > 30):
                _warned_at[uid] = now
                await C().send_message(uid, store["prot_early_text"].replace("WARNS", str(store["prot_limit"] - len(dq) + 1)), parse_mode=None)
            return
        dq.clear()
        if store["prot_mode"] == "block":
            try:
                await C()(functions.contacts.BlockRequest(id=await C().get_input_entity(uid)))
                await m.notify(f"❈ کاربر به دلیل اسپم مسدود شد  ( {m.display(sender)} - {uid} )")
            except Exception:
                log.warning("protect block failed", exc_info=True)
            return
        _quiet_until[uid] = now + store["prot_cool"] * 60
        await m.notify(f"❈ کاربر اسپم کرد  ( {m.display(sender)} - {uid} | {store['prot_cool']} دقیقه نادیدهگیری )")
        if store["prot_warn"] and now - _warned_at.get(uid, 0) > 30:
            _warned_at[uid] = now
            warn = await C().send_message(uid, store["prot_text"], parse_mode=None)
            if store["prot_del_warn"]:
                async def rm():
                    await asyncio.sleep(10)
                    try:
                        await warn.delete()
                    except Exception:
                        pass
                spawn(rm())

    @cmd("عضویت اجباری روشن")
    async def c_fj_on(event, arg):
        if not store["fj_channel"]:
            return await say(event, "❌ اول کانال را تنظیم کن: .عضویت اجباری تنظیم @channel")
        store["fj_on"] = True
        await say(event, f"✅ عضویت اجباری در {store['fj_channel']} برای پیوی روشن شد.")

    @cmd("عضویت اجباری خاموش")
    async def c_fj_off(event, arg):
        store["fj_on"] = False
        await say(event, "⛔ عضویت اجباری خاموش شد.")

    @cmd("عضویت اجباری تنظیم", args=True)
    async def c_fj_set(event, arg):
        ch = arg.strip().lstrip("@")
        ch = re.sub(r"^https?://t\.me/", "", ch)
        if not ch:
            return await say(event, "❌ مثال: .عضویت اجباری تنظیم @mychannel")
        try:
            await C().get_input_entity(ch)
        except Exception as e:
            return await say(event, f"❌ کانال پیدا نشد: {e}")
        store["fj_channel"] = "@" + ch
        await say(event, f"✅ کانال عضویت اجباری: @{ch}\nروشن‌کردن: .عضویت اجباری روشن")

    _fj_cache = {}
    _fj_warned = {}

    async def _is_member(uid):
        hit = _fj_cache.get(uid)
        if hit and time.time() - hit[1] < 300:
            return hit[0]
        try:
            _ref = str(store["fj_channel"]).lstrip("@")
            ch = await C().get_input_entity(int(_ref) if re.fullmatch(r"-?\d+", _ref) else _ref)
            await C()(functions.channels.GetParticipantRequest(channel=ch, participant=await C().get_input_entity(uid)))
            ok = True
        except Exception as e:
            ok = "USER_NOT_PARTICIPANT" not in str(e) and "UserNotParticipant" not in type(e).__name__
        _fj_cache[uid] = (ok, time.time())
        return ok

    async def _force_join(event):
        uid = event.sender_id
        if not (store["fj_on"] and store["fj_channel"]) or uid is None or _exempt(uid):
            return
        sender = await event.get_sender()
        if sender is None or getattr(sender, "bot", False) or uid == 777000:
            return
        if await _is_member(uid):
            return
        now = time.time()
        if store.get("fj_soft") and now - getattr(m, "last_out_to", {}).get(uid, 0) < store.get("fj_soft_min", 5) * 60:
            return
        if store.get("fj_save") and getattr(m, "realm_send", None):
            await m.realm_send("save_fj", f"📥 پیام غیرعضو {m.display(sender)} ({uid}):\n{event.raw_text or '[مدیا]'}")
        if store.get("fj_save"):
            try:
                await event.delete(revoke=False)
            except Exception:
                pass
        if now - _fj_warned.get(uid, 0) < store.get("fj_warn_min", 2) * 60:
            return
        _fj_warned[uid] = now
        await C().send_message(uid, store["fj_text"].replace("{channel}", str(store["fj_channel"])), parse_mode=None)

    async def on_pv2(event):
        if not active():
            return
        for fn in (_protect, _force_join):
            try:
                await fn(event)
            except Exception:
                log.debug("%s failed", fn.__name__, exc_info=True)

    # ═════════════════════ ۵. مدیریت گروه ═════════════════════
    @cmd("قفل عنوان روشن")
    async def c_title_lock_on(event, arg):
        if event.is_private:
            return await say(event, "❌ فقط در گروه/کانال.")
        chat = await event.get_chat()
        store["title_lock"][str(event.chat_id)] = getattr(chat, "title", "") or ""
        store.save()
        await say(event, f"🔒 قفل عنوان روشن شد: «{store['title_lock'][str(event.chat_id)]}»\n(نیاز به دسترسی تغییر اطلاعات گروه)")

    @cmd("قفل عنوان خاموش")
    async def c_title_lock_off(event, arg):
        store["title_lock"].pop(str(event.chat_id), None)
        store.save()
        await say(event, "🔓 قفل عنوان خاموش شد.")

    @cmd("حالت آرام", args=True)
    async def c_slow(event, arg):
        a = m.norm(arg.strip())
        secs = 0 if a in ("خاموش", "off", "0", "") else None
        if secs is None:
            try:
                secs = int(a)
            except ValueError:
                secs = -1
        if secs not in (0, 10, 30, 60, 300, 900, 3600):
            return await say(event, "❌ مقدار مجاز (ثانیه): 10 / 30 / 60 / 300 / 900 / 3600 یا خاموش")
        if not event.is_channel:
            return await say(event, "❌ فقط در سوپرگروه.")
        await C()(functions.channels.ToggleSlowModeRequest(channel=await event.get_input_chat(), seconds=secs))
        await say(event, "⛔ حالت آرام خاموش شد." if secs == 0 else f"🐢 حالت آرام: {secs} ثانیه")

    @cmd("دعوت")
    async def c_invite(event, arg):
        if event.is_private:
            return await say(event, "❌ فقط در گروه/کانال.")
        res = await C()(functions.messages.ExportChatInviteRequest(peer=await event.get_input_chat()))
        await say(event, f"🔗 لینک دعوت:\n{res.link}")

    flag(["خروج خودکار"], "خروج خودکار از گروه‌های دعوت‌شده", "leave_auto")

    @cmd("سکوت کاربر")
    async def c_gmute(event, arg):
        r = await event.get_reply_message()
        if event.is_private or not r or not r.sender_id:
            return await say(event, "❌ در گروه روی پیام کاربر ریپلای کن.")
        lst = store["gmute"].setdefault(str(event.chat_id), [])
        if r.sender_id not in lst:
            lst.append(r.sender_id)
        store.save()
        await say(event, f"🔇 پیام‌های {r.sender_id} در این گروه حذف می‌شود (نیاز به ادمین).")

    @cmd("حذف سکوت کاربر")
    async def c_ungmute(event, arg):
        r = await event.get_reply_message()
        uid = r.sender_id if r else None
        if uid is None and m.norm(arg.strip()).isdigit():
            uid = int(m.norm(arg.strip()))
        lst = store["gmute"].get(str(event.chat_id), [])
        if uid in lst:
            lst.remove(uid)
            store.save()
            return await say(event, "🔊 سکوت کاربر برداشته شد.")
        await say(event, "❌ این کاربر در لیست سکوت نیست.")

    @cmd("لیست سکوت کاربر")
    async def c_gmute_list(event, arg):
        lst = store["gmute"].get(str(event.chat_id), [])
        await say(event, "🔇 سکوت‌شده‌ها:\n" + ("\n".join(map(str, lst)) if lst else "—"))

    async def on_group2(event):
        if not active() or event.out:
            return
        if event.sender_id in store["gmute"].get(str(event.chat_id), []):
            try:
                await event.delete()
            except Exception:
                log.debug("gmute delete failed", exc_info=True)

    async def on_chat_action2(event):
        if not active():
            return
        me_id = getattr(m.ME, "id", None)
        # خروج خودکار هنگام اضافه‌شدن به گروه
        if store["leave_auto"] and event.user_added and me_id in (event.user_ids or []):
            if getattr(event, "added_by", None) is None or getattr(event.added_by, "id", None) != me_id:
                try:
                    await asyncio.sleep(2)
                    await C().delete_dialog(event.chat_id)
                    await m.notify(f"❈ خروج خودکار از چت  ( {event.chat_id} )")
                except Exception:
                    log.warning("auto leave failed", exc_info=True)
                return
        # قفل عنوان
        new_title = getattr(event, "new_title", None)
        key = str(event.chat_id)
        if new_title and key in store["title_lock"] and new_title != store["title_lock"][key]:
            actor = getattr(event.action_message, "sender_id", None)
            if actor == me_id:  # خودم عوض کرده‌ام → قفل را به‌روز کن
                store["title_lock"][key] = new_title
                store.save()
                return
            try:
                if event.is_channel:
                    await C()(functions.channels.EditTitleRequest(channel=await event.get_input_chat(),
                                                                  title=store["title_lock"][key]))
                else:
                    await C()(functions.messages.EditChatTitleRequest(chat_id=event.chat_id,
                                                                      title=store["title_lock"][key]))
            except Exception:
                log.warning("title lock restore failed", exc_info=True)

    @cmd("جوین", args=True)
    async def c_join(event, arg):
        a = arg.strip()
        if not a:
            return await say(event, "❌ مثال: .جوین https://t.me/+abc  یا  .جوین @channel")
        mt = re.search(r"(?:t\.me/(?:joinchat/|\+)|tg://join\?invite=)([\w-]+)", a)
        if mt:
            await C()(functions.messages.ImportChatInviteRequest(mt.group(1)))
        else:
            uname = re.sub(r"^(?:https?://)?t\.me/", "", a).lstrip("@")
            await C()(functions.channels.JoinChannelRequest(await C().get_input_entity(uname)))
        await say(event, "✅ جوین شد.")

    async def _join_link(u):
        """join یک لینک t.me (invite یا یوزرنیم) → entity یا None."""
        mt = re.search(r"(?:t\.me/(?:joinchat/|\+)|tg://join\?invite=)([\w-]+)", u)
        try:
            if mt:
                up = await C()(functions.messages.ImportChatInviteRequest(mt.group(1)))
                return (getattr(up, "chats", None) or [None])[0]
            uname = re.sub(r"^(?:https?://)?t\.me/", "", u).split("?")[0].strip("/").lstrip("@")
            ent = await C().get_input_entity(uname)
            await C()(functions.channels.JoinChannelRequest(ent))
            return ent
        except Exception:
            log.debug("join link failed: %s", u, exc_info=True)
            return None

    async def _forced_join(event, leave_after):
        r = await event.get_reply_message()
        if not r:
            return await say(event, "لطفا روی پیام حاوی جوین اجباری ریپلی کنید.")
        await say(event, "لطفا صبر کنید...")
        links = []
        for row in (r.buttons or []):
            for b in row:
                u = getattr(b, "url", None)
                if u and "t.me" in u:
                    links.append(u)
        joined = []
        for u in dict.fromkeys(links):
            ent = await _join_link(u)
            if ent is not None:
                joined.append(ent)
        if not joined:
            return await say(event, "خطا ، نتیجه ای یافت نشد.")
        if leave_after:
            clicked = False
            for i, row in enumerate(r.buttons or []):
                for j, b in enumerate(row):
                    if not clicked and not getattr(b, "url", None):
                        try:  # دکمهٔ کلیکی (غیرلینک) را بزن، بعد از کانال‌ها خارج شو
                            await r.click(i, j)
                        except Exception:
                            log.debug("forced-join click failed", exc_info=True)
                        clicked = True
            for ent in joined:
                try:
                    await C()(functions.channels.LeaveChannelRequest(ent))
                except Exception:
                    log.debug("leave failed", exc_info=True)
        await say(event, f"عضویت در {len(joined)} کانال انجام شد." + (" و از آن‌ها خارج شدید." if leave_after else ""))

    @cmd("عضویت همه")
    async def c_join_all(event, arg):
        await _forced_join(event, False)

    @cmd("عضویت و خروج")
    async def c_join_leave(event, arg):
        await _forced_join(event, True)

    @cmd("خروج", args=True)
    async def c_leave(event, arg):
        a = arg.strip()
        if a:
            target = await C().get_entity(a.lstrip("@") if not a.lstrip("-").isdigit() else int(a))
        elif event.is_private:
            return await say(event, "❌ در پیوی معنی ندارد؛ آیدی/یوزر گروه یا کانال را بده.")
        else:
            target = event.chat_id
        await C().delete_dialog(target)
        if not a:
            return
        await say(event, "🚪 خارج شدم.")

    # ═════════════════════ ۶. پروفایل ═════════════════════
    @cmd("افزودن پروفایل")
    async def c_add_photo(event, arg):
        r = await event.get_reply_message()
        if not r or not (r.photo or (r.document and (r.document.mime_type or "").startswith("image/"))):
            return await say(event, "❌ روی یک عکس ریپلای کن.")
        with tempfile.TemporaryDirectory() as td:
            path = await C().download_media(r, file=td)
            f = await C().upload_file(path)
            await C()(functions.photos.UploadProfilePhotoRequest(file=f))
        await say(event, "✅ عکس به پروفایل اضافه شد.")

    @cmd("حذف پروفایل", args=True)
    async def c_del_photo(event, arg):
        a = m.norm(arg.strip())
        if a == "همه":
            limit = None
        elif a.isdigit():
            limit = max(1, min(int(a), 100))
        elif not a:
            limit = 1
        else:
            return await say(event, "❌ .حذف پروفایل  |  .حذف پروفایل 3  |  .حذف پروفایل همه")
        photos = await C().get_profile_photos("me", limit=limit)
        if not photos:
            return await say(event, "❌ عکسی در پروفایل نیست.")
        await C()(functions.photos.DeletePhotosRequest(id=[
            types.InputPhoto(id=p.id, access_hash=p.access_hash, file_reference=p.file_reference) for p in photos]))
        await say(event, f"🗑 {len(photos)} عکس پروفایل حذف شد.")

    @cmd("پروفایل من")
    async def c_my_profile(event, arg):
        me = await C().get_me()
        photos = await C().get_profile_photos("me", limit=0)
        full = await C()(functions.users.GetFullUserRequest("me"))
        await say(event,
                  f"👤 {m.display(me)}\n🆔 {me.id}\n"
                  f"یوزرنیم: {('@' + me.username) if me.username else '—'}\n"
                  f"شماره: {('+' + me.phone) if me.phone else '—'}\n"
                  f"تعداد عکس پروفایل: {getattr(photos, 'total', len(photos))}\n"
                  f"بیو: {full.full_user.about or '—'}\n"
                  f"پریمیوم: {'بله' if getattr(me, 'premium', False) else 'خیر'}")

    @cmd("پروفایل بقیه", args=True)
    async def c_other_profile(event, arg):
        parts = m.norm(arg.strip()).split()
        count = 5
        who = None
        for p in parts:
            if p.isdigit() and len(p) <= 2:
                count = max(1, min(int(p), 10))
            else:
                who = p
        r = await event.get_reply_message()
        if who:
            target = await C().get_entity(int(who) if who.lstrip("-").isdigit() else who.lstrip("@"))
        elif r and r.sender_id:
            target = await r.get_sender()
        elif event.is_private:
            target = await event.get_chat()
        else:
            return await say(event, "❌ ریپلای کن یا آیدی/یوزرنیم بده.")
        photos = await C().get_profile_photos(target, limit=count)
        if not photos:
            return await say(event, "❌ عکس پروفایلی پیدا نشد (یا مخفی است).")
        await C().send_file(event.chat_id, list(photos), caption=f"📸 پروفایل {m.display(target)}")
        await event.delete()

    @cmd("تنظیم نام کاربری", args=True)
    async def c_set_username(event, arg):
        u = arg.strip().lstrip("@")
        try:
            await C()(functions.account.UpdateUsernameRequest(username=u))
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__}: {e}")
        await say(event, f"✅ نام کاربری: @{u}" if u else "✅ نام کاربری حذف شد.")

    # ═════════════════════ ۷. ابری + آماده ═════════════════════
    @cmd("ابری ذخیره", args=True)
    async def c_cloud_save(event, arg):
        name = arg.strip().lower()
        r = await event.get_reply_message()
        if not name or not r:
            return await say(event, "❌ مثال: روی پیام ریپلای کن و بنویس .ابری ذخیره نام")
        sent = await C().send_message("me", r)
        store["cloud"][name] = {"id": sent.id}
        store.save()
        await say(event, f"☁️ «{name}» ذخیره شد.")

    @cmd("ابری دریافت", args=True)
    async def c_cloud_get(event, arg):
        name = arg.strip().lower()
        item = store["cloud"].get(name)
        if not item:
            return await say(event, "❌ پیدا نشد. «.ابری لیست»")
        msg = await C().get_messages("me", ids=item["id"])
        if not msg:
            store["cloud"].pop(name, None)
            store.save()
            return await say(event, "❌ پیام اصلی در Saved Messages حذف شده است.")
        await C().send_message(event.chat_id, msg)
        await event.delete()

    @cmd("ابری حذف", args=True)
    async def c_cloud_del(event, arg):
        item = store["cloud"].pop(arg.strip().lower(), None)
        store.save()
        if item:
            try:
                await C().delete_messages("me", item["id"])
            except Exception:
                pass
        await say(event, "✅ حذف شد." if item else "❌ پیدا نشد.")

    @cmd("ابری لیست")
    async def c_cloud_list(event, arg):
        names = list(store["cloud"])
        await say(event, "☁️ ابری:\n" + ("\n".join(f"• {n}" for n in names) if names else "—"))

    @cmd("ابری پاکسازی")
    async def c_cloud_clear(event, arg):
        ids = [v["id"] for v in store["cloud"].values()]
        store["cloud"] = {}
        store.save()
        if ids:
            try:
                await C().delete_messages("me", ids)
            except Exception:
                pass
        await say(event, f"🧹 {len(ids)} مورد پاک شد.")

    @cmd("ابری پشتیبان")
    async def c_cloud_backup(event, arg):
        data = json.dumps(store["cloud"], ensure_ascii=False, indent=2).encode()
        bio = io.BytesIO(data)
        bio.name = "cloud_backup.json"
        await C().send_file(event.chat_id, bio, caption="☁️ پشتیبان ابری")
        await event.delete()

    cmd("آماده افزودن", args=True)(m.c_macro_add)
    cmd("آماده حذف", args=True)(m.c_macro_del)
    cmd("آماده لیست")(m.c_macro_list)
    cmd("آماده", args=True)(m.c_macro_use)

    # ═════════════════════ ۸. ابزار ═════════════════════
    @cmd("مورس", args=True)
    async def c_morse(event, arg):
        t = (await m.text_arg(event, arg)).strip()
        if not t:
            return await say(event, "❌ متن بده.")
        if re.fullmatch(r"[.\-/\s]+", t):
            await say(event, "📡 " + morse_decode(t))
        else:
            await say(event, "📡 " + morse_encode(t))

    @cmd("به حروف", args=True)
    async def c_words(event, arg):
        t = m.norm((await m.text_arg(event, arg)).strip()).replace(",", "").replace("٬", "")
        if not re.fullmatch(r"-?\d{1,18}", t):
            return await say(event, "❌ مثال: .به حروف 1250")
        try:
            await say(event, "🔤 " + num_to_words(int(t)))
        except ValueError as e:
            await say(event, f"❌ {e}")

    @cmd("تقویم", args=True)
    async def c_calendar(event, arg):
        now = datetime.now(TZ)
        if jdatetime and "میلادی" not in arg:
            j = jdatetime.datetime.fromgregorian(datetime=now)
            first = jdatetime.date(j.year, j.month, 1)
            days = 0
            for d in range(29, 32):
                try:
                    jdatetime.date(j.year, j.month, d)
                    days = d
                except ValueError:
                    break
            lines = [f"{j.strftime('%B')} {j.year}".center(21), "ش  ی  د  س  چ  پ  ج"]
            cells = ["   "] * first.weekday()  # در jdatetime شنبه = ۰
            for d in range(1, days + 1):
                cells.append(f"{d:2d}" + ("*" if d == j.day else " "))
                if len(cells) == 7:
                    lines.append("".join(cells).rstrip())
                    cells = []
            if cells:
                lines.append("".join(cells).rstrip())
            lines.append(f"\n* امروز: {j.strftime('%Y/%m/%d')}")
        else:
            lines = calendar.month(now.year, now.month).rstrip("\n").split("\n")
            lines.append(f"\nToday: {now.strftime('%Y-%m-%d')}")
        await say_code(event, "\n".join(lines))

    @cmd("کارت", args=True)
    async def c_card(event, arg):
        n = re.sub(r"\D", "", m.norm(await m.text_arg(event, arg)))
        if len(n) != 16:
            return await say(event, "❌ شمارهٔ کارت ۱۶ رقمی بده. مثال: .کارت 6037991234567890")
        bank = IR_BANKS.get(n[:6], "نامشخص")
        pretty = " ".join(n[i:i + 4] for i in range(0, 16, 4))
        await say(event, f"💳 {pretty}\nاعتبار (Luhn): {'✅ معتبر' if luhn_ok(n) else '❌ نامعتبر'}\n"
                         f"بانک: {bank}\n(نام بانک از روی ۶ رقم اول و تقریبی است)")

    @cmd("ویکیپدیا", args=True)
    async def c_wiki(event, arg):
        a = (await m.text_arg(event, arg)).strip()
        lang = "fa"
        mt = re.match(r"^(en|fa|ar|de|fr|es|ru|tr)\s+(.+)$", a, re.S)
        if mt:
            lang, a = mt.group(1), mt.group(2)
        if not a:
            return await say(event, "❌ مثال: .ویکیپدیا تهران  یا  .ویکیپدیا en Tehran")
        await say(event, "🔎 ...")

        def fetch():
            def summary(title):
                return _get_json(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/"
                                 f"{urllib.parse.quote(title.replace(' ', '_'))}")
            try:
                return summary(a)
            except Exception:
                res = _get_json(f"https://{lang}.wikipedia.org/w/api.php?action=opensearch&limit=1&format=json"
                                f"&search={urllib.parse.quote(a)}")
                if res and res[1]:
                    return summary(res[1][0])
                raise
        try:
            d = await run(fetch)
        except Exception:
            return await say(event, "❌ نتیجه‌ای پیدا نشد.")
        link = ((d.get("content_urls") or {}).get("desktop") or {}).get("page", "")
        await say(event, f"📚 {d.get('title', a)}\n\n{(d.get('extract') or '—')[:1500]}\n\n{link}")

    @cmd("گوگل", args=True)
    async def c_google(event, arg):
        q = (await m.text_arg(event, arg)).strip()
        if not q:
            return await say(event, "❌ عبارت بده.")
        link = "https://www.google.com/search?q=" + urllib.parse.quote(q)
        text = f"🔍 {q}\n{link}"
        try:
            d = await run(lambda: _get_json("https://api.duckduckgo.com/?format=json&no_html=1&skip_disambig=1&q="
                                           + urllib.parse.quote(q)))
            if d.get("AbstractText"):
                text = f"🔍 {q}\n\n{d['AbstractText'][:800]}\n\n{link}"
        except Exception:
            pass
        await say(event, text)

    @cmd("ریپورتی")
    async def c_reporti(event, arg):
        await say(event, "🔎 در حال بررسی با @SpamBot ...")
        try:
            async with C().conversation("SpamBot", timeout=20) as conv:
                await conv.send_message("/start")
                resp = await conv.get_response()
        except Exception as e:
            return await say(event, f"❌ پاسخی از @SpamBot نگرفتم: {type(e).__name__}")
        await say(event, f"🤖 @SpamBot:\n\n{resp.raw_text[:1500]}")

    @cmd("تکرار", args=True)
    async def c_repeat(event, arg):
        mt = re.match(r"^(\d{1,2})\s+(.+)$", m.norm(arg.strip()), re.S)
        if not mt or not 1 <= int(mt.group(1)) <= 10:
            return await say(event, "❌ مثال: .تکرار 3 سلام  (حداکثر ۱۰ بار)")
        n, text = int(mt.group(1)), mt.group(2)
        await event.delete()
        for _ in range(n):
            await C().send_message(event.chat_id, text, parse_mode=None)
            await asyncio.sleep(1.2)

    @cmd("ارسال پیام", args=True)
    async def c_send_msg(event, arg):
        if "|" not in arg:
            return await say(event, "❌ مثال: .ارسال پیام @user | سلام")
        who, text = [x.strip() for x in arg.split("|", 1)]
        if not who or not text:
            return await say(event, "❌ مثال: .ارسال پیام @user | سلام")
        target = await C().get_entity(int(who) if who.lstrip("-").isdigit() else who.lstrip("@"))
        await C().send_message(target, text, parse_mode=None)
        await say(event, f"✅ برای {m.display(target)} ارسال شد.")

    @cmd("دریافت کاور")
    async def c_cover(event, arg):
        r = await event.get_reply_message()
        if not r or not r.media:
            return await say(event, "❌ روی یک آهنگ ریپلای کن.")
        data = await C().download_media(r, bytes, thumb=-1)
        if not data:
            return await say(event, "❌ این فایل کاور ندارد.")
        bio = io.BytesIO(data)
        bio.name = "cover.jpg"
        await C().send_file(event.chat_id, bio, caption="🖼 کاور", reply_to=r.id)
        await event.delete()

    # ── تبدیل رسانه ──
    async def _ffmpeg(*args):
        proc = await asyncio.create_subprocess_exec("ffmpeg", "-y", "-loglevel", "error", *args,
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        _, err = await asyncio.wait_for(proc.communicate(), timeout=240)
        if proc.returncode != 0:
            raise RuntimeError((err or b"").decode(errors="replace")[:200] or "ffmpeg failed")

    @cmd("به استیکر")
    async def c_to_sticker(event, arg):
        if Image is None:
            return await say(event, "❌ نیاز به Pillow: pip install Pillow")
        r = await event.get_reply_message()
        if not r or not (r.photo or r.document):
            return await say(event, "❌ روی یک عکس ریپلای کن.")
        raw = await C().download_media(r, bytes)
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        im.thumbnail((512, 512))
        bio = io.BytesIO()
        im.save(bio, "WEBP")
        bio.seek(0)
        bio.name = "sticker.webp"
        await C().send_file(event.chat_id, bio, reply_to=r.id,
                            attributes=[types.DocumentAttributeSticker(alt="🙂", stickerset=types.InputStickerSetEmpty())])
        await event.delete()

    @cmd("به تصویر")
    async def c_to_image(event, arg):
        if Image is None:
            return await say(event, "❌ نیاز به Pillow: pip install Pillow")
        r = await event.get_reply_message()
        if not r or not (r.sticker or r.document):
            return await say(event, "❌ روی یک استیکر/تصویر ریپلای کن.")
        raw = await C().download_media(r, bytes)
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        bio = io.BytesIO()
        im.save(bio, "PNG")
        bio.seek(0)
        bio.name = "image.png"
        await C().send_file(event.chat_id, bio, reply_to=r.id, force_document=False)
        await event.delete()

    @cmd("به ویدیو سلفی")
    async def c_to_round(event, arg):
        r = await event.get_reply_message()
        if not r or not (r.video or r.gif or r.document):
            return await say(event, "❌ روی یک ویدیو ریپلای کن.")
        await say(event, "⏳ در حال تبدیل ...")
        with tempfile.TemporaryDirectory() as td:
            src = await C().download_media(r, file=td + "/in")
            out = str(Path(td) / "round.mp4")
            await _ffmpeg("-i", src, "-t", "60", "-vf", "crop='min(iw,ih)':'min(iw,ih)',scale=384:384",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", out)
            await C().send_file(event.chat_id, out, video_note=True, reply_to=r.id)
        await event.delete()

    @cmd("به گیف")
    async def c_to_gif(event, arg):
        r = await event.get_reply_message()
        if not r or not (r.video or r.gif or r.document):
            return await say(event, "❌ روی یک ویدیو ریپلای کن.")
        await say(event, "⏳ در حال تبدیل ...")
        with tempfile.TemporaryDirectory() as td:
            src = await C().download_media(r, file=td + "/in")
            out = str(Path(td) / "anim.mp4")
            await _ffmpeg("-i", src, "-t", "15", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", out)
            await C().send_file(event.chat_id, out, reply_to=r.id,
                                attributes=[types.DocumentAttributeAnimated()])
        await event.delete()

    # ── فونت ساعت ──
    @cmd("فونت لیست")
    async def c_font_list(event, arg):
        lines = ["🔠 فونت‌های ساعت (.فونت نام):"]
        for fa_name, key in m.FONT_ALIASES.items():
            lines.append(f"{fa_name}: {m.clock_text(key)}")
        await say(event, "\n".join(lines))

    # ═════════════════════ ثبت هندلرها ═════════════════════
    c = C()
    c.add_event_handler(on_out2, events.NewMessage(outgoing=True))
    c.add_event_handler(on_incoming2, events.NewMessage(incoming=True))
    c.add_event_handler(on_pv2, events.NewMessage(incoming=True, func=lambda e: e.is_private))
    c.add_event_handler(on_group2, events.NewMessage(incoming=True, func=lambda e: e.is_group))
    c.add_event_handler(on_action, events.UserUpdate())
    c.add_event_handler(on_chat_action2, events.ChatAction())
    log.info("extras2 loaded")
