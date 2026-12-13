"""guide — منوی راهنمای دوزبانه دقیقاً مطابق لاگ SELF2017m.

دادهٔ فارسی (متن و دکمهها) از لاگ ارسالشده استخراج شده و در guide_data.json ذخیره شده است.
بخش انگلیسی ترجمه همان ساختار است؛ ترتیب دکمهها و نحوه بازگشت کاملاً مشابه نسخه فارسی است.
"""
import json
import os
import re

try:
    from telethon.tl.types import MessageEntityCode
except ImportError:  # data-only usage without telethon installed
    MessageEntityCode = None

_ROOT = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_ROOT, "guide_data.json"), encoding="utf-8") as _f:
    _DATA = json.load(_f)

# متن دقیق صفحه انتخاب زبان از لاگ
LANG_MSG = _DATA["lang"]["msg"]
LANG_ROWS = _DATA["lang"]["rows"]

PAD = ("               \u206d\u206f\u206f\u206d\u206f               \u206d\u206f\u206f\u206d\u206f"
       "               \u206d\u206f\u206f\u206d\u206f               \u206d\u206f\u206f\u206d\u206f")
FA_HOME_MSG = _DATA["home_msg"]
FA_HOME_ROWS = _DATA["home_rows"]

# ───────────────────────── متنهای جایگزین (برای بخشهایی که در لاگ پیمایش نشدهاند) ─────────────────────────
FALLBACK_FA = {
    "• قفل عکس چت •": "با این حالت عکس چت گروه قفل میشود و تغییر آن محدود میگردد.\n\n» قفل عکس چت روشن/خاموش",
    "• قفل عنوان •": "با این حالت عنوان گروه قفل میشود و فقط شما میتوانید آن را تغییر دهید.\n\n» قفل عنوان روشن/خاموش",
    "• خروج خودکار •": "اگر کسی از گروه خارج شود، سلف بهطور خودکار او را پاکسازی یا اعلام میکند.\n\n» خروج خودکار روشن/خاموش",
    "• سکوت •": "پیامهای گروه را بیصدا میکند.\n\n» سکوت روشن/خاموش",
    "• تگ •": "اعضای گروه را بصورت خودکار تگ میکند.\n\n» تگ روشن/خاموش",
    "• دعوت •": "با این دستور کاربران را به گروه دعوت میکنید.\n\n» دستور : دعوت",
    "• پین •": "پیام مورد نظر را در گروه پین میکند.\n\n» دستور : پین (با ریپلای)",
    "• دیگر •": "سایر تنظیمات گروه را مدیریت میکند.",
    "• حذف •": "پیامها را با ریپلای حذف میکند.\n\n» دستور : حذف",
    "• پاکسازی •": "پیامهای گروه را پاکسازی میکند.\n\n» دستور : پاکسازی",
    "• پاکسازی کلمه •": "پیامهای حاوی کلمه مشخصی را پاکسازی میکند.\n\n» دستور : پاکسازی کلمه",
    "• پاکسازی BETWEEN •": "پیامهای بین دو بازه زمانی را پاکسازی میکند.\n\n» دستور : پاکسازی بین",
    "• پاکسازی بین •": "پیامهای بین دو بازه زمانی را پاکسازی میکند.\n\n» دستور : پاکسازی بین",
    "• عضویت •": "عضویت اجباری در کانال را برای گروه تنظیم میکند.\n\n» دستور : عضویت",
    "• فیلتر •": "کلمات و محتواهای مشخصی را در گروه فیلتر میکند.\n\n» دستور : فیلتر",
    "• مجاز •": "کاربران مجاز را از فیلتر مستثنی میکند.\n\n» دستور : مجاز",
    "• حالت آرام •": "گروه را در حالت آرام قرار میدهد تا اسپم کاهش یابد.\n\n» دستور : حالت آرام",
    "• اخراج •": "کاربر مورد نظر را از گروه اخراج میکند.\n\n» دستور : اخراج",
    "• سکوت کاربر •": "کاربر مورد نظر را در گروه بیصدا میکند.\n\n» دستور : سکوت کاربر",
    "• خوش آمدگویی •": "پیام خوش آمدگویی خودکار برای اعضای جدید ارسال میکند.\n\n» دستور : خوش آمدگویی",
    "• بن آل •": "تمام اعضا را مسدود میکند.\n\n» دستور : بن آل",
    "• ویس چت •": "ویسچت گروه را مدیریت میکند.",
    "• دریافت کاور •": "کاور پروفایل کاربر را دریافت میکند.\n\n» دستور : دریافت کاور",
    "• حذف زمینه •": "پسزمینه عکس را حذف میکند.\n\n» دستور : حذف زمینه",
    "• تعویض اسم •": "نام فایل یا آیتم را تغییر میدهد.\n\n» دستور : تعویض اسم",
    "• تعویض زمان •": "زمان مربوط به فایل را تغییر میدهد.\n\n» دستور : تعویض زمان",
    "• تصویر •": "تصویر را ویرایش میکند.\n\n» دستور : تصویر",
    "• گیف •": "از تصویر یا ویدئو گیف میسازد.\n\n» دستور : گیف",
    "• استیکر •": "تصویر را به استیکر تبدیل میکند.\n\n» دستور : استیکر",
    "• فایل •": "محتوا را به فایل تبدیل میکند.\n\n» دستور : فایل",
    "• ویس •": "متن یا فایل را به ویس تبدیل میکند.\n\n» دستور : ویس",
    "• موسیقی •": "تگ و اطلاعات موسیقی را ویرایش میکند.\n\n» دستور : موسیقی",
    "• تبدیل تاریخ •": "تاریخ میلادی و شمسی را به یکدیگر تبدیل میکند.\n\n» دستور : تبدیل تاریخ",
    "• استخراج •": "محتوای مورد نظر را استخراج میکند.\n\n» دستور : استخراج",
    "• Qr Code •": "ساخت کد QR.\n\n» دستور : QR کد",
    "• ویدئو سلفی •": "ویدئو را به سبک سلفی میسازد.\n\n» دستور : ویدئو سلفی",
    "• ویدئو •": "ویدئو را ویرایش میکند.\n\n» دستور : ویدئو",
    "• درباره کاربر •": "اطلاعات کاربر را نمایش میدهد.\n\n» دستور : اطلاعات",
    "• قلب •": "متغیر قلب را در متنها جایگزین میکند.\n\n» متغیر : {heart}",
    "•عدد رندوم •": "عدد تصادفی تولید میکند.\n\n» متغیر : {random}",
    "• عدد رندوم •": "عدد تصادفی تولید میکند.\n\n» متغیر : {random}",
    "• مقام •": "مقام کاربر را در گروه نمایش میدهد.\n\n» متغیر : {rank}",
    "• محافظت •": "وضعیت محافظت پیوی را نمایش میدهد.\n\n» دستور : محافظت",
    "• واترمارک •": "واترمارک روی تصویر یا ویدئو قرار میدهد.\n\n» دستور : واترمارک",
    "• متن •": "متن را ویرایش میکند.\n\n» دستور : ویرایش متن",
}
FALLBACK_FA = {k.replace("BETWEEN", "بین").replace("GROU", "گ").strip(): v for k, v in FALLBACK_FA.items()}

