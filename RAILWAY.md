# اجرای سلف‌ساز (Wenos-style) روی Railway + PostgreSQL

این سورس از MySQL/هاست اشتراکی به **PostgreSQL** و متغیرهای محیطی Railway مهاجرت داده شده.

## ۱) سرویس‌ها

| سرویس | دستور | توضیح |
|--------|--------|--------|
| **bot** (اصلی) | `python bot.py` | سلف‌ساز |
| **helper** (اختیاری) | `python helper.py` | ربات هلپر (سرویس دوم از همین ریپو) |

برای هلپر: New Service → همان ریپو → Start Command: `python helper.py`

## ۲) PostgreSQL

1. روی پروژه Railway: **Add → Database → PostgreSQL**
2. متغیر `DATABASE_URL` به‌صورت خودکار به سرویس وصل شود
3. یک دیتابیس برای هر دو کافی است (جدول‌های هلپر با پیشوند `helper_` ساخته می‌شوند)

## ۳) متغیرهای محیطی (Variables)

| متغیر | توضیح |
|--------|--------|
| `DATABASE_URL` | از پلاگین Postgres (الزامی) |
| `ADMIN_ID` | آیدی عددی مالک |
| `BOT_TOKEN` | توکن ربات سلف‌ساز |
| `HELPER_BOT_TOKEN` | توکن ربات هلپر |
| `API_ID` / `API_HASH` | از my.telegram.org |
| `CHANNEL_ID` | آیدی کانال بدون @ |
| `HELPER_ID` | یوزرنیم هلپر بدون @ |
| `CARD_NUMBER` / `CARD_NAME` | برای فروش (اختیاری) |
| `DATA_DIR` | پیش‌فرض `/data` — مسیر پایدار سشن‌ها |

## ۴) Volume برای سشن‌ها

فایل‌های `sessions/*.session` روی دیسک هستند. بدون Volume بعد از دیپلوی پاک می‌شوند:

- Mount path: `/data`
- `DATA_DIR=/data`

## ۵) نکته مهم

این سورس برای هر کاربر یک پروسه `self.py` جدا اجرا می‌کند. روی Railway رایگان ممکن است محدودیت CPU/RAM داشته باشید؛ برای تعداد زیاد سلف، منابع بالاتر لازم است.
