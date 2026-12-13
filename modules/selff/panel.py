"""پنل دکمه‌ای پیشرفته به سبک سلف‌بات‌های فارسی (شبیه HelperSelfBot / SelfExpireBot).
۱۰ صفحه + پنل عملیات روی کاربر.
"""
import os
import logging
import asyncio
import re
import hashlib
import time
from datetime import datetime
from contextvars import ContextVar
from panel_live import BoldParser, LivePanels
from runtime_support import closed_text, confirmation, FORMAT_LABELS, chat_off, set_chat_off
from panel_scope import bind_buttons, chat_id, split_callback, split_query, toggle_chat
from telethon import Button, events, functions, types
from telethon.errors import MessageNotModifiedError

log = logging.getLogger("topy.panel")

PAGES = 10
FA_NUM = "۰۱۲۳۴۵۶۷۸۹"
EMOJIS = ["❤️", "👍", "🔥", "😂", "😍", "🎉", "🤝", "😎", "💯", "✨"]

# فونت‌ها
FONTS = [
    ("fa", "فارسی"),
    ("en", "English"),
    ("bold", "Bold"),
    ("circle", "دایره ①②"),
    ("dcircle", "دایره سیاه ➊➋"),
    ("double", "دوخطی 𝟘𝟙"),
    ("mono", "مونو 𝟶𝟷"),
    ("sans", "سنس 𝟢𝟣"),
    ("sansbold", "سنس بولد 𝟬𝟭"),
    ("super", "بالانویس ¹²"),
    ("sub", "زیرنویس ₁₂"),
    ("full", "عریض １２"),
    ("ar", "عربی ١٢"),
    ("negative_circle", "دایره منفی ❶❷"),
    ("parenthesized", "پرانتزی ⑴⑵"),
    ("double_circle", "دایره دوگانه ①⃝"),
    ("brahmi", "براهمی"),
    ("gurmukhi", "گورمخی"),
    ("tibetan", "تبتی"),
    ("zalgo", "ژولیده"),
    ("mixfull", "ترکیبی"),
    ("javanese", "جاوه‌ای"),
    ("cuneiform", "میخی"),
]


_ITALIC_PREFIXES = ("لطفا", "❈ لطفا", "❈ لیست")


def mark(v: bool) -> str:
    return "( ✔️ )" if v else "( ✖️ )"


def fa(n) -> str:
    return "".join(FA_NUM[int(c)] for c in str(n))


