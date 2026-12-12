"""Feature switches — single source of truth for the toggle panel."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Feature:
    key: str
    label: str
    emoji: str
    group: str
    default: bool = False
    hint: str = ""


FEATURES: list[Feature] = [
    # --- profile -----------------------------------------------------------
    Feature("clock_bio", "ساعت در بیو", "🕒", "profile", False, "ساعت تهران روی بیو"),
    Feature("clock_name", "ساعت در نام", "🕰", "profile", False, "ساعت روی فامیلی"),
    Feature("jalali_bio", "تاریخ شمسی", "📅", "profile", False, "تاریخ روز روی بیو"),
    Feature("random_bio", "بیو رندوم", "🎲", "profile", False, "هر ۶ ساعت بیو عوض شود"),
    # --- privacy -----------------------------------------------------------
    Feature("antidelete", "ضد حذف", "🛡", "privacy", True, "پیام‌های حذف‌شده را ذخیره کن"),
    Feature("antiedit", "ضد ویرایش", "✏️", "privacy", True, "نسخه قبلی پیام ویرایش‌شده"),
    Feature("pvlock", "قفل پیوی", "🔐", "privacy", False, "قفل چت خصوصی با رمز"),
    Feature("lock_media", "قفل مدیا", "🖼", "privacy", False, "حذف عکس/ویدیو/گیف در پیوی"),
    Feature("lock_link", "قفل لینک", "🔗", "privacy", False, "حذف پیام‌های حاوی لینک در پیوی"),
    Feature("lock_forward", "قفل فوروارد", "↪️", "privacy", False, "حذف پیام‌های فورواردشده در پیوی"),
    Feature("lock_sticker", "قفل استیکر", "🎭", "privacy", False, "حذف استیکر در پیوی"),
    Feature("lock_voice", "قفل ویس", "🎤", "privacy", False, "حذف ویس و ویدیومسیج در پیوی"),
    Feature("lock_file", "قفل فایل", "📎", "privacy", False, "حذف فایل در پیوی"),
    Feature("lock_contact", "قفل مخاطب", "👤", "privacy", False, "حذف مخاطب و لوکیشن در پیوی"),
    Feature("secretary", "منشی", "🤵", "privacy", False, "پاسخ خودکار به پیوی"),
    Feature("antilogin", "آنتی‌لاگین", "🛡", "privacy", False, "فوروارد کد ورود + قطع نشست جدید"),
    Feature("force_join", "عضویت اجباری", "📢", "privacy", False, "اجبار عضویت کانال برای پیوی"),
    # --- presence ----------------------------------------------------------
    Feature("always_online", "همیشه آنلاین", "🟢", "presence", False, "وضعیت آنلاین دائمی"),
    Feature("typing_sim", "شبیه‌سازی تایپ", "⌨️", "presence", False, "قبل از ارسال تایپ کن"),
    Feature("read_receipts", "خواندن خودکار", "👀", "presence", False, "چت‌ها را خوانده کن"),
    # --- automation --------------------------------------------------------
    Feature("sign", "امضای خودکار", "🖊", "automation", False, "امضا زیر پیام‌ها (همه چت‌ها)"),
    Feature("sign_local", "امضا همین چت", "✏️", "automation", False, "امضا فقط در چت‌های ثبت‌شده"),
    Feature("hashtag", "هشتگ خودکار", "#️⃣", "automation", False, "هشتگ به انتهای پیام اضافه شود"),
    Feature("auto_welcome", "خوش‌آمد", "👋", "automation", False, "خوش‌آمد به عضو جدید"),
    Feature("auto_react", "ری‌اکشن خودکار", "❤️", "automation", False, "ری‌اکشن روی پیام‌های مشخص"),
    Feature("first_comment", "کامنت اول", "💬", "automation", False, "اولین کامنت زیر پست کانال"),
    Feature("tabchi", "تبچی", "📣", "automation", False, "ارسال همگانی بنر"),
    # --- meow game ---------------------------------------------------------
    Feature("automeow", "میو خودکار", "🐱", "meow", False, "ارسال خودکار کلمات میو"),
    Feature("autofish", "ماهیگیری خودکار", "🎣", "meow", False, "ماهیگیری و فروش/غذا/یخچال"),
    Feature("autofridge", "یخچال خودکار", "🧊", "meow", False, "پخت و مدیریت یخچال"),
    Feature("autocatch", "نجات خودکار", "🐈", "meow", False, "کلیک آنی روی دکمه نجات گربه"),
    Feature("autobat", "خفاش خودکار", "🦇", "meow", False, "اتوماسیون خفاش بازی"),
    Feature("show_silent", "حالت مخفی", "👁", "meow", False, "عدم نمایش پاسخ دستورات"),
    # --- formatting --------------------------------------------------------
    Feature("fmt_bold", "بولد", "𝐁", "format", False, "پیام‌های خروجی بولد شوند"),
    Feature("fmt_italic", "کج‌نویس", "𝐼", "format", False, "پیام‌های خروجی ایتالیک"),
    Feature("fmt_strike", "خط‌خورده", "S̶", "format", False, "پیام‌های خروجی خط‌خورده"),
    Feature("fmt_underline", "زیرخط", "U̲", "format", False, "پیام‌های خروجی زیرخط"),
    Feature("fmt_code", "کد", "</>", "format", False, "پیام‌های خروجی کد"),
    Feature("fmt_spoiler", "اسپویلر", "▒", "format", False, "پیام‌های خروجی اسپویلر"),
    Feature("fmt_quote", "نقل‌قول", "❝", "format", False, "پیام‌های خروجی نقل‌قول"),
    Feature("fmt_codeblock", "کدبلاک", "```", "format", False, "پیام‌های خروجی کدبلاک"),
    Feature("fmt_emoji_frame", "شکلک", "🤍", "format", False, "قاب ایموجی دور پیام"),
    Feature("fmt_poker", "پوکر", "😐", "format", False, "تکرار ایموجی طرف مقابل"),
    Feature("fmt_global", "قالب همگانی", "🌐", "format", False, "قالب روی همه چت‌ها"),
]

FEATURE_MAP: dict[str, Feature] = {f.key: f for f in FEATURES}
GROUPS = {
    "profile": "پروفایل",
    "privacy": "امنیت و حریم خصوصی",
    "presence": "وضعیت آنلاین",
    "automation": "اتوماسیون",
    "meow": "بازی میویی",
    "format": "قالب‌بندی پیام",
}


def defaults() -> dict[str, bool]:
    return {f.key: f.default for f in FEATURES}
