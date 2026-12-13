"""ex3_base — ابزارهای مشترک ماژول‌های extras3 (v5.6).

شامل:
  • سیستم «ریلم» (Realm): مقصد خروجی هر قابلیت (ذخیره، نظارت، ترجمه، آنتی‌لاگین ...)
  • حل‌کنندهٔ کاربر (ریپلای / @یوزرنیم / آیدی عددی)
  • نگه‌داری محتوا (هر نوع پیام) برای پاسخ سریع / پیام خودکار
  • سازندهٔ دستورهای لیست (افزودن / حذف / نمایش / پاکسازی)
"""
import asyncio
import json
import logging
import re
import urllib.parse
import urllib.request

log = logging.getLogger("topy.ex3")

# نام فارسی قابلیت  ->  کلید ریلم  (دستور: «تنظیم <نام> ریلم»)
REALM_FEATURES = {
    "ذخیره": "save_group",
    "ذخیره پیوی": "save_pv",
    "ذخیره پروفایل": "save_profile",
    "ذخیره تگ": "save_tag",
    "حالت ترجمه": "tr_mode",
    "انتی لاگین": "anti_login",
    "آنتی لاگین": "anti_login",
    "ذخیره حذف": "save_delete",
    "ذخیره ویرایش": "save_edit",
    "ذخیره زماندار": "save_ttl",
    "ذخیره عضویت اجباری": "save_fj",
    "ذخیره خواندن ها": "save_read",
    "ذخیره استوری": "save_story",
    "نظارت": "watch",
}


def fa_num(n) -> str:
    return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


