# -*- coding: utf-8 -*-
"""شنود کلمه + ذخیره خودکار مدیا پیوی + سین خودکار + رصد کاربر."""
from __future__ import annotations

import asyncio
import time
from telethon import events, functions, types
from telethon.errors import FloodWaitError

from modules.utils import load_json_setting, save_json_setting

COMMANDS = (".شنود", ".ذخیره‌مدیا", ".ذخیرهمدیا", ".سین", ".رصد")
_cache: dict = {}
_attached = set()
_watch_tasks: dict = {}  # (uid, target_id) -> task

DEFAULTS = {
    "listen_words": [],
    "listen_enabled": False,
    "save_media_pm": False,
    "auto_read": {
        "private": False,
        "group": False,
        "channel": False,
        "bot": False,
    },
    "watch_users": [],  # user ids to monitor
}


def _path(uid: int) -> str:
    return f"watch_{uid}.json"


def get(uid: int) -> dict:
    uid = int(uid)
    if uid not in _cache:
        saved = load_json_setting(_path(uid), default={})
        if not isinstance(saved, dict):
            saved = {}
        out = {
            "listen_words": list(saved.get("listen_words") or []),
            "listen_enabled": bool(saved.get("listen_enabled", False)),
            "save_media_pm": bool(saved.get("save_media_pm", False)),
            "auto_read": dict(DEFAULTS["auto_read"]),
            "watch_users": list(saved.get("watch_users") or []),
        }
        ar = saved.get("auto_read") or {}
        if isinstance(ar, dict):
            out["auto_read"].update({k: bool(v) for k, v in ar.items() if k in out["auto_read"]})
        _cache[uid] = out
    return _cache[uid]


def save(uid: int):
    save_json_setting(_path(uid), get(uid))


def is_watch_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMANDS:
        if t == p or t.startswith(p + " "):
            return True
    return False


