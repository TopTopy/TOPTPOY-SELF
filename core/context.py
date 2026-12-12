"""Context object handed to every command handler."""
from __future__ import annotations

import re
from typing import Any, Optional

from telethon.tl.custom import Message
from telethon.tl.types import Channel, Chat, User

from .utils import display_name, en_num, esc, media_kind

_ID_RE = re.compile(r"^-?\d+$")


class CommandError(Exception):
    """Raised by handlers for user-facing mistakes (shown without traceback)."""


class Context:
    def __init__(self, bot: Any, event: Message, command: Any, args: list[str], raw: str) -> None:
        self.bot = bot
        self.event = event
        self.command = command
        self.args = args
        self.raw = raw
        self.client = bot.client

    # ------------------------------------------------------------- shortcuts
    @property
    def chat_id(self) -> int:
        return int(self.event.chat_id or 0)

    @property
    def sender_id(self) -> int:
        return int(self.event.sender_id or 0)

    @property
    def message(self) -> Message:
        return self.event

    @property
    def text(self) -> str:
        return self.event.raw_text or ""

    @property
    def args_str(self) -> str:
        return " ".join(self.args).strip()

    @property
    def is_private(self) -> bool:
        return bool(self.event.is_private)

    @property
    def is_group(self) -> bool:
        return bool(self.event.is_group)

    @property
    def chat(self) -> Any:
        return self.event.chat

    def feature(self, key: str) -> bool:
        return self.bot.feature(key)

    # ---------------------------------------------------------------- output
    async def reply(self, text: str = "", **kwargs: Any) -> Optional[Message]:
        """Reply to the command message (fallback: plain send)."""
        kwargs.setdefault("parse_mode", "html")
        kwargs.setdefault("link_preview", False)
        try:
            sent = await self.event.reply(text, **kwargs)
        except Exception:  # noqa: BLE001 - some chats forbid replies
            sent = await self.client.send_message(self.chat_id, text, **kwargs)
        if sent is not None:
            self.bot.mark_own(sent)
        return sent

    async def respond(self, text: str = "", **kwargs: Any) -> Optional[Message]:
        kwargs.setdefault("parse_mode", "html")
        kwargs.setdefault("link_preview", False)
        sent = await self.client.send_message(self.chat_id, text, **kwargs)
        if sent is not None:
            self.bot.mark_own(sent)
        return sent

    async def edit(self, text: str, **kwargs: Any) -> Optional[Message]:
        kwargs.setdefault("parse_mode", "html")
        kwargs.setdefault("link_preview", False)
        try:
            return await self.event.edit(text, **kwargs)
        except Exception:  # noqa: BLE001
            return await self.reply(text, **kwargs)

    async def delete(self) -> None:
        self.bot.mark_deleted(self.event.id)
        try:
            await self.event.delete()
        except Exception:  # noqa: BLE001
            pass

    async def send_file(self, file: Any, **kwargs: Any) -> Optional[Message]:
        sent = await self.client.send_file(self.chat_id, file, **kwargs)
        if sent is not None:
            self.bot.mark_own(sent)
        return sent

    # --------------------------------------------------------------- targets
    async def target(self, index: int = 0, required: bool = True) -> Optional[Any]:
        """Resolve a user from reply / @username / numeric id."""
        reply = await self.event.get_reply_message()
        if reply is not None and not self.args:
            try:
                return await reply.get_sender()
            except Exception:  # noqa: BLE001
                return None

        if index >= len(self.args):
            if reply is not None:
                try:
                    return await reply.get_sender()
                except Exception:  # noqa: BLE001
                    return None
            if required:
                raise CommandError("کاربر را ریپلای کن یا آیدی/یوزرنیم بده.")
            return None

        raw = self.args[index].strip().lstrip("@")
        raw = en_num(raw)
        try:
            if _ID_RE.match(raw):
                return await self.client.get_entity(int(raw))
            return await self.client.get_entity(raw)
        except Exception as exc:  # noqa: BLE001
            raise CommandError(f"کاربر پیدا نشد: {esc(raw)}") from exc

    async def target_chat(self, index: int = 0, required: bool = True) -> Optional[Any]:
        if index < len(self.args):
            raw = en_num(self.args[index].strip())
            try:
                if _ID_RE.match(raw):
                    return await self.client.get_entity(int(raw))
                return await self.client.get_entity(raw)
            except Exception as exc:  # noqa: BLE001
                raise CommandError(f"چت پیدا نشد: {esc(raw)}") from exc
        if required:
            raise CommandError("آیدی یا یوزرنیم چت را بده.")
        return None

    # ----------------------------------------------------------------- misc
    async def reply_message(self) -> Optional[Message]:
        return await self.event.get_reply_message()

    def describe(self) -> str:
        return (
            f"cmd={self.command.name} chat={self.chat_id} "
            f"user={self.sender_id} args={self.args}"
        )

    async def snapshot(self) -> dict[str, Any]:
        msg = self.event
        sender = None
        try:
            sender = await msg.get_sender()
        except Exception:  # noqa: BLE001
            pass
        return {
            "chat_id": self.chat_id,
            "chat_title": display_name(self.chat),
            "sender_id": self.sender_id,
            "sender_name": display_name(sender),
            "message_id": msg.id,
            "body": msg.raw_text or "",
            "media": media_kind(msg),
        }


def entity_kind(entity: Any) -> str:
    if isinstance(entity, User):
        return "کاربر"
    if isinstance(entity, Channel):
        return "کانال" if getattr(entity, "broadcast", False) else "گروه"
    if isinstance(entity, Chat):
        return "گروه"
    return "?"
