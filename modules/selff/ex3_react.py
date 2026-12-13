"""ex3_react — پنل انتخاب ری‌اکشن (Reaction picker) مطابق الگوی مرجع.

الگوی مرجع (SelfHelperBot) سه بخش دارد:

۱) «ری‌اکشن» — انتخاب ایموجی برای یک کاربر خاص:
       ❈ حالتی که میخواهید روشن/خاموش کنید را انتخاب کنید
       ( صفحه 2 )
       با موفقیت واکنش های خود را انتخاب کنید
   دکمه‌ها: «تک هستگانی (❌) | تک گیوه ای (❌) | ... | تک پیوی ها (❌) | تک کرده ها (❌)»

۲) «ری اکشن های همگانی» — ایموجی‌هایی که به‌صورت همگانی روی همهٔ پیام‌ها زده میشود:
       تک هستگانی / تک گروه ها / تک پیوی ها / تک همگانی / تک / ...

۳) «واکنش همگانی» — تنظیم یک ایموجی واحد برای همه.

هر دکمه با ‹✔️› یا ‹❌› وضعیت روشن/خاموش را نشان میدهد و در انتها شمارهٔ صفحه
(۱) تا (۱۰) و «لغو»/«بستن» میآید.
"""
from telethon import events, functions, types

from modules.selff.ex3_base import log

# ── گروه‌های واکنش مطابق الگوی مرجع ──────────────────────────────────────
# هر گروه: (عنوان، کلید ذخیره‌سازی، فهرست ایموجی‌ها)
REACT_GROUPS = [
    ("تک هستگانی", "react_hasti", ["😀", "😃", "😄", "😁", "😆", "😅", "🤣", "😂", "🙂", "🙃"]),
    ("تک گیوه ای", "react_golve", ["😉", "😊", "😇", "🥰", "😍", "🤩", "😘", "😗", "😚", "😙"]),
    ("تک خودکار", "react_khodkar", ["😋", "😛", "😜", "🤪", "😝", "🤑", "🤗", "🤭", "🤫", "🤔"]),
    ("تک پیام رسان", "react_payam", ["🤐", "🤨", "😐", "😑", "😶", "😏", "😒", "🙄", "😬", "😌"]),
    ("تک چشمک", "react_chashm", ["😔", "😪", "🤤", "😴", "😷", "🤒", "🤕", "🤢", "🤮", "🤧"]),
    ("تک میخک", "react_mikhak", ["🥵", "🥶", "🥴", "😵", "🤯", "🤠", "🥳", "😎", "🤓", "🧐"]),
    ("تک پرچم", "react_parcham", ["😀", "😃", "😄", "😁", "😆", "😅", "🤣", "😂", "🙂", "🙃"]),
    ("تک قلب", "react_ghalb", ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "💔"]),
    ("تک حیوان", "react_hayvan", ["🐶", "🐱", "🐭", "🐹", "🐰", "🦊", "🐻", "🐼", "🐨", "🐯"]),
    ("تک گاو", "react_gav", ["🐮", "🐷", "🐸", "🐵", "🐔", "🐧", "🐦", "🦆", "🦅", "🦉"]),
    ("تک طلایی", "react_talaei", ["🟡", "🟠", "🔴", "🟣", "🔵", "🟢", "⚪", "⚫", "🟤", "🟦"]),
    ("تک سفید", "react_sefid", ["🌕", "🌖", "🌗", "🌘", "🌑", "🌒", "🌓", "🌔", "🌙", "⭐"]),
    ("تک سفید و قرمز", "react_sefid_qermez", ["🩷", "💗", "💖", "💘", "💝", "💞", "💕", "❣️", "💔", "❤️"]),
    ("تک شکر", "react_shokr", ["👍", "👎", "👌", "🤌", "🤏", "✌️", "🤞", "🫰", "🤟", "🤘"]),
    ("تک دست", "react_dast", ["👏", "🙌", "👐", "🤲", "🤝", "🙏", "💪", "🦾", "🧠", "👀"]),
    ("تک نوشیدنی", "react_nooshidani", ["🍷", "🍺", "🍻", "🥂", "🍸", "🍹", "🧉", "🍾", "🍾", "🥃"]),
    ("تک اعداد", "react_adad", ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]),
    ("تک تایپینگ", "react_tayping", ["⌛", "⏳", "⏰", "🌙", "🌛", "🌜", "⭐", "🌟", "✨", "⚡"]),
    ("تک فونت انگلیسی", "react_font_en", ["🅰️", "🅱️", "🅲️", "🅳️", "🅴️", "🅵️", "🅶️", "🅷️", "🅸️", "🅹️"]),
    ("تک فونت فارسی", "react_font_fa", ["🅰️", "🅱️", "🅲️", "🅳️", "🅴️", "🅵️", "🅶️", "🅷️", "🅸️", "🅹️"]),
]

