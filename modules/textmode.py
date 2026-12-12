# -*- coding: utf-8 -*-
"""حالت متن خروجی: بولد، ایتالیک، اسپویلر، مونو و ..."""
from __future__ import annotations

import re
from telethon import events

from modules.utils import load_json_setting, save_json_setting

# name -> (prefix, suffix) using Telegram markdown-like entities via parse_mode
# We apply by editing the outgoing message with HTML tags for reliability.
STYLES = {
    "بولد": ("<b>", "</b>"),
    "bold": ("<b>", "</b>"),
    "ایتالیک": ("<i>", "</i>"),
    "italic": ("<i>", "</i>"),
    "زیرخط": ("<u>", "</u>"),
    "underline": ("<u>", "</u>"),
    "خط‌خورده": ("<s>", "</s>"),
    "strike": ("<s>", "</s>"),
    "اسپویلر": ("<spoiler>", "</spoiler>"),
    "spoiler": ("<spoiler>", "</spoiler>"),
    "مونو": ("<code>", "</code>"),
    "mono": ("<code>", "</code>"),
    "کد": ("<pre>", "</pre>"),
    "code": ("<pre>", "</pre>"),
    "بلوک": ("<pre>", "</pre>"),
}

STYLE_ALIASES = {
    "ب": "بولد", "ی": "ایتالیک", "ز": "زیرخط", "خ": "خط‌خورده",
    "ا": "اسپویلر", "م": "مونو", "ک": "کد",
}

COMMANDS = (".حالت", ".حالت‌متن", ".حالت متن", ".بولد", ".ایتالیک", ".اسپویلر",
            ".مونو", ".زیرخط", ".خطخورده", ".خط‌خورده", ".کد")

_cache: dict = {}
_attached = set()


def _path(uid: int) -> str:
    return f"textmode_{uid}.json"


def get(uid: int) -> dict:
    uid = int(uid)
    if uid not in _cache:
        saved = load_json_setting(_path(uid), default={})
        if not isinstance(saved, dict):
            saved = {}
        _cache[uid] = {
            "mode": saved.get("mode"),  # None or style key
            "enabled": bool(saved.get("enabled", False)),
        }
    return _cache[uid]


def save(uid: int):
    save_json_setting(_path(uid), get(uid))


def set_mode(uid: int, style: str | None, enabled: bool = True):
    s = get(uid)
    s["mode"] = style
    s["enabled"] = bool(enabled and style)
    save(uid)


def _wrap(text: str, style_key: str) -> str:
    pair = STYLES.get(style_key)
    if not pair or not text:
        return text
    # escape minimal HTML
    escaped = (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
    )
    return f"{pair[0]}{escaped}{pair[1]}"


def is_textmode_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMANDS:
        if t == p or t.startswith(p + " "):
            return True
    # one-shot short forms: .بولد hello
    first = t.split(None, 1)[0] if t else ""
    return first in (".بولد", ".ایتالیک", ".اسپویلر", ".مونو", ".زیرخط", ".خطخورده", ".خط‌خورده", ".کد")


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split(None, 1)
    cmd = parts[0]
    rest = parts[1].strip() if len(parts) > 1 else ""

    # .حالت [بولد|ایتالیک|...|خاموش|وضعیت]
    if cmd in (".حالت", ".حالت‌متن") or t.startswith(".حالت متن"):
        if t.startswith(".حالت متن"):
            rest = t[len(".حالت متن"):].strip()
            sub = rest.split(None, 1)[0] if rest else ""
            body = rest[len(sub):].strip() if sub else ""
        else:
            sub = rest.split(None, 1)[0] if rest else ""
            body = rest[len(sub):].strip() if sub else ""

        if sub in ("خاموش", "off", "stop", "غیرفعال"):
            set_mode(uid, None, False)
            await event.respond("🔴 حالت متن خاموش شد.")
            return
        if sub in ("وضعیت", "status", ""):
            s = get(uid)
            if s["enabled"] and s["mode"]:
                await event.respond(f"🟢 حالت متن: **{s['mode']}**")
            else:
                await event.respond("🔴 حالت متن خاموش است.\nمثال: `.حالت بولد` یا `.حالت ایتالیک`")
            return
        key = STYLE_ALIASES.get(sub, sub)
        if key not in STYLES:
            names = " · ".join(sorted({k for k in STYLES if k.isascii() is False or k in ("bold", "italic", "spoiler", "mono", "code", "underline", "strike")}))
            # simpler list in Persian
            await event.respond(
                "✍️ حالت‌های مجاز:\n"
                "`بولد` · `ایتالیک` · `زیرخط` · `خط‌خورده` · `اسپویلر` · `مونو` · `کد`\n"
                "خاموش: `.حالت خاموش`"
            )
            return
        set_mode(uid, key, True)
        await event.respond(f"✅ حالت متن روشن شد: **{key}**\nهمه پیام‌های خروجی با این استایل فرمت می‌شن.\nخاموش: `.حالت خاموش`")
        return

    # one-shot: .بولد متن  OR reply .بولد
    oneshot_map = {
        ".بولد": "بولد", ".ایتالیک": "ایتالیک", ".اسپویلر": "اسپویلر",
        ".مونو": "مونو", ".زیرخط": "زیرخط", ".خطخورده": "خط‌خورده",
        ".خط‌خورده": "خط‌خورده", ".کد": "کد",
    }
    if cmd in oneshot_map:
        style = oneshot_map[cmd]
        content = rest
        if not content and event.is_reply:
            r = await event.get_reply_message()
            content = (r.raw_text if r else "") or ""
        if not content:
            await event.respond(f"⚠️ متن بده یا ریپلای کن. مثال: `{cmd} سلام`")
            return
        formatted = _wrap(content, style)
        try:
            await event.delete()
        except Exception:
            pass
        await client.send_message(event.chat_id, formatted, parse_mode="html")
        return


def attach(client, uid: int):
    """Apply persistent text mode on outgoing plain messages."""
    key = id(client)
    if key in _attached:
        return
    _attached.add(key)

    @client.on(events.NewMessage(outgoing=True))
    async def _out(ev):
        try:
            s = get(uid)
            if not s.get("enabled") or not s.get("mode"):
                return
            text = ev.raw_text or ""
            if not text or text.startswith(".") or text.startswith("/"):
                return
            # skip if already has entities that look intentional
            if ev.message.entities:
                return
            formatted = _wrap(text, s["mode"])
            try:
                await ev.edit(formatted, parse_mode="html")
            except Exception:
                pass
        except Exception as e:
            print(f"[!] [TEXTMODE] ({uid}): {type(e).__name__}: {e}")
