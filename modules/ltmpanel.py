# -*- coding: utf-8 -*-
"""پنل هاب NEXUS — زون، وضعیت زنده روی دکمه، کارت قابلیت."""
import asyncio
import json
import re
import sys
import time

from telethon import Button, types

up = sys.modules["modules.userpanel"]
from modules import extras
from modules import edit_guard, panel_gif
from modules.show import get_show_mode, set_show_mode
from modules.clock import (is_active as clock_is_active, FONT_NAMES, get_font, set_font,
                           get_bio_font, set_bio_font, font_sample)

HAS_STYLE = hasattr(types, "KeyboardButtonStyle")
_COLORS = {"g": "bg_success", "b": "bg_primary", "r": "bg_danger"}
_me = {}

BANNER_TEXT = (
    "⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯\n"
    " SelfSazNuLlBot \n"
    "⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯\n\n"
)

PAGES = {
    "p1": ("◈", "عمومی"),
    "p2": ("⟳", "خودکار"),
    "p3": ("♟", "بازی"),
    "p4": ("⛨", "امنیت"),
    "p5": ("⚒", "ابزار"),
    "p6": ("✧", "ظاهر"),
}

# صفحه‌های قدیمی (برای دکمه‌ی بازگشت از لیست‌ها و تنظیمات) به صفحه‌ی جدید
LEGACY_PAGES = {"tl": "p5", "au": "p2", "gm": "p3", "sc": "p4", "ap": "p6"}

