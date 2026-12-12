# -*- coding: utf-8 -*-
"""حذف خودکار پیام‌های خودت بر اساس زمان یا تعداد."""
from __future__ import annotations

import asyncio
import time
from telethon import events
from telethon.errors import FloodWaitError

from modules.utils import load_json_setting, save_json_setting, convert_persian_digits

COMMANDS = (".حذف‌خودکار", ".حذفخودکار", ".اتوحذف")
_cache: dict = {}
_attached = set()
_pending: dict = {}  # (uid, chat_id, msg_id) -> expire_ts

DEFAULTS = {
    "enabled": False,
    "after_seconds": 0,   # 0 = off for time mode
    "keep_last": 0,       # keep last N own messages per chat; 0 = off
}


def _path(uid: int) -> str:
    return f"autodelete_{uid}.json"


def get(uid: int) -> dict:
    uid = int(uid)
    if uid not in _cache:
        saved = load_json_setting(_path(uid), default={})
        if not isinstance(saved, dict):
            saved = {}
        out = dict(DEFAULTS)
        out["enabled"] = bool(saved.get("enabled", False))
        try:
            out["after_seconds"] = max(0, int(saved.get("after_seconds", 0)))
        except (TypeError, ValueError):
            out["after_seconds"] = 0
        try:
            out["keep_last"] = max(0, int(saved.get("keep_last", 0)))
        except (TypeError, ValueError):
            out["keep_last"] = 0
        _cache[uid] = out
    return _cache[uid]


def save(uid: int):
    save_json_setting(_path(uid), get(uid))


def is_autodelete_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMANDS:
        if t == p or t.startswith(p + " "):
            return True
    return False


def _parse_duration(text: str) -> int:
    """Parse 30s / 5m / 1h / plain seconds."""
    text = convert_persian_digits((text or "").strip().lower())
    if not text:
        return 0
    m = None
    import re
    m = re.fullmatch(r"(\d+)\s*([smhسثدق]?)", text)
    if not m:
        try:
            return max(0, int(text))
        except ValueError:
            return 0
    n = int(m.group(1))
    unit = m.group(2) or "s"
    if unit in ("m", "د"):
        return n * 60
    if unit in ("h", "س") and unit != "s":
        # careful: Persian ث = second, س could be hour abbreviation - use h only for hour
        if unit == "h":
            return n * 3600
        return n  # ث
    if unit in ("s", "ث", ""):
        return n
    return n


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split(None, 1)
    rest = parts[1].strip() if len(parts) > 1 else ""
    sub = rest.split(None, 1)[0] if rest else ""
    body = rest[len(sub):].strip() if sub else ""
    s = get(uid)

    if sub in ("", "وضعیت", "status"):
        st = "🟢" if s.get("enabled") else "🔴"
        await event.respond(
            f"⏱ **حذف خودکار پیام‌های خودت** {st}\n"
            f"• بعد از: `{s.get('after_seconds') or 0}` ثانیه\n"
            f"• نگه داشتن آخرین: `{s.get('keep_last') or 0}` پیام\n\n"
            "`.حذف‌خودکار روشن`\n"
            "`.حذف‌خودکار زمان 30s` یا `5m`\n"
            "`.حذف‌خودکار تعداد 20` — فقط ۲۰ پیام آخر در هر چت بماند\n"
            "`.حذف‌خودکار خاموش`"
        )
        return

    if sub in ("روشن", "on"):
        s["enabled"] = True
        if not s.get("after_seconds") and not s.get("keep_last"):
            s["after_seconds"] = 60
        save(uid)
        await event.respond("✅ حذف خودکار روشن شد.")
        return

    if sub in ("خاموش", "off"):
        s["enabled"] = False
        save(uid)
        await event.respond("🔴 حذف خودکار خاموش شد.")
        return

    if sub in ("زمان", "time", "بعد"):
        sec = _parse_duration(body)
        s["after_seconds"] = sec
        s["enabled"] = True
        save(uid)
        await event.respond(f"✅ پیام‌های خودت بعد از **{sec}** ثانیه پاک می‌شوند.")
        return

    if sub in ("تعداد", "count", "keep"):
        try:
            n = int(convert_persian_digits(body or "0"))
        except ValueError:
            await event.respond("⚠️ عدد بده. مثال: `.حذف‌خودکار تعداد 15`")
            return
        s["keep_last"] = max(0, n)
        s["enabled"] = True
        save(uid)
        await event.respond(f"✅ در هر چت فقط **{n}** پیام آخر خودت نگه داشته می‌شود.")
        return

    await event.respond("⚠️ `.حذف‌خودکار وضعیت`")


def attach(client, uid: int):
    key = id(client)
    if key in _attached:
        return
    _attached.add(key)
    # per-chat recent own message ids for keep_last
    chat_own: dict = {}

    async def _delete_later(chat_id, msg_id, delay):
        try:
            await asyncio.sleep(delay)
            await client.delete_messages(chat_id, [msg_id], revoke=True)
        except FloodWaitError as e:
            await asyncio.sleep(e.seconds + 1)
            try:
                await client.delete_messages(chat_id, [msg_id], revoke=True)
            except Exception:
                pass
        except Exception:
            pass

    @client.on(events.NewMessage(outgoing=True))
    async def _on_out(ev):
        try:
            s = get(uid)
            if not s.get("enabled"):
                return
            text = ev.raw_text or ""
            if text.startswith("."):
                return  # don't auto-delete commands
            chat_id = int(ev.chat_id)
            msg_id = int(ev.id)

            delay = int(s.get("after_seconds") or 0)
            if delay > 0:
                asyncio.create_task(_delete_later(chat_id, msg_id, delay))

            keep = int(s.get("keep_last") or 0)
            if keep > 0:
                lst = chat_own.setdefault(chat_id, [])
                lst.append(msg_id)
                while len(lst) > keep:
                    old = lst.pop(0)
                    try:
                        await client.delete_messages(chat_id, [old], revoke=True)
                    except Exception:
                        pass
        except Exception as e:
            print(f"[!] [AUTODELETE] ({uid}): {type(e).__name__}: {e}")
