"""TOPY SELF — extras_self: قابلیتهای درخواستی لیست SELF2017m که در ماژولهای قبل نبودند.

از selfbot.py با extras_self.setup(module) فراخوانی میشود.
تمام دستورها فارسیاند و با همان الگوی `.دستور` رجیستری مرکزی ثبت میشوند.
"""
import asyncio
import json
import logging
import random
import time
import urllib.parse
import urllib.request
from datetime import datetime, date
from pathlib import Path

from telethon import events, functions, types
from telethon.tl.types import MessageEntityMentionName

log = logging.getLogger("topy.extras_self")

NEW = {
    "sticker_files": [],          # مسیر فایلهای استیکر جمعآوری شده
    "sticker_chats": [],          # چتهایی که استیکر خودکار در آنها ارسال میشود
    "sticker_on": False,
    "sticker_delay": 60,          # دقیقه
    "sticker_next": 0,
    "echo_chats": [],
    "self_admins": [],
    "nicknames": {},              # user_id -> لقب
    "weather_city": "Tehran",
}


def setup(m):
    store = m.store
    cmd = m.cmd
    say = m.say
    client = m.client
    DATA = m.DATA
    TZ = m.TZ

    store.ensure_defaults(NEW)
    store.save()

    def save():
        try:
            store.save()
        except Exception:
            log.exception("extras_self save failed")

    def num(s, default=None):
        try:
            return int(str(s).replace(",", "").strip())
        except Exception:
            return default

    # ───────────────────────── استیکر خودکار ─────────────────────────
    sticker_dir = DATA / "stickers"
    sticker_dir.mkdir(parents=True, exist_ok=True)

    @cmd("استیکر تنظیم", args=True)
    async def _sticker_add(event, arg):
        r = await event.get_reply_message()
        if not r or not getattr(r, "sticker", None) or not r.document:
            return await say(event, "❌ روی یک استیکر ریپلای کن.")
        try:
            path = await client.download_media(r.document, file=str(sticker_dir / f"{r.id}.webp"))
        except Exception as e:
            return await say(event, f"❌ دانلود استیکر نشد: {type(e).__name__}")
        files = store.setdefault("sticker_files", [])
        if path not in files:
            files.append(path)
        save()
        await say(event, f"✅ استیکر ذخیره شد. تعداد: {len(files)}")

    @cmd("استیکر لیست")
    async def _sticker_list(event):
        files = store.get("sticker_files") or []
        await say(event, f"🖼 استیکرهای ذخیرهشده: {len(files)}\nچتهای فعال: {len(store.get('sticker_chats') or [])}\nزمان: {store.get('sticker_delay', 60)} دقیقه" if files else "❌ استیکری ذخیره نشده. روی استیکر ریپلای کن و `.استیکر تنظیم` بزن.")

    @cmd("استیکر پاک")
    async def _sticker_clear(event):
        files = store.get("sticker_files") or []
        for p in files:
            try:
                Path(p).unlink(missing_ok=True)
            except Exception:
                pass
        store["sticker_files"] = []
        save()
        await say(event, "🧹 لیست استیکرها پاک شد.")

    @cmd("استیکر زمان", args=True)
    async def _sticker_time(event, arg):
        n = num(arg)
        if not n or n < 1:
            return await say(event, "❌ مثال: `.استیکر زمان 30` (دقیقه)")
        store["sticker_delay"] = n
        store["sticker_next"] = 0
        save()
        await say(event, f"⏱ فاصلهٔ استیکر: {n} دقیقه")

    @cmd("استیکر چت", args=True)
    async def _sticker_chat(event, arg):
        chats = store.setdefault("sticker_chats", [])
        if not chats:
            return await say(event, "❌ اول `.استیکر تنظیم` بزن.")
        if event.chat_id in chats:
            chats.remove(event.chat_id)
            msg = "↩️ استیکر خودکار در این چت خاموش شد."
        else:
            chats.append(event.chat_id)
            msg = "✅ استیکر خودکار در این چت روشن شد."
        save()
        await say(event, msg)

    @cmd("استیکر خودکار", args=True)
    async def _sticker_auto(event, arg):
        a = (arg or "").strip()
        if a in ("روشن", "on"):
            store["sticker_on"] = True
        elif a in ("خاموش", "off"):
            store["sticker_on"] = False
        else:
            return await say(event, "❌ `.استیکر خودکار روشن` یا `خاموش`")
        save()
        await say(event, f"✅ استیکر خودکار: {'روشن' if store['sticker_on'] else 'خاموش'}")

    async def sticker_loop():
        while True:
            await asyncio.sleep(20)
            try:
                if not m.is_active():
                    continue
                if not store.get("sticker_on") or not store.get("sticker_files") or not store.get("sticker_chats"):
                    continue
                if time.time() < store.get("sticker_next", 0):
                    continue
                store["sticker_next"] = time.time() + max(1, store.get("sticker_delay", 60)) * 60
                save()
                path = random.choice(store["sticker_files"])
                for cid in list(store["sticker_chats"]):
                    try:
                        await client.send_file(cid, path)
                    except Exception:
                        log.debug("sticker send failed in %s", cid, exc_info=True)
                    await asyncio.sleep(1)
            except Exception:
                log.exception("sticker loop failed")

    # ───────────────────────── اکو ─────────────────────────
    @cmd("اکو", args=True)
    async def _echo(event, arg):
        chats = store.setdefault("echo_chats", [])
        if event.chat_id in chats:
            chats.remove(event.chat_id)
            msg = "↩️ اکو در این چت خاموش شد."
        else:
            chats.append(event.chat_id)
            msg = "✅ اکو در این چت روشن شد."
        save()
        await say(event, msg)

    async def on_echo(ev):
        if not m.is_active():
            return
        if ev.out or ev.chat_id not in (store.get("echo_chats") or []):
            return
        text = ev.raw_text or ""
        if (getattr(m, "PREFIX", ".") and text.startswith(m.PREFIX)) or (
                not getattr(m, "PREFIX", ".") and m._is_command_text(text)):
            return
        try:
            await ev.reply(ev.raw_text or "")
        except Exception:
            pass

    # ───────────────────────── پیوی و گروه ─────────────────────────
    @cmd("پیوی اطلاعات")
    async def _pv_info(event):
        uid, peer = await m.get_target(event)
        if not uid:
            return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
        try:
            u = await client.get_entity(uid)
            txt = (f"👤 اطلاعات پیوی\n"
                   f"نام: {m.display(u)}\n"
                   f"آیدی: {uid}\n"
                   f"یوزرنیم: @{u.username}" if getattr(u, "username", None) else f"👤 اطلاعات پیوی\nنام: {m.display(u)}\nآیدی: {uid}")
            await say(event, txt)
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}")

    @cmd("پیوی پاکسازی", "پاکسازی پیوی دو طرفه")
    async def _pv_purge(event):
        try:
            peer = await event.get_input_chat()
            await client(functions.messages.DeleteChatRequest(peer=peer, just_history=False))
            await say(event, "✅ تمام پیامهای پیوی از دو طرف پاک شد.")
        except Exception as e:
            await say(event, f"❌ پاکسازی نشد: {type(e).__name__}")

    @cmd("گروه اطلاعات")
    async def _group_info(event):
        if event.is_private:
            return await say(event, "❌ این دستور در گروه/کانال کار میکند.")
        try:
            ch = await event.get_chat()
            title = getattr(ch, "title", "—")
            cnt = (await client.get_participants(event.chat_id, limit=1)).total
            txt = (f"👥 اطلاعات گروه\nنام: {title}\nآیدی: {event.chat_id}\n"
                   f"اعضا: {cnt}\n" + (f"لینک: {ch.username and '@' + ch.username}\n" if getattr(ch, "username", None) else ""))
            await say(event, txt)
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}")

    @cmd("گروه نام", args=True)
    async def _group_title(event, arg):
        if event.is_private or not arg.strip():
            return await say(event, "❌ نام بده: `.گروه نام متن جدید`")
        try:
            peer = await event.get_input_chat()
            try:
                await client(functions.channels.EditTitleRequest(channel=peer, title=arg.strip()))
            except Exception:
                await client(functions.messages.EditChatTitleRequest(peer=peer, title=arg.strip()))
            await say(event, "✅ نام گروه تغییر یافت.")
        except Exception as e:
            await say(event, f"❌ تغییر نشد (ادمین لازم است): {type(e).__name__}")

    @cmd("گروه پاکسازی", args=True)
    async def _group_purge(event, arg):
        if event.is_private:
            return await say(event, "❌ فقط در گروه.")
        kind = (arg or "همه").strip()
        checks = {
            "عکس": lambda x: bool(getattr(x, "photo", None)),
            "گیف": lambda x: bool(getattr(x, "gif", None) or getattr(getattr(x, "document", None), "gif", False)),
            "ویدیو": lambda x: bool(getattr(x, "video", None)),
            "آهنگ": lambda x: bool(getattr(x, "audio", None)),
            "فایل": lambda x: bool(getattr(x, "document", None)),
            "همه": lambda x: True,
        }
        fn = checks.get(kind)
        if not fn:
            return await say(event, "❌ گزینه: عکس | گیف | ویدیو | آهنگ | فایل | همه")
        ids = []
        async for msg in client.iter_messages(event.chat_id, limit=1500):
            if fn(msg):
                ids.append(msg.id)
        if not ids:
            return await say(event, f"❌ پیامی از نوع {kind} پیدا نشد.")
        ok = 0
        for i in range(0, len(ids), 100):
            try:
                await client.delete_messages(event.chat_id, ids[i:i + 100])
                ok += len(ids[i:i + 100])
            except Exception:
                pass
        await say(event, f"🧹 {ok} پیام ({kind}) پاک شد.")

    @cmd("پاکسازی کاربر", args=True)
    async def _purge_user(event, arg):
        uid, _ = await m.get_target(event)
        if not uid:
            return await say(event, "❌ روی پیام کاربر ریپلای کن.")
        ids = []
        async for msg in client.iter_messages(event.chat_id, limit=1500):
            if msg.sender_id == uid:
                ids.append(msg.id)
        ok = 0
        for i in range(0, len(ids), 100):
            try:
                await client.delete_messages(event.chat_id, ids[i:i + 100])
                ok += len(ids[i:i + 100])
            except Exception:
                pass
        await say(event, f"🧹 {ok} پیام از کاربر {uid} پاک شد.")

    @cmd("ربات پاکسازی")
    async def _kick_bots(event):
        if event.is_private:
            return await say(event, "❌ فقط در گروه.")
        n = 0
        try:
            async for u in client.iter_participants(event.chat_id):
                if not getattr(u, "bot", False):
                    continue
                try:
                    peer = await event.get_input_chat()
                    try:
                        await client(functions.channels.KickFromChannelRequest(
                            channel=peer, user_id=u.id, kicked=True))
                    except Exception:
                        await client(functions.messages.DeleteChatUserRequest(
                            chat_id=event.chat_id, user_id=u.id, revoke_history=False))
                    n += 1
                except Exception:
                    pass
            await say(event, f"🧹 {n} ربات اخراج شد.")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__} (ادمین لازم است)")

    # ───────────────────────── منشن ─────────────────────────
    @cmd("منشن ادمین", "تگ ادمین")
    async def _mention_admins(event):
        await _mention(event, "admins")

    @cmd("منشن ممبر", "تگ ممبر")
    async def _mention_members(event):
        await _mention(event, "members")

    @cmd("منشن ربات", "تگ ربات")
    async def _mention_bots(event):
        await _mention(event, "bots")

    @cmd("منشن با ایدی", "تگ با ایدی", args=True)
    async def _mention_by_id(event, arg):
        cid = num(arg)
        if not cid:
            return await say(event, "❌ آیدی گروه بده: `.منشن با ایدی -100...`")
        await _mention(event, "all", chat=cid)

    async def _mention(event, who, chat=None):
        target = chat or event.chat_id
        try:
            users = await client.get_participants(target)
        except Exception as e:
            return await say(event, f"❌ دسترسی به اعضا نشد: {type(e).__name__}")
        if who == "admins":
            users = [u for u in users if getattr(getattr(u, "participant", None), "admin_rights", None)]
        elif who == "bots":
            users = [u for u in users if getattr(u, "bot", False)]
        elif who == "members":
            users = [u for u in users if not getattr(u, "bot", False)]
        users = users[:200]
        if not users:
            return await say(event, "❌ کسی پیدا نشد.")
        text = "📢 " + " ".join("●" for _ in users)
        ents, off = [], 3
        for u in users:
            ents.append(MessageEntityMentionName(offset=off, length=1, user_id=u.id))
            off += 2
        try:
            await client.send_message(event.chat_id, text, formatting_entities=ents, parse_mode=None)
        except Exception as e:
            await say(event, f"❌ ارسال نشد: {type(e).__name__}")

    # ───────────────────────── مدیران سلف ─────────────────────────
    @cmd("مدیر سلف اضافه")
    async def _admin_add(event):
        uid, _ = await m.get_target(event)
        if not uid:
            return await say(event, "❌ روی کاربر ریپلای کن.")
        a = store.setdefault("self_admins", [])
        if uid not in a:
            a.append(uid)
        save()
        await say(event, f"✅ {uid} به مدیران سلف اضافه شد.")

    @cmd("مدیر سلف حذف")
    async def _admin_del(event):
        uid, _ = await m.get_target(event)
        if not uid:
            return await say(event, "❌ روی کاربر ریپلای کن.")
        a = store.setdefault("self_admins", [])
        if uid in a:
            a.remove(uid)
        save()
        await say(event, f"✅ {uid} از مدیران سلف حذف شد.")

    @cmd("مدیران سلف")
    async def _admin_list(event):
        a = store.get("self_admins") or []
        await say(event, "👑 مدیران سلف:\n" + ("\n".join(f"• {x}" for x in a) if a else "— خالی —"))

    @cmd("مدیران سلف پاکسازی")
    async def _admin_clear(event):
        store["self_admins"] = []
        save()
        await say(event, "🧹 لیست مدیران سلف پاک شد.")

    # ───────────────────────── متفرقه ─────────────────────────
    @cmd("کلمه به کلمه", args=True)
    async def _word_by_word(event, arg):
        text = (await m.text_arg(event, arg)).strip()
        if not text:
            return await say(event, "❌ متن بده یا ریپلای کن.")
        words = text.split()
        out = []
        for w in words:
            out.append(w)
            await event.respond(" ".join(out))
            await asyncio.sleep(0.4)

    @cmd("سن", args=True)
    async def _age(event, arg):
        s = arg.strip()
        try:
            d = datetime.strptime(s, "%Y-%m-%d").date()
        except Exception:
            return await say(event, "❌ تاریخ به شکل YYYY-MM-DD بده. مثال: `.سن 1385-05-10` یا `.سن 2006-08-01`")
        today = date.today()
        years = today.year - d.year - ((today.month, today.day) < (d.month, d.day))
        months = today.month - d.month
        if today.day < d.day:
            months -= 1
        if months < 0:
            months += 12
        await say(event, f"🎂 سن: {years} سال و {months} ماه")

    @cmd("آب هوا", "آب و هوا", args=True)
    async def _weather(event, arg):
        city = arg.strip() or store.get("weather_city", "Tehran")
        try:
            q = urllib.parse.quote(city)
            # open-meteo از latitude/longitude استفاده میکند؛.from city name از geocoding عمومی
            geo = json.loads(urllib.request.urlopen(
                f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1&language=fa",
                timeout=20).read().decode("utf-8"))
            res = geo.get("results") or []
            if not res:
                return await say(event, f"❌ شهر «{city}» پیدا نشد.")
            la, lo = res[0]["latitude"], res[0]["longitude"]
            data = json.loads(urllib.request.urlopen(
                f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}"
                "&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
                timeout=20).read().decode("utf-8"))
            c = data.get("current", {})
            store["weather_city"] = city
            save()
            await say(event, (f"🌤 آب و هوای {city}\n"
                              f"🌡 دما: {c.get('temperature_2m')}°C\n"
                              f"💧 رطوبت: {c.get('relative_humidity_2m')}%\n"
                              f"💨 باد: {c.get('wind_speed_10m')} km/h"))
        except Exception as e:
            await say(event, f"❌ سرویس آب و هوا در دسترس نیست: {type(e).__name__}")

    @cmd("فوروارد پیوی")
    async def _forward_pm(event):
        r = await event.get_reply_message()
        if not r:
            return await say(event, "❌ روی پیامی ریپلای کن.")
        try:
            await client.forward_messages("me", r)
            await say(event, "✅ پیام به پیوی شما فوروارد شد.")
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}")

    @cmd("تعداد تکرار", args=True)
    async def _count_text(event, arg):
        q = (await m.text_arg(event, arg)).strip()
        if not q:
            return await say(event, "❌ متن بده یا ریپلای کن.")
        n = 0
        async for msg in client.iter_messages(event.chat_id, limit=1000):
            if q in (msg.raw_text or ""):
                n += 1
        await say(event, f"🔢 «{q[:60]}» در {n} پیام از ۱۰۰۰ پیام اخیر تکرار شده است.")

    @cmd("لقب", args=True)
    async def _nickname(event, arg):
        uid, _ = await m.get_target(event)
        if not uid:
            return await say(event, "❌ ریپلای کن یا در پیوی بزن.")
        nick = arg.strip() or "—"
        store.setdefault("nicknames", {})[str(uid)] = nick
        save()
        await say(event, f"🏷 لقب {uid}: {nick}")

    @cmd("لقب لیست")
    async def _nickname_list(event):
        d = store.get("nicknames") or {}
        await say(event, "🏷 لقبها:\n" + ("\n".join(f"• {k}: {v}" for k, v in d.items()) if d else "— خالی —"))

    @cmd("تست سلف")
    async def _self_test(event):
        t = time.time()
        try:
            me = await client.get_me()
            ping = int((time.time() - t) * 1000)
            left = "∞"
            exp = store.get("expire_at", 0)
            if exp:
                left = f"{max(0, int((exp - time.time()) // 86400))} روز"
            await say(event, (f"✅ سلف آنلاین است\n"
                              f"👤 {m.display(me)}\n"
                              f"⚡ پاسخ: {ping} ms\n"
                              f"⏳ اعتبار: {left}\n"
                              f"🖼 استیکر: {len(store.get('sticker_files') or [])}\n"
                              f"👑 مدیران: {len(store.get('self_admins') or [])}"))
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}")

    @cmd("به فایل")
    async def _to_file(event):
        r = await event.get_reply_message()
        if not r or not getattr(r, "media", None):
            return await say(event, "❌ روی یک رسانه ریپلای کن.")
        path = None
        try:
            path = await client.download_media(r.media)
            name = Path(path).name
            await client.send_file(event.chat_id, path, caption=f"📎 {name}", force_document=True)
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}")
        finally:
            if path:
                try:
                    Path(path).unlink(missing_ok=True)
                except Exception:
                    pass

    @cmd("ویدئو نوت به ویدئو")
    async def _video_note_to_video(event):
        r = await event.get_reply_message()
        if not r or not getattr(r, "video_note", None):
            return await say(event, "❌ روی یک ویدئو نوت ریپلای کن.")
        path = None
        try:
            path = await client.download_media(r.video_note)
            await client.send_file(event.chat_id, path, video=True, supports_streaming=True)
        except Exception as e:
            await say(event, f"❌ {type(e).__name__}")
        finally:
            if path:
                try:
                    Path(path).unlink(missing_ok=True)
                except Exception:
                    pass

    # نام جایگزین برای «تیره نویس»
    try:
        key = m.norm("تیره نویس").lower()
        old = m.norm("خط\u200dخورده").lower()
        if old in m.COMMANDS:
            m.COMMANDS[key] = m.COMMANDS[old]
    except Exception:
        log.debug("alias تیره نویس failed", exc_info=True)

    # ───────────────────────── اسپم (مشابه Onyx) ─────────────────────────
    # .اسپم [تعداد] [متن]   — روی پیام ریپلای کن یا در همان چت
    # اگر متن ندهی از فحش‌های fosh.txt / insults استفاده می‌شود
    # .توقف اسپم
    _spam_running = {}  # chat_id -> True

    @cmd("اسپم", args=True)
    async def _spam(event, arg):
        a = (arg or "").strip()
        count = 10
        text = ""
        parts = a.split(None, 1)
        if parts and parts[0].isdigit():
            count = max(1, min(int(parts[0]), 50))
            text = parts[1].strip() if len(parts) > 1 else ""
        elif a:
            text = a

        r = await event.get_reply_message()
        # هدف: اگر ریپلای به کاربر → پیوی/چت او؛ وگرنه همین چت
        chat_id = event.chat_id
        if r and r.sender_id and not r.out:
            chat_id = r.sender_id

        use_fosh = not text
        curses = list(getattr(m, "CURSES", []) or []) + list(store.get("insults") or [])
        if use_fosh and not curses:
            return await say(event, "❌ متنی ندادی و fosh.txt / لیست فحش خالی است.")

        if chat_id in _spam_running and _spam_running[chat_id]:
            return await say(event, "⚠️ اسپم قبلی هنوز در حال اجراست. با `.توقف اسپم` متوقف کن.")

        _spam_running[chat_id] = True
        start_note = f"🚀 اسپم شروع شد: {count} پیام" + (" (از فحشها)" if use_fosh else "")
        await say(event, start_note)
        # نتیجه و وضعیت اسپم همیشه در Saved Messages (سیو مسج) نگه داشته میشود
        try:
            await m.notify(start_note + f"\nمقصد: {chat_id}")
        except Exception:
            pass

        sent = failed = 0
        try:
            for i in range(count):
                if not _spam_running.get(chat_id):
                    break
                body = random.choice(curses) if use_fosh else text
                try:
                    await client.send_message(chat_id, body[:4000])
                    sent += 1
                    await asyncio.sleep(0.12 if count > 20 else 0.08)
                except Exception as e:
                    failed += 1
                    log.warning("spam send failed: %s", e)
                    if "FloodWait" in type(e).__name__ or "FLOOD" in str(e).upper():
                        wait = getattr(e, "seconds", 15) or 15
                        await asyncio.sleep(wait)
                    else:
                        await asyncio.sleep(0.3)
        finally:
            _spam_running.pop(chat_id, None)

        end_note = (f"✅ اسپم تمام شد. ارسال: {sent} | خطا: {failed}\n"
                    f"مقصد: {chat_id} | متن: {(text or 'فحشها')[:120]}")
        await say(event, end_note)
        try:
            await m.notify(end_note)
        except Exception:
            pass

    @cmd("توقف اسپم")
    async def _stop_spam(event):
        stopped = 0
        for k in list(_spam_running.keys()):
            if _spam_running.get(k):
                _spam_running[k] = False
                stopped += 1
        stop_note = "🛑 اسپم متوقف شد." if stopped else "❌ اسپمی در حال اجرا نیست."
        await say(event, stop_note)
        try:
            await m.notify(stop_note)
        except Exception:
            pass

    # ───────────────────────── ثبت ─────────────────────────
    client.add_event_handler(on_echo, events.NewMessage(incoming=True))
    asyncio.create_task(sticker_loop())

    m.HELP["تکمیلی"] = """🧩 قابلیتهای تکمیلی (لیست SELF)
.استیکر تنظیم (ریپلای) / .استیکر لیست / .استیکر پاک / .استیکر زمان 30
.استیکر چت / .استیکر خودکار روشن|خاموش
.اکو — اکو پیامها در این چت
.پیوی اطلاعات / .پیوی پاکسازی
.گروه اطلاعات / .گروه نام متن / .گروه پاکسازی عکس|گیف|ویدیو|آهنگ|فایل|همه
.پاکسازی کاربر (ریپلای) / .ربات پاکسازی
.منشن ادمین / .منشن ممبر / .منشن ربات / .منشن با ایدی -100...
.مدیر سلف اضافه|حذف / .مدیران سلف / .مدیران سلف پاکسازی
.کلمه به کلمه متن / .سن YYYY-MM-DD / .آب هوا شهر
.فوروارد پیوی (ریپلای) / .تعداد تکرار متن
.لقب متن (ریپلای) / .لقب لیست / .تست سلف
.به فایل (ریپلای) / .ویدئو نوت به ویدئو (ریپلای) / .تیره نویس
.اسپم [تعداد] [متن] (ریپلای یا همین چت) — بدون متن از fosh.txt
.توقف اسپم"""
    log.info("extras_self ready")