def register(bot, userbot, owner_id, store, hooks):
    # Callback/query tasks must never share a mutable 'last opened chat'.
    panel_chat = ContextVar("panel_chat", default=None)
    panel_page = ContextVar("panel_page", default=None)
    unknown_chat = (
        "⚠️ چت این پنل مشخص نیست. پنل را ببند و دستور پنل را در چت موردنظر دوباره بزن."
    )

    # ───────────────────────── helpers ─────────────────────────
    info_texts = {
        "fmt": ("قالببندی همگانی روی تمام پیامهای ارسالی اعمال میشود. "
                "برای تنظیم قالب هر چت، از دستور مربوطه در راهنما استفاده کن."),
    }

    _fa_base = globals()["fa"]

    def fa(n):
        """در حالت انگلیسی اعداد هم لاتین میشوند."""
        return str(n) if store.get("lang") == "en" else _fa_base(n)

    EN_MAP = {
        "لطفا یکی از گزینه های زیر را انتخاب کنید:": "Please choose one of the options below:",
        "حالتی که میخواهید روشن/خاموش کنید را انتخاب کنید": "Choose a toggle to switch on / off",
        "تنظیمات ساعت و فونت": "Clock & font settings",
        "ساعت فعلی": "Current time", "قالب عنوان": "Name template", "قالب بیو": "Bio template",
        "اکشنهای نمایشی": "Display actions", "ابزارهای خودکار و فیلتر": "Automation & filters",
        "قفلهای پیوی": "Private chat locks", "منشی، عضویت و محافظت": "Secretary, joins & protection",
        "حالت محافظت": "Protection mode", "زمان آرام": "Calm time", "کانال عضویت": "Join channel",
        "تنظیم نشده": "not set", "فیلتر کلمه": "Word filter", "فیلتر لینک": "Link filter",
        "پاکسازی کلمات مسدود": "Clear blocked words", "ذخیره خودکار استوری": "Auto-save stories",
        "خواندن واکنش": "Read reactions", "آنلاین ماندن": "Stay online", "حذف خودکار": "Auto delete",
        "ساعت در نام": "Clock in name", "ساعت در بیو": "Clock in bio", "تاریخ در بیو": "Date in bio",
        "فونت تصادفی": "Random font", "فونت انگلیسی همگانی": "Global English font",
        "فونت فارسی همگانی": "Global Persian font", "فونت انگلیسی": "English font",
        "فونت فارسی": "Persian font", "نمونه": "Sample", "بازگشت": "Back", "لغو": "Cancel",
        "پنل کلاسیک": "Classic panel", "راهنما": "Guide", "خانه": "Home", "بستن": "Close",
        "مدرن": "Modern", "کلاسیک": "Classic", "انگلیسی": "English", "فارسی": "Persian",
        "共同的": "", "سکوت پیوی": "DM silence", "سکوت": "Silence", "خوش آمدگویی": "Welcome",
        "عضویتاجباری": "Force join", "عضویت اجباری": "Force join", "عضویت": "Membership",
        "تایید خودکار": "Auto approve", "خروج خودکار": "Auto leave", "ترجمه": "Translate",
        "حالت ترجمه": "Translate mode", "نبودن پاسخ سریع": "Quick replies",
        "پاسخها": "Quick replies", "منوی سریع": "Quick menu", "حالت ربات": "Bot mode",
        "ذخیرهپیوی": "Save DMs", "ذخیره زماندار": "Timed save", "ذخیره پروفایل": "Save profile",
        "ذخیره حذف": "Save deleted", "ذخیره ویرایش": "Save edits", "ذخیره": "Save",
        "تایپینگ همگانی": "Global typing", "تایپینگ پیوی ها": "Typing in DMs",
        "تایپینگ گروه ها": "Typing in groups", "تایپینگ": "Typing", "تگ همگانی": "Global tag",
        "تیک همگانی": "Global read", "تیک پیوی ها": "Read DMs", "تیک گروه ها": "Read groups",
        "تیک کانالها": "Read channels", "فحش من": "My insults", "زمان دشمن": "Enemy timer",
        "حذف پیام دشمن": "Delete enemy message", "هشتگ همگانی": "Global hashtag", "هشتگ": "Hashtag",
        "امضا": "Signature", "امضا همگانی": "Global signature", "شکلک همگانی": "Global shape",
        "پوکر همگانی": "Global poker", "کج نویس": "Italic", "خط نویس": "Strike",
        "اندرلاین": "Underline", "اسپویلر": "Spoiler", "بولد": "Bold", "کد": "Code",
        "اکشن همگانی": "Global action", "تصادفی": "Random", "ارسال عکس / فایل": "Send photo / file",
        "ضبط / ارسال ویس": "Record / send voice", "ویدئو سلفی": "Video note", "حرف زدن": "Speaking",
        "در حال بازی / انتخاب استیکر": "Playing / picking sticker", "ضبط / ارسال ویدئو": "Record / send video",
        "منشی پیشرفته": "Smart secretary", "منشی افلاینی": "Offline secretary", "منشی": "Secretary",
        "حالت بلاک": "Block mode", "خطای محافظت": "Protection warning",
        "حذف پیام خطا": "Delete warning", "تعداد": "Count", "دقیقه": "min", "ثانیه": "sec",
        "پیام": "message", "پیامها": "messages", "آنتی اسپم": "Anti-spam", "زمانبندی": "Scheduler",
        " Bryce": "", "قفل متن": "Lock text", "قفل فوروارد": "Lock forwards",
        "قفل لوکیشن": "Lock location", "قفل فارسی": "Lock Persian", "قفل انگلیسی": "Lock English",
        "قفل ایموجی پرمیوم": "Lock premium emoji", "قفل عکس": "Lock photos",
        "قفل استیکر": "Lock stickers", "قفل گیف": "Lock GIFs", "قفل ویدئو": "Lock videos",
        "قفل ویدئو سلفی": "Lock video notes", "قفل آهنگ": "Lock music", "قفل ویس": "Lock voice",
        "قفل فایل": "Lock files", "قفل مخاطب": "Lock contacts", "قفل نام کاربری": "Lock usernames",
        "قفل دکمه شیشه ای": "Lock inline buttons", "قفل لینک": "Lock links", "قفل منشن": "Lock mentions",
        "روی پیام کاربر ریپلای کن": "Reply to the user's message",
        "برای": "for", "از": "from", "در": "in", "با": "with", "را": "", "متن": "text",
        "همگانی": "global", "همه": "all", "چت": "chat", "گروه": "group", "پیوی": "DM",
        "کانال": "channel", "کاربر": "user", "صفحه": "page", "وضعیت": "status", "فعال": "active",
        "دستور": "command", "دستورها": "commands", "انتخاب": "choose", "گزینه": "option",
        "تنظیم": "set", "تنظیمات": "settings", "افزودن": "add", "نمایش": "show", "لیست": "list",
        "روشن": "on", "خاموش": "off", "زبان": "language", "ساعت": "clock", "تاریخ": "date",
        "زمان": "time", "فونت": "font", "محافظت": "protection", "اسپم": "spam", "تیک": "read",
        "تگ": "tag", "واکنش": "reaction", "خواندن": "read", "اکشن": "action", "بنر": "banner",
        "کامنت": "comment", "تولد": "birthday", "هشدار": "warning", "عشق": "love", "فیلتر": "filter",
        "کلمه": "word", "لینک": "link", "قفل": "lock", "عکس": "photo", "استیکر": "sticker",
        "ویدئو": "video", "ویس": "voice", "فایل": "file", "مخاطب": "contact", "لوکیشن": "location",
        "منشن": "mention", "دکمه": "button", "آهنگ": "music", "عضویت": "join", "اجباری": "forced",
        "تایید": "approve", "خودکار": "auto", "خروج": "leave", "پاکسازی": "clear", " jog": "",
    }
    # حذف ورودیهای خالی و مرتبسازی بر اساس طول (عبارتهای بلندتر اول)
    EN_ITEMS = sorted(((k, v) for k, v in EN_MAP.items() if k and v), key=lambda kv: -len(kv[0]))

    def loc(s):
        """ترجمهٔ کلی پنل کلاسیک به انگلیسی هنگام تغییر زبان."""
        if store.get("lang") != "en":
            return s
        s = str(s).replace("\u200c", "")
        for fa_s, en_s in EN_ITEMS:
            s = s.replace(fa_s, en_s)
        return s


    async def pedit(event, text, **kw):
        """ویرایش پیام پنل با فونت بولد + ایتالیک پیشفرض (سازگار با تم ربات)."""
        if kw.get("parse_mode") is None and "formatting_entities" not in kw:
            from telethon.tl.types import MessageEntityBold, MessageEntityItalic
            t = str(text)
            length = len(t.encode("utf-16-le")) // 2
            kw["formatting_entities"] = [
                MessageEntityBold(offset=0, length=length),
                MessageEntityItalic(offset=0, length=length),
            ]
        if "buttons" in kw:
            kw["buttons"] = bind_buttons(kw["buttons"], panel_chat.get())
        result = await event.edit(text, **kw)
        skip = None
        if hasattr(event, "query") and panel_page.get() is not None and kw.get("buttons") is not None:
            message = event.query.msg_id
            direct = None if isinstance(message, (types.InputBotInlineMessageID, types.InputBotInlineMessageID64)) else getattr(event, "chat_id", None)
            skip = live.remember(message, panel_chat.get(), panel_page.get(), direct_chat=direct)
        await live.refresh(skip=skip)
        return result

    def ibtn(label: str, message: str):
        """Button that explains the matching command instead of silently doing nothing."""
        try:
            import guide
            message = guide.strip_cmd_dots(message)
        except Exception:
            pass
        key = hashlib.sha1(message.encode("utf-8")).hexdigest()[:12]
        info_texts[key] = message
        return Button.inline(label, ("i:" + key).encode("ascii"))

    # برچسب فارسی کلیدها — برای پیام تأیید بعد از هر تاگل
    TOGGLE_LABELS = {
        "self_on": "سلف", "self_public": "سلف همگانی", "self_off_chats": "سلف در این چت",
        "title_on": "اسم", "bio_on": "بیوگرافی",
        "stay_online": "آنلاینی", "anti_login": "آنتی لاگین", "title_clock": "عنوان",
        "savedelete": "ذخیره حذف", "autoreply": "پاسخ خودکار", "banner_on": "بنر",
        "comment_on": "کامنت", "birthday_on": "تولد", "warning_on": "هشدار",
        "pv_silence": "سکوت پیوی", "welcome_on": "خوش آمدگویی", "fj_on": "عضویت اجباری",
        "auto_approve": "تایید خودکار", "leave_auto": "خروج خودکار", "tr_out_on": "ترجمه خروجی",
        "save_pv": "ذخیره پیوی", "savemedia": "ذخیره مدیا", "save_ttl": "ذخیره زمان‌دار",
        "save_profile": "ذخیره پروفایل", "saveedit": "ذخیره ویرایش",
        "quickreply_on": "پاسخ سریع", "quickmenu_on": "منوی سریع", "no_reply": "نبودن پاسخ سریع",
        "bot_mode": "حالت ربات", "love_on": "عشق", "ampm": "AM/PM", "random_clock": "فونت تصادفی",
        "name_time": "ساعت در نام", "bio_time": "ساعت در بیو", "bio_date": "تاریخ در بیو",
        "typing_public": "تایپینگ همگانی", "typing_pvs": "تایپینگ پیوی‌ها", "typing_groups": "تایپینگ گروه‌ها",
        "tag_global": "تگ همگانی", "tick_global": "تیک همگانی",
        "tick_pvs": "تیک پیوی‌ها", "tick_groups": "تیک گروه‌ها", "tick_channels": "تیک کانال‌ها",
        "tags_on": "هشتگ پایان", "sig_on": "امضا همگانی", "hash_global": "هشتگ همگانی", "wrap_global": "شکلک همگانی",
        "poker_global": "پوکر همگانی", "prot_on": "حالت محافظت", "sec_smart": "منشی پیشرفته",
        "sec_off": "منشی آفلاین", "comment_on": "کامنت", "banner_on": "بنر",
        "action_photo": "ارسال عکس", "action_file": "ارسال فایل", "action_same": "همان",
        "action_voice": "ضبط ویس", "action_voice_send": "ارسال ویس", "action_game": "در حال بازی",
        "action_video": "ضبط ویدئو", "action_video_send": "ارسال ویدئو", "action_sticker": "انتخاب استیکر",
        "action_videonote": "ضبط ویدئو سلفی", "action_round_send": "آپلود ویدئو سلفی",
        "action_talk": "حرف زدن", "action_random": "اکشن تصادفی",
        "fj_save": "عضویت اجباری ذخیره", "fj_soft": "عضویت اجباری آرام", "prot_soft": "محافظت آرام",
        "enemy_on": "فحش من", "enemy_gap_on": "زمان دشمن", "enemy_del": "حذف پیام دشمن",
        "status_clock": "زمان وضعیت", "react_on": "واکنش",
    }

    CYCLE_VALUES = {"prot_limit": (3, 5, 7, 10, 15, 20, 30), "prot_cool": (1, 5, 10, 30, 60),
                    "prot_soft_min": (1, 5, 10, 30, 60), "fj_soft_min": (1, 5, 10, 30, 60)}
    CYCLE_LABELS = {"prot_limit": "تعداد پیام", "prot_cool": "زمان آرام (دقیقه)",
                    "prot_soft_min": "محافظت آرام (دقیقه)", "fj_soft_min": "عضویت آرام (دقیقه)"}

    def tbtn(key: str, label: str, page: int, state=None):
        """دکمه روشن/خاموش ساده (state برای کلیدهای مشتق‌شده مثل tr_out_on)."""
        on = bool(store.get(key, False)) if state is None else bool(state)
        return Button.inline(f"{label} {mark(on)}", f"t:{key}:{page}".encode())

    CHAT_LABELS = {
        "silent_chats": "سکوت", "trmode_chats": "حالت ترجمه",
        "typing_chats": "تایپینگ", "tag_chats": "تگ", "tick_chats": "تیک",
        "wrap_chats": "شکلک", "poker_chats": "پوکر", "action_chats": "اکشن",
        "approve_chats": "تایید خودکار", "hash_chats": "هشتگ", "sig_chats": "امضا", "about_chats": "درباره",
    }

    def ctbtn(list_key: str, label: str, page: int):
        """دکمه روشن/خاموش برای چتی که همین پنل در آن باز شده است."""
        cid = panel_chat.get()
        peers = store.get(list_key)
        on = cid is not None and isinstance(peers, list) and (cid in peers or str(cid) in peers)
        return Button.inline(f"{label} {mark(on)}", f"ct:{list_key}:{page}".encode())

    def self_chat_btn(page: int):
        """سلف روشن/خاموش فقط برای چتی که پنل در آن باز شده است."""
        cid = panel_chat.get()
        on = cid is not None and not chat_off(store, cid)
        return Button.inline(f"سلف {mark(on)}", f"sc:{page}".encode())

    def pager(page: int):
        nums = []
        for i in range(1, PAGES + 1):
            if i == page:
                nums.append(Button.inline(f"( {fa(i)} )", f"p:{i}".encode()))
            else:
                nums.append(Button.inline(f"( {fa(i)} )", f"p:{i}".encode()))
        rows = [nums[i:i + 5] for i in range(0, len(nums), 5)]
        rows.append([Button.inline("لغو" if page == 1 else "• لغو •", b"x")])
        return rows

    # ───────────────────────── پنل اصلی مطابق الگوی SELF2017m ─────────────────────────
    def page_heading(page):
        return (f"❈ Choose the mode you want to turn on/off ( page {page} )" if store.get("lang") == "en"
                else f"❈ حالتی که می‌خواهید روشن/خاموش کنید را انتخاب کنید ( صفحه {page} )")

    def page1():
        text = "لطفا یکی از گزینه های زیر را انتخاب کنید:"
        rows = [
            [Button.inline(f"مدرن {mark(store.get('style') != 'classic')}", b"set:style:modern:-1"),
             Button.inline(f"کلاسیک {mark(store.get('style') == 'classic')}", b"set:style:classic:1")],
            [Button.inline(f"English 🇬🇧 {mark(store.get('lang') == 'en')}", b"set:lang:en:1"),
             Button.inline(f"فارسی 🇮🇷 {mark(store.get('lang') != 'en')}", b"set:lang:fa:1")],
            [ibtn("منطقه ( ایران 🇮🇷 )", "منطقه زمانی از متغیر TIMEZONE در Railway تنظیم می‌شود (مثال: Asia/Tehran).")],
            [tbtn("self_public", "سلف همگانی", 1), self_chat_btn(1)],
            [tbtn("title_on", "اسم", 1), tbtn("bio_on", "بیوگرافی", 1)],
            [ctbtn("about_chats", "درباره", 1), tbtn("stay_online", "آنلاینی", 1)],
            [tbtn("anti_login", "آنتی لاگین", 1), tbtn("title_clock", "عنوان", 1)],
            [tbtn("savedelete", "حذف", 1), tbtn("autoreply", "خودکار", 1)],
            [tbtn("banner_on", "بنر", 1), tbtn("comment_on", "کامنت", 1)],
            [tbtn("birthday_on", "تولد", 1), tbtn("warning_on", "هشدار", 1)],
        ]
        return text, rows + pager(1)

    def page2():
        text = page_heading(2)
        # چینش دقیقاً مطابق صفحهٔ ۲ لاگ SELF2017m
        rows = [
            [ctbtn("silent_chats", "سکوت", 2), tbtn("pv_silence", "سکوت پیوی", 2)],
            [tbtn("welcome_on", "خوش آمدگویی", 2), tbtn("fj_on", "عضویت", 2)],
            [ctbtn("approve_chats", "تایید خودکار", 2), tbtn("leave_auto", "خروج خودکار", 2)],
            [tbtn("tr_out_on", "ترجمه", 2, state=bool(store.get("tr_out"))), ctbtn("trmode_chats", "حالت ترجمه", 2)],
            [tbtn("love_on", "عشق", 2), tbtn("no_reply", "نبودن پاسخ سریع", 2)],
            [tbtn("quickreply_on", "پاسخ ها", 2), tbtn("quickmenu_on", "منوی سریع", 2)],
            [tbtn("react_on", "واکنش", 2), tbtn("bot_mode", "حالت ربات", 2)],
            [tbtn("savemedia", "ذخیره", 2), tbtn("save_pv", "ذخیره پیوی", 2)],
            [tbtn("save_ttl", "ذخیره زماندار", 2), tbtn("save_profile", "ذخیره پروفایل", 2)],
            [tbtn("savedelete", "ذخیره حذف", 2), tbtn("saveedit", "ذخیره ویرایش", 2)],
            # میانبر به امکاناتی که قبلاً روی دکمه‌های «پاسخ ها» و «واکنش» بود
        ]
        return text, rows + pager(2)

    def page3():
        text = page_heading(3)
        rows = [
            [ctbtn("typing_chats", "تایپینگ", 3), tbtn("typing_public", "تایپینگ همگانی", 3)],
            [tbtn("typing_pvs", "تایپینگ پیوی ها", 3), tbtn("typing_groups", "تایپینگ گروه ها", 3)],
            [ctbtn("tag_chats", "تگ", 3), tbtn("tag_global", "تگ همگانی", 3)],
            [ctbtn("tick_chats", "تیک", 3), tbtn("tick_global", "تیک همگانی", 3)],
            [tbtn("tick_pvs", "تیک پیوی ها", 3), tbtn("tick_groups", "تیک گروه ها", 3)],
            [tbtn("tick_channels", "تیک کانال ها", 3), tbtn("enemy_on", "فحش من", 3)],
            [tbtn("enemy_gap_on", "زمان دشمن", 3), tbtn("enemy_del", "حذف پیام دشمن", 3)],
            [fcbtn("font_en", "فونت انگلیسی", 3), fbtn("font_en", "فونت انگلیسی همگانی", 3)],
            [fcbtn("font_fa", "فونت فارسی", 3), fbtn("font_fa", "فونت فارسی همگانی", 3)],
            [ctbtn("hash_chats", "هشتگ", 3), tbtn("hash_global", "هشتگ همگانی", 3)],
        ]
        return text, rows + pager(3)

    def page4():
        text = page_heading(4)
        rows = [
            [ctbtn("sig_chats", "امضا", 4), tbtn("sig_on", "امضا همگانی", 4)],
            [ctbtn("wrap_chats", "شکلک", 4), tbtn("wrap_global", "شکلک همگانی", 4)],
            [ctbtn("poker_chats", "پوکر", 4), tbtn("poker_global", "پوکر همگانی", 4)],
            # Fixed: قبلاً هر ردیف دو دکمهٔ یکسان بود («بولد | بولد»). الگوی مرجع
            # «بولد (این چت) | بولد همگانی» است.
            [fcbtn("bold", "بولد", 4), fbtn("bold", "بولد همگانی", 4)],
            [fcbtn("italic", "کج نویس", 4), fbtn("italic", "کج نویس همگانی", 4)],
            [fcbtn("strike", "خط نویس", 4), fbtn("strike", "خط نویس همگانی", 4)],
            [fcbtn("underline", "اندرلاین", 4), fbtn("underline", "اندرلاین همگانی", 4)],
            [fcbtn("code", "کد", 4), fbtn("code", "کد همگانی", 4)],
            [Button.inline("• --- •", b"x"), Button.inline("• --- •", b"x")],
            [fcbtn("spoiler", "اسپویلر", 4), fbtn("spoiler", "اسپویلر همگانی", 4)],
        ]
        return text, rows + pager(4)

    def page5():
        text = page_heading(5)
        rows = [
            [tbtn("ampm", "AM/PM", 5), tbtn("random_clock", "فونت تصادفی", 5)],
            [tbtn("name_time", "ساعت در نام", 5), tbtn("bio_time", "ساعت در بیو", 5)],
            [tbtn("bio_date", "تاریخ در بیو", 5)],
        ]
        # جدول فونت ساعت: در هر ردیف دو فونت، هرکدام ساعت واقعی را با همان فونت نشان می‌دهد.
        font_btns = []
        clock_order = ("super", "sub", "en", "ar", "bold", "mono", "double", "sansbold", "circle", "negative_circle", "brahmi", "gurmukhi", "zalgo", "mixfull", "full", "tibetan", "javanese", "cuneiform")
        for key in clock_order:
            label = dict(FONTS)[key]
            active = store.get("font") == key
            try:
                sample = hooks.clock_text(font=key)
            except Exception:
                sample = label
            font_btns.append(Button.inline(f"{sample} {mark(active)}", f"f:{key}:5".encode()))
        for i in range(0, len(font_btns), 2):
            rows.append(font_btns[i:i + 2])
        return text, rows + pager(5)

    def page6():
        text = page_heading(6)
        rows = [
            # چینش و برچسب‌ها مطابق صفحهٔ ۶ پنل SELF2017m؛ همه تیکی (روشن/خاموش)
            [ctbtn("action_chats", "اکشن", 6), tbtn("action_global", "اکشن همگانی", 6)],
            [tbtn("action_random", "تصادفی", 6)],
            [tbtn("action_photo", "ارسال عکس", 6), tbtn("action_file", "ارسال فایل", 6)],
            [tbtn("action_same", "همان", 6)],
            [tbtn("action_voice", "ضبط ویس", 6), tbtn("action_voice_send", "ارسال ویس", 6)],
            [tbtn("action_game", "در حال بازی", 6)],
            [tbtn("action_video", "ضبط ویدئو", 6), tbtn("action_video_send", "ارسال ویدئو", 6)],
            [tbtn("action_sticker", "انتخاب استیکر", 6)],
            [tbtn("action_videonote", "ضبط ویدئو سلفی", 6), tbtn("action_round_send", "آپلود ویدئو سلفی", 6)],
            [tbtn("action_talk", "حرف زدن", 6)],
        ]
        return text, rows + pager(6)

    def page7():
        mode = "مسدود" if store.get("prot_mode", "limit") == "block" else "محدود"
        text = page_heading(7)
        rows = [
            [tbtn("block_blacklisted", "حالت بلاک", 7), tbtn("secretary", "منشی", 7)],
            [tbtn("sec_smart", "منشی پیشرفته", 7), tbtn("sec_off", "منشی افلاینی", 7)],
            [tbtn("fj_on", "عضویت اجباری", 7)],
            [tbtn("fj_save", "عضویت اجباری  [ ذخیره ]", 7), tbtn("fj_soft", "عضویت اجباری ارام", 7)],
            [tbtn("prot_on", "محافظت", 7)],
            [tbtn("prot_warn", "خطای محافظت", 7), tbtn("prot_soft", "محافظت آرام", 7)],
            [tbtn("prot_del_warn", "حذف پیام خطا", 7)],
            [Button.inline(f"تعداد ( {fa(store.get('prot_limit', 7))} )", b"pc:prot_limit:7"),
             Button.inline(f"زمان آرام ( {fa(store.get('prot_cool', 1))} دقیقه )", b"pc:prot_cool:7")],
            [Button.inline("حالت محافظت", b"noop")],
            [Button.inline(f"مسدود {mark(mode == 'مسدود')}", b"set:prot_mode:block:7"),
             Button.inline(f"محدود {mark(mode == 'محدود')}", b"set:prot_mode:limit:7")],
        ]
        return text, rows + pager(7)

    def lock_btn(key: str, label: str, page: int):
        on = bool(store.get("locks", {}).get(key, False))
        return Button.inline(f"{label} {mark(on)}", f"lk:{key}:{page}".encode())

    # قفلهای پیوی در دو صفحهٔ جدا (الگوی مرجع: صفحه ۸ و صفحه ۹)
    LOCK_ITEMS = [
        ("text", "قفل متن"), ("forward", "قفل فوروارد"), ("location", "قفل لوکیشن"),
        ("fa", "قفل فارسی"), ("en", "قفل انگلیسی"), ("premium_emoji", "قفل ایموجی پرمیوم"),
        ("photo", "قفل عکس"), ("sticker", "قفل استیکر"), ("gif", "قفل گیف"),
        ("video", "قفل ویدئو"), ("video_note", "قفل ویدئو سلفی"), ("audio", "قفل آهنگ"),
        ("voice", "قفل ویس"), ("file", "قفل فایل"), ("contact", "قفل مخاطب"),
        ("username", "قفل نام کاربری"), ("button", "قفل دکمه شیشه ای"),
        ("link", "قفل لینک"), ("mention", "قفل منشن"),
    ]

    def chat_lock_btn(key: str, label: str, page: int):
        cid = panel_chat.get()
        cl = (store.get("chat_locks") or {}).get(str(cid), {}) if cid is not None else {}
        return Button.inline(f"{label} {mark(bool(cl.get(key, False)))}", f"lkc:{key}:{page}".encode())

    def _lock_rows(first, maker, page):
        rows = [[first, maker(LOCK_ITEMS[0][0], LOCK_ITEMS[0][1], page)]]
        rest = LOCK_ITEMS[1:]
        for i in range(0, len(rest), 2):
            rows.append([maker(k, label, page) for k, label in rest[i:i + 2]])
        return rows

    # صفحهٔ ۸ لاگ: قفل‌های همین چت — صفحهٔ ۹: همان فهرست برای همهٔ چت‌های خصوصی
    def page8():
        text = page_heading(8)
        rows = _lock_rows(ctbtn("silent_chats", "سکوت", 8), chat_lock_btn, 8)
        return text, rows + pager(8)

    def page9():
        text = page_heading(9)
        text += "\n\n" + L("   ( ⚠️ این قفل‌ها برای همه چت‌های خصوصی شماست. ⚠️ )", "   ( ⚠️ These locks apply to all your private chats. ⚠️ )")
        rows = _lock_rows(tbtn("pv_silence", "سکوت پیوی", 9), lock_btn, 9)
        return text, rows + pager(9)

    # صفحهٔ قدیمی «ابزارهای خودکار و فیلتر» حالا یک نمای مستقل است که از
    # دکمهٔ مخصوصی در صفحهٔ ۷ باز میشود (دیگر جزو ۱۰ صفحهٔ پجر نیست).
    def page_auto():
        text = L("❈ ابزارهای خودکار و فیلتر\n\nوضعیت فیلترها، زمانبندی و قابلیتهای خودکار را مدیریت کن.",
                 "❈ Automation & filters\n\nManage filters, scheduling and automatic features.")
        rows = [
            [ibtn("فیلتر کلمه", "فیلتر کلمه با .فیلتر کلمه افزودن متن، .فیلتر کلمه حذف متن و .فیلتر کلمه لیست مدیریت میشود."), tbtn("filter_links", "فیلتر لینک", 7)],
            [tbtn("antispam", "آنتی اسپم", 7), tbtn("autodel", "حذف خودکار", 7)],
            [tbtn("read_reaction", "خواندن واکنش", 7), tbtn("stay_online", "آنلاین ماندن", 7)],
            [tbtn("story_auto", "ذخیره خودکار استوری", 7), tbtn("sched_on", "زمانبندی", 7)],
            [tbtn("auto_approve", "تایید خودکار همگانی", 7)],
            [Button.inline("پاکسازی کلمات مسدود", b"a:clr_words:7"),
             Button.inline(L("• بازگشت •", "• Back •"), b"p:7")],
        ]
        return text, rows

    def page10():
        text = page_heading(10)
        rows = [
            [tbtn("status_clock", "زمان وضعیت", 10)],
            [tbtn("ampm", "AM/PM", 10), tbtn("random_clock", "تصادفی", 10)],
        ]
        for i, key in enumerate(["fa", "en", "bold", "circle"] , 1):
            rows.append([Button.inline(f"{i} {mark(store.get('font') == key)}", f"f:{key}:10".encode()),
                         Button.inline("• نمونه •", f"s:{key}".encode())])
        return text, rows + pager(10)

    # صفحه ۱۱: رسانه و کریپتو (فقط راهنمای دستورات؛ اجرای آن‌ها در چت)
    def page11():
        text = L(
            f"⬇️ دانلود، رسانه و 💱 کریپتو  •  صفحه {fa(11)}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "🎵 موسیقی\n"
            "» `.gmusic نام آهنگ` — جستوجو و دانلود آهنگ\n"
            "» `.gmusic لینک` — دانلود مستقیم\n"
            "🎬 ویدئو و رسانه\n"
            "» `.gvideo لینک [sub]` — دانلود ویدئو (زیرنویس اختیاری)\n"
            "» `.gmedia لینک` | `.gfile لینک` — رسانه / فایل مستقیم\n"
            "» `.برش رسانه 00:00:10-00:00:30` — برش کلیپ\n"
            "» `.تبدیل فرمت mp4` | `.زیرنویس جدا fa,en`\n"
            "📲 استوری\n"
            "» `.استوری @username` | `.استوری همه @username` | `.استوری پین @username`\n"
            "💱 کریپتو و صرافی\n"
            "» `.مقایسه صرافی BTCUSDT` | `.هش ترون HASH`\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "⚠️ لینک فایل باید مستقیم و عمومی باشد.\n"
            "💾روی هر پیام `.سیو` بزن → مخفیانه در Saved Messages ذخیره میشود.",
            f"⬇️ Downloads, media & 💱 crypto  •  page {fa(11)}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "🎵 Music\n"
            "» `.gmusic <name>` — search & download a song\n"
            "» `.gmusic <link>` — direct download\n"
            "🎬 Video & media\n"
            "» `.gvideo <link> [sub]` — download video (optional subtitles)\n"
            "» `.gmedia <link>` | `.gfile <link>` — media / direct file\n"
            "» `.برش رسانه 00:00:10-00:00:30` — cut a clip\n"
            "» `.تبدیل فرمت mp4` | `.زیرنویس جدا fa,en`\n"
            "📲 Stories\n"
            "» `.استوری @username` | `.استوری همه @username` | `.استوری پین @username`\n"
            "💱 Crypto & exchanges\n"
            "» `.مقایسه صرافی BTCUSDT` | `.هش ترون HASH`\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "⚠️ The file link must be direct and public.\n"
            "💾 Reply `.siyo` on any message → saved silently to Saved Messages."
        )
        return text, pager(11)

    def page12():
        text = L(
            f"🧰 ابزارهای متفرقه  •  صفحه {fa(12)}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "🕌 اوقات شرعی\n"
            "» `.اذان Berlin` — اوقات شهر دلخواه\n"
            "🎭 سرگرمی\n"
            "» `.فال` | `.جوک` | `.مورس متن` | `.تقویم`\n"
            "🛒 خرید و اینستاگرام\n"
            "» `.دیجی کالا LINK` — اطلاعات کالا\n"
            "» `.دامنه اینستاگرام username` — بررسی یوزرنیم\n"
            "🔧 تغییر نام فرمانها\n"
            "» `.نام دستور قیمت | نرخ` — نام جایگزین\n"
            "» `.نام دستورها` — فهرست نامها\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "ℹ️ دستور Bind بدون تغییر باقی میماند.",
            f"🧰 Misc tools  •  page {fa(12)}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "🕌 Prayer times\n"
            "» `.اذان Berlin` — times for any city\n"
            "🎭 Fun\n"
            "» `.فال` | `.جوک` | `.مورس متن` | `.تقویم`\n"
            "🛒 Shopping & Instagram\n"
            "» `.دیجی کالا LINK` — product info\n"
            "» `.دامنه اینستاگرام username` — check username\n"
            "🔧 Rename commands\n"
            "» `.نام دستور قیمت | نرخ` — set an alias\n"
            "» `.نام دستورها` — list aliases\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "ℹ️ The Bind command stays unchanged."
        )
        return text, pager(12)

    def fbtn(style: str, label: str, page: int):
        """قالببندی همگانی (روی تمام چت‌ها)."""
        on = style in store.get("fmt_global", [])
        return Button.inline(f"{loc(label)} {mark(on)}", f"fg:{style}:{page}".encode())

    def fcbtn(style: str, label: str, page: int):
        """قالببندی فقط همین چت — جفت «همگانی» در صفحه ۴."""
        cid = panel_chat.get()
        formats = store.get("fmt_chats") or {}
        on = cid is not None and style in (formats.get(str(cid)) or [])
        return Button.inline(f"{loc(label)} {mark(on)}", f"fc:{style}:{page}".encode())

    def page13():
        text = L(
            f"🎨 قالببندی و اکشنها  •  صفحه {fa(13)}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "تمام کلیدها «همگانی»اند یعنی روی هر چت اثر میگذارند.\n"
            "برای فقط یک چت: `.بولد روشن` , `.تیک روشن` , `.شکلک روشن`\n"
            f"متن شکلک: `{store.get('wrap_text', '🤍-🤍')}`\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬",
            f"🎨 Formatting & actions  •  page {fa(13)}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "All keys below are GLOBAL — they affect every chat.\n"
            "For a single chat use: `.بولد روشن` , `.تیک روشن` , `.شکلک روشن`\n"
            f"Shape text: `{store.get('wrap_text', '🤍-🤍')}`\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬"
        )
        rows = [
            [fbtn("bold", L("بولد", "Bold"), 13), fbtn("italic", L("کج نویس", "Italic"), 13)],
            [fbtn("strike", L("خط نویس", "Strike"), 13), fbtn("underline", L("زیرخط", "Underline"), 13)],
            [fbtn("code", L("کد", "Code"), 13), fbtn("spoiler", L("اسپویلر", "Spoiler"), 13)],
            [fbtn("font_en", L("فونت انگلیسی", "English font"), 13), fbtn("font_fa", L("فونت فارسی", "Persian font"), 13)],
            [tbtn("wrap_global", L("شکلک همگانی", "Global shape"), 13),
             tbtn("poker_global", L("پوکر همگانی", "Global poker"), 13)],
            [tbtn("tick_global", L("تیک همگانی", "Global read"), 13),
             tbtn("tag_global", L("تگ همگانی", "Global tag"), 13)],
            [tbtn("tick_groups", L("تیک گروهها", "Read groups"), 13),
             tbtn("tick_pvs", L("تیک پیویها", "Read DMs"), 13)],
            [tbtn("tick_channels", L("تیک کانالها", "Read channels"), 13),
             tbtn("action_global", L("اکشن همگانی", "Global action"), 13)],
        ]
        return text, rows + pager(13)

    def page14():
        mode = L("محدود", "Limit") if store.get("prot_mode", "limit") == "limit" else L("مسدود", "Block")
        text = L(
            f"🛡 محافظت و گروه  •  صفحه {fa(14)}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            f"حداکثر {fa(store.get('prot_limit', 7))} پیام در {fa(store.get('prot_window', 20))} ثانیه\n"
            f"زمان آرامش: {fa(store.get('prot_cool', 1))} دقیقه | حالت: {mode}\n"
            f"عضویت اجباری: {store.get('fj_channel') or L('تنظیم نشده', 'not set')}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "» `.محافظت تعداد 7` , `.محافظت زمان 1` , `.محافظت حالت مسدود`",
            f"🛡 Protection & groups  •  page {fa(14)}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            f"Max {fa(store.get('prot_limit', 7))} messages in {fa(store.get('prot_window', 20))} seconds\n"
            f"Calm time: {fa(store.get('prot_cool', 1))} min | Mode: {mode}\n"
            f"Force join: {store.get('fj_channel') or L('تنظیم نشده', 'not set')}\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "» `.محافظت تعداد 7` , `.محافظت زمان 1` , `.محافظت حالت مسدود`"
        )
        rows = [
            [tbtn("prot_on", L("محافظت", "Protection"), 14),
             tbtn("prot_warn", L("خطای محافظت", "Warning text"), 14)],
            [tbtn("prot_del_warn", L("حذف پیام خطا", "Delete warning"), 14),
             tbtn("fj_on", L("عضویت اجباری", "Force join"), 14)],
            [Button.inline(f"🔁 {L('حالت', 'Mode')}: {mode}", b"pm:14")],
            [tbtn("leave_auto", L("خروج خودکار", "Auto leave"), 14)],
        ]
        return text, rows + pager(14)

    # ───────────────────── پنل ری‌اکشن (الگوی مرجع SELF2017m) ─────────────────────
    # گروه‌های واکنش با نام‌های فارسی الگوی مرجع: «تک هستگانی»، «تک گیوه ای»، …
    REACT_GROUPS = [
        ("تک هستگانی", "react_hasti"), ("تک گیوه ای", "react_golve"),
        ("تک خودکار", "react_khodkar"), ("تک پیام رسان", "react_payam"),
        ("تک چشمک", "react_chashm"), ("تک میخک", "react_mikhak"),
        ("تک پرچم", "react_parcham"), ("تک قلب", "react_ghalb"),
        ("تک حیوان", "react_hayvan"), ("تک گاو", "react_gav"),
        ("تک طلایی", "react_talaei"), ("تک سفید", "react_sefid"),
        ("تک سفید و قرمز", "react_sefid_qermez"), ("تک شکر", "react_shokr"),
        ("تک دست", "react_dast"), ("تک نوشیدنی", "react_nooshidani"),
        ("تک اعداد", "react_adad"), ("تک تایپینگ", "react_tayping"),
        ("تک فونت انگلیسی", "react_font_en"), ("تک فونت فارسی", "react_font_fa"),
    ]

    def rbtn(key, label, page):
        """دکمهٔ واکنش با وضعیت ✔️/❌ (الگوی مرجع)."""
        val = store.get(key)
        on = bool(val)
        emo = val if isinstance(val, str) else ""
        txt = f"{label} {mark(on)}"
        if on and emo:
            txt += f" ({emo})"
        return Button.inline(txt, f"rx:{key}:{page}".encode())

    def page15():
        text = L(
            "🎭 پنل ری‌اکشن  •  صفحه ۱۵\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "❈ حالتی که میخواهید روشن/خاموش کنید را انتخاب کنید\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "با موفقیت واکنش های خود را انتخاب کنید\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "» `.تک هستگانی 😍` — انتخاب ایموجی هر گروه\n"
            "» `.واکنش همگانی 👍` — واکنش یکسان روی همهٔ پیام‌ها\n"
            "» `.واکنش کاربر 123456 ❤️` — واکنش اختصاصی یک کاربر",
            "🎭 Reaction panel  •  page 15\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "❈ Pick the mode you want to toggle\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "Successfully select your reactions\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "» `.تک هستگانی 😍` — choose emoji per group\n"
            "» `.واکنش همگانی 👍` — same reaction on every message\n"
            "» `.واکنش کاربر 123456 ❤️` — reaction for one user",
        )
        rows = []
        for i in range(0, len(REACT_GROUPS), 2):
            row = []
            for label, key in REACT_GROUPS[i:i + 2]:
                row.append(rbtn(key, label, 15))
            rows.append(row)
        rows.append([rbtn("reaction_all", L("واکنش همگانی", "Global reaction"), 15)])
        rows.append([Button.inline(L("قیمت ارزها", "Fiat prices"), b"rx:prices:15"),
                     Button.inline(L("راهنما", "Guide"), b"h:home")])
        return text, rows + pager(15)

    # ───────────────────────── پنل مدرن نسل ۲ — TOP TOPY DASHBOARD ─────────────────────────
    # معماری اعلانی (declarative): یک جدول تعریف برای هر بخش + یک رندر دوزبانه.
    # تغییر زبان یا پوسته، همان صفحه را دقیقاً با همان منطق دوباره رندر میکند.

    def L(fa, en):
        return en if store.get("lang") == "en" else fa

    LBL = {
        "self_on": ("سلف", "Selfbot"), "self_public": ("سلف همگانی", "Global self"),
        "title_on": ("اسم", "Name"), "bio_on": ("بیوگرافی", "Bio"),
        "stay_online": ("آنلاین", "Always online"), "anti_login": ("آنتی لاگین", "Anti-login"),
        "title_clock": ("ساعت در اسم", "Clock in name"), "autoreply": ("پاسخ خودکار", "Auto reply"),
        "wrap_global": ("شکلک", "Shape text"), "poker_global": ("پوکر", "Poker"),
        "action_global": ("اکشن", "Action"), "typing_public": ("تایپینگ", "Typing"),
        "action_random": ("اکشن تصادفی", "Random action"), "action_upload": ("ارسال عکس/فایل", "Upload media"),
        "action_voice": ("ضبط ویس", "Record voice"), "action_game": ("در حال بازی", "Playing a game"),
        "action_video": ("ضبط ویدئو", "Record video"), "action_videonote": ("ضبط ویدئو سلفی", "Record video note"),
        "action_talk": ("حرف زدن", "Speaking"),
        "action_photo": ("ارسال عکس", "Send photo"), "action_file": ("ارسال فایل", "Send file"),
        "action_same": ("همان", "Same as theirs"), "action_voice_send": ("ارسال ویس", "Send voice"),
        "action_video_send": ("ارسال ویدئو", "Send video"), "action_sticker": ("انتخاب استیکر", "Choosing sticker"),
        "action_round_send": ("آپلود ویدئو سلفی", "Upload video note"),
        "tags_on": ("هشتگ", "Hashtag"), "read_reaction": ("خواندن واکنش", "Read reactions"),
        "prot_on": ("محافظت", "Protection"), "prot_warn": ("پیام خطا", "Warning text"),
        "prot_del_warn": ("حذف پیام خطا", "Delete warning"), "fj_on": ("عضویت اجباری", "Force join"),
        "auto_approve": ("تایید خودکار", "Auto approve"), "leave_auto": ("خروج خودکار", "Auto leave"),
        "filter_links": ("فیلتر لینک", "Filter links"),
        "pv_silence": ("سکوت پیوی", "DM silence"), "secretary": ("منشی", "Secretary"),
        "sec_smart": ("منشی هوشمند", "Smart secretary"), "sec_off": ("منشی افلاینی", "Offline secretary"),
        "savemedia": ("ذخیره رسانه", "Save media"), "save_ttl": ("ذخیره زماندار", "Timed save"),
        "save_profile": ("ذخیره پروفایل", "Save profile"), "savedelete": ("ذخیره حذف", "Save deleted"),
        "saveedit": ("ذخیره ویرایش", "Save edits"), "tick_pvs": ("تیک پیوی", "Read DMs"),
        "block_blacklisted": ("حالت بلاک", "Block mode"),
        "tag_global": ("تگ", "Tag"), "tick_groups": ("تیک گروه", "Read groups"),
        "banner_on": ("بنر", "Banner"), "comment_on": ("کامنت", "Comment"),
        "antispam": ("آنتی اسپم", "Anti-spam"),
        "birthday_on": ("تولد", "Birthday"), "warning_on": ("هشدار", "Warning"),
        "love_on": ("عشق", "Love"), "sched_on": ("زمانبندی", "Scheduler"),
    }

    def lbl(key):
        pair = LBL.get(key)
        return L(*pair) if pair else str(key)

    # ═════════════════════════ پنل مدرن — بازنویسی کامل ═════════════════════════
    # اصل طراحی: هر دکمهٔ مدرن عیناً همان دکمهٔ واقعی و تست‌شدهٔ پنل کلاسیک است
    # (t:key / ct:key) و فقط شمارهٔ صفحهٔ برگشت عوض می‌شود. پس هیچ دکمهٔ «مرده»‌ای
    # وجود ندارد: کلیدی که در کلاسیک کار می‌کند، اینجا هم همان‌طور کار می‌کند و
    # بعد از هر کلیک همین صفحهٔ مدرن رندر می‌شود.

    # صفحه، آیکون، عنوان(فا/ان)، توضیح(فا/ان)، صفحه‌های کلاسیکِ منبع دکمه‌ها
    MODERN_SECTIONS = [
        (-2, "⚙️", ("تنظیمات عمومی", "General"),
         ("وضعیت سلف، اسم، بیو، آنلاین و پاسخ خودکار.", "Self, name, bio, presence and auto reply."), [1]),
        (-3, "💬", ("پیوی و پاسخ", "Private & replies"),
         ("سکوت، خوش‌آمد، عضویت اجباری، ترجمه و عشق.", "Silence, welcome, force join, translate, love."), [2]),
        (-4, "⌨️", ("تایپینگ، تگ و تیک", "Typing, tag & tick"),
         ("تایپینگ، تگ، تیک و دشمن.", "Typing, tag, tick and enemy."), [3]),
        (-5, "🎨", ("قالب‌بندی و اکشن", "Format & actions"),
         ("امضا، شکلک، پوکر و اکشن‌ها.", "Signature, wrap, poker and actions."), [4, 6]),
        (-6, "🛡", ("منشی و محافظت", "Secretary & protection"),
         ("منشی، محافظت پیوی و گروه.", "Secretary, private and group protection."), [7, 14]),
        (-7, "🕒", ("ساعت", "Clock"),
         ("ساعت اسم و بیو، فرمت و فونت تصادفی.", "Name/bio clock, format and random font."), [5, 10]),
        (-8, "🔤", ("فونت", "Fonts"),
         ("انتخاب فونت ساعت.", "Pick the clock font."), []),
        (-9, "🎭", ("پریست‌ها", "Presets"),
         ("چیدمان فعلی دکمه‌ها را ذخیره کن و با یک کلیک برگردان.", "Save the current layout and restore it in one tap."), []),
    ]
    SEC_BY_PAGE = {sec[0]: sec for sec in MODERN_SECTIONS}

    def _classic_fn(n):
        return {1: page1, 2: page2, 3: page3, 4: page4, 5: page5, 6: page6,
                7: page7, 10: page10, 14: page14}.get(n)

    def _harvest(nums, back_page):
        """دکمه‌های واقعی t:/ct: صفحه‌های کلاسیک → همان دکمه‌ها با صفحهٔ برگشت مدرن + وضعیت روشن/خاموش."""
        out, seen = [], set()
        for n in nums:
            fn = _classic_fn(n)
            if fn is None:
                continue
            try:
                _txt, crow = fn()
            except Exception:
                log.exception("modern panel: classic page %s failed", n)
                continue
            for row in crow:
                for btn in row:
                    data = getattr(btn, "data", None)
                    if not data or not data.startswith((b"t:", b"ct:")):
                        continue
                    parts = data.decode("utf-8", "ignore").split(":")
                    if len(parts) < 3 or (parts[0], parts[1]) in seen:
                        continue
                    seen.add((parts[0], parts[1]))
                    if parts[0] == "t":
                        key = parts[1]
                        on = bool(store.get("tr_out")) if key == "tr_out_on" else bool(store.get(key, False))
                    else:
                        on = None  # تاگل مخصوص همین چت؛ وضعیتش در متن دکمه است
                    out.append((on, Button.inline(btn.text, f"{parts[0]}:{parts[1]}:{back_page}".encode())))
        return out

    # ── ظاهر + قابلیت‌های پیشرفته ─────────────────────────────────────
    PER_PAGE = 8                                   # تعداد تاگل در هر صفحهٔ بخش (۴ ردیف دوتایی)
    PROTECTED = {"self_on", "self_public", "anti_login"}   # هرگز در «همه/پریست» دست نمی‌خورند
    _MARK_RE = re.compile(r"\s*\(\s*(✔️|✔|✅|✖️|✖|❌)\s*\)\s*$")
    _HIST = []                                     # تاریخچهٔ تغییرات برای «برگشت»: [[(key, old), ...], ...]

    def _pretty(text):
        """«نام ( ✔️ )» → «🟢 نام»  و  «نام ( ✖️ )» → «⚪ نام»."""
        m_ = _MARK_RE.search(text)
        if not m_:
            return text
        dot = "🟢" if m_.group(1) in ("✔️", "✔", "✅") else "⚪"
        return f"{dot} {text[:m_.start()].strip()}"

    def _plain(text):
        m_ = _MARK_RE.search(text)
        return (text[:m_.start()] if m_ else text).strip()

    def _gauge(on, total, width=10):
        if total <= 0:
            return "⬜" * width
        k = max(0, min(width, int(round(width * on / total))))
        return "🟩" * k + "⬜" * (width - k)

    def _title(icon, text):
        return f"╭─────────────────────╮\n   {icon}  {text}\n╰─────────────────────╯\n"

    def _expiry_days():
        exp = store.get("expire_at", 0)
        if not exp:
            return "∞"
        return str(max(0, int((exp - time.time()) // 86400)))

    def _expiry_gauge():
        exp = store.get("expire_at", 0)
        if not exp:
            return "♾"
        return _gauge(min(max(0, int((exp - time.time()) // 86400)), 30), 30, 6)

    def _dot(v):
        return "🟢" if v else "⚪"

    def _tog_state(key):
        return bool(store.get("tr_out")) if key == "tr_out_on" else bool(store.get(key, False))

    def _key_of(btn):
        parts = btn.data.decode("utf-8", "ignore").split(":")
        return parts[1] if len(parts) > 1 else ""

    def _toggle_keys(nums):
        """کلیدهای t: واقعی یک بخش (بدون کلیدهای محافظت‌شده)."""
        return [_key_of(b) for st, b in _harvest(nums, -1)
                if st is not None and b.data.startswith(b"t:") and _key_of(b) not in PROTECTED]

    def _all_toggle_keys():
        out = []
        for _pg, _ic, _t, _d, nums in MODERN_SECTIONS:
            out += [k for k in _toggle_keys(nums) if k not in out]
        return out

    def _label_map():
        """key → متن دکمه (با وضعیت فعلی) از روی همهٔ بخش‌ها."""
        mp = {}
        for pg, _ic, _t, _d, nums in MODERN_SECTIONS:
            for st, b in _harvest(nums, pg):
                if st is not None and b.data.startswith(b"t:"):
                    mp.setdefault(_key_of(b), b.text)
        return mp

    def _hist_push(entries):
        entries = [e for e in entries if e]
        if entries:
            _HIST.append(entries)
            del _HIST[:-30]

    async def _apply(pairs):
        """pairs=[(key,val)]؛ تغییر می‌دهد، تاریخچه می‌سازد → (تعداد موفق، تعداد خطا)."""
        done, bad, rec = 0, 0, []
        for key, val in pairs:
            if key in PROTECTED or _tog_state(key) == val:
                continue
            old = _tog_state(key)
            try:
                await hooks.set_toggle(key, val)
                rec.append((key, old))
                done += 1
            except Exception:
                log.debug("modern apply failed: %s", key, exc_info=True)
                bad += 1
        try:
            store.save()
        except Exception:
            log.exception("modern apply save failed")
        _hist_push(rec)
        return done, bad

    def _lang_btn(page):
        en = store.get("lang") == "en"
        return Button.inline("🌐 فارسی" if en else "🌐 English", f"set:lang:{'fa' if en else 'en'}:{page}".encode())

    def _nav(page, home=True):
        row1 = []
        if home:
            row1.append(Button.inline("🏠 " + L("خانه", "Home"), b"p:-1"))
        row1.append(Button.inline("🔄 " + L("ریفرش", "Refresh"), f"p:{page}".encode()))
        if _HIST:
            row1.append(Button.inline(f"↩️ {fa(len(_HIST))}", f"mx:undo:{page}".encode()))
        return [row1,
                [_lang_btn(page), Button.inline("🎛 " + L("کلاسیک", "Classic"), b"set:style:classic:1")],
                [Button.inline("📖 " + L("راهنما", "Guide"), b"h:home"), Button.inline("❌ " + L("بستن", "Close"), b"x")]]

    def _quick(page):
        keys = (("self_on", "🤖"), ("self_public", "🌍"), ("autoreply", "💬"), ("savedelete", "🗑"))
        btns = [Button.inline(f"{_dot(bool(store.get(k, False)))} {ic} {lbl(k)}", f"mt:{k}:{page}".encode())
                for k, ic in keys]
        return [btns[:2], btns[2:]]

    def _decode(page):
        """-1 خانه؛ -(base + 10*sub) صفحهٔ sub از بخش base (base بین ۲ تا ۹)."""
        n = abs(int(page))
        if n < 2:
            return None, 0
        base, sub = n % 10, n // 10
        return (base, sub) if -base in SEC_BY_PAGE else (None, 0)

    def modern_confirm(mode, page):
        base, _sub = _decode(page)
        sec = SEC_BY_PAGE.get(-base) if base else None
        name = f"{sec[1]} {L(*sec[2])}" if sec else ""
        word = L("روشن", "ON") if mode == "on" else L("خاموش", "OFF")
        n = len(_toggle_keys(sec[4])) if sec else 0
        txt = (_title("⚠️", L("تأیید", "Confirm")) +
               f"{name}\n{L('همهٔ', 'All')} {fa(n)} {L('گزینهٔ این بخش', 'options in this section')} → {word}\n"
               f"🔒 {L('سلف/همگانی/آنتی‌لاگین دست نمی‌خورند.', 'Self / global / anti-login are never touched.')}\n"
               f"↩️ {L('بعدش می‌توانی برگردانی.', 'You can undo afterwards.')}")
        rows = [[Button.inline("✅ " + L("تأیید", "Confirm"), f"mx:bulk:{mode}:{page}".encode()),
                 Button.inline("✖️ " + L("لغو", "Cancel"), f"p:{page}".encode())]]
        return txt, rows

    def _presets_page(page):
        pre = store.get("modern_presets") or {}
        txt = _title("🎭", L("پریست‌ها", "Presets")) + L(
            "چیدمان فعلی همهٔ دکمه‌ها را در یک اسلات ذخیره کن و هر وقت خواستی با یک کلیک برگردان.\n",
            "Save the current layout of every toggle into a slot and restore it any time.\n") + "━━━━━━━━━━━━━━━━━━━━━\n"
        rows = []
        for i in ("1", "2", "3"):
            slot = pre.get(i)
            if slot:
                on = sum(1 for v in slot.get("data", {}).values() if v)
                when = datetime.fromtimestamp(slot.get("ts", 0)).strftime("%m/%d %H:%M") if slot.get("ts") else "—"
                txt += f"🎭 {L('اسلات', 'Slot')} {fa(i)}: {fa(on)}/{fa(len(slot.get('data', {})))} · {when}\n"
                rows.append([Button.inline(f"📥 {L('اعمال', 'Apply')} {fa(i)}", f"mx:ps:{i}:{page}".encode()),
                             Button.inline(f"💾 {L('ذخیره', 'Save')} {fa(i)}", f"mx:pw:{i}:{page}".encode())])
            else:
                txt += f"▫️ {L('اسلات', 'Slot')} {fa(i)}: {L('خالی', 'empty')}\n"
                rows.append([Button.inline(f"💾 {L('ذخیره در اسلات', 'Save to slot')} {fa(i)}", f"mx:pw:{i}:{page}".encode())])
        return txt, rows

    def modern_page(page: int):
        base, sub = _decode(page)
        favs = [k for k in (store.get("modern_favs") or []) if isinstance(k, str)]
        favmode = bool(store.get("modern_favmode"))
        # ═════════ خانه ═════════
        if base is None:
            cells, lines, tot_on, tot = [], [], 0, 0
            for pg, icon, (fa_t, en_t), _d, nums in MODERN_SECTIONS:
                h = [x for x in _harvest(nums, pg) if x[0] is not None]
                on = sum(1 for st, _b in h if st)
                tot_on += on
                tot += len(h)
                badge = f"  {fa(on)}/{fa(len(h))}" if h else ""
                cells.append(Button.inline(f"{icon} {L(fa_t, en_t)}{badge}", f"p:{pg}".encode()))
                if h:
                    lines.append(f"{icon} {L(fa_t, en_t)}  {_gauge(on, len(h), 5)} {fa(on)}/{fa(len(h))}")
            pct = int(100 * tot_on / tot) if tot else 0
            try:
                clock = hooks.clock_text()
            except Exception:
                clock = ""
            self_on = bool(store.get("self_on", False))
            txt = (_title("✦", "T O P   T O P Y") +
                   f"      {L('مرکز کنترل', 'CONTROL CENTER')}\n\n"
                   f"{_dot(self_on)} {L('سلف', 'Self')}: {L('روشن', 'ON') if self_on else L('خاموش', 'OFF')}"
                   f"   {_dot(bool(store.get('self_public', False)))} {L('همگانی', 'Global')}\n"
                   f"⏳ {L('اعتبار', 'Expiry')}: {_expiry_days()} {L('روز', 'days')}  {_expiry_gauge()}\n"
                   + (f"🕒 {clock}\n" if clock else "") +
                   f"━━━━━━━━━━━━━━━━━━━━━\n"
                   f"⚡ {L('فعال', 'Active')}: {fa(tot_on)}/{fa(tot)}  ({fa(pct)}%)\n"
                   f"{_gauge(tot_on, tot, 12)}\n\n" + "\n".join(lines) + "\n"
                   f"━━━━━━━━━━━━━━━━━━━━━\n")
            if _HIST:
                last = _HIST[-1][0]
                txt += f"↩️ {L('آخرین تغییر', 'Last change')}: {_plain(_label_map().get(last[0], last[0]))}\n"
            txt += L("یک بخش را انتخاب کن 👇", "Pick a section 👇")
            rows = [cells[i:i + 2] for i in range(0, len(cells), 2)]
            if favs:
                lm = _label_map()
                fb = [Button.inline("⭐ " + _pretty(lm[k]), f"mt:{k}:-1".encode()) for k in favs if k in lm]
                rows += [fb[i:i + 2] for i in range(0, len(fb), 2)]
            rows += _quick(-1)
            rows.append([Button.inline("📋 " + L("لیست‌ها", "Lists"), b"lists:home"),
                         Button.inline("📖 " + L("راهنما", "Guide"), b"h:home")])
            tail = [_lang_btn(-1), Button.inline("🎛 " + L("کلاسیک", "Classic"), b"set:style:classic:1")]
            rows.append(tail)
            last_row = [Button.inline("❌ " + L("بستن", "Close"), b"x")]
            if _HIST:
                last_row.insert(0, Button.inline(f"↩️ {L('برگشت', 'Undo')} {fa(len(_HIST))}", b"mx:undo:-1"))
            rows.append(last_row)
            return txt, rows

        if base == 9:
            txt, rows = _presets_page(page)
            return txt, rows + _nav(page)

        # ═════════ یک بخش ═════════
        _pg, icon, (fa_t, en_t), (fa_d, en_d), nums = SEC_BY_PAGE[-base]
        items = _harvest(nums, -base)
        on = sum(1 for st, _b in items if st)
        cnt = sum(1 for st, _b in items if st is not None)
        pages = max(1, -(-len(items) // PER_PAGE))
        sub = max(0, min(sub, pages - 1))
        here = -(base + 10 * sub)
        items = _harvest(nums, here)
        chunk = items[sub * PER_PAGE:(sub + 1) * PER_PAGE]
        txt = (_title(icon, L(fa_t, en_t)) + f"{L(fa_d, en_d)}\n"
               f"━━━━━━━━━━━━━━━━━━━━━\n"
               f"⚡ {L('فعال', 'Active')}: {fa(on)}/{fa(cnt)}\n{_gauge(on, cnt)}\n")
        if pages > 1:
            txt += f"📄 {L('صفحه', 'Page')} {fa(sub + 1)}/{fa(pages)}\n"
        if favmode:
            txt += "⭐ " + L("حالت علاقه‌مندی: روی هر گزینه بزن تا به خانه اضافه/حذف شود.",
                           "Favorites mode: tap an option to add/remove it on Home.") + "\n"
        btns = []
        for _st, b in chunk:
            parts = b.data.decode("utf-8", "ignore").split(":")
            if parts[0] == "t":
                if favmode:
                    star = "⭐" if parts[1] in favs else "☆"
                    btns.append(Button.inline(f"{star} {_plain(b.text)}", f"mx:fav:{parts[1]}:{here}".encode()))
                else:
                    btns.append(Button.inline(_pretty(b.text), f"mt:{parts[1]}:{here}".encode()))
            else:
                btns.append(Button.inline(_pretty(b.text), b.data))
        rows = [btns[i:i + 2] for i in range(0, len(btns), 2)]

        if base == 5 and sub == pages - 1:         # قالب‌بندی همگانی (fg: کلاسیک)
            styles = [("bold", L("بولد", "Bold")), ("italic", L("کج", "Italic")),
                      ("underline", L("زیرخط", "Underline")), ("strike", L("خط‌خورده", "Strike")),
                      ("code", L("کد", "Code")), ("spoiler", L("اسپویلر", "Spoiler"))]
            cur = store.get("fmt_global", [])
            rows += [[Button.inline(f"{_dot(s in cur)} {lab}", f"fg:{s}:{here}".encode())
                      for s, lab in styles[i:i + 3]] for i in range(0, len(styles), 3)]
        elif base == 6 and sub == pages - 1:       # حالت محافظت (pm: کلاسیک)
            mode = L("محدود", "Limit") if store.get("prot_mode", "limit") == "limit" else L("مسدود", "Block")
            txt += f"🛡 {L('حالت محافظت', 'Mode')}: {mode} | {L('حد', 'Limit')}: {fa(store.get('prot_limit', 7))}\n"
            rows.append([Button.inline(f"🔁 {L('تغییر حالت', 'Mode')}: {mode}", f"pm:{here}".encode())])
        elif base == 8:                            # فونت ساعت (f: کلاسیک)
            fonts = [("fa", L("فارسی", "Persian")), ("en", "English"), ("bold", L("بولد", "Bold")),
                     ("circle", L("دایره", "Circle")), ("double", L("دوخطی", "Double")), ("mono", L("مونو", "Mono"))]
            try:
                txt += f"🕒 {hooks.clock_text()}\n"
            except Exception:
                log.debug("clock_text failed", exc_info=True)
            rows += [[Button.inline(f"{_dot(store.get('font') == key)} {lab}", f"f:{key}:{here}".encode())
                      for key, lab in fonts[i:i + 3]] for i in range(0, len(fonts), 3)]
            rows.append([Button.inline("👁 " + L("نمونه ساعت", "Time sample"), f"s:{store.get('font')}".encode())])

        if pages > 1:                              # صفحه‌بندی ◀ ۱/۳ ▶
            prev_p = -(base + 10 * ((sub - 1) % pages))
            next_p = -(base + 10 * ((sub + 1) % pages))
            rows.append([Button.inline("◀️", f"p:{prev_p}".encode()),
                         Button.inline(f"{fa(sub + 1)}/{fa(pages)}", f"p:{here}".encode()),
                         Button.inline("▶️", f"p:{next_p}".encode())])
        if btns and base != 8:                     # نوار ابزار: همه روشن/خاموش + علاقه‌مندی + پریست
            rows.append([Button.inline("🟢 " + L("روشن همه", "All on"), f"mx:bulkq:on:{here}".encode()),
                         Button.inline("⚪ " + L("خاموش همه", "All off"), f"mx:bulkq:off:{here}".encode())])
            rows.append([Button.inline(("⭐ " + L("پایان علاقه‌مندی", "Done")) if favmode else ("☆ " + L("علاقه‌مندی‌ها", "Favorites")),
                                       f"mx:favmode:{here}".encode()),
                         Button.inline("🎭 " + L("پریست‌ها", "Presets"), b"p:-9")])
        if not btns and base != 8:
            txt += L("گزینه‌ای برای نمایش نیست.\n", "Nothing to show.\n")
        return txt, rows + _nav(here)

    def start_page() -> int:
        """صفحهٔ شروع پنل بر اساس پوستهٔ ذخیره‌شده (مدرن/کلاسیک).

        قبلاً پنل همیشه از صفحهٔ ۱ (کلاسیک) باز می‌شد و انتخاب «مدرن» فقط تا
        بستن همان پیام باقی میماند؛ این باعث میشد کاربر فکر کند دکمه کار نکرده.
        """
        # پوستهٔ مدرن و حالت انگلیسی هر دو وارد همان داشبورد جدید میشوند
        return -1 if (store.get("style") == "modern" or store.get("lang") == "en") else 1

    def page_view(page: int):
        panel_page.set(page)
        if page < 0:
            return modern_page(page)
        pages = {
            1: page1,
            2: page2,
            3: page3,
            4: page4,
            5: page5,
            6: page6,
            7: page7,
            8: page8,
            9: page9,
            10: page10,
            11: page11,
            12: page12,
            13: page13,
            14: page14,
            15: page15,
        }
        fn = pages.get(page, page1)
        text, rows = fn()
        if store.get("lang") == "en":
            text = loc(text)
            for row in rows:
                for b in row:
                    try:
                        b.text = loc(b.text)
                    except Exception:
                        pass
        return text, rows

    # ───────────────────────── فوتبال (اسکرین‌شات ۱۶۶) ─────────────────────────
    _FB_CODES = {"iran": "irn.1", "epl": "eng.1", "laliga": "esp.1",
                 "ligue1": "fra.1", "bundesliga": "ger.1", "seriea": "ita.1"}

    def _fb_rows():
        import refstyle
        rows = [[Button.inline(f"( {name} )", f"fb:{code}".encode())] for name, code in refstyle.FOOTBALL_LEAGUES]
        rows.append([Button.inline("- Close -", b"x")])
        return rows

    def football_view():
        import refstyle
        return refstyle.FOOTBALL_HEADER, _fb_rows()

    async def football_table(code: str):
        import asyncio
        import json as _json
        import urllib.request as _rq
        import refstyle
        espn = _FB_CODES.get(code)
        if not espn:
            return football_view()

        def fetch():
            req = _rq.Request(f"https://site.api.espn.com/apis/v2/sports/soccer/{espn}/standings",
                              headers={"User-Agent": "Mozilla/5.0"})
            with _rq.urlopen(req, timeout=20) as r:
                return _json.loads(r.read().decode("utf-8", "ignore"))
        try:
            j = await asyncio.get_event_loop().run_in_executor(None, fetch)
            entries = j["children"][0]["standings"]["entries"]
            lines = []
            for e in entries:
                st = {x.get("name"): x.get("value") for x in e.get("stats", [])}
                gd = int(st.get("pointDifferential") or 0)
                lines.append(f"{e['team']['displayName']} - {int(st.get('points') or 0)} - "
                             f"{int(st.get('gamesPlayed') or 0)} - {int(st.get('wins') or 0)} - "
                             f"{int(st.get('ties') or 0)} - {int(st.get('losses') or 0)} - ( {gd:+d} )")
            body = "\n".join(lines) or "خطا ، نتیجه ای یافت نشد."
        except Exception:
            log.debug("football fetch failed", exc_info=True)
            body = "خطا ، نتیجه ای یافت نشد."
        return refstyle.FOOTBALL_HEADER + "\n\n" + body, _fb_rows()

    # ───────────────────────── پنل عملیات روی کاربر ─────────────────────────
    def user_view(uid: int):
        bl = uid in store.get("blacklist", [])
        muted = uid in store.get("muted", [])
        pv_ok = uid in store.get("pv_ok", [])
        special = uid in store.get("special", [])
        watched = uid in store.get("watched", [])
        love = uid in store.get("love_users", [])
        has_bday = str(uid) in store.get("birthdays", {})
        typ_public = store.get("typing_public", False)
        cur_rx = store.get("reactions", {}).get(str(uid), "")

        text = "لطفا عملیاتی که می‌خواهید روی کاربر انجام دهید را انتخاب کنید:"
        typ_user = uid in store.get("typing_users", [])

        def B(label, flag, key):
            return Button.inline(f"• {mark(flag)} {label} •", f"u:{key}:{uid}".encode())

        rows = [
            [B("تولد", has_bday, "bday")],
            [B("ویژه", special, "sp"), B("لیست سیاه", bl, "bl")],
            [B("نظارت", watched, "watch")],
            [B("تایپینگ همگانی", typ_public, "typall"), B("تایپینگ", typ_user, "typ")],
            [B("سکوت پیوی", muted, "mt")],
            [B("تنظیم عشق", love, "love"), B("ذخیره", False, "save")],
            [B("تیک", False, "tick")],
            [B("حذف", False, "del"), B("ترجمه", False, "tr")],
            [Button.inline("• لغو •", b"x")],
        ]
        return text, rows

    # ───────────────────────── اکشن‌های کاربر ─────────────────────────
    def _flip_list(key: str, uid: int):
        lst = store.setdefault(key, [])
        if uid in lst:
            lst.remove(uid)
        else:
            lst.append(uid)
        store.save()

    async def user_action(p):
        sub = p[1]
        uid = int(p[2])
        note = ""

        if sub == "bl":
            _flip_list("blacklist", uid)
            note = "✅ لیست سیاه تغییر کرد" if uid in store.get("blacklist", []) else "❌ از لیست سیاه حذف شد"
        elif sub == "sp":
            _flip_list("special", uid)
            note = "✅ ویژه شد" if uid in store.get("special", []) else "❌ از ویژه حذف شد"
        elif sub == "ok":
            _flip_list("pv_ok", uid)
            note = "✅ اجازه پیوی داده شد" if uid in store.get("pv_ok", []) else "❌ اجازه پیوی برداشته شد"
        elif sub == "mt":
            currently = uid in store.get("muted", [])
            await hooks.set_mute(uid, not currently)
            note = "🔇 سکوت پیوی فعال شد" if not currently else "🔊 سکوت پیوی برداشته شد"
        elif sub == "blk":
            try:
                await userbot(functions.contacts.BlockRequest(id=await userbot.get_input_entity(uid)))
                note = "⛔ کاربر بلاک شد"
            except Exception as e:
                note = f"❌ خطا در بلاک: {e}"
        elif sub == "unb":
            try:
                await userbot(functions.contacts.UnblockRequest(id=await userbot.get_input_entity(uid)))
                note = "✅ کاربر آنبلاک شد"
            except Exception as e:
                note = f"❌ خطا در آنبلاک: {e}"
        elif sub == "rx":
            store.setdefault("reactions", {})[str(uid)] = p[3]
            store.save()
            note = f"😍 واکنش تنظیم شد: {p[3]}"
        elif sub == "rx0":
            store.get("reactions", {}).pop(str(uid), None)
            store.save()
            note = "واکنش حذف شد"

        # ── تولد ──
        elif sub == "bday":
            bdays = store.setdefault("birthdays", {})
            key = str(uid)
            if key in bdays:
                del bdays[key]
                store.save()
                note = "🎂 تولد حذف شد"
            else:
                # اگر تاریخ نداشت، فقط علامت می‌زنیم که تولد داره (کاربر بعداً با دستور تنظیم می‌کنه)
                bdays[key] = "تنظیم‌شده"
                store.save()
                note = "🎂 کاربر به لیست تولد اضافه شد\nبرای تنظیم تاریخ: .تولد تنظیم YYYY-MM-DD"

        # ── نظارت ──
        elif sub == "watch":
            _flip_list("watched", uid)
            if uid in store.get("watched", []):
                note = "👁 نظارت فعال شد\nهر پیام و آنلاین شدنش به Saved Messages میاد"
            else:
                note = "👁 نظارت غیرفعال شد"

        # ── تایپینگ (به این کاربر) ──
        elif sub == "typ":
            try:
                entity = await userbot.get_input_entity(uid)
                # ارسال اکشن تایپینگ چند ثانیه
                for _ in range(3):
                    await userbot(functions.messages.SetTypingRequest(
                        peer=entity,
                        action=types.SendMessageTypingAction()
                    ))
                    await asyncio.sleep(2)
                note = "⌨️ تایپینگ ارسال شد"
            except Exception as e:
                note = f"❌ خطا در تایپینگ: {e}"

        # ── تایپینگ همگانی (تگل سراسری) ──
        elif sub == "typall":
            # این دکمه وضعیت سراسری را تغییر می‌دهد + برای این کاربر هم علامت می‌زند
            current = store.get("typing_public", False)
            store["typing_public"] = not current
            store.save()
            note = "⌨️ تایپینگ همگانی روشن شد" if not current else "⌨️ تایپینگ همگانی خاموش شد"

        # ── تنظیم عشق ──
        elif sub == "love":
            _flip_list("love_users", uid)
            if uid in store.get("love_users", []):
                note = "❤️ تنظیم عشق فعال شد\nپیام‌های این کاربر پاسخ ویژه می‌گیرند"
            else:
                note = "❤️ تنظیم عشق غیرفعال شد"

        # ── ذخیره (آخرین پیام‌های کاربر) ──
        elif sub == "save":
            try:
                entity = await userbot.get_entity(uid)
                msgs = []
                async for msg in userbot.iter_messages(entity, limit=5):
                    if msg.message:
                        msgs.append(msg.message[:300])
                    elif msg.media:
                        msgs.append("[مدیا]")
                if msgs:
                    text = f"💾 ذخیره از کاربر {uid}:\n\n" + "\n---\n".join(reversed(msgs))
                    await userbot.send_message("me", text[:4000])
                    note = f"💾 {len(msgs)} پیام آخر ذخیره شد"
                else:
                    note = "هیچ پیامی پیدا نشد"
            except Exception as e:
                note = f"❌ خطا در ذخیره: {e}"

        # ── تیک (خواندن پیام‌ها) ──
        elif sub == "tick":
            try:
                entity = await userbot.get_input_entity(uid)
                await userbot(functions.messages.ReadHistoryRequest(peer=entity, max_id=0))
                note = "✅ پیام‌ها خوانده (تیک) شدند"
            except Exception as e:
                note = f"❌ خطا در تیک: {e}"

        # ── حذف (پیام‌های اخیر با این کاربر در پیوی) ──
        elif sub == "del":
            try:
                entity = await userbot.get_entity(uid)
                deleted = 0
                async for msg in userbot.iter_messages(entity, limit=30):
                    try:
                        await msg.delete()
                        deleted += 1
                    except Exception:
                        pass
                note = f"🗑 {deleted} پیام حذف شد"
            except Exception as e:
                note = f"❌ خطا در حذف: {e}"

        # ── ترجمه (آخرین پیام کاربر) ──
        elif sub == "tr":
            try:
                entity = await userbot.get_entity(uid)
                last = None
                async for msg in userbot.iter_messages(entity, limit=5):
                    if msg.message and msg.message.strip():
                        last = msg.message
                        break
                if not last:
                    note = "پیامی برای ترجمه پیدا نشد"
                else:
                    # استفاده از deep_translator اگر موجود باشد
                    try:
                        from deep_translator import GoogleTranslator
                        translated = GoogleTranslator(source="auto", target="fa").translate(last[:500])
                        await userbot.send_message("me", f"🌐 ترجمه از {uid}:\n\nاصلی:\n{last[:500]}\n\nترجمه:\n{translated}")
                        note = "🌐 ترجمه ارسال شد به Saved Messages"
                    except Exception as te:
                        # fallback ساده
                        await userbot.send_message("me", f"🌐 متن برای ترجمه از {uid}:\n\n{last[:1000]}")
                        note = f"متن ذخیره شد (مترجم خطا داد: {te})"
            except Exception as e:
                note = f"❌ خطا در ترجمه: {e}"

        return note

    # ───────────────────────── راهنمای تعاملی ─────────────────────────
    # منبع واحد راهنما guide.py + guide_data.json است؛ کپی قدیمی و نادرست
    # در این فایل حذف شد تا توضیحات اشتباه دوباره نمایش داده نشوند.
    def guide_home():
        import guide
        rows = [[Button.inline(label, data.encode()) for label, data in r]
                for r in guide.fa_home_buttons()]
        return guide.home_msg(), rows

    def guide_category(index):
        import guide
        text, _labels = guide.fa_category(index)
        rows = [[Button.inline(lab, data.encode()) for lab, data in r]
                for r in guide.fa_category_buttons(index)]
        return text, rows

    def guide_topic(index, topic_index):
        import guide
        return guide.fa_topic(index, topic_index), [
            [Button.inline("• بازگشت •", f"h:c:{index}".encode()), Button.inline("• بستن •", b"x")]]


    # ───────────────────────── لیستها به صورت دکمهای ─────────────────────────
    # منوی «لیست ها» — ۱۴ ردیف مطابق الگوی مرجع
    LIST_MENU = [
        ("bio_texts", "📝 بیو"), ("name_texts", "👤 نام"), ("banner_texts", "🖼 بنر"),
        ("love_users", "💘 عشق"), ("muted", "🔇 سکوت"), ("whitelist", "⚪ سفید"),
        ("blacklist", "⚫ سیاه"), ("pv_filter", "🔒 فیلتر"), ("typing_users", "⌨️ تایپینگ"),
        ("bday_texts", "🎂 تولد"),
        ("enemy_all", "😈 دشمن (همه)"), ("enemy_here", "😈 دشمن (اینجا)"),
        ("friend_all", "👹 دوست دشمن (همه)"), ("friend_here", "👹 دوست دشمن (اینجا)"),
    ]

    def _list_items(key):
        """مقادیر یک ردیف لیست — کلیدهای مرکب dشمن/دوست دشمن هم پوشش داده میشوند."""
        if key in ("enemy_all", "enemy_here", "enemy_pv", "enemy_group",
                   "friend_all", "friend_here", "friend_pv", "friend_group"):
            kind = "enemy" if key.startswith("enemy") else "friend"
            d = store.get(kind) or {}
            if not isinstance(d, dict):
                return []
            if key.endswith(("_all", "_pv", "_group")):
                return list(d.get(key.rsplit("_", 1)[1]) or [])
            here = d.get("here") or {}
            cid = panel_chat.get()
            return list(here.get(str(cid), [])) if cid is not None else []
        v = store.get(key)
        if isinstance(v, dict):
            return [f"{k}: {x}" for k, x in v.items()]
        if isinstance(v, list):
            return list(v)
        return []

    def _list_len(key):
        return len(_list_items(key))

    def lists_view():
        """همان منوی لیست‌ها که دستور «لیست ها» هم دقیقاً همین را نشان می‌دهد."""
        try:
            import selfbot as _sb
            return _sb.lists_payload(panel_chat.get())
        except Exception:
            log.debug("lists_payload failed", exc_info=True)
            return ("لیست‌ها در دسترس نیست.", [[Button.inline("• بستن •", b"x")]])

    LIST_PAGE_SIZE = 8

    def _short(value, limit=38):
        """برچسب دکمهٔ هر مورد — تک‌خطی و کوتاه."""
        text = str(value).replace("\n", " ").strip()
        return text if len(text) <= limit else text[:limit - 1] + "…"

    def list_detail(key, page=1):
        """موارد لیست به صورت دکمه — هر مورد یک دکمه، با صفحه‌بندی."""
        label = next((lab for k, lab in LIST_MENU if k == key), key)
        items = _list_items(key)
        total = len(items)
        pages = max(1, (total + LIST_PAGE_SIZE - 1) // LIST_PAGE_SIZE)
        try:
            page = int(page)
        except (TypeError, ValueError):
            page = 1
        page = min(max(1, page), pages)
        start = (page - 1) * LIST_PAGE_SIZE
        chunk = items[start:start + LIST_PAGE_SIZE]
        head = f"📋 {label} — {fa(total)} مورد"
        if pages > 1:
            head += f"  •  صفحه {fa(page)} از {fa(pages)}"
        head += "\n" + ("روی هر مورد بزن تا مدیریتش کنی." if total else "این لیست خالی است.")
        rows = [[Button.inline(f"{fa(start + i + 1)}. {_short(x)}", f"ld:{key}:{start + i}".encode())]
                for i, x in enumerate(chunk)]
        if pages > 1:
            rows.append([
                Button.inline("‹", f"l:{key}:{page - 1}".encode()) if page > 1 else Button.inline("•", b"noop"),
                Button.inline(f"{fa(page)}/{fa(pages)}", f"l:{key}:{page}".encode()),
                Button.inline("›", f"l:{key}:{page + 1}".encode()) if page < pages else Button.inline("•", b"noop"),
            ])
        if total:
            rows.append([Button.inline(L("🗑 پاکسازی لیست", "🗑 Clear list"), f"lc:{key}".encode())])
        rows.append([Button.inline("• بازگشت •", b"lists:home"), Button.inline("• بستن •", b"x")])
        return head, rows

    def list_item_view(key, idx):
        """نمایش یک مورد با متن کامل و امکان حذف همان مورد."""
        label = next((lab for k, lab in LIST_MENU if k == key), key)
        items = _list_items(key)
        try:
            idx = int(idx)
        except (TypeError, ValueError):
            idx = -1
        if not 0 <= idx < len(items):
            return list_detail(key)
        text = f"📋 {label} — مورد {fa(idx + 1)}\n\n{str(items[idx])[:3500]}"
        rows = [
            [Button.inline(L("🗑 حذف این مورد", "🗑 Delete this item"), f"lrm:{key}:{idx}".encode())],
            [Button.inline("• بازگشت •", f"l:{key}:{idx // LIST_PAGE_SIZE + 1}".encode()),
             Button.inline("• بستن •", b"x")],
        ]
        return text, rows

    def list_remove(key, idx):
        """حذف یک مورد از لیست — لیست ساده، dict و دشمن/دوست دشمن."""
        try:
            idx = int(idx)
        except (TypeError, ValueError):
            return False
        if key in ("enemy_all", "enemy_here", "friend_all", "friend_here"):
            kind_e = "enemy" if key.startswith("enemy") else "friend"
            d = store.setdefault(kind_e, {})
            if not isinstance(d, dict):
                d = {}
                store[kind_e] = d
            if key.endswith("_all"):
                bucket = d.setdefault("all", [])
            else:
                here = d.setdefault("here", {})
                bucket = here.setdefault(str(panel_chat.get()), [])
        else:
            value = store.get(key)
            if isinstance(value, dict):
                keys = list(value.keys())
                if 0 <= idx < len(keys):
                    value.pop(keys[idx], None)
                    store.save()
                    return True
                return False
            if not isinstance(value, list):
                return False
            bucket = value
        if 0 <= idx < len(bucket):
            bucket.pop(idx)
            store.save()
            return True
        return False

    # ───────────────────────── منوی لاگین / استارت (شبیه سلف‌بات‌های تجاری) ─────────────────────────
    def _expire_days_left():
        import time as _t
        e = store.get("expire_at") or 0
        if not e:
            return None
        left = e - _t.time()
        return max(0, int(left // 86400))

    def _shop():
        """بخش فروشگاه (market) داخل همان استور."""
        return store.d.setdefault("market", {})

    def _shop_admin(uid):
        if uid == owner_id:
            return True
        mk = _shop()
        if uid in (mk.get("admins") or []):
            return True
        try:
            import market as _mk
            return uid in _mk.OWNERS or uid in _mk.FIXED_ADMINS
        except Exception:
            return False

    def auth_view(uid):
        """متن الزامی احراز هویت + دکمه ارسال عکس."""
        import authflow
        mk = _shop()
        state = authflow.auth_state(mk, uid)
        body = authflow.auth_text(mk, (store.get("support_user") or "").lstrip("@"))
        if state == authflow.PENDING:
            body = "🕓 درخواست احراز شما در انتظار بررسی است.\n\n" + body
        elif state == authflow.REJECTED:
            body = "❌ احراز قبلی رد شد؛ دوباره عکس واضح بفرست.\n\n" + body
        rows = [[Button.inline("📤 ارسال عکس احراز", b"login:authsend")],
                [Button.inline("🔙 بازگشت", b"login:home")]]
        return body, rows

    def login_home(user):
        uname = getattr(user, "username", None)
        first = getattr(user, "first_name", None) or "کاربر"
        mention = f"@{uname}" if uname else first
        product = store.get("product_name") or "TOP TOPY SELF"
        days = _expire_days_left()
        if days is None:
            exp_line = "انقضا : ( دائمی ♾ )"
        else:
            exp_line = f"انقضا : ( {fa(days)} روز )"

        text = (
            f"🌹 سلام [[{mention}]] عزیز 👋🏻\n\n"
            f"به ربات **{product}** خوش آمدید!\n"
            f"این ربات جهت مدیریت، فعال‌سازی و پشتیبانی سلف راه اندازی شده.\n\n"
            f"🎧 : توضیحات و راهنما از دکمه‌ها\n"
            f"🤔 : فعال‌سازی با کد ۳۰ روزه | تمدید با کد جدا\n\n"
            f"در صورت بروز مشکل با پشتیبانی در ارتباط باشید."
        )
        support = (store.get("support_user") or "").lstrip("@")
        channel = (store.get("channel_user") or "").lstrip("@")

        rows = [
            [Button.inline("🎧 پشتیبانی", b"login:support"), Button.inline("📖 راهنما", b"login:help")],
            [Button.inline("🤔 دستورات چیست؟", b"login:cmds")],
            [Button.inline(exp_line, b"login:expire")],
            [Button.inline("✅ احراز هویت", b"login:id")],
            [Button.inline("🛒 خرید و فعال‌سازی سلف", b"login:buy")],
            [Button.inline("🔄 تمدید اشتراک", b"login:renew")],
            [Button.inline("🔑 فعال‌سازی با کد", b"login:code")],
            [Button.inline("💎 نرخ", b"login:rates")],
        ]
        if channel:
            rows.append([Button.url("📢 کانال ما", f"https://t.me/{channel}")])
        if support:
            rows.append([Button.url("💬 پشتیبانی مستقیم", f"https://t.me/{support}")])
        rows.append([Button.inline("⚙️ پنل سلف", b"login:panel")])
        if _shop_admin(getattr(user, "id", 0)):
            rows.insert(0, [Button.inline("🛠 پنل مدیریت", b"login:admin")])
        return text, rows


    # ───────────────────────── فروش / پرداخت ─────────────────────────
    # state در حافظه + store["pending_payments"]
    _pay_wait = {}  # uid -> kind (activate|renew) while collecting photos

    def _payment_text(kind: str = "activate") -> str:
        card = store.get("payment_card") or ""
        owner = store.get("payment_card_owner") or ""
        if kind == "renew":
            amount = store.get("payment_amount_renew") or store.get("payment_amount") or "—"
            title = "🔄 **تمدید اشتراک (۳۰ روز)**"
        else:
            amount = store.get("payment_amount") or "—"
            title = "🛒 **خرید و فعال‌سازی سلف (۳۰ روز)**"
        if not card:
            return (
                title + "\n\n"
                "⚠️ هنوز شماره کارت توسط مالک تنظیم نشده.\n"
                "مالک باید بزند:\n`.کارت تنظیم شماره | نام | مبلغ | مبلغ تمدید`"
            )
        return (
            f"{title}\n\n"
            f"💳 **اطلاعات واریز**\n\n"
            f"🔢 شماره کارت:\n`{card}`\n\n"
            f"👤 به نام: **{owner or '—'}**\n"
            f"💰 مبلغ: **{amount}**\n\n"
            f"⚠️ **مهم:**\n"
            f"بعد از واریز، **عکس رسید واریزی** (و در صورت نیاز عکس کارت) را در همین چت بفرست.\n"
            f"سپس دکمه «ارسال برای تایید ادمین» را بزن.\n\n"
            f"پس از تایید ادمین، "
            + ("اشتراک ۳۰ روزه خودکار تمدید می‌شود." if kind == "renew"
               else "بستهٔ ۳۰ روزه فعال می‌شود و کد برایت ارسال می‌گردد.")
        )

    def _pay_buttons(kind: str):
        return [
            [Button.inline("✅ ارسال برای تایید ادمین", f"pay:submit:{kind}".encode())],
            [Button.inline("🗑 پاک کردن عکس‌ها", f"pay:clear:{kind}".encode())],
            [Button.inline("🔙 بازگشت", b"login:home")],
        ]

    async def _notify_admins_payment(buyer_id: int, kind: str, photos: list):
        """ارسال رسیدها به صاحب سلف برای تایید/رد."""
        kind_fa = "تمدید" if kind == "renew" else "خرید/فعال‌سازی"
        caption = (
            f"🧾 **درخواست {kind_fa}**\n\n"
            f"👤 کاربر: `{buyer_id}`\n"
            f"📦 نوع: {kind_fa} (۳۰ روز)\n"
            f"📷 تعداد رسید: {len(photos)}\n\n"
            f"تایید = اعمال خودکار لایسنس برای کاربر"
        )
        buttons = [
            [Button.inline("✅ تایید و اعمال", f"pay:approve:{buyer_id}:{kind}".encode()),
             Button.inline("❌ رد", f"pay:reject:{buyer_id}".encode())],
        ]
        # forward/copy media to owner
        for i, msg_id in enumerate(photos):
            try:
                # re-send from bot's view - we stored file ids as message ids in private chat with user
                await bot.forward_messages(owner_id, msg_id, buyer_id)
            except Exception:
                log.exception("forward proof failed")
        await bot.send_message(owner_id, caption, buttons=buttons, parse_mode="md")

    async def _apply_payment(buyer_id: int, kind: str) -> str:
        """بعد از تایید ادمین: فعال یا تمدید خودکار + ارسال پیام به خریدار."""
        import time as _t
        import secrets, string
        days = 30
        now = _t.time()
        alphabet = string.ascii_uppercase + string.digits
        auto = store.get("payment_auto_activate", True)

        if kind == "renew":
            base = max(now, store.get("expire_at") or 0)
            # اگر لایسنس به این کاربر وصل نیست، فقط کد تمدید بده
            if auto and (store.get("license_bound") in (None, buyer_id) or store.get("license_bound") == buyer_id):
                store["expire_at"] = base + days * 86400
                store["expire_warned"] = 0
                store["self_on"] = True
                if not store.get("license_bound"):
                    store["license_bound"] = buyer_id
                store.save()
                msg = (
                    f"✅ **پرداخت تمدید تایید شد!**\n\n"
                    f"⏱ +{days} روز به اشتراک اضافه شد.\n"
                    f"از سلف دستور `.انقضا` را بزن."
                )
                return msg
            else:
                code = "RENEW-" + "".join(secrets.choice(alphabet) for _ in range(4)) + "-" + "".join(secrets.choice(alphabet) for _ in range(4))
                codes = store.setdefault("license_codes", {})
                codes[code] = {"days": days, "kind": "renew", "created": now, "used_by": None, "used_at": None, "note": f"pay:{buyer_id}"}
                store["license_codes"] = codes
                store.save()
                return (
                    f"✅ **پرداخت تمدید تایید شد!**\n\n"
                    f"🎫 کد تمدید شما:\n`{code}`\n\n"
                    f"در سلف بزن:\n`.فعالسازی {code}`"
                )
        else:
            # خرید / فعال‌سازی
            if auto and (store.get("license_bound") in (None, buyer_id)):
                store["expire_at"] = now + days * 86400
                store["license_bound"] = buyer_id
                store["license_activated_at"] = now
                store["expire_warned"] = 0
                store["self_on"] = True
                store.save()
                return (
                    f"✅ **پرداخت تایید شد — سلف فعال شد!**\n\n"
                    f"⏱ بستهٔ ثابت {days} روزه از الان شروع شد.\n"
                    f"🔐 احراز هویت روی آیدی شما ثبت شد.\n"
                    f"دستور `.انقضا` را در سلف بزن."
                )
            code = "TOPY-" + "".join(secrets.choice(alphabet) for _ in range(4)) + "-" + "".join(secrets.choice(alphabet) for _ in range(4))
            codes = store.setdefault("license_codes", {})
            codes[code] = {"days": days, "kind": "activate", "created": now, "used_by": None, "used_at": None, "note": f"pay:{buyer_id}"}
            store["license_codes"] = codes
            store.save()
            return (
                f"✅ **پرداخت تایید شد!**\n\n"
                f"🎫 کد فعال‌سازی شما:\n`{code}`\n\n"
                f"در سلف بزن:\n`.فعالسازی {code}`\n\n"
                f"⏱ اعتبار: {days} روز ثابت"
            )


    # ───────────────────────── هندلرها ─────────────────────────
    # (غیرفعال: /start و پرداخت حالا در market.py است)
    # @bot.on(events.NewMessage(pattern=r"^/start"))
    async def on_start(event):
        user = await event.get_sender()
        text, rows = login_home(user)
        await event.respond(text, buttons=rows, parse_mode="md")



    # @bot.on(events.NewMessage(func=lambda e: e.is_private and e.photo))
    async def on_payment_photo(event):
        """جمع‌آوری رسید واریزی وقتی کاربر در مرحله پرداخت است."""
        uid = event.sender_id
        pp = store.get("pending_payments") or {}
        entry = pp.get(str(uid))
        if not entry or entry.get("step") not in ("waiting_payment_proof", "waiting"):
            # also accept if in memory wait map
            if uid not in _pay_wait:
                return
            entry = {"kind": _pay_wait[uid], "photos": [], "step": "waiting_payment_proof"}
        photos = entry.get("photos") or []
        photos.append(event.message.id)
        entry["photos"] = photos[-10:]  # max 10
        entry["step"] = "waiting_payment_proof"
        if uid in _pay_wait:
            entry["kind"] = _pay_wait[uid]
        pp[str(uid)] = entry
        store["pending_payments"] = pp
        store.save()
        n = len(entry["photos"])
        await event.reply(
            f"📷 رسید ثبت شد ({n}).\nوقتی تمام شد دکمه «ارسال برای تایید ادمین» را بزن.",
            buttons=_pay_buttons(entry.get("kind") or "activate"),
        )


    def render_live(page, cid):
        chat_token = panel_chat.set(cid)
        page_token = panel_page.set(None)
        try:
            text, rows = page_view(page)
            return text, bind_buttons(rows, cid)
        finally:
            panel_chat.reset(chat_token)
            panel_page.reset(page_token)

    live = LivePanels(bot, store, render_live)
    hooks.refresh_panels = live.refresh
    # The user runtime owns the command dispatcher; keep a single shared store.
    import sys
    module = sys.modules.get(getattr(hooks.set_toggle, "__module__", ""))
    if module is not None and getattr(module, "store", None) is store:
        module.refresh_panels = live.refresh

    @bot.on(events.Raw(types.UpdateBotInlineSend))
    async def on_inline_sent(update):
        # Immediate command-to-panel refresh for untouched panels requires
        # BotFather inline feedback at 100%; callbacks also register every panel.
        if update.user_id != owner_id or not update.msg_id or not update.id.startswith("panel:"):
            return
        try:
            _, cid = split_query(update.query)
            page = int(update.id.split(":", 1)[1])
            live.remember(update.msg_id, cid, page)
        except (ValueError, UnicodeError):
            log.warning("Invalid chosen-inline panel update")

    SHARED = os.getenv("SHARED_PANEL") == "1"   # یک ربات برای چند سلف: هر پروسه فقط به صاحب خودش جواب می‌دهد

    @bot.on(events.InlineQuery)
    async def on_inline(event):
        if event.sender_id != owner_id:
            return None if SHARED else await event.answer([], cache_time=0)

        try:
            q, cid = split_query(event.text)
        except ValueError:
            return await event.answer([], cache_time=0)
        panel_chat.set(cid)
        panel_page.set(None)
        if q and q[0] in ("help", "guide", "راهنما"):
            import guide
            text = guide.strip_cmd_dots(guide.lang_msg())
            rows = [[Button.inline(a, b.encode()) for a, b in r] for r in guide.lang_buttons()]
            title = "راهنمای سلف / Selfbot help"
        elif len(q) == 2 and q[0] == "user" and q[1].lstrip("-").isdigit():
            text, rows = user_view(int(q[1]))
            title = "پنل کاربر"
        elif q and q[0] in ("lists", "لیستها", "لیست_ها"):
            text, rows = lists_view()
            title = "لیستهای سلف"
        elif q and q[0] == "panel" and len(q) > 1:
            # پرش سریع به یک بخش مدرن:  panel -2  /  panel general
            target = q[1]
            jump = None
            if target.lstrip("-").isdigit():
                cand = int(target)
                jump = cand if cand < 0 else (-cand if 2 <= cand <= 8 else None)
            else:
                aliases = {"general": -2, "عمومی": -2, "pv": -3, "پیوی": -3,
                           "typing": -4, "تایپینگ": -4, "format": -5, "قالب": -5,
                           "protect": -6, "محافظت": -6, "group": -6, "گروه": -6,
                           "clock": -7, "ساعت": -7, "auto": -7, "خودکار": -7,
                           "font": -8, "فونت": -8}
                jump = aliases.get(target)
            text, rows = page_view(jump if jump is not None else start_page())
            title = "پنل سلف • TOPY"
        elif q and q[0] in ("tv", "تلویزیون"):
            import refstyle
            text = refstyle.TV_HEADER
            rows = [[Button.url(a, u) for a, u in r] for r in refstyle.tv_rows()]
            title = "تلویزیون"
        elif q and q[0] in ("football", "فوتبال"):
            text, rows = football_view()
            title = "فوتبال"
        else:
            text, rows = page_view(start_page())
            title = "پنل سلف • TOPY"

        rows = bind_buttons(rows, panel_chat.get())
        result_id = f"panel:{panel_page.get()}" if panel_page.get() is not None else None
        res = event.builder.article(title, text=text, buttons=rows, parse_mode=BoldParser(), id=result_id)
        await event.answer([res], cache_time=0, private=True)

    @bot.on(events.CallbackQuery)
    async def on_cb(event):
        if event.data.startswith((b"m:", b"o:")):      # دکمه‌های فروشگاه/هاستینگ
            return
        if SHARED and event.sender_id != owner_id:     # پروسهٔ سلفِ شخص دیگر؛ جواب نده
            return
        try:
            data, cid = split_callback(event.data)
            # Never infer an inline peer from the callback sender/message ID.
            if cid is None and not getattr(event, "via_inline", False):
                cid = chat_id(getattr(event, "chat_id", None))
        except (ValueError, UnicodeError):
            return await event.answer(unknown_chat, alert=True)
        panel_chat.set(cid)
        panel_page.set(None)
        p = data.split(":")
        note = ""
        kind = p[0] if p else ""

        # منوی دکمهای لیستها — نمایش تمام موارد هر لیست
        if kind == "fb":
            text, rows = await football_table(p[1] if len(p) > 1 else "")
            await pedit(event, text, buttons=rows, parse_mode=None)
            return await event.answer()
        if kind == "lists":
            text, rows = lists_view()
            await pedit(event, text, buttons=rows, parse_mode=None)
            return await event.answer()
        if kind == "v":
            if p[1] == "auto":
                text, rows = page_auto()
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer()
        if kind == "l":
            key = p[1] if len(p) > 1 else ""
            page = p[2] if len(p) > 2 else 1
            text, rows = list_detail(key, page)
            await pedit(event, text, buttons=rows, parse_mode=None)
            return await event.answer()
        if kind == "ld":
            key = p[1] if len(p) > 1 else ""
            idx = p[2] if len(p) > 2 else 0
            text, rows = list_item_view(key, idx)
            await pedit(event, text, buttons=rows, parse_mode=None)
            return await event.answer()
        if kind == "lrm":
            if event.sender_id != owner_id:
                return await event.answer("⛔ فقط صاحب سلف", alert=True)
            key = p[1] if len(p) > 1 else ""
            idx = p[2] if len(p) > 2 else 0
            done = list_remove(key, idx)
            text, rows = list_detail(key)
            await pedit(event, text, buttons=rows, parse_mode=None)
            return await event.answer(L("مورد حذف شد", "Item deleted") if done
                                      else L("مورد پیدا نشد", "Item not found"))
        if kind == "lc":
            if event.sender_id != owner_id:
                return await event.answer("⛔ فقط صاحب سلف", alert=True)
            key = p[1] if len(p) > 1 else ""
            if key.endswith("_here") and panel_chat.get() is None:
                return await event.answer(unknown_chat, alert=True)
            if key in ("enemy_all", "enemy_here", "friend_all", "friend_here"):
                kind_e = "enemy" if key.startswith("enemy") else "friend"
                d = store.setdefault(kind_e, {})
                if not isinstance(d, dict):
                    d = {}
                    store[kind_e] = d
                if key.endswith("_all"):
                    d["all"] = []
                else:
                    d.setdefault("here", {})[str(panel_chat.get())] = []
            else:
                store[key] = [] if not isinstance(store.get(key), dict) else {}
            store.save()
            text, rows = list_detail(key)
            await pedit(event, text, buttons=rows, parse_mode=None)
            return await event.answer(L("لیست پاک شد", "List cleared"))

        # دکمههای منوی لاگین / فروش برای همه
        if kind == "login":
            try:
                action = p[1] if len(p) > 1 else ""
                if action == "home":
                    user = await event.get_sender()
                    text, rows = login_home(user)
                    await pedit(event, text, buttons=rows, parse_mode="md")
                    return await event.answer()
                if action == "support":
                    sup = (store.get("support_user") or "").lstrip("@")
                    msg = f"🎧 پشتیبانی: @{sup}" if sup else "🎧 یوزرنیم پشتیبانی تنظیم نشده.\nمالک: `.پشتیبانی تنظیم username`"
                    return await event.answer(msg, alert=True)
                if action == "help":
                    return await event.answer("📖 از دکمه راهنما یا دستور .راهنما در سلف استفاده کن.", alert=True)
                if action == "cmds":
                    return await event.answer(
                        "دستورات:\n.فعالسازی کد\n.انقضا\n.دشمن\n.فحش\n.پنل\n.راهنما",
                        alert=True,
                    )
                if action == "expire":
                    days = _expire_days_left()
                    if days is None:
                        return await event.answer("♾ لایسنس دائمی — بدون انقضا", alert=True)
                    return await event.answer(f"⏳ انقضا : ( {days} روز )", alert=True)
                if action == "id":
                    import authflow
                    mk = _shop()
                    if authflow.auth_state(mk, event.sender_id) == authflow.APPROVED:
                        return await event.answer("✅ احراز هویت شما تایید شده است.", alert=True)
                    text, rows = auth_view(event.sender_id)
                    await pedit(event, text, buttons=rows, parse_mode="md")
                    return await event.answer()
                if action == "authsend":
                    mk = _shop()
                    if str(event.sender_id) not in {str(x) for x in (mk.get("auth_wait") or [])}:
                        mk.setdefault("auth_wait", []).append(event.sender_id)
                    store.save()
                    return await event.answer("📷 عکس کارت + نوشته را همین‌جا بفرست.", alert=True)
                if action == "admin":
                    if not _shop_admin(event.sender_id):
                        return await event.answer("⛔ فقط ادمین", alert=True)
                    try:
                        import market as _mk
                        text, rows = _mk.HOOKS["admin_menu"]()
                    except Exception:
                        log.debug("admin menu unavailable", exc_info=True)
                        return await event.answer("پنل مدیریت در دسترس نیست.", alert=True)
                    await pedit(event, text, buttons=rows, parse_mode="md")
                    return await event.answer()
                if action == "buy":
                    import authflow
                    gate = authflow.auth_gate(_shop(), event.sender_id)
                    if gate:
                        return await event.answer(gate[:190], alert=True)
                    _pay_wait[event.sender_id] = "activate"
                    pp = store.setdefault("pending_payments", {})
                    pp[str(event.sender_id)] = {"kind": "activate", "photos": [], "step": "waiting_payment_proof"}
                    store["pending_payments"] = pp
                    store.save()
                    await pedit(event, _payment_text("activate"), buttons=_pay_buttons("activate"), parse_mode="md")
                    return await event.answer()
                if action == "renew":
                    import authflow
                    gate = authflow.auth_gate(_shop(), event.sender_id)
                    if gate:
                        return await event.answer(gate[:190], alert=True)
                    _pay_wait[event.sender_id] = "renew"
                    pp = store.setdefault("pending_payments", {})
                    pp[str(event.sender_id)] = {"kind": "renew", "photos": [], "step": "waiting_payment_proof"}
                    store["pending_payments"] = pp
                    store.save()
                    await pedit(event, _payment_text("renew"), buttons=_pay_buttons("renew"), parse_mode="md")
                    return await event.answer()
                if action == "code":
                    return await event.answer(
                        "🔑 فعال‌سازی: .فعالسازی TOPY-XXXX-XXXX\n(بسته ۳۰ روزه از الان)\nتمدید: .فعالسازی RENEW-XXXX-XXXX\n(+۳۰ روز به باقی‌مانده)",
                        alert=True,
                    )
                if action == "rates":
                    import authflow
                    mk = _shop()
                    if not mk.get("plans"):
                        a = store.get("payment_amount") or "—"
                        r = store.get("payment_amount_renew") or "—"
                        return await event.answer(f"💎 خرید: {a}\n🔄 تمدید: {r}", alert=True)
                    await pedit(event, authflow.pricing_text(mk),
                                buttons=[[Button.inline("🔙 بازگشت", b"login:home")]])
                    return await event.answer()
                if action == "panel":
                    if event.sender_id != owner_id:
                        return await event.answer("⛔ پنل تنظیمات فقط برای صاحب سلف است.", alert=True)
                    text, rows = page_view(start_page())
                    await pedit(event, text, buttons=rows, parse_mode=None)
                    return await event.answer()
                return await event.answer()
            except Exception as e:
                log.exception("login callback")
                return await event.answer(f"❌ {e}", alert=True)

        # پرداخت: submit / clear / approve / reject
        if kind == "pay":
            try:
                action = p[1] if len(p) > 1 else ""
                if action == "submit":
                    kind_pay = p[2] if len(p) > 2 else "activate"
                    uid = event.sender_id
                    pp = store.setdefault("pending_payments", {})
                    entry = pp.get(str(uid)) or {"kind": kind_pay, "photos": [], "step": "waiting"}
                    photos = entry.get("photos") or []
                    if not photos:
                        return await event.answer("❌ هنوز عکسی نفرستادی. اول رسید را در همین چت بفرست.", alert=True)
                    entry["step"] = "payment_pending_review"
                    entry["kind"] = kind_pay
                    pp[str(uid)] = entry
                    store["pending_payments"] = pp
                    store.save()
                    _pay_wait.pop(uid, None)
                    await _notify_admins_payment(uid, kind_pay, photos)
                    await pedit(event, 
                        "✅ رسیدها برای ادمین ارسال شد.\nمنتظر تایید بمان.\nپس از تایید، لایسنس خودکار اعمال می‌شود.",
                        buttons=[[Button.inline("🔙 منوی اصلی", b"login:home")]],
                        parse_mode="md",
                    )
                    return await event.answer("ارسال شد")
                if action == "clear":
                    kind_pay = p[2] if len(p) > 2 else "activate"
                    uid = event.sender_id
                    pp = store.setdefault("pending_payments", {})
                    pp[str(uid)] = {"kind": kind_pay, "photos": [], "step": "waiting_payment_proof"}
                    store["pending_payments"] = pp
                    store.save()
                    return await event.answer("🗑 لیست عکس‌ها پاک شد. دوباره بفرست.", alert=True)
                if action == "approve":
                    if event.sender_id != owner_id:
                        return await event.answer("⛔ فقط ادمین", alert=True)
                    buyer_id = int(p[2])
                    kind_pay = p[3] if len(p) > 3 else "activate"
                    pp = store.setdefault("pending_payments", {})
                    pp.pop(str(buyer_id), None)
                    store["pending_payments"] = pp
                    store.save()
                    msg = await _apply_payment(buyer_id, kind_pay)
                    try:
                        await bot.send_message(buyer_id, msg, parse_mode="md")
                    except Exception:
                        log.exception("notify buyer approve")
                    await pedit(event, f"✅ پرداخت کاربر `{buyer_id}` تایید و اعمال شد.", buttons=None, parse_mode="md")
                    return await event.answer("تایید شد")
                if action == "reject":
                    if event.sender_id != owner_id:
                        return await event.answer("⛔ فقط ادمین", alert=True)
                    buyer_id = int(p[2])
                    pp = store.setdefault("pending_payments", {})
                    pp.pop(str(buyer_id), None)
                    store["pending_payments"] = pp
                    store.save()
                    try:
                        await bot.send_message(
                            buyer_id,
                            "❌ **پرداخت شما رد شد.**\n\nلطفاً رسید صحیح را دوباره بفرست.\n/start → خرید یا تمدید",
                            parse_mode="md",
                        )
                    except Exception:
                        pass
                    await pedit(event, f"❌ پرداخت کاربر `{buyer_id}` رد شد.", buttons=None, parse_mode="md")
                    return await event.answer("رد شد")
                return await event.answer()
            except Exception as e:
                log.exception("pay callback")
                return await event.answer(f"❌ {e}", alert=True)

        if event.sender_id != owner_id:
            return await event.answer("⛔ فقط صاحب سلف", alert=True)

        note = ""

        try:
            kind = p[0]

            # راهنمای تعاملی (دوزبانه، دقیقاً مطابق لاگ SELF2017m)
            if kind == "h":
                import guide
                def _grows(data):
                    return [[Button.inline(a, b.encode()) for a, b in r] for r in data]
                action = p[1] if len(p) > 1 else "lang"
                if action == "lang":
                    text, rows = guide.lang_msg(), _grows(guide.lang_buttons())
                elif action == "home":
                    text, rows = guide.home_msg(), _grows(guide.fa_home_buttons())
                elif action == "c":
                    i = int(p[2]); text = guide.fa_category(i)[0]; rows = _grows(guide.fa_category_buttons(i))
                elif action == "t":
                    i, j = int(p[2]), int(p[3]); text = guide.fa_topic(i, j); rows = _grows(guide.fa_topic_buttons(i))
                elif action == "en":
                    text, rows = guide.en_home_msg(), _grows(guide.en_home_buttons())
                elif action == "ec":
                    i = int(p[2]); text = guide.en_category(i)[0]; rows = _grows(guide.en_category_buttons(i))
                elif action == "et":
                    i, j = int(p[2]), int(p[3]); text = guide.en_topic(i, j); rows = _grows(guide.en_topic_buttons(i))
                else:
                    text, rows = guide.lang_msg(), _grows(guide.lang_buttons())
                # دستورها با فونت مونو نمایش داده شوند تا با لمس، کپی شوند
                gtext, gents = guide.render(text)
                await pedit(event, gtext, buttons=rows, parse_mode=None, formatting_entities=gents)
                return await event.answer()

            # بستن پنل
            if kind == "x":
                try:
                    user = await event.get_sender()
                    name = " ".join(part for part in (getattr(user, "first_name", None), getattr(user, "last_name", None)) if part).strip()
                    name = name or getattr(user, "username", None) or str(event.sender_id)
                except Exception:
                    name = str(event.sender_id)
                if hasattr(event, "query"):
                    message = event.query.msg_id
                    direct = None if isinstance(message, (types.InputBotInlineMessageID, types.InputBotInlineMessageID64)) else getattr(event, "chat_id", None)
                    live.forget(message, direct)
                await pedit(event, closed_text(name, store.get("lang", "fa")), buttons=None, parse_mode=None)
                return await event.answer()

            # راهنمای سلسله‌مراتبی
            if kind == "hm":
                import helpmenu
                import guide
                htext, hrows = helpmenu.view(":".join(p[1:]))
                htext, hents = guide.render(htext)
                await pedit(event, htext, buttons=[[Button.inline(a, b.encode()) for a, b in r] for r in hrows],
                                 parse_mode=None, formatting_entities=hents)
                return await event.answer()

            # نمونه ساعت
            if kind == "s":
                return await event.answer(f"🕒 {hooks.clock_text(p[1])}", alert=True)

            # عملیات روی کاربر
            if kind == "u":
                note = await user_action(p)
                text, rows = user_view(int(p[2]))
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(note)

            # اطلاعات/راهنمای دکمه‌هایی که نیازمند دستور یا تنظیم بیرونی هستند
            if kind == "i":
                message = info_texts.get(p[1] if len(p) > 1 else "", "برای این گزینه از راهنمای دستورات استفاده کن.")
                return await event.answer(message, alert=True)

            # noop
            if kind == "noop":
                return await event.answer()

            # تنظیمات خاص (style / lang)
            if kind == "set":
                key, val = p[1], p[2]
                try:
                    page = int(p[3])
                except (IndexError, ValueError):
                    page = start_page()
                store[key] = val
                if key == "style":
                    # کلاسیک ←→ مدرن: همیشه وارد صفحهٔ اصلی همان پوسته میشود
                    page = -1 if val == "modern" else 1
                try:
                    store.save()
                except Exception:
                    log.exception("panel set save failed: %s", key)
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(L("تنظیم شد", "Done"))

            # تغییر صفحه
            if kind == "p":
                page = int(p[1])
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(L("صفحه تغییر کرد!", "Page changed!"))

            # قیمت ارزها (فیات + دیجیتال) — الگوی مرجع
            if kind == "fx":
                await event.answer(L("در حال دریافت قیمت‌ها…", "Fetching prices…"), alert=True)
                try:
                    import ex3_fiat
                    lines = await ex3_fiat.price_lines(store)
                except Exception as e:
                    log.exception("panel fx failed")
                    lines = [f"❌ {type(e).__name__}: {e}"]
                await pedit(event, L("💱 قیمت ارزها:\n", "💱 Prices:\n") + "\n".join(lines),
                                 parse_mode=None)
                return await event.answer()

            # واکنش (پنل ری‌اکشن) — روشن/خاموش کردن گروهٔ واکنش
            if kind == "rx":
                key = p[1]
                page = int(p[2]) if len(p) > 2 else 15
                if key == "reaction_all":
                    cur = store.get("reaction_all") or ""
                    if cur:
                        store["reaction_all"] = ""
                        store.save()
                        note = L("واکنش همگانی خاموش شد", "Global reaction off")
                    else:
                        store["reaction_all"] = "👍"
                        store.save()
                        note = L("واکنش همگانی روشن شد (👍)", "Global reaction on (👍)")
                    text, rows = page_view(page)
                    await pedit(event, text, buttons=rows, parse_mode=None)
                    return await event.answer(note)
                if key in (g[1] for g in REACT_GROUPS):
                    cur = store.get(key) or ""
                    if cur:
                        store[key] = ""
                        store.save()
                        note = L(f"«{cur}» خاموش شد", f"«{cur}» off")
                    else:
                        store[key] = "👍"
                        store.save()
                        note = L("«👍» روشن شد", "«👍» on")
                    text, rows = page_view(page)
                    await pedit(event, text, buttons=rows, parse_mode=None)
                    return await event.answer(note)
                return await event.answer()

            # قالب‌بندی همگانی (لیست)
            # قالببندی فقط همین چت (جفت «همگانی» در صفحه ۴)
            if kind == "fc":
                style, page = p[1], int(p[2])
                if panel_chat.get() is None:
                    return await event.answer(unknown_chat, alert=True)
                if style not in ("bold", "italic", "strike", "underline", "code", "spoiler", "font_en", "font_fa"):
                    return await event.answer("❌ قالب نامعتبر", alert=True)
                cid = str(panel_chat.get())
                d = store.setdefault("fmt_chats", {})
                lst = d.setdefault(cid, [])
                if style in lst:
                    lst.remove(style)
                else:
                    lst.append(style)
                if not lst:
                    d.pop(cid, None)
                store["fmt_chats"] = d
                store.save()
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                enabled = style in lst
                return await event.answer(confirmation(FORMAT_LABELS[style], enabled, lang=store.get("lang", "fa"), scope="chat"))

            if kind == "fg":
                style, page = p[1], int(p[2])
                if style not in FORMAT_LABELS:
                    return await event.answer("❌ قالب نامعتبر", alert=True)
                lst = store.get("fmt_global", [])
                if style in lst:
                    lst.remove(style)
                else:
                    lst.append(style)
                store["fmt_global"] = lst
                store.save()
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(confirmation(FORMAT_LABELS[style], style in lst, lang=store.get("lang", "fa"), scope="global"))

            # چرخش مقدار عددی تنظیمات صفحهٔ ۷ (تعداد / زمان آرام ...)
            if kind == "pc":
                key, page = p[1], int(p[2])
                steps = CYCLE_VALUES.get(key)
                if not steps:
                    return await event.answer("❌ گزینه نامعتبر", alert=True)
                cur = store.get(key, steps[0])
                nxt = next((v for v in steps if v > cur), steps[0])
                store[key] = nxt
                store.save()
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(f"{CYCLE_LABELS[key]}: {nxt}")

            # تغییر حالت محافظت
            if kind == "pm":
                page = int(p[1])
                store["prot_mode"] = "block" if store.get("prot_mode", "limit") == "limit" else "limit"
                store.save()
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(f"🔁 {L('حالت محافظت','Protection mode')}: {store['prot_mode']}")

            # قفل اختصاصی همین چت (صفحهٔ ۸)
            if kind == "lkc":
                if panel_chat.get() is None:
                    return await event.answer(unknown_chat, alert=True)
                key, page = p[1], int(p[2])
                if key not in dict(LOCK_ITEMS):
                    return await event.answer("❌ قفل نامعتبر", alert=True)
                all_cl = store.get("chat_locks")
                if not isinstance(all_cl, dict):
                    all_cl = {}
                cl = dict(all_cl.get(str(panel_chat.get())) or {})
                cl[key] = not bool(cl.get(key, False))
                all_cl[str(panel_chat.get())] = cl
                store["chat_locks"] = all_cl
                store.save()
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(L("قفل این چت تغییر کرد", "Chat lock changed"))

            # تغییر وضعیت قفل پیوی
            if kind == "lk":
                key, page = p[1], int(p[2])
                if key not in dict(LOCK_ITEMS):
                    return await event.answer("❌ قفل نامعتبر", alert=True)
                locks = store.setdefault("locks", {})
                locks[key] = not bool(locks.get(key, False))
                store.save()
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(L("قفل تغییر کرد", "Lock changed"))

            # تاگل ساده
            # ── پنل مدرن: تاگل با تاریخچه ──
            if kind == "mt":
                key, page = p[1], int(p[2])
                old = _tog_state(key)
                try:
                    await hooks.set_toggle(key, not old)
                except Exception as exc:
                    return await event.answer(f"❌ {exc}", alert=True)
                store.save()
                _hist_push([(key, old)])
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                label = _plain(_label_map().get(key, key))
                return await event.answer(confirmation(label, not old, lang=store.get("lang", "fa")))

            # ── پنل مدرن: قابلیت‌های پیشرفته ──
            if kind == "mx":
                act = p[1]
                page = int(p[-1])
                if act == "fav":
                    favs = [k for k in (store.get("modern_favs") or []) if isinstance(k, str)]
                    key = p[2]
                    if key in favs:
                        favs.remove(key)
                        note = L("از علاقه‌مندی‌ها حذف شد", "Removed from favorites")
                    elif len(favs) >= 6:
                        return await event.answer(L("حداکثر ۶ علاقه‌مندی", "Max 6 favorites"), alert=True)
                    else:
                        favs.append(key)
                        note = L("به خانه اضافه شد ⭐", "Added to Home ⭐")
                    store["modern_favs"] = favs
                    store.save()
                elif act == "favmode":
                    store["modern_favmode"] = not store.get("modern_favmode")
                    store.save()
                    note = L("حالت علاقه‌مندی", "Favorites mode")
                elif act == "bulkq":
                    text, rows = modern_confirm(p[2], page)
                    await pedit(event, text, buttons=rows, parse_mode=None)
                    return await event.answer()
                elif act == "bulk":
                    base_, _s = _decode(page)
                    sec = SEC_BY_PAGE.get(-base_) if base_ else None
                    keys = _toggle_keys(sec[4]) if sec else []
                    done, bad = await _apply([(k, p[2] == "on") for k in keys])
                    note = f"✅ {fa(done)}" + (f" · ❌ {fa(bad)}" if bad else "")
                elif act == "undo":
                    if not _HIST:
                        return await event.answer(L("چیزی برای برگشت نیست", "Nothing to undo"), alert=True)
                    entries = _HIST.pop()
                    for key, old in reversed(entries):
                        try:
                            await hooks.set_toggle(key, old)
                        except Exception:
                            log.debug("undo failed: %s", key, exc_info=True)
                    store.save()
                    note = L(f"↩️ {fa(len(entries))} تغییر برگشت", f"↩️ Reverted {len(entries)}")
                elif act == "pw":
                    slot = p[2]
                    pre = dict(store.get("modern_presets") or {})
                    pre[slot] = {"ts": time.time(), "data": {k: _tog_state(k) for k in _all_toggle_keys()}}
                    store["modern_presets"] = pre
                    store.save()
                    note = L(f"💾 در اسلات {fa(slot)} ذخیره شد", f"💾 Saved to slot {slot}")
                elif act == "ps":
                    slot = (store.get("modern_presets") or {}).get(p[2])
                    if not slot:
                        return await event.answer(L("اسلات خالی است", "Slot is empty"), alert=True)
                    done, bad = await _apply(list(slot.get("data", {}).items()))
                    note = f"📥 {fa(done)}" + (f" · ❌ {fa(bad)}" if bad else "")
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(note)

            if kind == "sc":
                page = int(p[1])
                cid = panel_chat.get()
                if cid is None:
                    return await event.answer(unknown_chat, alert=True)
                was_off = chat_off(store, cid)
                set_chat_off(store, cid, not was_off)
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                msg = confirmation("سلف", was_off, previous=not was_off,
                                   lang=store.get("lang", "fa"), scope="chat")
                return await event.answer(msg)

            if kind == "t":
                key = p[1]
                page = int(p[2])
                if key == "tr_out_on":                      # کلید مشتق‌شده از tr_out
                    new_val = not bool(store.get("tr_out"))
                elif key in getattr(store, "d", {}) and isinstance(store.get(key), bool):
                    new_val = not store[key]
                else:
                    new_val = not store.get(key, False)
                await hooks.set_toggle(key, new_val)
                store.save()
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                label = TOGGLE_LABELS.get(key, key)
                extra = ""
                if key == "sig_on" and new_val and not store.get("sig_text"):
                    extra = "\n⚠️ متن امضا تنظیم نشده: .تنظیم امضا متن"
                label = LBL.get(key, (label, label))[1] if store.get("lang") == "en" else label
                return await event.answer(confirmation(label, new_val, lang=store.get("lang", "fa")) + extra)

            # تاگل فقط چتی که این پنل به آن متصل است؛ کلید همگانی تغییر نمی‌کند.
            if kind == "ct":
                list_key, page = p[1], int(p[2])
                if list_key not in CHAT_LABELS:
                    return await event.answer("❌ گزینه نامعتبر", alert=True)
                if panel_chat.get() is None:
                    return await event.answer(unknown_chat, alert=True)
                new_val = toggle_chat(store, list_key, panel_chat.get())
                if list_key == "about_chats":
                    store["about_on"] = bool(store.get("about_chats"))
                    store.save()
                extra = ""
                if list_key == "sig_chats" and new_val and not store.get("sig_text"):
                    extra = "\n⚠️ متن امضا تنظیم نشده: .تنظیم امضا متن"
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                label = CHAT_LABELS[list_key]
                state = L("فعال", "on") if new_val else L("غیرفعال", "off")
                return await event.answer(f"{label} ({L('این چت', 'this chat')}) {state}{extra}")

            # فهرست پاسخ‌های سریع (همان کار دکمهٔ «پاسخ ها»)
            if kind == "qrlist":
                qr = store.get("qr") or {}
                if not qr:
                    return await event.answer("پاسخ سریعی ثبت نشده.", alert=True)
                lines = [f"• {k} ({v.get('mode')}/{v.get('scope')}) ← {(v.get('rec', {}).get('text') or '[مدیا]')[:30]}"
                         for k, v in list(qr.items())[:40]]
                await pedit(event, "پاسخ‌های سریع:\n\n" + "\n".join(lines),
                            buttons=[[Button.inline("بازگشت", b"p:2")], [Button.inline("• بستن •", b"x")]],
                            parse_mode=None)
                return await event.answer()

            # فونت
            if kind == "f":
                font, page = p[1], int(p[2])
                store["font"] = font
                store.save()
                if store.get("title_on") or store.get("bio_on"):
                    await hooks.apply_profile(force=True)
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(L("فونت تغییر کرد", "Font changed"))

            # واکنش همگانی
            if kind == "r":
                val = "" if p[1] == "off" else p[1]
                store["reaction_all"] = val
                store.save()
                page = int(p[2])
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(L("واکنش تنظیم شد", "Reaction set"))

            # اکشن‌های پاک‌سازی و ...
            if kind == "a":
                action = p[1]
                page = int(p[2])
                if action == "clr_replies":
                    store["replies"] = {}
                elif action == "clr_auto":
                    store["auto_text"] = ""
                elif action == "clr_bl":
                    store["blacklist"] = []
                elif action == "clr_words":
                    store["blockwords"] = []
                elif action == "clr_sched":
                    store["schedules"] = []
                elif action == "clr_rem":
                    store["reminders"] = []
                elif action == "clr_rot":
                    store["rot_names"] = []
                    store["rot_bios"] = []
                elif action == "rot_now":
                    await hooks.rotate_now()
                    note = "چرخش انجام شد"
                store.save()
                text, rows = page_view(page)
                await pedit(event, text, buttons=rows, parse_mode=None)
                return await event.answer(note or L("انجام شد", "Done"))

            await event.answer()

        except MessageNotModifiedError:
            await event.answer(note or "تغییر اعمال شد!")
        except Exception as e:
            log.exception("panel callback error")
            await event.answer(f"❌ {type(e).__name__}: {e}", alert=True)