def _ids(vals):
    out = []
    for x in vals or []:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            pass
    return out


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split(None, 2)
    cmd = parts[0]
    sub = parts[1] if len(parts) > 1 else ""
    body = parts[2] if len(parts) > 2 else ""
    s = get(uid)

    # ── شنونده کلمه ──
    if cmd == ".شنود":
        if sub in ("روشن", "on"):
            s["listen_enabled"] = True
            save(uid)
            await event.respond("👂 شنونده کلمه روشن شد.")
            return
        if sub in ("خاموش", "off"):
            s["listen_enabled"] = False
            save(uid)
            await event.respond("👂 شنونده خاموش شد.")
            return
        if sub == "افزودن" and body:
            words = list(s.get("listen_words") or [])
            if body not in words:
                words.append(body)
                s["listen_words"] = words
                save(uid)
            await event.respond(f"✅ کلمه «{body}» اضافه شد. ({len(words)} کلمه)")
            return
        if sub == "حذف" and body:
            words = list(s.get("listen_words") or [])
            if body in words:
                words.remove(body)
                s["listen_words"] = words
                save(uid)
                await event.respond(f"✅ «{body}» حذف شد.")
            else:
                await event.respond("⚠️ این کلمه نیست.")
            return
        if sub == "لیست":
            words = s.get("listen_words") or []
            st = "🟢" if s.get("listen_enabled") else "🔴"
            if not words:
                await event.respond(f"📭 لیست خالی — وضعیت: {st}")
            else:
                await event.respond(f"👂 شنونده {st}\n" + "\n".join(f"• `{w}`" for w in words))
            return
        await event.respond(
            "👂 **شنونده کلمه**\n"
            "`.شنود افزودن کلمه` · `.شنود حذف کلمه` · `.شنود لیست`\n"
            "`.شنود روشن` / `.شنود خاموش`\n"
            "پیام‌های حاوی این کلمات به Saved لاگ می‌شوند."
        )
        return

    # ── ذخیره خودکار مدیا پیوی ──
    if cmd in (".ذخیره‌مدیا", ".ذخیرهمدیا"):
        if sub in ("روشن", "on", ""):
            if sub == "":
                st = "🟢 روشن" if s.get("save_media_pm") else "🔴 خاموش"
                await event.respond(f"💾 ذخیره مدیا پیوی: {st}\n`.ذخیره‌مدیا روشن|خاموش`")
                return
            s["save_media_pm"] = True
            save(uid)
            await event.respond("💾 ذخیره خودکار مدیا پیوی روشن شد → Saved Messages")
            return
        if sub in ("خاموش", "off"):
            s["save_media_pm"] = False
            save(uid)
            await event.respond("💾 ذخیره مدیا پیوی خاموش شد.")
            return
        await event.respond("💾 `.ذخیره‌مدیا روشن|خاموش`")
        return

    # ── سین خودکار ──
    if cmd == ".سین":
        ar = s.setdefault("auto_read", dict(DEFAULTS["auto_read"]))
        map_k = {
            "پیوی": "private", "private": "private", "pv": "private",
            "گروه": "group", "group": "group",
            "کانال": "channel", "channel": "channel",
            "ربات": "bot", "bot": "bot",
        }
        if sub in ("وضعیت", "status", "لیست", ""):
            lines = [f"• {k}: {'🟢' if ar.get(v) else '🔴'}" for k, v in
                     [("پیوی", "private"), ("گروه", "group"), ("کانال", "channel"), ("ربات", "bot")]]
            await event.respond("👁 **سین خودکار**\n" + "\n".join(lines) + "\n\n`.سین پیوی روشن`")
            return
        key = map_k.get(sub)
        if not key:
            await event.respond("⚠️ `.سین پیوی|گروه|کانال|ربات روشن|خاموش`")
            return
        state = body or "روشن"
        on = state not in ("خاموش", "off", "0")
        ar[key] = on
        save(uid)
        await event.respond(f"👁 سین **{sub}**: {'روشن' if on else 'خاموش'}")
        return

    # ── رصد کاربر ──
    if cmd == ".رصد":
        if sub in ("افزودن", "add"):
            tid = None
            if event.is_reply:
                r = await event.get_reply_message()
                if r and r.sender_id:
                    tid = int(r.sender_id)
            if tid is None and body:
                raw = body.lstrip("@")
                try:
                    tid = int(raw)
                except ValueError:
                    try:
                        ent = await client.get_entity(raw)
                        tid = int(ent.id)
                    except Exception:
                        tid = None
            if tid is None:
                await event.respond("⚠️ ریپلای کن یا آیدی/یوزرنیم بده.")
                return
            ids = _ids(s.get("watch_users"))
            if tid not in ids:
                ids.append(tid)
                s["watch_users"] = ids
                save(uid)
            _start_watch(client, uid, tid)
            await event.respond(f"📡 رصد شروع شد برای `{tid}`")
            return
        if sub in ("حذف", "del", "stop"):
            tid = None
            if event.is_reply:
                r = await event.get_reply_message()
                if r and r.sender_id:
                    tid = int(r.sender_id)
            if tid is None and body:
                try:
                    tid = int(body.lstrip("@"))
                except ValueError:
                    tid = None
            if tid is None:
                await event.respond("⚠️ آیدی بده یا ریپلای کن.")
                return
            ids = _ids(s.get("watch_users"))
            if tid in ids:
                ids.remove(tid)
                s["watch_users"] = ids
                save(uid)
            _stop_watch(uid, tid)
            await event.respond(f"📡 رصد `{tid}` متوقف شد.")
            return
        if sub == "لیست":
            ids = _ids(s.get("watch_users"))
            if not ids:
                await event.respond("📭 کسی رصد نمی‌شود.")
            else:
                await event.respond("📡 **در حال رصد:**\n" + "\n".join(f"• `{i}`" for i in ids))
            return
        await event.respond(
            "📡 **رصد کاربر**\n"
            "`.رصد افزودن` (ریپلای/آیدی) — وضعیت آنلاین/آفلاین/تایپ\n"
            "`.رصد حذف` · `.رصد لیست`\n"
            "رویدادها به Saved Messages فرستاده می‌شوند."
        )
        return


def _stop_watch(uid: int, target: int):
    key = (uid, int(target))
    t = _watch_tasks.pop(key, None)
    if t and not t.done():
        t.cancel()


