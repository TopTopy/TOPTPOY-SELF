"""market — فروشگاه خرید/فروش سلف روی ربات پنل (v5.7).

جریان خرید:  /start → خرید → انتخاب پلن → اطلاعات واریز → ارسال عکس کارت و رسید
             → ارسال برای مالکین/ادمین‌ها با دکمهٔ ✅ تأیید / ❌ رد → تحویل کد فعال‌سازی به خریدار.

نقش‌ها:
  • مالک (SELF_OWNER_IDS)       همه‌کاره؛ هرگز حذف نمی‌شود؛ فقط او ادمین اضافه/حذف می‌کند.
  • ادمین ثابت (DEFAULT_ADMIN_IDS) همیشه ادمین است؛ قابل حذف نیست.
  • ادمین اضافه‌شده              توسط مالک اضافه/حذف می‌شود.
اطلاعات کارت/پلن‌ها داخل کد نیست؛ مالک با دستورهای ربات تنظیم می‌کند (ذخیره در store).
"""
import logging
import os
import random
import string
import time
from datetime import datetime

from telethon import Button, events

import authflow
import kyc_forward

log = logging.getLogger("topy.market")
HOOKS = {}     # hosting.py اینجا extend/status را ثبت می‌کند

SELF_OWNER_IDS = [8872211357]  # مالک اصلی
DEFAULT_ADMIN_IDS = {8660746544, 7307632838, 8607302534}


def _ids(name, default):
    raw = os.getenv(name, "").replace(" ", "")
    try:
        got = [int(x) for x in raw.split(",") if x]
    except ValueError:
        got = []
    return set(got) if got else set(default)


OWNERS = _ids("SELF_OWNER_IDS", SELF_OWNER_IDS) | _ids("OWNER_IDS", set())
FIXED_ADMINS = _ids("DEFAULT_ADMIN_IDS", DEFAULT_ADMIN_IDS)

STATUS_FA = {"awaiting": "⏳ منتظر رسید", "submitted": "🕓 در انتظار تأیید", "approved": "✅ تأیید شد",
             "rejected": "❌ رد شد", "canceled": "🚫 لغو شد"}