# هر قابلیت یک‌جا تعریف شده:
#   page  : صفحه‌ای که داخلش نمایش داده می‌شه
#   label : اسم دکمه
#   short : توضیح کوتاه (داخل صفحه)
#   desc  : توضیح کامل (داخل صفحه‌ی خود قابلیت)
#   kind  : run = اجرای لحظه‌ای | toggle = روشن/خاموش | nav = فقط دکمه‌های مسیر
#   chat  : True یعنی وضعیت مخصوص همین چته
#   nav   : دکمه‌های اضافه: (برچسب، cmd، a، b)
FEATURES = {
    # ── صفحه ۱: عمومی ──
    "ping": {"page": "p1", "label": "پینگ", "kind": "run",
             "short": "سرعت پاسخ تلگرام به حساب تو",
             "desc": "📡 **پینگ**\n\nسرعت پاسخ‌دهی سرورهای تلگرام به حساب تو را نشان می‌دهد. عدد بالا یعنی اینترنت کند است."},
    "info": {"page": "p1", "label": "اطلاعات", "kind": "run",
             "short": "اسم، یوزرنیم، آیدی و شماره‌ی حساب",
             "desc": "👤 **اطلاعات حساب**\n\nاسم، یوزرنیم، آیدی عددی و شماره‌ی حساب سلف‌بات را نشان می‌دهد."},
    "calc": {"page": "p5", "label": "ماشین حساب", "kind": "run",
             "short": "حساب کردن عبارت‌های ریاضی",
             "desc": "🧮 **ماشین حساب**\n\nبا اجرا، ربات از تو عبارت ریاضی می‌خواهد و جواب را در پیوی ربات می‌فرستد.\nپشتیبانی: `+ - * / // % **` و پرانتز."},
    "clock": {"page": "p1", "label": "ساعت نام", "kind": "toggle",
              "short": "ساعت زنده کنار اسم پروفایل",
              "desc": "**ساعت نام**\n\nساعت زنده را کنار نام پروفایلت نمایش می‌دهد."},
    "bio_clock": {"page": "p1", "label": "ساعت بیو", "kind": "toggle",
                  "short": "ساعت زنده داخل بیو",
                  "desc": "**ساعت بیو**\n\nساعت زنده را داخل بیوی پروفایلت می‌نویسد."},
    "show": {"page": "p1", "label": "حالت مخفی", "kind": "toggle",
             "short": "پاسخ دستورها را پنهان و پیام دستور را پاک می‌کند",
             "desc": "👁 **حالت مخفی**\n\nوقتی روشن است، ربات به دستورهای تو جواب نمی‌دهد و پیام دستور را سریع پاک می‌کند تا ادمین‌ها متوجه نشوند."},
    "reset": {"page": "p1", "label": "بازنشانی", "kind": "nav",
              "short": "برگرداندن همه‌ی تنظیمات به حالت اول",
              "desc": "♻️ **بازنشانی تنظیمات**\n\nهمه‌ی تنظیمات و قابلیت‌های روشن این حساب به حالت اولیه برمی‌گردد. قبل از تایید، از تو پرسیده می‌شود.",
              "nav": [("♻️ بازنشانی تنظیمات", "rs", "", "")]},

    # ── صفحه ۲: خودکار ──
    "autoreply": {"page": "p2", "label": "پاسخ خودکار", "kind": "toggle",
                  "short": "جواب خودکار به کلمات کلیدی در پیوی",
                  "desc": "💬 **پاسخ خودکار**\n\nوقتی کسی در پیوی کلمه‌ی کلیدی بفرستد، ربات جواب از پیش تعیین‌شده می‌دهد.\nقوانین با دستور `.پاسخ` ساخته می‌شوند."},
    "secretary": {"page": "p2", "label": "منشی", "kind": "toggle",
                  "short": "جواب خودکار پیوی وقتی آنلاین نیستی",
                  "desc": "🧑‍💼 **منشی**\n\nبه پیوی‌ها با متن منشی جواب می‌دهد؛ برای هر نفر حداکثر هر ۶ ساعت یک‌بار.\nمتن و ساعت کاری با دستور `.منشی` تنظیم می‌شود."},
    "stay_online": {"page": "p2", "label": "آنلاین ماندن", "kind": "toggle",
                    "short": "همیشه آنلاین دیده شدن",
                    "desc": "🟢 **آنلاین ماندن**\n\nهر ۱۲۰ ثانیه یک سیگنال می‌فرستد تا اکانت همیشه آنلاین دیده شود."},
    "react_chat": {"page": "p2", "label": "ری اکشن پیوی", "kind": "toggle",
                   "short": "واکنش خودکار به پیام‌های پیوی",
                   "desc": "😊 **ری اکشن پیوی**\n\nبه پیام‌های پیوی، ایموجی تعیین‌شده را واکنش می‌گذارد.\nایموجی با دستور `.واکنش` تنظیم می‌شود."},
    "react_channels": {"page": "p2", "label": "ری اکشن کانال", "kind": "nav",
                       "short": "واکنش خودکار به پست‌های کانال‌های انتخابی",
                       "desc": "📢 **ری اکشن کانال**\n\nکانال‌هایی که انتخاب کنی، برای هر پست جدید واکنش خودکار می‌گیرند.",
                       "nav": [("📋 انتخاب کانال‌ها", "ls", "x", "0")]},
    "read_all": {"page": "p2", "label": "خواندن همه", "kind": "nav",
                 "short": "علامت‌زدن همه‌ی چت‌ها به‌عنوان خوانده‌شده",
                 "desc": "📖 **خواندن همه**\n\nهمه‌ی چت‌ها را یک‌جا به‌عنوان خوانده‌شده علامت می‌زند.",
                 "nav": [("📖 خواندن همه‌ی چت‌ها", "rd", "", "")]},
    "fake_action": {"page": "p2", "label": "فیک اکشن", "kind": "nav",
                    "short": "نمایش تایپ، ضبط ویس یا بازی ساختگی",
                    "desc": "🎭 **فیک اکشن**\n\nیک وضعیت ساختگی (تایپ، ویس، ویدیو، عکس، بازی) در چت نشان می‌دهد.\nفقط داخل چت کار می‌کند؛ پنل را از همان چت باز کن.",
                    "nav": [("🎭 شروع فیک اکشن", "in", "act", "")]},

    "action_mode": {"page": "p2", "label": "حالت اکشن", "kind": "nav",
                    "short": "فیک اکشن و آنلاین ماندن",
                    "desc": "**حالت اکشن**\n\nفیک اکشن و آنلاین ماندن.",
                    "nav": [("آنلاین ماندن", "desc", "stay_online", "p2"),
                            ("فیک اکشن", "desc", "fake_action", "p2")]},

    # ── صفحه ۳: بازی ──
    "meow": {"page": "p3", "label": "میو", "kind": "toggle", "chat": True,
             "short": "ارسال خودکار کلمات میویی",
             "desc": "🐱 **میو خودکار**\n\nکلمات میویی را در این چت می‌فرستد و زمان کولداون را از پاسخ ربات تشخیص می‌دهد.\nبرای چند چت، از «📋 چت‌ها» استفاده کن.",
             "nav": [("📋 چت‌ها", "ls", "m", "0")]},
    "fish": {"page": "p3", "label": "ماهی", "kind": "toggle", "chat": True,
             "short": "ماهی‌گیری خودکار طبق تنظیم غذا/فروش/یخچال",
             "desc": "🐟 **ماهی‌گیری خودکار**\n\nدر این چت ماهی‌گیری می‌کند و طبق تنظیم (غذا، فروش یا یخچال) دکمه‌های ربات را می‌زند.\nبرای چند چت، از «📋 چت‌ها» استفاده کن.",
             "nav": [("📋 چت‌ها", "ls", "f", "0"), ("⚙️ تنظیمات ماهی", "ps", "fish", "")]},
    "fridge": {"page": "p3", "label": "یخچال", "kind": "nav",
               "short": "پختن ماهی خام و فروش یا غذادادن",
               "desc": "🧊 **یخچال خودکار**\n\nماهی‌های خام را می‌پزد و بعد می‌فروشد یا به پیشی می‌دهد. اگر یخچال خالی شود، خودش می‌خوابد.\nچت‌های فعال را از دکمه‌ی زیر انتخاب کن.",
               "nav": [("📋 چت‌ها", "ls", "r", "0"), ("⚙️ تنظیمات یخچال", "ps", "fridge", "")]},
    "catch": {"page": "p3", "label": "نجات گربه", "kind": "toggle", "chat": True,
              "short": "نجات خودکار گربه‌ی خیابونی",
              "desc": "🐈 **نجات خودکار گربه**\n\nبه محض ظاهر شدن گربه‌ی خیابونی در این چت، دکمه‌ی نجات را می‌زند.\nتاخیر و تعداد کلیک با `/autocatch` تنظیم می‌شود.",
              "nav": [("📋 چت‌ها", "ls", "c", "0")]},
    "autobat": {"page": "p3", "label": "شکار خفاش", "kind": "toggle", "chat": True,
                "short": "تشخیص کد خفاش و ارسال ایموجی درست",
                "desc": "🦇 **شکار خودکار خفاش**\n\nپیام خفاش را در همین چت تشخیص می‌دهد و ایموجی متناظر را با تأخیر انتخاب‌شده می‌فرستد.\nتنظیم تأخیر: `/autobat delay 2`\nراهنمای کامل: `/autobat`.",
                "nav": [("📋 چت‌ها", "ls", "b", "0")]},



    # ── صفحه ۵: ابزارها ──
    "weather": {"page": "p5", "label": "آب‌وهوا", "kind": "run",
                "short": "وضعیت آب‌وهوای شهر",
                "desc": "🌤 **آب‌وهوا**\n\nبا اجرا، نام شهر را با دستور بفرست.\nمثال: `.هوا تهران`"},
    "stats": {"page": "p5", "label": "لیست ها", "kind": "run",
              "short": "خلاصه وضعیت قابلیت‌های روشن",
              "desc": "📋 **لیست ها**\n\nلیست قابلیت‌های فعال و خلاصه وضعیت حساب را نشان می‌دهد."},
    "story": {"page": "p5", "label": "دانلود استوری", "kind": "run",
              "short": "دانلود استوری از لینک",
              "desc": "📲 **دانلود استوری**\n\nلینک استوری را با دستور `.استوری` بفرست یا روی پیام حاوی لینک ریپلای کن."},
    "autodelete": {"page": "p2", "label": "حذف خودکار", "kind": "toggle",
                   "short": "پاک شدن خودکار پیام‌های خودت",
                   "desc": "🗑 **حذف خودکار**\n\nپیام‌های خودت بعد از زمان تنظیم‌شده پاک می‌شوند.\nتنظیم: `.حذف‌خودکار`"},

    # ── صفحه ۴: امنیت ──
    "anti_delete": {"page": "p4", "label": "ضد حذف", "kind": "toggle",
                    "short": "پیام حذف‌شده‌ی پیوی را در Saved نگه می‌دارد",
                    "desc": "🗑 **ضد حذف**\n\nاگر کسی در پیوی پیامی را حذف کند، نسخه‌ی آن در Saved Messages ذخیره می‌شود."},
    "anti_edit": {"page": "p4", "label": "ضد ویرایش", "kind": "toggle",
                  "short": "متن قبل از ویرایش پیام را نگه می‌دارد",
                  "desc": "✏️ **ضد ویرایش**\n\nمتن قبلی پیام‌های ویرایش‌شده‌ی طرف مقابل را ذخیره می‌کند."},
    "pm_lock": {"page": "p4", "label": "قفل پیوی", "kind": "toggle",
                "short": "پیام ناشناس‌ها را برای خودت حذف می‌کند",
                "desc": "🔒 **قفل پیوی**\n\nپیام افرادی که مخاطب تو نیستند، برای خودت حذف می‌شود.\nدوست‌ها معاف‌اند (`.دوست`)."},
    "word_filter": {"page": "p4", "label": "فیلتر کلمات", "kind": "toggle",
                    "short": "حذف پیام‌های پیوی حاوی کلمات سیاه",
                    "desc": "🚫 **فیلتر کلمات**\n\nپیام‌های پیوی که شامل کلمات سیاه باشند برای خودت حذف می‌شوند.\nمدیریت: `.فیلتر افزودن کلمه` / `.فیلتر حذف` / `.فیلتر لیست`"},
    "force_join": {"page": "p4", "label": "عضویت اجباری", "kind": "toggle",
                   "short": "قبل از پاسخ در پیوی، جوین کانال‌ها چک می‌شود",
                   "desc": "📣 **عضویت اجباری**\n\nاگر طرف مقابل عضو کانال‌های اجباری نباشد، به‌جای منشی پیام جوین می‌گیرد.\nمدیریت: `.عضویت افزودن @channel` / `.عضویت لیست`\nمتن: `.عضویت متن ...`"},
    "anti_login": {"page": "p4", "label": "آنتی‌لاگین", "kind": "toggle",
                   "short": "کد ورود را به Saved می‌فرستد و نشست‌های جدید را قطع می‌کند",
                   "desc": "🔐 **آنتی‌لاگین**\n\nپیام کد ورود تلگرام (از 777000) را به Saved فوروارد می‌کند و نشست‌های دیگر را قطع می‌کند.\n\n⚠️ فقط در صورت نیاز روشن کن."},
    "first_comment": {"page": "p2", "label": "کامنت اول", "kind": "toggle",
                      "short": "کامنت خودکار زیر پست کانال‌های انتخابی",
                      "desc": "💬 **کامنت اول**\n\nزیر پست‌های جدید کانال‌های انتخابی، متن تنظیم‌شده را کامنت می‌کند.\nافزودن کانال: داخل کانال `.کامنتاول افزودن`\nمتن: `.کامنتاول متن 🔥`"},
    "textmode": {"page": "p6", "label": "حالت متن", "kind": "nav",
                 "short": "بولد/ایتالیک/اسپویلر روی پیام‌های خروجی",
                 "desc": "✍️ **حالت متن**\n\nپیام‌های خروجی را با استایل انتخابی فرمت می‌کند.\nدکمه‌های زیر یا دستور `.حالت بولد` و ...",
                 "nav": [("بولد", "tm", "بولد", ""), ("ایتالیک", "tm", "ایتالیک", ""), ("اسپویلر", "tm", "اسپویلر", ""), ("مونو", "tm", "مونو", ""), ("کد", "tm", "کد", ""), ("خاموش", "tm", "off", "")]},
    "tabchi": {"page": "p2", "label": "تبچی", "kind": "nav",
               "short": "ارسال همگانی بنر به گروه‌های انتخابی",
               "desc": "📣 **تبچی ساده**\n\n`.تبچی افزودن` داخل گروه · `.تبچی لیست`\n`.تبچی تاخیر 10` · `.تبچی ارسال متن بنر`\n`.تبچی توقف` · `.تبچی وضعیت`"},

    # ── مرحله ۲: امنیت اجتماعی + ظاهر ──
    "enemy": {"page": "p4", "label": "دشمن", "kind": "run",
              "short": "لیست دشمن و پاسخ خودکار",
              "desc": "🚫 **دشمن**\n\nافراد دشمن پاسخ خودکار می‌گیرند.\n`.دشمن افزودن` (ریپلای/آیدی)\n`.دشمن حذف` · `.دشمن لیست`\n`.دشمن متن ...`"},
    "friend": {"page": "p4", "label": "دوست", "kind": "run",
               "short": "معاف از قفل پیوی و عضویت اجباری",
               "desc": "💚 **دوست**\n\nدوستان از قفل پیوی و عضویت اجباری معاف‌اند.\n`.دوست افزودن` (ریپلای/آیدی)\n`.دوست حذف` · `.دوست لیست`"},
    "mute": {"page": "p4", "label": "سکوت", "kind": "run",
             "short": "نادیده گرفتن پیام کاربر",
             "desc": "🔇 **سکوت**\n\nپیام‌های کاربر ساکت برای تو حذف/نادیده می‌شود.\n`.سکوت افزودن` · `.سکوت حذف` · `.سکوت لیست`"},
    "watch": {"page": "p4", "label": "رصد", "kind": "run",
              "short": "رصد آنلاین/تایپ کاربر",
              "desc": "📡 **رصد کاربر**\n\nوضعیت آنلاین، آفلاین و تایپ را به Saved می‌فرستد.\n`.رصد افزودن` (ریپلای/آیدی)\n`.رصد حذف` · `.رصد لیست`"},
    "fun_edit": {"page": "p6", "label": "سرگرمی ویرایشی", "kind": "run",
                 "short": "انیمیشن متن با ویرایش پیام",
                 "desc": "✨ **سرگرمی ویرایشی**\n\n`.انیمیشن قلب` · `.انیمیشن رقص` · `.انیمیشن موج` · `.انیمیشن بار`\nیا کوتاه: `.قلب` · `.رقص`"},
    "feed_cat": {"page": "p3", "label": "پیشی (غذا)", "kind": "nav",
                 "short": "ماهی‌گیری با غذادادن به پیشی",
                 "desc": "🐱 **پیشی / غذادادن**\n\nاز مسیر ماهی‌گیری با اکشن «غذا» استفاده کن.\nداخل چت بازی: پنل → ماهی → تنظیمات، یا دستور `/autofish feed`.",
                 "nav": [("⚙️ تنظیمات ماهی", "ps", "fish", ""), ("📋 چت‌ها", "ls", "f", "0")]},


    # ── مرحله ۳: جوین، ابزار، اخبار ──
    "joinqueue": {"page": "p2", "label": "جوین خودکار", "kind": "run",
                  "short": "جوین لینک و صف با فاصله زمانی",
                  "desc": "🔗 **جوین خودکار**\n\n`.جوین لینک` — جوین فوری\n`.جوین صف لینک1 لینک2`\n`.جوین شروع` · `.جوین توقف` · `.جوین لیست`\n`.جوین تاخیر 20` · `.جوین اتولینک روشن`"},
    "rates": {"page": "p5", "label": "ارز و طلا", "kind": "run",
              "short": "نرخ ارز و طلای جهانی",
              "desc": "💱 **ارز و طلا**\n\nدستور: `.ارز` · `.طلا` · `.قیمت`"},
    "crypto": {"page": "p5", "label": "کریپتو", "kind": "run",
               "short": "قیمت BTC / ETH / TON و ...",
               "desc": "🪙 **کریپتو**\n\nدستور: `.کریپتو`\nنمایش قیمت و تغییر ۲۴ساعته از CoinGecko."},
    "translate": {"page": "p5", "label": "ترجمه", "kind": "run",
                  "short": "ترجمه متن",
                  "desc": "🌐 **ترجمه**\n\n`.ترجمه متن` یا ریپلای + `.ترجمه`\nمثال: `.ترجمه en سلام`"},

    "wallet": {"page": "p5", "label": "ولت", "kind": "run",
               "short": "موجودی TON/TRX/ETH/BTC",
               "desc": "💼 **ولت** (بدون نقطه)\n\n`ولت TON آدرس` · `ولت TRX آدرس`\n`ولت ETH آدرس` · `ولت BTC آدرس`\n`ولت ذخیره نام آدرس` · `ولت لیست`\n\nراهنما: `راهنماولت`"},
    "gifts": {"page": "p5", "label": "گیفت تلگرام", "kind": "run",
              "short": "لیست گیفت‌های حساب",
              "desc": "🎁 **گیفت** (بدون نقطه)\n\n`گیفت` — لیست گیفت‌های ذخیره‌شده"},
    "digikala": {"page": "p5", "label": "دیجی‌کالا", "kind": "run",
                 "short": "استعلام قیمت کالا",
                 "desc": "🛒 **دیجی‌کالا** (بدون نقطه)\n\n`دیجی 12345678` یا لینک محصول"},

    "news": {"page": "p5", "label": "اخبار", "kind": "run",
             "short": "اخبار تکنولوژی و کریپتو",
             "desc": "📰 **اخبار**\n\n`.اخبار` · `.اخبار کریپتو` · `.اخبار تکنولوژی`"},

    "welcome": {"page": "p4", "label": "خوش‌آمدگویی", "kind": "nav",
                "short": "خوش‌آمد به عضو جدید گروه‌های انتخابی",
                "desc": "👋 **خوش‌آمدگویی**\n\nبرای گروه‌های انتخابی، به هر عضو جدید پیام خوش‌آمد می‌دهد.\nمتن با دستور `.خوشامد` تنظیم می‌شود.",
                "nav": [("📋 انتخاب گروه‌ها", "ls", "w", "0")]},
}

# قابلیت‌هایی که برای هر چت جدا هستن (روشن/خاموش فقط همین چت)
# فقط برای نمایش هشدار «از داخل چت باز کن»

def _btn(text, data, color=None):
    b = Button.inline(text, data)
    if color and HAS_STYLE:
        try:
            b.style = types.KeyboardButtonStyle(**{_COLORS[color]: True})
        except Exception:
            pass
    return b


