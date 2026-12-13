"""ex3_enemy — دشمن/دوست دشمن (پاسخ خودکار با متن‌های خودت)، عشق، هشدار، درباره، حذف خودکار.

نکته: لیست متن‌های «فحش» به‌صورت پیش‌فرض خالی است و فقط متن‌هایی که خودت اضافه می‌کنی ارسال می‌شود.
استفاده از این قابلیت ممکن است باعث حساس‌شدن تلگرام روی اکانت شود؛ مسئولیتش با خودت است.
"""
import asyncio
import random
import re
import time
from datetime import datetime

from telethon import events, functions, types

from modules.selff.ex3_base import log

SCOPES = (("", "all"), (" پیوی", "pv"), (" گروه", "group"), (" اینجا", "here"))

_ENEMY_SHAPE = {"all": [], "pv": [], "group": [], "here": {}}


def _ensure_shape(store, kind):
    """Guarantee store[kind] has all/pv/group/here with the right types.

    Fixed: old or partially-written settings dumps could leave ``enemy``/
    ``friend`` as ``{}`` or ``null``, which crashed every list command with
    ``KeyError: 'all'`` / ``KeyError: 'here'``. Existing values are preserved.
    """
    d = store.get(kind)
    if not isinstance(d, dict):
        d = {}
    for sc, dv in _ENEMY_SHAPE.items():
        if isinstance(dv, list):
            if not isinstance(d.get(sc), list):
                d[sc] = []
        elif not isinstance(d.get(sc), dict):
            d[sc] = {}
    store[kind] = d
    return d