MISSING_MENU_FA = {
    "• ابری •": "» به منوی راهنمای ابری خوش آمدید." + PAD,
    "• دیگر •": "» به منوی راهنمای دیگر خوش آمدید." + PAD,
    "• فان/کاربردی •": "» به منوی راهنمای دستورات مفید خوش آمدید." + PAD,
    "• SELF2017m •": "» به منوی راهنمای SELF2017m خوش آمدید." + PAD,
}
EXTRA_TOPICS_FA = {
    "• ابری •": ["• ذخیره •", "• دریافت •", "• حذف •", "• لیست •", "• پاکسازی •", "• پشتیبان •"],
    "• OTHER •": [],
    "• خودکار •": [],
}
CLOUD_FA = {
    "• ذخیره •": "ذخیره فایل در فضای ابری.\n\n» دستور : ابری ذخیره",
    "• دریافت •": "دریافت فایل از فضای ابری.\n\n» دستور : ابری دریافت",
    "• حذف •": "حذف فایل از فضای ابری.\n\n» دستور : ابری حذف",
    "• لیست •": "نمایش لیست فایلهای ذخیرهشده.\n\n» دستور : ابری لیست",
    "• پاکسازی •": "پاکسازی تمام فایلهای ابری.\n\n» دستور : ابری پاکسازی",
    "• پشتیبان •": "تهیه پشتیبان از تنظیمات.\n\n» دستور : ابری پشتیبان",
}
OTHER_FA = {
    "• ریلم •": "چت مقصد خروجی قابلیتها.\n\n» دستور : ریلم",
    "• زبان •": "تنظیم زبان ترجمه.\n\n» دستور : زبان",
    "• ترجمه •": "ترجمه متن.\n\n» دستور : ترجمه",
    "• بگو •": "ارسال متن بصورت ناشناس.\n\n» دستور : بگو",
    "• کارت •": "شماره کارت.\n\n» دستور : کارت",
    "• ماشین حساب •": "ماشین حساب.\n\n» دستور : ماشین حساب",
    "• خواندن همه •": "خواندن تمام پیامها.\n\n» دستور : خواندن همه",
    "• اسپم •": "اسپم کنترلشده.\n\n» دستور : اسپم",
}
ARZ_HELP_FA = (
    "این دستور لیست و قیمت ارز ها رو نمایش میده.\n» دستور : ارز\n\n"
    "┃→→→→→→→→→→→→→→→┃\n\n"
    "اگر جلوی این دستور نماد یک ارز دیجیتال رو قرار بدید اطلاعات اون ارز رو همراه با یک نمودار براتون ارسال میکنه.\n» دستور : کریپتو\n\n"
    "اگر جلوی دستور هیچ نمادی وارد نکنید ، یک لیست از ارز های دیجیتال معروف همراه با قیمت هاشون براتون ارسال میشه.\n\n"
    "┃→→→→→→→→→→→→→→→┃\n\n"
    "اگر این حالت رو فعال کنید ، حالتی مثل ماشین حساب ارز و ارز دیجیتال برای شما فعال میشه که هم قیمت دلاری هم ریالی رو براتون ارسال میکنه.\n"
    "فعال کردن : کریپتو روشن\nغیرفعال کردن : کریپتو خاموش\n\n"
    "لیست ارز هایی که میتونید قیمتش رو دریافت کنید:\n"
    "( usdt-btc-ton-not-dogs-doge-eth-ada-xrp-shib-matic-hmstr-major-sol )\n\n"
    "نماد فارسی هم قابل استفاده هست :\n"
    "( تتر - بیت - تون - نات - داگز - دوج - اتریوم - کاردانو - ریپل - ترون - شیبا - ماتیک - همستر - میجر - سولانا )\n\n"
    "همچنین ارز های غیر دیجیتال :\n( usd-eur-gbp-cad-aed-try )\n( دلار - یورو - پوند - دلار کانادا - درهم - لیر )\n\n"
    "┃→→→→→→→→→→→→→→→┃\n\n"
    "قسمت ماشین حساب این حالت :\n\n"
    "کافیه جلوی ارز مد نظرتون عدد برارید، مثلا : trx 75 , 100 تون , aed 350 , 100 دلار\n\n"
    "┃→→→→→→→→→→→→→→→┃\n\n"
    "بعد از فعال کردن حالت کریپتو ، در صورتی که مسائل ریاضی رو به صورت ساده داخل چت ارسال کنید سلف براتون حل میکنه.\n\n"
    "مثلا اگر داخل چت بزنید 45+45 ، سلف حساب میکنه و براتون میفرسته و دیگه نیازی نیست از دستور حساب استفاده کنید.\n\n"
    "برای جمع : +\nتفریق : -\nضرب : *\nتقسیم : /\n\n"
    "همچنین زمانی که یک مسئله رو ارسال کردید سلف حل کرد میتونید دوباره روی اون ریپلی بزنید و ادامه بدید مثلا من میزنم: 4+4\n"
    "و سلف بهم پاسخ میده ، حالا میتونم روی همون پیام قبل ریپلی کنم : +8\nسلف جواب 8 رو جمع میکنه با پاسخ مسئله قبل"
)
JOIN_HELP_FA = (
    "اگر شما این دستور رو ، روی پیام های جوین اجباری بزنید ( جوین اجباری دکمه دار ) ، سلف عضو کانال هایی که توی اون دکمه ها هست میشه و نتیجه رو به شما نمایش میده. ( این حالت برای پیوی ربات هایی که عضویت اجباری دارند هست.) - ریپلی کنید روی پیام.\n"
    "» دستور : عضویت همه\n\n"
    "┃→→→→→→→→→→→→→→→┃\n\n"
    "دستور دیگری که همانند مورد بالا هست با این تفاوت که این دستور بعد از عضو شدن توی کانال ها ، دکمه ای که حالت کلیک کردنی داره رو میزنه و بعد از اون از کانال ها خارج میشه.\n"
    "» دستور : عضویت و خروج"
)
FUN_FA = {
    "• تقویم •": "تقویم سال جاری (تصویر) + تاریخ و ساعت.\n\n» دستور : تقویم",
    "• زمان •": "ساعت و تاریخ شمسی/میلادی/UTC و مناسبت‌های امروز.\n\n» دستور : زمان\n» ساعت شهر : زمان Tokyo",
    "• اذان •": "اوقات شرعی شهر.\n\n» دستور : اذان نام‌شهر",
    "• تلویزیون •": "لیست کانال‌های تلویزیون از تله‌ویبین.\n\n» دستور : تلویزیون",
    "• فوتبال •": "جدول و نتایج لیگ‌های فوتبال.\n\n» دستور : فوتبال",
    "• ارز و کریپتو •": ARZ_HELP_FA,
    "• Vmess/Vless •": "دریافت کانفیگ Vmess/Vless.\n\n» دستور : vmess",
    "• دامنه,آیپی •": "بررسی دامنه و IP.\n\n» دستور : دامنه",
    "• پروکسی •": "پروکسی تلگرام.\n\n» دستور : پروکسی",
    "• ارسال پیام •": "ارسال پیام به کاربر.\n\n» دستور : پیام به",
    "• کپی محتوا •": "کپی محتوای پیام ریپلای‌شده.\n\n» دستور : کپی محتوا",
    "• چکر •": "چک کردن یوزرنیم.\n\n» دستور : چکر",
    "• دیجی کالا •": "اطلاعات محصول دیجی‌کالا.\n\n» دستور : دیجی کالا لینک",
    "• گوگل پلی •": "اطلاعات برنامه در گوگل پلی.\n\n» دستور : گوگل پلی نام",
    "• مورس •": "تبدیل متن به مورس.\n\n» دستور : مورس",
    "• به حروف •": "تبدیل عدد به حروف.\n\n» دستور : به حروف 1250",
    "• جوین و خروج •": JOIN_HELP_FA,
    "• فال •": "فال حافظ.\n\n» دستور : فال",
    "• چت جی پی تی •": "چت با هوش مصنوعی.\n\n» دستور : چت جی پی تی متن",
    "• جوک •": "دریافت جوک:\n» دستور : جوک",
}
# ردیف‌ها دقیقاً مثل اسکرین‌شات ۱۵۷ (راست‌به‌چپ؛ عنصر اول سمت راست)
FUN_ROWS_FA = [
    ["• تقویم •", "• زمان •"], ["• اذان •"], ["• تلویزیون •", "• فوتبال •"], ["• ارز و کریپتو •"],
    ["• Vmess/Vless •", "• دامنه,آیپی •"], ["• پروکسی •"], ["• ارسال پیام •", "• کپی محتوا •"], ["• چکر •"],
    ["• دیجی کالا •", "• گوگل پلی •"], ["• مورس •"], ["• به حروف •", "• جوین و خروج •"], ["• فال •"],
    ["• چت جی پی تی •", "• جوک •"], ["• بازگشت •"],
]
SELF_FA = {
    "• درباره •": "این سلف بر پایه الگوی پنل و راهنمای SELF2017m پیادهسازی شده.\nدستور اصلی: پنل | راهنما",
}