def _is_on(uid: int, ctx: int, feat: str) -> bool:
    if feat in extras.FLAG_INFO:
        return extras.flag_on(uid, feat)
    if feat == "show":
        return not get_show_mode(uid)  # حالت مخفی وقتی روشنه که نمایش خاموش باشه
    if feat == "clock":
        return clock_is_active(uid)
    if feat == "meow":
        from modules.automeow import get_chat_meow_mode
        return get_chat_meow_mode(uid, str(ctx))[0] in ("instant", "schedule")
    if feat == "fish":
        from modules.autofish import get_chat_fish_mode
        return bool(get_chat_fish_mode(uid, str(ctx)).get("active"))
    if feat == "catch":
        from modules.autocatch import get_catch_cfg
        return bool(get_catch_cfg(uid).get(str(ctx), {}).get("status"))
    if feat == "autobat":
        from modules.autobat import get_bat_cfg
        return bool(get_bat_cfg(uid).get(str(ctx), {}).get("status"))
    if feat == "autodelete":
        from modules.autodelete import get as ad_get
        return bool(ad_get(uid).get("enabled"))
    return False

def _zone_on_count(uid, ctx, key) -> tuple:
    ids = [fid for fid, f in FEATURES.items() if f["page"] == key and f.get("kind") == "toggle"]
    on = sum(1 for fid in ids if _is_on(uid, ctx, fid))
    return on, len(ids)


def _feat_mark(uid, ctx, fid, f) -> str:
    kind = f.get("kind")
    if kind == "toggle":
        return "● " if _is_on(uid, ctx, fid) else "○ "
    if kind == "run":
        return "▸ "
    return "› "


def _frame(title: str, body: str) -> str:
    return (
        f"{BANNER_TEXT}"
        f"**{title}**\n"
        f"┄┄┄┄┄┄┄┄┄┄┄┄┄┄\n"
        f"{body}"
    )


def build_main(owner, uid, ctx=0):
    kb = [
        [_btn("حساب کاربری", up._cb(owner, "acc", "", "", ctx), "b"),
         _btn("مدیریت سلف", up._cb(owner, "sm", "", "", ctx), "b")],
        [_btn("بستن پنل", up._cb(owner, "cl", "", "", ctx), "r")],
    ]
    text = BANNER_TEXT + "یکی را انتخاب کن."
    return text, kb


SELF_ITEMS_PER_PAGE = 8

# صفحه ۱ چیدمان اختصاصی؛ بقیه قابلیت‌ها از صفحه ۲ به بعد
SELF_PAGE1_EXTRA = []  # رزرو
# آیتم‌هایی که در صفحه ۲ چیدمان اختصاصی دارند (از لیست خودکار حذف می‌شوند)
SELF_PAGE2_IDS = {
    "stay_online", "fake_action", "action_mode",
    "joinqueue", "autodelete",
    "react_chat", "react_channels",
    "tabchi", "first_comment",
}

SELF_MENU_ORDER = [
    "read_all", "welcome",
    "word_filter", "anti_login", "friend", "watch",
    "calc", "weather", "rates", "crypto",
    "wallet", "gifts", "digikala", "translate",
    "news", "stats", "story", "textmode", "fun_edit",
]


def _expire_text(owner) -> str:
    try:
        with open("bot_data.json", encoding="utf-8") as f:
            data = json.load(f)
        exp = data.get("users", {}).get(str(owner), {}).get("subscription_expire", 0)
        if exp == -1:
            return "انقضا: دائمی"
        import time as _t
        if exp and exp > _t.time():
            rem = exp - _t.time()
            return f"انقضا: {int(rem // 86400)} روز و {int((rem % 86400) // 3600)} ساعت"
        return "انقضا: منقضی"
    except Exception:
        return "انقضا: نامشخص"


def _self_total_pages() -> int:
    return 5


def build_self_settings_menu(owner, uid, ctx=0):
    """زیرمنوی تنظیمات سلف: بازنشانی و پینگ."""
    kb = [
        [_btn("پینگ", up._cb(owner, "desc", "ping", "p1", ctx), "b"),
         _btn("لیست ها", up._cb(owner, "desc", "stats", "p5", ctx), "b")],
        [_btn("بازنشانی کامل", up._cb(owner, "desc", "reset", "p1", ctx), "r")],
        [_btn("بازگشت", up._cb(owner, "sm", "", "", ctx), "b")],
    ]
    text = _frame("سیستم", "پینگ، لیست ها، یا بازنشانی همه تنظیمات.")
    return text, kb


def build_self_manager_menu(owner, uid, ctx=0, page: int = 1):
    """هاب مدیریت سلف. صفحه ۱ و ۲ چیدمان اختصاصی؛ بقیه از SELF_MENU_ORDER."""
    try:
        page = int(page)
    except Exception:
        page = 1
    total = _self_total_pages()
    if page < 1:
        page = 1
    if page > total:
        page = total

    if page == 1:
        kb = [
            [_btn("ساعت نام", up._cb(owner, "desc", "clock", "p1", ctx), "b"),
             _btn("ساعت بیو", up._cb(owner, "desc", "bio_clock", "p1", ctx), "b")],
            [_btn("تنظیمات سلف", up._cb(owner, "ss", "", "", ctx), "b")],
            [_btn("پاسخ خودکار", up._cb(owner, "desc", "autoreply", "p2", ctx), "b"),
             _btn("حالت مخفی", up._cb(owner, "desc", "show", "p1", ctx), "b")],
            [_btn(_expire_text(owner), up._cb(owner, "noop", "", "", ctx), "g")],
            [_btn("منشی", up._cb(owner, "desc", "secretary", "p2", ctx), "b"),
             _btn("اطلاعات", up._cb(owner, "desc", "info", "p1", ctx), "b")],
        ]
        if total > 1:
            kb.append([
                _btn("قبلی", up._cb(owner, "sp", str(total), "", ctx), "b"),
                _btn(f"1/{total}", up._cb(owner, "noop", "", "", ctx), "b"),
                _btn("بعدی", up._cb(owner, "sp", "2", "", ctx), "b"),
            ])
        kb.append([_btn("منوی اصلی", up._cb(owner, "mn", "", "", ctx), "r")])
        text = BANNER_TEXT + "**مدیریت سلف**\nیکی را انتخاب کن:"
        return text, kb

    if page == 2:
        # ردیف ۱: دکمه بزرگ اکشن
        # ردیف ۲: جوین خودکار | حذف خودکار
        # ردیف ۳: دکمه بزرگ ری‌اکشن
        # ردیف ۴: تبچی | کامنت اول
        so_on = _is_on(uid, ctx, "stay_online")
        ad_on = _is_on(uid, ctx, "autodelete")
        rc_on = _is_on(uid, ctx, "react_chat")
        rch_on = _is_on(uid, ctx, "react_channels")
        kb = [
            [_btn("اکشن", up._cb(owner, "ax", "", "", ctx), "b")],
            [
                _btn("جوین خودکار", up._cb(owner, "desc", "joinqueue", "p2", ctx), "b"),
                _btn(("● " if ad_on else "") + "حذف خودکار",
                     up._cb(owner, "desc", "autodelete", "p2", ctx), "g" if ad_on else "b"),
            ],
            [_btn("ری‌اکشن", up._cb(owner, "rx", "", "", ctx), "b")],
            [
                _btn("تبچی", up._cb(owner, "desc", "tabchi", "p2", ctx), "b"),
                _btn(("● " if _is_on(uid, ctx, "first_comment") else "") + "کامنت اول",
                     up._cb(owner, "desc", "first_comment", "p2", ctx),
                     "g" if _is_on(uid, ctx, "first_comment") else "b"),
            ],
        ]
        prev_p = 1
        next_p = 3 if total >= 3 else 1
        kb.append([
            _btn("قبلی", up._cb(owner, "sp", str(prev_p), "", ctx), "b"),
            _btn(f"2/{total}", up._cb(owner, "noop", "", "", ctx), "b"),
            _btn("بعدی", up._cb(owner, "sp", str(next_p), "", ctx), "b"),
        ])
        kb.append([_btn("بازگشت", up._cb(owner, "mn", "", "", ctx), "r")])
        text = BANNER_TEXT + f"**مدیریت سلف**\nصفحه 2 از {total}"
        return text, kb

    if page == 3:
        def _tog(fid, title):
            on = _is_on(uid, ctx, fid)
            return _btn(("● " if on else "") + title,
                        up._cb(owner, "desc", fid, "p4", ctx), "g" if on else "b")

        kb = [
            [_tog("anti_delete", "ضد حذف"), _tog("anti_edit", "ضد ویرایش")],
            [_btn("بازی میو", up._cb(owner, "mg", "", "", ctx), "b")],
            [_tog("pm_lock", "قفل پیوی"), _tog("force_join", "عضویت اجباری")],
            [_btn("انمی", up._cb(owner, "en", "", "", ctx), "b")],
        ]
        prev_p = 2
        next_p = 4 if total >= 4 else 1
        kb.append([
            _btn("قبلی", up._cb(owner, "sp", str(prev_p), "", ctx), "b"),
            _btn(f"3/{total}", up._cb(owner, "noop", "", "", ctx), "b"),
            _btn("بعدی", up._cb(owner, "sp", str(next_p), "", ctx), "b"),
        ])
        kb.append([_btn("بازگشت", up._cb(owner, "mn", "", "", ctx), "r")])
        text = BANNER_TEXT + f"**مدیریت سلف**\nصفحه 3 از {total}"
        return text, kb

    if page == 4:
        def _tog(fid, title):
            on = _is_on(uid, ctx, fid)
            return _btn(("● " if on else "") + title,
                        up._cb(owner, "desc", fid, "p4", ctx), "g" if on else "b")

        kb = [
            [_tog("word_filter", "فیلتر کلمات"), _tog("anti_login", "آنتی‌لاگین")],
            [
                _btn("دوست", up._cb(owner, "desc", "friend", "p4", ctx), "b"),
                _btn("رصد", up._cb(owner, "desc", "watch", "p4", ctx), "b"),
            ],
            [
                _btn("خواندن همه", up._cb(owner, "desc", "read_all", "p2", ctx), "b"),
                _btn("خوش‌آمدگویی", up._cb(owner, "desc", "welcome", "p4", ctx), "b"),
            ],
            [_btn("ابزار", up._cb(owner, "tl", "", "", ctx), "b")],
        ]
        kb.append([
            _btn("قبلی", up._cb(owner, "sp", "3", "", ctx), "b"),
            _btn(f"4/{total}", up._cb(owner, "noop", "", "", ctx), "b"),
            _btn("بعدی", up._cb(owner, "sp", "5", "", ctx), "b"),
        ])
        kb.append([_btn("بازگشت", up._cb(owner, "mn", "", "", ctx), "r")])
        text = BANNER_TEXT + f"**مدیریت سلف**\nصفحه 4 از {total}"
        return text, kb

    kb = [
        [
            _btn("ارز و طلا", up._cb(owner, "desc", "rates", "p5", ctx), "b"),
            _btn("کریپتو", up._cb(owner, "desc", "crypto", "p5", ctx), "b"),
        ],
        [_btn("فروشگاه", up._cb(owner, "mk", "", "", ctx), "b")],
        [
            _btn("حالت متن", up._cb(owner, "desc", "textmode", "p6", ctx), "b"),
            _btn("سرگرمی ویرایشی", up._cb(owner, "desc", "fun_edit", "p6", ctx), "b"),
        ],
    ]
    kb.append([
        _btn("قبلی", up._cb(owner, "sp", "4", "", ctx), "b"),
        _btn(f"5/{total}", up._cb(owner, "noop", "", "", ctx), "b"),
        _btn("بعدی", up._cb(owner, "sp", "1", "", ctx), "b"),
    ])
    kb.append([_btn("بازگشت", up._cb(owner, "mn", "", "", ctx), "r")])
    text = BANNER_TEXT + f"**مدیریت سلف**\nصفحه 5 از {total}"
    return text, kb


