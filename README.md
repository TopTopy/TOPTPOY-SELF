# 🐱 MeowNexus v4

**سلف‌بات کامل تلگرام** — ادغام قابلیت‌های بازی میویی (MeowAce) با هسته مدرن Nexus.

- ✅ وب‌پنل (FastAPI) + ساخت سشن از مرورگر  
- ✅ PostgreSQL (پایدار روی Railway)  
- ✅ اتوماسیون بازی میویی (میو / ماهی / یخچال / نجات / خفاش)  
- ✅ ضدحذف، ضدویرایش، AFK، منشی، قفل پیوی  
- ✅ پروفایل زنده (ساعت + تاریخ شمسی)  
- ✅ مدیریت گروه، ابزار، مدیا، یادآور  
- ✅ آماده دیپلوی روی **Railway**

---

## ✨ قابلیت‌ها

### 🎮 بازی میویی
| دستور | توضیح |
|--------|------|
| `.میو instant` / `.میو schedule [N]` / `.میو off` | میو خودکار (زنده یا زمان‌دار) |
| `.ماهی feed\|sell\|fridge instant\|schedule` | ماهیگیری خودکار |
| `.یخچال sell\|feed instant\|schedule` | مدیریت یخچال |
| `.نجات on\|off` + `.نجات delay N` + `.نجات times N` | نجات خودکار گربه |
| `.وضعیت‌میو` | وضعیت تمام ماژول‌های بازی |

### 🛡 امنیت و حریم خصوصی
- ضد حذف و ضد ویرایش (آرشیو در Postgres + گزارش)
- قفل پیوی با رمز
- منشی / AFK با فیلتر کلیدواژه

### 👤 پروفایل
- ساعت تهران روی بیو یا نام
- تاریخ شمسی
- بیو رندوم دوره‌ای

### ⚙️ اتوماسیون و ابزار
- امضای خودکار، خوش‌آمدگویی
- همیشه آنلاین / شبیه‌سازی تایپ / خواندن خودکار
- یادآور با پارس زمان فارسی
- ترجمه، TTS، QR، ماشین‌حساب، yt-dlp و تبدیل مدیا

### 🎛 پنل
دستور `پنل` یا `.پنل` → منوی دکمه‌ای با گروه‌های:
پروفایل · امنیت · وضعیت آنلاین · اتوماسیون · **بازی میویی**

---

## 🚂 نصب روی Railway

### ۱) پیش‌نیاز
از [my.telegram.org](https://my.telegram.org) مقدار `API_ID` و `API_HASH` بگیر.

### ۲) آپلود به GitHub
```bash
cd MeowNexus
git init
git add .
git commit -m "MeowNexus v4"
git branch -M main
git remote add origin https://github.com/USERNAME/MeowNexus.git
git push -u origin main
```

### ۳) پروژه در Railway
1. [railway.app](https://railway.app) → **New Project** → Deploy from GitHub
2. **+ New** → **Database** → **PostgreSQL**

### ۴) متغیرهای محیطی (Variables)

| Name | Value |
|------|--------|
| `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` |
| `API_ID` | عدد از my.telegram.org |
| `API_HASH` | رشته از my.telegram.org |
| `DASHBOARD_PASSWORD` | رمز قوی برای ورود به پنل وب |
| `TZ` | `Asia/Tehran` (اختیاری) |

### ۵) دامنه
**Settings → Networking → Generate Domain**

تست سلامت: `https://<domain>/health`

### ۶) اتصال اکانت تلگرام
1. برو به `https://<domain>/` و با `DASHBOARD_PASSWORD` وارد شو.
2. **اتصال اکانت تلگرام** → شماره با کد کشور → کد OTP → (در صورت نیاز) 2FA.
3. `StringSession` ذخیره می‌شود و ربات بالا می‌آید.
4. برای پایداری بیشتر همان رشته را به‌عنوان `SESSION_STRING` هم در Variables بگذار.

### ۷) تست
در Saved Messages بفرست:
```
پنل
```
یا
```
.وضعیت‌میو
```

---

## 💻 اجرای محلی

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export API_ID=...
export API_HASH=...
export DATABASE_URL=postgresql://...
export DASHBOARD_PASSWORD=secret
python main.py
```

سپس مرورگر را روی `http://127.0.0.1:8080` باز کن و سشن بساز.

---

## 📁 ساختار

```
MeowNexus/
├── main.py              # ورود: وب + ربات + جاب‌ها
├── config.py            # همه تنظیمات از ENV
├── core/
│   ├── bot.py           # کلاینت Telethon + لودر پلاگین
│   ├── database.py      # asyncpg + اسکیما
│   ├── web.py           # FastAPI + لاگین تلگرام
│   ├── features.py      # سوییچ‌های پنل (شامل گروه meow)
│   └── ...
├── plugins/
│   ├── meow.py          # 🐱 اتوماسیون بازی میویی
│   ├── panel.py         # پنل دکمه‌ای
│   ├── afk.py / antidelete.py / profile.py / group.py / ...
└── web/templates/       # داشبورد RTL
```

---

## ⚠️ نکات مهم

- این نسخه **تک‌سشن قدرتمند** است (یک اکانت اصلی + وب‌پنل). سیستم فروش مولتی‌سشن کامل MeowAce (ربات مدیریت + کارت‌به‌کارت) در نسخه بعدی قابل افزودن است.
- منطق حلقه‌های میو/ماهی در `plugins/meow.py` پیاده‌سازی شده و تنظیمات در PostgreSQL ذخیره می‌شود.
- برای بازی میویی، چت بازی را باز کن و دستور مربوطه را همان‌جا بزن.
- `ffmpeg` در Dockerfile و nixpacks برای تبدیل مدیا نصب می‌شود.

---

## نسخه

**MeowNexus v4.0.0** — بر پایه Nexus 3 + ماژول‌های MeowAce LowData v19