# ───────────────────────── ترجمه انگلیسی ─────────────────────────
LABEL_EN = {
"• تنظیمات •":"• Settings •","• مدیریت •":"• Management •","• پروفایل •":"• Profile •","• گروه •":"• Group •",
"• پیوی •":"• Private Chat •","• پاسخ سریع •":"• Quick Replies •","• دشمن •":"• Enemy •","• تغییر •":"• Convert •",
"• خودکار •":"• Automatic •","• جست\u200cوجو •":"• Search •","• دانلود •":"• Download •","• متغییر ها •":"• Variables •",
"• ابری •":"• Cloud •","•OTHER•":"• Other •","• ویرایش •":"• Edit •","• فان/کاربردی •":"• Fun / Utility •",
"• SELF2017m •":"• SELF2017m •","• بازگشت •":"• Back •","• بستن •":"• Close •",
"• سلف •":"• Selfbot •","• پوکر •":"• Poker •","• ذخیره •":"• Save •","• تایپینگ •":"• Typing •","• اکشن •":"• Action •",
"• خواندن واکنش •":"• Read Reaction •","• تیک •":"• Tick •","• تگ •":"• Tag •","• هشتگ •":"• Hashtag •",
"• ترجمه •":"• Translate •","• امضا •":"• Signature •","• تایید خودکار •":"• Auto Approve •","• انتی لاگین •":"• Anti Login •",
"• اموجی •":"• Emoji •","• منوی سریع •":"• Quick Menu •","• قالب بندی •":"• Formatting •","• ری اکشن •":"• Reaction •",
"• انقضا •":"• Expiry •","• کانال •":"• Channel •","• ریست •":"• Reset •","• حذف •":"• Delete •","• درباره •":"• About •",
"• مخاطب •":"• Contacts •","• پنل ها •":"• Panels •","• ارسال پیام •":"• Send Message •","• بلاک •":"• Block •",
"• حالت ربات •":"• Bot Mode •","• لیست سفید •":"• Whitelist •","• لیست سیاه •":"• Blacklist •","• واکنش •":"• Reaction •",
"• علامت •":"• Mark •","• کامنت •":"• Comment •","• لیست درخواست •":"• Request List •","• لیست عضویت •":"• Join List •",
"• لیست خروج •":"• Leave List •","• تایید درخواست ها •":"• Approve Requests •","• نظارت •":"• Watch •",
"• ذخیره خواندن •":"• Save Read •","• ذخیره استوری •":"• Save Story •","• تایمر •":"• Timer •","• زمان •":"• Time •",
"• پیام •":"• Message •","• بیوگرافی •":"• Biography •","• اسم •":"• Name •","• موزیک تصادفی •":"• Random Music •",
"• وضعیت •":"• Status •","• زمان در وضعیت •":"• Time in Status •","• فونت •":"• Font •","• آنلاین •":"• Online •",
"• عنوان •":"• Title •","• کانال تصادفی •":"• Random Channel •","• افزودن پروفایل •":"• Add Profile •",
"• حذف پروفایل •":"• Delete Profile •","• پروفایل من •":"• My Profile •","• تنظیم اسم •":"• Set Name •",
"• تنظیم بیو •":"• Set Bio •","• پروفایل بقیه •":"• Other Profiles •","• تنظیم نام کاربری •":"• Set Username •",
"• تنظیم وضعیت •":"• Set Status •","• قفل پین •":"• Lock Pin •","• قفل عکس چت •":"• Lock Chat Photo •",
"• قفل عنوان •":"• Lock Title •","• خروج خودکار •":"• Auto Leave •","• سکوت •":"• Silence •","• دعوت •":"• Invite •",
"• پین •":"• Pin •","•其他•":"• Other •","• پاکسازی •":"• Clean Up •","• پاکسازی کلمه •":"• Clean Word •",
"• پاکسازی BETWEEN •":"• Clean Between •","• پاکسازی بین •":"• Clean Between •","• عضویت •":"• Membership •",
"• فیلتر •":"• Filter •","• مجاز •":"• Allowed •","• حالت آرام •":"• Calm Mode •","• اخراج •":"• Kick •",
"• سکوت کاربر •":"• Mute User •","• خوش آمدگویی •":"• Welcome •","• بن آل •":"• Ban All •","• ویس چت •":"• Voice Chat •",
"• منشی •":"• Secretary •","• تولد •":"• Birthday •","• حالت بلاک •":"• Block Mode •","• ذخیره حذف •":"• Save Deleted •",
"• ذخیره زماندار •":"• Scheduled Save •","• عضویت اجباری •":"• Mandatory Join •","• حالت محافظت •":"• Protection Mode •",
"• فیلتر پیوی •":"• DM Filter •","• مدیریت •":"• Manage •","• تنظیمات •":"• Settings •","• آماده •":"• Ready •",
"• دریافت •":"• Get •","• دشمن •":"• Enemy •","• فحش •":"• Insult •","• زمان دشمن •":"• Enemy Time •",
"• حذف پیام دشمن •":"• Delete Enemy Message •","• ویرایش کاور •":"• Edit Cover •","• دریافت کاور •":"• Get Cover •",
"• حذف زمینه •":"• Remove Background •","• تعویض اسم •":"• Rename •","• تعویض زمان •":"• Change Time •",
"• تصویر •":"• Image •","• گیف •":"• GIF •","• استیکر •":"• Sticker •","• فایل •":"• File •","• ویس •":"• Voice •",
"• موسیقی •":"• Music •","• تبدیل تاریخ •":"• Convert Date •","• استخراج •":"• Extract •","• Qr Code •":"• QR Code •",
"• ویدئو سلفی •":"• Selfie Video •","• ویدئو •":"• Video •","• عشق •":"• Love •","• هشدار •":"• Warning •",
"• بنر •":"• Banner •","• خودکار •":"• Auto •","• حذف زماندار •":"• Timed Delete •","• آهنگ •":"• Song •",
"• ویکیپدیا •":"• Wikipedia •","• گوگل •":"• Google •","• عادی •":"• Normal •","• همگانی •":"• Global •",
"• استوری تلگرام •":"• Telegram Story •","• لینک مستقیم •":"• Direct Link •","• گیت •":"• Git •",
"• منطقه زمانی •":"• Timezone •","• درباره کاربر •":"• About User •","• قلب •":"• Heart •","• عدد رندوم •":"• Random Number •",
"• مقام •":"• Rank •","• محافظت •":"• Protection •","• OTHERX•":"• Other •","• زبان •":"• Language •",
"• بگو •":"• Say •","• کارت •":"• Card •","• ماشین حساب •":"• Calculator •","• خواندن همه •":"• Read All •",
"• اسپم •":"• Spam •","• متن •":"• Text •","• واترمارک •":"• Watermark •","• تقویم •":"• Calendar •",
"• اذان •":"• Prayer Times •","• فوتبال •":"• Football •","• ارز و کریپتو •":"• Crypto & Currency •",
"• دامنه,آیپی •":"• Domain / IP •","• پروکسی •":"• Proxy •","• چکر •":"• Username Checker •","• مورس •":"• Morse •",
"• جوک •":"• Joke •","• چت جی پی تی •":"• ChatGPT •","• --- •":"• --- •",
}
LABEL_EN["• OTHER •"] = "• Other •"
LABEL_EN["• OTHERX•"] = "• Other •"
LABEL_EN["• Other •"] = "• Other •"
LABEL_EN["• پاکسازی BETWEEN •"] = "• Clean Between •"

