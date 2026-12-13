"""ex3_manage — تنظیمات و مدیریت (بر اساس راهنمای «تنظیمات» و «مدیریت»).

ریلم، ذخیره (گروه/پیوی/پروفایل/تگ)، تیک/تگ زمانی، هشتگ، امضا، ترجمه و زبان،
آنتی‌لاگین، واکنش، کانال، ابزارهای مدیریتی، لیست‌ها، حالت ربات، درخواست‌ها،
نظارت، ذخیره خواندن‌ها، تایمر و زمان.
"""
import asyncio
import random
import re
import time
from datetime import datetime, timedelta

from telethon import events, functions, types

from modules.selff.ex3_base import REALM_FEATURES, log, fa_num

LANGS = {
    "فارسی": "fa", "انگلیسی": "en", "عربی": "ar", "ترکی": "tr", "روسی": "ru", "آلمانی": "de",
    "فرانسوی": "fr", "اسپانیایی": "es", "ایتالیایی": "it", "چینی": "zh-CN", "ژاپنی": "ja",
    "کره‌ای": "ko", "هندی": "hi", "اردو": "ur", "پرتغالی": "pt", "هلندی": "nl", "یونانی": "el",
    "عبری": "iw", "اوکراینی": "uk", "لهستانی": "pl", "ترکمنی": "tk", "آذری": "az",
}
CODE_RE = re.compile(r"^[a-z]{2,3}(-[A-Za-z]{2,4})?$")


def hashtagify(text: str) -> str:
    out = []
    for ln in text.split("\n"):
        words = [re.sub(r"[^\w]", "", w) for w in ln.split()]
        words = [w for w in words if w]
        out.append("#" + "_".join(words) if words else "")
    return "\n".join(out)