def install(B):
    m, store, say, cmd = B.m, B.store, B.say, B.cmd
    C = lambda: B.C  # noqa: E731

    def _lst(kind, scope, cid=None):
        d = _ensure_shape(store, kind)
        if scope == "here":
            return d["here"].setdefault(str(cid), [])
        return d[scope]

    # ── قالب پاسخ‌ها: دقیقاً مثل «تنظیم دشمن» در الگوی مرجع ─────────────
    # همهٔ پاسخ‌های این ماژول یک شکل دارند:
    #   ➺ <متن نتیجه>  ( <نام> - <آیدی> )
    # متن نتیجه در خط اول و شناسه در پرانتز؛ بدون خطوط اضافه.
    OK, NO = "➺", "❌"

    def _who(name, uid, *, name_style="italic"):
        """بخش شناسهٔ کاربر: ( نام - آیدی ) — همیشه در یک قالب."""
        return f" ( {name} - {uid} )"

    def _plural(kind):
        return "دشمنان" if kind == "enemy" else "دوستان دشمن"

    def _bad_reply():
        return "لطفا روی پیام یک کاربر ریپلی کنید و یا نام کاربری کاربر رو جلوی دستور قرار بدید!"

    def _mk_set(kind, scope, label):
        async def h(event, arg):
            uid, ent = await B.user_ref(event, arg)
            if not uid:
                return await say(event, _bad_reply())
            lst = _lst(kind, scope, event.chat_id)
            already = uid in lst
            if not already:
                lst.append(uid)
                store.save()
            name = B.m.display(ent) if ent is not None else str(uid)
            where = {"all": "همه جا", "pv": "پیوی", "group": "گروه", "here": "همین چت"}[scope]
            head = (f"{OK} کاربر از قبل در لیست {_plural(kind)} بود!"
                    if already else f"{OK} کاربر به {_plural(kind)} اضافه شد!")
            curses = getattr(m, "CURSES", []) or []
            manual = store["insults" if kind == "enemy" else "insults_friend"]
            note = "" if (curses or manual) else (
                f"\n{NO} لیست متن‌ها خالی است  ( fosh.txt یا "
                f"{B.PREFIX}افزودن فحش{' دوست' if kind == 'friend' else ''} متن )")
            await say(event, f"{head}{_who(name, uid)}\n"
                             f"{OK} محدوده : {where}\n"
                             f"{OK} فعال‌سازی : {B.PREFIX}فحش روشن{note}")
        return h

    def _mk_del(kind, scope, label, everywhere=False):
        async def h(event, arg):
            uid, ent = await B.user_ref(event, arg)
            if not uid:
                return await say(event, _bad_reply())
            n = 0
            d = _ensure_shape(store, kind)
            groups = [d["all"], d["pv"], d["group"], *d["here"].values()] \
                if everywhere else [_lst(kind, scope, event.chat_id)]
            for lst in groups:
                while uid in lst:
                    lst.remove(uid)
                    n += 1
            store.save()
            name = B.m.display(ent) if ent is not None else str(uid)
            if n:
                await say(event, f"{OK} کاربر از لیست {_plural(kind)} حذف شد!"
                                 f"{_who(name, uid)}")
            else:
                await say(event, f"{OK} کاربر در لیست {_plural(kind)} نبود!"
                                 f"{_who(name, uid)}")
        return h

    for kind, label in (("enemy", "دشمن"), ("friend", "دوست دشمن")):
        for suf, scope in SCOPES:
            cmd(f"تنظیم {label}{suf}", args=True)(_mk_set(kind, scope, label))
            cmd(f"حذف {label}{suf}", args=True)(_mk_del(kind, scope, label))
            cmd(f"پاکسازی {label}{suf}", args=True)(_mk_del(kind, scope, label, everywhere=(suf == "")))

    async def _show_lists(event, arg):
        lines = []
        for kind, label in (("enemy", "دشمن"), ("friend", "دوست دشمن")):
            d = _ensure_shape(store, kind)
            lines.append(f"😈 {label}: همه={len(d['all'])} پیوی={len(d['pv'])} گروه={len(d['group'])} "
                         f"چت‌های خاص={sum(len(v) for v in d['here'].values())}")
        n_curses = len(getattr(m, "CURSES", []) or [])
        lines.append(f"{B.ic(store['enemy_on'])} فحش: {B.st(store['enemy_on'])} | fosh.txt: {n_curses} | دستی: {len(store['insults'])} / دوست: {len(store['insults_friend'])}")
        lines.append(f"\nتنظیم: {B.PREFIX}تنظیم دشمن [پیوی|گروه|اینجا] (ریپلای)\nحذف: {B.PREFIX}حذف دشمن | {B.PREFIX}پاکسازی دشمن\nوضعیت کاربر: {B.PREFIX}دریافت دشمن")
        await say(event, "\n".join(lines))
    cmd("دشمن")(_show_lists)
    cmd("لیست دشمن")(_show_lists)
    cmd("دوست دشمن")(_show_lists)

    @cmd("دریافت دشمن", args=True)
    async def c_enemy_get(event, arg):
        uid, _ = await B.user_ref(event, arg)
        if not uid:
            return await say(event, _bad_reply())
        found = []
        for kind, label in (("enemy", "دشمن"), ("friend", "دوست دشمن")):
            d = _ensure_shape(store, kind)
            for sc in ("all", "pv", "group"):
                if uid in d[sc]:
                    found.append(f"{label} ({sc})")
            for cid, l in d["here"].items():
                if uid in l:
                    found.append(f"{label} (چت {cid})")
        await say(event, f"😈 {uid}:\n" + ("\n".join(found) or "در هیچ حالتی نیست."))

    B.flag("فحش", "پاسخ خودکار دشمن‌ها", "enemy_on")
    B.text_list("insults", "متن دشمن", ("افزودن فحش",), ("حذف فحش",), ("لیست فحش",), ("پاکسازی لیست فحش",))
    B.text_list("insults_friend", "متن دوست دشمن", ("افزودن فحش دوست",), ("حذف فحش دوست",), ("لیست فحش دوست",),
                ("پاکسازی لیست فحش دوست",))

    def _mk_upload(key):
        async def h(event, arg):
            r = await event.get_reply_message()
            if not r or not r.file:
                return await say(event, "❌ خطا  ( روی یک فایل متنی ریپلای کن — هر خط یک متن )")
            data = await r.download_media(file=bytes)
            lines = [x.strip() for x in data.decode("utf-8", "ignore").splitlines() if x.strip()]
            store[key].extend(lines[:2000])
            store.save()
            await say(event, f"➺ متن‌ها اضافه شد  ( {len(lines)} خط )")
        return h
    cmd("اپلود فحش")(_mk_upload("insults"))
    cmd("اپلود فحش دوست")(_mk_upload("insults_friend"))

    B.flag("زمان دشمن", "فاصلهٔ بین پاسخ‌های دشمن", "enemy_gap_on")

    @cmd("تنظیم زمان دشمن", args=True)
    async def c_enemy_gap(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit():
            return await say(event, f"❌ خطا  ( مثال : {B.PREFIX}تنظیم زمان دشمن 20 )")
        store["enemy_gap"] = int(a)
        await say(event, f"➺ فاصلهٔ پاسخ‌ها تنظیم شد  ( حداقل {a} ثانیه )")

    @cmd("تنظیم مکث", args=True)
    async def c_enemy_pause(event, arg):
        mt = re.fullmatch(r"\s*(\d+)\s*[-,،]\s*(\d+)\s*", B.norm(arg))
        if not mt:
            return await say(event, f"❌ خطا  ( مثال : {B.PREFIX}تنظیم مکث 2-5 )")
        a, b = sorted((int(mt.group(1)), int(mt.group(2))))
        store["enemy_pause"] = [a, b]
        await say(event, f"➺ مکث قبل از ارسال تنظیم شد  ( بین {a} تا {b} ثانیه تایپینگ )")

    B.flag("حذف پیام دشمن", "حذف پیام دشمن", "enemy_del")

    def _sig(key, label):
        async def s(event, arg):
            r = await event.get_reply_message()
            t = arg.strip() or (r.raw_text if r else "")
            if not t:
                return await say(event, "❌ خطا  ( متن امضا را بنویس )")
            store[key] = t
            await say(event, "➺ امضا تنظیم شد")

        async def d(event, arg):
            store[key] = ""
            await say(event, "➺ امضا حذف شد")
        return s, d
    for key, nm in (("enemy_sig", "دشمن"), ("friend_sig", "دوست دشمن")):
        s, d = _sig(key, nm)
        cmd(f"تنظیم امضا {nm}", args=True)(s)
        cmd(f"حذف امضا {nm}")(d)

    def _role(event):
        uid, cid = event.sender_id, str(event.chat_id)
        for kind in ("friend", "enemy"):            # دوستِ دشمن اولویت دارد
            d = _ensure_shape(store, kind)
            if (uid in d["all"] or (event.is_private and uid in d["pv"]) or (event.is_group and uid in d["group"])
                    or uid in d["here"].get(cid, [])):
                return kind
        return None

    async def on_enemy(event):
        if not B.active() or event.out or not store["enemy_on"] or event.sender_id in (None, 777000):
            return
        kind = _role(event)
        if not kind:
            return
        # فحش‌ها از fosh.txt (CURSES) + لیست دستی insults / insults_friend
        curses = list(getattr(m, "CURSES", []) or [])
        if kind == "enemy":
            pool = curses + list(store.get("insults") or [])
        else:
            pool = list(store.get("insults_friend") or []) or curses
        if not pool:
            return
        if store["enemy_gap_on"] and not m.allowed(event.sender_id, "enemy", store["enemy_gap"]):
            return
        pause = store.get("enemy_pause")
        if not isinstance(pause, (list, tuple)) or len(pause) < 2:
            pause = [0, 0]
        lo, hi = pause[0], pause[1]
        peer = await event.get_input_chat()
        if hi:
            try:
                await C()(functions.messages.SetTypingRequest(peer=peer, action=types.SendMessageTypingAction()))
            except Exception:
                pass
            await asyncio.sleep(random.uniform(lo, hi))
        text = random.choice(pool)
        sig = store["enemy_sig"] if kind == "enemy" else store["friend_sig"]
        if sig:
            text += "\n" + sig
        await event.reply(text[:4000])
        if store["enemy_del"]:
            try:
                await event.delete(revoke=event.is_private)
            except Exception:
                pass

    # ═════════════ عشق (۰۰:۰۰ شب) ═════════════
    B.flag("عشق", "پیام نیمه‌شب", "love_on")
    B.user_list("love_users", "لیست عشق", ("تنظیم عشق",), ("حذف عشق",), ("عشق ها",), ("پاکسازی عشق ها",))
    B.text_list("love_texts", "متن عشق", ("متن عشق جدید",), ("حذف متن عشق",), ("متن عشق ها",), ("پاکسازی متن عشق ها",))

    # ═════════════ هشدار (روزانه در ساعت مشخص) ═════════════
    B.flag("هشدار", "هشدارهای روزانه", "warning_on")

    @cmd("هشدار جدید", args=True)
    async def c_alarm_new(event, arg):
        mt = re.match(r"^(\d{1,2}):(\d{2})\s+(.+)$", B.norm(arg).strip(), re.S)
        if not mt or int(mt.group(1)) > 23 or int(mt.group(2)) > 59:
            return await say(event, f"❌ خطا  ( مثال : {B.PREFIX}هشدار جدید 08:30 صبح بخیر )")
        store["alarms"].append({"chat": event.chat_id, "t": f"{int(mt.group(1)):02d}:{mt.group(2)}", "text": mt.group(3)})
        store.save()
        await say(event, f"➺ هشدار روزانه ثبت شد  ( {store['alarms'][-1]['t']} - همین چت )\n"
                       f"➺ فعال‌سازی : {B.PREFIX}هشدار روشن")

    @cmd("حذف هشدار", args=True)
    async def c_alarm_del(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or not 1 <= int(a) <= len(store["alarms"]):
            return await say(event, "❌ خطا  ( شمارهٔ هشدار را بده )")
        store["alarms"].pop(int(a) - 1)
        store.save()
        await say(event, "➺ هشدار حذف شد")

    @cmd("هشدار ها")
    async def c_alarms(event, arg):
        lines = [f"{i}. {a['t']} | چت {a['chat']} | {a['text'][:40]}" for i, a in enumerate(store["alarms"], 1)]
        await say(event, "⏰ هشدارها:\n" + ("\n".join(lines) or "—"))

    # ═════════════ درباره گروه/کانال ═════════════
    async def _about_after(val, event):
        store["about_on"] = bool(store["about_chats"])

    B.chat_flag("درباره", "بیوی خودکار چت", "about_chats", after=_about_after)

    @cmd("تنظیم درباره", args=True)
    async def c_about_set(event, arg):
        r = await event.get_reply_message()
        t = arg.strip() or (r.raw_text if r else "")
        if not t:
            return await say(event, "❌ خطا  ( متن را بنویس — متغیرها : {time} {date} {jdate} )")
        store["about_text"] = t
        await say(event, "➺ متن درباره تنظیم شد")

    # ═════════════ حذف خودکار پیام ═════════════
    B.alias(["حذف روشن"], "حذف خودکار روشن")
    B.alias(["حذف خاموش"], "حذف خودکار خاموش")
    _pending = {}

    @cmd("حذف خودکار", args=True)
    async def c_autodel_msg(event, arg):
        r = await event.get_reply_message()
        a = B.norm(arg).strip()
        if not r or not a.isdigit() or int(a) < 1:
            return await say(event, f"❌ خطا  ( روی پیام ریپلای کن — مثال : {B.PREFIX}حذف خودکار 5 )")
        mins = int(a)

        async def later():
            await asyncio.sleep(mins * 60)
            try:
                await C().delete_messages(event.chat_id, [r.id])
            except Exception:
                pass
            _pending.pop((event.chat_id, r.id), None)
        _pending[(event.chat_id, r.id)] = B.spawn(later())
        await say(event, f"➺ حذف خودکار تنظیم شد  ( {mins} دقیقه )")

    @cmd("لغو حذف خودکار")
    async def c_autodel_cancel(event, arg):
        r = await event.get_reply_message()
        t = _pending.pop((event.chat_id, r.id), None) if r else None
        if t:
            t.cancel()
        await say(event, "➺ حذف خودکار لغو شد" if t else "❌ خطا  ( برای این پیام حذف خودکاری نیست )")

    # ═════════════ حلقهٔ زمان‌بندی‌ها ═════════════
    _fired = {}

    async def timed_loop():
        last_love = ""
        while True:
            await asyncio.sleep(20)
            try:
                if not B.active():
                    continue
                now = datetime.now(m.TZ)
                hhmm = now.strftime("%H:%M")
                today = now.strftime("%Y-%m-%d")
                if store["warning_on"]:
                    for i, a in enumerate(list(store["alarms"])):
                        if a["t"] == hhmm and _fired.get(i) != today + hhmm:
                            _fired[i] = today + hhmm
                            try:
                                await C().send_message(a["chat"], m.render(a["text"]), parse_mode=None)
                            except Exception:
                                log.debug("alarm failed", exc_info=True)
                if store["love_on"] and hhmm == "00:00" and last_love != today:
                    last_love = today
                    for uid in list(store["love_users"]):
                        try:
                            txt = random.choice(store["love_texts"]) if store["love_texts"] else "00:00"
                            await C().send_message(uid, m.render(txt), parse_mode=None)
                            await asyncio.sleep(2)
                        except Exception:
                            log.debug("love failed", exc_info=True)
                if store["about_on"] and store.get("about_text") and now.second < 25 and now.minute % 1 == 0:
                    for cid in list(store["about_chats"]):
                        try:
                            await C()(functions.messages.EditChatAboutRequest(
                                peer=await C().get_input_entity(cid), about=m.render(store["about_text"])[:255]))
                        except Exception as e:
                            if "NOT_MODIFIED" not in str(e):
                                log.debug("about failed: %s", e)
            except Exception:
                log.debug("timed loop failed", exc_info=True)

    return {"handlers": [(on_enemy, events.NewMessage(incoming=True))], "loops": [timed_loop]}