def en_label(label: str) -> str:
    if label in LABEL_EN:
        return LABEL_EN[label]
    key = label.replace("\u200c", "")
    if key in LABEL_EN:
        return LABEL_EN[key]
    if "• OTHER •" in label or "دیگر" in label:
        return "• " + label.strip("• ").replace("دیگر", "Other") + " •"
    return "• " + label.strip("• ") + " •"

# English descriptions for every help topic. The key is the normalized Persian
# label (spaces, ZWNJ and bullets removed) so it works with the bilingual guide.
EN_DESC = {
    "سلف": "Turn your self-bot on or off in a single chat or everywhere.",
    "پوکر": "When a user sends the 😐 emoji, your account sends the same emoji back.",
    "ذخیره": "Save messages from chats, private messages, profile photos and tags to a destination chat (realm).",
    "تایپینگ": "Show a typing indicator when someone chats while the option is active.",
    "اکشن": "Mirror the other person's action (uploading video, recording voice, etc.).",
    "خواندنواکنش": "Automatically mark reaction notifications as read.",
    "تیک": "Mark incoming chats as read so you don't receive new-message notifications.",
    "تگ": "Silently mark mentions as read so you are not notified.",
    "هشتگ": "Edit your outgoing messages into hashtags.",
    "ترجمه": "Translate incoming messages to your realm, or translate your own outgoing messages.",
    "امضا": "Append your signature to the end of every message you send.",
    "تاییدخودکار": "Automatically approve group/channel join requests.",
    "انتیلاگین": "Invalidate Telegram login codes by forwarding them to a private realm.",
    "اموجی": "Add a chosen emoji or text around your outgoing messages (shape mode).",
    "منویسریع": "Quick command menu: .منو, .پنل and .راهنما.",
    "قالببندی": "Format outgoing messages: bold, italic, strike, underline, code, spoiler and fonts.",
    "ریاکشن": "Automatically react to every incoming message.",
    "انقضا": "Show the remaining time on your subscription.",
    "کانال": "Create, register and manage a channel; forward/copy posts and set a footer.",
    "ریست": "Erase all data stored by the self-bot (irreversible).",
    "حذف": "Delete a message with reply, or delete several messages from a user.",
    "درباره": "Show numeric IDs and information about users, groups and messages.",
    "مخاطب": "Save a shared contact, or share your own phone number.",
    "پنلها": "Open the button panel, user panel or list the stored lists.",
    "ارسالپیام": "Send a private message to a user by reply or numeric ID.",
    "بلاک": "Block, unblock and clear the block list.",
    "پیام": "Auto-reply to specific users with a random message every 5 minutes.",
    "حالتربات": "Send realm output through your own bot using an API token.",
    "لیستسفید": "Whitelisted users can chat even when group silence is active.",
    "لیستسیاه": "The self-bot never replies to blacklisted users.",
    "واکنش": "React automatically to a user's messages (reply or global).",
    "علامت": "Set a prefix before self-bot commands to avoid conflicts with other bots.",
    "کامنت": "Send comments as reactions (may be sensitive for your account).",
    "لینستدرخواست": "List pending join requests.",
    "لیستعضویت": "List users who joined the group recently.",
    "لیستخروج": "List users who left the group recently.",
    "تاییددرخواستها": "Approve all pending join requests.",
    "نظارت": "Watch a user: profile changes, online status, read receipts, typing, name changes and group joins.",
    "ذخیرهخواندن": "Get a notification when someone reads your messages.",
    "ذخیرهاستوری": "Automatically download and save contacts' stories.",
    "تایمر": "Elapsed-time timer with variables such as TIMERMIN(name).",
    "زمان": "Countdown to a date with variables such as UNTILDAY(name).",
    "بیوگرافی": "Rotate several bios with time/date variables.",
    "اسم": "Rotate several names with time/date variables.",
    "موزیکتصادفی": "Pick a random profile song every 5 minutes.",
    "وضعیت": "Set premium status emojis.",
    "زماندروضعیت": "Show a live clock on the status emoji every minute (premium only).",
    "فونت": "Choose the clock/name font.",
    "آنلاین": "Always appear online.",
    "عنوان": "Rotate the supergroup title (owner only).",
    "کانالتصادفی": "Rotate your personal channel every 15 minutes.",
    "افزودنپروفیل": "Add a replied photo or song to your profile.",
    "حذفرپروفیل": "Remove one or all saved profiles.",
    "پروفایلمن": "Share your own ID, name, phone, profile, channels and stats.",
    "تنظیماسم": "Set your account name.",
    "تنظیمبیو": "Set your account bio.",
    "پروفایلبقیه": "Copy another user's profile (take a backup first).",
    "تنظیمنامکاربری": "Change your username.",
    "تنظیموضعیت": "Set your status emoji (premium only).",
    "قفلقپین": "Lock pinned messages (admin only).",
    "قفلعکسچت": "Lock the group chat photo.",
    "قفلعنوان": "Lock the group title.",
    "خروجخودکار": "Clean up or announce users who leave the group.",
    "سکوت": "Silence a group or a specific user.",
    "تگ": "Tag group members automatically.",
    "دعوت": "Send the group invite link.",
    "پین": "Pin a message by reply.",
    "دیگر": "Other group/private-chat settings.",
    "پاکسازی": "Clean up messages in a group or private chat.",
    "پاکسازیکلمه": "Delete messages containing a specific word.",
    "پاکسازیدین": "Delete messages between two time points.",
    "عضویت": "Set mandatory channel membership.",
    "فیلتر": "Filter specific words and content.",
    "مجاز": "Exempt allowed users from filters.",
    "حالتآرام": "Put the group into calm mode to reduce spam.",
    "اخراج": "Kick a user from the group.",
    "سکوتکاربر": "Mute a specific user in the group.",
    "خوشآمدگویی": "Send an automatic welcome message to new members.",
    "بنآل": "Ban all members (use with care).",
    "ویسچت": "Join or leave a group voice chat.",
    "منشی": "Auto-reply service for private messages, with smart and offline modes.",
    "تولد": "Send birthday greetings on the configured day.",
    "حالتبلاک": "Automatically block new users who never chatted with you.",
    "سکوتپیوی": "Lock all private chats or just the current one.",
    "ذخیرهحذف": "Save deleted messages from the last 30 days.",
    "ذخیرهزماندار": "Save timed photos and videos.",
    "عضویتاجباری": "Require users to join a chat before they can DM you.",
    "حالتحافظت": "Anti-spam protection for private chats (mute or block after N messages).",
    "فیلترپیوی": "Filter words in private messages.",
    "مدیریت": "Add, remove and list quick replies.",
    "تنظیمات": "Quick-reply settings: disable replies and set the delay.",
    "آماده": "Ready-made quick replies.",
    "دریافت": "Inspect how a quick reply is stored.",
    "دشمن": "Reply with insults when a specific user messages (use with care).",
    "دوستدشمن": "Same structure for 'friend of enemy'.",
    "پاکسازی": "Remove a user from all enemy modes.",
    "ویرایشکاور": "Edit your profile cover.",
    "دریافتکاور": "Download a user's profile cover.",
    "حذفزمینه": "Remove the background from an image.",
    "تعویضاسم": "Rename a file.",
    "تعویضزمان": "Change a file's timestamp.",
    "تصویر": "Edit or convert images.",
    "گیف": "Create a GIF from an image or video.",
    "استیکر": "Convert an image to a sticker.",
    "فایل": "Convert content into a file.",
    "ویس": "Convert text or a file into a voice message.",
    "موسیقی": "Edit music tags and cut songs.",
    "تبدیلتاریخ": "Convert between Gregorian and Jalali dates.",
    "استخراج": "Extract archive contents or generate a QR code.",
    "qrcode": "Generate a QR code.",
    "ویدئوسلفی": "Make a selfie-style video.",
    "ویدئو": "Edit, convert and cut videos.",
    "عشق": "Send a daily midnight message to selected users.",
    "هشدار": "Send a daily reminder at a set time.",
    "بنر": "Broadcast a banner to selected chats (minimum 5 minutes).",
    "خودکار": "Send a message periodically with a fixed or random interval.",
    "درباره": "Auto-update a channel/group bio with variables.",
    "حذفزماندار": "Delete your own messages after a few minutes.",
    "آهنگ": "Search or download music.",
    "ویدئو": "Search or download videos.",
    "ازطرف": "Search through external bots (@melobot, @imdb, @bing).",
    "ویکیپدیا": "Look up a Wikipedia article.",
    "گوگل": "Search Google.",
    "---": "Search across all chats.",
    "عادی": "Count how often a word appears in a chat.",
    "همگانی": "Global search across all chats.",
    "استوریتلگرام": "Download Telegram stories.",
    "لینکمستقیم": "Download a file from a direct URL (up to 200 MB).",
    "گیت": "Download a GitHub repository.",
    "زمان": "Time and date variables.",
    "منطقهزمانی": "Timezone configuration.",
    "دربارهکاربر": "User information variables.",
    "قلب": "Random colored heart variable.",
    "عدد رندوم": "Random number variable.",
    "رندوم": "Random number variable.",
    "مقام": "User rank in a group.",
    "محافظت": "Remaining messages before protection kicks in.",
    "ابری": "Cloud storage for named content.",
    "ریلم": "Destination chat for feature output.",
    "زبان": "Translation language.",
    "بگو": "Send an anonymous message.",
    "کارت": "Show the donation card.",
    "ماشینحاسب": "Calculator.",
    "خواندنهمه": "Mark all messages as read.",
    "اسپم": "Controlled spam (use with care).",
    "موسیقی": "Edit music tags.",
    "متن": "Edit text: replace or reverse.",
    "واترمارک": "Add a watermark (in development).",
    "تقویم": "Show the calendar.",
    "اذان": "Prayer times.",
    "فوتبال": "Football results.",
    "ارزوکریپتو": "Currency and crypto prices.",
    "دامنه,آیپی": "Check a domain or IP address.",
    "پروکسی": "Get a Telegram proxy.",
    "چکر": "Check a username.",
    "مورس": "Convert text to Morse code.",
    "جوک": "Get a joke.",
    "چتجیپیتی": "Chat with AI.",
    "درباره": "About this self-bot, built on the SELF2017m panel and guide pattern.",
}

