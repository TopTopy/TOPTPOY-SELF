# CHANGELOG v20 — Node + WebPanel + Persistent file_id

## تغییرات اصلی

### 1. file_id دائمی برای عکس/GIF پنل
- `modules/anime_media.py` حالا ارجاع Document تلگرام را روی دیسک (`data/anime_gifs/tg_media_index.json`) ذخیره می‌کند.
- بعد از ری‌استارت، بدون آپلود مجدد از همان file_id استفاده می‌شود.
- تابع `clear_persisted_media()` برای پاک‌کردن کش اضافه شد.

### 2. سیستم Node (الهام از TOPTPOY)
- `cluster_db.py` — لایه KV مشترک (SQLite پیش‌فرض، PostgreSQL با `DATABASE_URL`)
- `cluster.py` — تخصیص نود، ضربان قلب، failover، رمزنگاری نشست (اختیاری با `HOST_KEY`)
- `node.py` / `node1.py` — اجرای سلف‌های تخصیص‌یافته با ظرفیت (`NODE_CAPACITY`)
- اجرا: `NODE_ID=1 python node.py`

### 3. وب‌پنل کامل
- `webpanel.py` — Flask
  - `/login` ورود با کد ۱۵ دقیقه‌ای
  - `/` داشبورد کاربر (وضعیت، نود، انقضا)
  - `/admin/login` + `/admin` داشبورد ادمین (نودها + کاربران)
- دکمه «🌐 وب‌پنل من» در منوی ربات مدیریت (وقتی `PANEL_URL` یا `PANEL_PORT` ست باشد)
- شروع خودکار وب‌پنل از `bot_manager` با `ENABLE_WEBPANEL=1` یا `PANEL_PORT`

## متغیرهای محیطی جدید
| متغیر | توضیح |
|---|---|
| `NODE_ID` | شناسه نود (پیش‌فرض ۱) |
| `NODE_CAPACITY` | ظرفیت هر نود (پیش‌فرض ۱۵) |
| `PANEL_PORT` / `PORT` | پورت وب‌پنل (پیش‌فرض ۸۰۸۰) |
| `PANEL_URL` | آدرس عمومی وب‌پنل |
| `PANEL_USER` / `PANEL_PASS` | ورود ادمین |
| `PANEL_SECRET` / `HOST_KEY` | کلید HMAC و رمزنگاری |
| `ENABLE_WEBPANEL=1` | اجبار روشن شدن وب‌پنل |
| `DATA_DIR` | مسیر داده (پیش‌فرض `data`) |
| `CLUSTER_DB` | مسیر فایل SQLite (اختیاری) |
| `DATABASE_URL` | PostgreSQL برای چندسرویس |

## وابستگی‌های جدید
- `flask>=3.0`
- `cryptography>=42.0`

## نکات
- حالت فعلی Node هنوز از کلاینت‌های in-process (multisession) استفاده می‌کند؛ معماری برای جداسازی پروسه‌ای آماده است.
- برای استفاده محلی: `ENABLE_WEBPANEL=1 PANEL_PORT=8080` و سپس از دکمه ربات کد بگیرید.
- ادمین: `PANEL_USER=admin PANEL_PASS=yourpass`

## v20.1 — ظاهر پیشرفته وب‌پنل

- قالب‌های HTML جدا (`templates/login.html`, `dashboard.html`, `admin_login.html`, `admin.html`)
- CSS دارک شیشه‌ای با گرادیان بنفش/فیروزه‌ای و فونت Vazirmatn (`static/panel.css`)
- نشانگر زنده (live-dot)، چیپ وضعیت، جدول‌های تمیز، فرم ورود مدرن
- ریسپانسیو موبایل
