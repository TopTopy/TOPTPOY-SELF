"""
Anti-delete / anti-edit.

Every message that passes through the account is fingerprinted in a small
in-memory cache. When Telegram reports a deletion or an edit, the original
content is recovered from that cache, stored in PostgreSQL and reported.
"""
from __future__ import annotations

import logging
from collections import OrderedDict
from typing import Any

from telethon import events

from core.decorators import command
from core.utils import clock_str, display_name, esc, fa_num, media_kind, now, truncate

log = logging.getLogger("nexus.antidelete")

CACHE_SIZE = 4000
_cache: "OrderedDict[tuple[int, int], dict[str, Any]]" = OrderedDict()
_chat_titles: dict[int, str] = {}


def _remember(chat_id: int, message: Any, sender_name: str) -> None:
    key = (chat_id, message.id)
    _cache[key] = {
        "chat_id": chat_id,
        "message_id": message.id,
        "sender_id": getattr(message, "sender_id", 0),
        "sender_name": sender_name,
        "text": message.raw_text or "",
        "media": media_kind(message),
        "date": message.date,
    }
    if len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)


def _report_text(snapshot: dict[str, Any], kind: str = "حذف") -> str:
    icon = "🗑" if kind == "حذف" else "✏️"
    title = _chat_titles.get(snapshot["chat_id"]) or str(snapshot["chat_id"])
    body = snapshot.get("text") or ""
    media = snapshot.get("media") or ""
    lines = [
        f"{icon} <b>پیام {kind} شد</b>",
        "━━━━━━━━━━━━━━━━━━",
        f"👤 فرستنده: {esc(snapshot.get('sender_name') or '?')} "
        f"<code>{snapshot.get('sender_id') or 0}</code>",
        f"💬 چت: {esc(title)} <code>{snapshot['chat_id']}</code>",
        f"🕒 ساعت: <code>{clock_str(now())}</code>",
    ]
    if media:
        lines.append(f"📎 مدیا: <code>{esc(media)}</code>")
    if body:
        lines.append("━━━━━━━━━━━━━━━━━━")
        lines.append(esc(truncate(body, 900)))
    elif not media:
        lines.append("<i>(بدون متن)</i>")
    return "\n".join(lines)


async def _archive_target(bot: Any) -> Any:
    channel = await bot.db.get_setting("archive_channel", 0) or 0
    return channel or "me"


