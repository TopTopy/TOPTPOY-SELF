"""Shared, offline-testable runtime rules for switches, locks and output."""
import re
import time
from telethon import types

URL_PATTERN = re.compile(r"(?:https?://|tg://|(?:www\.)|(?:t\.me|telegram\.me)/|\b(?:[a-z0-9-]+\.)+[a-z]{2,}(?:[/?:#][^\s]*)?)", re.I)
FA_PATTERN = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]")
FORMAT_LABELS = {"bold": "بولد", "italic": "کج نویس", "strike": "خط نویس", "underline": "اندرلاین", "code": "کد", "spoiler": "اسپویلر", "font_en": "فونت انگلیسی", "font_fa": "فونت فارسی"}


def migrate_switches(store):
    # Before this release self_public was an inert flag; false was the default.
    # Do not accidentally disable every existing installation on upgrade.
    if not store.get("self_gate_version"):
        store["self_public"] = True
        store["self_gate_version"] = 1
        store.save()


def _cid(chat_id):
    try:
        return int(chat_id)
    except (TypeError, ValueError):
        return None


def self_off_chats(store):
    """چت‌هایی که سلف فقط در آن‌ها خاموش شده است (لیست int)."""
    out = []
    for item in store.get("self_off_chats") or []:
        cid = _cid(item)
        if cid is not None and cid not in out:
            out.append(cid)
    return out


def chat_off(store, chat_id) -> bool:
    """آیا سلف در همین چت خاموش شده است؟"""
    cid = _cid(chat_id)
    return cid is not None and cid in self_off_chats(store)


def set_chat_off(store, chat_id, off: bool):
    """خاموش/روشن‌کردن سلف برای یک چت؛ وضعیت قبلیِ «خاموش بودن» را برمی‌گرداند."""
    cid = _cid(chat_id)
    if cid is None:
        return None
    lst = self_off_chats(store)
    was_off = cid in lst
    if off and not was_off:
        lst.append(cid)
    elif not off and was_off:
        lst.remove(cid)
    store["self_off_chats"] = lst
    store.save()
    return was_off


def clear_chat_off(store):
    """همهٔ استثناهای «سلف خاموش در این چت» را پاک می‌کند."""
    store["self_off_chats"] = []
    store.save()


def runtime_active(store, chat_id=None):
    expires = store.get("expire_at", 0)
    if not (bool(store.get("self_on", True)) and bool(store.get("self_public", True))
            and not (expires and time.time() > expires)):
        return False
    # chat_id=None یعنی «وضعیت کلی»؛ برای یک چت، استثنای همان چت هم بررسی می‌شود.
    return not chat_off(store, chat_id) if chat_id is not None else True


def confirmation(label, enabled, previous=None, *, lang="fa", scope=None):
    """Reference-style success vs already-on/off responses, without extra emoji."""
    if lang == "en":
        label = {"سلف": "Selfbot", "سلف همگانی": "Global self", **dict(zip(FORMAT_LABELS.values(), FORMAT_LABELS.keys()))}.get(label, label)
        where = " globally" if scope == "global" else " in this chat" if scope == "chat" else ""
        return f"{label}{where} {'was already' if previous is not None and previous == enabled else 'is now'} {'enabled' if enabled else 'disabled'}!"
    if scope == "global" and label == "سلف":
        label = "سلف به صورت همگانی"
    elif scope == "global":
        label += " برای همه چت ها"
    elif scope == "chat":
        label += " در این چت"
    state = "فعال" if enabled else "غیرفعال"
    return f"{label} از قبل {state} بود!" if previous is not None and previous == enabled else f"{label} {state} شد!"


def closed_text(name, lang):
    return f"» Panel Closed By ({name})." if lang == "en" else f"پنل توسط ({name}) بسته شد"


def detect_message_locks(event):
    msg = event.message
    text = (getattr(event, "raw_text", "") or "").strip()
    hits = []
    if getattr(msg, "fwd_from", None):
        hits.append("forward")
    for attr, key in (("photo", "photo"), ("sticker", "sticker"), ("gif", "gif"), ("video", "video"), ("video_note", "video_note"), ("audio", "audio"), ("voice", "voice"), ("contact", "contact"), ("geo", "location"), ("venue", "location")):
        if getattr(msg, attr, None):
            hits.append(key)
    document = getattr(msg, "document", None)
    mime = getattr(document, "mime_type", "") or ""
    if mime == "image/gif":
        hits.append("gif")
    if mime.startswith("audio/") and "voice" not in hits:
        hits.append("audio")
    if document and not any(x in hits for x in ("gif", "audio", "voice", "sticker", "video", "video_note")):
        hits.append("file")
    if isinstance(getattr(msg, "reply_markup", None), types.ReplyInlineMarkup):
        hits.append("button")
    if text and not getattr(msg, "media", None):
        hits.append("text")
    if FA_PATTERN.search(text):
        hits.append("fa")
    if re.search(r"[A-Za-z]", text):
        hits.append("en")
    if URL_PATTERN.search(text) or isinstance(getattr(msg, "media", None), types.MessageMediaWebPage):
        hits.append("link")
    if re.search(r"(?<![\w@])@[A-Za-z0-9_]+", text):
        hits.extend(("username", "mention"))
    for entity in getattr(msg, "entities", None) or []:
        if isinstance(entity, (types.MessageEntityUrl, types.MessageEntityTextUrl)):
            hits.append("link")
            if getattr(entity, "url", "").startswith("tg://user?id="):
                hits.append("mention")
        elif isinstance(entity, types.MessageEntityMention):
            hits.extend(("username", "mention"))
        elif isinstance(entity, types.MessageEntityMentionName):
            hits.append("mention")
        elif isinstance(entity, types.MessageEntityCustomEmoji):
            hits.append("premium_emoji")
    return list(dict.fromkeys(hits))


def purge_group_cache(cache, drop):
    """Remove only group/channel history and its downloaded cache files."""
    for key, item in list(cache.items()):
        if item.get("where") in ("گروه", "کانال", "group", "channel"):
            cache.pop(key, None)
            drop(item)