def fa(n):
    return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def register(bot, userbot, store, hooks=None):
    d = store.d.setdefault("market", {})
    d.setdefault("card", "")
    d.setdefault("card_owner", "")
    if not d.get("plans"):
        d["plans"] = [dict(p) for p in authflow.DEFAULT_PLANS]
    d.setdefault("auth", {})
    d.setdefault("users", {})
    d.setdefault("auth_wait", [])
    d.setdefault("pay_methods", list(authflow.DEFAULT_METHODS))
    d.setdefault("pricing_title", "AlfaSelfBot Pricing")
    d.setdefault("notify_line", "📣 : Notification | iTOPTOPY")
    d.setdefault("product", "کویین سلف")
    d.setdefault("orders", {})
    d.setdefault("admins", [])
    d.setdefault("licenses", {})
    d.setdefault("deliver_text", "کد بالا را برای فعال‌سازی به پشتیبانی بدهید.")
    d.setdefault("seq", 0)
    d.setdefault("support", "")
    d.setdefault("channel", "")
    d.setdefault("product", os.getenv("PRODUCT_NAME") or "TOP TOPY SELF")
    d.setdefault("guide_voice", "")      # لینک «توضیحات صوتی منشی هوشمند»
    d.setdefault("guide_install", "")    # لینک «چطور سلف نصب کنم؟»
    d.setdefault("help_text", "برای نصب سلف: ۱) «خرید اشتراک» ۲) ارسال رسید ۳) دریافت کد ۴) «خرید با کد» و ورود اکانت.\nدر سلف دستور .راهنما را بزنید.")
    d.setdefault("about_text", "دستیار همان سلف شماست؛ ابزاری که روی اکانت خودتان اجرا می‌شود و با دستورهای «.» کارها را خودکار می‌کند.")
    for k, env in (("card", "PAYMENT_CARD"), ("card_owner", "PAYMENT_CARD_OWNER"), ("support", "SUPPORT_USER"), ("channel", "CHANNEL_USER")):
        if not d[k] and os.getenv(env):
            d[k] = os.getenv(env)
    if os.getenv("PAYMENT_AMOUNT") and d["plans"][0]["price"] == "تعیین نشده":
        d["plans"][0]["price"] = os.getenv("PAYMENT_AMOUNT")
        d["plans"][0]["amount"] = int("".join(ch for ch in os.getenv("PAYMENT_AMOUNT") if ch.isdigit()) or 0)
    store.save()
    waiting = {}            # uid -> order id (منتظر عکس رسید)

    # ───────── نقش‌ها ─────────
    def is_owner(u):
        return u in OWNERS

    def is_admin(u):
        return u in OWNERS or u in FIXED_ADMINS or u in d["admins"]

    def all_staff():
        return sorted(OWNERS | FIXED_ADMINS | set(d["admins"]))

    def now_s():
        return datetime.now().strftime("%Y/%m/%d %H:%M")

    def plan_of(pid):
        return next((p for p in d["plans"] if p["id"] == pid), None)

    # ───────── نماها ─────────
    def days_left(uid):
        f = HOOKS.get("days_left")
        try:
            return f(uid) if f else 0
        except Exception:
            return 0

    def home_text(user):
        uname = getattr(user, "username", None)
        who = f"@{uname}" if uname else (getattr(user, "first_name", None) or "کاربر")
        ch = d["channel"].lstrip("@")
        v = d["guide_voice"] or (f"https://t.me/{ch}" if ch else "")
        i = d["guide_install"] or (f"https://t.me/{ch}" if ch else "")
        lv = f"[توضیحات صوتی منشی هوشمند]({v})" if v else "توضیحات صوتی منشی هوشمند"
        li = f"[چطور سلف نصب کنم؟]({i})" if i else "چطور سلف نصب کنم؟"
        return (f"👋 سلام 〖 {who} 〗 عزیز🌹\n\n"
                f"به ربات خرید و پشتیبانی سلف خوش آمدید!\n\n"
                f"این ربات جهت اتوماسیون خرید و تمدید سلف راه اندازی شده.\n\n"
                f"👨‍💻 : {lv}\n\n"
                f"👩‍💻 : {li}\n\n"
                f"در صورت بروز مشکل با پشتیبانی در ارتباط باشید.")

    def menu_rows(uid):
        sup, ch = d["support"].lstrip("@"), d["channel"].lstrip("@")
        rows = [[Button.url("پشتیبانی 👨‍💻", f"https://t.me/{sup}") if sup else Button.inline("پشتیبانی 👨‍💻", b"m:sup")],
                [Button.inline("راهنما 📝", b"m:help"), Button.inline("دستیار چیست؟ 🤔", b"m:about")],
                [Button.inline(f"انقضا : ( {fa(days_left(uid))} روز )", b"m:status")],
                [Button.inline("احراز هویت ✔️", b"m:id"), Button.inline("خرید اشتراک 💵", b"m:buy")],
                [Button.inline("خرید با کد 💵", b"m:code")],
                [Button.inline("نرخ 💎", b"m:rates")]]
        if ch:
            rows.append([Button.url("کانال ما 📣", f"https://t.me/{ch}")])
        if is_admin(uid):
            rows.append([Button.inline("🛠 مدیریت فروشگاه", b"m:adm")])
        return rows

    def adm_rows(uid):
        pend = sum(1 for o in d["orders"].values() if o["status"] == "submitted")
        aq = len(authflow.pending_auths(d))
        rows = [[Button.inline(f"🕓 سفارش‌های در انتظار ({fa(pend)})", b"m:pend")],
                [Button.inline(f"✅ احرازهای در انتظار ({fa(aq)})", b"m:authq")],
                [Button.inline("💳 کارت و تعرفه‌ها", b"m:card"), Button.inline("👤 کاربران فروشگاه", b"m:usr:0")],
                [Button.inline("📊 آمار فروش", b"m:stats"), Button.inline("👮 ادمین‌ها", b"m:admins")]]
        rows += HOOKS.get("admin_rows", [])
        rows.append([Button.inline("🔙 منو", b"m:menu")])
        return rows

    PAGE = 8
    ask = {}          # uid -> (kind, target)  ورودی متنی پنل ادمین
    auth_wait = set()  # uidهایی که منتظر عکس احراز هستند

    # ───────── کارت و تعرفه‌ها ─────────
    def card_view():
        rows = [[Button.inline(f"💳 {d['card'] or 'ثبت نشده'}", b"m:cardset"),
                 Button.inline(f"👤 {d['card_owner'] or '—'}", b"m:ownerset")]]
        for p in d.get("plans") or []:
            rows.append([Button.inline(f"✏️ {p['name']} — {authflow.money(p.get('price'))}", f"m:pl:{p['id']}".encode())])
        rows.append([Button.inline("➕ افزودن تعرفه", b"m:planadd")])
        rows.append([Button.inline("🔙", b"m:adm")])
        text = ("💳 **کارت و تعرفه‌ها**\n\n"
                f"شماره کارت: `{d['card'] or '—'}`\nبه نام: {d['card_owner'] or '—'}\n\n"
                "برای تغییر قیمت/مدت روی هر تعرفه بزن.")
        return text, rows

    def plan_view(pid):
        p = authflow.plan_of(d, pid)
        if not p:
            return card_view()
        text = (f"✏️ **{p['name']}**\n\nمدت: {fa(p.get('days'))} روز\n"
                f"قیمت: {authflow.money(p.get('price'))}\nشناسه: `{pid}`")
        rows = [[Button.inline("💰 تغییر قیمت", f"m:plprice:{pid}".encode()),
                 Button.inline("⏱ تغییر مدت", f"m:pldays:{pid}".encode())],
                [Button.inline("🗑 حذف این تعرفه", f"m:pldel:{pid}".encode())],
                [Button.inline("🔙", b"m:card")]]
        return text, rows

    # ───────── کاربران ─────────
    def users_view(page=0):
        users = authflow.users_sorted(d)
        total = len(users)
        pages = max(1, (total + PAGE - 1) // PAGE)
        page = min(max(0, page), pages - 1)
        chunk = users[page * PAGE:(page + 1) * PAGE]
        rows = [[Button.inline(authflow.user_line(uid, rec), f"m:u:{uid}".encode())] for uid, rec in chunk]
        nav = []
        if page > 0:
            nav.append(Button.inline("◀️", f"m:usr:{page - 1}".encode()))
        nav.append(Button.inline(f"{fa(page + 1)}/{fa(pages)}", b"m:noop"))
        if page < pages - 1:
            nav.append(Button.inline("▶️", f"m:usr:{page + 1}".encode()))
        rows.append(nav)
        rows.append([Button.inline("🔎 جستجو", b"m:usearch"), Button.inline("🔙", b"m:adm")])
        active = sum(1 for uid, _ in users if authflow.is_active(d, uid))
        return (f"👤 **کاربران** ({fa(total)})\n🟢 فعال: {fa(active)}\n"
                "برای دیدن انقضا و تنظیم آن روی کاربر بزن."), rows

    def user_view(uid):
        rec = authflow.user_rec(d, uid)
        if not rec:
            text = (f"❌ کاربر `{uid}` در سیستم ثبت نشده.\n"
                    "با «📅 تنظیم روز» می‌توانی برایش اشتراک بسازی.")
            rows = [[Button.inline("➕ ۳۰ روز", f"m:uext:{uid}:30".encode())],
                    [Button.inline("📅 تنظیم روز", f"m:udays:{uid}".encode())],
                    [Button.inline("🔙", b"m:usr:0")]]
            return text, rows
        state = authflow.auth_state(d, uid)
        text = (f"👤 **{rec.get('name') or uid}**\n🆔 `{uid}`"
                + (f" | @{rec.get('username')}" if rec.get("username") else "") + "\n"
                f"وضعیت: {'🟢 فعال' if authflow.is_active(d, uid) else '🔴 قطع'}\n"
                f"انقضا: {authflow.expiry_date(d, uid)} ({fa(authflow.days_left(d, uid))} روز)\n"
                f"احراز: {authflow.STATUS_FA.get(state, state)}")
        rows = [[Button.inline("➕ ۷ روز", f"m:uext:{uid}:7".encode()),
                 Button.inline("➕ ۳۰ روز", f"m:uext:{uid}:30".encode())],
                [Button.inline("📅 تنظیم روز", f"m:udays:{uid}".encode()),
                 Button.inline("📅 تاریخ دقیق", f"m:udate:{uid}".encode())],
                [Button.inline("🛑 قطع سلف", f"m:ucut:{uid}".encode()),
                 Button.inline("✅ فعال‌سازی", f"m:uon:{uid}".encode())],
                [Button.inline("🔙", b"m:usr:0")]]
        return text, rows

    def auth_queue():
        pend = authflow.pending_auths(d)
        if not pend:
            return "✅ درخواست احراز در انتظاری نیست.", [[Button.inline("🔙", b"m:adm")]]
        rows = []
        for uid, rec in pend[:5]:
            rows.append([Button.inline(f"👤 {rec.get('name') or uid} · {uid}", f"m:u:{uid}".encode())])
            rows.append([Button.inline("✅ تایید", f"m:aok:{uid}".encode()), Button.inline("❌ رد", f"m:ano:{uid}".encode())])
        rows.append([Button.inline("🔙", b"m:adm")])
        return f"✅ **احرازهای در انتظار** ({fa(len(pend))})", rows

    # ───────── ورودی متنی پنل ادمین ─────────
    async def handle_ask(event, uid, text):
        kind, target = ask.pop(uid, (None, ""))
        val = (text or "").strip()
        if not kind:
            return
        if kind == "card":
            digits = "".join(c for c in val if c.isdigit())
            if len(digits) < 12:
                ask[uid] = (kind, target)
                return await event.reply("❌ شماره کارت معتبر نیست؛ فقط رقم بفرست.")
            d["card"] = digits
            store.save()
            return await event.reply("✅ شماره کارت ذخیره شد.", buttons=card_view()[1])
        if kind == "owner":
            d["card_owner"] = val
            store.save()
            return await event.reply("✅ نام صاحب کارت ذخیره شد.", buttons=card_view()[1])
        if kind in ("plprice", "pldays"):
            if not val.isdigit():
                ask[uid] = (kind, target)
                return await event.reply("❌ فقط عدد بفرست.")
            if kind == "plprice":
                authflow.set_plan_price(d, target, val)
            else:
                authflow.set_plan_days(d, target, val)
            store.save()
            t, r = plan_view(target)
            return await event.reply("✅ ذخیره شد.\n\n" + t, buttons=r)
        if kind == "plannew":
            parts = [x.strip() for x in val.split("|")]
            if len(parts) < 3 or not parts[1].isdigit():
                ask[uid] = (kind, target)
                return await event.reply("❌ قالب: `نام | روز | قیمت`", parse_mode="md")
            authflow.new_plan(d, parts[0], int(parts[1]), parts[2])
            store.save()
            return await event.reply("✅ تعرفه اضافه شد.", buttons=card_view()[1])
        if kind == "usearch":
            found = None
            if val.lstrip("-").isdigit():
                found = int(val)
            else:
                name = val.lstrip("@").lower()
                for u, rec in (d.get("users") or {}).items():
                    if (rec.get("username") or "").lower() == name:
                        found = int(u)
                        break
            if found is None:
                return await event.reply("❌ کاربر پیدا نشد. آیدی عددی را بفرست.")
            t, r = user_view(found)
            return await event.reply(t, buttons=r)
        if kind == "udays":
            if not val.isdigit():
                ask[uid] = (kind, target)
                return await event.reply("❌ فقط عدد (روز) بفرست.")
            authflow.set_expire_days(d, int(target), int(val))
            store.save()
            if HOOKS.get("extend"):
                try:
                    await HOOKS["extend"](int(target), int(val))
                except Exception:
                    log.debug("host extend failed")
            t, r = user_view(int(target))
            return await event.reply("✅ انقضا تنظیم شد.", buttons=r)
        if kind == "udate":
            ts = authflow.set_expire_date(d, int(target), val)
            if ts is None:
                ask[uid] = (kind, target)
                return await event.reply("❌ تاریخ نامعتبر. مثال: 2026-01-20")
            store.save()
            if HOOKS.get("extend"):
                try:
                    days = max(0, int((ts - time.time()) // 86400))
                    if days:
                        await HOOKS["extend"](int(target), days)
                except Exception:
                    log.debug("host extend failed")
            t, r = user_view(int(target))
            return await event.reply("✅ انقضا تنظیم شد.", buttons=r)

    def order_text(o):
        p = plan_of(o["plan"]) or {"name": o.get("plan_name", "?"), "price": "?"}
        return (f"🧾 سفارش #{fa(o['id'])}\n👤 {o['name']} ({o['uid']})\n📦 {p['name']} — {p['price']}\n"
                f"🕒 {o['at']}\nوضعیت: {STATUS_FA[o['status']]}" + (f"\n🔑 کد: {o['code']}" if o.get("code") else ""))

    def order_buttons(o):
        if o["status"] == "submitted":
            return [[Button.inline("✅ تأیید", f"m:ok:{o['id']}".encode()), Button.inline("❌ رد", f"m:no:{o['id']}".encode())]]
        return None

    async def notify_staff(text, buttons=None, photos=None):
        for sid in all_staff():
            try:
                if photos:
                    await bot.send_file(sid, photos, caption=text[:1000], buttons=buttons)
                else:
                    await bot.send_message(sid, text, buttons=buttons)
            except Exception:
                log.debug("notify staff %s failed", sid)

    # ───────── /start و دستورها ─────────
    @bot.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
    async def on_msg(event):
        uid = event.sender_id
        text = (event.raw_text or "").strip()
        if HOOKS.get("banned") and HOOKS["banned"](uid):
            return

        # عکس احراز هویت
        if event.photo and (uid in auth_wait or str(uid) in {str(x) for x in (d.get("auth_wait") or [])}):
            auth_wait.discard(uid)
            d["auth_wait"] = [x for x in (d.get("auth_wait") or []) if str(x) != str(uid)]
            sender = await event.get_sender()
            name = " ".join(x for x in [getattr(sender, "first_name", "") or "",
                                        getattr(sender, "last_name", "") or ""] if x) or str(uid)
            authflow.submit_auth(d, uid, name, getattr(sender, "username", "") or "", event.message.id)
            store.save()
            await event.reply("✅ عکس احراز دریافت شد.\n🕓 بعد از بررسی ادمین نتیجه اعلام می‌شود.")
            for sid in all_staff():
                try:
                    await bot.forward_messages(sid, event.message)
                except Exception:
                    log.debug("forward auth photo failed")
            await notify_staff(
                f"🧾 **درخواست احراز هویت**\n\n👤 {name} (`{uid}`)\n🕒 {now_s()}",
                buttons=[[Button.inline("✅ تایید", f"m:aok:{uid}".encode()),
                          Button.inline("❌ رد", f"m:ano:{uid}".encode())]])
            # گپ پشتیبانی دوم: عکس + ایدی + شماره + یوزرنیم + نام
            try:
                await kyc_forward.forward_auth(
                    bot, event.message, uid, name, getattr(sender, "username", "") or "",
                    store=store, db=getattr(store, "db", None),
                )
            except Exception:
                log.exception("send auth to KYC chat failed")
            return

        # عکس رسید
        if event.photo and uid in waiting:
            o = d["orders"].get(str(waiting[uid]))
            if not o or o["status"] not in ("awaiting", "submitted"):
                waiting.pop(uid, None)
                return
            first = o["status"] == "awaiting"
            o["status"] = "submitted"
            o.setdefault("photos", 0)
            o["photos"] += 1
            store.save()
            cap = f"📷 رسید/کارت سفارش #{fa(o['id'])} از {o['name']} ({uid})"
            for sid in all_staff():
                try:
                    await bot.forward_messages(sid, event.message)
                except Exception:
                    pass
            if first:
                await notify_staff("🔔 سفارش جدید برای بررسی:\n\n" + order_text(o), buttons=order_buttons(o))
            # گپ پشتیبانی دوم: رسید + ایدی + شماره + یوزرنیم + نام
            try:
                uname = ""
                try:
                    uname = getattr(await event.get_sender(), "username", "") or ""
                except Exception:
                    pass
                await kyc_forward.forward_receipt(
                    bot, event.message, uid, o.get("name", ""), uname,
                    order=o, store=store, db=getattr(store, "db", None),
                )
            except Exception:
                log.exception("send receipt to KYC chat failed")
            await event.reply(f"✅ عکس {fa(o['photos'])} دریافت شد. اگر عکس دیگری لازم است بفرستید؛ "
                              f"بعد از بررسی ادمین نتیجه همین‌جا اعلام می‌شود.")
            return

        if not text.startswith("/"):
            if uid in ask:
                return await handle_ask(event, uid, text)
            if uid in waiting and not event.photo:
                return await event.reply("📷 لطفاً فقط عکس کارت و رسید واریزی را ارسال کنید.")
            return
        cmd, _, arg = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        arg = arg.strip()

        if cmd == "/start":
            return await event.respond(home_text(await event.get_sender()), buttons=menu_rows(uid),
                                       parse_mode="md", link_preview=False)
        if not is_admin(uid):
            return

        # ───── دستورهای ادمین ─────
        if cmd == "/orders":
            pend = [o for o in d["orders"].values() if o["status"] == "submitted"]
            for o in pend[:20]:
                await event.respond(order_text(o), buttons=order_buttons(o))
            return await event.respond(f"📋 {fa(len(pend))} سفارش در انتظار.") if pend else await event.respond("✅ سفارشی در انتظار نیست.")
        if cmd == "/setcard":
            parts = arg.split(None, 1)
            if not parts or not parts[0].replace("-", "").isdigit():
                return await event.respond("❌ مثال: /setcard 6037xxxxxxxxxxxx نام صاحب کارت")
            d["card"], d["card_owner"] = parts[0], parts[1] if len(parts) > 1 else ""
            store.save()
            return await event.respond("✅ اطلاعات کارت ذخیره شد.")
        if cmd == "/addplan":
            p = [x.strip() for x in arg.split("|")]
            if len(p) not in (3, 4) or not p[1].isdigit() or (len(p) == 4 and not p[3].isdigit()):
                return await event.respond("❌ مثال: /addplan اشتراک ۳۰ روزه | 30 | ۷۰ هزار تومان | 70000\n(فیلد چهارم = مبلغ عددی به تومان برای گزارش درآمد)")
            pid = "p" + str(int(time.time()) % 100000)
            d["plans"].append({"id": pid, "name": p[0], "days": int(p[1]), "price": p[2], "amount": int(p[3]) if len(p) == 4 else 0})
            store.save()
            return await event.respond(f"✅ پلن اضافه شد (شناسه {pid}).")
        if cmd == "/delplan":
            before = len(d["plans"])
            d["plans"] = [x for x in d["plans"] if x["id"] != arg]
            store.save()
            return await event.respond("🗑 حذف شد." if len(d["plans"]) < before else "❌ شناسهٔ پلن نامعتبر.")
        if cmd == "/setdeliver":
            d["deliver_text"] = arg or d["deliver_text"]
            store.save()
            return await event.respond("✅ متن تحویل بعد از تأیید ذخیره شد.")
        if cmd == "/setchannel":
            d["channel"] = arg
            store.save()
            return await event.respond("✅ کانال ذخیره شد.")
        if cmd in ("/setvoice", "/setinstall"):
            d["guide_voice" if cmd == "/setvoice" else "guide_install"] = arg
            store.save()
            return await event.respond("✅ لینک ذخیره شد.")
        if cmd == "/setproduct":
            d["product"] = arg or d["product"]
            store.save()
            return await event.respond("✅ نام محصول ذخیره شد.")
        if cmd == "/gencode":
            a = arg.split()
            if not a or not a[0].isdigit():
                return await event.respond("مثال: /gencode 30 [تعداد]   (کدِ بدون صاحب؛ هر کس /activate کند مال او می‌شود)")
            n = min(int(a[1]) if len(a) > 1 and a[1].isdigit() else 1, 20)
            codes = []
            for _ in range(n):
                c = "".join(random.choices(string.ascii_uppercase + string.digits, k=10))
                d["licenses"][c] = {"uid": 0, "days": int(a[0]), "oid": 0, "used": False, "at": now_s()}
                codes.append(c)
            store.save()
            return await event.respond("🔑 کدها:\n" + "\n".join(codes))
        if cmd == "/setsupport":
            d["support"] = arg
            store.save()
            return await event.respond("✅ آیدی پشتیبانی ذخیره شد.")
        if cmd == "/admins":
            return await event.respond(admins_text())
        if cmd in ("/addadmin", "/deladmin"):
            if not is_owner(uid):
                return await event.respond("⛔ فقط مالک می‌تواند ادمین‌ها را مدیریت کند.")
            if not arg.lstrip("-").isdigit():
                return await event.respond(f"❌ مثال: {cmd} 123456789")
            t = int(arg)
            if cmd == "/addadmin":
                if t not in d["admins"] and t not in FIXED_ADMINS and t not in OWNERS:
                    d["admins"].append(t)
                    store.save()
                return await event.respond(f"✅ {t} ادمین شد.")
            if t in OWNERS or t in FIXED_ADMINS:
                return await event.respond("⛔ مالک/ادمین ثابت قابل حذف نیست.")
            if t in d["admins"]:
                d["admins"].remove(t)
                store.save()
                return await event.respond(f"✅ {t} از ادمین‌ها حذف شد.")
            return await event.respond("❌ در لیست ادمین‌های اضافه‌شده نبود.")
        if cmd == "/help":
            return await event.respond(
                "🛠 دستورهای ادمین:\n/orders\n/setcard شماره نام\n/addplan نام | روز | قیمت\n/delplan شناسه\n"
                "/setdeliver متن\n/setsupport @آیدی\n/setchannel @کانال\n/setproduct نام\n/gencode روز [تعداد]\n/admins\n"
                "/backup بکاپ فوری | /backuphelp راهنمای بکاپ\n"
                "بازیابی: ریپلای «set data» روی فایل بکاپ (گپ پشتیبانی)\n"
                "فقط مالک: /addadmin id | /deladmin id")

    def admins_text():
        lines = ["👑 مالک: " + ", ".join(map(str, sorted(OWNERS))),
                 "🔒 ادمین ثابت: " + ", ".join(map(str, sorted(FIXED_ADMINS))),
                 "👮 ادمین اضافه‌شده: " + (", ".join(map(str, d["admins"])) or "—")]
        return "\n".join(lines)

    def stats_text():
        orders = list(d["orders"].values())
        cnt = lambda s: sum(1 for o in orders if o["status"] == s)  # noqa: E731
        return (f"📊 آمار فروش\nکل سفارش‌ها: {fa(len(orders))}\n✅ تأییدشده: {fa(cnt('approved'))}\n"
                f"🕓 در انتظار: {fa(cnt('submitted'))}\n❌ ردشده: {fa(cnt('rejected'))}\n🔑 کدهای صادرشده: {fa(len(d['licenses']))}")

    # ───────── دکمه‌ها ─────────
    @bot.on(events.CallbackQuery(func=lambda e: e.data.startswith(b"m:")))
    async def on_cb(event):
        uid = event.sender_id
        p = event.data.decode().split(":")
        act = p[1]
        if HOOKS.get("banned") and HOOKS["banned"](uid):
            return await event.answer("⛔ دسترسی شما مسدود است.", alert=True)
        try:
            if act == "menu":
                return await event.edit(home_text(await event.get_sender()), buttons=menu_rows(uid),
                                        parse_mode="md", link_preview=False)
            if act == "help":
                return await event.answer(d["help_text"][:190], alert=True)
            if act == "about":
                return await event.answer(d["about_text"][:190], alert=True)
            if act == "id":
                state = authflow.auth_state(d, uid)
                if state == authflow.APPROVED:
                    return await event.answer("✅ احراز هویت شما تایید شده است.", alert=True)
                body = authflow.auth_text(d, (d.get("support") or "").lstrip("@"))
                if state == authflow.PENDING:
                    body = "🕓 درخواست احراز شما در انتظار بررسی است.\n\n" + body
                elif state == authflow.REJECTED:
                    body = "❌ احراز قبلی رد شد؛ دوباره عکس واضح بفرست.\n\n" + body
                rows = [[Button.inline("📤 ارسال عکس احراز", b"m:authsend")],
                        [Button.inline("🔙 منو", b"m:menu")]]
                return await event.edit(body, buttons=rows, parse_mode="md")
            if act == "authsend":
                auth_wait.add(uid)
                if str(uid) not in {str(x) for x in (d.get("auth_wait") or [])}:
                    d.setdefault("auth_wait", []).append(uid)
                store.save()
                return await event.answer("📷 حالا عکس کارت + نوشته را همین‌جا بفرست.", alert=True)
            if act == "rates":
                return await event.edit(authflow.pricing_text(d),
                                        buttons=[[Button.inline("🔙 منو", b"m:menu")]])
            if act == "code":
                return await event.answer("🔑 کد فعال‌سازی را این‌طور بفرستید:\n/activate کد", alert=True)
            if act == "sup":
                return await event.answer(f"☎️ پشتیبانی: {d['support'] or 'هنوز تنظیم نشده'}", alert=True)
            if act == "status":
                st = HOOKS.get("status")
                return await event.answer(st(uid) if st else "هاستینگ غیرفعال است.", alert=True)
            if act in ("buy", "renew"):
                gate = authflow.auth_gate(d, uid)
                if gate:
                    return await event.answer(gate[:190], alert=True)
                if not d["card"]:
                    return await event.answer("⚠️ فروش هنوز راه‌اندازی نشده (کارت ثبت نشده).", alert=True)
                tag = "r" if act == "renew" else "n"
                rows = [[Button.inline(f"{x['name']} — {x['price']}", f"m:plan:{x['id']}:{tag}".encode())] for x in d["plans"]]
                rows.append([Button.inline("🔙 منو", b"m:menu")])
                return await event.edit(("🔄 پلن تمدید" if act == "renew" else "📦 پلن مورد نظر") + " را انتخاب کنید:", buttons=rows)
            if act == "plan":
                pl = plan_of(p[2])
                if not pl:
                    return await event.answer("پلن نامعتبر.", alert=True)
                d["seq"] += 1
                sender = await event.get_sender()
                name = " ".join(x for x in [getattr(sender, "first_name", "") or "", getattr(sender, "last_name", "") or ""] if x) or str(uid)
                o = {"id": d["seq"], "uid": uid, "name": name, "plan": pl["id"], "plan_name": pl["name"],
                     "status": "awaiting", "at": now_s(), "photos": 0, "amount": int(pl.get("amount", 0) or 0), "renew": len(p) > 3 and p[3] == "r"}
                d["orders"][str(o["id"])] = o
                waiting[uid] = o["id"]
                store.save()
                txt = (f"💳 اطلاعات واریز\n\n🔢 شماره کارت:\n{d['card']}\n👤 به نام: {d['card_owner'] or '—'}\n"
                       f"💰 مبلغ: {pl['price']}\n\n⚠️ بعد از واریز، عکس کارتی که از آن واریز کردید و رسید واریزی را "
                       f"همین‌جا ارسال کنید و منتظر تأیید ادمین بمانید.")
                return await event.edit(txt, buttons=[[Button.inline("🚫 لغو سفارش", f"m:cancel:{o['id']}".encode())]])
            if act == "cancel":
                o = d["orders"].get(p[2])
                if o and o["uid"] == uid and o["status"] in ("awaiting", "submitted"):
                    o["status"] = "canceled"
                    waiting.pop(uid, None)
                    store.save()
                return await event.edit(home_text(await event.get_sender()), buttons=menu_rows(uid), parse_mode="md", link_preview=False)
            if act == "my":
                mine = [o for o in d["orders"].values() if o["uid"] == uid][-8:]
                body = "\n\n".join(order_text(o) for o in mine) or "سفارشی ندارید."
                return await event.edit("📦 سفارش‌های من:\n\n" + body, buttons=[[Button.inline("🔙 منو", b"m:menu")]])

            # ─── فقط ادمین ───
            if not is_admin(uid):
                return await event.answer("⛔ دسترسی ندارید.", alert=True)
            if act == "adm":
                return await event.edit("🛠 **پنل مدیریت**\n\nبخش مورد نظر را انتخاب کن:", buttons=adm_rows(uid))
            if act == "noop":
                return await event.answer()
            if act == "card":
                t, r = card_view()
                return await event.edit(t, buttons=r)
            if act == "cardset":
                ask[uid] = ("card", "")
                return await event.edit("💳 شماره کارت جدید را بفرست (فقط رقم):",
                                        buttons=[[Button.inline("🔙", b"m:card")]])
            if act == "ownerset":
                ask[uid] = ("owner", "")
                return await event.edit("👤 نام صاحب کارت را بفرست:",
                                        buttons=[[Button.inline("🔙", b"m:card")]])
            if act == "pl":
                t, r = plan_view(p[2])
                return await event.edit(t, buttons=r)
            if act == "plprice":
                ask[uid] = ("plprice", p[2])
                return await event.edit("💰 قیمت جدید را بفرست (مثال: 150000 یا 150,000 Toman):",
                                        buttons=[[Button.inline("🔙", f"m:pl:{p[2]}".encode())]])
            if act == "pldays":
                ask[uid] = ("pldays", p[2])
                return await event.edit("⏱ مدت جدید را به روز بفرست:",
                                        buttons=[[Button.inline("🔙", f"m:pl:{p[2]}".encode())]])
            if act == "pldel":
                done = authflow.delete_plan(d, p[2])
                store.save()
                t, r = card_view()
                await event.edit(t, buttons=r)
                return await event.answer("🗑 حذف شد" if done else "❌ پیدا نشد")
            if act == "planadd":
                ask[uid] = ("plannew", "")
                return await event.edit("➕ تعرفه جدید:\n`نام | روز | قیمت`\nمثال: `3 Months | 90 | 390,000 Toman`",
                                        buttons=[[Button.inline("🔙", b"m:card")]], parse_mode="md")
            if act == "usr":
                t, r = users_view(int(p[2]) if len(p) > 2 else 0)
                return await event.edit(t, buttons=r)
            if act == "usearch":
                ask[uid] = ("usearch", "")
                return await event.edit("🔎 آیدی عددی یا یوزرنیم کاربر را بفرست:",
                                        buttons=[[Button.inline("🔙", b"m:usr:0")]])
            if act == "u":
                t, r = user_view(int(p[2]))
                return await event.edit(t, buttons=r)
            if act == "uext":
                target, days = int(p[2]), int(p[3])
                authflow.extend(d, target, days)
                store.save()
                if HOOKS.get("extend"):
                    try:
                        await HOOKS["extend"](target, days)
                    except Exception:
                        log.debug("host extend failed")
                await event.answer(f"➕ {fa(days)} روز")
                t, r = user_view(target)
                return await event.edit(t, buttons=r)
            if act == "udays":
                ask[uid] = ("udays", p[2])
                return await event.edit("📅 چند روز از الان؟ (عدد بفرست)",
                                        buttons=[[Button.inline("🔙", f"m:u:{p[2]}".encode())]])
            if act == "udate":
                ask[uid] = ("udate", p[2])
                return await event.edit("📅 تاریخ انقضا را بفرست (YYYY-MM-DD):",
                                        buttons=[[Button.inline("🔙", f"m:u:{p[2]}".encode())]])
            if act == "ucut":
                target = int(p[2])
                authflow.cut(d, target, "قطع توسط ادمین")
                store.save()
                if HOOKS.get("pause"):
                    try:
                        await HOOKS["pause"](target)
                    except Exception:
                        log.debug("pause hook failed")
                await event.answer("🛑 سلف قطع شد")
                t, r = user_view(target)
                return await event.edit(t, buttons=r)
            if act == "uon":
                target = int(p[2])
                authflow.restore(d, target, 30)
                store.save()
                if HOOKS.get("resume"):
                    try:
                        await HOOKS["resume"](target)
                    except Exception:
                        log.debug("resume hook failed")
                await event.answer("✅ فعال شد")
                t, r = user_view(target)
                return await event.edit(t, buttons=r)
            if act == "authq":
                t, r = auth_queue()
                return await event.edit(t, buttons=r)
            if act == "aok":
                target = int(p[2])
                authflow.approve_auth(d, target, uid)
                store.save()
                try:
                    await bot.send_message(target, "✅ احراز هویت شما تایید شد.\nحالا می‌توانی اشتراک بخری.")
                except Exception:
                    log.debug("notify auth approve failed")
                try:
                    rec = authflow.auth_record(d, target)
                    await kyc_forward.notify_decision(bot, target, True, rec.get("name", ""), uid)
                except Exception:
                    log.debug("kyc approve notice failed")
                t, r = auth_queue()
                await event.edit(t, buttons=r)
                return await event.answer("✅ تایید شد")
            if act == "ano":
                target = int(p[2])
                authflow.reject_auth(d, target, uid)
                store.save()
                try:
                    await bot.send_message(target, "❌ احراز هویت شما رد شد.\nلطفاً عکس واضح‌تری از کارت + نوشته بفرست.")
                except Exception:
                    log.debug("notify auth reject failed")
                try:
                    rec = authflow.auth_record(d, target)
                    await kyc_forward.notify_decision(bot, target, False, rec.get("name", ""), uid)
                except Exception:
                    log.debug("kyc reject notice failed")
                t, r = auth_queue()
                await event.edit(t, buttons=r)
                return await event.answer("❌ رد شد")
            if act == "stats":
                return await event.edit(stats_text(), buttons=[[Button.inline("🔙", b"m:adm")]])
            if act == "admins":
                return await event.edit(admins_text() + "\n\nمالک: /addadmin id ، /deladmin id", buttons=[[Button.inline("🔙", b"m:adm")]])
            if act == "pay":
                pl = "\n".join(f"• {x['id']}: {x['name']} | {x['days']} روز | {x['price']}" for x in d["plans"])
                return await event.edit(f"💳 کارت: {d['card'] or '—'} ({d['card_owner'] or '—'})\n\nپلن‌ها:\n{pl}\n\n"
                                        "/setcard ، /addplan ، /delplan ، /setdeliver", buttons=[[Button.inline("🔙", b"m:adm")]])
            if act == "pend":
                pend = [o for o in d["orders"].values() if o["status"] == "submitted"]
                for o in pend[:10]:
                    await bot.send_message(uid, order_text(o), buttons=order_buttons(o))
                return await event.answer(f"{len(pend)} سفارش در انتظار" if pend else "سفارشی در انتظار نیست", alert=not pend)
            if act in ("ok", "no"):
                o = d["orders"].get(p[2])
                if not o or o["status"] != "submitted":
                    return await event.answer("این سفارش قبلاً بررسی شده یا معتبر نیست.", alert=True)
                if act == "ok":
                    code = "".join(random.choices(string.ascii_uppercase + string.digits, k=10))
                    pl = plan_of(o["plan"]) or {"days": 30}
                    o.update(status="approved", code=code, by=uid, approved_at=time.time())
                    authflow.ensure_user(d, o["uid"], o.get("name", ""))
                    authflow.extend(d, o["uid"], pl.get("days", 30), o.get("name", ""))
                    d["licenses"][code] = {"uid": o["uid"], "days": pl["days"], "oid": o["id"], "used": False, "at": now_s()}
                    store.save()
                    ext = HOOKS.get("extend")
                    if o.get("renew") and ext and await ext(o["uid"], pl["days"]):
                        d["licenses"][code]["used"] = True
                        store.save()
                        try:
                            await bot.send_message(o["uid"], f"🔄 تمدید انجام شد: +{fa(pl['days'])} روز. /status")
                        except Exception:
                            pass
                        await event.edit(order_text(o) + f"\n\nتمدید توسط {uid}")
                        return await event.answer("تمدید شد.")
                    try:
                        await bot.send_message(o["uid"], f"🎉 پرداخت تأیید شد!\n\n🔑 کد فعال‌سازی: {code}\n⏳ مدت: {fa(pl['days'])} روز\n\n{d['deliver_text']}",
                                               buttons=[[Button.inline("🚀 فعال‌سازی سلف روی اکانت من", f"o:go:{code}".encode())]] if store.d.get("hosting_enabled") else None)
                    except Exception:
                        pass
                else:
                    o.update(status="rejected", by=uid)
                    store.save()
                    try:
                        await bot.send_message(o["uid"], "❌ پرداخت شما تأیید نشد. اگر اشتباهی رخ داده با پشتیبانی تماس بگیرید یا دوباره خرید را انجام دهید.")
                    except Exception:
                        pass
                waiting.pop(o["uid"], None)
                await event.edit(order_text(o) + f"\n\nبررسی: {uid}")
                return await event.answer("انجام شد.")
        except Exception:
            log.exception("market callback failed")
            try:
                await event.answer("⚠️ خطا", alert=True)
            except Exception:
                pass

    HOOKS["admin_menu"] = lambda: ("🛠 **پنل مدیریت**\n\nبخش مورد نظر را انتخاب کن:", adm_rows(0))
    log.info("market ready: %d owner(s), %d fixed admin(s)", len(OWNERS), len(FIXED_ADMINS))
    from types import SimpleNamespace
    return SimpleNamespace(is_admin=is_admin, owners=OWNERS)