def build_action_submenu(owner, uid, ctx=0):
    """زیرمنوی اکشن: آنلاین ماندن | فیک اکشن + بازگشت."""
    so_on = _is_on(uid, ctx, "stay_online")
    kb = [
        [
            _btn(("● " if so_on else "") + "آنلاین ماندن",
                 up._cb(owner, "desc", "stay_online", "p2", ctx), "g" if so_on else "b"),
            _btn("فیک اکشن", up._cb(owner, "desc", "fake_action", "p2", ctx), "b"),
        ],
        [_btn("🔙 بازگشت", up._cb(owner, "sp", "2", "", ctx), "r")],
    ]
    text = BANNER_TEXT + (
        "⚡ **اکشن**\n\n"
        "• **آنلاین ماندن:** اکانت همیشه آنلاین دیده می‌شود.\n"
        "• **فیک اکشن:** وضعیت ساختگی (تایپ/ویس/...) در چت."
    )
    return text, kb


def build_react_submenu(owner, uid, ctx=0):
    """زیرمنوی ری‌اکشن: کانال | پیوی + بازگشت."""
    rc_on = _is_on(uid, ctx, "react_chat")
    rch_on = _is_on(uid, ctx, "react_channels")
    kb = [
        [
            _btn(("● " if rch_on else "") + "ری‌اکشن کانال",
                 up._cb(owner, "desc", "react_channels", "p2", ctx), "g" if rch_on else "b"),
            _btn(("● " if rc_on else "") + "ری‌اکشن پیوی",
                 up._cb(owner, "desc", "react_chat", "p2", ctx), "g" if rc_on else "b"),
        ],
        [_btn("🔙 بازگشت", up._cb(owner, "sp", "2", "", ctx), "r")],
    ]
    text = BANNER_TEXT + (
        "😊 **ری‌اکشن**\n\n"
        "• **ری‌اکشن کانال:** واکنش خودکار در کانال‌های انتخابی.\n"
        "• **ری‌اکشن پیوی:** واکنش خودکار به پیام‌های پیوی."
    )
    return text, kb


def build_meow_game_submenu(owner, uid, ctx=0):
    """بازی‌های میویی داخل یک دکمه."""
    items = (
        ("feed_cat", "پیشی"),
        ("meow", "میو"),
        ("fish", "ماهی"),
        ("catch", "نجات گربه"),
        ("fridge", "یخچال"),
        ("autobat", "شکار خفاش"),
    )
    kb, row = [], []
    for fid, title in items:
        f = FEATURES.get(fid, {})
        on = f.get("kind") == "toggle" and _is_on(uid, ctx, fid)
        row.append(_btn(("● " if on else "") + title,
                         up._cb(owner, "desc", fid, "p3", ctx), "g" if on else "b"))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([_btn("🔙 بازگشت", up._cb(owner, "sp", "3", "", ctx), "r")])
    text = BANNER_TEXT + (
        "**بازی میو**\n\n"
        "پیشی، میو، ماهی، نجات گربه، یخچال و شکار خفاش."
    )
    return text, kb


def build_enemy_submenu(owner, uid, ctx=0):
    kb = [
        [
            _btn("سکوت", up._cb(owner, "desc", "mute", "p4", ctx), "b"),
            _btn("دشمن", up._cb(owner, "desc", "enemy", "p4", ctx), "b"),
        ],
        [_btn("🔙 بازگشت", up._cb(owner, "sp", "3", "", ctx), "r")],
    ]
    text = BANNER_TEXT + "**انمی**\n\nسکوت و دشمن."
    return text, kb


def build_tools_submenu(owner, uid, ctx=0):
    kb = [
        [
            _btn("ماشین حساب", up._cb(owner, "desc", "calc", "p5", ctx), "b"),
            _btn("آب‌وهوا", up._cb(owner, "desc", "weather", "p5", ctx), "b"),
        ],
        [
            _btn("ترجمه", up._cb(owner, "desc", "translate", "p5", ctx), "b"),
            _btn("اخبار", up._cb(owner, "desc", "news", "p5", ctx), "b"),
        ],
        [
            _btn("دانلود استوری", up._cb(owner, "desc", "story", "p5", ctx), "b"),
            _btn("لیست ها", up._cb(owner, "desc", "stats", "p5", ctx), "b"),
        ],
        [_btn("🔙 بازگشت", up._cb(owner, "sp", "4", "", ctx), "r")],
    ]
    text = BANNER_TEXT + "**ابزار**\n\nماشین حساب، آب‌وهوا، ترجمه، اخبار، استوری و لیست‌ها."
    return text, kb


def build_shop_submenu(owner, uid, ctx=0):
    kb = [
        [
            _btn("ولت", up._cb(owner, "desc", "wallet", "p5", ctx), "b"),
            _btn("گیفت تلگرام", up._cb(owner, "desc", "gifts", "p5", ctx), "b"),
        ],
        [_btn("دیجی‌کالا", up._cb(owner, "desc", "digikala", "p5", ctx), "b")],
        [_btn("🔙 بازگشت", up._cb(owner, "sp", "5", "", ctx), "r")],
    ]
    text = BANNER_TEXT + "**فروشگاه**\n\nولت، گیفت و دیجی‌کالا."
    return text, kb


def build_page(owner, uid, ctx, key):
    if key == "acc":
        return build_account_page(owner, uid, ctx)
    if key == "sm":
        return build_self_manager_menu(owner, uid, ctx)
    key = LEGACY_PAGES.get(key, key)
    if key not in PAGES:
        key = "p1"

    icon, name = PAGES[key]
    feats = [fid for fid, f in FEATURES.items() if f["page"] == key]
    on, n = _zone_on_count(uid, ctx, key)

    lines = []
    for fid in feats:
        f = FEATURES[fid]
        mark = _feat_mark(uid, ctx, fid, f).strip()
        lines.append(f"{mark}  **{f['label']}**  ·  {f['short']}")
    head = f"{icon} {name}"
    if n:
        head += f"   {on} روشن از {n}"
    text = _frame(head, "\n".join(lines) if lines else "این زون خالی است.")

    kb, row = [], []
    for fid in feats:
        f = FEATURES[fid]
        label = (_feat_mark(uid, ctx, fid, f) + f["label"])[:28]
        color = "g" if (f.get("kind") == "toggle" and _is_on(uid, ctx, fid)) else "b"
        row.append(_btn(label, up._cb(owner, "desc", fid, key, ctx), color))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)

    tabs = []
    for k, (ic, _) in PAGES.items():
        tabs.append(_btn(ic if k != key else f"[{ic}]", up._cb(owner, "cg", k, "", ctx), "g" if k == key else "b"))
    kb.append(tabs)
    kb.append([
        _btn("هاب", up._cb(owner, "sm", "", "", ctx), "b"),
        _btn("بستن", up._cb(owner, "cl", "", "", ctx), "r"),
    ])
    return text, kb


def build_feature_page(owner, uid, ctx, feat_id, page):
    f = FEATURES.get(feat_id)
    if f is None:
        return _frame("خطا", "قابلیت پیدا نشد."), [[_btn("هاب", up._cb(owner, "sm", "", "", ctx), "r")]]

    back_page = f["page"]
    kb = []
    extra = ""

    # چیدمان اختصاصی «حالت اکشن»: ردیف۱ آنلاین+فیک | ردیف۲ راهنما | ردیف۳ بازگشت
    if feat_id == "action_mode":
        so_on = _is_on(uid, ctx, "stay_online")
        kb.append([
            _btn(("● " if so_on else "") + "آنلاین ماندن",
                 up._cb(owner, "desc", "stay_online", "p2", ctx), "g" if so_on else "b"),
            _btn("فیک اکشن", up._cb(owner, "desc", "fake_action", "p2", ctx), "b"),
        ])
        kb.append([_btn("📖 راهنما", up._cb(owner, "hp", "action_mode", "", ctx), "b")])
        kb.append([_btn("🔙 بازگشت", up._cb(owner, "sp", "2", "", ctx), "r")])
        return BANNER_TEXT + f["desc"] + extra, kb

    if f["kind"] == "toggle":
        on = _is_on(uid, ctx, feat_id)
        # متن و رنگ دکمه وضعیت فعلی را نشان می‌دهد: سبز = روشن، قرمز = خاموش
        row = [_btn("روشن" if on else "خاموش",
                    up._cb(owner, "tog", feat_id, back_page, ctx), "g" if on else "r")]
        if feat_id in _CLOCK_HELP:
            target = "bio" if feat_id == "bio_clock" else ""
            cur = get_bio_font(uid) if target else get_font(uid)
            row.append(_btn(f"فونت {font_sample(cur)}", up._cb(owner, "cf", target, "", ctx), "b"))
        kb.append(row)
        if f.get("chat") and not ctx:
            extra += "\n\nاین قابلیت برای هر چت جداست. پنل را از داخل همان چت باز کن."

    if feat_id in _CLOCK_HELP or feat_id in _HELP:
        kb.append([_btn("📖 راهنما", up._cb(owner, "hp", feat_id, "", ctx), "b")])

    for label, cmd, a, b in f.get("nav", []):
        kb.append([_btn(label, up._cb(owner, cmd, a, b, ctx), "b")])

    # بازگشت منطقی به زیرمنو یا صفحه ۲
    if feat_id in ("stay_online", "fake_action", "action_mode"):
        back = up._cb(owner, "ax", "", "", ctx)
    elif feat_id in ("react_chat", "react_channels"):
        back = up._cb(owner, "rx", "", "", ctx)
    elif feat_id in ("joinqueue", "autodelete", "tabchi", "first_comment"):
        back = up._cb(owner, "sp", "2", "", ctx)
    else:
        back = up._cb(owner, "sm", "", "", ctx)
    kb.append([_btn("🔙 بازگشت", back, "r")])
    return BANNER_TEXT + f["desc"] + extra, kb


_CLOCK_HELP = {
    "clock": (
        "📖 **راهنمای ساعت نام**\n\n"
        "ساعت را به‌جای نام خانوادگی پروفایلت می‌گذارد و هر دقیقه به‌روز می‌کند. "
        "با خاموش کردن، نام خانوادگی خالی می‌شود.\n\n"
        "دستورها را در هر چتی بفرست:\n"
        "روشن: `.ساعت روشن`\n"
        "خاموش: `.ساعت خاموش`\n"
        "انتخاب فونت (۰ تا ۱۴): `.ساعت فونت 6`\n"
        "فونت تصادفی: `.ساعت تصادفی`"
    ),
    "bio_clock": (
        "📖 **راهنمای ساعت بیو**\n\n"
        "ساعت را به انتهای بیوی پروفایلت اضافه می‌کند و متن قبلی بیو را نگه می‌دارد. "
        "با خاموش کردن، بیو به حالت قبل برمی‌گردد. تغییر فونت از به‌روزرسانی بعدی اعمال می‌شود.\n\n"
        "دستورها را در هر چتی بفرست:\n"
        "روشن: `.بایوساعت روشن`\n"
        "خاموش: `.بایوساعت خاموش`\n\n"
        "فونت را از دکمه «فونت» انتخاب کن."
    ),
}


