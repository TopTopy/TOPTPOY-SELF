# -*- coding: utf-8 -*-
"""نگهبان چت + قفل‌های گروهی (مدیا، لینک، فوروارد، ربات، یوزرنیم)."""
from __future__ import annotations

import re
import time
from collections import OrderedDict
from telethon import events, types

from modules.utils import load_json_setting, save_json_setting

COMMANDS = (".نگهبان", ".قفل")
_cache: dict = {}
_attached = set()
MAX_LOG = 2000

DEFAULTS = {
    "guard_chats": [],          # chat ids to log
    "locks": {},                # {chat_id_str: {"media":1,"link":1,"forward":1,"bot":1,"username":1,"edit":1}}
}

LOCK_KEYS = {
    "مدیا": "media", "media": "media",
    "لینک": "link", "link": "link",
    "فوروارد": "forward", "forward": "forward",
    "ربات": "bot", "bot": "bot",
    "یوزرنیم": "username", "username": "username",
    "ویرایش": "edit", "edit": "edit",
}

_LINK_RE = re.compile(r"(https?://|t\.me/|telegram\.me/|www\.)", re.I)
_USER_RE = re.compile(r"(?<!\w)@[\w\d_]{3,}", re.I)


def _path(uid: int) -> str:
    return f"guard_{uid}.json"


def get(uid: int) -> dict:
    uid = int(uid)
    if uid not in _cache:
        saved = load_json_setting(_path(uid), default={})
        if not isinstance(saved, dict):
            saved = {}
        out = {
            "guard_chats": list(saved.get("guard_chats") or []),
            "locks": dict(saved.get("locks") or {}),
        }
        _cache[uid] = out
    return _cache[uid]


def save(uid: int):
    save_json_setting(_path(uid), get(uid))


def is_guard_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    return t == ".نگهبان" or t.startswith(".نگهبان ") or t == ".قفل" or t.startswith(".قفل ")


def _ids(vals):
    out = []
    for x in vals or []:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            pass
    return out


def _locks_for(uid: int, chat_id: int) -> dict:
    return dict(get(uid).get("locks", {}).get(str(chat_id), {}) or {})


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split()
    cmd = parts[0]
    sub = parts[1] if len(parts) > 1 else ""
    s = get(uid)

    if cmd == ".نگهبان":
        if sub in ("افزودن", "on", "روشن"):
            cid = int(event.chat_id)
            ids = _ids(s["guard_chats"])
            if cid not in ids:
                ids.append(cid)
                s["guard_chats"] = ids
                save(uid)
            await event.respond(f"🛡 نگهبان برای این چت روشن شد. (`{cid}`)\nلاگ پیام‌ها به Saved می‌رود.")
            return
        if sub in ("حذف", "off", "خاموش"):
            cid = int(event.chat_id)
            ids = _ids(s["guard_chats"])
            if cid in ids:
                ids.remove(cid)
                s["guard_chats"] = ids
                save(uid)
            await event.respond(f"🛡 نگهبان این چت خاموش شد.")
            return
        if sub == "لیست":
            ids = _ids(s["guard_chats"])
            if not ids:
                await event.respond("📭 هیچ چتی تحت نگهبان نیست.")
            else:
                await event.respond("🛡 **چت‌های نگهبان:**\n" + "\n".join(f"• `{i}`" for i in ids))
            return
        await event.respond(
            "🛡 **نگهبان چت**\n"
            "`.نگهبان افزودن` — لاگ پیام‌های این چت به Saved\n"
            "`.نگهبان حذف` — خاموش برای این چت\n"
            "`.نگهبان لیست`"
        )
        return

    if cmd == ".قفل":
        cid = int(event.chat_id)
        locks = _locks_for(uid, cid)
        if sub in ("", "وضعیت", "status", "لیست"):
            if not locks:
                await event.respond("🔓 هیچ قفلی برای این چت فعال نیست.\nمثال: `.قفل مدیا روشن`")
            else:
                lines = [f"• {k}: {'🟢' if v else '🔴'}" for k, v in locks.items()]
                await event.respond("🔒 **قفل‌های این چت:**\n" + "\n".join(lines))
            return
        if sub == "خاموش" or sub == "پاک":
            s.setdefault("locks", {}).pop(str(cid), None)
            save(uid)
            await event.respond("🔓 همه قفل‌های این چت خاموش شد.")
            return
        key = LOCK_KEYS.get(sub)
        if not key:
            await event.respond(
                "🔒 قفل‌ها: `مدیا` · `لینک` · `فوروارد` · `ربات` · `یوزرنیم` · `ویرایش`\n"
                "مثال: `.قفل مدیا روشن` / `.قفل لینک خاموش` / `.قفل وضعیت`"
            )
            return
        state = parts[2] if len(parts) > 2 else "روشن"
        on = state not in ("خاموش", "off", "0")
        chat_locks = dict(s.get("locks", {}).get(str(cid), {}) or {})
        chat_locks[key] = on
        s.setdefault("locks", {})[str(cid)] = chat_locks
        save(uid)
        await event.respond(f"{'🔒' if on else '🔓'} قفل **{sub}**: {'روشن' if on else 'خاموش'}")
        return


