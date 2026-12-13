# اجرای MeowAce روی Railway (یک سرویس)

## ۱) ساخت سرویس
1. برو [railway.app](https://railway.app) → **New Project**
2. **Deploy from GitHub** → ریپوی `TopTopy/TOPTPOY-SELF`
3. یک سرویس ساخته می‌شود (همین یک سرویس کافی است)


## سشن پایدار در PostgreSQL (لایه اصلی مثل Onyx)

با `DATABASE_URL`، بعد از هر دیپلوی سشن‌ها و تنظیمات سلف از دیتابیس برمی‌گردند:

| چه چیزی | کجا ذخیره می‌شود |
|--------|------------------|
| `session_string` | جدول `users` (ستون session_string) |
| تنظیمات ماژول‌ها | جدول `users.settings` (JSONB) + namespace settings |
| لیست کاربران / وایت‌لیست | `bot_data` در PG |
| بکاپ kv قدیمی | namespace `sessions` |

جریان بعد از دیپلوی:
1. اتصال به Postgres (`cluster_db`)
2. `list_users()` → همه `session_string` + `settings`
3. SPEED BOOT موازی → `start_user_client` برای هر سلف فعال
4. تنظیمات از `users.settings` / فایل‌های settings دوباره لود می‌شوند

- متغیر لازم: `DATABASE_URL` (یا `DATABASE_PUBLIC_URL` / `POSTGRES_URL`)
- Volume برای sessions دیگر اجباری نیست؛ برای کش لوکال هنوز مفید است.

## ۲) Volume (اختیاری وقتی Postgres فعال است)
اگر `DATABASE_URL` ست باشد سشن‌ها از DB برمی‌گردند؛ Volume فقط برای کش و لاگ مفید است.
بدون Postgres، بدون Volume بعد از هر دیپلوی سشن‌های فایلی پاک می‌شوند.

- روی سرویس → **Settings → Volumes** → **Add Volume**
- Mount path: `/app/data`
- (اختیاری جدا) `/app/sessions` و `/app/settings` هم می‌توانی جدا Volume بگیری  
  یا همه را زیر `/app/data` نگه دار و در Variables بگذار:
  - `DATA_DIR=/app/data`

پیشنهاد ساده: یک Volume روی `/app/data` و در کد/env مسیر سشن را هم آنجا بگذار اگر لازم شد.

برای این نسخه حداقل Volume برای:
```
/app/sessions
/app/settings
/app/data
```
اگر Railway فقط یک mount می‌دهد، mount کن روی `/app` در مسیر پایدار… بهتر است **سه مسیر** را با یک volume والد:

Mount: `/app/persistent`  
و Variables:
```
DATA_DIR=/app/persistent/data
```
سپس در Settings می‌توانی symlink بسازی — ساده‌ترین حالت عملی:

**Volume mount path = `/app/sessions`**  
و یک Volume دیگر اگر شد برای settings؛ در غیر این صورت settings داخل image می‌ماند تا Redeploy.

عملی‌ترین پیشنهاد Railway:
1. Volume → `/app/sessions`
2. Volume → `/app/settings`  
3. Volume → `/app/data`

## ۴) Variables (محیط)
در تب **Variables** این‌ها را بگذار:

| متغیر | توضیح |
|--------|--------|
| `DATABASE_URL` | از PostgreSQL Railway (معمولاً با Reference خودکار می‌آید) |
| `BOT_TOKEN` | توکن ربات از @BotFather |
| `ADMIN_ID` | آیدی عددی تلگرام ادمین |
| `API_ID` | از my.telegram.org |
| `API_HASH` | از my.telegram.org |
| `ENABLE_WEBPANEL` | `1` |
| `PANEL_SECRET` | یک رشته تصادفی بلند |
| `PANEL_USER` | مثلاً `admin` |
| `PANEL_PASS` | رمز قوی ادمین وب |
| `PANEL_URL` | آدرس عمومی سرویس Railway (بعد از Generate Domain) |
| `PORT` | معمولاً Railway خودش می‌گذارد |

اختیاری:
- `CARD_NUMBER` — شماره کارت پرداخت
- `SUB_PRICE` / `SUB_DAYS`
- `ENABLE_BG_LOOPS=1` — ساعت بیو و آنلاین ماندن

## ۴) دامنه وب‌پنل
- سرویس → **Settings → Networking → Generate Domain**
- همان آدرس را در `PANEL_URL` بگذار، مثلاً:
  `https://toptpoy-self-production.up.railway.app`

## ۵) Deploy
- اگر از GitHub وصل است، با push بعدی خودکار دیپلوی می‌شود
- یا **Deploy** دستی

Start command داخل Dockerfile:
```text
python railway_start.py
```

## ۶) بعد از بالا آمدن
1. در تلگرام به ربات‌ات `/start` بده
2. با شماره وارد شو تا سلف ساخته شود
3. دکمه **🌐 وب‌پنل من** → کد ورود
4. ادمین وب: `PANEL_URL/admin/login`

## نکته نود جدا
در حالت **یک سرویس**، همه سلف‌ها داخل همان پروسه `bot_manager` اجرا می‌شوند.  
`node.py` جدا لازم نیست مگر بعداً چند سرویس Node بسازی.
