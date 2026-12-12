# -*- coding: utf-8 -*-
"""پاکسازی دسته‌ای پیام‌های خودت + حذف دوطرفه پیوی."""
from __future__ import annotations

import asyncio
from telethon import events, types
from telethon.errors import FloodWaitError

COMMANDS = (".پاکسازی", ".پاک", ".حذف‌دوطرفه", ".حذف دوطرفه")


def is_cleaner_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMANDS:
        if t == p or t.startswith(p + " "):
            return True
    if t.startswith(".حذف دوطرفه"):
        return True
    return False


MEDIA_FILTERS = {
    "همه": None,
    "all": None,
    "گیف": "gif",
    "gif": "gif",
    "عکس": "photo",
    "photo": "photo",
    "ویس": "voice",
    "voice": "voice",
    "ویدیو": "video",
    "video": "video",
    "فایل": "document",
    "document": "document",
    "استیکر": "sticker",
    "sticker": "sticker",
    "متن": "text",
    "text": "text",
}


def _match_media(msg, kind: str | None) -> bool:
    if kind is None:
        return True
    m = msg.media
    if kind == "text":
        return not m and bool(msg.raw_text)
    if kind == "photo":
        return bool(msg.photo)
    if kind == "gif":
        if isinstance(m, types.MessageMediaDocument):
            doc = m.document
            if doc:
                for attr in doc.attributes or []:
                    if isinstance(attr, types.DocumentAttributeAnimated):
                        return True
                mime = getattr(doc, "mime_type", "") or ""
                if "gif" in mime:
                    return True
        return False
    if kind == "voice":
        if isinstance(m, types.MessageMediaDocument):
            doc = m.document
            for attr in (doc.attributes if doc else []) or []:
                if isinstance(attr, types.DocumentAttributeAudio) and getattr(attr, "voice", False):
                    return True
        return False
    if kind == "video":
        return bool(msg.video) or bool(getattr(msg, "video_note", None))
    if kind == "sticker":
        return bool(msg.sticker)
    if kind == "document":
        return bool(msg.document) and not msg.sticker and not msg.video and not msg.gif
    return False


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split()
    cmd = parts[0]
    if t.startswith(".حذف دوطرفه"):
        cmd = ".حذف دوطرفه"
        rest_parts = t[len(".حذف دوطرفه"):].strip().split()
        sub = rest_parts[0] if rest_parts else ""
    else:
        sub = parts[1] if len(parts) > 1 else ""

    # حذف دوطرفه پیوی
    if cmd in (".حذف‌دوطرفه", ".حذف دوطرفه"):
        if not event.is_private:
            await event.respond("⚠️ فقط داخل پیوی.")
            return
        try:
            await event.delete()
        except Exception:
            pass
        limit = 200
        if sub.isdigit():
            limit = max(1, min(int(sub), 1000))
        n = 0
        try:
            async for msg in client.iter_messages(event.chat_id, limit=limit):
                try:
                    await msg.delete()
                    n += 1
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 1)
                except Exception:
                    pass
                if n % 20 == 0:
                    await asyncio.sleep(0.3)
        except Exception as e:
            await client.send_message("me", f"❌ حذف دوطرفه خطا: {type(e).__name__}")
            return
        try:
            await client.send_message("me", f"🗑 حذف دوطرفه: {n} پیام پاک شد.")
        except Exception:
            pass
        return

    # پاکسازی پیام‌های خودت
    if cmd in (".پاکسازی", ".پاک"):
        kind_name = sub or "همه"
        if kind_name in ("راهنما", "help", ""):
            if kind_name == "":
                kind_name = "همه"
            else:
                await event.respond(
                    "🗑 **پاکسازی پیام‌های خودت در این چت**\n"
                    "`.پاکسازی همه` · `.پاکسازی عکس` · `.پاکسازی ویس`\n"
                    "`.پاکسازی گیف` · `.پاکسازی ویدیو` · `.پاکسازی فایل` · `.پاکسازی استیکر` · `.پاکسازی متن`\n"
                    "`.حذف دوطرفه [تعداد]` — فقط پیوی (پیام‌های دو طرف)"
                )
                return

        kind = MEDIA_FILTERS.get(kind_name)
        if kind_name not in MEDIA_FILTERS and kind is None and kind_name not in ("همه", "all"):
            await event.respond("⚠️ نوع نامعتبر. `.پاکسازی راهنما`")
            return

        try:
            await event.delete()
        except Exception:
            pass

        me = await client.get_me()
        my_id = me.id
        ids = []
        async for msg in client.iter_messages(event.chat_id, from_user=my_id, limit=500):
            if _match_media(msg, kind):
                ids.append(msg.id)
            if len(ids) >= 500:
                break

        deleted = 0
        for i in range(0, len(ids), 50):
            batch = ids[i:i + 50]
            try:
                await client.delete_messages(event.chat_id, batch, revoke=True)
                deleted += len(batch)
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds + 1)
            except Exception:
                for mid in batch:
                    try:
                        await client.delete_messages(event.chat_id, [mid], revoke=True)
                        deleted += 1
                    except Exception:
                        pass
            await asyncio.sleep(0.4)

        try:
            await client.send_message("me", f"🗑 پاکسازی «{kind_name}»: {deleted} پیام حذف شد.")
        except Exception:
            pass
        return

    await event.respond("⚠️ `.پاکسازی راهنما`")
