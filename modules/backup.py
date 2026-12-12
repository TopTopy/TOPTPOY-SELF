# -*- coding: utf-8 -*-
"""بکاپ چت به HTML."""
from __future__ import annotations

import html
import os
import tempfile
from datetime import datetime

from modules.utils import convert_persian_digits

COMMANDS = (".بکاپ", ".backup")


def is_backup_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMANDS:
        if t == p or t.startswith(p + " "):
            return True
    return False


def _esc(s: str) -> str:
    return html.escape(s or "", quote=True)


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split()
    sub = parts[1] if len(parts) > 1 else ""
    limit = 500
    if len(parts) > 1 and parts[-1].isdigit():
        limit = max(10, min(int(convert_persian_digits(parts[-1])), 5000))
        if sub.isdigit():
            sub = ""

    if sub in ("راهنما", "help"):
        await event.respond(
            "💾 **بکاپ چت**\n"
            "`.بکاپ` — بکاپ همین چت (۵۰۰ پیام آخر)\n"
            "`.بکاپ 1000` — تعداد پیام\n"
            "فایل HTML به Saved Messages فرستاده می‌شود."
        )
        return

    status = await event.respond(f"💾 در حال بکاپ (تا {limit} پیام)...")
    chat_id = event.chat_id
    try:
        entity = await client.get_entity(chat_id)
        title = (
            getattr(entity, "title", None)
            or " ".join(filter(None, [getattr(entity, "first_name", None), getattr(entity, "last_name", None)]))
            or str(chat_id)
        )
    except Exception:
        title = str(chat_id)

    rows = []
    count = 0
    try:
        async for msg in client.iter_messages(chat_id, limit=limit):
            count += 1
            sender_name = ""
            try:
                sender = await msg.get_sender()
                if sender:
                    sender_name = (
                        getattr(sender, "title", None)
                        or " ".join(filter(None, [getattr(sender, "first_name", None), getattr(sender, "last_name", None)]))
                        or str(getattr(sender, "id", ""))
                    )
            except Exception:
                sender_name = str(msg.sender_id or "")
            date = ""
            if msg.date:
                date = msg.date.strftime("%Y-%m-%d %H:%M:%S")
            body = msg.raw_text or ""
            media = ""
            if msg.media:
                media = f"[{type(msg.media).__name__}]"
            rows.append(
                f'<div class="msg"><span class="meta">{_esc(date)} — {_esc(sender_name)}</span>'
                f'<div class="body">{_esc(body)} {_esc(media)}</div></div>'
            )
    except Exception as e:
        await status.edit(f"❌ خواندن پیام‌ها: {type(e).__name__}: {e}")
        return

    rows.reverse()  # chronological
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    doc = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8"/>
<title>Backup — {_esc(title)}</title>
<style>
body{{font-family:Tahoma,Arial,sans-serif;background:#0f1115;color:#e8e8e8;margin:0;padding:16px}}
h1{{font-size:18px;margin:0 0 8px}}
.info{{color:#9aa;font-size:12px;margin-bottom:16px}}
.msg{{background:#1a1d24;border-radius:10px;padding:10px 12px;margin:8px 0}}
.meta{{color:#8ab4f8;font-size:12px}}
.body{{margin-top:6px;white-space:pre-wrap;word-wrap:break-word}}
</style>
</head>
<body>
<h1>💾 بکاپ: {_esc(title)}</h1>
<div class="info">چت: {_esc(str(chat_id))} · پیام‌ها: {count} · {now}</div>
{''.join(rows)}
</body>
</html>
"""
    safe_title = "".join(c if c.isalnum() or c in "-_" else "_" for c in title)[:40]
    path = os.path.join(tempfile.gettempdir(), f"meowace_backup_{safe_title}_{chat_id}.html")
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)
        await client.send_file(
            "me",
            path,
            caption=f"💾 بکاپ **{_esc(title)}**\n📨 {count} پیام",
            force_document=True,
        )
        await status.edit(f"✅ بکاپ {count} پیام به Saved Messages ارسال شد.")
    except Exception as e:
        await status.edit(f"❌ ارسال فایل: {type(e).__name__}: {e}")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
