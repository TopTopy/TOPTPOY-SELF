# -*- coding: utf-8 -*-
"""جوین خودکار لینک + صف جوین با فاصله زمانی."""
from __future__ import annotations

import asyncio
import re
from telethon import events, functions, types
from telethon.errors import FloodWaitError, UserAlreadyParticipantError, InviteHashExpiredError, InviteHashInvalidError

from modules.utils import load_json_setting, save_json_setting, convert_persian_digits

COMMANDS = (".جوین", ".صف‌جوین", ".صفجوین")
_cache: dict = {}
_tasks: dict = {}  # uid -> task

_INVITE_RE = re.compile(
    r"(?:https?://)?(?:t\.me|telegram\.me)/(?:joinchat/|\+)([A-Za-z0-9_-]+)|"
    r"(?:https?://)?t\.me/([A-Za-z0-9_]{4,})",
    re.I,
)

DEFAULTS = {
    "queue": [],       # list of invite hashes or @usernames
    "delay": 15,       # seconds between joins
    "auto_links": False,  # auto-detect invite links in incoming messages and enqueue
}


def _path(uid: int) -> str:
    return f"joinqueue_{uid}.json"


def get(uid: int) -> dict:
    uid = int(uid)
    if uid not in _cache:
        saved = load_json_setting(_path(uid), default={})
        if not isinstance(saved, dict):
            saved = {}
        out = dict(DEFAULTS)
        out["queue"] = list(saved.get("queue") or [])
        try:
            out["delay"] = max(5, min(int(saved.get("delay", 15)), 600))
        except (TypeError, ValueError):
            out["delay"] = 15
        out["auto_links"] = bool(saved.get("auto_links", False))
        out["running"] = False
        _cache[uid] = out
    return _cache[uid]


def save(uid: int):
    s = get(uid)
    save_json_setting(_path(uid), {
        "queue": s.get("queue") or [],
        "delay": s.get("delay", 15),
        "auto_links": bool(s.get("auto_links")),
    })


def is_join_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMANDS:
        if t == p or t.startswith(p + " "):
            return True
    return False


def _extract_targets(text: str) -> list:
    found = []
    for m in _INVITE_RE.finditer(text or ""):
        if m.group(1):
            found.append(("invite", m.group(1)))
        elif m.group(2):
            uname = m.group(2)
            if uname.lower() not in ("joinchat", "addstickers", "share", "proxy", "socks", "iv"):
                found.append(("username", uname))
    return found


async def _join_one(client, kind: str, value: str) -> str:
    try:
        if kind == "invite":
            try:
                await client(functions.messages.ImportChatInviteRequest(value))
                return f"✅ جوین شد (invite `{value[:8]}…`)"
            except UserAlreadyParticipantError:
                return f"ℹ️ قبلاً عضو بودی (`{value[:8]}…`)"
            except (InviteHashExpiredError, InviteHashInvalidError):
                return f"❌ لینک منقضی/نامعتبر (`{value[:8]}…`)"
        else:
            entity = await client.get_entity(value)
            await client(functions.channels.JoinChannelRequest(entity))
            return f"✅ جوین شد @{value}"
    except FloodWaitError as e:
        await asyncio.sleep(e.seconds + 1)
        return f"⏳ FloodWait {e.seconds}s برای `{value}`"
    except Exception as e:
        return f"❌ {value}: {type(e).__name__}: {str(e)[:80]}"


async def _run_queue(client, uid: int):
    s = get(uid)
    s["running"] = True
    results = []
    try:
        while True:
            s = get(uid)
            if not s.get("running"):
                break
            q = list(s.get("queue") or [])
            if not q:
                break
            item = q.pop(0)
            s["queue"] = q
            save(uid)
            if isinstance(item, dict):
                kind, value = item.get("kind", "invite"), item.get("value", "")
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                kind, value = item
            else:
                # plain string hash or username
                kind, value = ("username", str(item).lstrip("@"))
            res = await _join_one(client, kind, value)
            results.append(res)
            await asyncio.sleep(int(s.get("delay") or 15))
    finally:
        s = get(uid)
        s["running"] = False
        _tasks.pop(uid, None)
        try:
            body = "📣 **نتیجه صف جوین**\n" + "\n".join(results[:30])
            if len(results) > 30:
                body += f"\n… و {len(results)-30} مورد دیگر"
            await client.send_message("me", body or "صف خالی بود.")
        except Exception:
            pass