# Persian command words -> English, used to translate the "» Command : ..." lines.
EN_WORDS = (
    ("خاموش کردن همگانی", "Turn off globally"), ("روشن کردن همگانی", "Turn on globally"),
    ("خاموش کردن", "Turn off"), ("روشن کردن", "Turn on"), ("فعال سازی", "Enable"),
    ("غیرفعال سازی", "Disable"), ("تنظیمات", "settings"), ("تنظیم کردن", "Set"), ("تنظیم", "Set"),
    ("افزودن", "Add"), ("حذف", "Remove"), ("نمایش", "Show"), ("پاکسازی", "Clear"),
    ("دریافت", "Get"), ("استخراج", "Extract"), ("دستور", "Command"), ("متغیر", "Variable"),
    (" همگانی", " globally"), ("همگانی", "global"), (" همها", "s"), (" ها", "s"), ("همه", "all"), ("گروه", "group"), ("پیوی", "DM"),
    ("کانال", "channel"), ("چت", "chat"), ("پیام", "message"), ("کاربر", "user"),
    ("زمان", "time"), ("متن", "text"), ("ریلم", "realm"), ("روشن", "on"),
    ("خاموش", "off"), ("برای", "for"), ("با ریپلای", "by reply"), 
)

def en_body(label: str, fa: str | None) -> str:
    """Build a readable English body from the (now corrected) Persian guide data."""
    key = fa or ""
    el = en_label(label).strip("• ")
    norm = "".join(c for c in label.replace("\u200c", "") if c not in "• ").strip()
    desc = EN_DESC.get(norm) or EN_DESC.get(el) or f"Use this feature: {el}."
    out = [desc]
    saw_cmd = False
    for raw in key.splitlines():
        line = raw.strip()
        if not line or line.startswith("ا ⇜"):
            continue
        if line.startswith("⚠️") or line.startswith("(⚠️)"):
            out.append("(⚠️) Using this feature may be sensitive to your account.")
            continue
        if line.startswith("»"):
            body = line[1:].strip()
            for fa_w, en_w in EN_WORDS:
                body = body.replace(fa_w, en_w)
            out.append("» " + body)
            saw_cmd = True
    if not saw_cmd:
        out.append("Type `.راهنما` in chat for the full Persian command list.")
    return "\n".join(out)

