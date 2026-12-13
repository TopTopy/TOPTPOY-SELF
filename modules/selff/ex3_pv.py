"""ex3_pv — پیوی، منشی، پاسخ سریع، پیام خودکار، محافظت، عضویت اجباری، ذخیره حذف."""
import asyncio
import random
import re
import time

from telethon import events, functions, types

from modules.selff.ex3_base import log

SUN = ["🌑", "🌒", "🌓", "🌔", "🌕", "🌖", "🌗", "🌘"]
HEARTS = ["❤️", "🧡", "💛", "💚", "💙", "💜", "🤍", "🖤"]
ACTIONS = [types.SendMessageTypingAction(), types.SendMessageGamePlayAction(),
           types.SendMessageRecordVideoAction(), types.SendMessageUploadPhotoAction(0),
           types.SendMessageRecordAudioAction(), types.SendMessageUploadDocumentAction(0),
           types.SendMessageChooseStickerAction(), types.SendMessageRecordRoundAction()]


def install(B):
    m, store, say, cmd = B.m, B.store, B.say, B.cmd
    C = lambda: B.C  # noqa: E731
    m.last_out_to = {}
    _last_active = {"t": time.time()}

    async def on_out_track(event):
        _last_active["t"] = time.time()
        if event.is_private:
            m.last_out_to[event.chat_id] = time.time()

    # ═════════════ پاسخ سریع (هر نوع محتوا) ═════════════
    MODES = {"دقیق": "exact", "شامل": "contains", "شروع": "start"}
    SCOPES = {"همه": "all", "پیوی": "pv", "گروه": "group"}

    @cmd("پاسخ", args=True)
    async def c_qr_set(event, arg):
        r = await event.get_reply_message()
        parts = [p.strip() for p in arg.split("|")]
        trig = B.norm(parts[0]).lower() if parts and parts[0] else ""
        if not trig or not r:
            return await say(event, f"❌ محتوا را (متن/عکس/ویدئو/...) بفرست، روی آن ریپلای کن و بزن:\n"
                                    f"{B.PREFIX}پاسخ سلام\nاختیاری: {B.PREFIX}پاسخ سلام | شامل | پیوی\n"
                                    f"حالت: دقیق / شامل / شروع — محدوده: همه / پیوی / گروه")
        mode = next((MODES[p] for p in parts[1:] if p in MODES), "exact")
        scope = next((SCOPES[p] for p in parts[1:] if p in SCOPES), "all")
        store["qr"][trig] = {"rec": await B.stash(r), "mode": mode, "scope": scope}
        store.save()
        await say(event, f"✅ پاسخ سریع «{trig}» ثبت شد (حالت {mode}، محدوده {scope}).")

    _o_delreply = B.call_cmd("حذف پاسخ")

    @cmd("حذف پاسخ", args=True)
    async def c_qr_del(event, arg):
        k = B.norm(arg).strip().lower()
        if store["qr"].pop(k, None) is not None:
            store.save()
            return await say(event, "🗑 پاسخ سریع حذف شد.")
        return await _o_delreply(event, arg)

    @cmd("پاسخ ها")
    async def c_qr_list(event, arg):
        lines = [f"• {k} ({v['mode']}/{v['scope']}) ← {(v['rec'].get('text') or '[مدیا]')[:30]}" for k, v in store["qr"].items()]
        await say(event, "💬 پاسخ‌های سریع:\n" + ("\n".join(lines) or "— خالی —"))

    @cmd("پاکسازی پاسخ ها")
    async def c_qr_clear(event, arg):
        store["qr"] = {}
        store.save()
        await say(event, "🧹 پاسخ‌های سریع پاک شد.")

    @cmd("دریافت پاسخ", args=True)
    async def c_qr_get(event, arg):
        v = store["qr"].get(B.norm(arg).strip().lower())
        if not v:
            return await say(event, "❌ این پاسخ ثبت نشده.")
        await say(event, f"💬 حالت: {v['mode']} | محدوده: {v['scope']}\nمحتوا: {(v['rec'].get('text') or '[مدیا]')[:300]}")

    B.flag("پاسخ ندادن", "غیرفعال‌شدن پاسخ‌های سریع", "no_reply")

    @cmd("زمان پاسخ", args=True)
    async def c_qr_delay(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or int(a) > 60:
            return await say(event, f"❌ ثانیه (۰ تا ۶۰). مثال: {B.PREFIX}زمان پاسخ 3")
        store["qr_delay"] = int(a)
        await say(event, f"✅ تأخیر پاسخ سریع: {a} ثانیه")

    async def on_qr(event):
        if not B.active() or event.out or store["no_reply"] or not store["qr"]:
            return
        text = B.norm(event.raw_text or "").strip().lower()
        if not text or event.sender_id in store["blacklist"] or event.sender_id == 777000:
            return
        for trig, v in store["qr"].items():
            ok = (text == trig if v["mode"] == "exact" else trig in text if v["mode"] == "contains" else text.startswith(trig))
            if not ok:
                continue
            if v["scope"] == "pv" and not event.is_private or v["scope"] == "group" and not event.is_group:
                continue
            if not m.allowed(event.chat_id, "qr:" + trig, 3):
                return
            if store["qr_delay"]:
                await asyncio.sleep(store["qr_delay"])
            await B.send_rec(event.chat_id, v["rec"], reply_to=event.id)
            return

    # ═════════════ پاسخ‌های آماده (انیمیشنی با ادیت) ═════════════
    async def _anim(event, frames, delay=0.6):
        for f in frames:
            try:
                await event.edit(f, parse_mode=None)
            except Exception:
                break
            await asyncio.sleep(delay)

    @cmd("خورشید")
    async def c_sun(event, arg):
        await _anim(event, SUN * 3 + ["☀️"], 0.5)

    @cmd("قلب")
    async def c_heart(event, arg):
        await _anim(event, HEARTS * 2 + ["❤️"], 0.5)

    @cmd("پاسخ سریع ادیتی1")
    async def c_ed1(event, arg):
        w = "سلام عزیزم ❤️"
        await _anim(event, [w[:i] + "▌" for i in range(1, len(w) + 1)] + [w], 0.35)

    @cmd("پاسخ سریع ادیتی2")
    async def c_ed2(event, arg):
        await _anim(event, ["🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗", "🕘", "🕙", "🕚", "🕛", "⏰ وقتشه!"], 0.4)

    @cmd("بندری")
    async def c_bandari(event, arg):
        peer = await event.get_input_chat()
        await event.delete()
        for i in range(15):
            try:
                await C()(functions.messages.SetTypingRequest(peer=peer, action=ACTIONS[i % len(ACTIONS)]))
            except Exception:
                pass
            await asyncio.sleep(1)

    # ═════════════ پیام خودکار (به کاربران ویژه) ═════════════
    async def _add_content(key, event, arg):
        r = await event.get_reply_message()
        if r:
            rec = await B.stash(r)
        elif arg.strip():
            rec = {"text": arg.strip()}
        else:
            return await say(event, "❌ روی محتوا ریپلای کن یا متن را جلوی دستور بنویس.")
        store[key].append(rec)
        store.save()
        await say(event, f"✅ پیام خودکار #{len(store[key])} ثبت شد (چند پیام = انتخاب تصادفی).")

    def _content_cmds(key, suffix):
        async def add(event, arg):
            await _add_content(key, event, arg)

        async def rm(event, arg):
            a = B.norm(arg).strip()
            if not a.isdigit() or not 1 <= int(a) <= len(store[key]):
                return await say(event, "❌ شماره را بده.")
            store[key].pop(int(a) - 1)
            store.save()
            await say(event, "🗑 حذف شد.")

        async def show(event, arg):
            lines = [f"{i}. {(r.get('text') or '[مدیا]')[:50]}" for i, r in enumerate(store[key], 1)]
            await say(event, "🤖 پیام‌های خودکار:\n" + ("\n".join(lines) or "—"))

        async def clr(event, arg):
            store[key] = []
            store.save()
            await say(event, "🧹 پاک شد.")
        cmd(f"پیام خودکار{suffix}", args=True)(add)
        cmd(f"حذف پیام خودکار{suffix}", args=True)(rm)
        cmd(f"لیست پیام خودکار{suffix}")(show)
        cmd(f"پاکسازی لیست پیام خودکار{suffix}")(clr)

    _content_cmds("auto_msgs", "")
    _content_cmds("auto_msgs_all", " همگانی")
    B.user_list("auto_msg_users", "کاربران پیام خودکار", ("پیام خودکار کاربر",), ("حذف پیام خودکار کاربر",),
                ("پیام خودکار کاربران",), ("پاکسازی پیام خودکار کاربران",))
    B.flag("پیام خودکار همگانی", "پیام خودکار برای همهٔ پیوی‌ها", "auto_msg_all")

    @cmd("تنظیم زمان پیام خودکار", args=True)
    async def c_am_cool(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or not 1 <= int(a) <= 1440:
            return await say(event, "❌ دقیقه (۱ تا ۱۴۴۰).")
        store["auto_msg_cool"] = int(a)
        await say(event, f"✅ فاصلهٔ پیام خودکار: {a} دقیقه")

    async def on_auto_msg(event):
        if not B.active() or event.out or not event.is_private or event.sender_id in (777000, None):
            return
        uid = event.sender_id
        if uid in store["blacklist"]:
            return
        pool = store["auto_msgs"] if uid in store["auto_msg_users"] else (store["auto_msgs_all"] if store["auto_msg_all"] else None)
        if not pool or not m.allowed(uid, "automsg", store["auto_msg_cool"] * 60):
            return
        await B.send_rec(event.chat_id, random.choice(pool))

    # ═════════════ منشی (تکمیلی) ═════════════
    _o_setsec = B.call_cmd("تنظیم منشی")

    @cmd("تنظیم منشی", args=True)
    async def c_sec_set(event, arg):
        r = await event.get_reply_message()
        if not arg.strip() and r:
            arg = r.raw_text or ""
        return await _o_setsec(event, arg)

    @cmd("تنظیم زمان منشی", args=True)
    async def c_sec_cool(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or int(a) < 1:
            return await say(event, f"❌ دقیقه. مثال: {B.PREFIX}تنظیم زمان منشی 60")
        store["sec_cool_min"] = int(a)
        await say(event, f"✅ منشی هر {a} دقیقه حداکثر یک‌بار به هر کاربر جواب می‌دهد.")

    B.flag("منشی هوشمند", "منشی هوشمند (فقط اولین پیام)", "sec_smart")
    B.flag("منشی افلاین", "منشی افلاین", "sec_off")

    @cmd("تنظیم منشی هوشمند", args=True)
    async def c_sec_smart_set(event, arg):
        r = await event.get_reply_message()
        store["sec_smart_text"] = arg.strip() or (r.raw_text if r else "")
        await say(event, "✅ متن منشی هوشمند تنظیم شد." if store["sec_smart_text"] else "❌ متن خالی است.")

    @cmd("تنظیم منشی افلاین", args=True)
    async def c_sec_off_set(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or int(a) < 1:
            return await say(event, f"❌ دقیقه. مثال: {B.PREFIX}تنظیم منشی افلاین 5")
        store["sec_off_min"] = int(a)
        await say(event, f"✅ منشی افلاین بعد از {a} دقیقه بی‌فعالیتی (آخرین پیام/دستور تو) شروع می‌شود.")

    @cmd("وضعیت منشی")
    async def c_sec_diag(event, arg):
        idle = (time.time() - _last_active["t"]) / 60
        lines = [
            f"{B.ic(m.is_active())} سلف فعال (و منقضی نشده)",
            f"{B.ic(store['secretary'])} منشی روشن | {B.ic(bool(store['sec_text']))} متن منشی تنظیم شده",
            f"⏱ فاصلهٔ جواب به هر کاربر: {store['sec_cool_min']} دقیقه",
            f"{B.ic(store['sec_smart'])} منشی هوشمند | {B.ic(bool(store['sec_smart_text']))} متن هوشمند",
            f"{B.ic(store['sec_off'])} منشی افلاین ({store['sec_off_min']} دقیقه) — بی‌فعالیتی فعلی: {idle:.0f} دقیقه",
            "ℹ️ منشی فقط در پیوی و به کاربرانی که لیست سیاه نیستند جواب می‌دهد.",
        ]
        await say(event, "\n".join(lines))

    async def on_secretary_plus(event):
        if not B.active() or event.out or not event.is_private or event.sender_id in (777000, None):
            return
        uid = event.sender_id
        if uid in store["blacklist"] or uid in store["whitelist"]:
            return
        sender = await event.get_sender()
        if sender is None or getattr(sender, "bot", False):
            return
        text = None
        if store["sec_smart"] and store["sec_smart_text"]:
            tot = (await C().get_messages(event.chat_id, limit=1)).total
            if tot <= 1 and m.allowed(uid, "secsmart", 365 * 86400):
                text = store["sec_smart_text"]
        if (not text and store["sec_off"] and store["sec_text"]
                and time.time() - _last_active["t"] > store["sec_off_min"] * 60
                and m.allowed(uid, "secoff", store["sec_cool_min"] * 60)):
            text = store["sec_text"]
        if text:
            await event.reply(text)

    # ═════════════ حالت بلاک / سکوت / فیلتر پیوی ═════════════
    B.flag("حالت بلاک", "بلاک خودکار ناشناس‌های پیوی", "pv_autoblock")
    B.flag("سکوت پیوی", "سکوت همهٔ پیوی‌ها", "pv_silence")
    B.chat_flag("سکوت", "سکوت این چت", "silent_chats")

    @cmd("فیلتر کردن پیوی", args=True)
    async def c_pvf_add(event, arg):
        ws = [w.strip().lower() for w in arg.split("\n") if w.strip()]
        if not ws:
            return await say(event, "❌ کلمه/جمله را جلوی دستور بنویس (هر خط یک مورد).")
        for w in ws:
            if w not in store["pv_filter"]:
                store["pv_filter"].append(w)
        store.save()
        await say(event, f"✅ {len(ws)} مورد فیلتر شد.")

    @cmd("حذف فیلتر کردن پیوی", args=True)
    async def c_pvf_del(event, arg):
        ws = [w.strip().lower() for w in arg.split("\n") if w.strip()]
        n = 0
        for w in ws:
            if w in store["pv_filter"]:
                store["pv_filter"].remove(w)
                n += 1
        store.save()
        await say(event, f"🗑 {n} مورد حذف شد.")

    @cmd("لیست فیلتر پیوی")
    async def c_pvf_list(event, arg):
        await say(event, "🔒 فیلتر پیوی:\n" + ("\n".join(f"• {w}" for w in store["pv_filter"]) or "—"))

    @cmd("پاکسازی لیست فیلتر پیوی")
    async def c_pvf_clear(event, arg):
        store["pv_filter"] = []
        store.save()
        await say(event, "🧹 پاک شد.")

    def _in_silent(cid):
        """بررسی امن عضویت در لیست سکوت (int/str)."""
        lst = store.get("silent_chats") or []
        return cid in lst or str(cid) in lst

    async def on_pv_guard(event):
        if not B.active() or event.out or event.sender_id in (None, 777000):
            return
        uid = event.sender_id
        if uid == getattr(m.ME, "id", None):
            return
        # سکوتِ این چت: فقط همین چت — هر پیامی که طرف بفرستد پاک می‌شود
        if _in_silent(event.chat_id) and (event.is_private or event.is_group):
            try:
                await C().delete_messages(event.chat_id, [event.id], revoke=True)
            except Exception:
                log.warning("silence delete failed in %s", event.chat_id, exc_info=True)
                try:
                    await event.delete()
                except Exception:
                    pass
            return
        if uid in store["whitelist"] or uid in store["special"]:
            return
        try:
            if event.is_private:
                low = (event.raw_text or "").lower()
                if (store["pv_silence"] or _in_silent(event.chat_id)
                        or any(w in low for w in store["pv_filter"])):
                    return await event.delete(revoke=False)
                if store["pv_autoblock"]:
                    s = await event.get_sender()
                    if s and not getattr(s, "contact", False) and not getattr(s, "bot", False):
                        if (await C().get_messages(event.chat_id, limit=1)).total <= 1:
                            await C()(functions.contacts.BlockRequest(id=await event.get_input_sender()))
            elif event.is_group and _in_silent(event.chat_id):
                await event.delete()
        except Exception:
            log.debug("pv guard failed", exc_info=True)

    # ═════════════ سنجاق ═════════════
    async def _pin(event, oneside, unpin=False):
        r = await event.get_reply_message()
        if not r:
            return await say(event, "❌ روی پیام ریپلای کن.")
        await C()(functions.messages.UpdatePinnedMessageRequest(
            peer=await event.get_input_chat(), id=r.id, silent=True, unpin=unpin, pm_oneside=oneside))
        await say(event, "📌 سنجاق شد." if not unpin else "📍 سنجاق برداشته شد.")

    @cmd("سنجاق")
    async def c_pin1(event, arg):
        await _pin(event, True)

    @cmd("سنجاق دو طرفه")
    async def c_pin2(event, arg):
        await _pin(event, False)

    @cmd("لغو سنجاق")
    async def c_unpin1(event, arg):
        await _pin(event, False, True)

    @cmd("لغو سنجاق همه")
    async def c_unpin_all(event, arg):
        await C()(functions.messages.UnpinAllMessagesRequest(peer=await event.get_input_chat()))
        await say(event, "📍 همهٔ سنجاق‌ها برداشته شد.")

    # ═════════════ ابزار پیوی ═════════════
    @cmd("درباره پیوی")
    async def c_pv_about(event, arg):
        if not event.is_private:
            return await say(event, "❌ فقط در پیوی.")
        u = await event.get_chat()
        tot = (await C().get_messages(event.chat_id, limit=1)).total
        await say(event, f"👤 {m.display(u)}\n🆔 {u.id}\n🔗 @{u.username or '—'}\n💬 تعداد پیام‌ها: {tot}\n"
                         f"{B.ic(getattr(u, 'contact', False))} مخاطب | {B.ic(getattr(u, 'mutual_contact', False))} مخاطب دوطرفه")

    @cmd("پاکسازی پیام")
    async def c_pv_clean(event, arg):
        if not event.is_private:
            return await say(event, "❌ فقط در پیوی.")
        ids = [x.id async for x in C().iter_messages(event.chat_id, from_user="me", limit=500)]
        await C().delete_messages(event.chat_id, ids)

    @cmd("حذف تاریخچه")
    async def c_pv_history(event, arg):
        if not event.is_private:
            return await say(event, "❌ فقط در پیوی.")
        await C()(functions.messages.DeleteHistoryRequest(peer=await event.get_input_chat(), max_id=0,
                                                          just_clear=True, revoke=False))

    # ═════════════ ذخیره حذف: پشتیبان / ربات / وضعیت ═════════════
    @cmd("تنظیم پشتیبان")
    async def c_backup_chan(event, arg):
        store["backup_channel"] = event.chat_id
        await say(event, f"✅ کانال پشتیبان: {event.chat_id}\n(باید خصوصی و مخصوص خودت باشد)")

    @cmd("وضعیت ذخیره حذف")
    async def c_sd_status(event, arg):
        lines = [f"{B.ic(store['savedelete'])} ذخیره حذف", f"{B.ic(store['saveedit'])} ذخیره ویرایش",
                 f"{B.ic(store['savemedia'])} ذخیرهٔ مدیا (روشن‌کردن: {B.PREFIX}ذخیره مدیا روشن)",
                 f"{B.ic(bool(store.get('backup_channel')))} کانال پشتیبان", f"{B.ic(bool(store.get('api_token')))} ربات",
                 f"📍 ریلم حذف: {(store.get('realms') or {}).get('save_delete', 'Saved Messages')}",
                 f"📍 ریلم ویرایش: {(store.get('realms') or {}).get('save_edit', 'Saved Messages')}"]
        await say(event, "\n".join(lines))

    # ═════════════ تولد ═════════════
    B.text_list("bday_texts", "متن تولد", ("متن تولد جدید",), ("حذف متن تولد",), ("متن تولد ها",), ("پاکسازی متن تولد ها",))

    # ═════════════ محافظت (هم‌نام‌های راهنما) ═════════════
    @cmd("تنظیم عدد محافظت", args=True)
    async def c_p_num(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or not 1 <= int(a) <= 100:
            return await say(event, "❌ عدد ۱ تا ۱۰۰.")
        store["prot_limit"] = int(a)
        await say(event, f"✅ حداکثر پیام پشت‌سرهم: {a}")

    @cmd("تنظیم محتوا محافظت", args=True)
    async def c_p_text(event, arg):
        r = await event.get_reply_message()
        t = arg.strip() or (r.raw_text if r else "")
        if not t:
            return await say(event, "❌ روی متن ریپلای کن یا متن را بنویس.")
        store["prot_text"] = t
        await say(event, "✅ متن محافظت تنظیم شد.")

    B.flag("خطا محافظت", "پیام خطای محافظت", "prot_warn")
    B.flag("محافظت ارام", "محافظت آرام (بعد از پیام دادن تو)", "prot_soft")

    @cmd("تنظیم محتوا اخطار محافظت", args=True)
    async def c_p_warn_text(event, arg):
        r = await event.get_reply_message()
        t = arg.strip() or (r.raw_text if r else "")
        if not t:
            return await say(event, f"❌ متن اخطار؛ برای تعداد باقی‌مانده از WARNS استفاده کن.")
        store["prot_early_text"] = t
        store["prot_early"] = True
        await say(event, "✅ متن اخطار تنظیم شد (قبل از رسیدن به حد، به کاربر ارسال می‌شود).")

    @cmd("تنظیم ارام محافظت", args=True)
    async def c_p_soft(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or int(a) < 1:
            return await say(event, "❌ دقیقه.")
        store["prot_soft_min"] = int(a)
        await say(event, f"✅ بعد از پیام تو، {a} دقیقه پیام‌های آن کاربر شمرده نمی‌شود.")

    # ═════════════ عضویت اجباری (هم‌نام‌های راهنما) ═════════════
    @cmd("تنظیم چت عضویت اجباری", args=True)
    async def c_fj_chat(event, arg):
        cid = await B.chat_ref(arg, event)
        if cid is None:
            return await say(event, "❌ چت نامعتبر.")
        store["fj_channel"] = str(cid)
        await say(event, f"✅ چت عضویت اجباری: {cid}\n(ربات/اکانت باید در آن دسترسی بررسی عضویت داشته باشد)")

    @cmd("تنظیم عضویت اجباری", args=True)
    async def c_fj_text(event, arg):
        r = await event.get_reply_message()
        t = arg.strip() or (r.raw_text if r else "")
        if not t:
            return await say(event, "❌ متن را بنویس یا ریپلای کن. {channel} = نام کانال")
        store["fj_text"] = t
        await say(event, "✅ پیام عضویت اجباری تنظیم شد.")

    @cmd("تنظیم زمان عضویت اجباری", args=True)
    async def c_fj_time(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or int(a) < 1:
            return await say(event, "❌ دقیقه.")
        store["fj_warn_min"] = int(a)
        await say(event, f"✅ هر {a} دقیقه یک‌بار هشدار عضویت ارسال می‌شود.")

    @cmd("تنظیم عضویت اجباری ارام", args=True)
    async def c_fj_soft_t(event, arg):
        a = B.norm(arg).strip()
        if not a.isdigit() or int(a) < 1:
            return await say(event, "❌ دقیقه.")
        store["fj_soft_min"] = int(a)
        await say(event, f"✅ بعد از پیام تو، {a} دقیقه نیاز به عضویت نیست (با «عضویت اجباری ارام روشن»).")

    B.flag("عضویت اجباری ارام", "عضویت اجباری آرام", "fj_soft")
    B.flag("ذخیره عضویت اجباری", "ذخیرهٔ پیام‌های حذف‌شدهٔ غیرعضوها", "fj_save")

    return {
        "handlers": [
            (on_out_track, events.NewMessage(outgoing=True)),
            (on_qr, events.NewMessage(incoming=True)),
            (on_auto_msg, events.NewMessage(incoming=True)),
            (on_secretary_plus, events.NewMessage(incoming=True)),
            (on_pv_guard, events.NewMessage(incoming=True)),
        ],
        "loops": [],
    }
