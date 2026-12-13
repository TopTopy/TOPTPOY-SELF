"""Bounded live inline-panel registry; refreshes use the real inline message ID."""
import asyncio
import json
import logging
from collections import OrderedDict
from telethon import types
from telethon.errors import FloodWaitError, MessageNotModifiedError

log = logging.getLogger("topy.panel.live")


ITALIC_PREFIXES = ("لطفا", "❈ لطفا", "❈ لیست")


class BoldParser:
    """متن پنل را همزمان بولد + ایتالیک می‌کند (خروجی‌های عادی)."""

    def parse(self, text):
        if not text:
            return text, []
        length = len(text.encode("utf-16-le")) // 2
        return text, [
            types.MessageEntityBold(0, length),
            types.MessageEntityItalic(0, length),
        ]

    def unparse(self, text, entities):
        return text


class LivePanels:
    def __init__(self, bot, store, render, limit=40):
        self.bot, self.store, self.render, self.limit = bot, store, render, limit
        self.views = OrderedDict()
        self.lock = asyncio.Lock()
        self.signature = self.snapshot()

    def snapshot(self):
        return json.dumps(getattr(self.store, "d", self.store), ensure_ascii=False, sort_keys=True, default=str)

    @staticmethod
    def key(message, chat=None):
        return bytes(message) if isinstance(message, (types.InputBotInlineMessageID, types.InputBotInlineMessageID64)) else (chat, message)

    def remember(self, message, chat, page, *, direct_chat=None):
        key = self.key(message, direct_chat)
        self.views[key] = (message, chat, page, direct_chat)
        self.views.move_to_end(key)
        while len(self.views) > self.limit:
            self.views.popitem(last=False)
        return key

    def forget(self, message, direct_chat=None):
        self.views.pop(self.key(message, direct_chat), None)

    async def refresh(self, skip=None):
        async with self.lock:
            signature = self.snapshot()
            if signature == self.signature:
                return
            self.signature = signature
            for key, (message, chat, page, direct) in list(self.views.items()):
                if key == skip:
                    continue
                text, rows = self.render(page, chat)
                entities = BoldParser().parse(text)[1]
                try:
                    if direct is None:
                        await self.bot.edit_message(message, text=text, buttons=rows, parse_mode=None, formatting_entities=entities)
                    else:
                        await self.bot.edit_message(direct, message, text=text, buttons=rows, parse_mode=None, formatting_entities=entities)
                except MessageNotModifiedError:
                    pass
                except FloodWaitError:
                    # A later command/callback retries; do not block the command dispatcher.
                    self.signature = None
                    log.warning("Live panel refresh delayed by Telegram rate limit")
                    break
                except Exception as exc:
                    if any(code in str(exc) for code in ("MESSAGE_ID_INVALID", "MESSAGE_DELETE_FORBIDDEN", "INLINE_BOT_REQUIRED")):
                        self.views.pop(key, None)
                    else:
                        self.signature = None
                        log.warning("Live panel refresh failed: %s", exc)