# ───────────────────────── ساختار نهایی ─────────────────────────
def _norm_label(x):
    return x.replace("\u200c", "").strip()

def get_categories():
    cats = []
    for c in _DATA["categories"]:
        label = c["label"]
        topics = []
        for t in c["topics"]:
            tl = t["label"]
            msg = t.get("msg") or FALLBACK_FA.get(_norm_label(tl)) or FALLBACK_FA.get(tl) or f"دستور مربوط به {tl.strip('• ')}."
            topics.append({"label": tl, "msg": msg})
        msg = c.get("msg")
        rows = c.get("rows")
        if not msg:
            title = label.strip("• ")
            if label in MISSING_MENU_FA:
                msg = MISSING_MENU_FA[label]
            else:
                msg = f"» به منوی راهنمای {title} خوش آمدید." + PAD
        if not rows:
            if label == "• ابری •":
                topics = [{"label": k, "msg": v} for k, v in CLOUD_FA.items()]
            elif label == "• OTHER •" or label == "• دیگر •":
                topics = [{"label": k, "msg": v} for k, v in OTHER_FA.items()]
            elif label == "• فان/کاربردی •":
                topics = [{"label": k, "msg": v} for k, v in FUN_FA.items()]
            elif label == "• SELF2017m •":
                topics = [{"label": k, "msg": v} for k, v in SELF_FA.items()]
            from telethon import Button  # only used to count columns; kept lazy
            rows = [[t["label"] for t in topics[i:i+2]] for i in range(0, len(topics), 2)] + [["• بازگشت •"]]
        if label == "• فان/کاربردی •":  # همیشه مطابق اسکرین‌شات مرجع (JSON قدیمی را نادیده بگیر)
            topics = [{"label": k, "msg": v} for k, v in FUN_FA.items()]
            rows = [list(r) for r in FUN_ROWS_FA]
        cats.append({"label": label, "msg": msg, "rows": rows, "topics": topics})
    return cats