def setup(bot: Any) -> None:
    @bot.client.on(events.NewMessage())
    async def cache_message(event: Any) -> None:
        try:
            chat_id = int(event.chat_id or 0)
            if not chat_id:
                return
            if event.chat and chat_id not in _chat_titles:
                _chat_titles[chat_id] = display_name(event.chat)
            sender = None
            try:
                sender = await event.get_sender()
            except Exception:  # noqa: BLE001
                pass
            _remember(chat_id, event.message, display_name(sender))
            if len(_chat_titles) > 800:
                _chat_titles.clear()
        except Exception:  # noqa: BLE001
            pass

    @bot.client.on(events.MessageDeleted())
    async def on_deleted(event: Any) -> None:
        if not bot.feature("antidelete"):
            return
        chat_id = int(event.chat_id or 0)
        snapshots = []
        for message_id in event.deleted_ids:
            if message_id in bot._own_deleted_set:
                bot._own_deleted_set.discard(message_id)
                continue
            snapshot = _cache.pop((chat_id, message_id), None)
            if snapshot:
                # our own deletions are not interesting
                if snapshot.get("sender_id") == bot.owner_id:
                    continue
                snapshots.append(snapshot)
            elif event.messages:
                for message in event.messages:
                    if message.id == message_id:
                        if getattr(message, "sender_id", None) == bot.owner_id:
                            break
                        snapshots.append(
                            {
                                "chat_id": chat_id,
                                "message_id": message_id,
                                "sender_id": getattr(message, "sender_id", 0),
                                "sender_name": "?",
                                "text": message.raw_text or "",
                                "media": media_kind(message),
                                "date": message.date,
                            }
                        )
        if not snapshots:
            return

        target = await _archive_target(bot)
        try:
            for snapshot in snapshots[:6]:
                await bot.db.log_deleted(
                    chat_id=snapshot["chat_id"],
                    chat_title=_chat_titles.get(snapshot["chat_id"], ""),
                    sender_id=snapshot["sender_id"],
                    sender_name=snapshot["sender_name"],
                    message_id=snapshot["message_id"],
                    body=snapshot["text"],
                    media=snapshot["media"],
                )
                sent = await bot.client.send_message(
                    target, _report_text(snapshot), parse_mode="html", link_preview=False
                )
                bot.mark_own(sent)
            if len(snapshots) > 6:
                sent = await bot.client.send_message(
                    target, f"🗑 و {fa_num(len(snapshots) - 6)} پیام حذف‌شده دیگر."
                )
                bot.mark_own(sent)
            await bot.db.bump("deleted")
        except Exception as exc:  # noqa: BLE001
            log.warning("delete report failed: %s", exc)

    @bot.client.on(events.MessageEdited())
    async def on_edited(event: Any) -> None:
        if not bot.feature("antiedit"):
            return
        if event.outgoing:  # our own edits (e.g. auto-signature) are noise
            return
        chat_id = int(event.chat_id or 0)
        key = (chat_id, event.message.id)
        snapshot = _cache.get(key)
        new_text = event.raw_text or ""
        if snapshot is None:
            _remember(chat_id, event.message, "?")
            return
        old_text = snapshot.get("text") or ""
        snapshot["text"] = new_text
        if old_text == new_text:
            return

        try:
            await bot.db.log_edited(chat_id, event.message.id, old_text, new_text)
            target = await _archive_target(bot)
            title = _chat_titles.get(chat_id) or str(chat_id)
            text = (
                "✏️ <b>پیام ویرایش شد</b>\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"💬 چت: {esc(title)}\n"
                f"🕒 ساعت: <code>{clock_str(now())}</code>\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"<b>قبل:</b>\n{esc(truncate(old_text, 700)) or '<i>خالی</i>'}\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"<b>بعد:</b>\n{esc(truncate(new_text, 700)) or '<i>خالی</i>'}"
            )
            sent = await bot.client.send_message(target, text, parse_mode="html", link_preview=False)
            bot.mark_own(sent)
            await bot.db.bump("edited")
        except Exception as exc:  # noqa: BLE001
            log.warning("edit report failed: %s", exc)


# --------------------------------------------------------------------- commands
@command("آخرین حذف", "lastdeleted", "آرشیو", "archive", category="امنیت",
         description="آخرین پیام‌های حذف‌شده")
async def last_deleted(ctx) -> None:
    limit = 10
    if ctx.args and ctx.args[0].isdigit():
        limit = max(1, min(30, int(ctx.args[0])))
    rows = await ctx.bot.db.recent_deleted(limit)
    if not rows:
        await ctx.reply("📭 آرشیوی وجود ندارد.")
        return

    lines = [f"🗑 <b>آخرین {fa_num(len(rows))} پیام حذف‌شده</b>", "━━━━━━━━━━━━━━━━━━"]
    for row in rows:
        body = truncate(row["body"] or row["media"] or "—", 70)
        lines.append(
            f"▫️ <b>{esc(row['sender_name'] or '?')}</b> در {esc(row['chat_title'] or row['chat_id'])}:"
            f"\n    {esc(body)}"
        )
    await ctx.reply("\n".join(lines))


@command("پاک آرشیو", "cleardeleted", category="امنیت", description="خالی کردن آرشیو حذف")
async def clear_deleted(ctx) -> None:
    await ctx.bot.db.execute("TRUNCATE nx_deleted")
    await ctx.bot.db.execute("TRUNCATE nx_edited")
    await ctx.reply("🧹 آرشیو پاک شد.")


@command("کانال آرشیو", "archivechannel", category="امنیت", description="تعیین کانال آرشیو")
async def archive_channel(ctx) -> None:
    if not ctx.args:
        current = await ctx.bot.db.get_setting("archive_channel", 0)
        await ctx.reply(f"📡 کانال فعلی: <code>{current or 'Saved Messages'}</code>")
        return
    chat = await ctx.target_chat(0)
    await ctx.bot.db.set_setting("archive_channel", int(chat.id))
    await ctx.reply(f"📡 آرشیو به <b>{esc(display_name(chat))}</b> منتقل شد.")