_HELP = {
    "action_mode": "آنلاین ماندن: `.آنلاین روشن` و `.آنلاین خاموش`\nفیک اکشن: `.اکشن تایپ 10`",
    "autoreply": 'به کلمه\u200cی کلیدی در پیوی، جوابی که تعریف کرده\u200cای داده می\u200cشود.\n\nروشن: `.پاسخ روشن`\nخاموش: `.پاسخ خاموش`\nافزودن: `.پاسخ افزودن سلام | علیک سلام`\nحذف: `.پاسخ حذف سلام`\nلیست: `.پاسخ لیست`',
    "secretary": 'به پیوی\u200cها با متن منشی جواب می\u200cدهد (برای هر نفر هر ۶ ساعت یک\u200cبار).\n\nروشن: `.منشی روشن`\nخاموش: `.منشی خاموش`\nمتن: `.منشی متن الان نیستم`\nساعت کاری: `.منشی ساعت 9-17`\nحذف ساعت کاری: `.منشی ساعت حذف`',
    "show": 'وقتی روشن است، جواب دستورها نمایش داده نمی\u200cشود.\n\nروشن: `.حالت مخفی`\nخاموش: `.نمایش`',
    "stay_online": 'هر چند دقیقه سیگنال می\u200cفرستد تا آنلاین دیده شوی.\n\nروشن: `.آنلاین روشن`\nخاموش: `.آنلاین خاموش`',
    "react_chat": 'روی پیام\u200cهای پیوی واکنش خودکار می\u200cگذارد.\n\nروشن: `.واکنش روشن`\nخاموش: `.واکنش خاموش`\nتغییر ایموجی: `.واکنش ایموجی 🔥`\n\nفقط برای یک نفر (روی پیامش ریپلای کن):\n`تنظیم ری اکشن 🔥`\n`حذف ری اکشن`',
    "react_channels": 'پست\u200cهای جدید کانال\u200cهای انتخابی واکنش می\u200cگیرند.\n\nکانال\u200cها را از دکمه\u200cی «انتخاب کانال\u200cها» روشن یا خاموش کن.\nایموجی: `.واکنش ایموجی 🔥`',
    "read_all": 'همه\u200cی چت\u200cها را خوانده\u200cشده علامت می\u200cزند.\n\nفقط دکمه\u200cی «خواندن همه\u200cی چت\u200cها» را بزن؛ دستور جداگانه ندارد.',
    "fake_action": 'چند ثانیه وضعیت ساختگی در چت نشان می\u200cدهد.\n\nموقت: `.اکشن تایپ 10`\nدائمی همین چت: `.اکشنچت تایپ`\nتوقف دائمی: `.اکشنچت خاموش`\nانواع: تایپ، ویس، ویدیو، عکس، بازی',
    "autodelete": 'پیام\u200cهای خودت را خودکار پاک می\u200cکند.\n\nروشن: `.حذف\u200cخودکار روشن`\nخاموش: `.حذف\u200cخودکار خاموش`\nزمان: `.حذف\u200cخودکار زمان 30s`\nنگه\u200cداشتن آخرین پیام\u200cها: `.حذف\u200cخودکار تعداد 20`\nوضعیت: `.حذف\u200cخودکار وضعیت`',
    "tabchi": 'بنر را به گروه\u200cهای انتخابی می\u200cفرستد.\n\nداخل گروه: `.تبچی افزودن` و `.تبچی حذف`\nلیست: `.تبچی لیست`\nفاصله: `.تبچی تاخیر 10`\nشروع: `.تبچی ارسال متن بنر`\nتوقف: `.تبچی توقف`\nوضعیت: `.تبچی وضعیت`',
    "meow": 'کلمات میویی را در همان چت می\u200cفرستد.\n\nروشن: `.میو روشن`\nخاموش: `.میو خاموش`\nزمان\u200cدار: `/automeow schedule 30`',
    "fish": 'در همان چت خودکار ماهی\u200cگیری می\u200cکند.\n\nفروش: `.ماهی فروش`\nغذا به پیشی: `.ماهی پیشی`\nانتقال به یخچال: `.ماهی یخچال`\nخاموش: `.ماهی خاموش`',
    "fridge": 'ماهی خام را می\u200cپزد و می\u200cفروشد یا به پیشی می\u200cدهد.\n\nفروش: `.یخچال فروش`\nغذا به پیشی: `.یخچال پیشی`\nخاموش: `.یخچال خاموش`',
    "catch": 'گربه\u200cی خیابونی را در همان چت نجات می\u200cدهد.\n\nروشن: `.نجات روشن`\nخاموش: `.نجات خاموش`\nتاخیر (۰ تا ۱۰ ثانیه): `/autocatch delay 2`\nتعداد کلیک (۱ تا ۳): `/autocatch times 2`',
    "autobat": 'پیام خفاش را تشخیص می\u200cدهد و ایموجی درست را می\u200cفرستد.\n\nروشن: `/autobat on`\nخاموش: `/autobat off`\nتاخیر: `/autobat delay 2`\nلیست کدها: `/autobat list`',
    "feed_cat": 'ماهی\u200cگیری با غذادادن به پیشی.\n\nروشن: `.ماهی پیشی`\nخاموش: `.ماهی خاموش`',
    "anti_delete": 'پیام حذف\u200cشده\u200cی پیوی را در Saved Messages نگه می\u200cدارد.\n\nروشن: `.ضدحذف روشن`\nخاموش: `.ضدحذف خاموش`',
    "anti_edit": 'متن قبلی پیام\u200cهای ویرایش\u200cشده را ذخیره می\u200cکند.\n\nروشن: `.ضدویرایش روشن`\nخاموش: `.ضدویرایش خاموش`',
    "pm_lock": 'پیام افراد غیرمخاطب را برای خودت حذف می\u200cکند. دوست\u200cها معاف\u200cاند.\n\nروشن: `.قفلپیوی روشن`\nخاموش: `.قفلپیوی خاموش`\nافزودن دوست (با ریپلای): `.دوست افزودن`',
    "word_filter": 'پیام\u200cهای پیوی دارای کلمات سیاه را حذف می\u200cکند.\n\nروشن: `.فیلتر روشن`\nخاموش: `.فیلتر خاموش`\nافزودن: `.فیلتر افزودن کلمه`\nحذف: `.فیلتر حذف کلمه`\nلیست: `.فیلتر لیست`',
    "force_join": 'کسی که عضو کانال\u200cهایت نیست پیام جوین می\u200cگیرد.\n\nروشن: `.عضویت روشن`\nخاموش: `.عضویت خاموش`\nافزودن: `.عضویت افزودن @channel`\nحذف: `.عضویت حذف @channel`\nلیست: `.عضویت لیست`\nمتن: `.عضویت متن اول عضو شو: {channels}`',
    "anti_login": 'کد ورود را به Saved می\u200cفرستد و نشست\u200cهای دیگر را قطع می\u200cکند.\n\nروشن: `.آنتیلاگین روشن`\nخاموش: `.آنتیلاگین خاموش`\n⚠️ فقط در صورت نیاز روشن کن.',
    "first_comment": 'زیر پست\u200cهای جدید کانال انتخابی کامنت می\u200cگذارد.\n\nروشن: `.کامنتاول روشن`\nخاموش: `.کامنتاول خاموش`\nداخل کانال: `.کامنتاول افزودن`\nمتن: `.کامنتاول متن 🔥`\nلیست: `.کامنتاول لیست`',
    "textmode": 'پیام\u200cهای خروجی را با استایل انتخابی می\u200cفرستد.\n\nروشن: `.حالت بولد`\nخاموش: `.حالت خاموش`\nانواع: بولد، ایتالیک، زیرخط، خط\u200cخورده، اسپویلر، مونو، کد',
    "welcome": 'به عضو جدید گروه خوش\u200cآمد می\u200cگوید.\n\nداخل گروه: `.خوشامد روشن` و `.خوشامد خاموش`\nمتن: `.خوشامد متن سلام {name}`',
    "reset": 'همه\u200cی تنظیمات و قابلیت\u200cهای روشن را به حالت اول برمی\u200cگرداند. ورود و اشتراک باقی می\u200cماند.\n\nفقط از دکمه انجام می\u200cشود و قبلش تأیید می\u200cگیرد.',
}


def _help_text(fid) -> str:
    if fid in _CLOCK_HELP:
        return _CLOCK_HELP[fid]
    return f"📖 **راهنمای {FEATURES[fid]['label']}**\n\n{_HELP[fid]}"


def build_account_page(owner, uid, ctx=0):
    me = _me.get(uid)
    name_ = getattr(me, "first_name", "کاربر") if me else "کاربر"
    uname = f"@{getattr(me, 'username', '')}" if me and getattr(me, "username", None) else "ندارد"

    try:
        with open("bot_data.json", encoding="utf-8") as f:
            data = json.load(f)
        exp = data.get("users", {}).get(str(owner), {}).get("subscription_expire", 0)
        if exp == -1:
            sub_str = "دائمی"
        elif exp > time.time():
            rem = exp - time.time()
            sub_str = f"{int(rem // 86400)} روز · {int((rem % 86400) // 3600)} ساعت"
        else:
            sub_str = "منقضی"
    except Exception:
        sub_str = "نامشخص"

    kb = [
        [_btn(name_[:24], up._cb(owner, "noop", "", "", ctx), "g")],
        [_btn(uname[:24], up._cb(owner, "noop", "", "", ctx), "b"),
         _btn(str(owner)[:18], up._cb(owner, "noop", "", "", ctx), "b")],
        [_btn(sub_str[:28], up._cb(owner, "noop", "", "", ctx), "b")],
        [_btn("هاب", up._cb(owner, "sm", "", "", ctx), "g"),
         _btn("خانه", up._cb(owner, "mn", "", "", ctx), "r")],
    ]
    body = (
        f"نام  {name_}\n"
        f"یوزر  {uname}\n"
        f"آیدی  `{owner}`\n"
        f"اشتراک  {sub_str}"
    )
    return _frame("حساب", body), kb


async def prefetch(client, uid, owner=None):
    if uid not in _me:
        try:
            _me[uid] = await client.get_me()
        except Exception:
            pass


async def _edit(ev, text, kb):
    """ویرایش متن و دکمه‌ها. مدیا عوض نمی‌شود تا FloodWait نگیرد."""
    # فقط اگر دکمه‌ی قابلیت فایل گیف خودش را داشته باشد مدیا عوض می‌شود
    media, gif_key, slot = None, None, None
    parts = (getattr(ev, "data", None) or b"").decode("utf-8", "ignore").split("|")
    if len(parts) >= 4 and parts[2] in ("desc", "tog"):
        slot = edit_guard.edit_key_for_event(ev)
        media, gif_key = await panel_gif.prepare(ev, slot, parts[2], parts[3])
    status, info = await edit_guard.edit_callback(
        ev, text, buttons=kb, file=media, link_preview=False, tag="ltmpanel")
    if status == edit_guard.OK:
        panel_gif.commit(slot, gif_key)
    if status == edit_guard.ERROR:
        print(f"[!] [LTMPANEL] edit error: {type(info).__name__}: {info}")
    return status


_ACTIONS = {
    "ty": ("typing", "⌨️ تایپ"), "vo": ("record-audio", "🎙 ویس"),
    "vi": ("record-video", "🎥 ویدیو"), "ph": ("photo", "📷 عکس"), "ga": ("game", "🎮 بازی"),
}
_FAKE_SECS = 10
_LIST_BACK = {"m": "meow", "f": "fish", "r": "fridge", "c": "catch", "b": "autobat", "x": "react_channels", "w": "welcome"}
_dlg_cache = {}