CATEGORIES = None
def categories():
    global CATEGORIES
    if CATEGORIES is None:
        CATEGORIES = get_categories()
    return CATEGORIES

def home_rows():
    return FA_HOME_ROWS

def home_msg():
    return FA_HOME_MSG

def lang_rows():
    return LANG_ROWS

def lang_msg():
    return LANG_MSG

def fa_category(i):
    c = categories()[i]
    labels = [x for row in c["rows"] for x in row]
    return c["msg"], labels

def fa_topic(i, j):
    c = categories()[i]
    t = c["topics"][j]
    return t["msg"]

def en_home_rows():
    return [[en_label(x) for x in row] for row in FA_HOME_ROWS]

def en_home_msg():
    return ("Welcome to the English command guide.\nPlease choose a section:\n"
            + PAD)

def en_category(i):
    c = categories()[i]
    labels = [en_label(x) for row in c["rows"] for x in row if x not in ("• بازگشت •", "• بستن •")]
    msg = f"Welcome to the {en_label(c['label']).strip('• ')} help menu.\n" + PAD
    return msg, labels

def en_topic(i, j):
    c = categories()[i]
    t = c["topics"][j]
    return en_body(t["label"], t.get("msg"))

# ───────────────────────── دکمهها (برچسب + callback data) ─────────────────────────
def _idx_by_label(cats, label):
    n = _norm_label(label)
    for i, c in enumerate(cats):
        if _norm_label(c["label"]) == n:
            return i
    return None