def _start_watch(client, uid: int, target: int):
    key = (uid, int(target))
    old = _watch_tasks.get(key)
    if old and not old.done():
        return

    async def _loop():
        last_status = None
        last_online = None
        try:
            while True:
                s = get(uid)
                if int(target) not in _ids(s.get("watch_users")):
                    break
                try:
                    ent = await client.get_entity(target)
                    status = getattr(ent, "status", None)
                    label = type(status).__name__ if status else "Unknown"
                    online = isinstance(status, types.UserStatusOnline)
                    was_online = last_online
                    if last_status != label:
                        detail = label
                        if isinstance(status, types.UserStatusOffline) and getattr(status, "was_online", None):
                            detail += f" (آخرین: {status.was_online})"
                        try:
                            name = " ".join(filter(None, [getattr(ent, "first_name", None), getattr(ent, "last_name", None)])) or str(target)
                            await client.send_message("me", f"📡 **رصد** [{name}](`{target}`)\nوضعیت: `{detail}`")
                        except Exception:
                            pass
                        last_status = label
                    last_online = online
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 1)
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    print(f"[!] [WATCH] poll ({uid}/{target}): {type(e).__name__}: {e}")
                await asyncio.sleep(25)
        except asyncio.CancelledError:
            pass
        finally:
            _watch_tasks.pop(key, None)

    _watch_tasks[key] = asyncio.create_task(_loop())


def resume_watch(client, uid: int):
    for tid in _ids(get(uid).get("watch_users")):
        try:
            _start_watch(client, uid, tid)
        except Exception:
            pass


def attach(client, uid: int):
    key = id(client)
    if key in _attached:
        return
    _attached.add(key)
    resume_watch(client, uid)

    @client.on(events.NewMessage(incoming=True))
    async def _on_msg(ev):
        try:
            s = get(uid)
            msg = ev.message
            text = msg.raw_text or ""
            sender = await ev.get_sender()

            # auto-read
            ar = s.get("auto_read") or {}
            do_read = False
            if ev.is_private and ar.get("private"):
                if sender and getattr(sender, "bot", False):
                    do_read = bool(ar.get("bot"))
                else:
                    do_read = True
            elif ev.is_group and ar.get("group"):
                do_read = True
            elif ev.is_channel and not ev.is_group and ar.get("channel"):
                do_read = True
            if do_read:
                try:
                    await client.send_read_acknowledge(ev.chat_id, max_id=msg.id)
                except Exception:
                    pass

            # save media from PM
            if s.get("save_media_pm") and ev.is_private and msg.media:
                if sender and not getattr(sender, "bot", False) and not getattr(sender, "is_self", False):
                    try:
                        name = " ".join(filter(None, [
                            getattr(sender, "first_name", None),
                            getattr(sender, "last_name", None),
                        ])) or str(getattr(sender, "id", "?"))
                        await client.forward_messages("me", msg)
                    except Exception:
                        try:
                            path = await client.download_media(msg, file="data/saved_media/")
                            if path:
                                await client.send_file("me", path, caption=f"💾 مدیا از {name}")
                        except Exception:
                            pass

            # word listener
            if s.get("listen_enabled") and text and s.get("listen_words"):
                low = text.lower()
                for w in s["listen_words"]:
                    if w and w.lower() in low:
                        try:
                            name = "?"
                            if sender:
                                name = " ".join(filter(None, [
                                    getattr(sender, "first_name", None),
                                    getattr(sender, "last_name", None),
                                ])) or str(getattr(sender, "id", "?"))
                            await client.send_message(
                                "me",
                                f"👂 **شنود** «{w}»\nاز: {name} | چت: `{ev.chat_id}`\n\n{text[:1500]}"
                            )
                        except Exception:
                            pass
                        break
        except Exception as e:
            print(f"[!] [WATCH] msg ({uid}): {type(e).__name__}: {e}")

    # typing detection for watched users via UserUpdate
    @client.on(events.UserUpdate)
    async def _user_update(ev):
        try:
            s = get(uid)
            targets = set(_ids(s.get("watch_users")))
            if not targets:
                return
            user_id = getattr(ev, "user_id", None) or getattr(ev, "user_id", None)
            if user_id is None and getattr(ev, "users", None):
                return
            # Telethon UserUpdate exposes status / typing differently across versions
            uid_ev = getattr(ev, "user_id", None)
            if uid_ev is None:
                return
            if int(uid_ev) not in targets:
                return
            typing = getattr(ev, "typing", None)
            if typing:
                try:
                    await client.send_message("me", f"⌨️ کاربر `{uid_ev}` در حال تایپ...")
                except Exception:
                    pass
            status = getattr(ev, "status", None)
            if status is not None:
                try:
                    await client.send_message("me", f"📡 کاربر `{uid_ev}` → `{type(status).__name__}`")
                except Exception:
                    pass
        except Exception as e:
            print(f"[!] [WATCH] update ({uid}): {type(e).__name__}: {e}")