async def _dialogs(client, uid, force=False):
    """لیست گروه‌ها و کانال‌ها؛ ۵ دقیقه کش می‌شه تا هر بار درخواست شبکه نزنه."""
    now = time.time()
    hit = _dlg_cache.get(uid)
    if hit and not force and now - hit[0] < up.DIALOG_CACHE_TTL:
        return hit[1]
    items = []
    async for d in client.iter_dialogs(limit=300):
        if d.is_channel and not d.is_group:
            kind = "c"
        elif d.is_group:
            kind = "g"
        else:
            continue
        items.append({"id": d.id, "name": d.name or str(d.id), "kind": kind})
    _dlg_cache[uid] = (now, items)
    return items


def _chat_active(uid, kind, cid) -> bool:
    if kind == "m":
        from modules.automeow import get_chat_meow_mode
        return get_chat_meow_mode(uid, str(cid))[0] in ("instant", "schedule")
    if kind == "f":
        from modules.autofish import get_chat_fish_mode
        return bool(get_chat_fish_mode(uid, str(cid)).get("active"))
    if kind == "r":
        from modules.autofridge import get_chat_fridge_mode
        return bool(get_chat_fridge_mode(uid, str(cid)).get("active"))
    if kind == "c":
        from modules.autocatch import get_catch_cfg
        return bool(get_catch_cfg(uid).get(str(cid), {}).get("status"))
    if kind == "b":
        from modules.autobat import get_bat_cfg
        return bool(get_bat_cfg(uid).get(str(cid), {}).get("status"))
    if kind == "x":
        return extras.chat_list_has(uid, "react_channels", cid)
    if kind == "w":
        return extras.chat_list_has(uid, "welcome_chats", cid)
    return False


async def _toggle_chat(client, uid, kind, cid) -> bool:
    """روشن/خاموش کردن یه قابلیت برای یه چت؛ وضعیت جدید رو برمی‌گردونه."""
    p = up._prefs(uid)
    c = str(cid)
    if kind == "m":
        from modules import automeow as am
        if am.get_chat_meow_mode(uid, c)[0] in ("instant", "schedule"):
            am.set_chat_meow_mode(uid, c, "off")
            await am.stop_automeow(client, cid, clear_scheduled=True)
            return False
        await am.stop_automeow(client, cid)
        if p["meow_mode"] == "schedule":
            am.set_chat_meow_mode(uid, c, "schedule", up.MEOW_SCHEDULE_COUNT)
            asyncio.create_task(am.start_automeow_schedule(client, cid, target_count=up.MEOW_SCHEDULE_COUNT))
        else:
            am.set_chat_meow_mode(uid, c, "instant", 1)
            await am.start_automeow(client, cid)
        return True
    if kind == "f":
        from modules import autofish as af
        if af.get_chat_fish_mode(uid, c).get("active"):
            af.set_chat_fish_mode(uid, c, "feed", "off")
            await af.stop_autofish(client, cid, clear_scheduled=True)
            return False
        af.set_chat_fish_mode(uid, c, p["fish_action"], p["fish_mode"], 1)
        await af.stop_autofish(client, cid, clear_scheduled=True)
        if p["fish_mode"] == "schedule":
            asyncio.create_task(af.start_autofish_schedule(client, cid))
        else:
            await af.start_autofish(client, cid)
        return True
    if kind == "r":
        from modules import autofridge as ar
        if ar.get_chat_fridge_mode(uid, c).get("active"):
            ar.set_chat_fridge_mode(uid, c, "sell", "off")
            await ar.stop_autofridge(client, cid, clear_scheduled=True)
            return False
        ar.set_chat_fridge_mode(uid, c, p["fridge_action"], p["fridge_mode"], 1)
        await ar.stop_autofridge(client, cid, clear_scheduled=True)
        if p["fridge_mode"] == "schedule":
            asyncio.create_task(ar.start_autofridge_schedule(client, cid))
        else:
            await ar.start_autofridge(client, cid)
        return True
    if kind == "c":
        from modules.autocatch import get_catch_cfg, set_catch_cfg
        cfg = get_catch_cfg(uid)
        st = bool(cfg.get(c, {}).get("status"))
        cfg.setdefault(c, {})["status"] = not st
        set_catch_cfg(uid, cfg)
        return not st
    if kind == "b":
        from modules.autobat import get_bat_cfg, set_bat_cfg
        cfg = get_bat_cfg(uid)
        st = bool(cfg.get(c, {}).get("status"))
        cfg.setdefault(c, {"delay": 1})["status"] = not st
        set_bat_cfg(uid, cfg)
        return not st
    if kind == "x":
        return extras.toggle_chat_list(uid, "react_channels", cid)
    if kind == "w":
        return extras.toggle_chat_list(uid, "welcome_chats", cid)
    raise ValueError("kind invalid")


