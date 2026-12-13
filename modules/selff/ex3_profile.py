"""ex3_profile — پروفایل: اسم/بیو/وضعیت/عنوان گروه/کانال تصادفی/اطلاعات من/کپی پروفایل."""
import asyncio
import io
import random
import re
from datetime import datetime

from telethon import functions, types

from modules.selff.ex3_base import log

CLOCKS = ["🕛", "🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗", "🕘", "🕙", "🕚"]
HALF = ["🕧", "🕜", "🕝", "🕞", "🕟", "🕠", "🕡", "🕢", "🕣", "🕤", "🕥", "🕦"]


def install(B):
    m, store, say, cmd = B.m, B.store, B.say, B.cmd
    C = lambda: B.C  # noqa: E731

    # ── اسم / بیو (لیست‌های چرخشی) ──
    B.alias(["اسم روشن"], "نام روشن")
    B.alias(["اسم خاموش"], "نام خاموش")
    B.text_list("rot_names", "اسم", ("اسم جدید",), ("حذف اسم",), ("اسم ها",), ("پاکسازی اسم ها",))
    B.text_list("rot_bios", "بیو", ("بیو افزودن",), ("حذف بیو",), ("بیو ها",), ("پاکسازی بیو ها",))
    B.alias(["تنظیم بیو"], "بیو", args=True)
    B.alias(["تنظیم اسم"], "نام", args=True)

    # ── وضعیت ایموجی (پرمیوم) ──
    B.text_list("status_list", "وضعیت", ("وضعیت جدید",), ("حذف وضعیت",), ("وضعیت ها",), ("پاکسازی وضعیت ها",))
    B.flag("وضعیت", "وضعیت ایموجی چرخشی", "status_on")
    B.flag("زمان وضعیت", "ساعت در اموجی وضعیت", "status_clock")
    _emoji_map = {}

    async def _load_map():
        if _emoji_map:
            return
        res = await C()(functions.account.GetDefaultEmojiStatusesRequest(hash=0))
        ids = [s.document_id for s in getattr(res, "statuses", []) if hasattr(s, "document_id")]
        docs = await C()(functions.messages.GetCustomEmojiDocumentsRequest(document_id=ids[:200]))
        for d in docs:
            for a in d.attributes:
                if isinstance(a, types.DocumentAttributeCustomEmoji):
                    _emoji_map.setdefault(a.alt, d.id)

    async def _set_status(char=None, doc_id=None):
        if doc_id is None:
            await _load_map()
            doc_id = _emoji_map.get(char) or _emoji_map.get(char.strip("\ufe0f"))
        if doc_id is None:
            raise ValueError(f"ایموجی «{char}» در وضعیت‌های پیش‌فرض نیست (از ایموجی پرمیوم استفاده کن).")
        await C()(functions.account.UpdateEmojiStatusRequest(emoji_status=types.EmojiStatus(document_id=doc_id)))

    @cmd("تنظیم وضعیت", args=True)
    async def c_set_status(event, arg):
        ents = event.message.entities or []
        ce = next((e for e in ents if isinstance(e, types.MessageEntityCustomEmoji)), None)
        try:
            await _set_status(arg.strip(), ce.document_id if ce else None)
        except Exception as e:
            return await say(event, f"❌ {e} (نیاز به اکانت پرمیوم)")
        await say(event, "✅ وضعیت تنظیم شد.")

    async def status_loop():
        tick = 0
        while True:
            await asyncio.sleep(60)
            tick += 1
            try:
                if not B.active():
                    continue
                if store.get("status_clock"):
                    now = datetime.now(m.TZ)
                    arr = HALF if now.minute >= 30 else CLOCKS
                    await _set_status(arr[now.hour % 12])
                elif store.get("status_on") and store["status_list"] and tick % 5 == 0:
                    await _set_status(random.choice(store["status_list"]).strip())
            except Exception:
                log.debug("status loop failed", exc_info=True)

    # ── آهنگ تصادفی پروفایل (بسته به نسخهٔ Telethon/لایه) ──
    B.flag("اهنگ تصادفی", "آهنگ تصادفی پروفایل", "music_rand")

    async def music_loop():
        while True:
            await asyncio.sleep(300)
            try:
                if not (B.active() and store.get("music_rand")):
                    continue
                if not (hasattr(functions.users, "GetSavedMusicRequest") and hasattr(functions.account, "SaveMusicRequest")):
                    continue
                res = await C()(functions.users.GetSavedMusicRequest(id=types.InputUserSelf(), offset=0, limit=50, hash=0))
                docs = getattr(res, "documents", [])
                if len(docs) > 1:
                    d = random.choice(docs)
                    await C()(functions.account.SaveMusicRequest(id=utils_input_doc(d), after_id=None))
            except Exception:
                log.debug("music loop failed", exc_info=True)

    def utils_input_doc(d):
        from telethon import utils
        return utils.get_input_document(d)

    # ── عنوان گروه (فقط مالک سوپرگروه) ──
    _o_new = B.call_cmd("عنوان جدید")
    _o_on = B.call_cmd("عنوان روشن")
    _o_off = B.call_cmd("عنوان خاموش")

    @cmd("عنوان جدید", args=True)
    async def c_gt_new(event, arg):
        if not event.is_group:
            return await _o_new(event, arg)
        if not arg:
            return await say(event, "❌ متن عنوان را بنویس. متغیرها: {time} {date} {jdate}")
        store["gtitles"].append(arg)
        store.save()
        await say(event, f"✅ عنوان گروه #{len(store['gtitles'])} ذخیره شد.")

    def _mk_gt(val, orig):
        async def h(event, arg):
            if not event.is_group:
                return await orig(event, arg)
            lst = store["gtitle_chats"]
            if val and event.chat_id not in lst:
                lst.append(event.chat_id)
            if not val and event.chat_id in lst:
                lst.remove(event.chat_id)
            store.save()
            await say(event, f"{B.ic(val)} عنوان گروه: {B.st(val)} (باید مالک سوپرگروه باشی)")
        return h
    cmd("عنوان روشن")(_mk_gt(True, _o_on))
    cmd("عنوان خاموش")(_mk_gt(False, _o_off))
    B.text_list("gtitles", "عنوان گروه", ("عنوان گروه جدید",), ("حذف عنوان",), ("عنوان ها",), ("پاکسازی عنوان ها",))

    async def gtitle_loop():
        while True:
            await asyncio.sleep(60)
            try:
                if not (B.active() and store["gtitles"]):
                    continue
                for cid in list(store["gtitle_chats"]):
                    title = m.render(random.choice(store["gtitles"]))[:128]
                    try:
                        await C()(functions.channels.EditTitleRequest(channel=await C().get_input_entity(cid), title=title))
                    except Exception as e:
                        if "NOT_MODIFIED" not in str(e):
                            log.debug("gtitle failed: %s", e)
            except Exception:
                log.debug("gtitle loop failed", exc_info=True)

    # ── کانال تصادفی پروفایل ──
    B.flag("کانال تصادفی", "کانال تصادفی پروفایل", "rand_on")
    B.alias(["افزودن کانال"], "کانال تصادفی افزودن", args=True)
    B.alias(["کانال ها"], "کانال تصادفی لیست")
    _o_chdel = B.call_cmd("حذف کانال")

    @cmd("حذف کانال", args=True)
    async def c_chdel2(event, arg):
        if arg.strip():
            f = B.call_cmd("کانال تصادفی حذف")
            return await f(event, arg) if f else await say(event, "❌ در دسترس نیست.")
        return await _o_chdel(event, arg)

    # ── اطلاعات من ──
    @cmd("شناسه من")
    async def c_my_id(event, arg):
        await say(event, f"🆔 {m.ME.id}")

    @cmd("اسم من")
    async def c_my_name(event, arg):
        me = await C().get_me()
        await say(event, f"👤 {m.display(me)}" + (f"\n🔗 @{me.username}" if me.username else ""))

    @cmd("شماره من")
    async def c_my_phone(event, arg):
        me = await C().get_me()
        await say(event, f"📱 +{me.phone}" if me.phone else "❌ شماره در دسترس نیست.")

    B.alias(["اطلاعات من"], "من")
    B.alias(["امار"], "آمار")
    B.alias(["چت های من"], "لیست چت ها", args=True)

    @cmd("کانال های من")
    async def c_my_channels(event, arg):
        res = await C()(functions.channels.GetAdminedPublicChannelsRequest())
        lines = [f"• {c.title} — @{c.username} ({c.id})" for c in res.chats]
        await say(event, "📢 کانال‌های عمومی من:\n" + ("\n".join(lines) or "—"))

    # ── کپی / بکاپ پروفایل کاربر ──
    async def _full(uid):
        full = await C()(functions.users.GetFullUserRequest(uid))
        return full.users[0], full.full_user

    @cmd("کپی پروفایل", args=True)
    async def c_copy_profile(event, arg):
        uid, _ = await B.user_ref(event, arg)
        if not uid:
            return await say(event, "❌ ریپلای کن یا @یوزرنیم بده.")
        u, fu = await _full(uid)
        await C()(functions.account.UpdateProfileRequest(first_name=u.first_name or "", last_name=u.last_name or "",
                                                         about=(fu.about or "")[:70]))
        data = await C().download_profile_photo(uid, file=bytes)
        if data:
            bio = io.BytesIO(data)
            bio.name = "p.jpg"
            await C()(functions.photos.UploadProfilePhotoRequest(file=await C().upload_file(bio)))
        await say(event, f"✅ پروفایل {m.display(u)} روی اکانت تو کپی شد. (قبلش از پروفایل خودت بکاپ بگیر: {B.PREFIX}بکاپ کاربر)")

    @cmd("بکاپ کاربر", args=True)
    async def c_backup_user(event, arg):
        uid, _ = await B.user_ref(event, arg or "me")
        if not uid:
            uid = m.ME.id
        u, fu = await _full(uid)
        cap = f"💾 بکاپ پروفایل\n🆔 {u.id}\n👤 {m.display(u)}\n🔗 @{u.username or '—'}\n📝 {fu.about or '—'}"
        data = await C().download_profile_photo(uid, file=bytes)
        if data:
            bio = io.BytesIO(data)
            bio.name = f"{uid}.jpg"
            await C().send_file("me", bio, caption=cap, parse_mode=None)
        else:
            await C().send_message("me", cap, parse_mode=None)
        await say(event, "✅ بکاپ در Saved Messages ذخیره شد.")

    return {"handlers": [], "loops": [status_loop, music_loop, gtitle_loop]}