def attach(client, uid: int):
    key = id(client)
    if key in _attached:
        return
    _attached.add(key)
    recent = OrderedDict()

    @client.on(events.NewMessage(incoming=True))
    async def _guard_log(ev):
        try:
            s = get(uid)
            ids = _ids(s.get("guard_chats"))
            if not ids or int(ev.chat_id) not in ids:
                return
            if ev.out:
                return
            sender = await ev.get_sender()
            name = "?"
            if sender:
                name = " ".join(filter(None, [getattr(sender, "first_name", None), getattr(sender, "last_name", None)])) or str(getattr(sender, "id", "?"))
            body = ev.raw_text or ""
            kind = "متن"
            if ev.message.media:
                kind = type(ev.message.media).__name__
            header = f"🛡 [{ev.chat_id}] {name}\n📎 {kind}"
            msg = header + (("\n\n" + body) if body else "")
            try:
                await client.send_message("me", msg[:4000])
            except Exception:
                pass
        except Exception as e:
            print(f"[!] [GUARD] log ({uid}): {type(e).__name__}: {e}")

    @client.on(events.NewMessage(incoming=True))
    async def _lock_enforce(ev):
        try:
            if ev.is_private:
                return
            locks = _locks_for(uid, int(ev.chat_id))
            if not locks:
                return
            # only act if we can delete (admin rights not guaranteed — best effort)
            msg = ev.message
            text = msg.raw_text or ""
            sender = await ev.get_sender()
            if sender and (getattr(sender, "is_self", False) or getattr(sender, "self", False)):
                return

            reason = None
            if locks.get("bot") and sender and getattr(sender, "bot", False):
                reason = "ربات"
            elif locks.get("forward") and (msg.fwd_from or getattr(msg, "forward", None)):
                reason = "فوروارد"
            elif locks.get("media") and msg.media and not isinstance(msg.media, types.MessageMediaWebPage):
                reason = "مدیا"
            elif locks.get("link") and _LINK_RE.search(text):
                reason = "لینک"
            elif locks.get("username") and _USER_RE.search(text):
                reason = "یوزرنیم"

            if reason:
                try:
                    await msg.delete()
                except Exception:
                    pass
        except Exception as e:
            print(f"[!] [GUARD] lock ({uid}): {type(e).__name__}: {e}")

    @client.on(events.MessageEdited(incoming=True))
    async def _lock_edit(ev):
        try:
            if ev.is_private:
                return
            locks = _locks_for(uid, int(ev.chat_id))
            if not locks.get("edit"):
                return
            try:
                await ev.message.delete()
            except Exception:
                pass
        except Exception as e:
            print(f"[!] [GUARD] edit-lock ({uid}): {type(e).__name__}: {e}")