def _list_page(owner, uid, ctx, kind, page, items):
    want = "c" if kind == "x" else "g"
    rows = [i for i in items if i["kind"] == want]
    per = up.GROUPS_PER_PAGE
    pages = max(1, (len(rows) + per - 1) // per)
    page = max(0, min(page, pages - 1))
    kb = []
    for it in rows[page * per:(page + 1) * per]:
        on = _chat_active(uid, kind, it["id"])
        kb.append([_btn(("✅ " if on else "▫️ ") + it["name"][:22],
                        up._cb(owner, "lt", kind, f"{page}:{it['id']}", ctx), "g" if on else "b")])
    nav = []
    if page > 0:
        nav.append(_btn("⬅️ قبلی", up._cb(owner, "ls", kind, str(page - 1), ctx), "b"))
    nav.append(_btn(f"{page + 1}/{pages}", up._cb(owner, "noop", "", "", ctx), "b"))
    if page < pages - 1:
        nav.append(_btn("بعدی ➡️", up._cb(owner, "ls", kind, str(page + 1), ctx), "b"))
    kb.append(nav)
    kb.append([_btn("🔄 بروزرسانی لیست", up._cb(owner, "lr", kind, str(page), ctx), "b")])
    back = _LIST_BACK[kind]
    kb.append([_btn("🔙 بازگشت", up._cb(owner, "desc", back, FEATURES[back]["page"], ctx), "r")])
    title = up.KIND_NAMES.get(kind, "")
    if rows:
        body = "برای روشن/خاموش کردن، روی هر مورد بزن:"
    else:
        body = "موردی پیدا نشد. اگه تازه عضو شدی، «بروزرسانی لیست» رو بزن."
    return BANNER_TEXT + f"{title}\n\n{body}", kb


def _font_page(owner, uid, ctx, target=""):
    bio = target == "bio"
    cur = str(get_bio_font(uid) if bio else get_font(uid))
    kb, row = [], []
    for i in range(len(FONT_NAMES)):
        on = cur == str(i)
        row.append(_btn(("✅ " if on else "") + font_sample(i),
                        up._cb(owner, "cs", str(i), target, ctx), "g" if on else "b"))
        if len(row) == 3:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    on_r = cur == "random"
    kb.append([_btn(("✅ " if on_r else "") + "🎲 تصادفی", up._cb(owner, "cs", "r", target, ctx), "g" if on_r else "b")])
    back = "bio_clock" if bio else "clock"
    kb.append([_btn("🔙 بازگشت", up._cb(owner, "desc", back, "p1", ctx), "r")])
    name = "ساعت بیو" if bio else "ساعت نام"
    return BANNER_TEXT + f"🔤 **فونت {name}**\n\nیکی از نمونه‌ها را انتخاب کن:", kb


async def _fake_action(client, chat_id, action, secs):
    try:
        async with client.action(chat_id, action):
            await asyncio.sleep(secs)
    except Exception:
        pass


async def _full_reset(client, uid) -> int:
    """همه‌ی تسک‌ها و تنظیمات این حساب رو پاک می‌کنه (قبلاً لوپ‌های میو و ماهی بعد از ریست زنده می‌موندن)."""
    try:
        if clock_is_active(uid):
            from modules.clock import stop as clock_stop
            await clock_stop(uid, client)
    except Exception:
        pass
    for name in ("bio_clock", "stay_online"):
        try:
            await extras._stop_loop(client, uid, name)
        except Exception:
            pass
    regs = []
    for mod, attr in (("modules.automeow", "active_meow_loops"), ("modules.autofish", "fish_tasks"),
                      ("modules.autofridge", "fridge_tasks"), ("modules.self_repeat", "_tasks")):
        try:
            regs.append(getattr(__import__(mod, fromlist=[attr]), attr))
        except Exception:
            pass
    for reg in regs:
        for key in [k for k in list(reg) if isinstance(k, tuple) and k and k[0] == uid]:
            t = reg.pop(key, None)
            if t is not None and not t.done():
                t.cancel()
    n = extras.reset_user_settings(uid)
    try:
        from modules.autobat import _bat_cfg_cache
        _bat_cfg_cache.pop(uid, None)
    except Exception:
        pass
    _dlg_cache.pop(uid, None)
    return n


def _prefs_page(owner, uid, ctx, kind):
    prefs = up._prefs(uid)
    is_fish = kind == "fish"
    title = "🐟 تنظیمات ماهی‌گیری" if is_fish else "🧊 تنظیمات یخچال"
    action_key = "fish_action" if is_fish else "fridge_action"
    mode_key = "fish_mode" if is_fish else "fridge_mode"
    actions = [("feed", "🐱 غذادادن"), ("sell", "💰 فروش")]
    if is_fish:
        actions.append(("fridge", "🧊 انتقال به یخچال"))
    current_action = prefs.get(action_key, "feed" if is_fish else "sell")
    current_mode = prefs.get(mode_key, "instant")
    kb = []
    for value, label in actions:
        mark = "✅ " if current_action == value else ""
        kb.append([_btn(mark + label, up._cb(owner, "pa", kind, value, ctx), "g" if current_action == value else "b")])
    for value, label in (("instant", "⚡ لحظه‌ای"), ("schedule", "📅 زمان‌دار")):
        mark = "✅ " if current_mode == value else ""
        kb.append([_btn(mark + label, up._cb(owner, "pt", kind, value, ctx), "g" if current_mode == value else "b")])
    kb.append([_btn("🔙 بازگشت", up._cb(owner, "desc", kind, "p3", ctx), "r")])
    body = (f"{title}\n\n"
            f"نوع عملیات فعلی: **{current_action}**\n"
            f"حالت اجرا: **{'لحظه‌ای' if current_mode == 'instant' else 'زمان‌دار'}**\n\n"
            "این تنظیمات برای شروع بعدی این قابلیت استفاده می‌شوند؛ چت‌های فعال فعلی تغییر نمی‌کنند.")
    return BANNER_TEXT + body, kb


def build_deck(owner, uid, ctx, section):
    """زیرصفحه عمودی دک؛ هر عمل یک ردیف تمام‌عرض."""
    back = [[_btn("▲ دک", up._cb(owner, "sm", "", "", ctx), "r")]]
    if section == "face":
        kb = [
            [_btn("ساعت روی نام", up._cb(owner, "desc", "clock", "p1", ctx), "g")],
            [_btn("ساعت داخل بیو", up._cb(owner, "desc", "bio_clock", "p1", ctx), "g")],
            [_btn("حالت مخفی", up._cb(owner, "desc", "show", "p1", ctx), "b")],
        ] + back
        text = "۱  **چهره**\nفقط چیزی که بقیه از پروفایل می‌بینند."
        return text, kb
    if section == "talk":
        kb = [
            [_btn("پاسخ خودکار", up._cb(owner, "desc", "autoreply", "p2", ctx), "b")],
            [_btn("منشی", up._cb(owner, "desc", "secretary", "p2", ctx), "b")],
        ] + back
        text = "۲  **حرف**\nجواب‌هایی که خود سلف می‌دهد."
        return text, kb
    if section == "core":
        kb = [
            [_btn("تنظیمات سلف", up._cb(owner, "ss", "", "", ctx), "b")],
            [_btn("اطلاعات حساب", up._cb(owner, "desc", "info", "p1", ctx), "b")],
            [_btn(_expire_text(owner), up._cb(owner, "noop", "", "", ctx), "g")],
        ] + back
        text = "۳  **هسته**\nتنظیم، مشخصات، زمان اشتراک."
        return text, kb
    return build_self_manager_menu(owner, uid, ctx, page=1)


async def handle(ev, client, owner, uid, cmd, a, b, ctx):
    """دکمه‌های «اجرا»، روشن/خاموش‌های پنل جدید، لیست چت‌ها و ابزارها؛ بقیه به userpanel می‌رسه."""
    if cmd == "dk":
        text, kb = build_deck(owner, uid, ctx, a or "")
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    # ── تنظیمات پیش‌فرض ماهی و یخچال ──
    if cmd == "ps":
        if a not in ("fish", "fridge"):
            await ev.answer("⚠️ تنظیم نامعتبره.", alert=True)
            return True
        text, kb = _prefs_page(owner, uid, ctx, a)
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    if cmd in ("pa", "pt"):
        if a not in ("fish", "fridge"):
            await ev.answer("⚠️ تنظیم نامعتبره.", alert=True)
            return True
        if cmd == "pa":
            allowed = ("feed", "sell", "fridge") if a == "fish" else ("feed", "sell")
            if b not in allowed:
                await ev.answer("⚠️ عملیات نامعتبره.", alert=True)
                return True
            key = "fish_action" if a == "fish" else "fridge_action"
        else:
            if b not in ("instant", "schedule"):
                await ev.answer("⚠️ حالت نامعتبره.", alert=True)
                return True
            key = "fish_mode" if a == "fish" else "fridge_mode"
        up._set_pref(uid, key, b)
        text, kb = _prefs_page(owner, uid, ctx, a)
        await _edit(ev, text, kb)
        await ev.answer("✅ تنظیمات ذخیره شد؛ روی اجرای بعدی اعمال می‌شود.")
        return True

    # ── لیست چت‌ها (میو، ماهی، یخچال، نجات، خفاش، ری اکشن کانال، خوش‌آمدگویی) ──
    if cmd in ("ls", "lr", "lt"):
        kind = a
        if kind not in _LIST_BACK:
            await ev.answer("⚠️ نوع لیست نامعتبره.", alert=True)
            return True
        toast = None
        if cmd == "lt":
            try:
                page_s, cid_s = b.split(":", 1)
                page, cid = int(page_s), int(cid_s)
            except ValueError:
                await ev.answer("⚠️ دکمه نامعتبره.", alert=True)
                return True
            try:
                now_on = await _toggle_chat(client, uid, kind, cid)
                toast = "🟢 روشن شد" if now_on else "🔴 خاموش شد"
            except Exception as e:
                await ev.answer(f"❌ خطا: {str(e)[:120]}", alert=True)
                return True
        else:
            try:
                page = int(b or 0)
            except ValueError:
                page = 0
            if cmd == "lr":
                toast = "🔄 لیست بروز شد"
        try:
            items = await _dialogs(client, uid, force=(cmd == "lr"))
        except Exception as e:
            await ev.answer(f"❌ گرفتن لیست چت‌ها ناموفق بود: {str(e)[:100]}", alert=True)
            return True
        text, kb = _list_page(owner, uid, ctx, kind, page, items)
        await _edit(ev, text, kb)
        await ev.answer(toast) if toast else await ev.answer()
        return True

    # ── خواندن همه ──
    if cmd == "rd":
        await ev.answer("📖 در حال علامت‌زدن...")
        n = await extras.read_all(client)
        text = BANNER_TEXT + f"📖 **خواندن همه**\n\n✅ {n} چت به‌عنوان خوانده‌شده علامت خورد."
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "desc", "read_all", "p2", ctx), "r")]]
        await _edit(ev, text, kb)
        return True

    # ── فیک اکشن ──
    if cmd in ("in", "ia"):
        if not ctx:
            await ev.answer("⚠️ پنل رو با `.پنل` از داخل همون چت باز کن.", alert=True)
            return True
        if cmd == "in":
            kb = []
            row = []
            for key, (_, label) in _ACTIONS.items():
                row.append(_btn(label, up._cb(owner, "ia", key, "", ctx), "b"))
                if len(row) == 2:
                    kb.append(row)
                    row = []
            if row:
                kb.append(row)
            kb.append([_btn("🔙 بازگشت", up._cb(owner, "desc", "fake_action", "p2", ctx), "r")])
            await _edit(ev, BANNER_TEXT + f"🎭 **فیک اکشن**\n\nیکی رو انتخاب کن؛ {_FAKE_SECS} ثانیه توی چت نشون داده می‌شه:", kb)
            await ev.answer()
            return True
        action, label = _ACTIONS.get(a, (None, None))
        if not action:
            await ev.answer("⚠️ نوع اکشن نامعتبره.", alert=True)
            return True
        asyncio.create_task(_fake_action(client, ctx, action, _FAKE_SECS))
        await ev.answer(f"🎭 {label} برای {_FAKE_SECS} ثانیه فعال شد")
        return True

    # ── فونت ساعت ──
    if cmd == "hp":
        if a not in _CLOCK_HELP and a not in _HELP:
            await ev.answer("⚠️ راهنما پیدا نشد.", alert=True)
            return True
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "desc", a, FEATURES[a]["page"], ctx), "r")]]
        await _edit(ev, BANNER_TEXT + _help_text(a), kb)
        await ev.answer()
        return True

    if cmd in ("cf", "cs"):
        target = "bio" if (a if cmd == "cf" else b) == "bio" else ""
        save_font = set_bio_font if target else set_font
        toast = None
        if cmd == "cs":
            if a == "r":
                save_font(uid, "random")
            else:
                try:
                    idx = int(a)
                except ValueError:
                    idx = -1
                if not 0 <= idx < len(FONT_NAMES):
                    await ev.answer("⚠️ فونت نامعتبره.", alert=True)
                    return True
                save_font(uid, idx)
            toast = "✅ فونت ذخیره شد"
        text, kb = _font_page(owner, uid, ctx, target)
        await _edit(ev, text, kb)
        await ev.answer(toast) if toast else await ev.answer()
        return True

    # ── بازنشانی ──
    if cmd == "rs":
        if a != "y":
            text = BANNER_TEXT + ("♻️ **بازنشانی تنظیمات**\n\n⚠️ همه‌ی تنظیمات این حساب پاک می‌شه و میو، ماهی، یخچال، ساعت و بقیه‌ی "
                                  "قابلیت‌های روشن خاموش می‌شن.\nورود و اشتراکت دست‌نخورده می‌مونه.\n\nمطمئنی؟")
            kb = [[_btn("✅ بله، بازنشانی کن", up._cb(owner, "rs", "y", "", ctx), "r")],
                  [_btn("🔙 انصراف", up._cb(owner, "desc", "reset", "p1", ctx), "b")]]
            await _edit(ev, text, kb)
            await ev.answer()
            return True
        await ev.answer("♻️ در حال بازنشانی...")
        n = await _full_reset(client, uid)
        text = BANNER_TEXT + f"♻️ **بازنشانی انجام شد**\n\n{n} فایل تنظیمات پاک شد و همه‌ی قابلیت‌ها خاموش شدن."
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "cg", "p1", "", ctx), "r")]]
        await _edit(ev, text, kb)
        return True


    # ── حالت متن (انتخاب استایل) ──

    # ── پنل دکمه‌ای ابزار فروشگاهی ──
    if cmd == "sh":
        from modules import shoptools as shop
        sec = (a or "m").strip().lower()
        if sec in ("list", "ls"):
            try:
                w = shop._load_wallets(uid)
                if not w:
                    body = "📭 ولت ذخیره‌شده‌ای نیست.\nبا `ولت ذخیره نام آدرس` اضافه کن."
                else:
                    lines = ["📋 **ولت‌های ذخیره‌شده**\n"]
                    for name, info in w.items():
                        if isinstance(info, dict):
                            lines.append(f"• **{name}** (`{info.get('chain', '?')}`)\n  `{info.get('address', '')}`")
                        else:
                            lines.append(f"• **{name}**: `{info}`")
                    body = "\n".join(lines)
            except Exception as e:
                body = f"⚠️ خطا: {type(e).__name__}"
            kb = shop.build_shop_section_kb(owner, "m", ctx)
            await _edit(ev, BANNER_TEXT + body, kb)
            await ev.answer()
            return True
        if sec in ("w", "g", "d"):
            body = shop.shop_section_text(sec)
            kb = shop.build_shop_section_kb(owner, sec, ctx)
            await _edit(ev, body, kb)
            await ev.answer()
            return True
        # main
        body = shop.SHOP_MAIN_TEXT
        kb = shop.build_shop_main_kb(owner, ctx)
        await _edit(ev, body, kb)
        await ev.answer()
        return True

    if cmd == "tm":
        from modules import textmode as tm
        style = (a or "").strip()
        if style in ("off", "خاموش", "0"):
            tm.set_mode(uid, None, False)
            msg = "✍️ حالت متن خاموش شد"
        else:
            # normalize
            key = style
            for k in tm.STYLES:
                if k == style or k.startswith(style):
                    key = k
                    break
            if key not in tm.STYLES:
                await ev.answer("⚠️ استایل نامعتبر", alert=True)
                return True
            tm.set_mode(uid, key, True)
            msg = f"✍️ حالت متن: {key}"
        text, kb = build_feature_page(owner, uid, ctx, "textmode", "p6")
        await _edit(ev, text, kb)
        await ev.answer(msg)
        return True

    if cmd != "tog":
        return False
    if a in ("meow", "fish", "catch", "autobat") and not ctx:
        await ev.answer("⚠️ این قابلیت برای هر چت جداست؛ پنل را با دستور `.پنل` از داخل همان چت باز کن.", alert=True)
        return True
    page = FEATURES.get(a, {}).get("page", "p1")

    # ── اجرای لحظه‌ای: پینگ و اطلاعات ──
    if a == "ping":
        t = time.perf_counter()
        await client.get_me()
        ms = int((time.perf_counter() - t) * 1000)
        text = BANNER_TEXT + (
            f"**پینگ**\n\nپاسخ سرور: `{ms} ms`\n\n"
            "سرعت پاسخ‌دهی سرورهای تلگرام به حساب تو را نشان می‌دهد. عدد بالا یعنی اینترنت کند است."
        )
        kb = [
            [_btn("🔄 محاسبه مجدد", up._cb(owner, "tog", "ping", page, ctx), "b")],
            [_btn("🔙 بازگشت", up._cb(owner, "ss", "", "", ctx), "r")],
        ]
        await _edit(ev, text, kb)
        await ev.answer("✅ محاسبه شد")
        return True

    if a == "info":
        me = await client.get_me()
        name = f"{getattr(me, 'first_name', '') or ''} {getattr(me, 'last_name', '') or ''}".strip()
        uname = f"@{me.username}" if getattr(me, "username", None) else "ندارد"
        phone = f"+{me.phone}" if getattr(me, "phone", None) else "نامشخص"
        text = BANNER_TEXT + (
            "👤 **اطلاعات حساب**\n\n"
            f"• **اسم:** {name}\n"
            f"• **یوزرنیم:** {uname}\n"
            f"• **آیدی:** `{uid}`\n"
            f"• **شماره:** `{phone}`"
        )
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer("✅")
        return True

    # ── روشن/خاموش فلگ‌های ساده و حالت مخفی ──
    if a in extras.FLAG_INFO:
        val = await extras.toggle_flag(client, uid, a)
        msg = f"{FEATURES[a]['label']}: {'روشن' if val else 'خاموش'}"
    elif a == "show":
        new_show = not get_show_mode(uid)
        set_show_mode(uid, new_show)
        msg = "👁 حالت مخفی " + ("خاموش شد" if new_show else "روشن شد")
    elif a == "autobat":
        from modules.autobat import get_bat_cfg, set_bat_cfg
        cfg = get_bat_cfg(uid)
        key = str(ctx)
        current = bool(cfg.get(key, {}).get("status"))
        cfg.setdefault(key, {"delay": 1})["status"] = not current
        set_bat_cfg(uid, cfg)
        msg = "🦇 شکار خفاش " + ("روشن شد" if not current else "خاموش شد")
    elif a == "autodelete":
        from modules.autodelete import get as ad_get, save as ad_save
        cfg = ad_get(uid)
        cfg["enabled"] = not bool(cfg.get("enabled"))
        ad_save(uid)
        msg = "🗑 حذف خودکار " + ("روشن شد" if cfg["enabled"] else "خاموش شد")
    elif a == "weather":
        text = BANNER_TEXT + (
            "🌤 **آب‌وهوا**\n\n"
            "نام شهر را با دستور بفرست:\n"
            "`.هوا تهران`\n"
            "`.هوا رشت`"
        )
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "stats":
        lines = []
        for key, (label, _) in extras.FLAG_INFO.items():
            on = extras.flag_on(uid, key)
            lines.append(f"{'✅' if on else '❌'} {label}")
        lines.append(f"{'✅' if clock_is_active(uid) else '❌'} ⏰ ساعت نام")
        lines.append(f"{'✅' if not get_show_mode(uid) else '❌'} 👁 حالت مخفی")
        try:
            from modules.autodelete import get as ad_get
            lines.append(f"{'✅' if ad_get(uid).get('enabled') else '❌'} 🗑 حذف خودکار")
        except Exception:
            pass
        body = "\n".join(lines) if lines else "موردی نیست."
        text = BANNER_TEXT + "📋 **لیست ها**\n\n" + body
        kb = [[_btn("🔄 بروزرسانی", up._cb(owner, "tog", "stats", page, ctx), "b")],
              [_btn("🔙 بازگشت", up._cb(owner, "ss", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer("✅")
        return True
    elif a == "story":
        text = BANNER_TEXT + (
            "📲 **دانلود استوری**\n\n"
            "لینک استوری را بفرست:\n"
            "`.استوری https://t.me/username/s/123`\n\n"
            "یا روی پیامی که لینک دارد ریپلای کن و `.استوری` بزن."
        )
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True

    elif a == "enemy":
        try:
            s = extras.get_settings(uid) if hasattr(extras, "get_settings") else None
            if s is None:
                from modules.utils import load_json_setting
                s = load_json_setting(f"extras_{uid}.json", default={})
            ids = s.get("enemies") or []
            body = "\n".join(f"• `{i}`" for i in ids) if ids else "لیست خالی است."
        except Exception:
            body = "برای مدیریت از دستورات استفاده کن."
        text = BANNER_TEXT + "🚫 **دشمن**\n\n" + body + "\n\n`.دشمن افزودن` · `.دشمن حذف` · `.دشمن لیست` · `.دشمن متن ...`"
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "friend":
        try:
            from modules.utils import load_json_setting
            s = load_json_setting(f"extras_{uid}.json", default={})
            ids = s.get("friends") or []
            body = "\n".join(f"• `{i}`" for i in ids) if ids else "لیست خالی است."
        except Exception:
            body = "برای مدیریت از دستورات استفاده کن."
        text = BANNER_TEXT + "💚 **دوست**\n\n" + body + "\n\n`.دوست افزودن` · `.دوست حذف` · `.دوست لیست`"
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "mute":
        try:
            from modules.utils import load_json_setting
            s = load_json_setting(f"extras_{uid}.json", default={})
            ids = s.get("mutes") or []
            body = "\n".join(f"• `{i}`" for i in ids) if ids else "لیست خالی است."
        except Exception:
            body = "برای مدیریت از دستورات استفاده کن."
        text = BANNER_TEXT + "🔇 **سکوت**\n\n" + body + "\n\n`.سکوت افزودن` · `.سکوت حذف` · `.سکوت لیست`"
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "watch":
        try:
            from modules.watch import get as wget
            ids = (wget(uid).get("watch_users") or [])
            body = "\n".join(f"• `{i}`" for i in ids) if ids else "کسی رصد نمی‌شود."
        except Exception:
            body = "برای مدیریت: `.رصد افزودن` / `.رصد لیست`"
        text = BANNER_TEXT + "📡 **رصد**\n\n" + body + "\n\n`.رصد افزودن` · `.رصد حذف` · `.رصد لیست`"
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "fun_edit":
        text = BANNER_TEXT + (
            "✨ **سرگرمی ویرایشی**\n\n"
            "`.انیمیشن قلب` · `.انیمیشن رقص`\n"
            "`.انیمیشن موج` · `.انیمیشن بار`\n"
            "یا: `.قلب` · `.رقص`"
        )
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True

    elif a == "joinqueue":
        try:
            from modules.joinqueue import get as jq_get
            s = jq_get(uid)
            q = s.get("queue") or []
            body = (
                f"• تعداد صف: `{len(q)}`\n"
                f"• فاصله: `{s.get('delay', 15)}` ثانیه\n"
                f"• اتولینک: `{'روشن' if s.get('auto_links') else 'خاموش'}`\n"
                f"• اجرا: `{'در حال اجرا' if s.get('running') else 'متوقف'}`"
            )
        except Exception:
            body = "برای مدیریت از دستورات `.جوین` استفاده کن."
        text = BANNER_TEXT + "🔗 **جوین خودکار**\n\n" + body + (
            "\n\n`.جوین لینک` · `.جوین صف ...` · `.جوین شروع`\n"
            "`.جوین توقف` · `.جوین لیست` · `.جوین تاخیر 20`\n"
            "`.جوین اتولینک روشن|خاموش`"
        )
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "tabchi":
        try:
            from modules.tabchi import get as tb_get
            s = tb_get(uid)
            targets = s.get("targets") or []
            body = (
                f"• گروه‌ها: `{len(targets)}`\n"
                f"• تاخیر: `{s.get('delay', 8)}` ثانیه\n"
                f"• وضعیت: `{'در حال ارسال' if s.get('running') else 'متوقف'}`"
            )
        except Exception:
            body = "برای مدیریت از دستور `.تبچی` استفاده کن."
        text = BANNER_TEXT + "📣 **تبچی**\n\n" + body + (
            "\n\n`.تبچی افزودن` (داخل گروه)\n"
            "`.تبچی لیست` · `.تبچی تاخیر 10`\n"
            "`.تبچی ارسال متن بنر` · `.تبچی توقف`"
        )
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "rates":
        text = BANNER_TEXT + "💱 **ارز و طلا**\n\nدستور را بفرست:\n`.ارز` · `.طلا` · `.قیمت`"
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "crypto":
        text = BANNER_TEXT + "🪙 **کریپتو**\n\nدستور: `.کریپتو`\nقیمت BTC، ETH، TON، TRX، BNB، SOL"
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "translate":
        text = BANNER_TEXT + "🌐 **ترجمه**\n\n`.ترجمه متن` یا ریپلای + `.ترجمه`\nمثال: `.ترجمه en سلام`"
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True
    elif a == "news":
        text = BANNER_TEXT + "📰 **اخبار**\n\n`.اخبار` · `.اخبار کریپتو` · `.اخبار تکنولوژی`"
        kb = [[_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")]]
        await _edit(ev, text, kb)
        await ev.answer()
        return True

    elif a in ("wallet", "gifts", "digikala"):
        from modules import shoptools as shop
        if a == "wallet":
            body, sec = shop.SHOP_WALLET_TEXT, "w"
        elif a == "gifts":
            body, sec = shop.SHOP_GIFT_TEXT, "g"
        else:
            body, sec = shop.SHOP_DIGI_TEXT, "d"
        kb = shop.build_shop_section_kb(owner, sec, ctx)
        # افزودن دکمه منوی کامل ابزارها
        kb = [[_btn("🛍 همه ابزارها", up._cb(owner, "sh", "m", "", ctx), "g")]] + kb
        await _edit(ev, body, kb)
        await ev.answer()
        return True
    else:
        # meow / fish / catch / clock و ... در userpanel هندل می‌شن
        return False

    text, kb = build_feature_page(owner, uid, ctx, a, page)
    await _edit(ev, text, kb)
    await ev.answer(msg)
    return True


async def make_result(ev, text, kb, media=None):
    """ساخت نتیجه‌ی Inline با GIF کش‌شده؛ در نبود رسانه یا FloodWait، فقط متن."""
    # اگر در cooldown هستیم و media مسیر فایل است (نه file_id)، آپلود نکن
    try:
        from modules.anime_media import is_upload_cooling_down, note_upload_flood
        cooling = is_upload_cooling_down()
    except Exception:
        cooling = False
        note_upload_flood = None

    use_media = media is not None
    if use_media and cooling and isinstance(media, (str, bytes)):
        # مسیر لوکال در زمان FloodWait فقط اسپم UploadMedia می‌سازد
        use_media = False

    if use_media:
        try:
            return await ev.builder.document(
                media,
                title="پنل مدیریت MeowAce",
                description="پنل انیمه‌ای مدیریت سلف‌بات",
                type="gif",
                text=text,
                buttons=kb,
                link_preview=False,
                include_media=True,
            )
        except Exception as exc:
            # فقط یک‌بار لاگ؛ بعد cooldown تا پایان انتظار
            msg = str(exc)
            is_flood = "FloodWait" in type(exc).__name__ or "wait of" in msg or "A wait of" in msg
            if is_flood:
                try:
                    from telethon.errors import FloodWaitError
                    secs = getattr(exc, "seconds", None)
                    if secs is None:
                        import re
                        m = re.search(r"(\d+)\s*seconds?", msg)
                        secs = int(m.group(1)) if m else 300
                    if note_upload_flood:
                        note_upload_flood(secs)
                except Exception:
                    pass
            else:
                print(f"[!] [LTMPANEL] GIF inline result fallback: {type(exc).__name__}: {exc}")
    return ev.builder.article(title="NEXUS", description="هاب کنترل سلف", text=text, buttons=kb, link_preview=False)


def apply():
    up.CATEGORIES.update(PAGES)
    up.build_main = build_main
    up.build_category = build_page
    up.build_feature_page = build_feature_page