def stop(uid: int) -> bool:
    s = get(uid)
    was = bool(s.get("running"))
    s["running"] = False
    t = _tasks.pop(uid, None)
    if t and not t.done():
        t.cancel()
    return was


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split(None, 1)
    cmd = parts[0]
    rest = parts[1].strip() if len(parts) > 1 else ""
    sub = rest.split(None, 1)[0] if rest else ""
    body = rest[len(sub):].strip() if sub else ""
    s = get(uid)

    if sub in ("", "راهنما", "help"):
        await event.respond(
            "🔗 **جوین خودکار / صف**\n"
            "`.جوین https://t.me/+xxxx` — جوین فوری\n"
            "`.جوین صف لینک1 لینک2` — افزودن به صف\n"
            "`.جوین شروع` — اجرای صف\n"
            "`.جوین توقف` · `.جوین لیست` · `.جوین تاخیر 20`\n"
            "`.جوین اتولینک روشن|خاموش` — لینک‌های دریافتی خودکار صف شوند"
        )
        return

    if sub in ("تاخیر", "تأخیر", "delay"):
        try:
            sec = int(convert_persian_digits(body or "15"))
        except ValueError:
            await event.respond("⚠️ عدد بده.")
            return
        sec = max(5, min(sec, 600))
        s["delay"] = sec
        save(uid)
        await event.respond(f"✅ فاصله جوین: {sec} ثانیه")
        return

    if sub in ("اتولینک", "auto"):
        on = body not in ("خاموش", "off", "0")
        s["auto_links"] = on
        save(uid)
        await event.respond(f"🔗 اتولینک: {'روشن' if on else 'خاموش'}")
        return

    if sub == "لیست":
        q = s.get("queue") or []
        if not q:
            await event.respond("📭 صف جوین خالیه.")
        else:
            lines = []
            for i, item in enumerate(q[:40], 1):
                if isinstance(item, dict):
                    lines.append(f"{i}. {item.get('kind')} `{item.get('value')}`")
                else:
                    lines.append(f"{i}. `{item}`")
            await event.respond(f"🔗 **صف جوین ({len(q)}):**\n" + "\n".join(lines))
        return

    if sub in ("توقف", "stop"):
        was = stop(uid)
        await event.respond("🛑 صف جوین متوقف شد." if was else "ℹ️ در حال اجرا نبود.")
        return

    if sub in ("شروع", "start"):
        if s.get("running"):
            await event.respond("⚠️ صف در حال اجراست.")
            return
        if not s.get("queue"):
            await event.respond("⚠️ صف خالیه.")
            return
        await event.respond(f"🚀 شروع صف ({len(s['queue'])} مورد، هر {s.get('delay', 15)}ث)...")
        _tasks[uid] = asyncio.create_task(_run_queue(client, uid))
        return

    if sub == "صف":
        targets = _extract_targets(body)
        if not targets and event.is_reply:
            r = await event.get_reply_message()
            targets = _extract_targets(r.raw_text if r else "")
        if not targets:
            await event.respond("⚠️ لینک t.me پیدا نشد.")
            return
        q = list(s.get("queue") or [])
        for kind, val in targets:
            q.append({"kind": kind, "value": val})
        s["queue"] = q
        save(uid)
        await event.respond(f"✅ {len(targets)} مورد به صف اضافه شد. (مجموع {len(q)})\n`.جوین شروع`")
        return

    # default: immediate join from links in text or reply
    blob = rest
    if not blob and event.is_reply:
        r = await event.get_reply_message()
        blob = (r.raw_text if r else "") or ""
    targets = _extract_targets(blob)
    if not targets:
        await event.respond("⚠️ لینک معتبر بده. `.جوین راهنما`")
        return
    results = []
    for kind, val in targets:
        results.append(await _join_one(client, kind, val))
        await asyncio.sleep(2)
    await event.respond("\n".join(results))


def attach(client, uid: int):
    @client.on(events.NewMessage(incoming=True))
    async def _auto_enqueue(ev):
        try:
            s = get(uid)
            if not s.get("auto_links"):
                return
            text = ev.raw_text or ""
            targets = _extract_targets(text)
            if not targets:
                return
            q = list(s.get("queue") or [])
            existing = {(x.get("kind"), x.get("value")) for x in q if isinstance(x, dict)}
            added = 0
            for kind, val in targets:
                if (kind, val) not in existing:
                    q.append({"kind": kind, "value": val})
                    added += 1
            if added:
                s["queue"] = q
                save(uid)
                try:
                    await client.send_message("me", f"🔗 {added} لینک به صف جوین اضافه شد. (مجموع {len(q)})")
                except Exception:
                    pass
        except Exception as e:
            print(f"[!] [JOIN] auto ({uid}): {type(e).__name__}: {e}")