# نام‌هایی که در الگوی مرجع «کلیک اینجا» در پیام واکنش میآید
REACT_SECTIONS = [
    ("تک هستگانی", "react_hasti"),
    ("تک گیوه ای", "react_golve"),
    ("تک خودکار", "react_khodkar"),
    ("تک پیام رسان", "react_payam"),
    ("تک چشمک", "react_chashm"),
    ("تک میخک", "react_mikhak"),
    ("تک پرچم", "react_parcham"),
    ("تک قلب", "react_ghalb"),
    ("تک حیوان", "react_hayvan"),
    ("تک گاو", "react_gav"),
    ("تک طلایی", "react_talaei"),
    ("تک سفید", "react_sefid"),
    ("تک سفید و قرمز", "react_sefid_qermez"),
    ("تک شکر", "react_shokr"),
    ("تک دست", "react_dast"),
    ("تک نوشیدنی", "react_nooshidani"),
    ("تک اعداد", "react_adad"),
    ("تک تایپینگ", "react_tayping"),
    ("تک فونت انگلیسی", "react_font_en"),
    ("تک فونت فارسی", "react_font_fa"),
]


def install(B):
    m, store, say, cmd = B.m, B.store, B.say, B.cmd
    C = lambda: B.C  # noqa: E731

    def _mark(v):
        return "✔️" if v else "❌"

    def _state(key):
        """(فعال است؟، ایموجی انتخاب‌شده)"""
        if key == "react_global":
            return bool(store.get("reaction_all")), store.get("reaction_all") or ""
        val = store.get(key)
        if isinstance(val, str) and val:
            return True, val
        return bool(val), ""

    async def _set_group(event, key, emoji):
        store[key] = emoji
        store.save()
        await say(event, f"✅ واکنش «{emoji}» برای «{_title(key)}» تنظیم شد.")

    def _title(key):
        for t, k in REACT_SECTIONS:
            if k == key:
                return t
        return key

    # ── واکنش برای یک کاربر خاص ────────────────────────────────────────
    @cmd("واکنش", "واکنش خودکار", args=True)
    async def c_react_user(event, arg):
        """`.واکنش` — روشن/خاموش کردن واکنش خودکار روی پیام.

        Fixed: در نسخهٔ نیمهویرایششده `.واکنش` فقط یک واکنش پیشفرض 👍 برای
        کاربر ثبت میکرد و «روشن/خاموش» نداشت. الگوی مرجع میگوید این دستور
        واکنش روی پیام را روشن/خاموش میکند، پس حالا:
          `.واکنش` / `.واکنش روشن` / `.واکنش خاموش` → clamp کلی
          `.واکنش` روی یک پیام (ریپلای) → واکنش اختصاصی آن کاربر
        """
        a = B.norm(arg or "").strip()
        on_word = "روشن" in a
        off_word = "خاموش" in a
        r = await event.get_reply_message()
        if a and (on_word or off_word):
            store["react_on"] = on_word and not off_word
            store.save()
            return await say(event, f"➺ واکنش روی پیام {B.st(store['react_on'])}")
        if r and r.sender_id:
            uid = r.sender_id
            reactions = store.get("reactions")
            if not isinstance(reactions, dict):
                reactions = {}
                store["reactions"] = reactions
            cur = reactions.get(str(uid))
            if cur:
                reactions.pop(str(uid), None)
                store.save()
                return await say(event, f"➺ واکنش کاربر {uid} حذف شد")
            reactions[str(uid)] = "👍"
            store.save()
            return await say(event, f"➺ واکنش پیشفرض کاربر {uid} تنظیم شد  ( 👍 )")
        if not a:
            store["react_on"] = not bool(store.get("react_on", True))
            store.save()
            return await say(event, f"➺ واکنش روی پیام {B.st(store['react_on'])}")
        a0 = a.split()[0]
        try:
            ent = await C().get_entity(int(a0) if a0.lstrip("-").isdigit() else a0)
            uid = ent.id
        except Exception:
            return await say(event, "❌ خطا  ( کاربر پیدا نشد )")
        reactions = store.setdefault("reactions", {})
        reactions[str(uid)] = "👍"
        store.save()
        await say(event, f"➺ واکنش پیشفرض کاربر {uid} تنظیم شد  ( 👍 )")

    @cmd("واکنش کاربر", args=True)
    async def c_react_set_user(event, arg):
        """`.واکنش کاربر <آیدی> <ایموجی>` — واکنش اختصاصی برای یک کاربر."""
        a = B.norm(arg or "").strip().split()
        if len(a) < 2:
            return await say(event, f"❌ مثال: {B.PREFIX}واکنش کاربر 123456 👍")
        uid, emoji = a[0], " ".join(a[1:])
        reactions = store.get("reactions")
        if not isinstance(reactions, dict):
            reactions = {}
            store["reactions"] = reactions
        reactions[uid] = emoji
        store.save()
        await say(event, f"✅ واکنش «{emoji}» برای کاربر {uid} تنظیم شد.")

    @cmd("لیست واکنش کاربران")
    async def c_react_users(event, arg):
        reactions = store.get("reactions") or {}
        if not reactions:
            return await say(event, "📋 هیچ واکنش اختصاصی‌ای ثبت نشده.")
        lines = [f"• {uid} → {e}" for uid, e in reactions.items()]
        await say(event, "📋 واکنش کاربران:\n" + "\n".join(lines))

    @cmd("پاکسازی واکنش کاربران")
    async def c_react_clear(event, arg):
        store["reactions"] = {}
        store.save()
        await say(event, "🗑 همهٔ واکنش‌های اختصاصی پاک شد.")

    # ── واکنش همگانی (یک ایموجی برای همه) ───────────────────────────────
    @cmd("واکنش همگانی", args=True)
    async def c_react_global(event, arg):
        a = B.norm(arg or "").strip()
        if not a:
            cur = store.get("reaction_all")
            return await say(event, f"واکنش همگانی فعلی: {cur or '— (خاموش)'}")
        store["reaction_all"] = a
        store.save()
        await say(event, f"✅ واکنش همگانی روی «{a}» تنظیم شد.")

    # ── انتخاب گروه‌ها (تک هستگانی / تک گیوه ای / …) ─────────────────────
    @cmd("تک", args=True)
    async def c_react_group(event, arg):
        """`.تک هستگانی 😍` — انتخاب ایموجی گروه. `.تک` = لیست ۲۰ گروه.

        Fixed: نسخهٔ قبل فقط `.تک <نام>` را میگرفت و ایموجی را نمیتوانست
        تنظیم کند («تک هستگانی 😍» را بهعنوان نام گروه جستجو میکرد و خطا
        میداد)، در حالی که الگوی مرجع دقیقاً با همین دستور ایموجی را انتخاب
        میکند. اکنون آرگومان به «نام گروه + ایموجی» تجزیه میشود.
        """
        a = B.norm(arg or "").strip()
        if not a:
            lines = []
            for t, k in REACT_SECTIONS:
                on, emo = _state(k)
                lines.append(f"{t} {_mark(on)}" + (f" — {emo}" if emo else ""))
            await say(event, "🎭 گروه‌های واکنش:\n" + "\n".join(lines))
            return

        parts = a.split(None, 1)
        name = parts[0]
        emoji = parts[1].strip() if len(parts) > 1 else ""
        hit = None
        for t, k in REACT_SECTIONS:
            if name in (t.lower(), k.lower(), t.lower().replace("تک ", "")):
                hit = (t, k)
                break
        if not hit:
            return await say(event, "❌ چنین گروهی نیست. `.تک` بدون آرگومان لیست را نشان میدهد.")
        title, key = hit
        if emoji:
            store[key] = emoji
            store.save()
            return await say(event, f"➺ واکنش «{emoji}» برای «{title}» تنظیم شد")
        on, emo = _state(key)
        if not emo:
            return await say(event, f"❌ خطا  ( ایموجی «{title}» تنظیم نشده — مثال : {B.PREFIX}تک {title} 😍 )")
        store[key] = "" if on else emo
        store.save()
        await say(event, f"➺ {title} {B.st(not on)}  ( {emo} )")

    # ── خواندن واکنش ────────────────────────────────────────────────────
    B.chat_flag("خواندن واکنش", "خواندن خودکار اعلان واکنش",
                "read_reaction_chats", "read_reaction")

    async def on_reaction_read(event):
        """خواندن (Read) کردن اعلان واکنش‌هایی که خودمان زده‌ایم."""
        if not B.active():
            return
        try:
            from telethon.tl.types import UpdateMessageReactions  # noqa: F401
        except Exception:
            pass
        pid = getattr(event, "chat_id", None)
        if not (store.get("read_reaction") or pid in (store.get("read_reaction_chats") or [])):
            return
        try:
            await C()(functions.messages.ReadMessageContentsRequest(peer=await event.get_input_chat()))
        except Exception:
            log.debug("read reaction failed", exc_info=True)

    return {"handlers": [(on_reaction_read, events.Raw())], "loops": []}
