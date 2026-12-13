#!/usr/bin/env python3
"""TOP TOPY SELF v4 - personal Telegram userbot (Telethon).

All commands are Persian and start with "." (e.g. .پنل). You type them in any
chat and the message is edited into the result. Only YOUR account can trigger them.
"""
import ast
import asyncio
import base64
import hashlib
import io
import json
import logging
import operator as op
import os
import random
import re
import secrets
import string
import time
from collections import Counter, OrderedDict, defaultdict, deque
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import runtime_support
from runtime_support import runtime_active, migrate_switches, detect_message_locks, purge_group_cache, confirmation
from telethon import TelegramClient, events, functions, types
from telethon.errors import FloodWaitError
from telethon.sessions import StringSession

try:
    import jdatetime
except ImportError:
    jdatetime = None
try:
    from deep_translator import GoogleTranslator
except ImportError:
    GoogleTranslator = None

API_ID = int(os.environ.get("API_ID") or "0")
API_HASH = os.environ.get("API_HASH") or ("0" * 32)
SESSION = os.getenv("SESSION_NAME", "topy_self")
SESSION_STRING = os.getenv("SESSION_STRING", "").strip()  # for Railway / headless deploy
TZ = ZoneInfo(os.getenv("TIMEZONE", "Asia/Tehran"))
# تمام دستورات بدون نقطه هستند (پیشفرض خالی). در صورت نیاز میشود با
# متغیر محیطی PREFIX یا دستور «تنظیم علامت» علامت دلخواه تنظیم کرد.
PREFIX = os.getenv("PREFIX", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
BOT_USERNAME = os.getenv("BOT_USERNAME", "").lstrip("@")
DATA = Path(os.getenv("DATA_DIR", "data"))
CACHE_DIR = DATA / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
VERSION = "6.0"
MAX_MEDIA = 15 * 1024 * 1024
MAX_CACHE = 3000
MIN_SCHEDULE_SECS = 300

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("topy")

client: TelegramClient = None  # created in main()
ME = None
STATS = {"start": time.time(), "commands": 0, "autoreplies": 0}

# ── فحش خودکار (از fosh.txt) ──
_CURSE_FALLBACK = []   # بدون متن پیش‌فرض: فقط fosh.txt یا «افزودن فحش» خودت
_CURSE_FILE = Path(__file__).resolve().parent / "fosh.txt"


def load_curses():
    # Insult corpus is not shipped. Auto-insult stays off.
    return []


CURSES = load_curses()
# rate-limit state: uid -> count of curses sent; uid -> rest_until timestamp
enemy_curse_sent: dict = {}
enemy_curse_rest: dict = {}
enemy_msg_count: dict = {}  # uid -> message count since last curse cycle

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
BOLD_DIGITS = str.maketrans("0123456789", "𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗")

CLOCK_FONTS = {
    "fa": FA_DIGITS,
    "bold": BOLD_DIGITS,
    "circle": str.maketrans("0123456789", "⓪①②③④⑤⑥⑦⑧⑨"),
    "dcircle": str.maketrans("0123456789", "⓿➊➋➌➍➎➏➐➑➒"),
    "double": str.maketrans("0123456789", "𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡"),
    "mono": str.maketrans("0123456789", "𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿"),
    "sans": str.maketrans("0123456789", "𝟢𝟣𝟤𝟥𝟦𝟧𝟨𝟩𝟪𝟫"),
    "sansbold": str.maketrans("0123456789", "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"),
    "super": str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"),
    "sub": str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"),
    "full": str.maketrans("0123456789", "０１２３４５６７８９"),
    "ar": str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"),
}
CLOCK_FONTS["negative_circle"] = {**{ord(str(d)): chr(0x2775 + d) for d in range(1, 10)}, ord("0"): "\u24FF"}
CLOCK_FONTS["parenthesized"] = {**{ord(str(d)): chr(0x2473 + d) for d in range(1, 10)}, ord("0"): "(0)"}
CLOCK_FONTS["double_circle"] = {ord(str(d)): "⓪①②③④⑤⑥⑦⑧⑨"[d] + "\u20DD" for d in range(10)}
# فونت‌های اضافه‌شده از لاگ پنل SELF2017m (صفحهٔ ۵؛ هر رقم حداکثر ۴ نویسه تا regex ساعت بشکند)
CLOCK_FONTS["brahmi"] = {ord(str(d)): chr(0x11066 + d) for d in range(10)}
CLOCK_FONTS["gurmukhi"] = {ord(str(d)): c for d, c in enumerate("੦౹੨੩੪੫੬Դ੮੧")}
CLOCK_FONTS["tibetan"] = {ord(str(d)): str(d) + "\u0F19\u0F87" for d in range(10)}
_ZALGO = ["\u0328\u0339", "\u0301\u0315", "\u0342\u0311", "\u0302\u0303", "\u036E\u0312",
          "\u0353", "\u0357\u035B", "\u036F\u0312", "\u0346\u0310", "\u0349\u036C"]
CLOCK_FONTS["zalgo"] = {ord(str(d)): str(d) + _ZALGO[d] for d in range(10)}
CLOCK_FONTS["mixfull"] = {ord(str(d)): c for d, c in enumerate(["0\u0317\u0305", "𝟙", "ϩ", "Ӡ", "4", "5", "6", "7", "8", "९"])}
CLOCK_FONTS["javanese"] = {ord(str(d)): chr(0xA960 + d) for d in range(10)}
CLOCK_FONTS["cuneiform"] = {**{ord(str(d)): chr(0x12414 + d) for d in range(1, 10)}, ord("0"): "٠"}
FONT_ALIASES = {
    "دایره منفی": "negative_circle", "پرانتزی": "parenthesized", "دایره دوگانه": "double_circle",
    "فارسی": "fa", "انگلیسی": "en", "بولد": "bold", "دایره": "circle", "دایره سیاه": "dcircle",
    "دوخطی": "double", "مونو": "mono", "سنس": "sans", "سنس بولد": "sansbold",
    "بالانویس": "super", "زیرنویس": "sub", "عریض": "full", "عربی": "ar",
}
FONT_ALIASES.update({
    "براهمی": "brahmi", "گورمخی": "gurmukhi", "تبتی": "tibetan", "ژولیده": "zalgo",
    "ترکیبی": "mixfull", "جاوه ای": "javanese", "جاوهای": "javanese", "میخی": "cuneiform",
})
_NORM = {"ي": "ی", "ك": "ک", "ۀ": "ه", "\u200c": " "}
_NORM.update({c: str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")})
_NORM.update({c: str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")})
NORM_MAP = str.maketrans(_NORM)


def norm(s: str) -> str:
    """Normalize Arabic letter variants, half-spaces and digits (1:1 char mapping)."""
    return s.translate(NORM_MAP)


# ───────────────────────── settings store (JSON file or PostgreSQL) ─────────────────────────
class Store:
    """Persistent settings.

    - If DATABASE_URL is set (Railway Postgres), data is stored in a single JSONB row.
    - Otherwise falls back to data/settings.json (local / volume).
    API stays the same: store[key], store.get(), store.save(), store.d
    """
    DEFAULTS = {
        "self_on": True,
        "self_public": True,
        "self_off_chats": [],
        "title_on": False, "title_tpl": "{time}", "orig_name": None,
        "bio_on": False, "bio_tpl": "{time}", "orig_bio": None,
        "font": "fa", "ampm": False, "random_clock": False,
        # منطق ساعت به سبک ONYX: ساعت در نام خانوادگی / «ساعت | تاریخ | بیو»
        "clock_mode": "onyx", "name_time": True, "bio_time": True, "bio_date": True,
        "orig_last": None, "rot_random": False,
        "rot_on": False, "rot_names": [], "rot_bios": [], "rot_idx": 0, "rot_mins": 30, "rot_next": 0, "rot_every": 5,
        "dn_on": False, "day_name": "", "night_name": "", "day_bio": "", "night_bio": "",
        "day_start": 6, "night_start": 18,
        "stay_online": False, "online_status": False,
        "autoreply": False, "auto_text": "", "replies": {},
        "secretary": False, "sec_text": "",
        "savedelete": False, "saveedit": False, "savemedia": False,
        "reactions": {}, "reaction_all": "", "auto_emoji": False,
        "blacklist": [], "block_blacklisted": False, "muted": [], "special": [],
        # فحش خودکار به دشمنان (لیست سیاه)
        "curse_enabled": False,
        "curse_rate": 1,            # هر N پیام دشمن یک دور فحش
        "curse_consecutive": 1,     # چند فحش پشت‌سرهم در هر دور
        "curse_reply": True,        # ریپلای روی پیام دشمن
        "curse_delete": True,       # حذف پیام دشمن بعد از فحش (رفتار قبلی لیست سیاه)
        "antispam": False, "anti_spam": False, "pvlock": False,
        "pv_text": "این پیوی برای افراد ناشناس قفل است.", "pv_ok": [],
        # Advanced PV locks (20 types)
        "locks": {
            "text": False, "forward": False, "fa": False, "en": False,
            "photo": False, "sticker": False, "premium_emoji": False, "gif": False,
            "video": False, "video_note": False, "audio": False, "voice": False,
            "file": False, "contact": False, "username": False, "button": False,
            "location": False, "link": False, "mention": False,
        },
        "chat_locks": {}, "lock_mode": "all",  # "all" = global for all PVs, later can be per-chat
        "filter_links": False, "linkfilter": False, "wordfilter": False,
        "blockwords": [], "mod_chats": [],
        "autodel": False, "auto_delete": False, "autodel_secs": 30,
        "sched_on": True, "schedules": [], "reminders": [], "notes": [], "macros": {},
        # UI / style
        "style": "classic", "lang": "fa",
        "about_on": False, "title_clock": False, "anti_login": False,
        "love_on": False,
        "love_texts": [],
        "save_profile": False,
        "alarms": [],
        "sec_smart": False,
        "sec_off": False,
        "auto_approve": False,
        "comment_on": False, "banner_on": False, "warning_on": False, "birthday_on": False,
        "typing_public": False, "pv_silence": False, "read_reaction": False,
        # per-user features
        "watched": [],          # نظارت
        "watch_online": True,   # گزارش آنلاین شدن
        "watch_read": False,    # گزارش خواندن پیام (سخت‌تر)
        "watch_log": {},        # uid -> list of recent events (limited)
        # کلیدهایی که پیشتر فقط توسط extras2/extras3 اضافه میشدند؛ اکنون پیشفرض هستند
        # تا خطای KeyError: 'realms' / 'watch_cfg' در وضعیت سلف و نظارت رخ ندهد.
        "realms": {}, "watch_cfg": {}, "react_chats": [], "react_emoji": "👍",
        "typing_users": [], "typing_users_global": [], "typing_chats": [],
        "typing_pvs": False, "typing_groups": False,
        "whitelist": [],        # لیست سفید
        "story_auto": False,    # ذخیره خودکار استوری
        "story_dest": None,     # chat id for auto-save stories
        "countdowns": {},       # name -> unix timestamp
        "binds": {},            # custom command aliases
        "timed_titles": [],     # [{hhmm, name, bio}] scheduled profile slots
        "member_log_chats": [], # channel/group ids to log joins/leaves
        "member_log_dest": None,
        "save_ttl": False,      # save self-destruct / timed messages when possible
        "ttl_dest": None,
        "love_users": [],       # تنظیم عشق
        "birthdays": {},        # uid -> "YYYY-MM-DD" or text
        "user_saves": {},       # last saved msgs count etc
        "expire_at": 0,
        "expire_warned": 0,
        # سیستم لایسنس / لاگین (مشابه سلف‌بات‌های تجاری)
        "license_codes": {},      # code -> {days, created, used_by, used_at, note}
        "license_bound": None,    # user_id احراز هویت‌شده
        "license_activated_at": 0,
        "support_user": "",       # یوزرنیم پشتیبانی بدون @
        "channel_user": "",       # کانال رسمی بدون @
        "product_name": "TOP TOPY SELF",
        # فروش / پرداخت (مثل Onyx)
        "payment_card": "",           # شماره کارت
        "payment_card_owner": "",     # نام صاحب کارت
        "payment_amount": "70 هزار تومان",       # مبلغ خرید اولیه
        "payment_amount_renew": "50 هزار تومان", # مبلغ تمدید
        "payment_auto_activate": True,  # بعد از تایید ادمین خودکار فعال/تمدید شود
        "pending_payments": {},       # uid -> {kind, photos, step, ...}
    }

    def __init__(self, path=None):
        self.path = path or (DATA / "settings.json")
        self.d = json.loads(json.dumps(self.DEFAULTS))
        self._pg = None          # psycopg connection (or None)
        self._use_pg = False
        self._db_url = (os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or "").strip()

        self._ukey = os.getenv("STORE_KEY", "").strip()      # سلف هاست‌شده: تنظیمات در دیتابیس مشترک (کلید u<uid>)
        if self._ukey:
            import db as _dbm
            self._cdb = _dbm.get()
            self.d.update(self._cdb.get("usettings", self._ukey, {}) or {})
        elif self._db_url:
            self._init_postgres()
        else:
            self._load_json()

        # migrate locks (safety for old dumps)
        if "locks" not in self.d or not isinstance(self.d.get("locks"), dict):
            self.d["locks"] = {
                "text": False, "forward": False, "fa": False, "en": False,
                "photo": False, "sticker": False, "premium_emoji": False, "gif": False,
                "video": False, "video_note": False, "audio": False, "voice": False,
                "file": False, "contact": False, "username": False, "button": False,
                "location": False, "link": False, "mention": False,
            }

        # migrate broken/old dumps: every container setting must keep its type.
        # A frozen dump may contain "realms": null / "blacklist": null — that
        # used to surface as KeyError: 'realms' / AttributeError in «وضعیت سلف»,
        # «نظارت» and in user-list commands (store.setdefault returns None for
        # an existing null key). Normalize all dict/list defaults by type.
        for _k, _dv in self.DEFAULTS.items():
            if isinstance(_dv, dict) and not isinstance(self.d.get(_k), dict):
                self.d[_k] = {}
            elif isinstance(_dv, list) and not isinstance(self.d.get(_k), list):
                self.d[_k] = []
        # extras modules register their own keys later; cover the ones that
        # historically arrived as null in old dumps as well.
        for _k in ("realms", "watch_cfg"):
            if not isinstance(self.d.get(_k), dict):
                self.d[_k] = {}
        for _k in ("react_chats", "typing_users", "typing_users_global", "typing_chats"):
            if not isinstance(self.d.get(_k), list):
                self.d[_k] = []

    def ensure_defaults(self, defaults):
        """Add missing keys AND repair keys whose type was corrupted by an old dump.

        Old frozen dumps may contain ``null``/a wrong scalar where a dict/list is
        expected (e.g. ``"realms": null``, ``"enemy": 42``), or a dict that is
        missing its nested keys (e.g. ``"enemy": {}`` without ``all``/``pv``/
        ``here``). The old ``if k not in store.d`` check let those through and
        later crashed with ``KeyError: 'all'`` / ``KeyError: 'here'``.

        Dict defaults are now deep-filled: existing user values are preserved,
        only missing nested keys are added (with the correct type).
        """
        for k, v in defaults.items():
            if isinstance(v, dict):
                cur = self.d.get(k)
                if not isinstance(cur, dict):
                    cur = {}
                stack = [(cur, v)]
                while stack:
                    target, template = stack.pop()
                    for sk, sv in template.items():
                        if isinstance(sv, dict):
                            if not isinstance(target.get(sk), dict):
                                target[sk] = {}
                            stack.append((target[sk], sv))
                        elif isinstance(sv, list):
                            if not isinstance(target.get(sk), list):
                                target[sk] = []
                        elif sk not in target or target[sk] is None:
                            target[sk] = json.loads(json.dumps(sv))
                self.d[k] = cur
            elif isinstance(v, list):
                if not isinstance(self.d.get(k), list):
                    self.d[k] = []
            elif k not in self.d or self.d[k] is None:
                self.d[k] = json.loads(json.dumps(v))

    # ─── PostgreSQL backend ───────────────────────────────────────
    def _init_postgres(self):
        try:
            import psycopg
            from psycopg.rows import dict_row
            # Railway / Heroku sometimes give postgres:// which psycopg prefers as postgresql://
            url = self._db_url
            if url.startswith("postgres://"):
                url = "postgresql://" + url[len("postgres://"):]
            self._pg = psycopg.connect(url, autocommit=True, row_factory=dict_row)
            self._use_pg = True
            with self._pg.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS settings (
                        id   SMALLINT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
                        data JSONB NOT NULL DEFAULT '{}'::jsonb,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                """)
                cur.execute("SELECT data FROM settings WHERE id = 1")
                row = cur.fetchone()
                if row and row.get("data"):
                    raw = row["data"]
                    if isinstance(raw, str):
                        raw = json.loads(raw)
                    self.d.update(raw)
                    log.info("Settings loaded from PostgreSQL")
                else:
                    # first run: try migrate from local JSON then insert
                    if self.path.exists():
                        try:
                            old = json.loads(self.path.read_text(encoding="utf-8"))
                            self.d.update(old)
                            log.info("Migrated settings.json → PostgreSQL")
                        except Exception as e:
                            log.warning("Could not migrate JSON: %s", e)
                    cur.execute(
                        "INSERT INTO settings (id, data) VALUES (1, %s::jsonb) "
                        "ON CONFLICT (id) DO NOTHING",
                        (json.dumps(self.d, ensure_ascii=False),),
                    )
                    log.info("Initialized settings row in PostgreSQL")
        except Exception as e:
            log.error("PostgreSQL init failed (%s) — falling back to JSON file", e)
            self._use_pg = False
            self._pg = None
            self._load_json()

    def _load_json(self):
        if self.path.exists():
            try:
                self.d.update(json.loads(self.path.read_text(encoding="utf-8")))
                log.info("Settings loaded from %s", self.path)
            except Exception as e:
                log.warning("Failed to read %s: %s", self.path, e)

    # ─── public API (unchanged) ───────────────────────────────────
    def __getitem__(self, k):
        return self.d[k]

    def __setitem__(self, k, v):
        self.d[k] = v
        self.save()

    def get(self, k, default=None):
        return self.d.get(k, default)

    def setdefault(self, k, default=None):
        if k not in self.d:
            self.d[k] = default
            self.save()
        return self.d[k]

    def _reconnect(self):
        """Try to re-open the Postgres connection after a failure."""
        if not self._db_url:
            return False
        try:
            if self._pg is not None:
                try:
                    self._pg.close()
                except Exception:
                    pass
            import psycopg
            from psycopg.rows import dict_row
            url = self._db_url
            if url.startswith("postgres://"):
                url = "postgresql://" + url[len("postgres://"):]
            self._pg = psycopg.connect(url, autocommit=True, row_factory=dict_row)
            self._use_pg = True
            log.info("PostgreSQL reconnected")
            return True
        except Exception as e:
            log.error("PostgreSQL reconnect failed: %s", e)
            self._use_pg = False
            self._pg = None
            return False

    def save(self):
        """Persist the whole settings dict.

        With DATABASE_URL → single JSONB row in table `settings`.
        Without it (or on failure) → data/settings.json.
        """
        if self._ukey:
            try:
                self._cdb.put("usettings", self._ukey, self.d)
            except Exception as e:
                log.error("shared settings save failed: %s", e)
            return
        payload = json.dumps(self.d, ensure_ascii=False)
        if self._use_pg:
            for attempt in range(2):
                try:
                    if self._pg is None and not self._reconnect():
                        break
                    with self._pg.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO settings (id, data, updated_at)
                            VALUES (1, %s::jsonb, NOW())
                            ON CONFLICT (id) DO UPDATE
                            SET data = EXCLUDED.data, updated_at = NOW()
                            """,
                            (payload,),
                        )
                    return
                except Exception as e:
                    log.error("Postgres save failed (try %s): %s", attempt + 1, e)
                    self._reconnect()
            log.warning("Falling back to JSON after Postgres errors")
        # JSON fallback
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.d, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)
        except Exception as e:
            log.error("JSON save failed: %s", e)

    def backend(self) -> str:
        return "postgresql" if self._use_pg else "json"

    def close(self):
        if self._pg is not None:
            try:
                self._pg.close()
            except Exception:
                pass
            self._pg = None


store = Store()
migrate_switches(store)



# ───────────────────────── helpers ─────────────────────────
def is_active(chat_id=None) -> bool:
    """سلف فعال است؟ اگر chat_id داده شود، خاموشی همان چت هم بررسی می‌شود."""
    return runtime_active(store, chat_id)


_font_state = {"cur": None}


def roll_random_font():
    """فونت تصادفی ساعت (هر دقیقه یک‌بار عوض می‌شود)."""
    _font_state["cur"] = random.choice(list(CLOCK_FONTS) + ["en"])


def _active_font() -> str:
    """فونتی که همین لحظه برای ساعت استفاده میشود (تصادفی یا ذخیرهشده)."""
    if store.get("random_clock"):
        if _font_state["cur"] is None:
            roll_random_font()
        return _font_state["cur"]
    return store.get("font") or "fa"


def clock_text(font=None) -> str:
    now = datetime.now(TZ)
    s = now.strftime("%I:%M %p" if store["ampm"] else "%H:%M")
    font = font or _active_font()
    tr = CLOCK_FONTS.get(font)
    if tr:
        s = s.translate(tr)
    return s


def _fa_digits(s: str) -> str:
    """همان فونت ساعت دقیقاً روی اعداد تاریخ/متغیرها هم اعمال میشود."""
    tr = CLOCK_FONTS.get(_active_font())
    return s.translate(tr) if tr else s


def date_text(kind="g") -> str:
    """kind: g=gregorian, j=jalali"""
    now = datetime.now(TZ)
    if kind == "j" and jdatetime:
        j = jdatetime.datetime.fromgregorian(datetime=now)
        s = j.strftime("%Y/%m/%d")
    else:
        s = now.strftime("%Y-%m-%d")
    return _fa_digits(s)


def weekday_text() -> str:
    now = datetime.now(TZ)
    names_fa = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
    # Python: Monday=0
    if store.get("lang", "fa") == "fa" or store.get("font") == "fa":
        return names_fa[now.weekday()]
    return now.strftime("%A")


def countdown_text(name: str) -> str:
    cds = store.get("countdowns") or {}
    ts = cds.get(name)
    if not ts:
        return "—"
    left = int(ts - time.time())
    if left <= 0:
        return "۰" if store.get("font") == "fa" else "0"
    d, rem = divmod(left, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    if d > 0:
        txt = f"{d}d {h:02d}:{m:02d}"
    else:
        txt = f"{h:02d}:{m:02d}:{s:02d}"
    return _fa_digits(txt)


def render(tpl: str) -> str:
    if not tpl:
        return ""
    out = tpl
    out = out.replace("{time}", clock_text())
    out = out.replace("{date}", date_text("g"))
    out = out.replace("{jdate}", date_text("j"))
    out = out.replace("{weekday}", weekday_text())
    out = out.replace("{uptime}", uptime_text())
    # {cd:name} or {countdown:name}
    def _cd_sub(m):
        return countdown_text(m.group(1).strip())
    out = re.sub(r"\{cd:([^}]+)\}", _cd_sub, out)
    out = re.sub(r"\{countdown:([^}]+)\}", _cd_sub, out)
    return out


def uptime_text() -> str:
    s = int(time.time() - STATS["start"])
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{d}d {h}h {m}m {s}s"


def about_text() -> str:
    backend = store.backend() if hasattr(store, "backend") else "json"
    return (f"🤖 TOP TOPY SELF v{VERSION}\n⏳ آپتایم: {uptime_text()}\n"
            f"💾 ذخیره‌سازی: {backend}\n"
            f"⌨️ دستورهای اجراشده: {STATS['commands']}\n"
            f"💬 پاسخ خودکار داده‌شده: {STATS['autoreplies']}\n"
            f"🧠 پیام‌های کش‌شده: {len(MSG_CACHE)}\n"
            f"🚫 لیست سیاه: {len(store['blacklist'])} | 🔇 میوت: {len(store['muted'])}\n"
            f"⏱ زمانبندی: {len(store['schedules'])} | ⏰ یادآور: {len(store['reminders'])} | "
            f"📒 یادداشت: {len(store['notes'])}")


def notice(title: str, **fields) -> str:
    """قالب واحد اعلانها: ❈ عنوان  ( کلید : مقدار | ... ) — بولد، بدون ایموجی تزئینی.

    مثال:
        notice("پیام حذف شده در پیوی کاربر", ارسال_کننده="VOID - 8857932913",
               متن="فردا کال میای؟", **{"زمان ارسال پیام": "22:16:24 2026/11/28"})
    """
    parts = []
    for k, v in fields.items():
        if v is None or v == "":
            continue
        parts.append(f"{k} : {v}")
    head = f"❈ {title}"
    return head + (f"  ( {' | '.join(parts)} )" if parts else "")


def _msg_time(item: dict) -> str:
    """زمان ارسال پیام کششده به شکل HH:MM:SS YYYY/MM/DD."""
    t = item.get("time")
    if t:
        return t
    d = item.get("date")
    if isinstance(d, datetime):
        try:
            return d.astimezone(TZ).strftime("%H:%M:%S %Y/%m/%d")
        except Exception:
            return d.strftime("%H:%M:%S %Y/%m/%d")
    return datetime.now(TZ).strftime("%H:%M:%S %Y/%m/%d")


def _quote(text: str, limit: int = 900) -> str:
    """متن پیام را داخل بلوک نقل‌قول تلگرام می‌گذارد (هر خط با «> »)."""
    body = (text or "—").strip() or "—"
    if len(body) > limit:
        body = body[:limit] + " …"
    return "\n".join("> " + ln for ln in body.splitlines() or ["—"])


def deleted_notice(item: dict, where: str = "پیوی کاربر") -> str:
    """متن اعلان پیام حذف‌شده — چندخطی با بلوک نقل‌قول.

    Fixed: خروجی قبلی همه‌چیز را در یک خط به هم می‌چسباند
    («… ( نام - آیدی ) متن :… زمان ارسال پیام :…»), در نتیجه در تلگرام
    عملاً ناخوانا بود. الگوی مرجع عنوان را در خط اول، متن پیام را داخل
    بلوک نقل‌قول (» برای هر خط) و زمان ارسال را در خط آخر می‌گذارد.
    """
    who = f"{item.get('name') or '—'} - {item.get('uid') or '—'}"
    return (f"❈ پیام حذف شده در {where}  ( {who} )\n"
            f"{_quote(item.get('text'))}\n"
            f"❈ زمان ارسال پیام  ( {_msg_time(item)} )")


def edited_notice(item: dict, new_text: str, where: str = "پیوی کاربر") -> str:
    """متن اعلان ویرایش: قبل و بعد پیام، هر کدام در بلوک نقل‌قول."""
    who = f"{item.get('name') or '—'} - {item.get('uid') or '—'}"
    return (f"❈ پیام ویرایش شده در {where}  ( {who} )\n"
            f"❈ متن قبل :\n{_quote(item.get('text'))}\n"
            f"❈ متن بعد :\n{_quote(new_text)}\n"
            f"❈ زمان ارسال پیام  ( {_msg_time(item)} )")


def _bold_entities(text: str):
    """پاسخ‌های ربات همیشه بولد + ایتالیک و هماهنگ با تم ربات می‌شوند (بدون تغییر متن)."""
    from telethon.tl.types import MessageEntityBold, MessageEntityItalic
    if not text:
        return None
    length = len(text.encode("utf-16-le")) // 2
    return [
        MessageEntityBold(offset=0, length=length),
        MessageEntityItalic(offset=0, length=length),
    ]


# استایل‌های مجاز برای say(..., style=...) — «plain» پیش‌فرض است و هم بولد هم ایتالیک اعمال می‌شود.
_SAY_STYLES = {"bold", "italic", "strike", "underline", "code", "pre", "spoiler", "plain", "bold_italic"}


def _styled_entities(text: str, style: str = "plain"):
    """entity متناسب با استایل خواسته‌شده؛ None یعنی ارسال بدون entity.
    plain / bold_italic → هم بولد هم ایتالیک (خروجی‌های عادی).
    """
    if not text:
        return None
    from telethon.tl.types import (MessageEntityBold, MessageEntityCode, MessageEntityItalic,
                                   MessageEntityPre, MessageEntitySpoiler,
                                   MessageEntityStrike, MessageEntityUnderline)
    length = len(text.encode("utf-16-le")) // 2
    if style in ("plain", "bold_italic"):
        return [
            MessageEntityBold(offset=0, length=length),
            MessageEntityItalic(offset=0, length=length),
        ]
    cls = {
        "bold": MessageEntityBold,
        "italic": MessageEntityItalic,
        "strike": MessageEntityStrike,
        "underline": MessageEntityUnderline,
        "code": MessageEntityCode,
        "spoiler": MessageEntitySpoiler,
    }.get(style)
    if cls is None:
        if style == "pre":
            return [MessageEntityPre(offset=0, length=length, language="")]
        return None
    return [cls(offset=0, length=length)]


async def say(event, text: str, style: str = "plain"):
    """ارسال پاسخ ربات با فونت بولد + ایتالیک (قالب ثابت ربات).

    style پیش‌فرض «plain» است و همزمان Bold و Italic اعمال می‌کند.
    سایر مقادیر: bold | italic | strike | underline | code | pre | spoiler | bold_italic
    مقدار ناشناخته به plain (بولد+ایتالیک) برمی‌گردد.
    """
    text = status_text(text)[:4000]
    style = (style or "plain").lower()
    if style not in _SAY_STYLES:
        style = "plain"
    entities = _styled_entities(text, style)
    try:
        await event.edit(text, parse_mode=None, formatting_entities=entities)
    except TypeError:
        # امضای event.edit در بعضی نسخه‌ها/رویدادها formatting_entities ندارد
        try:
            await event.edit(text, parse_mode=None)
        except Exception:
            log.debug("say fallback failed", exc_info=True)
    except Exception:
        # در برخی چت‌های محدودشده، entity می‌شود مشکل؛ متن سالم حفظ می‌شود
        await event.edit(text, parse_mode=None)


async def notify(text: str):
    try:
        text = text[:4000]
        await client.send_message("me", text, parse_mode=None, formatting_entities=_bold_entities(text))
    except Exception:
        log.warning("notify failed", exc_info=True)


def display(user) -> str:
    """Human-readable name for any Telethon entity OR input peer.

    Fixed: get_target()/get_peer() return InputPeerUser / InputPeerChat /
    InputPeerChannel (from get_input_sender()/get_input_chat()). Those objects
    expose ``user_id``/``chat_id``/``channel_id`` but have no ``.id``, so the old
    ``str(user.id)`` fallback raised
    ``AttributeError: 'InputPeerUser' object has no attribute 'id'`` in
    commands such as .منشن / .نظارت / .whois.
    """
    if user is None:
        return "?"
    name = " ".join(x for x in (getattr(user, "first_name", None), getattr(user, "last_name", None)) if x)
    if name:
        return name
    uname = getattr(user, "username", None)
    if uname:
        return uname
    uid = getattr(user, "id", None)
    if uid is None:
        try:
            from telethon import utils as _tu
            uid = _tu.get_peer_id(user)
        except Exception:
            for attr in ("user_id", "chat_id", "channel_id"):
                uid = getattr(user, attr, None)
                if uid is not None:
                    if attr == "chat_id":
                        uid = -uid
                    elif attr == "channel_id":
                        uid = -1000000000000 - uid
                    break
    return str(uid) if uid is not None else str(user)


_throttle = {}


def allowed(uid, key, secs) -> bool:
    now = time.time()
    k = (uid, key)
    if now - _throttle.get(k, 0) < secs:
        return False
    _throttle[k] = now
    return True


def get_random_curse() -> str:
    pool = list(CURSES) + list(store.get("insults") or [])
    return random.choice(pool) if pool else ""


async def handle_enemy_curse(event, uid: int):
    """Auto-insult is disabled in this build."""
    return


async def get_target(event):
    r = await event.get_reply_message()
    if r and r.sender_id:
        return r.sender_id, await r.get_input_sender()
    if event.is_private:
        return event.chat_id, await event.get_input_chat()
    return None, None


async def get_peer(event):
    """Like get_target, but falls back to the current chat of any type."""
    r = await event.get_reply_message()
    if r and r.sender_id:
        return r.sender_id, await r.get_input_sender()
    return event.chat_id, await event.get_input_chat()


async def text_arg(event, arg: str) -> str:
    if arg:
        return arg
    r = await event.get_reply_message()
    return (r.raw_text or "") if r else ""


_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
        ast.FloorDiv: op.floordiv, ast.Mod: op.mod, ast.Pow: op.pow, ast.USub: op.neg, ast.UAdd: op.pos}


def safe_calc(expr: str):
    expr = norm(expr).replace("^", "**").replace("×", "*").replace("÷", "/").replace("٫", ".")

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow):
                if abs(b) > 1000 or (isinstance(a, int) and isinstance(b, int) and b > 0
                                     and a.bit_length() * b > 20000):
                    raise ValueError("توان خیلی بزرگ است")
            return _OPS[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        raise ValueError("عبارت نامعتبر است")

    return ev(ast.parse(expr.strip(), mode="eval"))


UNITS = {"ثانیه": 1, "s": 1, "دقیقه": 60, "m": 60, "ساعت": 3600, "h": 3600, "روز": 86400, "d": 86400}


def parse_duration(s: str) -> int:
    m = re.fullmatch(r"\s*(\d+)\s*(ثانیه|دقیقه|ساعت|روز|[smhd])\s*", norm(s).lower())
    if not m:
        raise ValueError("زمان نامعتبر. مثال: 10 دقیقه")
    return int(m.group(1)) * UNITS[m.group(2)]


def _fernet(key: str, salt: bytes):
    from cryptography.fernet import Fernet
    k = hashlib.pbkdf2_hmac("sha256", key.encode(), salt, 200_000)
    return Fernet(base64.urlsafe_b64encode(k))


def encrypt_text(key: str, text: str) -> str:
    salt = os.urandom(16)
    return base64.urlsafe_b64encode(salt).decode() + "." + _fernet(key, salt).encrypt(text.encode()).decode()


def decrypt_text(key: str, blob: str) -> str:
    s, t = blob.strip().split(".", 1)
    return _fernet(key, base64.urlsafe_b64decode(s)).decrypt(t.encode()).decode()


# ───────────────────────── profile (clock / rotation / day-night) ─────────────────────────
def _active_timed_slot():
    """Return the timed title slot matching current HH:MM if any."""
    slots = store.get("timed_titles") or []
    if not slots:
        return None
    now = datetime.now(TZ)
    hhmm = now.hour * 60 + now.minute
    # pick latest slot whose time <= now (wrap around midnight)
    best = None
    best_delta = None
    for s in slots:
        try:
            parts = str(s.get("time", "00:00")).split(":")
            sm = int(parts[0]) * 60 + int(parts[1])
        except Exception:
            continue
        delta = (hhmm - sm) % (24 * 60)
        if best is None or delta < best_delta:
            best, best_delta = s, delta
    return best


def _clock_chars() -> str:
    chars = set("0123456789۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩()\u20DD")
    for tr in CLOCK_FONTS.values():
        for v in tr.values():
            chars.update(chr(v) if isinstance(v, int) else v)
    return re.escape("".join(sorted(chars)))


_CC = _clock_chars()
_CLOCK_RE = re.compile(r"\s*[🕐⏰⏱⌚]?\s*[" + _CC + r"]{1,8}\s*[:：]\s*[" + _CC + r"]{1,8}(?:\s*[AaPp][Mm])?\s*")


def strip_clock(text: str) -> str:
    """ساعت (با هر فونتی) را از متن حذف می‌کند تا ساعت دوبار پشت هم نیاید."""
    return _CLOCK_RE.sub(" ", text or "").strip()


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _jdate_plain() -> str:
    """تاریخ بیو دقیقاً همان فونتی را میگیرد که برای ساعت تنظیم شده است."""
    now = datetime.now(TZ)
    if jdatetime:
        j = jdatetime.date.fromgregorian(date=now.date())
        s = f"{j.year}/{j.month:02d}/{j.day:02d}"
    else:
        s = now.strftime("%Y/%m/%d")
    tr = CLOCK_FONTS.get(_active_font())
    return s.translate(tr) if tr else s


def _parse_rot_entry(entry: str):
    """(شروع، پایان، متن) برای ورودی بازه‌دار «08:00-14:00 متن»؛ وگرنه (None, None, متن)."""
    s = (entry or "").strip()
    mt = re.match(r"^(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\s+(.+)$", norm(s), re.S)
    if not mt:
        return None, None, s
    h1, m1, h2, m2 = (int(mt.group(i)) for i in range(1, 5))
    if not (0 <= h1 < 24 and 0 <= h2 < 24 and 0 <= m1 < 60 and 0 <= m2 < 60):
        return None, None, s
    return h1 * 60 + m1, h2 * 60 + m2, s[mt.start(5):].strip()


def _time_in_range(now_min: int, start: int, end: int) -> bool:
    if start == end:
        return True
    if start < end:
        return start <= now_min < end
    return now_min >= start or now_min < end  # عبور از نیمه‌شب (مثلاً 22:00-08:00)


def pick_rotation_value(entries, idx: int):
    """اولویت با ورودی‌های بازهٔ ساعتی؛ وگرنه چرخش فهرستی."""
    now = datetime.now(TZ)
    now_min = now.hour * 60 + now.minute
    plain = []
    for e in entries or []:
        a, b, t = _parse_rot_entry(str(e))
        if a is None:
            if t:
                plain.append(t)
        elif t and _time_in_range(now_min, a, b):
            return t
    return plain[idx % len(plain)] if plain else None


def pick_tpl(kind: str) -> str:
    """kind: 'name' or 'bio'.
    Priority: timed slot -> day/night -> rotation -> plain template.
    """
    slot = _active_timed_slot()
    if slot:
        key = "name" if kind == "name" else "bio"
        if slot.get(key):
            return slot[key]
    if store["dn_on"]:
        h = datetime.now(TZ).hour
        a, b = store["day_start"], store["night_start"]
        day = (a <= h < b) if a <= b else (h >= a or h < b)
        t = store[("day_" if day else "night_") + kind]
        if t:
            return t
    if store["rot_on"]:
        val = pick_rotation_value(store["rot_names" if kind == "name" else "rot_bios"], store["rot_idx"])
        if val:
            return val
    return store["title_tpl" if kind == "name" else "bio_tpl"]


_last = {"name": None, "bio": None}


async def _ensure_orig_last():
    """نام خانوادگی اصلی (بدون ساعت) را یک‌بار ذخیره می‌کند تا هیچ‌وقت گم نشود."""
    if store["orig_last"] is None:
        me = await client.get_me()
        store["orig_last"] = strip_clock(me.last_name or "")


async def apply_profile(force=False):
    """حالت onyx: نام کوچک ثابت، ساعت در نام خانوادگی، بیو = «ساعت | تاریخ | بیو».
    حالت template: قالب‌های قدیمی ({time} داخل خود عنوان/بیو)."""
    if not is_active():
        return
    kw = {}
    onyx = store["clock_mode"] == "onyx"
    new_name = None
    if store["title_on"]:
        tpl = pick_tpl("name")
        if onyx:
            await _ensure_orig_last()
            first = _squash(render(tpl.replace("{time}", ""))) or store["orig_name"] or ME.first_name or ""
            base_last = store["orig_last"] or ""
            last = f"{base_last} {clock_text()}".strip() if store["name_time"] else base_last
            first, last = first[:64], last[:64]
        else:
            first, last = render(tpl)[:64], None
        if first.strip() and (force or (first, last) != _last["name"]):
            kw["first_name"] = first
            if last is not None:
                kw["last_name"] = last
            new_name = (first, last)
    if store["bio_on"]:
        limit = 140 if getattr(ME, "premium", False) else 70
        tpl = pick_tpl("bio")
        if onyx:
            base = _squash(render(tpl.replace("{time}", ""))) or store["orig_bio"] or ""
            if store["bio_time"]:
                parts = [clock_text()] + ([_jdate_plain()] if store["bio_date"] else []) + ([base] if base else [])
                bio = " | ".join(parts)
            else:
                bio = base
        else:
            bio = render(tpl)
        bio = bio[:limit]
        if force or bio != _last["bio"]:
            kw["about"] = bio
    if not kw:
        return
    await client(functions.account.UpdateProfileRequest(**kw))
    if new_name:
        _last["name"] = new_name
    if "about" in kw:
        _last["bio"] = kw["about"]


async def clock_loop():
    while True:
        try:
            if not is_active():
                await asyncio.sleep(5)
                continue
            if store["random_clock"]:
                roll_random_font()
            await apply_profile()
        except FloodWaitError as e:
            log.warning("FloodWait %ss", e.seconds)
            await asyncio.sleep(e.seconds + 1)
        except Exception:
            log.exception("profile update failed")
        await asyncio.sleep(61 - datetime.now(TZ).second)


async def tick_loop():
    """Reminders, schedules, rotation and keep-online (every 5 seconds)."""
    last_online = 0.0
    while True:
        try:
            if not is_active():
                await asyncio.sleep(5)
                continue
            now = time.time()
            due = [r for r in store["reminders"] if r["at"] <= now]
            if due:
                for r in due:
                    await notify(f"❈ یادآور  ( {r['text']} )")
                store["reminders"] = [r for r in store["reminders"] if r["at"] > now]
            if store["sched_on"]:
                changed = False
                for j in store["schedules"]:
                    if j.get("on", True) and j["next"] <= now:
                        try:
                            await client.send_message(j["chat"], j["text"], parse_mode=None)
                        except Exception:
                            log.warning("schedule send failed", exc_info=True)
                        rng = store.get("sched_range") or []
                        j["next"] = now + (random.randint(rng[0], rng[1]) * 60 if len(rng) == 2 else j["every"])
                        changed = True
                if changed:
                    store.save()
            if store["rot_on"] and store["rot_next"] <= now:
                store["rot_idx"] = random.randint(0, 10 ** 6) if store["rot_random"] else store["rot_idx"] + 1
                store["rot_next"] = now + store["rot_mins"] * 60
                await apply_profile(force=True)
            if store["stay_online"] and now - last_online > 25:
                await client(functions.account.UpdateStatusRequest(offline=False))
                last_online = now
        except FloodWaitError as e:
            await asyncio.sleep(e.seconds + 1)
        except Exception:
            log.exception("tick failed")
        await asyncio.sleep(5)


async def rotate_now():
    if not store["rot_on"]:
        raise ValueError("چرخش روشن نیست.")
    store["rot_idx"] = random.randint(0, 10 ** 6) if store["rot_random"] else store["rot_idx"] + 1
    store["rot_next"] = time.time() + store["rot_mins"] * 60
    await apply_profile(force=True)


async def set_toggle(key: str, val: bool):
    if key == "title_on":
        if val and store["orig_name"] is None:
            store["orig_name"] = ME.first_name or ""
        if val and store["clock_mode"] == "onyx":
            await _ensure_orig_last()
        if not val and store["orig_name"]:
            kw = {"first_name": store["orig_name"]}
            if store["clock_mode"] == "onyx" and store["orig_last"] is not None:
                kw["last_name"] = store["orig_last"]
            await client(functions.account.UpdateProfileRequest(**kw))
            store["orig_name"] = None
            store["orig_last"] = None
            _last["name"] = None
    elif key == "bio_on":
        if val and store["orig_bio"] is None:
            full = await client(functions.users.GetFullUserRequest("me"))
            store["orig_bio"] = full.full_user.about or ""
        if not val and store["orig_bio"] is not None:
            await client(functions.account.UpdateProfileRequest(about=store["orig_bio"]))
            store["orig_bio"] = None
            _last["bio"] = None
    elif key == "rot_on" and val:
        if not (store["rot_names"] or store["rot_bios"]):
            raise ValueError("لیست چرخش خالی است. با «.چرخش نام افزودن ...» پر کن.")
        store["rot_next"] = time.time() + store["rot_mins"] * 60
        store[key] = True
        if store["rot_names"]:
            await set_toggle("title_on", True)
        if store["rot_bios"]:
            await set_toggle("bio_on", True)
        await apply_profile(force=True)
        return
    elif key == "dn_on" and val:
        has_n = any(store[k] for k in ("day_name", "night_name"))
        has_b = any(store[k] for k in ("day_bio", "night_bio"))
        if not (has_n or has_b):
            raise ValueError("اول با «.نام روز / .نام شب / .بیو روز / .بیو شب» متن بنویس.")
        store[key] = True
        if has_n:
            await set_toggle("title_on", True)
        if has_b:
            await set_toggle("bio_on", True)
        await apply_profile(force=True)
        return
    elif key == "stay_online" and not val:
        await client(functions.account.UpdateStatusRequest(offline=True))
    if key == "random_clock":
        _font_state["cur"] = None
        if val:
            roll_random_font()
    store[key] = val
    store.save()
    if key in ("self_on", "self_public") and not is_active() and client is not None:
        await client(functions.account.UpdateStatusRequest(offline=True))
    if key in ("title_on", "bio_on", "ampm", "rot_on", "dn_on", "name_time", "bio_time", "bio_date",
               "random_clock") and (store["title_on"] or store["bio_on"]):
        await apply_profile(force=True)


async def set_mute(uid: int, val: bool):
    peer = await client.get_input_entity(uid)
    await client(functions.account.UpdateNotifySettingsRequest(
        peer=types.InputNotifyPeer(peer=peer),
        settings=types.InputPeerNotifySettings(mute_until=2 ** 31 - 1 if val else 0)))
    lst = store["muted"]
    if val and uid not in lst:
        lst.append(uid)
    if not val and uid in lst:
        lst.remove(uid)
    store.save()


# ───────────────────────── command registry ─────────────────────────
COMMANDS = {}
_ALIASES = None


def cmd(*aliases, args=False):
    def deco(f):
        for a in aliases:
            COMMANDS[norm(a).lower()] = (f, args)
        return f
    return deco


HELP = {
    "پایه": """📖 پایه
.پنل — پنل دکمه‌ای  |  .پنل کاربر (ریپلای)
.راهنما [دسته]  |  .پینگ  |  .من  |  .آمار  |  .آپتایم
.آیدی  |  .اطلاعات (ریپلای)  |  .وضعیت
.سلف روشن / .سلف خاموش        — فقط همین چت
.سلف همگانی روشن / خاموش      — کل سلف
.انقضا  |  .تمدید  |  .انقضا تنظیم 30
.کد ساخت          — کد فعال‌سازی ۳۰ روزه (از الان)
.کد تمدید / .کد ساخت تمدید — کد تمدید ۳۰ روزه (اضافه به باقی‌مانده)
.کد لیست
.فعالسازی TOPY-XXXX-XXXX   یا  .فعالسازی RENEW-XXXX-XXXX
.احراز هویت
.پشتیبانی تنظیم username  |  .کانال تنظیم username""",
    "ابزار": """🧰 ابزار
.حساب 2+2*3  |  .پسورد 16
.کدگذاری متن  |  .کدگشایی کد  (Base64)
.برعکس (ریپلای)  |  .شمارش (ریپلای)  |  .لینک ها (ریپلای)
.ارقام فارسی متن  |  .ارقام انگلیسی متن
.ساعت  |  .تاریخ  |  .تبدیل تاریخ 1401/9/11
.عدد تصادفی 100-200  |  .ترجمه fa (ریپلای)""",
    "اتوماسیون": """⚙️ اتوماسیون
.افزودن پاسخ کلمه,پاسخ  |  .حذف پاسخ کلمه  |  .لیست پاسخ
.پاسخ خودکار روشن/خاموش  |  .تنظیم پاسخ متن
.منشی روشن/خاموش  |  .تنظیم منشی متن
.زمانبندی افزودن 600 متن  |  .زمانبندی لیست  |  .زمانبندی حذف N
.زمانبندی روشن/خاموش
.یادآور متن | 10 دقیقه  |  .لیست یادآور  |  .حذف یادآور N
.یادداشت افزودن متن  |  .یادداشت لیست  |  .یادداشت حذف N
.حذف خودکار روشن/خاموش  |  .زمان حذف 30""",
    "امنیت": """🛡 امنیت و قفل‌های پیشرفته
.لیست سیاه (ریپلای)  |  .حذف از لیست سیاه  |  .لیست سیاه ها
.دشمن  |  .حذف دشمن  |  .بلاک لیست سیاه روشن/خاموش
.فحش — وضعیت فحش خودکار به دشمنان
.فحش روشن / خاموش
.فحش نرخ N  (هر N پیام یک دور)
.فحش پشت سر هم N  (۱ تا ۱۰)
.فحش ریپلای روشن/خاموش
.فحش حذف روشن/خاموش  (حذف پیام دشمن)
.فحش تست
.بلاک  |  .آنبلاک  |  .میوت  |  .آن میوت  |  .لیست میوت
.ضد اسپم روشن/خاموش
.قفل پیوی روشن/خاموش  |  .تنظیم قفل متن  |  .اجازه  |  .لغو اجازه
.قفل لیست  — وضعیت همه قفل‌ها
.قفل متن روشن/خاموش
.قفل فوروارد روشن/خاموش
.قفل فارسی / انگلیسی روشن/خاموش
.قفل عکس / استیکر / GIF / ویدئو / سلفی روشن/خاموش
.قفل آهنگ / ویس / فایل / مخاطب / لوکیشن روشن/خاموش
.قفل لینک / منشن / نام‌کاربری / دکمه / ایموجی‌پرمیوم روشن/خاموش
.قفل همه روشن / .قفل همه خاموش
.فیلتر کلمه افزودن/حذف/لیست  |  .فیلتر لینک روشن/خاموش
.مدیریت روشن/خاموش (در گروه)""",
    "پروفایل": """👤 پروفایل و وضعیت
.نام علی  |  .نام خانوادگی رضایی  |  .بیو متن
.عنوان جدید متن {time}  |  .عنوان روشن/خاموش
.بیو جدید متن {time}  |  .بیو روشن/خاموش
.فونت فارسی/انگلیسی/بولد/دایره/...  |  .فونت لیست  |  .ساعت 12 روشن/خاموش
.ساعت نام روشن/خاموش (ساعت در نام خانوادگی)  |  .ساعت بیو روشن/خاموش  |  .تاریخ بیو روشن/خاموش
.ساعت تصادفی روشن/خاموش (فونت تصادفی هر دقیقه)  |  .حالت ساعت نام / قالب
.چرخش نام افزودن 08:00-14:00 متن (بازهٔ ساعتی)  |  .چرخش تصادفی روشن/خاموش
.چرخش نام افزودن متن  |  .چرخش بیو افزودن متن
.چرخش لیست  |  .چرخش پاک  |  .چرخش هر 30 دقیقه
.چرخش روشن/خاموش  |  .چرخش الان
.نام روز / .نام شب / .بیو روز / .بیو شب  متن
.شروع روز 6  |  .شروع شب 18  |  .روز شب روشن/خاموش
.آنلاین  |  .آفلاین
.رویداد افزودن عید | 1404/1/1  |  .رویداد لیست  |  .رویداد حذف نام
.عنوان زماندار افزودن 08:00 | صبح | بیو صبح
.عنوان زماندار لیست / حذف N / پاک
متغیرها: {time} {date} {jdate} {weekday} {cd:نام}""",
    "چت": """💬 چت و پیام
.پین  |  .آنپین  |  .حذف  (ریپلای)
.پاکسازی 10  |  .پاکسازی متن کلمه  |  .پاکسازی بین آیدی
.جستجو کلمه  |  .جایگزین قدیم | جدید (ریپلای)
.خواندن  |  .خواندن پیوی/گروه/کانال/ربات/همه
.اخراج (ریپلای یا چند یوزر)
.پاکسازی لینک لینک۱ لینک۲
.ذخیره زماندار روشن/خاموش/مقصد
.پشتیبان چت‌ها 5 100
.ویرایش متن  |  .ریپلای متن  |  .کپی
.تایپینگ 5  |  .خلاصه چت 200
.ماکرو افزودن نام | متن  |  .ماکرو نام  |  .ماکرو لیست  |  .ماکرو حذف نام
.رمزنگاری کلید | متن  |  .رمزگشایی کلید | کد""",
    "ذخیره": """💾 ذخیره و واکنش و قالب‌بندی
.ذخیره (ریپلای)  |  .دانلود (ریپلای)
.سیو (ریپلای روی هر پیام/مدیا) — ذخیره مخفی، پیام فرمان پاک میشود
.سیو <لینک پیام یا مدیا در چنل> — ذخیره از روی لینک
.ذخیره حذف / .ضد حذف روشن/خاموش
.ذخیره ویرایش روشن/خاموش  |  .ذخیره مدیا روشن/خاموش
.تنظیم واکنش 👍 (ریپلای)  |  .حذف واکنش
.تنظیم واکنش همگانی 👍  |  .حذف واکنش همگانی
.ایموجی خودکار روشن/خاموش
.بولد / .ایتالیک / .زیرخط / .خط‌خورده / .کد / .اسپویلر متن
.منشن (ریپلای)
.امضا تنظیم / .امضا روشن/خاموش  (در extras)""",
    "نظارت": """👁 نظارت و کاربران
.نظارت (ریپلای) — افزودن به نظارت
.حذف نظارت (ریپلای)
.لیست نظارت  |  .پاکسازی نظارت
.آنلاین گزارش روشن/خاموش — گزارش آنلاین/آفلاین
.ویژه / .حذف ویژه (ریپلای)  |  .لیست ویژه
.لیست سفید  |  .لیست سفید افزودن/حذف
.لیست سیاه
.whois / .هویس (ریپلای یا آیدی) — اطلاعات کامل
.بررسی عضویت @channel (ریپلای روی کاربر)
.عکس پروفایل (ریپلای)
.لاگ عضویت روشن|خاموش|مقصد|لیست
.خوانده شدن روشن/خاموش (محدود API)
.اطلاعات (ریپلای)  |  .آیدی""",
    "استوری": """📖 استوری
.استوری (ریپلای یا @یوزر) — استوری‌های فعال
.استوری همه  |  .استوری پین
.استوری کپشن (ریپلای/لینک)
.استوری ارسال (ریپلای روی عکس/ویدئو) [کپشن]
.استوری مقصد  |  .استوری خودکار روشن/خاموش
.gmedia لینک‌استوری — دانلود با لینک
نکته: فقط استوری‌هایی که دسترسی داری.""",

    "دانلود": """⬇️ دانلود و رسانه
.gmusic نام آهنگ یا لینک — جست‌وجو و دریافت موسیقی
.gvideo لینک [sub] — دریافت ویدئو؛ برای زیرنویس، sub را اضافه کن
.gmedia لینک — دریافت رسانه از لینک (لینک استوری نیز پشتیبانی می‌شود)
.gfile لینک — دریافت فایل از لینک مستقیم معتبر
.استوری @username — دریافت استوری‌های قابل دسترس کاربر
.استوری همه @username — استوری‌های فعال و موارد پین‌شده
.استوری پین @username — استوری‌های پین‌شده
.استوری کپشن — کپشن محتوای ریپلای‌شده
.استوری ارسال — انتشار محتوای ریپلای‌شده به‌صورت استوری (نیازمند دسترسی/شرایط تلگرام)
.برش رسانه 00:00:10-00:00:30 — برش رسانه ریپلای‌شده
.تبدیل فرمت mp4 — تبدیل فرمت رسانه ریپلای‌شده
.زیرنویس جدا fa,en — استخراج/دریافت زیرنویس در صورت پشتیبانی منبع
.کپشن ویدئو — استخراج متن/کپشن ویدئو""",
    "متغیرها": """🧩 متغیرها و ابزارهای پویا
.ساعت — ساعت محلی تنظیم‌شده
.تاریخ — تاریخ
.تقویم — تقویم
.اذان نام شهر — اوقات شرعی شهر
.ساعت جهانی نام شهر — ساعت جهانی
.عدد تصادفی 1-100 — عدد تصادفی
.مورس متن — تبدیل متن به مورس
.به حروف عدد — تبدیل عدد به حروف
.کارت — ساخت کارت اطلاعات
.ویکیپدیا عبارت — جست‌وجوی ویکیپدیا
.گوگل عبارت — جست‌وجوی گوگل""",
    "ویرایش": """✏️ ویرایش رسانه و پیام
.برش رسانه 00:00:10-00:00:30 — برش فایل ریپلای‌شده
.تبدیل فرمت mp4 — تبدیل فرمت فایل ریپلای‌شده
.زیرنویس جدا fa,en — زیرنویس جداگانه
.کپشن ویدئو — استخراج متن ویدئو
.امضا متن — تنظیم/استفاده از امضای پیام (طبق تنظیمات موجود)
.هشتگ متن — تنظیم/استفاده از هشتگ خودکار""",
    "مفید": """🧰 دستورات مفید
.فال — فال حافظ
.جوک — دریافت جوک
.اذان شهر — اوقات شرعی
.تقویم — نمایش تقویم
.قیمت BTC — قیمت ارز دیجیتال
.مقایسه صرافی BTCUSDT — مقایسه قیمت صرافی‌ها
.هش ترون HASH — بررسی هش تراکنش ترون
.دیجی کالا لینک — دریافت اطلاعات محصول
.دامنه اینستاگرام username — بررسی نام کاربری
.مورس متن — تبدیل به مورس
.چت جی پی تی متن — برای دستیار هوش مصنوعی از .gpt متن استفاده کن"""
}


@cmd("راهنما", args=True)
async def c_help(event, arg):
    arg = arg.strip()
    if arg in HELP:
        text = HELP[arg]
        try:
            import guide
            text = guide.strip_cmd_dots(text)
        except Exception:
            pass
        return await say(event, text)
    if not arg and BOT_USERNAME:
        try:
            results = await client.inline_query(BOT_USERNAME, "guide")
            if results:
                await results[0].click(event.chat_id)
                await event.delete()
                return
        except Exception as e:
            log.warning("interactive help failed: %s", e)
    await say(event, "🤖 TOP TOPY SELF\n\nدسته‌ها: " + " • ".join(HELP)
              + "\n\nمثال: راهنما امنیت\nراهنمای دکمه‌ای: راهنما\nپنل تنظیمات: پنل")


@cmd("پینگ")
async def c_ping(event, arg):
    import refstyle
    t = time.perf_counter()
    await say(event, "سلف فعال هست :)!")
    await refstyle.say_rich(event, f"سلف فعال هست :)! [ <m>{time.perf_counter() - t:.1f}s</m> ]")


@cmd("من")
async def c_me(event, arg):
    me = await client.get_me()
    lines = [f"🆔 {me.id}", f"👤 {display(me)}", f"🔗 @{me.username}" if me.username else None,
             "⭐ Premium" if getattr(me, "premium", False) else None]
    await say(event, "\n".join(x for x in lines if x))


@cmd("آمار")
async def c_stats(event, arg):
    await say(event, about_text())


@cmd("آپتایم")
async def c_uptime(event, arg):
    await say(event, f"⏳ {uptime_text()}")


@cmd("آیدی", "شناسه گروه")
async def c_id(event, arg):
    r = await event.get_reply_message()
    lines = [f"chat: {event.chat_id}"]
    if r:
        lines.append(f"user: {r.sender_id}")
    await say(event, "\n".join(lines))


@cmd("شناسه پیام")
async def c_message_id(event, arg):
    reply = await event.get_reply_message()
    if not reply:
        return await say(event, f"🆔 شناسه این پیام: {event.id}\nبرای شناسه پیام دیگر، روی آن ریپلای کن و .شناسه پیام بزن.")
    await say(event, f"🆔 شناسه پیام: {reply.id}\n💬 شناسه چت: {event.chat_id}")


@cmd("ساخت کانال", args=True)
async def c_create_channel(event, arg):
    title = (arg or "").strip()
    if not title:
        return await say(event, "❌ نام کانال را بنویس. مثال: .ساخت کانال کانال شخصی")
    try:
        result = await client(functions.channels.CreateChannelRequest(
            title=title[:128], about="ساخته‌شده با TOP TOPY SELF", broadcast=True, megagroup=False
        ))
        channel = next((x for x in getattr(result, "chats", []) if isinstance(x, types.Channel)), None)
        if channel:
            username = getattr(channel, "username", None)
            link = f"\n🔗 https://t.me/{username}" if username else ""
            await say(event, f"کانال ( {title} ) ساخته شد!")
        else:
            await say(event, "✅ درخواست ساخت کانال انجام شد؛ اما دریافت شناسه کانال ممکن نشد.")
    except Exception as exc:
        await say(event, f"❌ ساخت کانال ناموفق بود: {type(exc).__name__}: {exc}")


@cmd("اطلاعات", "درباره", "اطلاعات کانال")
async def c_info(event, arg):
    uid, inp = await get_target(event)
    if not inp:
        return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
    full = await client(functions.users.GetFullUserRequest(inp))
    u, fu = full.users[0], full.full_user
    lines = [f"🆔 {u.id}", f"👤 {display(u)}", f"🔗 @{u.username}" if u.username else None,
             f"📝 {fu.about}" if fu.about else None, f"👥 چت مشترک: {fu.common_chats_count}",
             "🤖 ربات" if getattr(u, "bot", False) else None,
             "⭐ Premium" if getattr(u, "premium", False) else None]
    await say(event, "\n".join(x for x in lines if x))


@cmd("وضعیت", "وضعیت سلف")
async def c_status(event, arg):
    lines = [f"{'✅' if store[k] else '⛔'} {label}" for k, label in TOGGLES.items()]
    lines.append(f"font: {store['font']} | واکنش همگانی: {store['reaction_all'] or '—'}")
    await say(event, "\n".join(lines))


# ── tools ──
@cmd("حساب", args=True)
async def c_calc(event, arg):
    try:
        res = safe_calc(arg)
        await say(event, f"🧮 {arg} = {res}")
    except ZeroDivisionError:
        await say(event, "❌ تقسیم بر صفر")
    except Exception as e:
        await say(event, f"❌ {e if isinstance(e, ValueError) else 'عبارت نامعتبر است'}")


@cmd("پسورد", args=True)
async def c_pass(event, arg):
    n = int(norm(arg)) if norm(arg).isdigit() else 16
    n = min(max(n, 8), 64)
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*-_"
    await say(event, "🔑 " + "".join(secrets.choice(alphabet) for _ in range(n)))


@cmd("کدگذاری", args=True)
async def c_b64e(event, arg):
    t = await text_arg(event, arg)
    await say(event, base64.b64encode(t.encode()).decode() if t else "❌ متن بده یا ریپلای کن.")


@cmd("کدگشایی", args=True)
async def c_b64d(event, arg):
    t = await text_arg(event, arg)
    try:
        await say(event, base64.b64decode(t.strip(), validate=True).decode())
    except Exception:
        await say(event, "❌ کد Base64 معتبر نیست.")


@cmd("برعکس", args=True)
async def c_reverse(event, arg):
    t = await text_arg(event, arg)
    await say(event, t[::-1] if t else "❌ متن بده یا ریپلای کن.")


@cmd("شمارش", args=True)
async def c_count(event, arg):
    t = await text_arg(event, arg)
    if not t:
        return await say(event, "❌ متن بده یا ریپلای کن.")
    await say(event, f"🔢 کاراکتر: {len(t)}\nکلمه: {len(t.split())}\nخط: {len(t.splitlines())}")


URL_RE = re.compile(r"(?:https?://|www\.|t\.me/|telegram\.me/)\S+", re.I)


@cmd("لینک ها", args=True)
async def c_links(event, arg):
    t = await text_arg(event, arg)
    found = URL_RE.findall(t)
    await say(event, "\n".join(found) if found else "—")


@cmd("ارقام فارسی", args=True)
async def c_digits_fa(event, arg):
    t = await text_arg(event, arg)
    await say(event, norm(t).translate(FA_DIGITS) if t else "❌ متن بده.")


@cmd("ارقام انگلیسی", args=True)
async def c_digits_en(event, arg):
    t = await text_arg(event, arg)
    await say(event, norm(t) if t else "❌ متن بده.")


# مناسبتهای شناختهشده (ماه/روز میلادی). کاربر میتواند با store["occasions"] اضافه کند.
BUILTIN_OCCASIONS = {
    (1, 1): ["روز جهانی صلح"],
    (2, 14): ["روز جهانی عشق (ولنتاین)"],
    (3, 8): ["روز جهانی زن"],
    (3, 21): ["روز جهانی شعر", "آغاز بهار"],
    (5, 1): ["روز جهانی کارگر"],
    (6, 26): ["روز جهانی مبارزه با مواد مخدر"],
    (10, 11): ["روز جهانی دختر"],
    (11, 28): ["روز نیروی دریایی", "سالروز عملیات مروارید", "روز جهانی سیاره سرخ",
               "روز جهانی شکرگزاری", "بلک فرایدی"],
    (12, 5): ["روز جهانی نینجا 🥷", "روز جهانی خاک 🌱"],
    (12, 10): ["روز جهانی حقوق بشر"],
}


def occasions_text(now: datetime) -> str:
    custom = store.get("occasions") or {}
    items = list(BUILTIN_OCCASIONS.get((now.month, now.day), []))
    items += list(custom.get(f"{now.month:02d}-{now.day:02d}", []))
    # مناسبتهای شمسی هم اگر تنظیم شده باشند اضافه میشوند
    if jdatetime:
        j = jdatetime.datetime.fromgregorian(datetime=now)
        items += list(custom.get(f"j{j.month:02d}-{j.day:02d}", []))
    if not items:
        return "—"
    return " | ".join(dict.fromkeys(items)) + (" | و …" if len(items) >= 3 else "")


def occasions_list(now: datetime) -> list:
    custom = store.get("occasions") or {}
    items = list(BUILTIN_OCCASIONS.get((now.month, now.day), []))
    items += list(custom.get(f"{now.month:02d}-{now.day:02d}", []))
    if jdatetime:
        j = jdatetime.datetime.fromgregorian(datetime=now)
        items += list(custom.get(f"j{j.month:02d}-{j.day:02d}", []))
    return list(dict.fromkeys(items))


def clock_notice(tz=None, city: str = "") -> str:
    """مارک‌آپ «ساعت» مطابق اسکرین‌شات ۱۶۴/۱۶۵ (به refstyle.say_rich بده)."""
    import refstyle
    now = datetime.now(tz or TZ)
    utc = datetime.now(ZoneInfo("UTC"))
    shamsi = jname = jmonth = "—"
    if jdatetime:
        j = jdatetime.datetime.fromgregorian(datetime=now.replace(tzinfo=None))
        shamsi = f"{j.year}/{j.month}/{j.day}"
        jname = weekday_fa(now.weekday())
        jmonth = JALALI_MONTHS[j.month - 1] if 1 <= j.month <= 12 else ""
    return refstyle.clock_markup(now, utc, shamsi, jname, jmonth, occasions_list(now), city)


def weekday_fa(w: int) -> str:
    return ["دوشنبه", "سهشنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"][w % 7]


JALALI_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
                 "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


def _tz_from_arg(arg: str):
    """«Tokyo» / «Asia/Tokyo» → (ZoneInfo, نام شهر) یا None."""
    from zoneinfo import available_timezones
    q = (arg or "").strip().replace(" ", "_")
    if not q:
        return None
    zones = available_timezones()
    for z in zones:
        if z.lower() == q.lower() or z.split("/")[-1].lower() == q.lower():
            return ZoneInfo(z), z.split("/")[-1].replace("_", " ")
    return None


@cmd("ساعت", "زمان", args=True)
async def c_time(event, arg):
    import refstyle
    hit = _tz_from_arg(arg)
    if arg and arg.strip() and not hit:
        return await say(event, "❌ شهر پیدا نشد. مثال: .زمان Tokyo")
    await refstyle.say_rich(event, clock_notice(*(hit or (None, ""))) if not hit else clock_notice(hit[0], hit[1]))


@cmd("تاریخ")
async def c_date(event, arg):
    import refstyle
    await refstyle.say_rich(event, clock_notice())


@cmd("تبدیل تاریخ", args=True)
async def c_convertdate(event, arg):
    if not jdatetime:
        return await say(event, "❌ pip install jdatetime")
    try:
        y, m, d = [int(x) for x in re.split(r"[/\-.]", norm(arg).strip())]
        if y < 1700:
            g = jdatetime.date(y, m, d).togregorian()
            out = f"{y}/{m}/{d} شمسی = {g.isoformat()} میلادی"
        else:
            j = jdatetime.date.fromgregorian(year=y, month=m, day=d)
            out = f"{y}-{m}-{d} میلادی = {j.year}/{j.month}/{j.day} شمسی"
    except Exception:
        out = "❌ مثال: .تبدیل تاریخ 1401/9/11"
    await say(event, out)


@cmd("عدد تصادفی", args=True)
async def c_randnum(event, arg):
    try:
        a, b = [int(x) for x in re.split(r"[-–]", norm(arg))]
        await say(event, f"🎲 {random.randint(min(a, b), max(a, b))}")
    except Exception:
        await say(event, "❌ مثال: .عدد تصادفی 100-200")


@cmd("ترجمه", args=True)
async def c_tr(event, arg):
    if not GoogleTranslator:
        return await say(event, "❌ pip install deep-translator")
    r = await event.get_reply_message()
    if not r or not r.raw_text:
        return await say(event, "❌ روی یک پیام متنی ریپلای کن.")
    lang = arg.strip() or "fa"
    loop = asyncio.get_running_loop()
    res = await loop.run_in_executor(
        None, lambda: GoogleTranslator(source="auto", target=lang).translate(r.raw_text))
    await say(event, f"🌐 {res}")


# ── profile commands ──
@cmd("عنوان جدید", "نام جدید", args=True)
async def c_newtitle(event, arg):
    store["title_tpl"] = arg or "{time}"
    if store["title_on"]:
        await apply_profile(force=True)
        return await say(event, f"✅ عنوان فوری اعمال شد: {arg}")
    await say(event, f"✅ عنوان: {arg}\nبا «.عنوان روشن» فعالش کن.")


@cmd("بیو جدید", args=True)
async def c_newbio(event, arg):
    store["bio_tpl"] = arg or "{time}"
    if store["bio_on"]:
        await apply_profile(force=True)
        return await say(event, f"✅ بیو فوری اعمال شد: {arg}")
    await say(event, f"✅ بیو: {arg}\nبا «.بیو روشن» فعالش کن.")


@cmd("نام", args=True)
async def c_set_first(event, arg):
    """تغییر نام (first name) فوری — بدون قالب."""
    name = (arg or "").strip()
    if not name:
        return await say(event, "❌ مثال: .نام علی")
    if store["title_on"] and store["clock_mode"] == "onyx":
        store["orig_name"] = name[:64]  # نام پایه؛ ساعت در نام خانوادگی می‌ماند
        await apply_profile(force=True)
    else:
        await client(functions.account.UpdateProfileRequest(first_name=name[:64]))
    await say(event, f"✅ نام: {name}")


@cmd("نام خانوادگی", "فامیلی", args=True)
async def c_set_last(event, arg):
    last = (arg or "").strip()
    if store["title_on"] and store["clock_mode"] == "onyx":
        store["orig_last"] = strip_clock(last)[:64]  # پایه؛ ساعت خودکار اضافه می‌شود
        await apply_profile(force=True)
    else:
        await client(functions.account.UpdateProfileRequest(last_name=last[:64]))
    await say(event, f"✅ نام خانوادگی: {last or '(خالی)'}")


@cmd("بیو", args=True)
async def c_set_bio_plain(event, arg):
    """تغییر بیو فوری بدون سیستم قالب."""
    bio = (arg or "").strip()
    if store["bio_on"] and store["clock_mode"] == "onyx":
        store["orig_bio"] = bio[:140]  # بیو پایه؛ ساعت و تاریخ جلویش اضافه می‌شود
        await apply_profile(force=True)
    else:
        await client(functions.account.UpdateProfileRequest(about=bio[:70]))
    await say(event, f"✅ بیو تنظیم شد.")


@cmd("رویداد", "شمارش معکوس", args=True)
async def c_countdown(event, arg):
    """مدیریت شمارش معکوس برای استفاده در عنوان/بیو با {cd:نام}
    .رویداد افزودن عید | 1404/1/1
    .رویداد افزودن کنکور | 30 روز
    .رویداد لیست
    .رویداد حذف عید
    """
    arg = (arg or "").strip()
    low = norm(arg).lower()
    cds = store.setdefault("countdowns", {})

    if not arg or low in ("لیست", "list"):
        if not cds:
            return await say(event, "⏱ هیچ رویدادی نیست.\nمثال: .رویداد افزودن عید | 1404/1/1")
        lines = []
        for name, ts in cds.items():
            left = countdown_text(name)
            when = datetime.fromtimestamp(ts, TZ).strftime("%Y-%m-%d %H:%M")
            lines.append(f"• {name}: {left} مانده (تا {when})")
        return await say(event, "⏱ رویدادها:\n" + "\n".join(lines) + "\n\nدر بیو/عنوان: {cd:نام}")

    if low.startswith("حذف") or low.startswith("del"):
        name = arg.split(None, 1)[1].strip() if " " in arg else ""
        if name in cds:
            del cds[name]
            store["countdowns"] = cds
            store.save()
            await say(event, f"✅ رویداد «{name}» حذف شد.")
        else:
            await say(event, "❌ پیدا نشد.")
        return

    if low.startswith("افزودن") or low.startswith("add") or "|" in arg:
        body = arg
        for prefix in ("افزودن", "add"):
            if low.startswith(prefix):
                body = arg.split(None, 1)[1] if " " in arg else ""
                break
        if "|" not in body:
            return await say(event, "❌ مثال: .رویداد افزودن عید | 1404/1/1\nیا: .رویداد افزودن تست | 10 روز")
        name, when = [x.strip() for x in body.split("|", 1)]
        if not name:
            return await say(event, "❌ نام رویداد خالی است.")
        # parse when
        ts = None
        wnorm = norm(when)
        # duration: N روز / ساعت / دقیقه
        m = re.match(r"(\d+)\s*(روز|ساعت|دقیقه|day|hour|min)", wnorm, re.I)
        if m:
            n, unit = int(m.group(1)), m.group(2)
            mult = 86400 if unit in ("روز", "day") else (3600 if unit in ("ساعت", "hour") else 60)
            ts = time.time() + n * mult
        else:
            # date jalali or gregorian
            parts = re.split(r"[/\-.\s]", wnorm)
            try:
                nums = [int(x) for x in parts if x.isdigit()]
                if len(nums) >= 3:
                    y, mo, d = nums[0], nums[1], nums[2]
                    hh = nums[3] if len(nums) > 3 else 0
                    mm = nums[4] if len(nums) > 4 else 0
                    if y < 1700 and jdatetime:
                        g = jdatetime.datetime(y, mo, d, hh, mm).togregorian()
                        ts = g.replace(tzinfo=TZ).timestamp()
                    else:
                        ts = datetime(y, mo, d, hh, mm, tzinfo=TZ).timestamp()
            except Exception as e:
                return await say(event, f"❌ تاریخ نامعتبر: {e}")
        if ts is None:
            return await say(event, "❌ زمان را درست وارد کن (تاریخ یا «۱۰ روز»).")
        cds[name] = ts
        store["countdowns"] = cds
        store.save()
        await say(event, f"✅ رویداد «{name}» ثبت شد.\nباقی‌مانده: {countdown_text(name)}\nدر عنوان/بیو بنویس: {{cd:{name}}}")
        return

    await say(event, "دستورات:\n.رویداد لیست\n.رویداد افزودن نام | تاریخ\n.رویداد حذف نام")


@cmd("حالت ساعت", args=True)
async def c_clock_mode(event, arg):
    a = norm(arg.strip())
    if a in ("نام", "onyx", "اونیکس"):
        store["clock_mode"] = "onyx"
        txt = "ساعت در نام خانوادگی و بیو = «ساعت | تاریخ | بیو»"
    elif a in ("قالب", "template"):
        store["clock_mode"] = "template"
        txt = "ساعت با {time} داخل قالب عنوان/بیو"
    else:
        return await say(event, f"❌ .حالت ساعت نام | قالب\nالان: {store['clock_mode']}")
    if store["title_on"] or store["bio_on"]:
        _last["name"] = _last["bio"] = None
        await apply_profile(force=True)
    await say(event, f"✅ حالت ساعت: {txt}")


@cmd("فونت", args=True)
async def c_font(event, arg):
    arg = FONT_ALIASES.get(norm(arg.strip()), arg.strip())
    if arg != "en" and arg not in CLOCK_FONTS:
        return await say(event, "❌ .فونت فارسی | انگلیسی | بولد | دایره | دوخطی | مونو ...\nلیست همه: .فونت لیست")
    store["font"] = arg
    if store["title_on"] or store["bio_on"]:
        await apply_profile(force=True)
    await say(event, f"✅ فونت: {clock_text()}")


@cmd("چرخش نام افزودن", args=True)
async def c_rot_name_add(event, arg):
    if not arg:
        return await say(event, "❌ متن بده.")
    store["rot_names"].append(arg)
    store.save()
    await say(event, f"✅ به لیست چرخش نام اضافه شد ({len(store['rot_names'])})")


@cmd("چرخش بیو افزودن", args=True)
async def c_rot_bio_add(event, arg):
    if not arg:
        return await say(event, "❌ متن بده.")
    store["rot_bios"].append(arg)
    store.save()
    await say(event, f"✅ به لیست چرخش بیو اضافه شد ({len(store['rot_bios'])})")


@cmd("چرخش لیست")
async def c_rot_list(event, arg):
    n = "\n".join(f"• {x}" for x in store["rot_names"]) or "—"
    b = "\n".join(f"• {x}" for x in store["rot_bios"]) or "—"
    await say(event, f"🔄 نام‌ها:\n{n}\n\nبیوها:\n{b}\n\nهر {store['rot_mins']} دقیقه")


@cmd("چرخش پاک")
async def c_rot_clear(event, arg):
    store["rot_names"] = []
    store["rot_bios"] = []
    if store["rot_on"]:
        store["rot_on"] = False
    await say(event, "✅ لیست چرخش پاک شد.")


@cmd("چرخش هر", args=True)
async def c_rot_every(event, arg):
    try:
        secs = parse_duration(arg if re.search(r"\D", norm(arg)) else arg + " دقیقه")
    except ValueError as e:
        return await say(event, f"❌ {e}")
    if secs < 300:
        return await say(event, "❌ حداقل ۵ دقیقه (برای جلوگیری از محدودیت تلگرام).")
    store["rot_mins"] = max(secs // 60, 5)
    await say(event, f"✅ هر {store['rot_mins']} دقیقه")


@cmd("چرخش الان")
async def c_rot_now(event, arg):
    try:
        await rotate_now()
        await say(event, "✅ چرخید.")
    except ValueError as e:
        await say(event, f"❌ {e}")


@cmd("عنوان زماندار", "عنوان زمان‌دار", args=True)
async def c_timed_title(event, arg):
    """زمان‌بندی عنوان/بیو بر اساس ساعت روز.
    .عنوان زماندار افزودن 08:00 | صبح بخیر | بیو صبح
    .عنوان زماندار افزودن 22:30 | شب | بیو شبانه
    .عنوان زماندار لیست
    .عنوان زماندار حذف 1
    .عنوان زماندار پاک
    """
    arg = (arg or "").strip()
    low = norm(arg).lower()
    slots = store.setdefault("timed_titles", [])

    if not arg or low in ("لیست", "list"):
        if not slots:
            return await say(event, "⏱ خالی است.\nمثال: .عنوان زماندار افزودن 08:00 | صبح | بیو صبح")
        lines = []
        for i, s in enumerate(slots, 1):
            lines.append(f"{i}. {s.get('time','?')} | نام: {s.get('name') or '—'} | بیو: {(s.get('bio') or '—')[:30]}")
        cur = _active_timed_slot()
        cur_s = f"{cur.get('time')} — {cur.get('name')}" if cur else "—"
        return await say(event, "⏱ عنوان‌های زمان‌دار:\n" + "\n".join(lines) + f"\n\nفعلی: {cur_s}")

    if low.startswith("پاک") or low == "clear":
        store["timed_titles"] = []
        store.save()
        return await say(event, "✅ همه پاک شد.")

    if low.startswith("حذف") or low.startswith("del"):
        parts = arg.split()
        if len(parts) < 2 or not parts[1].isdigit():
            return await say(event, "❌ .عنوان زماندار حذف 1")
        idx = int(parts[1]) - 1
        if 0 <= idx < len(slots):
            slots.pop(idx)
            store["timed_titles"] = slots
            store.save()
            return await say(event, "✅ حذف شد.")
        return await say(event, "❌ شماره نامعتبر.")

    if low.startswith("افزودن") or "|" in arg:
        body = arg
        if low.startswith("افزودن"):
            body = arg.split(None, 1)[1] if " " in arg else ""
        parts = [x.strip() for x in body.split("|")]
        if len(parts) < 2:
            return await say(event, "❌ مثال: .عنوان زماندار افزودن 08:00 | صبح بخیر | بیو صبح")
        time_s = parts[0]
        name = parts[1]
        bio = parts[2] if len(parts) > 2 else ""
        # validate HH:MM
        try:
            hh, mm = time_s.split(":")
            hh, mm = int(hh), int(mm)
            assert 0 <= hh < 24 and 0 <= mm < 60
            time_s = f"{hh:02d}:{mm:02d}"
        except Exception:
            return await say(event, "❌ ساعت را به شکل 08:00 بنویس.")
        slots.append({"time": time_s, "name": name, "bio": bio})
        slots.sort(key=lambda s: s.get("time", ""))
        store["timed_titles"] = slots
        store.save()
        await apply_profile(force=True)
        return await say(event, f"✅ ثبت شد: {time_s} | {name}")

    await say(event, "دستورات: افزودن / لیست / حذف N / پاک")


def _dn_setter(key, label):
    async def handler(event, arg):
        store[key] = arg
        await say(event, f"✅ {label}: {arg or '—'}")
    return handler


for _k, _label in (("day_name", "نام روز"), ("night_name", "نام شب"),
                   ("day_bio", "بیو روز"), ("night_bio", "بیو شب")):
    cmd(_label, args=True)(_dn_setter(_k, _label))


def _hour_setter(key, label):
    async def handler(event, arg):
        a = norm(arg).strip()
        if not a.isdigit() or not 0 <= int(a) <= 23:
            return await say(event, "❌ عدد بین 0 تا 23.")
        store[key] = int(a)
        await say(event, f"✅ {label}: {a}")
    return handler


cmd("شروع روز", args=True)(_hour_setter("day_start", "شروع روز"))
cmd("شروع شب", args=True)(_hour_setter("night_start", "شروع شب"))


@cmd("آنلاین")
async def c_online(event, arg):
    await set_toggle("stay_online", True)
    await say(event, "🟢 آنلاین ماندن روشن شد.")


@cmd("آفلاین")
async def c_offline(event, arg):
    await set_toggle("stay_online", False)
    await say(event, "⚪ آفلاین شد.")


# ── toggles ──
TOGGLES = {
    "title_on": "عنوان", "bio_on": "بیو", "ampm": "ساعت 12",
    "rot_on": "چرخش", "dn_on": "روز شب", "stay_online": "آنلاین ماندن",
    "autoreply": "پاسخ خودکار", "secretary": "منشی",
    "savedelete": "ذخیره حذف", "saveedit": "ذخیره ویرایش", "savemedia": "ذخیره مدیا",
    "antispam": "ضد اسپم", "pvlock": "قفل پیوی", "filter_links": "فیلتر لینک",
    "block_blacklisted": "بلاک لیست سیاه",
    "curse_enabled": "فحش خودکار",
    "autodel": "حذف خودکار", "sched_on": "زمانبندی",
    "name_time": "ساعت نام", "bio_time": "ساعت بیو", "bio_date": "تاریخ بیو",
    "random_clock": "ساعت تصادفی", "rot_random": "چرخش تصادفی",
}
TOGGLE_EXTRA = {"savedelete": ["ضد حذف"], "title_on": ["نام"]}


def _make_toggle(key, val, label):
    async def handler(event, arg):
        previous = bool(store.get(key))
        try:
            await set_toggle(key, val)
        except ValueError as e:
            return await say(event, f"❌ {e}")
        await say(event, confirmation(label, val, previous, lang=store.get("lang", "fa")))
    return handler


for _key, _label in TOGGLES.items():
    for _val, _state in ((True, "روشن"), (False, "خاموش")):
        for _name in [_label] + TOGGLE_EXTRA.get(_key, []):
            cmd(f"{_name} {_state}")(_make_toggle(_key, _val, _label))


def _make_chat_self(enabled):
    """«سلف روشن/خاموش» فقط برای همان چتی که دستور در آن زده شده."""
    async def handler(event, arg):
        was_off = runtime_support.chat_off(store, event.chat_id)
        runtime_support.set_chat_off(store, event.chat_id, not enabled)
        await say(event, confirmation("سلف", enabled, not was_off,
                                      lang=store.get("lang", "fa"), scope="chat"))
    return handler


cmd("سلف روشن")(_make_chat_self(True))
cmd("سلف خاموش")(_make_chat_self(False))


# ── auto reply / secretary ──
@cmd("تنظیم پاسخ", args=True)
async def c_setauto(event, arg):
    store["auto_text"] = arg
    await say(event, "✅ پاسخ پیش‌فرض تنظیم شد (هر کاربر حداکثر ساعتی یک‌بار).")


@cmd("افزودن پاسخ", args=True)
async def c_addreply(event, arg):
    if "," not in arg and "،" not in arg:
        return await say(event, "❌ مثال: .افزودن پاسخ سلام,سلام عزیزم")
    k, v = [x.strip() for x in re.split(r"[,،]", arg, maxsplit=1)]
    store["replies"][k.lower()] = v
    store.save()
    await say(event, f"✅ «{k}» → «{v}»")


@cmd("حذف پاسخ", args=True)
async def c_delreply(event, arg):
    ok = store["replies"].pop(arg.strip().lower(), None) is not None
    store.save()
    await say(event, "✅ حذف شد" if ok else "❌ پیدا نشد")


@cmd("لیست پاسخ")
async def c_replies(event, arg):
    body = "\n".join(f"• {k} → {v}" for k, v in store["replies"].items()) or "—"
    await say(event, f"💬 قوانین:\n{body}\n\nپیش‌فرض: {store['auto_text'] or '—'}")


@cmd("تنظیم منشی", args=True)
async def c_setsec(event, arg):
    store["sec_text"] = arg
    await say(event, "✅ متن منشی تنظیم شد (هر کاربر هر ۶ ساعت یک‌بار + اطلاع به Saved).")


# ── automation: schedule / reminders / notes / autodel ──
@cmd("زمانبندی افزودن", args=True)
async def c_sched_add(event, arg):
    parts = arg.split(None, 1)
    if len(parts) < 2 or not norm(parts[0]).isdigit():
        return await say(event, "❌ مثال: .زمانبندی افزودن 600 متن پیام")
    secs = int(norm(parts[0]))
    if secs < MIN_SCHEDULE_SECS:
        return await say(event, f"❌ حداقل فاصله {MIN_SCHEDULE_SECS} ثانیه است.")
    if len(store["schedules"]) >= 10:
        return await say(event, "❌ حداکثر ۱۰ زمانبندی.")
    store["schedules"].append({"chat": event.chat_id, "text": parts[1], "every": secs,
                               "next": time.time() + secs, "on": True})
    store.save()
    await say(event, f"✅ هر {secs} ثانیه در همین چت ارسال می‌شود.")


@cmd("زمانبندی لیست")
async def c_sched_list(event, arg):
    lines = [f"{i}. هر {j['every']}ث | چت {j['chat']} | {j['text'][:30]}"
             for i, j in enumerate(store["schedules"], 1)]
    await say(event, "⏱ " + ("\n".join(lines) if lines else "—"))


@cmd("زمانبندی حذف", args=True)
async def c_sched_del(event, arg):
    a = norm(arg).strip()
    if a.isdigit() and 1 <= int(a) <= len(store["schedules"]):
        store["schedules"].pop(int(a) - 1)
        store.save()
        return await say(event, "✅ حذف شد")
    await say(event, "❌ شماره نامعتبر.")


@cmd("یادآور", args=True)
async def c_remind(event, arg):
    if "|" not in arg:
        return await say(event, "❌ مثال: .یادآور جلسه | 30 دقیقه")
    text, when = [x.strip() for x in arg.rsplit("|", 1)]
    try:
        secs = parse_duration(when)
    except ValueError as e:
        return await say(event, f"❌ {e}")
    store["reminders"].append({"at": time.time() + secs, "text": text})
    store.save()
    await say(event, f"⏰ یادآوری ثبت شد ({when})")


@cmd("لیست یادآور")
async def c_remind_list(event, arg):
    now = time.time()
    lines = [f"{i}. {r['text'][:40]} — {max(int(r['at'] - now), 0) // 60} دقیقه دیگر"
             for i, r in enumerate(store["reminders"], 1)]
    await say(event, "⏰ " + ("\n".join(lines) if lines else "—"))


@cmd("حذف یادآور", args=True)
async def c_remind_del(event, arg):
    a = norm(arg).strip()
    if a.isdigit() and 1 <= int(a) <= len(store["reminders"]):
        store["reminders"].pop(int(a) - 1)
        store.save()
        return await say(event, "✅ حذف شد")
    await say(event, "❌ شماره نامعتبر.")


@cmd("یادداشت افزودن", args=True)
async def c_note_add(event, arg):
    if not arg:
        return await say(event, "❌ متن بده.")
    store["notes"].append(arg)
    store.save()
    await say(event, f"📒 ثبت شد ({len(store['notes'])})")


@cmd("یادداشت لیست", "یادداشت")
async def c_note_list(event, arg):
    lines = [f"{i}. {n}" for i, n in enumerate(store["notes"], 1)]
    await say(event, "📒 " + ("\n".join(lines) if lines else "—"))


@cmd("یادداشت حذف", args=True)
async def c_note_del(event, arg):
    a = norm(arg).strip()
    if a.isdigit() and 1 <= int(a) <= len(store["notes"]):
        store["notes"].pop(int(a) - 1)
        store.save()
        return await say(event, "✅ حذف شد")
    await say(event, "❌ شماره نامعتبر.")


@cmd("زمان حذف", args=True)
async def c_autodel_secs(event, arg):
    a = norm(arg).strip()
    if not a.isdigit() or not 3 <= int(a) <= 3600:
        return await say(event, "❌ عدد بین 3 تا 3600 ثانیه.")
    store["autodel_secs"] = int(a)
    await say(event, f"✅ حذف خودکار پیام‌های خودت بعد از {a} ثانیه")


# ── security ──
@cmd("لیست سیاه", "دشمن")
async def c_blacklist(event, arg):
    uid, _ = await get_target(event)
    if not uid:
        return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
    if uid not in store["blacklist"]:
        store["blacklist"].append(uid)
        store.save()
    curse_note = " + فحش خودکار" if store.get("curse_enabled", False) else ""
    await say(event, f"🚫 {uid} در لیست سیاه (دشمن){curse_note}")


@cmd("حذف از لیست سیاه", "حذف دشمن")
async def c_unblacklist(event, arg):
    uid, _ = await get_target(event)
    if uid in store["blacklist"]:
        store["blacklist"].remove(uid)
        store.save()
        enemy_curse_sent.pop(uid, None)
        enemy_curse_rest.pop(uid, None)
        enemy_msg_count.pop(uid, None)
    await say(event, "✅ خارج شد")


@cmd("لیست سیاه ها", "لیست دشمن")
async def c_blacklists(event, arg):
    await say(event, "🚫 " + (", ".join(map(str, store["blacklist"])) or "—"))


@cmd("فحش", args=True)
async def c_curse(event, arg):
    return await say(event, "فحش خودکار در این نسخه غیرفعال است.")

@cmd("بلاک")
async def c_block(event, arg):
    _, inp = await get_target(event)
    if not inp:
        return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
    await client(functions.contacts.BlockRequest(id=inp))
    await say(event, "⛔ بلاک شد")


@cmd("آنبلاک")
async def c_unblock(event, arg):
    _, inp = await get_target(event)
    if not inp:
        return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
    await client(functions.contacts.UnblockRequest(id=inp))
    await say(event, "✅ آنبلاک شد")


@cmd("میوت")
async def c_mute(event, arg):
    uid, _ = await get_peer(event)
    await set_mute(uid, True)
    await say(event, f"🔇 نوتیفیکیشن {uid} بی‌صدا شد")


@cmd("آن میوت")
async def c_unmute(event, arg):
    uid, _ = await get_peer(event)
    await set_mute(uid, False)
    await say(event, f"🔔 {uid} از حالت بی‌صدا خارج شد")


@cmd("لیست میوت")
async def c_mutelist(event, arg):
    await say(event, "🔇 " + (", ".join(map(str, store["muted"])) or "—"))


@cmd("تنظیم قفل", args=True)
async def c_setpvtext(event, arg):
    store["pv_text"] = arg
    await say(event, "✅ متن قفل پیوی تنظیم شد.")


@cmd("اجازه")
async def c_pv_ok(event, arg):
    uid, _ = await get_target(event)
    if not uid:
        return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
    if uid not in store["pv_ok"]:
        store["pv_ok"].append(uid)
        store.save()
    await say(event, f"✅ {uid} می‌تواند پیوی بدهد")


@cmd("لغو اجازه")
async def c_pv_ok_del(event, arg):
    uid, _ = await get_target(event)
    if uid in store["pv_ok"]:
        store["pv_ok"].remove(uid)
        store.save()
    await say(event, "✅ اجازه لغو شد")


# ── Advanced Locks Commands ──
@cmd("قفل لیست", "لیست قفل")
async def c_lock_list(event, arg):
    locks = store.get("locks") or {}
    lines = []
    for key, name in LOCK_NAMES.items():
        on = locks.get(key, False)
        lines.append(f"{'🔒' if on else '🔓'} {name} ({key})")
    legacy = "🔒 روشن" if store["pvlock"] else "🔓 خاموش"
    await say(event, f"قفل کامل پیوی: {legacy}\n\nقفل‌های جزئی:\n" + "\n".join(lines))


@cmd("قفل", args=True)
async def c_lock(event, arg):
    parts = norm(arg).strip().lower().split()
    if len(parts) < 2:
        return await say(event, "❌ قفل لینک روشن | قفل نام کاربری روشن | قفل لینک همگانی روشن")
    state = parts.pop()
    if state not in ("روشن", "on", "1", "فعال", "خاموش", "off", "0", "غیرفعال"):
        return await say(event, "❌ بعد از نام قفل بنویس روشن یا خاموش")
    enabled = state in ("روشن", "on", "1", "فعال")
    scope_global = any(x in ("همگانی", "global") for x in parts)
    target = " ".join(x for x in parts if x not in ("همگانی", "global", "اینجا", "here"))
    names = {norm(v).lower(): k for k, v in LOCK_NAMES.items()}
    names.update({k: k for k in LOCK_NAMES})
    names.update({"نام کاربری": "username", "نامکاربری": "username", "یوزرنیم": "username", "دکمه": "button", "دکمه شیشه ای": "button", "دکمه شیشهای": "button", "پنل شیشه ای": "button", "پنل شیشهای": "button", "شیشه": "button", "فارسی": "fa", "انگلیسی": "en", "گیف": "gif", "ویدیو": "video", "ویدئو سلفی": "video_note", "سلفی": "video_note", "ایموجی پرمیوم": "premium_emoji"})
    key = names.get(target)
    if key is None and target not in ("همه", "all"):
        return await say(event, f"❌ قفل «{target}» شناخته نشد.")
    if scope_global:
        locks = dict(store.get("locks") or {})
    else:
        all_locks = dict(store.get("chat_locks") or {})
        locks = dict(all_locks.get(str(event.chat_id)) or {})
    for current in LOCK_NAMES if key is None else (key,):
        locks[current] = enabled
    if scope_global:
        store["locks"] = locks
    else:
        all_locks[str(event.chat_id)] = locks
        store["chat_locks"] = all_locks
    store.save()
    label = "همه قفل ها" if key is None else "قفل " + LOCK_NAMES[key]
    await say(event, confirmation(label, enabled, lang=store.get("lang", "fa"), scope="global" if scope_global else "chat"))


@cmd("قفل همه روشن")
async def c_lock_all_on(event, arg):
    await c_lock(event, "همه روشن")


@cmd("قفل همه خاموش")
async def c_lock_all_off(event, arg):
    await c_lock(event, "همه خاموش")


@cmd("فیلتر کلمه افزودن", args=True)
async def c_bw_add(event, arg):
    w = arg.strip().lower()
    if not w:
        return await say(event, "❌ کلمه بده.")
    if w not in store["blockwords"]:
        store["blockwords"].append(w)
        store.save()
    await say(event, f"✅ «{w}» فیلتر شد")


@cmd("فیلتر کلمه حذف", args=True)
async def c_bw_del(event, arg):
    w = arg.strip().lower()
    if w in store["blockwords"]:
        store["blockwords"].remove(w)
        store.save()
    await say(event, "✅ حذف شد")


@cmd("فیلتر کلمه لیست")
async def c_bw_list(event, arg):
    await say(event, "🧱 " + (", ".join(store["blockwords"]) or "—"))


def _mod_toggle(val):
    async def handler(event, arg):
        if not event.is_group:
            return await say(event, "❌ این دستور فقط داخل گروه است (باید ادمین باشی تا حذف کار کند).")
        lst = store["mod_chats"]
        if val and event.chat_id not in lst:
            lst.append(event.chat_id)
        if not val and event.chat_id in lst:
            lst.remove(event.chat_id)
        store.save()
        await say(event, f"{'✅' if val else '⛔'} مدیریت فیلتر این گروه: {'روشن' if val else 'خاموش'}")
    return handler


cmd("مدیریت روشن")(_mod_toggle(True))
cmd("مدیریت خاموش")(_mod_toggle(False))


# ── chat tools ──
def _safe_unlink(path):
    """حذف امن فایل موقت از دیسک ربات (بعد از ارسال به Saved Messages)."""
    if not path:
        return
    try:
        Path(path).unlink(missing_ok=True)
    except Exception:
        pass


def _purge_cache_orphans(max_age_sec: int = 3600):
    """فایل‌های یتیم داخل CACHE_DIR را پاک می‌کند تا حافظه/دیسک الکی پر نشود.
    فقط فایل‌هایی که در MSG_CACHE ارجاع نشده‌اند و از max_age_sec قدیمی‌ترند."""
    try:
        kept = set()
        for item in list(MSG_CACHE.values()):
            p = item.get("media") if isinstance(item, dict) else None
            if p:
                kept.add(str(Path(p).resolve()))
        now = time.time()
        for f in CACHE_DIR.iterdir():
            if not f.is_file():
                continue
            try:
                if str(f.resolve()) in kept:
                    continue
                if now - f.stat().st_mtime > max_age_sec:
                    f.unlink(missing_ok=True)
            except Exception:
                pass
    except Exception:
        log.debug("purge_cache_orphans failed", exc_info=True)


async def _save_message_to_me(r, prefer_forward: bool = True) -> str:
    """هر نوع پیام/مدیا را به Saved Messages می‌فرستد و فایل موقت را از دیسک ربات پاک می‌کند.
    برمی‌گرداند: 'forward' | 'download' | 'text' | 'fail'
    """
    path = None
    try:
        if prefer_forward:
            try:
                await client.forward_messages("me", r)
                return "forward"
            except Exception:
                pass  # fallback به دانلود

        # همه انواع مدیا (عکس، ویدیو، ویس، فایل، استیکر، GIF، ویدئو نوت، ...)
        if r.media and not isinstance(r.media, types.MessageMediaWebPage):
            path = await r.download_media(file=str(CACHE_DIR / f"save_{r.chat_id}_{r.id}"))
            if path:
                caption = (r.raw_text or "")[:1000]
                await client.send_file("me", path, caption=caption, parse_mode=None)
                return "download"
        # فقط متن
        text = (r.raw_text or "").strip()
        if text:
            await client.send_message("me", text[:4000], parse_mode=None)
            return "text"
        return "fail"
    except Exception as e:
        log.warning("save to Saved Messages failed: %s", e, exc_info=True)
        return "fail"
    finally:
        # همیشه فایل موقت را پاک کن تا حافظه/دیسک پر نشود
        _safe_unlink(path)


@cmd("ذخیره")
async def c_save(event, arg):
    r = await event.get_reply_message()
    if not r:
        return await say(event, "❌ روی پیام ریپلای کن.")
    how = await _save_message_to_me(r, prefer_forward=True)
    if how == "fail":
        await say(event, "❌ خطا  ( ذخیره نشد — دوباره تلاش کن )")
    else:
        # متن تأیید مطابق الگوی مرجع
        await say(event, "➺ پیام ذخیره شد :D")
    # پاکسازی فایل‌های یتیم قدیمی (بدون دست زدن به کش ضدحذف فعال)
    try:
        _purge_cache_orphans(3600)
    except Exception:
        pass


# ───────────────────────── سیو مخفی (reply / لینک) ─────────────────────────
_TG_LINK = re.compile(
    r"(?:https?://)?(?:www\.)?t\.me/(?:c/(\d+)|s/([A-Za-z0-9_]+)|([A-Za-z0-9_]+))/(\d+)"
)


async def _resolve_tg_link(link: str):
    """پیامِ پشت لینک t.me را برمیگرداند (کانال خصوصی t.me/c/... هم پشتیبانی میشود)."""
    mt = _TG_LINK.search((link or "").strip())
    if not mt:
        return None, "لینک معتبر تلگرام نیست. مثال: t.me/channel/123"
    cid, _s, username, mid = mt.groups()
    try:
        if cid:
            peer = int("-100" + cid)
        elif username:
            peer = "@" + username
        else:
            return None, "این نوع لینک پشتیبانی نمیشود."
        msg = await client.get_messages(peer, ids=int(mid))
        if isinstance(msg, list):
            msg = msg[0] if msg else None
        if not msg:
            return None, "پیام موردنظر پیدا نشد (شاید حذف شده یا دسترسی ندارید)."
        return msg, None
    except Exception as e:
        return None, f"خطا در خواندن لینک: {type(e).__name__}"


@cmd("سیو", args=True)
async def c_siyo(event, arg):
    """روی هر پیام ریپلای کن `.سیو` یا `.سیو <لینک>` بزن.
    پیام دستور پاک میشود و همهٔ پیامها فقط در Saved Messages می آیند."""
    a = (arg or "").strip()
    src = None
    err = None

    # ۱) لینک جلوی دستور → پیام داخل لینک
    if a:
        src, err = await _resolve_tg_link(a)
    else:
        # ۲) ریپلای → همان پیام (متن، عکس، ویدئو، ویس، فایل، استیکر، ...)
        src = await event.get_reply_message()
        if not src:
            err = "روی پیامی ریپلای کن یا لینک پیام بده."

    # همیشه پیام دستور را پاک کن تا طرف مقابل متوجه ذخیره نشود
    try:
        await event.delete()
    except Exception:
        pass

    if err or src is None:
        return await notify(f"❈ خطا  ( سیو: {err or 'پیامی برای ذخیره پیدا نشد.'} )")

    how = await _save_message_to_me(src, prefer_forward=True)
    if how == "fail":
        await notify("❈ خطا  ( سیو ذخیره نشد )")
    else:
        ch = getattr(src, "chat_id", "?")
        md = getattr(src, "id", "?")
        await notify(f"❈ سیو شد  ( {how} | پیام {md} | چت {ch} )")
    try:
        _purge_cache_orphans(3600)
    except Exception:
        pass


async def _download_to_saved(r):
    """سازگاری با کد قدیمی: دانلود/ارسال به me + پاک کردن فایل موقت."""
    await _save_message_to_me(r, prefer_forward=False)


@cmd("دانلود")
async def c_download(event, arg):
    r = await event.get_reply_message()
    if not r:
        return await say(event, "❌ روی پیام ریپلای کن.")
    how = await _save_message_to_me(r, prefer_forward=False)
    if how == "fail":
        await say(event, "❌ دانلود/ذخیره نشد.")
    else:
        await say(event, "✅ دانلود و در Saved Messages گذاشته شد")
    try:
        _purge_cache_orphans(3600)
    except Exception:
        pass


@cmd("تنظیم واکنش", args=True)
async def c_setreaction(event, arg):
    r = await event.get_reply_message()
    if not r or not arg:
        return await say(event, "❌ ریپلای کن + ایموجی: .تنظیم واکنش 👍")
    store["reactions"][str(r.sender_id)] = arg.strip()
    store.save()
    await say(event, f"✅ واکنش {arg} برای این کاربر")


@cmd("حذف واکنش")
async def c_delreaction(event, arg):
    r = await event.get_reply_message()
    if r:
        store["reactions"].pop(str(r.sender_id), None)
        store.save()
    await say(event, "✅ حذف شد")


@cmd("تنظیم واکنش همگانی", args=True)
async def c_setreactionall(event, arg):
    store["reaction_all"] = arg.strip()
    await say(event, f"✅ واکنش همگانی: {arg}")


@cmd("حذف واکنش همگانی")
async def c_delreactionall(event, arg):
    store["reaction_all"] = ""
    await say(event, "✅ حذف شد")


# ── قالب‌بندی متن ──
def _format_entities(text: str, style: str):
    """Return (text, entities) for common styles."""
    from telethon.tl.types import (
        MessageEntityBold, MessageEntityItalic, MessageEntityUnderline,
        MessageEntityStrike, MessageEntityCode, MessageEntitySpoiler,
        MessageEntityPre,
    )
    n = len(text.encode("utf-16-le")) // 2
    mapping = {
        "bold": MessageEntityBold,
        "بولد": MessageEntityBold,
        "italic": MessageEntityItalic,
        "ایتالیک": MessageEntityItalic,
        "underline": MessageEntityUnderline,
        "زیرخط": MessageEntityUnderline,
        "strike": MessageEntityStrike,
        "خط‌خورده": MessageEntityStrike,
        "کد": MessageEntityCode,
        "code": MessageEntityCode,
        "spoiler": MessageEntitySpoiler,
        "اسپویلر": MessageEntitySpoiler,
    }
    cls = mapping.get(style.lower())
    if not cls or not text:
        return text, []
    return text, [cls(offset=0, length=n)]


@cmd("بولد", "bold", args=True)
async def c_bold(event, arg):
    await _send_formatted(event, arg, "bold")


@cmd("ایتالیک", "italic", args=True)
async def c_italic(event, arg):
    await _send_formatted(event, arg, "italic")


@cmd("زیرخط", "underline", args=True)
async def c_underline(event, arg):
    await _send_formatted(event, arg, "underline")


@cmd("خط‌خورده", "strike", args=True)
async def c_strike(event, arg):
    await _send_formatted(event, arg, "strike")


@cmd("کد", "code", args=True)
async def c_code(event, arg):
    await _send_formatted(event, arg, "code")


@cmd("اسپویلر", "spoiler", args=True)
async def c_spoiler(event, arg):
    await _send_formatted(event, arg, "spoiler")


async def _send_formatted(event, arg, style):
    r = await event.get_reply_message()
    text = (arg or "").strip()
    if not text and r:
        text = r.raw_text or ""
    if not text:
        return await say(event, f"❌ متن بده یا روی پیام ریپلای کن.\nمثال: .{style} سلام")
    text, entities = _format_entities(text, style)
    try:
        await client.send_message(event.chat_id, text, formatting_entities=entities)
        await event.delete()
    except Exception as e:
        await say(event, f"❌ {e}")


@cmd("منشن", args=True)
async def c_mention(event, arg):
    """منشن کاربر با ریپلای یا آیدی/یوزرنیم."""
    uid, user = await get_target(event)
    name = (arg or "").strip()
    if not uid:
        return await say(event, "❌ ریپلای کن یا آیدی بده.")
    if user:
        uname = getattr(user, "username", None)
        display_name = name or display(user)
        if uname:
            await client.send_message(event.chat_id, f"@{uname}")
        else:
            # text mention
            from telethon.tl.types import MessageEntityMentionName
            text = display_name
            ent = [MessageEntityMentionName(offset=0, length=len(text.encode("utf-16-le"))//2, user_id=uid)]
            await client.send_message(event.chat_id, text, formatting_entities=ent)
        await event.delete()
    else:
        await say(event, f"userid: {uid}")


@cmd("ایموجی خودکار", args=True)
async def c_auto_emoji(event, arg):
    a = norm(arg).strip().lower()
    if a in ("روشن", "on"):
        store["auto_emoji"] = True
        await say(event, "✅ ایموجی خودکار روشن (روی پیام‌های ورودی واکنش تصادفی).")
    elif a in ("خاموش", "off"):
        store["auto_emoji"] = False
        await say(event, "✅ ایموجی خودکار خاموش.")
    else:
        state = "روشن" if store.get("auto_emoji") else "خاموش"
        await say(event, f"وضعیت: {state}\n.ایموجی خودکار روشن/خاموش")


@cmd("پین")
async def c_pin(event, arg):
    r = await event.get_reply_message()
    if not r:
        return await say(event, "❌ روی پیام ریپلای کن.")
    await client.pin_message(event.chat_id, r)
    await event.delete()


@cmd("آنپین")
async def c_unpin(event, arg):
    r = await event.get_reply_message()
    if not r:
        return await say(event, "❌ روی پیام ریپلای کن.")
    await client.unpin_message(event.chat_id, r)
    await event.delete()


@cmd("حذف")
async def c_delete(event, arg):
    r = await event.get_reply_message()
    if not r:
        return await say(event, "❌ روی پیام ریپلای کن.")
    await client.delete_messages(event.chat_id, [r.id, event.id])


@cmd("پاکسازی", args=True)
async def c_purge(event, arg):
    a = norm(arg).strip()
    n = min(int(a) if a.isdigit() else 10, 200)
    ids = [m.id async for m in client.iter_messages(event.chat_id, from_user="me", limit=n + 1)]
    await client.delete_messages(event.chat_id, ids)
    m = await client.send_message(event.chat_id, f"🧹 {max(len(ids) - 1, 0)}")
    await asyncio.sleep(2)
    await m.delete()


@cmd("پاکسازی متن", args=True)
async def c_purge_text(event, arg):
    """حذف پیام‌های خودت که حاوی کلمه مشخص هستند."""
    word = (arg or "").strip()
    if not word:
        return await say(event, "❌ مثال: .پاکسازی متن تبلیغ")
    ids = []
    async for m in client.iter_messages(event.chat_id, from_user="me", limit=500):
        if m.raw_text and word.lower() in m.raw_text.lower():
            ids.append(m.id)
            if len(ids) >= 100:
                break
    if not ids:
        return await say(event, "❌ پیامی پیدا نشد.")
    await client.delete_messages(event.chat_id, ids)
    await say(event, f"🧹 {len(ids)} پیام حاوی «{word}» حذف شد.")


@cmd("پاکسازی بین", args=True)
async def c_purge_between(event, arg):
    """حذف پیام‌های خودت بین دو پیام (ریپلای روی اولی + لینک/آیدی دومی، یا دو ریپلای).
    استفاده ساده: روی پیام جدیدتر ریپلای کن و آیدی پیام قدیمی‌تر را بده.
    .پاکسازی بین 12345
    """
    r = await event.get_reply_message()
    a = norm(arg).strip()
    if not r or not a.isdigit():
        return await say(event, "❌ روی پیام ریپلای کن و آیدی پیام دیگر را بده.\nمثال: .پاکسازی بین 12345")
    id1, id2 = r.id, int(a)
    lo, hi = min(id1, id2), max(id1, id2)
    ids = []
    async for m in client.iter_messages(event.chat_id, from_user="me", min_id=lo - 1, max_id=hi + 1):
        if lo <= m.id <= hi:
            ids.append(m.id)
    if not ids:
        return await say(event, "❌ پیامی در این بازه نبود.")
    # delete in chunks
    for i in range(0, len(ids), 100):
        await client.delete_messages(event.chat_id, ids[i:i + 100])
    await say(event, f"🧹 {len(ids)} پیام بین {lo} و {hi} حذف شد.")


@cmd("جستجو", "سرچ پیام", args=True)
async def c_search_msg(event, arg):
    q = (arg or "").strip()
    if not q:
        return await say(event, "❌ مثال: .جستجو کلمه")
    lines = []
    async for m in client.iter_messages(event.chat_id, search=q, limit=15):
        preview = (m.raw_text or "[مدیا]")[:80].replace("\n", " ")
        lines.append(f"• `{m.id}` — {preview}")
    if not lines:
        return await say(event, "❌ چیزی پیدا نشد.")
    await say(event, f"🔎 نتایج برای «{q}»:\n" + "\n".join(lines))


@cmd("جایگزین", "replace", args=True)
async def c_replace(event, arg):
    """جایگزینی در پیام خودت: .جایگزین قدیم | جدید  (ریپلای)"""
    r = await event.get_reply_message()
    if not r or not r.out:
        return await say(event, "❌ روی پیام خودت ریپلای کن.")
    if "|" not in (arg or ""):
        return await say(event, "❌ مثال: .جایگزین سلام | درود")
    old_t, new_t = [x.strip() for x in arg.split("|", 1)]
    text = r.raw_text or ""
    if old_t not in text:
        return await say(event, "❌ آن متن در پیام نیست.")
    await r.edit(text.replace(old_t, new_t), parse_mode=None)
    await event.delete()


@cmd("خواندن", args=True)
async def c_read(event, arg):
    """خواندن (مارک as read) چت فعلی یا نوع خاص.
    .خواندن
    .خواندن پیوی
    .خواندن گروه
    .خواندن کانال
    .خواندن ربات
    """
    a = norm(arg or "").strip().lower()
    await event.delete()

    async def _read_peer(peer):
        try:
            await client(functions.messages.ReadHistoryRequest(peer=peer, max_id=0))
            return True
        except Exception:
            return False

    if not a:
        ok = await _read_peer(await event.get_input_chat())
        msg = await client.send_message(event.chat_id, "✅ خوانده شد" if ok else "❌")
        await asyncio.sleep(2)
        return await msg.delete()

    kinds = {
        "پیوی": "user", "pv": "user", "user": "user",
        "گروه": "group", "group": "group",
        "کانال": "channel", "channel": "channel",
        "ربات": "bot", "bot": "bot",
        "همه": "all", "all": "all",
    }
    kind = kinds.get(a)
    if not kind:
        return await say(event, "❌ گزینه‌ها: پیوی | گروه | کانال | ربات | همه")

    count = 0
    async for d in client.iter_dialogs(limit=200):
        e = d.entity
        is_user = hasattr(e, "bot") and not getattr(e, "bot", False) and d.is_user
        is_bot = getattr(e, "bot", False)
        is_group = d.is_group
        is_channel = d.is_channel and not d.is_group
        match = (
            (kind == "all")
            or (kind == "user" and is_user)
            or (kind == "bot" and is_bot)
            or (kind == "group" and is_group)
            or (kind == "channel" and is_channel)
        )
        if match and d.unread_count:
            if await _read_peer(d.input_entity):
                count += 1
            if count >= 50:
                break
            await asyncio.sleep(0.15)
    msg = await client.send_message(event.chat_id, f"👁 {count} چت خوانده شد.")
    await asyncio.sleep(3)
    await msg.delete()


@cmd("ویرایش", args=True)
async def c_edit(event, arg):
    r = await event.get_reply_message()
    if not r or not r.out or not arg:
        return await say(event, "❌ روی پیام خودت ریپلای کن + متن جدید.")
    await r.edit(arg, parse_mode=None)
    await event.delete()


@cmd("ریپلای", args=True)
async def c_reply(event, arg):
    r = await event.get_reply_message()
    if not r or not arg:
        return await say(event, "❌ ریپلای کن + متن.")
    await event.delete()
    await client.send_message(event.chat_id, arg, reply_to=r.id, parse_mode=None)


@cmd("کپی")
async def c_copy(event, arg):
    r = await event.get_reply_message()
    if not r or not r.raw_text:
        return await say(event, "❌ روی پیام متنی ریپلای کن.")
    await event.delete()
    await client.send_message(event.chat_id, r.raw_text, parse_mode=None)


@cmd("تایپینگ", args=True)
async def c_typing(event, arg):
    a = norm(arg).strip()
    secs = min(max(int(a) if a.isdigit() else 5, 1), 60)
    await event.delete()
    async with client.action(event.chat_id, "typing"):
        await asyncio.sleep(secs)


@cmd("خلاصه چت", args=True)
async def c_digest(event, arg):
    a = norm(arg).strip()
    n = min(max(int(a) if a.isdigit() else 200, 20), 500)
    senders, words = Counter(), Counter()
    media = links = total = 0
    async for m in client.iter_messages(event.chat_id, limit=n):
        total += 1
        senders[display(m.sender) if m.sender else str(m.sender_id)] += 1
        media += 1 if m.media else 0
        t = m.raw_text or ""
        links += len(URL_RE.findall(t))
        words.update(w for w in re.findall(r"\w+", t.lower()) if len(w) >= 3)
    top_s = "\n".join(f"• {k}: {v}" for k, v in senders.most_common(5))
    top_w = "، ".join(w for w, _ in words.most_common(8))
    await say(event, f"📊 {total} پیام آخر\nمدیا: {media} | لینک: {links}\n\nفعال‌ترین‌ها:\n{top_s}\n\nپرتکرارها: {top_w or '—'}")


@cmd("ماکرو افزودن", args=True)
async def c_macro_add(event, arg):
    if "|" not in arg:
        return await say(event, "❌ مثال: .ماکرو افزودن سلام | سلام خوبی؟")
    name, text = [x.strip() for x in arg.split("|", 1)]
    store["macros"][name.lower()] = text
    store.save()
    await say(event, f"✅ ماکرو «{name}» ثبت شد")


@cmd("ماکرو حذف", args=True)
async def c_macro_del(event, arg):
    ok = store["macros"].pop(arg.strip().lower(), None) is not None
    store.save()
    await say(event, "✅ حذف شد" if ok else "❌ پیدا نشد")


@cmd("ماکرو لیست")
async def c_macro_list(event, arg):
    await say(event, "🧩 " + (", ".join(store["macros"]) or "—"))


@cmd("ماکرو", args=True)
async def c_macro_use(event, arg):
    t = store["macros"].get(arg.strip().lower())
    await say(event, t if t else "❌ ماکرو پیدا نشد. «.ماکرو لیست»")


@cmd("رمزنگاری", args=True)
async def c_enc(event, arg):
    if "|" not in arg:
        return await say(event, "❌ مثال: .رمزنگاری کلید | متن")
    key, text = [x.strip() for x in arg.split("|", 1)]
    try:
        await say(event, encrypt_text(key, text))
    except ImportError:
        await say(event, "❌ pip install cryptography")


@cmd("رمزگشایی", args=True)
async def c_dec(event, arg):
    if "|" not in arg:
        return await say(event, "❌ مثال: .رمزگشایی کلید | کد")
    key, blob = [x.strip() for x in arg.split("|", 1)]
    try:
        await say(event, decrypt_text(key, blob))
    except ImportError:
        await say(event, "❌ pip install cryptography")
    except Exception:
        await say(event, "❌ کلید یا کد اشتباه است.")


@cmd("پنل", args=True)
async def c_panel(event, arg):
    if arg not in ("", "کاربر", "پیوی"):
        return
    if not BOT_USERNAME:
        return await say(event, "❌ ربات پنل این سرور هنوز تنظیم نشده. به پشتیبانی اطلاع بدهید.")
    # Inline callbacks cannot recover the destination chat; bind it in the query.
    q, reply_to = f"panel chat {event.chat_id}", None
    if arg == "پیوی":
        results = await client.inline_query(BOT_USERNAME, f"panel chat {ME.id}")
        if not results:
            return await say(event, "❌ ربات پنل پاسخی نداد.")
        await results[0].click("me")
        return await event.delete()
    if arg == "کاربر":
        uid, _ = await get_target(event)
        if not uid:
            return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
        r = await event.get_reply_message()
        q, reply_to = f"user {uid}", (r.id if r else None)
    results = await client.inline_query(BOT_USERNAME, q)
    if not results:
        return await say(event, "❌ جوابی نیامد. در BotFather: /setinline را برای ربات بزن.")
    await results[0].click(event.chat_id, reply_to=reply_to)
    await event.delete()



# ───────────────────────── نظارت و کاربران ─────────────────────────
@cmd("نظارت", "افزودن نظارت")
async def c_watch_add(event, arg):
    uid, user = await get_target(event)
    if not uid:
        return await say(event, "❌ ریپلای کن یا آیدی بده.")
    lst = store.setdefault("watched", [])
    if uid not in lst:
        lst.append(uid)
        store["watched"] = lst
        store.save()
    name = display(user) if user else str(uid)
    await say(event, f"👁 {name} ({uid}) به لیست نظارت اضافه شد.\nپیام‌هایش اعلان می‌شود.")


@cmd("حذف نظارت", "لغو نظارت")
async def c_watch_del(event, arg):
    uid, user = await get_target(event)
    if not uid:
        return await say(event, "❌ ریپلای کن یا آیدی بده.")
    lst = store.setdefault("watched", [])
    if uid in lst:
        lst.remove(uid)
        store["watched"] = lst
        store.save()
        await say(event, f"✅ {uid} از نظارت حذف شد.")
    else:
        await say(event, "❌ در لیست نظارت نیست.")


@cmd("لیست نظارت", "نظارت لیست")
async def c_watch_list(event, arg):
    lst = store.get("watched") or []
    if not lst:
        return await say(event, "👁 لیست نظارت خالی است.")
    lines = []
    for uid in lst:
        lines.append(f"• {uid}")
    await say(event, "👁 کاربران تحت نظارت:\n" + "\n".join(lines))


@cmd("پاکسازی نظارت")
async def c_watch_clear(event, arg):
    store["watched"] = []
    store.save()
    await say(event, "✅ لیست نظارت پاک شد.")


@cmd("لیست سفید")
async def c_whitelist(event, arg):
    """.لیست سفید  — نمایش
    .لیست سفید افزودن (ریپلای)
    .لیست سفید حذف (ریپلای)
    """
    arg = (arg or "").strip().lower()
    lst = store.setdefault("whitelist", [])
    if not arg or arg in ("لیست", "list"):
        return await say(event, "⬜ لیست سفید: " + (", ".join(map(str, lst)) or "—"))

    uid, user = await get_target(event)
    if not uid:
        return await say(event, "❌ ریپلای کن.")

    if arg in ("افزودن", "add", "+"):
        if uid not in lst:
            lst.append(uid)
            store["whitelist"] = lst
            store.save()
        # also treat like special for locks
        if uid not in store["pv_ok"]:
            store["pv_ok"].append(uid)
            store.save()
        await say(event, f"✅ {uid} به لیست سفید اضافه شد.")
    elif arg in ("حذف", "del", "remove", "-"):
        if uid in lst:
            lst.remove(uid)
            store["whitelist"] = lst
            store.save()
        await say(event, f"✅ {uid} از لیست سفید حذف شد.")
    else:
        await say(event, "استفاده: .لیست سفید | .لیست سفید افزودن | .لیست سفید حذف")


@cmd("whois", "هویس", "اطلاعات کامل")
async def c_whois(event, arg):
    uid, user = await get_target(event)
    if not uid and arg.strip().isdigit():
        uid = int(arg.strip())
        try:
            user = await client.get_entity(uid)
        except Exception:
            user = None
    if not uid:
        return await say(event, "❌ ریپلای کن یا آیدی عددی بده.")

    lines = [f"🆔 `{uid}`"]
    if user:
        lines.append(f"👤 {display(user)}")
        if getattr(user, "username", None):
            lines.append(f"🔗 @{user.username}")
        if getattr(user, "phone", None):
            lines.append(f"📱 {user.phone}")
        lines.append(f"🤖 Bot: {getattr(user, 'bot', False)}")
        lines.append(f"⭐ Premium: {getattr(user, 'premium', False)}")
        lines.append(f"📞 Contact: {getattr(user, 'contact', False)}")
        lines.append(f"🚫 Scam: {getattr(user, 'scam', False)}")
        lines.append(f"⚠️ Fake: {getattr(user, 'fake', False)}")
        status = getattr(user, "status", None)
        if status:
            lines.append(f"📶 Status: {type(status).__name__}")
    # lists membership
    in_lists = []
    if uid in store.get("blacklist", []):
        in_lists.append("لیست سیاه")
    if uid in store.get("special", []):
        in_lists.append("ویژه")
    if uid in store.get("watched", []):
        in_lists.append("نظارت")
    if uid in store.get("whitelist", []):
        in_lists.append("لیست سفید")
    if uid in store.get("pv_ok", []):
        in_lists.append("اجازه پیوی")
    if uid in store.get("muted", []):
        in_lists.append("میوت")
    if in_lists:
        lines.append("📋 در لیست‌ها: " + "، ".join(in_lists))
    await say(event, "\n".join(lines))


@cmd("بررسی عضویت", args=True)
async def c_check_member(event, arg):
    """.بررسی عضویت @channel (ریپلای روی کاربر)
    یا .بررسی عضویت @user @channel
    """
    arg = arg.strip()
    uid, user = await get_target(event)
    channel = None
    parts = arg.split()
    if not uid and len(parts) >= 2:
        try:
            user = await client.get_entity(parts[0])
            uid = user.id
            channel = parts[1]
        except Exception as e:
            return await say(event, f"❌ کاربر پیدا نشد: {e}")
    elif parts:
        channel = parts[0]
    if not uid or not channel:
        return await say(event, "❌ مثال: ریپلای روی کاربر + .بررسی عضویت @channel")

    try:
        entity = await client.get_entity(channel)
        participant = await client(functions.channels.GetParticipantRequest(
            channel=entity, participant=uid))
        ptype = type(participant.participant).__name__
        await say(event, f"✅ کاربر عضو است.\nنوع: {ptype}")
    except Exception as e:
        err = str(e)
        if "USER_NOT_PARTICIPANT" in err or "not a member" in err.lower():
            await say(event, "❌ کاربر عضو این کانال/گروه نیست.")
        else:
            await say(event, f"❌ {type(e).__name__}: {e}")


@cmd("آنلاین گزارش", args=True)
async def c_watch_online_toggle(event, arg):
    a = norm(arg).strip().lower()
    if a in ("روشن", "on"):
        store["watch_online"] = True
        await say(event, "✅ گزارش آنلاین‌شدن کاربران تحت نظارت روشن شد.")
    elif a in ("خاموش", "off"):
        store["watch_online"] = False
        await say(event, "✅ گزارش آنلاین‌شدن خاموش شد.")
    else:
        state = "روشن" if store.get("watch_online", True) else "خاموش"
        await say(event, f"وضعیت فعلی: {state}\n.آنلاین گزارش روشن/خاموش")


@cmd("عکس پروفایل", "پروفایل عکس")
async def c_profile_photo(event, arg):
    """دانلود عکس پروفایل کاربر (ریپلای یا آیدی)."""
    uid, user = await get_target(event)
    if not uid and (arg or "").strip().isdigit():
        uid = int(arg.strip())
        try:
            user = await client.get_entity(uid)
        except Exception:
            user = None
    if not uid:
        return await say(event, "❌ ریپلای کن یا آیدی بده.")
    try:
        photos = await client.get_profile_photos(user or uid, limit=3)
        if not photos:
            return await say(event, "❌ عکسی ندارد یا دسترسی نیست.")
        for i, ph in enumerate(photos[:3]):
            path = await client.download_media(ph, file=str(CACHE_DIR / f"pp_{uid}_{i}"))
            await client.send_file(event.chat_id, path, caption=f"🖼 پروفایل {uid} #{i+1}")
            try:
                Path(path).unlink(missing_ok=True)
            except Exception:
                pass
        await event.delete()
    except Exception as e:
        await say(event, f"❌ {type(e).__name__}: {e}")


@cmd("لاگ عضویت", args=True)
async def c_member_log(event, arg):
    """ثبت عضویت/خروج در کانال یا گروه.
    .لاگ عضویت روشن   — برای چت فعلی
    .لاگ عضویت خاموش
    .لاگ عضویت مقصد   — این چت مقصد اعلان‌ها
    .لاگ عضویت لیست
    """
    a = norm(arg or "").strip().lower()
    lst = store.setdefault("member_log_chats", [])
    if a in ("روشن", "on"):
        if event.chat_id not in lst:
            lst.append(event.chat_id)
            store["member_log_chats"] = lst
            store.save()
        await say(event, "✅ لاگ عضویت برای این چت روشن شد.")
    elif a in ("خاموش", "off"):
        if event.chat_id in lst:
            lst.remove(event.chat_id)
            store["member_log_chats"] = lst
            store.save()
        await say(event, "✅ خاموش شد.")
    elif a in ("مقصد", "dest"):
        store["member_log_dest"] = event.chat_id
        store.save()
        await say(event, f"✅ مقصد لاگ: {event.chat_id}")
    elif a in ("لیست", "list"):
        await say(event, "📋 چت‌ها: " + (", ".join(map(str, lst)) or "—")
                  + f"\nمقصد: {store.get('member_log_dest') or 'Saved/اعلان'}")
    else:
        await say(event, "استفاده: .لاگ عضویت روشن|خاموش|مقصد|لیست")


@cmd("خوانده شدن", "read receipt", args=True)
async def c_read_receipt(event, arg):
    """محدود: تلگرام API عمومی read receipt دیگران را نمی‌دهد.
    این دستور فقط وضعیت خوانده‌شدن پیام‌های *خودت* در چت فعلی را تا حد ممکن نشان می‌دهد.
    """
    a = norm(arg or "").strip().lower()
    if a in ("روشن", "on"):
        store["watch_read"] = True
        await say(event, "✅ تلاش برای ثبت خوانده‌شدن پیام‌های خودت روشن شد (محدود).")
    elif a in ("خاموش", "off"):
        store["watch_read"] = False
        await say(event, "✅ خاموش شد.")
    else:
        state = "روشن" if store.get("watch_read") else "خاموش"
        await say(event, f"وضعیت: {state}\n"
                  "نکته: تلگرام اجازهٔ دیدن read receipt دیگران را به سلف‌بات نمی‌دهد؛ "
                  "فقط برای پیام‌های خودت در صورت پشتیبانی کلاینت ممکن است.")



@cmd("اخراج", "kick", args=True)
async def c_kick(event, arg):
    """اخراج یک یا چند کاربر.
    ریپلای + .اخراج
    یا .اخراج @user1 @user2 id3
    """
    targets = []
    r = await event.get_reply_message()
    if r and r.sender_id:
        targets.append(r.sender_id)
    for part in (arg or "").replace(",", " ").split():
        part = part.strip().lstrip("@")
        if not part:
            continue
        try:
            if part.isdigit():
                targets.append(int(part))
            else:
                ent = await client.get_entity(part)
                targets.append(ent.id)
        except Exception:
            pass
    targets = list(dict.fromkeys(targets))
    if not targets:
        return await say(event, "❌ ریپلای کن یا یوزرنیم/آیدی بده.")
    ok, fail = 0, 0
    for uid in targets[:20]:
        try:
            await client.kick_participant(event.chat_id, uid)
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.3)
    await say(event, f"👢 اخراج: {ok} موفق، {fail} ناموفق")


@cmd("پاکسازی لینک", args=True)
async def c_purge_links(event, arg):
    """حذف پیام‌های خودت بین دو پیام که با لینک t.me/... مشخص شده‌اند.
    .پاکسازی لینک لینک۱ لینک۲
    یا ریپلای روی یکی + لینک دیگری.
    """
    import re as _re
    text = (arg or "").strip()
    r = await event.get_reply_message()
    ids = []
    # extract message ids from t.me/c/CHAT/ID or t.me/username/ID
    link_re = _re.compile(r"(?:t\.me|telegram\.me)/(?:c/\d+/|[^/\s]+/)(\d+)")
    for m in link_re.finditer(text):
        ids.append(int(m.group(1)))
    if r:
        ids.append(r.id)
    # also plain numbers
    for part in text.split():
        if part.isdigit():
            ids.append(int(part))
    ids = list(dict.fromkeys(ids))
    if len(ids) < 2:
        return await say(event, "❌ دو لینک پیام یا آیدی بده.\nمثال: .پاکسازی لینک https://t.me/c/123/10 https://t.me/c/123/50")
    lo, hi = min(ids[0], ids[1]), max(ids[0], ids[1])
    to_del = []
    async for m in client.iter_messages(event.chat_id, from_user="me", min_id=lo - 1, max_id=hi + 1):
        if lo <= m.id <= hi:
            to_del.append(m.id)
    if not to_del:
        return await say(event, "❌ پیامی در این بازه نبود.")
    for i in range(0, len(to_del), 100):
        await client.delete_messages(event.chat_id, to_del[i:i + 100])
    await say(event, f"🧹 {len(to_del)} پیام بین {lo} و {hi} حذف شد.")


@cmd("ذخیره زماندار", "ذخیره TTL", args=True)
async def c_ttl_save_toggle(event, arg):
    a = norm(arg or "").strip().lower()
    if a in ("روشن", "on"):
        store["save_ttl"] = True
        store.save()
        await say(event, "✅ ذخیره پیام‌های زمان‌دار روشن شد.\nپیام‌های خودتخریب/TTL به‌محض دریافت کپی می‌شوند.")
    elif a in ("خاموش", "off"):
        store["save_ttl"] = False
        store.save()
        await say(event, "✅ ذخیره زمان‌دار خاموش شد.")
    elif a in ("مقصد", "dest"):
        store["ttl_dest"] = event.chat_id
        store.save()
        await say(event, f"✅ مقصد ذخیره TTL: {event.chat_id}")
    else:
        state = "روشن" if store.get("save_ttl") else "خاموش"
        dest = store.get("ttl_dest") or "Saved Messages"
        await say(event, f"وضعیت: {state}\nمقصد: {dest}\n.ذخیره زماندار روشن|خاموش|مقصد")


@cmd("پشتیبان چت‌ها", "خروجی چندتایی", args=True)
async def c_multi_export(event, arg):
    """خروجی چند چت اخیر به یک فایل JSON.
    .پشتیبان چت‌ها 5        — ۵ دیالوگ اخیر، هر کدام تا ۱۰۰ پیام
    .پشتیبان چت‌ها 3 200    — ۳ دیالوگ، ۲۰۰ پیام
    """
    parts = norm(arg or "").split()
    n_chats = min(int(parts[0]), 15) if parts and parts[0].isdigit() else 5
    per = min(int(parts[1]), 500) if len(parts) > 1 and parts[1].isdigit() else 100
    await say(event, f"⏳ خروجی {n_chats} چت × {per} پیام...")
    result = []
    count = 0
    async for d in client.iter_dialogs(limit=50):
        if count >= n_chats:
            break
        # skip saved messages optional
        title = d.name or str(d.id)
        msgs = []
        async for m in client.iter_messages(d.id, limit=per):
            msgs.append({
                "id": m.id,
                "date": m.date.isoformat() if m.date else None,
                "sender_id": m.sender_id,
                "text": m.raw_text or "",
                "media": type(m.media).__name__ if m.media else None,
            })
        msgs.reverse()
        result.append({"chat_id": d.id, "title": title, "messages": msgs})
        count += 1
        await asyncio.sleep(0.2)
    import io
    data = json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8")
    bio = io.BytesIO(data)
    bio.name = f"chats-backup-{datetime.now(TZ):%Y%m%d-%H%M}.json"
    await client.send_file(event.chat_id, bio, caption=f"📦 {count} چت پشتیبان شد.", parse_mode=None)



# ───────────────────────── event handlers ─────────────────────────
def _aliases():
    global _ALIASES
    if _ALIASES is None:
        _ALIASES = sorted(COMMANDS, key=len, reverse=True)
    return _ALIASES


GATE_OK = {norm(x).lower() for x in (
    "پنل", "راهنما", "سلف روشن", "سلف خاموش", "سلف همگانی روشن", "سلف همگانی خاموش", "تمدید", "انقضا", "انقضا تنظیم", "انقضا حذف",
    "فعالسازی", "فعال‌سازی", "کد ساخت", "کد تمدید", "کد لیست", "احراز", "احراز هویت",
)}



_last_online_status = {}  # uid -> was_online bool

async def on_user_update(event):
    """Report when watched users go online/offline."""
    if not is_active() or not store.get("watch_online", True):
        return
    watched = set(store.get("watched") or [])
    if not watched:
        return
    try:
        uid = event.user_id
        if uid not in watched:
            return
        # online status change
        online = None
        if getattr(event, "online", None) is not None:
            online = bool(event.online)
        elif getattr(event, "status", None) is not None:
            st = event.status
            online = isinstance(st, types.UserStatusOnline)
        if online is None:
            return
        prev = _last_online_status.get(uid)
        if prev is not None and prev == online:
            return
        _last_online_status[uid] = online
        if allowed(uid, "watch_online", 30):
            state = "آنلاین شد 🟢" if online else "آفلاین شد ⚫"
            name = str(uid)
            try:
                u = await client.get_entity(uid)
                name = display(u)
            except Exception:
                pass
            await notify(f"❈ نظارت وضعیت  ( {name} - {uid} | {state} )")
    except Exception:
        log.exception("on_user_update")


async def on_chat_action(event):
    """Log joins/leaves for configured chats."""
    if not is_active(event.chat_id):
        return
    chats = store.get("member_log_chats") or []
    if event.chat_id not in chats:
        return
    try:
        users = []
        if event.user_id:
            users = [event.user_id]
        elif event.users:
            users = list(event.users)
        action = None
        if event.user_joined or event.user_added:
            action = "عضویت 🟢"
        elif event.user_left or event.user_kicked:
            action = "خروج 🔴"
        if not action or not users:
            return
        dest = store.get("member_log_dest") or "me"
        names = []
        for uid in users[:5]:
            try:
                u = await client.get_entity(uid)
                names.append(f"{display(u)} ({uid})")
            except Exception:
                names.append(str(uid))
        title = ""
        try:
            ch = await event.get_chat()
            title = getattr(ch, "title", None) or str(event.chat_id)
        except Exception:
            title = str(event.chat_id)
        text = f"📋 لاگ عضویت — {title}\n{action}: " + "، ".join(names)
        await client.send_message(dest, text)
    except Exception:
        log.exception("on_chat_action")


async def on_command(event):
    text = event.raw_text or ""
    if not text.startswith(PREFIX):
        return
    body = text[len(PREFIX):]
    low = norm(body).lower().rstrip()
    if not low:
        return
    if not is_active() and not any(low == g or low.startswith(g + " ") for g in GATE_OK):
        return
    # سلف در همین چت خاموش است: فقط دستورهای مجاز (پنل، راهنما، سلف روشن، تمدید، انقضا) کار می‌کنند.
    if runtime_support.chat_off(store, event.chat_id) and not any(low == g or low.startswith(g + " ") for g in GATE_OK):
        return
    # bind aliases: .سلام -> .پینگ
    binds = store.get("binds") or {}
    first = low.split(None, 1)[0]
    if first in binds:
        target = binds[first]
        rest = body[len(first):].strip() if " " in body else ""
        body = (target + (" " + rest if rest else "")).strip()
        low = norm(body).lower().rstrip()
    # User-defined system command aliases (Bind is intentionally excluded).
    for custom, original in (store.get("system_command_names") or {}).items():
        custom = norm(custom).lower(); original = norm(original).lower()
        if custom in ("bind", "بایند") or original in ("bind", "بایند"):
            continue
        if custom in COMMANDS and original in COMMANDS:
            func, takes = COMMANDS[original]
            if low == custom or (takes and low.startswith(custom + " ")):
                arg = body[len(custom):].strip() if " " in body else ""
                STATS["commands"] += 1
                try:
                    await func(event, arg)
                    if globals().get("refresh_panels"):
                        await refresh_panels()
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 1)
                except Exception as e:
                    log.exception("custom command %s failed", custom)
                    await say(event, f"❌ {type(e).__name__}: {str(e)[:180]}")
                return
    for alias in _aliases():
        func, takes = COMMANDS[alias]
        if low == alias:
            arg = ""
        elif takes and low.startswith(alias + " "):
            arg = body[len(alias):].strip()
        else:
            continue
        STATS["commands"] += 1
        try:
            await func(event, arg)
            if globals().get("refresh_panels"):
                await refresh_panels()
        except FloodWaitError as e:
            await asyncio.sleep(e.seconds + 1)
        except Exception as e:
            log.exception("command %s failed", alias)
            try:
                if store.get("show_errors", True):
                    await say(event, f"❌ {type(e).__name__}: {e}")
            except Exception:
                pass
        return


async def _delayed_delete(event, secs):
    await asyncio.sleep(secs)
    if not is_active():
        return
    try:
        await event.delete()
    except Exception:
        pass


def _is_command_text(text: str) -> bool:
    """آیا متن، یک دستور سلف است؟ (برای محافظت از حذف خودکار در حالت بدون نقطه)"""
    low = norm(text or "").lower().rstrip()
    if not low:
        return False
    for a in _aliases():
        if low == a or (COMMANDS[a][1] and low.startswith(a + " ")):
            return True
    return False


async def on_outgoing_autodel(event):
    if not is_active(event.chat_id):
        return
    if not store["autodel"] or event.chat_id == getattr(ME, "id", None):
        return
    text = (event.raw_text or "").strip()
    if PREFIX:
        if text.startswith(PREFIX):
            return
    elif _is_command_text(text):
        # دستورات بدون نقطه نباید توسط «حذف خودکار» پاک شوند
        return
    asyncio.create_task(_delayed_delete(event, store["autodel_secs"]))


MSG_CACHE: "OrderedDict[int, dict]" = OrderedDict()
FLOOD = defaultdict(deque)


def _drop(item):
    if item and item.get("media"):
        Path(item["media"]).unlink(missing_ok=True)


async def cache_message(event, sender):
    purge_group_cache(MSG_CACHE, _drop)
    if not event.is_private:
        return
    _d = getattr(event, "date", None)
    item = {"chat_id": event.chat_id, "uid": sender.id, "name": display(sender), "text": event.raw_text or "", "media": None,
            "where": ("پیوی کاربر" if getattr(event, "is_private", False)
                      else ("گروه" if getattr(event, "is_group", False) else "کانال")),
            "date": _d, "time": (_d.astimezone(TZ).strftime("%H:%M:%S %Y/%m/%d")
                                 if isinstance(_d, datetime) else datetime.now(TZ).strftime("%H:%M:%S %Y/%m/%d"))}
    if (store["savemedia"] and event.media
            and not isinstance(event.media, types.MessageMediaWebPage)
            and event.file and (event.file.size or 0) <= MAX_MEDIA):
        try:
            item["media"] = await event.download_media(file=str(CACHE_DIR / f"history_{event.chat_id}_{event.id}"))
        except Exception:
            log.warning("media cache failed", exc_info=True)
    MSG_CACHE[(event.chat_id, event.id)] = item
    while len(MSG_CACHE) > MAX_CACHE:
        _drop(MSG_CACHE.popitem(last=False)[1])


def moderation_hit(text) -> bool:
    low = (text or "").lower()
    if store["filter_links"] and URL_RE.search(low):
        return True
    return any(w and w in low for w in store["blockwords"])


# ───────────────────────── Advanced PV Locks ─────────────────────────
LOCK_NAMES = {
    "text": "متن",
    "forward": "فوروارد",
    "fa": "متن فارسی",
    "en": "متن انگلیسی",
    "photo": "عکس",
    "sticker": "استیکر",
    "premium_emoji": "ایموجی پرمیوم",
    "gif": "GIF",
    "video": "ویدئو",
    "video_note": "ویدئوی سلفی",
    "audio": "آهنگ",
    "voice": "ویس",
    "file": "فایل",
    "contact": "مخاطب",
    "username": "نام کاربری",
    "button": "دکمه شیشه‌ای",
    "location": "لوکیشن",
    "link": "لینک",
    "mention": "منشن",
}

# Persian/Arabic unicode ranges roughly
_FA_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
_EN_RE = re.compile(r"[A-Za-z]")


def detect_locks(event) -> list:
    return detect_message_locks(event)


def locks_triggered(event) -> list:
    """Return list of currently ENABLED locks that this message hits."""
    locks = store.get("locks") or {}
    hits = detect_locks(event)
    return [k for k in hits if locks.get(k)]


def chat_locks_triggered(event) -> list:
    """قفل‌های اختصاصی همین پیوی (صفحهٔ ۸ پنل) که این پیام را می‌گیرند."""
    cl = (store.get("chat_locks") or {}).get(str(event.chat_id)) or {}
    if not cl or not any(cl.values()):
        return []
    return [k for k in detect_locks(event) if cl.get(k)]


async def on_incoming(event):
    if not is_active(event.chat_id):
        return
    if await enforce_chat_locks(event):
        return
    try:
        sender = await event.get_sender()
    except Exception:
        return
    if sender is None or getattr(sender, "bot", False) or sender.id == 777000:
        return
    uid = sender.id
    contact = bool(getattr(sender, "contact", False))

    if uid in store["blacklist"]:
        # فحش خودکار به دشمن
        await handle_enemy_curse(event, uid)
        if store.get("curse_delete", True):
            try:
                await event.delete(revoke=False)
            except Exception:
                pass
        if store["block_blacklisted"]:
            try:
                await client(functions.contacts.BlockRequest(id=await event.get_input_sender()))
            except Exception:
                pass
        return

    if store["antispam"] and not contact:
        dq, now = FLOOD[uid], time.time()
        dq.append(now)
        while dq and now - dq[0] > 10:
            dq.popleft()
        if len(dq) >= 8:
            FLOOD.pop(uid, None)
            try:
                await client(functions.contacts.BlockRequest(id=await event.get_input_sender()))
            except Exception:
                pass
            await notify(f"❈ ضد اسپم  ( {display(sender)} - {uid} | بلاک شد )")
            return

    # ── Advanced PV Locks ──
    if not contact and uid not in store["pv_ok"]:
        # Legacy full lock
        if store["pvlock"]:
            if store["pv_text"] and allowed(uid, "pvlock", 6 * 3600):
                await event.reply(store["pv_text"])
            try:
                await event.delete(revoke=False)
            except Exception:
                pass
            if allowed(uid, "pvlock_note", 3600):
                await notify(f"❈ قفل پیوی  ( پیام از {display(sender)} - {uid} حذف شد | اجازه: اجازه )")
            return

        # Granular locks
        triggered = locks_triggered(event)
        if triggered:
            try:
                await event.delete(revoke=False)
            except Exception:
                pass
            names = "، ".join(LOCK_NAMES.get(k, k) for k in triggered)
            if allowed(uid, "lock_note", 1800):
                await notify(f"❈ قفل  ( {names} | پیام از {display(sender)} - {uid} حذف شد )")
            return

    if moderation_hit(event.raw_text):
        try:
            await event.delete(revoke=False)
        except Exception:
            pass
        return

    if store["savedelete"] or store["saveedit"]:
        await cache_message(event, sender)

    # Timed / self-destruct / view-once
    if store.get("save_ttl"):
        msg = event.message
        ttl = getattr(msg, "ttl_period", None) or getattr(msg, "ttl_seconds", None)
        media = getattr(msg, "media", None)
        is_ttl_media = False
        if media is not None and getattr(media, "ttl_seconds", None):
            ttl = ttl or media.ttl_seconds
            is_ttl_media = True
        if ttl or is_ttl_media:
            try:
                dest = (store.get("realms") or {}).get("save_ttl") or store.get("ttl_dest") or "me"
                text = event.raw_text or "[مدیا زمان‌دار]"
                who = display(sender) if sender else "?"
                cap = f"⏱ پیام زمان‌دار از {who} ({uid})\nTTL: {ttl or '?'}s\n{text[:500]}"
                if event.media and not isinstance(event.media, types.MessageMediaWebPage):
                    fpath = await event.download_media(file=str(CACHE_DIR / f"ttl_{event.chat_id}_{event.id}"))
                    if fpath:
                        await client.send_file(dest, fpath, caption=cap, parse_mode=None)
                        try:
                            Path(fpath).unlink(missing_ok=True)
                        except Exception:
                            pass
                    else:
                        await client.send_message(dest, cap + "\n(دانلود مدیا ناموفق)")
                else:
                    await client.send_message(dest, cap)
            except Exception:
                log.warning("ttl save failed", exc_info=True)

    # واکنشها اکنون تک مرجع دارند (ex3_manage.on_react_chat) تا روی هر پیام
    # فقط یک ایموجی زده شود؛ کد قدیمی اینجا دومین واکنش را اضافه میکرد.

    # ── نظارت (watch) ──
    if uid in store.get("watched", []):
        if allowed(uid, "watch_notify", 2):
            txt = (event.raw_text or "[مدیا/بدون متن]")[:400]
            await notify(f"❈ نظارت  ( {display(sender)} - {uid} )\n{txt}")

    # ── تنظیم عشق (love) ──
    if uid in store.get("love_users", []) and store.get("love_replies"):
        if allowed(uid, "love_reply", 30):
            love_replies = [
                "❤️ دوست دارم",
                "💕 همیشه پیشم باش",
                "😍 قشنگمی",
                "💖 فقط تو",
                "🥰 دلم برات تنگ شده",
            ]
            try:
                await event.reply(random.choice(love_replies))
            except Exception:
                pass

    # Typing scopes are handled once by ex3_manage.on_typing_users for
    # both private chats and groups.

    low = (event.raw_text or "").lower()
    if store["autoreply"] and not store.get("no_reply"):
        for kw, ans in store["replies"].items():
            if kw and kw in low:
                if allowed(uid, "r:" + kw, 5):
                    STATS["autoreplies"] += 1
                    await event.reply(ans)
                return
        if store["auto_text"] and allowed(uid, "auto", 3600):
            STATS["autoreplies"] += 1
            await event.reply(store["auto_text"])
            return

    if store["secretary"] and store["sec_text"] and allowed(uid, "sec", store.get("sec_cool_min", 360) * 60):
        await event.reply(store["sec_text"])
        await notify(f"❈ منشی  ( {display(sender)} - {uid} | پیام جدید )\n{(event.raw_text or '—')[:200]}")


async def on_group(event):
    if not is_active(event.chat_id):
        return
    purge_group_cache(MSG_CACHE, _drop)
    if await enforce_chat_locks(event):
        return
    # فحش به دشمن در گروه (حتی اگر گروه در لیست مدیریت نباشد)
    try:
        sender = await event.get_sender()
        if sender and not getattr(sender, "bot", False) and sender.id in store.get("blacklist", []):
            await handle_enemy_curse(event, sender.id)
            if store.get("curse_delete", True):
                try:
                    await event.delete()
                except Exception:
                    pass
            return
    except Exception:
        pass

    if event.chat_id not in store["mod_chats"]:
        return
    if moderation_hit(event.raw_text):
        try:
            await event.delete()
        except Exception:
            pass


async def _send_notice(dest, text: str, media=None):
    """ارسال اعلان به مقصد با فونت بولد و بدون ایموجیهای اضافه."""
    ents = _bold_entities(text[:4000])
    if media and Path(media).exists():
        return await client.send_file(dest, media, caption=text[:1000], parse_mode=None,
                                      formatting_entities=_bold_entities(text[:1000]))
    return await client.send_message(dest, text[:4000], parse_mode=None, formatting_entities=ents)


async def on_deleted(event):
    purge_group_cache(MSG_CACHE, _drop)
    if getattr(event, "chat_id", None) is not None and event.chat_id < 0:
        return
    if not is_active(getattr(event, "chat_id", None)) or not store["savedelete"]:
        return
    items = []
    for mid in event.deleted_ids:
        for key, item in list(MSG_CACHE.items()):
            cached_mid = key[1] if isinstance(key, tuple) else key
            if cached_mid == mid and (not getattr(event, "chat_id", None) or item.get("chat_id") == event.chat_id):
                MSG_CACHE.pop(key, None)
                items.append(item)
    if not items:
        return
    dest = (store.get("realms") or {}).get("save_delete") or "me"
    try:
        if len(items) > 5:
            # بیش از ۵ پیام حذفشده → فایل txt با تایم، ارسالکننده و متن
            lines = ["زمان ارسال | ارسال کننده | متن"]
            for it in items:
                lines.append(f"{_msg_time(it)} | {it.get('name') or '—'} ({it.get('uid') or '—'}) | "
                             f"{(it.get('text') or '—').replace(chr(10), ' ')}")
            blob = "\n".join(lines).encode("utf-8")
            senders = []
            for it in items:
                nm = it.get("name") or "—"
                if nm not in senders:
                    senders.append(nm)
            who = senders[0] if len(senders) == 1 else f"{len(senders)} کاربر"
            caption = (f"➺ ( {len(items)} ) پیام از کاربر ( {who} ) حذف شد!\n"
                       f"➺ فایل متن پیام‌ها پیوست شد")
            await client.send_file(dest, io.BytesIO(blob),
                                   filename=f"deleted_{datetime.now(TZ):%Y%m%d_%H%M%S}.txt",
                                   caption=caption, parse_mode=None,
                                   formatting_entities=_bold_entities(caption))
            if store.get("backup_channel"):
                await client.send_file(store["backup_channel"], io.BytesIO(blob),
                                       filename=f"deleted_{datetime.now(TZ):%Y%m%d_%H%M%S}.txt",
                                       caption=caption, parse_mode=None,
                                       formatting_entities=_bold_entities(caption))
        else:
            for it in items:
                text = deleted_notice(it, it.get("where") or "پیوی کاربر")
                await _send_notice(dest, text, media=it.get("media"))
                if store.get("backup_channel"):
                    await _send_notice(store["backup_channel"], text, media=it.get("media"))
    finally:
        for it in items:
            _drop(it)


async def on_edited(event):
    purge_group_cache(MSG_CACHE, _drop)
    if not event.is_private:
        return
    if not is_active(getattr(event, "chat_id", None)) or not store["saveedit"]:
        return
    item = MSG_CACHE.get((event.chat_id, event.id))
    new = event.raw_text or ""
    if item and item["text"] != new:
        msg = edited_notice(item, new, item.get("where") or "پیوی کاربر")
        dest = (store.get("realms") or {}).get("save_edit")
        if dest:
            await _send_notice(dest, msg)
        else:
            await notify(msg)
        item["text"] = new


async def main():
    global client, ME

    # Prefer StringSession (for Railway / VPS / Docker). Fallback to file session for local use.
    if SESSION_STRING:
        client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
        log.info("Using StringSession (headless / Railway mode)")
    else:
        client = TelegramClient(str(DATA / SESSION), API_ID, API_HASH)
        log.info("Using file session: %s", DATA / SESSION)

    await client.start()  # first run (file mode): asks phone number + login code
    global PREFIX
    if store.get("prefix_custom"):
        PREFIX = store.get("prefix_custom")
    elif store.get("prefix_off"):
        PREFIX = ""  # کاربر «حذف علامت» زده: حالت اصلی بدون علامت
    ME = await client.get_me()
    log.info("Logged in as %s (%s)", display(ME), ME.id)
    log.info("Storage backend: %s", store.backend() if hasattr(store, "backend") else "json")

    client.add_event_handler(on_self_gate, events.NewMessage())
    client.add_event_handler(on_command, events.NewMessage(outgoing=True))
    client.add_event_handler(on_outgoing_autodel, events.NewMessage(outgoing=True))
    client.add_event_handler(on_incoming, events.NewMessage(incoming=True, func=lambda e: e.is_private))
    client.add_event_handler(on_group, events.NewMessage(incoming=True, func=lambda e: e.is_group))
    client.add_event_handler(on_deleted, events.MessageDeleted())
    client.add_event_handler(on_edited, events.MessageEdited(incoming=True))
    client.add_event_handler(on_lock_edited, events.MessageEdited(incoming=True))
    client.add_event_handler(on_user_update, events.UserUpdate)
    client.add_event_handler(on_chat_action, events.ChatAction)

    import sys
    import extras
    asyncio.create_task(extras.setup(sys.modules[__name__])())
    import extras2
    extras2.setup(sys.modules[__name__])
    import extras3
    extras3.setup(sys.modules[__name__])
    import extras_self
    extras_self.setup(sys.modules[__name__])
    # تمام ماژولها دستورهایشان را ثبت کردند — کش نامها را تازه کن
    global _ALIASES
    _ALIASES = None
    asyncio.create_task(clock_loop())
    asyncio.create_task(tick_loop())
    if BOT_TOKEN:
        import panel
        hooks = SimpleNamespace(set_toggle=set_toggle, apply_profile=apply_profile, clock_text=clock_text,
                                rotate_now=rotate_now, set_mute=set_mute, about_text=about_text)

        async def _start_panel():
            """ربات پنل؛ اگر FloodWait بدهد سلف نمی‌میرد و بعد از انقضا دوباره تلاش می‌کند."""
            while True:
                try:
                    # Panel bot can stay file-based or also use a separate string if needed
                    bot = TelegramClient(str(DATA / "panel_bot"), API_ID, API_HASH)
                    await bot.start(bot_token=BOT_TOKEN)
                    panel.register(bot, client, ME.id, store, hooks)
                    log.info("Panel bot online: @%s", (await bot.get_me()).username)
                    return
                except FloodWaitError as e:
                    wait = int(getattr(e, "seconds", 60)) + 5
                    log.warning("panel bot FloodWait %ss; self keeps running, retry later", wait)
                    await asyncio.sleep(wait)
                except Exception:
                    log.exception("panel bot start failed; retry in 120s")
                    await asyncio.sleep(120)

        asyncio.create_task(_start_panel())
    else:
        log.info("BOT_TOKEN not set -> inline panel disabled")
    await client.run_until_disconnected()



async def enforce_chat_locks(event):
    if not is_active() or getattr(event, "out", False):
        return False
    hits = chat_locks_triggered(event)
    if not hits:
        return False
    try:
        await event.delete(revoke=not event.is_private)
        return True
    except Exception:
        log.warning("Cannot enforce local locks in chat %s (delete permission required)", event.chat_id, exc_info=True)
        return False


async def on_lock_edited(event):
    await enforce_chat_locks(event)


if __name__ == "__main__":
    asyncio.run(main())