def lang_buttons():
    return [[("• English 🇬🇧 •", "h:en"), ("• فارسی 🇮🇷 •", "h:home")],
            [("• Close / بستن •", "x")]]

def fa_home_buttons():
    cats = categories()
    rows = []
    for row in FA_HOME_ROWS:
        erow = []
        for lab in row:
            if lab == "• بازگشت •":
                erow.append((lab, "h:lang"))
            elif lab == "• بستن •":
                erow.append((lab, "x"))
            else:
                i = _idx_by_label(cats, lab)
                erow.append((lab, f"h:c:{i}" if i is not None else "h:home"))
        rows.append(erow)
    return rows

def fa_category_buttons(i):
    c = categories()[i]
    rows = []
    for row in c["rows"]:
        erow = []
        for lab in row:
            if lab == "• بازگشت •":
                erow.append((lab, "h:home"))
            elif lab == "• بستن •":
                erow.append((lab, "x"))
            else:
                try:
                    j = next(k for k, t in enumerate(c["topics"]) if t["label"] == lab)
                except StopIteration:
                    j = 0
                erow.append((lab, f"h:t:{i}:{j}"))
        rows.append(erow)
    return rows

def fa_topic_buttons(i):
    return [[("• بازگشت •", f"h:c:{i}"), ("• بستن •", "x")]]

def en_home_buttons():
    cats = categories()
    rows = []
    for row in FA_HOME_ROWS:
        erow = []
        for lab in row:
            if lab == "• بازگشت •":
                erow.append(("• Back •", "h:lang"))
            elif lab == "• بستن •":
                erow.append(("• Close •", "x"))
            else:
                i = _idx_by_label(cats, lab)
                erow.append((en_label(lab), f"h:ec:{i}" if i is not None else "h:en"))
        rows.append(erow)
    return rows

def en_category_buttons(i):
    c = categories()[i]
    rows = []
    for row in c["rows"]:
        erow = []
        for lab in row:
            if lab == "• بازگشت •":
                erow.append(("• Back •", "h:en"))
            elif lab == "• بستن •":
                erow.append(("• Close •", "x"))
            else:
                try:
                    j = next(k for k, t in enumerate(c["topics"]) if t["label"] == lab)
                except StopIteration:
                    j = 0
                erow.append((en_label(lab), f"h:et:{i}:{j}"))
        rows.append(erow)
    return rows

def en_topic_buttons(i):
    return [[("• Back •", f"h:ec:{i}"), ("• Close •", "x")]]


# ───────────────────────── نمایش دستورها با فونت مونو (کپی با لمس) ─────────────────────────
# هر دستور در متن راهنما با MessageEntityCode مشخص میشود تا Telegram هنگام لمس
# روی آن گزینهٔ «کپی» بدهد. همچنین علامت نقطهٔ قدیمی قبل دستورها حذف میشود.

def _u16(s: str) -> int:
    """طول رشته بر حسب واحدهای UTF-16 (مبنای offset در Telegram entities)."""
    return len((s or "").encode("utf-16-le")) // 2


def strip_cmd_dots(text: str) -> str:
    """حذف نقطهٔ قبل از دستورها (تمام دستورات بدون نقطه باشند)."""
    if not text:
        return text
    return re.sub(r"(?<![\w/@.])[.](?=[\u0600-\u06FFA-Za-z])", "", str(text))


def command_entities(text: str):
    """ entities مونو برای قسمتهایی که دستور هستند (بعد از «:» یا داخل بک تیک)."""
    entities = []
    if MessageEntityCode is None:
        return entities
    off = 0
    for raw in (text or "").split("\n"):
        line = raw
        spans = []
        # متن داخل بک تیک
        for m in re.finditer(r"`([^`]+)`", line):
            spans.append((m.start(1), m.end(1)))
        # متن بعد از دونقطه: «» برچسب : دستور«»
        colon = max(line.rfind(":"), line.rfind("\uff1a"))
        if colon >= 0:
            tail = line[colon + 1:]
            # فقط قسمتی که شبیه دستور است مونو شود (نه توضیحات معمولی)
            looks_like_cmd = (line.lstrip().startswith("»") or "<" in tail
                              or "/" in tail or re.search(r"\b(روشن|خاموش|همگانی)\b", tail))
            if looks_like_cmd:
                lead = len(tail) - len(tail.lstrip())
                s = colon + 1 + lead
                e = len(line.rstrip())
                if e > s:
                    spans.append((s, e))
        spans.sort()
        merged = []
        for s, e in spans:
            if merged and s <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], e))
            else:
                merged.append((s, e))
        for s, e in merged:
            seg = line[s:e]
            if not seg:
                continue
            entities.append(MessageEntityCode(
                offset=off + _u16(line[:s]), length=_u16(seg)))
        off += _u16(line) + 1
    return entities


def render(text: str):
    """برگرداندن (متن بدون نقطه، entities مونو) برای ارسال در پنل."""
    clean = strip_cmd_dots(text)
    return clean, command_entities(clean)