def install(B):
    m, store, say, cmd = B.m, B.store, B.say, B.cmd
    C = lambda: B.C  # noqa: E731

    # ═════════════ ریلم ═════════════
    def _mk_realm(key, label):
        async def h(event, arg):
            cid = await B.chat_ref(arg, event)
            if cid is None:
                return await say(event, "❌ چت نامعتبر (آیدی عددی یا @یوزرنیم بده یا داخل خود چت بزن).")
            realms = store.setdefault("realms", {})
            if not isinstance(realms, dict):
                realms = store["realms"] = {}
            realms[key] = cid
            if key == "save_ttl":
                store["ttl_dest"] = cid
            if key == "save_story":
                store["story_dest"] = cid
            store.save()
            await say(event, f"✅ ریلم «{label}» تنظیم شد → {cid}")
        return h

    for label, key in REALM_FEATURES.items():
        _h = _mk_realm(key, label)
        for _spell in ("ریلم", "ریلیم"):
            cmd(f"تنظیم {label} {_spell}", args=True)(_h)
            if label.startswith("ذخیره") and "ها" not in label:
                cmd(f"تنظیم {label} ها {_spell}", args=True)(_h)

    @cmd("ریلم ها", "لیست ریلم")
    async def c_realms(event, arg):
        rev = {}
        for label, key in REALM_FEATURES.items():
            rev.setdefault(key, label)
        lines = [f"• {rev.get(k, k)}: {v}" for k, v in (store.get("realms") or {}).items()]
        await say(event, "📍 ریلم‌ها (مقصد خروجی قابلیت‌ها):\n" + ("\n".join(lines) or "— هیچ‌کدام (همه به Saved Messages) —")
                  + f"\n\nتنظیم: داخل چت مقصد بنویس {B.PREFIX}تنظیم <قابلیت> ریلم")

    @cmd("حذف ریلم", args=True)
    async def c_realm_del(event, arg):
        a = B.norm(arg).strip()
        key = REALM_FEATURES.get(a) or a
        realms = store.setdefault("realms", {})
        if not isinstance(realms, dict) or realms.pop(key, None) is None:
            return await say(event, "❌ برای این قابلیت ریلمی تنظیم نشده.")
        store.save()
        await say(event, "✅ ریلم حذف شد (خروجی به Saved Messages می‌رود).")

    # برای استفادهٔ بقیهٔ ماژول‌ها
    async def realm_send(feature, text):
        return await B.to_realm(feature, text)
    m.realm_send = realm_send

    # ═════════════ سلف همگانی ═════════════
    def _global_self(enabled):
        async def handler(event, arg):
            from modules.selff.runtime_support import confirmation
            previous = bool(store.get("self_public", True))
            await m.set_toggle("self_public", enabled)
            if enabled:
                # «همگانی روشن» یعنی همه‌جا روشن، حتی چت‌هایی که قبلاً خاموش شده بودند.
                from modules.selff.runtime_support import clear_chat_off
                clear_chat_off(store)
            await say(event, confirmation("سلف", enabled, previous, lang=store.get("lang", "fa"), scope="global"))
        return handler

    cmd("سلف همگانی روشن")(_global_self(True))
    cmd("سلف همگانی خاموش")(_global_self(False))

    # ═════════════ ذخیره (گروه / پیوی / پروفایل / تگ) ═════════════
    B.chat_flag("ذخیره", "ذخیره پیام‌های گروه", "save_chats")
    B.flag("ذخیره پیوی", "ذخیره پیام‌های پیوی", "save_pv")
    B.flag("ذخیره پروفایل", "ذخیره عکس پروفایل مخاطبین", "save_profile")
    B.flag("ذخیره تگ", "ذخیره تگ‌ها", "savetag_on")

    async def on_save_in(event):
        if not B.active() or event.out:
            return
        try:
            if event.is_group and event.chat_id in store["save_chats"]:
                feat = "save_group"
            elif event.is_private and store["save_pv"] and event.sender_id != 777000:
                feat = "save_pv"
            else:
                return
            sender = await event.get_sender()
            if sender is not None and getattr(sender, "bot", False):
                return
            who = f"{m.display(sender)} ({event.sender_id})" if sender else str(event.sender_id)
            if feat == "save_pv":
                # «ذخیره پیوی» روشن باشد ⇒ هر پیام ورودیِ کاربر مستقیم به Saved Messages فوروارد می‌شود
                if not await B.forward_to_realm("save_pv", event.message):
                    log.debug("save_pv forward failed")
                    await B.to_realm("save_pv", f"💾 {who}:\n{event.raw_text or '[مدیا]'}")
                return
            if not await B.forward_to_realm(feat, event.message):
                await B.to_realm(feat, f"💾 {who}:\n{event.raw_text or '[مدیا]'}")
        except Exception:
            log.debug("save_in failed", exc_info=True)

    UP = getattr(types, "UpdateUserPhoto", None)

    async def on_user_photo(update):
        if not UP or not isinstance(update, UP) or not store["save_profile"] or not B.active():
            return
        try:
            uid = update.user_id
            if uid == getattr(m.ME, "id", None):
                return
            data = await C().download_profile_photo(uid, file=bytes)
            who = await B.name_of(uid)
            if data:
                import io
                bio = io.BytesIO(data)
                bio.name = f"profile_{uid}.jpg"
                await C().send_file(await B.realm_dest("save_profile"), bio, caption=f"🖼 پروفایل جدید {who} ({uid})")
            else:
                await B.to_realm("save_profile", f"🖼 {who} ({uid}) عکس پروفایلش را حذف/تغییر داد.")
        except Exception:
            log.debug("save_profile failed", exc_info=True)

    # ═════════════ تیک / تگ زمانی ═════════════
    @cmd("تیک", args=True)
    async def c_tick_timed(event, arg):
        try:
            n = int(B.norm(arg).strip())
            assert 1 <= n <= 1440
        except Exception:
            return await say(event, f"❌ مثال: {B.PREFIX}تیک 5  (خواندن همین چت بعد از ۵ دقیقه)")
        store["tick_timed"][str(event.chat_id)] = n
        store.save()
        await say(event, f"✅ پیام‌های این چت {n} دقیقه بعد خوانده می‌شود.\nلغو: {B.PREFIX}حذف تیک")

    @cmd("حذف تیک")
    async def c_tick_timed_off(event, arg):
        ok = store["tick_timed"].pop(str(event.chat_id), None) is not None
        store.save()
        await say(event, "✅ تیک زمانی این چت حذف شد." if ok else "❌ برای این چت تیک زمانی نبود.")

    @cmd("تگ", args=True)
    async def c_tag_timed(event, arg):
        try:
            n = int(B.norm(arg).strip())
            assert 1 <= n <= 1440
        except Exception:
            return await say(event, f"❌ مثال: {B.PREFIX}تگ 5  (تگ‌های این چت بعد از ۵ دقیقه خوانده می‌شود)")
        store["tag_timed"][str(event.chat_id)] = n
        store.save()
        await say(event, f"✅ تگ‌های این چت {n} دقیقه بعد خوانده می‌شود.\nلغو: {B.PREFIX}حذف تگ")

    @cmd("حذف تگ")
    async def c_tag_timed_off(event, arg):
        ok = store["tag_timed"].pop(str(event.chat_id), None) is not None
        store.save()
        await say(event, "✅ تگ زمانی این چت حذف شد." if ok else "❌ برای این چت تگ زمانی نبود.")

    B.flag("تیک گروه", "تیک خودکار گروه‌ها", "tick_groups")
    B.flag("تیک گروه ها", "تیک خودکار گروه‌ها", "tick_groups")
    B.flag("تیک پیوی", "تیک خودکار پیوی‌ها", "tick_pvs")
    B.flag("تیک پیوی ها", "تیک خودکار پیوی‌ها", "tick_pvs")
    B.flag("تیک کانال", "تیک خودکار کانال‌ها", "tick_channels")
    B.flag("تیک کانال ها", "تیک خودکار کانال‌ها", "tick_channels")

    async def on_timed(event):
        if not B.active() or event.out:
            return
        cid = str(event.chat_id)
        mins = store["tick_timed"].get(cid)
        if mins:
            async def later():
                await asyncio.sleep(mins * 60)
                try:
                    await C().send_read_acknowledge(event.chat_id, event.message)
                except Exception:
                    pass
            B.spawn(later())
        tm = store["tag_timed"].get(cid)
        if tm and getattr(event.message, "mentioned", False):
            async def later2():
                await asyncio.sleep(tm * 60)
                try:
                    await C()(functions.messages.ReadMentionsRequest(peer=await event.get_input_chat()))
                except Exception:
                    pass
            B.spawn(later2())

    # ═════════════ هشتگ (متن ← هشتگ) و امضا ═════════════
    # بازتعریف: «هشتگ روشن» حالا متن خروجی را هشتگ می‌کند (کار قدیمی: «هشتگ پایان روشن»)
    B.chat_flag("هشتگ", "هشتگ‌کردن متن", "hash_chats", "hash_global")
    B.flag("هشتگ پایان", "هشتگ‌های انتهای پیام", "tags_on")

    def _sig_chat(val):
        async def h(event, arg):
            lst = store["sig_chats"]
            if val and event.chat_id not in lst:
                lst.append(event.chat_id)
            if not val and event.chat_id in lst:
                lst.remove(event.chat_id)
            store.save()
            note = "" if store.get("sig_text") else f"\n⚠️ هنوز امضا تنظیم نشده: {B.PREFIX}تنظیم امضا متن"
            await say(event, f"{B.ic(val)} امضا (این چت): {B.st(val)}{note}")
        return h

    def _sig_glob(val):
        async def h(event, arg):
            store["sig_on"] = val
            await say(event, f"{B.ic(val)} امضا همگانی: {B.st(val)}")
        return h

    for val in (True, False):
        cmd(f"امضا {B.st(val)}")(_sig_chat(val))
        cmd(f"امضا همگانی {B.st(val)}")(_sig_glob(val))

    @cmd("تنظیم امضا", args=True)
    async def c_sig_set(event, arg):
        r = await event.get_reply_message()
        text = arg or (r.raw_text if r else "")
        if not text:
            return await say(event, f"❌ مثال: {B.PREFIX}تنظیم امضا یه پیام برای پارسالیپ عزیز.")
        store["sig_text"] = text
        await say(event, f"✅ امضا: {text}")

    def _out_filter(event, text):
        if store["hash_global"] or event.chat_id in store["hash_chats"]:
            return hashtagify(text)
        return text
    m.out_filters.append(_out_filter)

    # ═════════════ ترجمه و زبان ═════════════
    @cmd("ترجمه روشن")
    async def c_tr_on(event, arg):
        store["tr_out"] = store.get("tr_lang") or "en"
        await say(event, f"✅ ترجمهٔ پیام‌های خروجی به «{store['tr_out']}» روشن شد.")

    @cmd("ترجمه خاموش")
    async def c_tr_off(event, arg):
        store["tr_out"] = ""
        await say(event, "⛔ ترجمهٔ پیام‌های خروجی خاموش شد.")

    B.chat_flag("حالت ترجمه", "حالت ترجمه (ترجمهٔ پیام‌های ورودی)", "trmode_chats")

    @cmd("تنظیم زبان", args=True)
    async def c_lang(event, arg):
        a = B.norm(arg).strip()
        code = LANGS.get(a) or (a if CODE_RE.match(a) else None)
        if not code:
            return await say(event, f"❌ زبان نامعتبر. فهرست: {B.PREFIX}زبان ها")
        store["tr_lang"] = code
        if store.get("tr_out"):
            store["tr_out"] = code
        await say(event, f"✅ زبان ترجمه: {code}")

    @cmd("زبان ها")
    async def c_langs(event, arg):
        lines = "  ".join(f"{k}={v}" for k, v in LANGS.items())
        await say(event, f"🌐 زبان فعلی: {store.get('tr_lang')}\n\n{lines}\n\nنمونه: {B.PREFIX}تنظیم زبان انگلیسی  یا  {B.PREFIX}تنظیم زبان de")

    async def on_trmode(event):
        if not B.active() or event.out or event.chat_id not in store["trmode_chats"]:
            return
        text = event.raw_text or ""
        if not text:
            return
        try:
            from deep_translator import GoogleTranslator
            res = await B.run(lambda: GoogleTranslator(source="auto", target=store.get("tr_lang") or "fa").translate(text[:1500]))
            if res and res.strip() != text.strip():
                sender = await event.get_sender()
                who = m.display(sender) if sender else "?"
                await B.to_realm("tr_mode", f"🌐 {who}:\n{text[:500]}\n⬇️\n{res}")
        except Exception:
            log.debug("trmode failed", exc_info=True)

    # ═════════════ آنتی لاگین ═════════════
    B.flag(["انتی لاگین", "آنتی لاگین"], "آنتی لاگین", "anti_login")

    async def on_login_code(event):
        """کد ورود تلگرام (از 777000) را فوروارد، حذف و اعلان می‌کند تا سوءاستفاده سخت‌تر شود."""
        if not store.get("anti_login") or event.sender_id != 777000:
            return
        txt = event.raw_text or ""
        # کد ۵–۶ رقمی یا پیام‌های رسمی ورود
        has_code = re.search(r"\b\d{5,6}\b", txt)
        keywords = ("login code", "code", "کد", "ورود", "login", "sign in", "attempt")
        if not has_code and not any(k in txt.lower() for k in keywords):
            return
        dest = (store.get("realms") or {}).get("anti_login") or store.get("ttl_dest") or "me"
        client = C()
        try:
            # ۱) فوروارد به ریلم / Saved Messages
            try:
                await client.forward_messages(dest, event.message)
            except Exception:
                # اگر فوروارد مسدود بود، متن را کپی کن
                await client.send_message(
                    dest,
                    f"🛡 آنتی‌لاگین — کد/اعلان ورود:\n\n{txt[:2000]}",
                    parse_mode=None,
                )
            # ۲) تلاش برای حذف پیام اصلی (کاهش احتمال دیدن کد روی دستگاه دیگر)
            try:
                await event.delete()
            except Exception:
                pass
            # ۳) اعلان به مالک
            try:
                await m.notify(
                    "🛡 آنتی‌لاگین فعال شد.\n"
                    "یک کد/اعلان ورود از تلگرام دریافت و به مقصد آنتی‌لاگین ارسال شد.\n"
                    "اگر خودت نبودی، سریع رمز دو مرحله‌ای را چک کن."
                )
            except Exception:
                pass
        except Exception:
            log.warning("anti-login failed", exc_info=True)

    # ═════════════ واکنش (ری‌اکشن چت) ═════════════
    _orig_setreact = B.call_cmd("تنظیم واکنش")

    @cmd("تنظیم واکنش", args=True)
    async def c_setreact(event, arg):
        r = await event.get_reply_message()
        if r and _orig_setreact:
            return await _orig_setreact(event, arg)       # روی کاربر (ریپلای) — رفتار قبلی
        e = (arg or "").strip()
        if not e:
            return await say(event, f"❌ مثال: {B.PREFIX}تنظیم واکنش 👍")
        store["react_emoji"] = e
        await say(event, f"✅ واکنش حالت چت: {e}\nروشن‌کردن: {B.PREFIX}واکنش روشن")

    B.chat_flag("واکنش", "واکنش خودکار", "react_chats")

    async def on_react_chat(event):
        """تک مرجع واکنش‌ها — جلوی دوبار زدن واکنش روی پیام کاربر را میگیرد.

        اولویت: واکنش کاربر > واکنش همگانی > واکنش این چت > ایموجی خودکار.
        """
        if not B.active() or event.out or not store.get("react_on", True):
            return
        uid = event.sender_id
        emoji = (store.get("reactions") or {}).get(str(uid)) or store.get("reaction_all")
        if not emoji and event.chat_id in (store.get("react_chats") or []):
            emoji = store.get("react_emoji") or "👍"
        if not emoji and store.get("auto_emoji"):
            emoji = random.choice(["👍", "❤️", "🔥", "👏", "😊", "✨", "🥰", "💯"])
        if not emoji:
            return
        try:
            await C()(functions.messages.SendReactionRequest(
                peer=await event.get_input_chat(), msg_id=event.id,
                reaction=[types.ReactionEmoji(emoticon=emoji)]))
        except Exception:
            log.debug("chat reaction failed", exc_info=True)

    # ═════════════ کانال ═════════════
    async def _channel():
        cid = store.get("main_channel")
        if not cid:
            raise ValueError(f"کانالی ثبت نشده. {B.PREFIX}تنظیم کانال @کانال")
        return cid

    @cmd("ساخت کانال", args=True)
    async def c_mk_channel(event, arg):
        title = arg.strip()
        if not title:
            return await say(event, f"❌ مثال: {B.PREFIX}ساخت کانال اسم کانال")
        res = await C()(functions.channels.CreateChannelRequest(title=title, about="", broadcast=True))
        from telethon import utils
        ch = res.chats[0]
        pid = utils.get_peer_id(ch)
        await say(event, f"کانال ( {title} ) ساخته شد!")

    @cmd("تنظیم کانال", args=True)
    async def c_set_channel(event, arg):
        cid = await B.chat_ref(arg, event) if arg.strip() else None
        if cid is None:
            return await say(event, f"❌ شناسهٔ عددی یا @یوزرنیم کانال را جلوی دستور بگذار.")
        store["main_channel"] = cid
        await say(event, f"✅ کانال سلف: {cid}")

    @cmd("حذف کانال")
    async def c_del_channel(event, arg):
        store["main_channel"] = None
        await say(event, "✅ کانال از دیتابیس سلف حذف شد.")

    async def _chan_link():
        cid = store["main_channel"]
        try:
            ent = await C().get_entity(cid)
            if getattr(ent, "username", None):
                return "@" + ent.username, f"https://t.me/{ent.username}"
            link = (await C()(functions.messages.ExportChatInviteRequest(peer=ent))).link
            return link, link
        except Exception:
            return None, None

    _URL_USER_RE = re.compile(r"(https?://t\.me/\S+|t\.me/\S+|@\w{4,})", re.I)

    async def _prep_post(event, arg):
        """(متن نهایی، رسانه) برای ارسال/زمانبندی."""
        r = await event.get_reply_message()
        if not r:
            raise ValueError("روی پست مورد نظر ریپلای کن.")
        text = arg.strip() if arg.strip() and r.media else (r.raw_text or "")
        if not (arg.strip() and r.media):
            ref, _ = await _chan_link()
            if ref:
                text = _URL_USER_RE.sub(ref, text)
        if store.get("footer_on") and store.get("footer_text"):
            text = (text + "\n\n" + store["footer_text"]).strip()
        media = r.media if r.media and not isinstance(r.media, types.MessageMediaWebPage) else None
        return text, media

    @cmd("فوروارد به کانال")
    async def c_fwd_channel(event, arg):
        cid = await _channel()
        r = await event.get_reply_message()
        if not r:
            return await say(event, "❌ روی پست ریپلای کن.")
        await C().forward_messages(cid, r)
        await say(event, "✅ به کانال فوروارد شد.")

    @cmd("ارسال به کانال", args=True)
    async def c_send_channel(event, arg):
        cid = await _channel()
        text, media = await _prep_post(event, arg)
        if media:
            await C().send_file(cid, media, caption=text[:1000], parse_mode=None)
        else:
            await C().send_message(cid, text[:4000], parse_mode=None)
        await say(event, "✅ در کانال ارسال شد (لینک/یوزرنیم‌ها با کانال خودت جایگزین شد).")

    @cmd("زمانبندی کانال", args=True)
    async def c_sched_channel(event, arg):
        cid = await _channel()
        text, media = await _prep_post(event, arg)
        when = datetime.now(m.TZ) + timedelta(days=1)
        if media:
            await C().send_file(cid, media, caption=text[:1000], schedule=when, parse_mode=None)
        else:
            await C().send_message(cid, text[:4000], schedule=when, parse_mode=None)
        await say(event, "✅ در بخش زمان‌بندی کانال (۲۴ ساعت بعد) گذاشته شد؛ بعد از بررسی خودت ارسالش کن.")

    @cmd("تنظیم فوتر کانال", args=True)
    async def c_footer(event, arg):
        r = await event.get_reply_message()
        text = arg or (r.raw_text if r else "")
        if not text:
            return await say(event, f"❌ مثال: {B.PREFIX}تنظیم فوتر کانال @mychannel")
        store["footer_text"] = text
        await say(event, f"✅ فوتر: {text}\nفعال‌سازی: {B.PREFIX}فوتر خودکار روشن")

    B.flag("فوتر خودکار", "فوتر خودکار کانال", "footer_on")

    USN = getattr(types, "UpdateNewScheduledMessage", None)

    async def on_scheduled_raw(update):
        """پستی که دستی در بخش زمان‌بندی کانال ساخته شد → فوتر اضافه می‌شود."""
        if not USN or not isinstance(update, USN) or not store["footer_on"] or not store["footer_text"]:
            return
        try:
            msg = update.message
            from telethon import utils
            if utils.get_peer_id(msg.peer_id) != store.get("main_channel"):
                return
            if store["footer_text"] in (msg.message or ""):
                return
            await C()(functions.messages.EditMessageRequest(
                peer=msg.peer_id, id=msg.id, message=((msg.message or "") + "\n\n" + store["footer_text"]).strip(),
                schedule_date=msg.date))
        except Exception:
            log.debug("scheduled footer failed", exc_info=True)

    @cmd("اطلاعات کانال", args=True)
    async def c_chan_info(event, arg):
        cid = await B.chat_ref(arg, event)
        if cid is None:
            return await say(event, "❌ شناسه یا @یوزرنیم کانال را بده.")
        ent = await C().get_entity(cid)
        full = await C()(functions.channels.GetFullChannelRequest(ent))
        fc = full.full_chat
        lines = [f"📢 {getattr(ent, 'title', '')}", f"🆔 {cid}",
                 f"🔗 @{ent.username}" if getattr(ent, "username", None) else None,
                 f"👥 اعضا: {fc.participants_count}",
                 f"🛡 ادمین‌ها: {fc.admins_count}" if getattr(fc, "admins_count", None) is not None else None,
                 f"📝 {fc.about}" if fc.about else None]
        await say(event, "\n".join(x for x in lines if x))

    # ═════════════ ابزارهای مدیریتی ═════════════
    @cmd("حذف پیام", args=True)
    async def c_del_msgs(event, arg):
        r = await event.get_reply_message()
        if not r or not r.sender_id:
            return await say(event, f"❌ روی پیام کاربر ریپلای کن. مثال: {B.PREFIX}حذف پیام 20")
        n = int(B.norm(arg)) if B.norm(arg).strip().isdigit() else 20
        n = min(max(n, 1), 200)
        ids = [x.id async for x in C().iter_messages(event.chat_id, from_user=r.sender_id, limit=n)]
        try:
            await C().delete_messages(event.chat_id, ids)
            await say(event, f"🗑 {len(ids)} پیام حذف شد.")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}: {str(e)[:150]} (برای حذف پیام دیگران ادمین بودن لازم است)")

    @cmd("افزودن مخاطب")
    async def c_add_contact(event, arg):
        r = await event.get_reply_message()
        ct = getattr(getattr(r, "media", None), "first_name", None) is not None and r.media
        if not ct:
            return await say(event, "❌ روی یک مخاطبِ اشتراک‌گذاشته‌شده ریپلای کن.")
        inp = await C().get_input_entity(ct.user_id) if ct.user_id else types.InputUserEmpty()
        await C()(functions.contacts.AddContactRequest(
            id=inp, first_name=ct.first_name or "", last_name=ct.last_name or "",
            phone=ct.phone_number or "", add_phone_privacy_exception=False))
        await say(event, f"✅ مخاطب «{ct.first_name} {ct.last_name or ''}» ذخیره شد.")

    @cmd("اشتراک")
    async def c_share_me(event, arg):
        me = await C().get_me()
        if not me.phone:
            return await say(event, "❌ شماره‌ای برای اکانت در دسترس نیست.")
        await C()(functions.messages.SendMediaRequest(
            peer=await event.get_input_chat(),
            media=types.InputMediaContact(phone_number="+" + me.phone.lstrip("+"), first_name=me.first_name or "",
                                          last_name=me.last_name or "", vcard=""),
            message="", random_id=random.getrandbits(63)))
        await event.delete()

    _TZ_FA = {"Asia/Tehran": "ایران", "Asia/Kabul": "افغانستان", "Asia/Baghdad": "عراق", "Asia/Dubai": "امارات",
              "Europe/Istanbul": "ترکیه", "Asia/Riyadh": "عربستان", "Asia/Baku": "آذربایجان", "UTC": "UTC"}

    def _on_off(v):
        return "روشن" if v else "خاموش"

    @cmd("وضعیت سلف")
    async def c_self_status(event, arg):
        tzkey = getattr(m.TZ, "key", None) or str(m.TZ)
        lang = "فارسی" if store.get("lang", "fa") == "fa" else "English"
        lines = [
            "وضعیت کارکردن سلف:",
            f"    زبان : {lang} ",
            f"    خطاها : {_on_off(store.get('show_errors', True))} ",
            f"    سلف همگانی روشن : {_on_off(store.get('self_public'))} ",
            f"    سلف در این چت : {_on_off(m.is_active(event.chat_id))} ",
            f"    منطقه زمانی : {_TZ_FA.get(tzkey, tzkey)} ",
        ]
        if not m.is_active(event.chat_id):
            lines.append(f"\nℹ️ سلف به دستورها پاسخ نمی‌دهد جز: پنل، راهنما، سلف روشن، تمدید، انقضا. برای روشن‌کردن: {B.PREFIX}سلف روشن")
        await say(event, "\n".join(lines))

    @cmd("خطاها روشن")
    async def c_errors_on(event, arg):
        store["show_errors"] = True
        store.save()
        await say(event, "✅ نمایش خطاها: روشن")

    @cmd("خطاها خاموش")
    async def c_errors_off(event, arg):
        store["show_errors"] = False
        store.save()
        await say(event, "⛔ نمایش خطاها: خاموش")

    @cmd("ایدی", args=True)
    async def c_id2(event, arg):
        uid, ent = await B.user_ref(event, arg)
        if not uid:
            return await say(event, f"🆔 چت: {event.chat_id}")
        await say(event, f"🆔 {uid}" + (f"\n👤 {m.display(ent)}" if ent is not None and hasattr(ent, 'first_name') else ""))

    @cmd("درباره", args=True)
    async def c_mention(event, arg):
        a = B.norm(arg).strip()
        if not a:
            return await say(event, f"ℹ️ {B.PREFIX}درباره <شناسه عددی>  (ساخت منشن)   |   {B.PREFIX}درباره روشن/خاموش (بیو کانال/گروه)")
        if not re.fullmatch(r"\d+", a):
            return await say(event, "❌ شناسهٔ عددی کاربر را بده.")
        name = await B.name_of(int(a))
        await event.edit(f"[{name}](tg://user?id={a})", parse_mode="md")

    @cmd("شناسه گروه")
    async def c_gid(event, arg):
        await say(event, f"🆔 {event.chat_id}")

    @cmd("شناسه پیام")
    async def c_mid(event, arg):
        r = await event.get_reply_message()
        await say(event, f"🆔 پیام: {r.id if r else event.id}")

    @cmd("مدیریت")
    async def c_manage_user(event, arg):
        f = B.call_cmd("پنل")
        if f:
            return await f(event, "کاربر")

    @cmd("لیست ها", "لیستها", "لیست‌ها")
    async def c_all_lists(event, arg):
        """پنل دکمه‌ایِ لیست‌ها (اسکرین‌شات ۱۵۴) — همیشه از طریق ربات پنل (via @…)، هرگز متنی."""
        q = f"lists chat {event.chat_id}"
        try:
            res = await C().inline_query(m.BOT_USERNAME, q)
            if res:
                await res[0].click(event.chat_id, reply_to=event.reply_to_msg_id)
                try:
                    await event.delete()
                except Exception:
                    pass
                return
        except Exception:
            log.debug("lists inline failed", exc_info=True)
        # راه دوم: ارسال مستقیم دکمه‌ها با خود ربات پنل
        text, rows = m.lists_payload(event.chat_id)
        bot = getattr(m, "PANEL_BOT", None)
        if bot is not None:
            try:
                await bot.send_message(event.chat_id, text, buttons=rows, parse_mode=None)
                try:
                    await event.delete()
                except Exception:
                    pass
                return
            except Exception:
                log.debug("lists panel send failed", exc_info=True)
        await say(event, "❌ ربات پنل پاسخ نداد (ربات را یک‌بار /start کن و inline را در BotFather روشن کن).")

    @cmd("پیام به", args=True)
    async def c_msg_to(event, arg):
        r = await event.get_reply_message()
        a = arg.strip()
        if r and r.sender_id:
            uid, text = r.sender_id, a
        else:
            parts = a.split(None, 1)
            if len(parts) < 2:
                return await say(event, f"❌ مثال: {B.PREFIX}پیام به 123456 سلام  (یا ریپلای + {B.PREFIX}پیام به متن)")
            uid_s, text = B.norm(parts[0]), parts[1]
            uid = int(uid_s) if uid_s.isdigit() else uid_s
        await C().send_message(uid, text, parse_mode=None)
        await say(event, "✅ ارسال شد.")

    B.alias(["حذف بلاک"], "آنبلاک", args=True)

    @cmd("پاکسازی بلاکها", "پاکسازی بلاک ها")
    async def c_unblock_all(event, arg):
        n = 0
        while True:
            res = await C()(functions.contacts.GetBlockedRequest(offset=0, limit=100))
            if not res.users:
                break
            for u in res.users:
                try:
                    await C()(functions.contacts.UnblockRequest(id=u))
                    n += 1
                except Exception:
                    pass
            if len(res.users) < 100:
                break
        await say(event, f"✅ {n} کاربر از بلاک خارج شد.")

    B.alias(["ریست سلف"], "ریست تنظیمات", args=True)

    @cmd("تنظیم علامت", args=True)
    async def c_prefix_set(event, arg):
        p = arg.strip()
        if not p or len(p) > 3 or p.isalnum():
            return await say(event, f"❌ یک نماد کوتاه بده (مثلاً / یا !). مثال: {B.PREFIX}تنظیم علامت !")
        store["prefix_custom"] = p
        store["prefix_off"] = False
        store.save()
        m.PREFIX = p
        B.PREFIX = p
        await say(event, f"✅ علامت دستورها: «{p}»\nدستورها از الان با {p} شروع می‌شوند.\nبرگشت به حالت عادی (بدون علامت): {p}حذف علامت")

    @cmd("حذف علامت")
    async def c_prefix_del(event, arg):
        # Fix: قبلاً فقط ذخیره پاک می‌شد و علامت قبلی تا ری‌استارت (و حتی بعدش از .env) می‌ماند.
        # اکنون فوراً به حالت اصلی برمی‌گردد: دستورها بدون نقطه و بدون هیچ علامتی.
        store["prefix_custom"] = ""
        store["prefix_off"] = True
        store.save()
        m.PREFIX = ""
        B.PREFIX = ""
        await say(event, "✅ علامت حذف شد؛ دستورها دوباره بدون هیچ علامتی کار می‌کنند.")

    # ═════════════ تایپینگ کاربر / لیست‌ها ═════════════
    _orig_typing = B.call_cmd("تایپینگ")

    @cmd("تایپینگ", args=True)
    async def c_typing2(event, arg):
        a = B.norm(arg).strip()
        r = await event.get_reply_message()
        if a.isdigit() or (not a and not r):
            if _orig_typing:
                return await _orig_typing(event, arg)
        uid, _ = await B.user_ref(event, arg)
        if not uid:
            return await say(event, "❌ ریپلای کن یا @یوزرنیم / آیدی بده.")
        lst = store["typing_users"]
        if uid not in lst:
            lst.append(uid)
            store.save()
        await say(event, f"✅ تایپینگ مداوم برای {await B.name_of(uid)} فعال شد (حتی بدون پیام).\nلغو: {B.PREFIX}لغو تایپینگ یا حذف از لیست.")

    # ── تایپینگ روشن/خاموش (همانطور که در راهنما documented شده) ──
    # پیشتر فقط «تایپینگ <ثانیه>» و «تایپینگ <یوزر>» existed و دستور خاموش کردن
    # mentioned در راهنما کار نمیکرد. اکنون هر دو حالت (این چت / همگانی) کار میکنند.
    def _mk_typing_chat(val):
        async def h(event, arg):
            lst = store.setdefault("typing_chats", [])
            cid = event.chat_id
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
            store.save()
            await say(event, f"{B.ic(val)} تایپینگ مداوم (این چت): {B.st(val)}")
        return h

    def _mk_typing_global(val):
        async def h(event, arg):
            store["typing_public"] = bool(val)
            await say(event, f"{B.ic(val)} تایپینگ همگانی: {B.st(val)}")
        return h

    for _v in (True, False):
        cmd(f"تایپینگ {B.st(_v)}")(_mk_typing_chat(_v))
        cmd(f"تایپینگ همگانی {B.st(_v)}")(_mk_typing_global(_v))

    @cmd("تایپینگ وضعیت")
    async def c_typing_state(event, arg):
        await say(event,
                  f"⌨️ تایپینگ (این چت): {B.st(event.chat_id in (store.get('typing_chats') or []))}\n"
                  f"⌨️ تایپینگ همگانی: {B.st(bool(store.get('typing_public')))}\n"
                  f"👤 کاربران: {len(store.get('typing_users') or [])} | "
                  f"همگانی: {len(store.get('typing_users_global') or [])}\n"
                  f"دستورها: {B.PREFIX}تایپینگ روشن | {B.PREFIX}تایپینگ خاموش | "
                  f"{B.PREFIX}تایپینگ همگانی روشن | {B.PREFIX}تایپینگ همگانی خاموش")

    B.user_list("typing_users", "لیست تایپینگ", ("افزودن تایپینگ",), ("لغو تایپینگ",), ("لیست تایپینگ",), ("پاکسازی لیست تایپینگ",))
    B.user_list("typing_users_global", "لیست تایپینگ همگانی", ("تایپینگ همگانی",), ("حذف تایپینگ همگانی",),
                ("لیست تایپینگ همگانی",), ("پاکسازی لیست تایپینگ همگانی",))

    B.flag("تایپینگ پیوی ها", "تایپینگ همهٔ پیوی‌ها", "typing_pvs")
    B.flag("تایپینگ گروه ها", "تایپینگ همهٔ گروه‌ها", "typing_groups")

    # Typing sends only SendMessageTypingAction; display actions are separate.

    def _peer_in_list(cid, lst):
        """مقایسهٔ امن int/str برای لیست‌های چت."""
        if not lst:
            return False
        return cid in lst or str(cid) in lst

    async def on_typing_users(event):
        if not B.active() or event.out:
            return
        from modules.selff.runtime_support import chat_off
        if chat_off(store, event.chat_id):
            return
        uid = event.sender_id
        # One handler for all scopes, including groups; avoid duplicate requests
        # from selfbot.on_incoming when more than one scope is enabled.
        if (store.get("typing_public")
                or _peer_in_list(event.chat_id, store.get("typing_chats") or [])
                or (event.is_private and store.get("typing_pvs"))
                or (event.is_group and store.get("typing_groups"))
                or uid in (store.get("typing_users_global") or [])
                or (event.is_private and uid in (store.get("typing_users") or []))):
            try:
                act = types.SendMessageTypingAction()
                await C()(functions.messages.SetTypingRequest(
                    peer=await event.get_input_chat(), action=act))
            except Exception:
                pass

    async def typing_loop():
        """تایپینگ/اکشن مداوم برای چت‌ها و کاربران انتخاب‌شده — حتی بدون پیام ورودی."""
        while True:
            try:
                await asyncio.sleep(4)
                if not B.active():
                    continue
                targets = set()
                # چت‌های مشخص‌شده
                for cid in list(store.get("typing_chats") or []):
                    try:
                        targets.add(int(cid))
                    except Exception:
                        pass
                # کاربران لیست تایپینگ → پیوی
                for uid in list(store.get("typing_users") or []):
                    try:
                        targets.add(int(uid))
                    except Exception:
                        pass
                # کاربران همگانی
                for uid in list(store.get("typing_users_global") or []):
                    try:
                        targets.add(int(uid))
                    except Exception:
                        pass
                # چت‌هایی که سلف در آن‌ها خاموش شده، تایپینگ هم نمی‌گیرند.
                from modules.selff.runtime_support import chat_off
                targets = {t for t in targets if not chat_off(store, t)}
                if not targets and not store.get("typing_public") and not store.get("typing_pvs") and not store.get("typing_groups"):
                    continue
                act = types.SendMessageTypingAction()
                for peer in targets:
                    try:
                        await C()(functions.messages.SetTypingRequest(peer=await C().get_input_entity(peer), action=act))
                    except Exception:
                        pass
            except Exception:
                log.debug("typing_loop error", exc_info=True)

    # سیاه / سفید (هم‌نام‌های راهنما)
    _orig_black = B.call_cmd("لیست سیاه")

    B.user_list("blacklist", "لیست سیاه", ("افزودن سیاه",), ("حذف سیاه",), ("نمایش سیاه",), ("پاکسازی لیست سیاه",))

    @cmd("لیست سیاه")
    async def c_black_show(event, arg):
        r = await event.get_reply_message()
        if r and _orig_black:
            return await _orig_black(event, arg)          # ریپلای = افزودن (رفتار قبلی)
        lst = store.get("blacklist") or []
        lines = [f"• {await B.name_of(u)} ({u})" for u in lst[:60]]
        await say(event, "⚫ لیست سیاه:\n" + ("\n".join(lines) or "— خالی —"))

    B.user_list("whitelist", "لیست سفید", ("افزودن سفید",), ("حذف سفید",), ("نمایش سفید",), ("پاکسازی لیست سفید",))

    # کامنت‌ها (هم‌نام‌های راهنما)
    B.alias(["کامنت ها"], "کامنت لیست")
    B.alias(["حذف کامنت"], "کامنت حذف", args=True)
    B.alias(["پاکسازی کامنت ها"], "کامنت پاک")

    # ═════════════ حالت ربات ═════════════
    B.flag("حالت ربات", "حالت ربات (ارسال ریلم‌ها با ربات)", "bot_mode")

    @cmd("تنظیم ای پی ای", "تنظیم ربات", args=True)
    async def c_api_token(event, arg):
        tok = arg.strip()
        try:
            await event.delete()          # توکن محرمانه است؛ پیام پاک می‌شود
        except Exception:
            pass
        if not re.fullmatch(r"\d{6,}:[\w-]{30,}", tok):
            return await C().send_message("me", "❌ توکن نامعتبر است (فرمت: 123456:ABC...).", parse_mode=None)

        def check():
            import json
            import urllib.request
            with urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/getMe", timeout=15) as r:
                return json.loads(r.read().decode())
        try:
            info = await B.run(check)
            if not info.get("ok"):
                raise ValueError("not ok")
        except Exception:
            return await C().send_message("me", "❌ توکن توسط تلگرام تأیید نشد.", parse_mode=None)
        store["api_token"] = tok
        await C().send_message("me", f"✅ ربات @{info['result'].get('username')} ثبت شد.\nمحافظت: پیام دستور برای امنیت حذف شد.",
                               parse_mode=None)

    # ═════════════ درخواست‌ها، عضویت‌ها، خروج‌ها ═════════════
    @cmd("دریافت لیست درخواست")
    async def c_get_requests(event, arg):
        peer = await event.get_input_chat()
        # Fix: PeerIdInvalidError — در پیوی/چت ربات درخواست عضویت وجود ندارد
        if event.is_private or isinstance(peer, (types.InputPeerUser, types.InputPeerSelf)):
            return await say(event, "❌ این دستور فقط داخل گروه یا کانالی که ادمینش هستی کار می‌کند.")
        try:
            res = await C()(functions.messages.GetChatInviteImportersRequest(
                peer=peer, requested=True, offset_date=0, offset_user=types.InputUserEmpty(), limit=100, q=""))
        except Exception as e:
            if "PEER_ID_INVALID" in str(e) or type(e).__name__ == "PeerIdInvalidError":
                return await say(event, "❌ این چت قابل استفاده نیست؛ دستور را داخل گروه/کانال با دسترسی ادمین بزن.")
            if "CHAT_ADMIN_REQUIRED" in str(e):
                return await say(event, "❌ برای دیدن درخواست‌ها باید ادمین باشی.")
            raise
        users = {u.id: u for u in res.users}
        lines = [f"• {m.display(users[i.user_id])} ({i.user_id})" for i in res.importers if i.user_id in users]
        await say(event, f"📥 درخواست‌های عضویت ({res.count}):\n" + ("\n".join(lines[:80]) or "—"))

    async def _admin_log(event, **flt):
        lines = []
        async for ev in C().iter_admin_log(event.chat_id, limit=60, **flt):
            u = ev.user
            if u:
                lines.append(f"• {m.display(u)} ({u.id}) — {ev.date.astimezone(m.TZ).strftime('%m/%d %H:%M')}")
        return lines

    @cmd("دریافت عضویت ها")
    async def c_get_joins(event, arg):
        try:
            lines = await _admin_log(event, join=True)
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__} (دسترسی ادمین لازم است)")
        await say(event, "🟢 عضویت‌های اخیر:\n" + ("\n".join(lines[:60]) or "—"))

    @cmd("دریافت خروج ها")
    async def c_get_leaves(event, arg):
        try:
            lines = await _admin_log(event, leave=True)
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__} (دسترسی ادمین لازم است)")
        await say(event, "🔴 خروج‌های اخیر:\n" + ("\n".join(lines[:60]) or "—"))

    @cmd("تایید درخواست عضویت ها")
    async def c_approve_all(event, arg):
        peer = await event.get_input_chat()
        if event.is_private or isinstance(peer, (types.InputPeerUser, types.InputPeerSelf)):
            return await say(event, "❌ این دستور فقط داخل گروه یا کانالی که ادمینش هستی کار می‌کند.")
        try:
            await C()(functions.messages.HideAllChatJoinRequestsRequest(peer=peer, approved=True))
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__}: دسترسی ادمین لازم است.")
        await say(event, "✅ همهٔ درخواست‌های عضویت تأیید شد.")

    # ═════════════ نظارت (Spec) ═════════════
    WATCH_FEATURES = {
        "آنلاین": "online", "پروفایل": "profile", "خواندن": "read", "تایپینگ": "typing",
        "نام": "name", "عضویت": "join", "پیام": "msg",
    }

    def _wcfg(uid):
        cfg = store.get("watch_cfg")
        if not isinstance(cfg, dict):
            cfg = store["watch_cfg"] = {}
        return cfg.setdefault(str(uid), {"online": True, "profile": True, "read": True, "typing": False,
                                         "name": True, "join": False, "msg": True})

    @cmd("نظارت وضعیت", args=True)
    async def c_watch_status(event, arg):
        uid, _ = await B.user_ref(event, arg)
        if not uid:
            return await say(event, "❌ ریپلای کن یا @یوزرنیم / آیدی بده.")
        cfg = _wcfg(uid)
        lines = [f"{B.ic(cfg.get(k))} {fa} → {B.PREFIX}نظارت {fa} روشن/خاموش" for fa, k in WATCH_FEATURES.items()]
        inlist = uid in (store.get("watched") or [])
        await say(event, f"👁 نظارت روی {await B.name_of(uid)} ({uid}) — {'فعال' if inlist else 'خاموش (اول: ' + B.PREFIX + 'نظارت)'}\n"
                  + "\n".join(lines) + f"\n\nمقصد گزارش‌ها: {B.PREFIX}تنظیم نظارت ریلم")

    def _mk_watch_toggle(fa, key, val):
        async def h(event, arg):
            uid, _ = await B.user_ref(event, arg)
            if not uid:
                return await say(event, "❌ ریپلای کن یا @یوزرنیم / آیدی بده.")
            _wcfg(uid)[key] = val
            store.save()
            await say(event, f"{B.ic(val)} نظارت «{fa}» برای {uid}: {B.st(val)}")
        return h

    for fa_, key_ in WATCH_FEATURES.items():
        for v_ in (True, False):
            cmd(f"نظارت {fa_} {B.st(v_)}", args=True)(_mk_watch_toggle(fa_, key_, v_))

    async def _watch_notify(text):
        await B.to_realm("watch", text)

    async def on_watch_typing(event):
        if not B.active():
            return
        try:
            uid = event.user_id
            if uid not in (store.get("watched") or []) or not _wcfg(uid).get("typing"):
                return
            if getattr(event, "typing", False) and B.m.allowed(uid, "w_typing", 60):
                await _watch_notify(f"❈ کاربر در حال تایپ است  ( {await B.name_of(uid)} - {uid} )")
        except Exception:
            pass

    async def on_read_out(event):
        """کاربر پیام‌های ما را خواند (نظارت + ذخیره خواندن‌ها)."""
        try:
            if not B.active() or not getattr(event, "outbox", False):
                return
            cid = event.chat_id
            if not isinstance(cid, int) or cid <= 0:
                return
            watched = cid in (store.get("watched") or []) and _wcfg(cid).get("read")
            if (watched or store.get("read_save", False)) and B.m.allowed(cid, "w_read", 30):
                await B.to_realm("watch" if watched else "save_read",
                                 f"👀 {await B.name_of(cid)} ({cid}) پیام‌های شما را خواند.")
        except Exception:
            log.debug("read notify failed", exc_info=True)

    B.flag("ذخیره خواندن ها", "اعلان خوانده‌شدن پیام‌ها", "read_save")
    B.flag("ذخیره استوری", "ذخیره خودکار استوری مخاطبین", "story_auto")

    # ═════════════ خواندن واکنش ═════════════
    # راهنما این دستورها را documented میکند ولی پیاده نشده بود. علاوه بر آن،
    # هیچ پیامی نباید حذف شود — فقط اعلان واکنش خوانده میشود.
    def _mk_read_reaction_chat(val):
        async def h(event, arg):
            lst = store.setdefault("read_reaction_chats", [])
            cid = event.chat_id
            if val and cid not in lst:
                lst.append(cid)
            if not val and cid in lst:
                lst.remove(cid)
            store.save()
            await say(event, f"{B.ic(val)} خواندن واکنش (این چت): {B.st(val)}")
        return h

    def _mk_read_reaction_global(val):
        async def h(event, arg):
            store["read_reaction"] = bool(val)
            await say(event, f"{B.ic(val)} خواندن واکنش همگانی: {B.st(val)}")
        return h

    for _v in (True, False):
        cmd(f"خواندن واکنش {B.st(_v)}")(_mk_read_reaction_chat(_v))
        cmd(f"خواندن واکنش همگانی {B.st(_v)}")(_mk_read_reaction_global(_v))

    async def on_reaction_raw(event):
        """خواندن اعلان واکنش بدون حذف هیچ پیامی."""
        if type(event).__name__ not in ("UpdateMessageReactions", "UpdateReactionCount"):
            return
        if not B.active():
            return
        peer = getattr(event, "peer", None) or getattr(event, "peer_id", None)
        pid = getattr(peer, "channel_id", None) or getattr(peer, "user_id", None) or getattr(peer, "chat_id", None)
        if not (store.get("read_reaction") or pid in (store.get("read_reaction_chats") or [])):
            return
        mid = getattr(event, "msg_id", None)
        if peer is None or not mid:
            return
        try:
            await C()(functions.messages.ReadMessagesRequest(peer=peer, max_id=mid))
        except Exception:
            log.debug("read reaction failed", exc_info=True)

    async def on_watch_join(event):
        try:
            if not (event.user_joined or event.user_added):
                return
            for uid in (event.user_ids or ([event.user_id] if event.user_id else [])):
                if uid in (store.get("watched") or []) and _wcfg(uid).get("join"):
                    chat = await event.get_chat()
                    await _watch_notify(f"❈ کاربر به گروه پیوست  ( {await B.name_of(uid)} - {uid} | {getattr(chat, 'title', event.chat_id)} )")
        except Exception:
            pass

    _seen = {}

    async def watch_poll():
        """تغییر نام/نام‌کاربری/عکس پروفایل کاربران تحت نظارت (هر ۲ دقیقه)."""
        while True:
            await asyncio.sleep(120)
            try:
                if not B.active():
                    continue
                for uid in list(store.get("watched") or []):
                    cfg = _wcfg(uid)
                    if not (cfg.get("name") or cfg.get("profile")):
                        continue
                    ent = await C().get_entity(uid)
                    photo = getattr(getattr(ent, "photo", None), "photo_id", None)
                    cur = {"name": (ent.first_name or "", ent.last_name or "", ent.username or ""), "photo": photo}
                    old = _seen.get(uid)
                    _seen[uid] = cur
                    if old is None:
                        continue
                    if cfg.get("name") and cur["name"] != old["name"]:
                        await _watch_notify(f"❈ نام یا یوزرنیم کاربر تغییر کرد  ( {uid} )\nقبل: {' '.join(old['name'][:2])} @{old['name'][2]}\n"
                                            f"بعد: {' '.join(cur['name'][:2])} @{cur['name'][2]}")
                    if cfg.get("profile") and cur["photo"] != old["photo"]:
                        await _watch_notify(f"❈ عکس پروفایل کاربر تغییر کرد  ( {await B.name_of(uid)} - {uid} )")
                    await asyncio.sleep(1)
            except Exception:
                log.debug("watch poll failed", exc_info=True)

    # ═════════════ تایمر و زمان‌شمار ═════════════
    @cmd("تایمر جدید", args=True)
    async def c_timer_new(event, arg):
        name = arg.strip()
        if not name:
            return await say(event, f"❌ مثال: {B.PREFIX}تایمر جدید ساخت کانال")
        store["timers"][name] = time.time()
        store.save()
        await say(event, f"⏲ تایمر «{name}» شروع شد.")

    @cmd("حذف تایمر", args=True)
    async def c_timer_del(event, arg):
        ok = store["timers"].pop(arg.strip(), None) is not None
        store.save()
        await say(event, "🗑 حذف شد." if ok else "❌ تایمری با این نام نیست.")

    @cmd("پاکسازی تایمرها", "پاکسازی تایمر ها")
    async def c_timer_clear(event, arg):
        store["timers"] = {}
        store.save()
        await say(event, "🧹 همهٔ تایمرها پاک شد.")

    def _fmt_elapsed(sec):
        sec = int(sec)
        d, r = divmod(sec, 86400)
        h, r = divmod(r, 3600)
        mi, s = divmod(r, 60)
        return f"{d} روز {h} ساعت {mi} دقیقه {s} ثانیه"

    @cmd("تایمر ها")
    async def c_timers(event, arg):
        now = time.time()
        lines = [f"• {k}: {_fmt_elapsed(now - v)} گذشته" for k, v in store["timers"].items()]
        await say(event, "⏲ تایمرها:\n" + ("\n".join(lines) or "— خالی —"))

    def _parse_when(s):
        s = B.norm(s).strip()
        mt = re.match(r"^(\d{4})/(\d{1,2})/(\d{1,2})(?:\s+(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?$", s)
        if not mt:
            raise ValueError("فرمت تاریخ: 1405/01/01 12:30:00")
        y, mo, d = int(mt.group(1)), int(mt.group(2)), int(mt.group(3))
        hh, mi, ss = int(mt.group(4) or 0), int(mt.group(5) or 0), int(mt.group(6) or 0)
        if y < 1700:
            import jdatetime
            g = jdatetime.datetime(y, mo, d, hh, mi, ss).togregorian()
        else:
            g = datetime(y, mo, d, hh, mi, ss)
        return g.replace(tzinfo=m.TZ).timestamp()

    @cmd("زمان جدید", args=True)
    async def c_until_new(event, arg):
        if "|" not in arg:
            return await say(event, f"❌ مثال: {B.PREFIX}زمان جدید عید | 1405/01/01 00:00:00")
        name, when = [x.strip() for x in arg.split("|", 1)]
        try:
            store["countdowns"][name] = _parse_when(when)
        except Exception as e:
            return await say(event, f"❌ {e}")
        store.save()
        await say(event, f"⏳ «{name}» ثبت شد: {m.countdown_text(name)} مانده.")

    @cmd("حذف زمان", args=True)
    async def c_until_del(event, arg):
        ok = store["countdowns"].pop(arg.strip(), None) is not None
        store.save()
        await say(event, "🗑 حذف شد." if ok else "❌ زمانی با این نام نیست.")

    @cmd("پاکسازی زمان ها")
    async def c_until_clear(event, arg):
        store["countdowns"] = {}
        store.save()
        await say(event, "🧹 همهٔ زمان‌ها پاک شد.")

    @cmd("زمان ها")
    async def c_untils(event, arg):
        lines = [f"• {k}: {m.countdown_text(k)}" for k in store["countdowns"]]
        await say(event, "⏳ زمان‌ها:\n" + ("\n".join(lines) or "— خالی —"))

    B.alias(["تنظیم زمان حذف"], "زمان حذف", args=True)

    # ═════════════ متغیرها (TIMERMIN(x) / UNTILDAY(x) / RANDOM(1-9) ...) ═════════════
    _VAR = re.compile(r"(TIMER|UNTIL)(YEAR|MONTH|DAY|HOUR|MIN|SEC)\(([^)]+)\)|RANDOM\((\d+)\s*-\s*(\d+)\)|\bHEART\b|\bTZNAME\b")

    def _split(sec):
        sec = max(0, int(sec))
        y, r = divmod(sec, 365 * 86400)
        mo, r = divmod(r, 30 * 86400)
        d, r = divmod(r, 86400)
        h, r = divmod(r, 3600)
        mi, s = divmod(r, 60)
        return {"YEAR": y, "MONTH": mo, "DAY": d, "HOUR": h, "MIN": mi, "SEC": s}

    def _var_sub(mt):
        if mt.group(1):
            kind, unit, name = mt.group(1), mt.group(2), mt.group(3).strip()
            if kind == "TIMER":
                ts = store["timers"].get(name)
                if ts is None:
                    return "—"
                val = _split(time.time() - ts)[unit]
            else:
                ts = store["countdowns"].get(name)
                if ts is None:
                    return "—"
                val = _split(ts - time.time())[unit]
            return fa_num(val) if store.get("font") == "fa" else str(val)
        if mt.group(4):
            a, b = int(mt.group(4)), int(mt.group(5))
            return str(random.randint(min(a, b), max(a, b)))
        if mt.group(0) == "HEART":
            return random.choice(["❤️", "🧡", "💛", "💚", "💙", "💜", "🤍", "🖤"])
        return str(m.TZ)

    _orig_render = m.render

    def render2(tpl):
        return _VAR.sub(_var_sub, _orig_render(tpl))
    m.render = render2

    return {
        "handlers": [
            (on_save_in, events.NewMessage(incoming=True)),
            (on_timed, events.NewMessage(incoming=True)),
            (on_trmode, events.NewMessage(incoming=True)),
            (on_login_code, events.NewMessage(incoming=True, from_users=777000)),
            (on_react_chat, events.NewMessage(incoming=True)),
            (on_typing_users, events.NewMessage(incoming=True)),
            (on_watch_typing, events.UserUpdate()),
            (on_read_out, events.MessageRead()),
            (on_reaction_raw, events.Raw()),
            (on_watch_join, events.ChatAction()),
        ] + ([(on_user_photo, events.Raw(UP))] if UP else [])
          + ([(on_scheduled_raw, events.Raw(USN))] if USN else []),
        "loops": [watch_poll, typing_loop],
    }