class Base:
    def __init__(self, m):
        self.m = m
        self.store = m.store
        self.cmd = m.cmd
        self.say = m.say
        self.PREFIX = m.PREFIX
        self.norm = m.norm
        self._tasks = set()

    # ───────────── عمومی ─────────────
    @property
    def C(self):
        return self.m.client

    def active(self) -> bool:
        return self.m.is_active()

    def spawn(self, coro):
        t = asyncio.create_task(coro)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)
        return t

    async def run(self, fn, *a):
        return await asyncio.get_running_loop().run_in_executor(None, lambda: fn(*a))

    @staticmethod
    def st(v) -> str:
        return "روشن" if v else "خاموش"

    @staticmethod
    def ic(v) -> str:
        return "✅" if v else "⛔"

    def call_cmd(self, name):
        """گرفتن تابع یک دستور ثبت‌شده با نامش (برای ساخت نام‌های هم‌ارز)."""
        ent = self.m.COMMANDS.get(self.norm(name).lower())
        return ent[0] if ent else None

    def alias(self, new_names, old_name, args=False):
        """دستور جدید که دقیقاً همان کار یک دستور قبلی را می‌کند."""
        names = [new_names] if isinstance(new_names, str) else list(new_names)

        async def h(event, arg):
            f = self.call_cmd(old_name)
            if f is None:
                return await self.say(event, f"❌ دستور {old_name} در این نسخه نیست.")
            return await f(event, arg)

        self.cmd(*names, args=args)(h)

    # ───────────── ریلم ─────────────
    def realm(self, feature):
        r = (self.store.get("realms") or {}).get(feature)
        return r if r else "me"

    def _bot_send(self, chat, text) -> bool:
        token = self.store.get("api_token") or ""
        if not token:
            return False
        try:
            data = urllib.parse.urlencode({"chat_id": chat, "text": text[:4000]}).encode()
            req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
            with urllib.request.urlopen(req, timeout=15) as r:
                return bool(json.loads(r.read().decode()).get("ok"))
        except Exception:
            log.warning("bot-mode send failed", exc_info=True)
            return False

    async def realm_dest(self, feature):
        """مقصد ریلم؛ اگر چت مقصد قابل‌دسترس نباشد به Saved Messages برمی‌گردد (خروجی گم نشود)."""
        dest = self.realm(feature)
        if dest == "me":
            return dest
        try:
            await self.C.get_input_entity(dest)
            return dest
        except Exception:
            log.warning("realm %s -> %s unreachable; falling back to Saved Messages", feature, dest)
            return "me"

    async def to_realm(self, feature, text=None, file=None, caption=None):
        """ارسال خروجی یک قابلیت به ریلم تنظیم‌شده (پیش‌فرض: Saved Messages).
        اگر «حالت ربات» روشن باشد متن‌ها با ربات تنظیم‌شده ارسال می‌شوند."""
        dest = await self.realm_dest(feature)
        try:
            if (file is None and self.store.get("bot_mode") and self.store.get("api_token")
                    and isinstance(dest, int)):
                if await self.run(self._bot_send, dest, text or ""):
                    return True
            if file:
                await self.C.send_file(dest, file, caption=(caption or text or "")[:1000], parse_mode=None)
            else:
                await self.C.send_message(dest, (text or "")[:4000], parse_mode=None)
            return True
        except Exception:
            log.warning("realm send failed (%s)", feature, exc_info=True)
            return False

    async def forward_to_realm(self, feature, msg, fallback_text=None):
        dest = await self.realm_dest(feature)
        try:
            await self.C.forward_messages(dest, msg)
            return True
        except Exception:
            if fallback_text is not None:
                return await self.to_realm(feature, fallback_text)
            return False

    # ───────────── کاربر و چت ─────────────
    async def user_ref(self, event, arg=""):
        """(uid, entity) از ریپلای، سپس @یوزرنیم/آیدی در آرگومان، سپس پیوی."""
        r = await event.get_reply_message()
        if r and r.sender_id:
            try:
                return r.sender_id, await r.get_sender()
            except Exception:
                return r.sender_id, None
        a = self.norm(arg or "").strip().split()
        if a:
            a0 = a[0]
            try:
                ent = await self.C.get_entity(int(a0) if re.fullmatch(r"-?\d+", a0) else a0)
                return ent.id, ent
            except Exception:
                if re.fullmatch(r"\d+", a0):
                    return int(a0), None
        if event.is_private:
            try:
                return event.chat_id, await event.get_chat()
            except Exception:
                return event.chat_id, None
        return None, None

    async def name_of(self, uid) -> str:
        try:
            return self.m.display(await self.C.get_entity(uid))
        except Exception:
            return str(uid)

    async def chat_ref(self, arg, event=None):
        """چت از آیدی عددی / @یوزرنیم / لینک؛ بدون آرگومان = چت فعلی."""
        a = self.norm(arg or "").strip()
        if not a:
            return event.chat_id if event else None
        try:
            from telethon import utils
            ent = await self.C.get_entity(int(a) if re.fullmatch(r"-?\d+", a) else a)
            return utils.get_peer_id(ent)
        except Exception:
            return None

    # ───────────── نگه‌داری محتوا ─────────────
    async def stash(self, msg) -> dict:
        """ذخیرهٔ یک پیام (هر نوع محتوا) در Saved Messages و برگرداندن رکورد آن."""
        try:
            fm = await self.C.forward_messages("me", msg)
            fm = fm[0] if isinstance(fm, list) else fm
            return {"mid": fm.id, "text": (msg.raw_text or "")[:200]}
        except Exception:
            return {"text": msg.raw_text or ""}

    async def send_rec(self, chat, rec, reply_to=None):
        if rec.get("mid"):
            try:
                sm = await self.C.get_messages("me", ids=rec["mid"])
                if sm:
                    return await self.C.send_message(chat, sm, reply_to=reply_to)
            except Exception:
                log.warning("send_rec media failed", exc_info=True)
        if rec.get("text"):
            return await self.C.send_message(chat, rec["text"], reply_to=reply_to, parse_mode=None)

    # ───────────── سازندهٔ دستور لیست ─────────────
    def text_list(self, key, title, add, remove, show, clear):
        """لیست متنی: add/remove/show/clear = نام‌های دستور (تاپل). حذف با شمارهٔ ردیف."""
        store = self.store

        async def _add(event, arg):
            if not arg:
                r = await event.get_reply_message()
                arg = (r.raw_text or "") if r else ""
            if not arg:
                return await self.say(event, f"❌ متن {title} را جلوی دستور بنویس.")
            store.setdefault(key, []).append(arg)
            store.save()
            await self.say(event, f"✅ {title} #{len(store[key])} ذخیره شد.")

        async def _rm(event, arg):
            a = self.norm(arg).strip()
            lst = store.setdefault(key, [])
            if not a.isdigit() or not 1 <= int(a) <= len(lst):
                return await self.say(event, f"❌ شمارهٔ {title} را بده (لیست: دستور نمایش).")
            lst.pop(int(a) - 1)
            store.save()
            await self.say(event, f"🗑 {title} حذف شد.")

        async def _show(event, arg):
            lst = store.get(key) or []
            body = "\n".join(f"{i}. {t[:90]}" for i, t in enumerate(lst, 1)) or "— خالی —"
            await self.say(event, f"📋 {title}:\n{body}")

        async def _clear(event, arg):
            store[key] = []
            store.save()
            await self.say(event, f"🧹 همهٔ {title} پاک شد.")

        self.cmd(*add, args=True)(_add)
        self.cmd(*remove, args=True)(_rm)
        self.cmd(*show)(_show)
        self.cmd(*clear)(_clear)

    def user_list(self, key, title, add, remove, show, clear, on_add=None):
        """لیست کاربران (uid). افزودن با ریپلای / @یوزر / آیدی."""
        store = self.store

        async def _add(event, arg):
            uid, ent = await self.user_ref(event, arg)
            if not uid:
                return await self.say(event, "لطفا روی پیام یک کاربر ریپلی کنید و یا نام کاربری کاربر رو جلوی دستور قرار بدید!")
            lst = store.setdefault(key, [])
            if uid not in lst:
                lst.append(uid)
                store.save()
            if on_add:
                await on_add(uid)
            name = await self.name_of(uid)
            await self.say(event, f"❈ کاربر به {title} اضافه شد!  ( {name} - {uid} )")

        async def _rm(event, arg):
            uid, _ = await self.user_ref(event, arg)
            lst = store.setdefault(key, [])
            if uid in lst:
                lst.remove(uid)
                store.save()
                return await self.say(event, f"❈ کاربر از {title} حذف شد!  ( {uid} )")
            await self.say(event, f"❈ خطا  ( در {title} نبود )")

        async def _show(event, arg):
            lst = store.get(key) or []
            lines = [f"{i}. {await self.name_of(u)} - {u}" for i, u in enumerate(lst[:60], 1)]
            await self.say(event, f"❈ لیست {title}  ( تعداد : {len(lst)} )\n" + ("\n".join(lines) or "خالی"))

        async def _clear(event, arg):
            store[key] = []
            store.save()
            await self.say(event, f"❈ لیست {title} پاک شد!")

        self.cmd(*add, args=True)(_add)
        self.cmd(*remove, args=True)(_rm)
        self.cmd(*show)(_show)
        self.cmd(*clear)(_clear)

    def flag(self, names, label, key, after=None):
        """دستورهای «<نام> روشن/خاموش» برای یک کلید بولی سراسری."""
        def mk(val):
            async def h(event, arg):
                self.store[key] = val
                if after:
                    await after(val, event)
                await self.say(event, f"{self.ic(val)} {label}: {self.st(val)}")
            return h
        for n in ([names] if isinstance(names, str) else names):
            for val in (True, False):
                self.cmd(f"{n} {self.st(val)}")(mk(val))

    def chat_flag(self, names, label, list_key, glob_key=None, after=None):
        """«<نام> روشن/خاموش» برای چت فعلی و «<نام> همگانی روشن/خاموش» برای همه."""
        def mk_chat(val):
            async def h(event, arg):
                lst = self.store.setdefault(list_key, [])
                cid = event.chat_id
                # نرمال‌سازی int برای جلوگیری از تداخل str/int
                clean = []
                for x in list(lst):
                    try:
                        clean.append(int(x))
                    except Exception:
                        pass
                lst[:] = clean
                if val and cid not in lst:
                    lst.append(cid)
                if not val and cid in lst:
                    lst.remove(cid)
                self.store.save()
                if after:
                    await after(val, event)
                await self.say(event, f"{self.ic(val)} {label} (این چت): {self.st(val)}")
            return h

        def mk_glob(val):
            async def h(event, arg):
                self.store[glob_key] = val
                if after:
                    await after(val, event)
                await self.say(event, f"{self.ic(val)} {label} همگانی: {self.st(val)}")
            return h

        for n in ([names] if isinstance(names, str) else names):
            for val in (True, False):
                self.cmd(f"{n} {self.st(val)}")(mk_chat(val))
                if glob_key:
                    self.cmd(f"{n} همگانی {self.st(val)}")(mk_glob(val))
