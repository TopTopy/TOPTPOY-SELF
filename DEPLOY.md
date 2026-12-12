# MeowNexus — دیپلوی Main + Node (سبک TOP TOPY)

## معماری

```text
Account 1 (Main)                    Account 2+ (Nodes)
┌─────────────────────────┐         ┌──────────────────────┐
│ python main.py          │         │ python node1.py      │
│ PostgreSQL مرکزی        │◄────────┤ NODE_ID=1  cap=15    │
│ فروش / فیش / تخصیص      │         └──────────────────────┘
│ داشبورد وب              │         ┌──────────────────────┐
│ HOST_KEY مشترک          │◄────────┤ python node2.py      │
└─────────────────────────┘         │ NODE_ID=2            │
                                    └──────────────────────┘
```

- **Main** سلف کاربران را اجرا نمی‌کند؛ فقط مدیریت و تخصیص.
- **Node** برای هر کاربر فعال یک **پروسهٔ جدا** (`hosted.py`) می‌سازد — مثل TOP TOPY.
- همه به **یک** PostgreSQL وصل می‌شوند؛ Node دیتابیس جدا ندارد.
- سشن‌ها با **HOST_KEY** (Fernet) رمز می‌شوند.

## متغیرهای مشترک

| متغیر | Main | Node |
|--------|------|------|
| `API_ID` / `API_HASH` | ✓ | ✓ |
| `DATABASE_URL` | ✓ مشترک | ✓ مشترک |
| `HOST_KEY` | ✓ یکسان | ✓ یکسان |
| `ROLE` | `main` یا خالی | `node` |
| `NODE_ID` | — | `1`…`N` |
| `NODE_CAPACITY` | — | پیش‌فرض ۱۵ |
| `DASHBOARD_PASSWORD` | ✓ | اختیاری |
| `SESSION_STRING` | فقط اکانت صاحب Main | — (از DB می‌آید) |

ساخت کلید:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## اجرا

### Main
```bash
ROLE=main HOST_KEY=... DATABASE_URL=... API_ID=... API_HASH=... \
python main.py
```

### Node
```bash
python node1.py          # یا:
NODE_ID=1 ROLE=node HOST_KEY=... DATABASE_URL=... API_ID=... API_HASH=... \
python node.py
```

هر کاربر روی Node:
- پوشه `data/nodes/<NODE_ID>/<uid>/`
- لاگ `run.log`
- پروسه: `python hosted.py` با `HOSTED=1` و `SESSION_STRING` رمزگشایی‌شده

## جریان کاربر

1. ثبت فیش / اعطای اشتراک روی Main  
2. `.ثبت سشن کاربر USER_ID STRING` (سشن رمز می‌شود)  
3. `assign_user` → کم‌بارترین Node زنده  
4. Node در tick ده‌ثانیه‌ای پروسه را بالا می‌آورد  
5. کرش → تا ۵ ری‌استارت؛ بعد از ۶۰۰ثانیه پایدار شمارنده صفر  
6. Node مرده (بدون heartbeat) → `failover` روی Main  

## دستورات مفید

- `.وضعیت نودها`
- `.ریستارت سلف USER_ID`
- `.کاربران سلف` / `.اعطای اشتراک` / `.تایید فیش`

## داشبورد

`/` جدول Nodeها (load / ظرفیت / نبض) و runner محلی را نشان می‌دهد.

## لاگین OTP مشتری (Main)

روی Main یک ربات مدیریت بگذار:

```bash
BOT_TOKEN=123:ABC... ROLE=main HOST_KEY=... python main.py
```

دستورهای ربات:
- `/login` یا `/start` → شماره → کد (کیپد) → رمز ۲FA → سشن رمزشده + تخصیص Node
- `/status` → وضعیت اشتراک و Node
- `/panelbot TOKEN` → ثبت ربات پنل شخصی (رمز می‌شود، پیام توکن را پاک کنید)
- `/panelbot off` → حذف پنل‌بات

## پنل اختصاصی Node

روی هر Node (اختیاری، یک ربات برای همه کاربران همان Node):

```bash
NODE_PANEL_TOKEN=... NODE_PANEL_USERNAME=MyNodePanelBot python node1.py
```

اولویت: پنل شخصی کاربر (`pbot_token`) > `NODE_PANEL_*` مشترک.
بعد از ثبت، Node با دستور restart سلف را با `BOT_TOKEN` محیطی بالا می‌آورد.

## پنل اینلاین (hosted)

1. کاربر با `/panelbot TOKEN` ربات شخصی می‌سازد (و `/setinline` در BotFather).
2. Node سلف را با `BOT_TOKEN` آن کاربر ری‌استارت می‌کند.
3. `hosted.py` ربات پنل را کنار سلف بالا می‌آورد.
4. دستور `.پنل` اول سعی می‌کند منو را **از طریق اینلاین ربات** باز کند؛ اگر نشد، دکمه‌ها روی خود پیام سلف می‌آیند.
5. در چت با ربات پنل هم `/panel` کار می‌کند.

`SHARED_PANEL=1` (توکن مشترک Node): برای جلوگیری از تداخل چند پروسه، ربات داخل hosted استارت نمی‌شود — از پنل شخصی استفاده کنید.
