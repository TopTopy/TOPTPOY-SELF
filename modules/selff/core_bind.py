# -*- coding: utf-8 -*-
"""Bind selfbot_core commands and background handlers onto a TOPTPOY client.

Uses a per-task user id so one process can host several accounts without
mixing their settings. Auto-insult stays disabled inside selfbot_core.
"""
from __future__ import annotations

import asyncio
import contextvars
import logging

log = logging.getLogger("selff.core")

_uid = contextvars.ContextVar("selff_core_uid", default=None)
_boxes: dict = {}
_installed = False
_sb = None


class _Box:
    __slots__ = ("client", "store", "me")

    def __init__(self, client, store):
        self.client = client
        self.store = store
        self.me = None


class _Proxy:
    def __init__(self, kind: str):
        self._kind = kind

    def _t(self):
        uid = _uid.get()
        box = _boxes.get(uid)
        if box is None:
            raise RuntimeError("selfbot core is not bound to this task")
        return getattr(box, self._kind)

    def __getattr__(self, name):
        return getattr(self._t(), name)

    def __getitem__(self, key):
        return self._t()[key]

    def __setitem__(self, key, value):
        target = self._t()
        target[key] = value
        save = getattr(target, "save", None)
        if callable(save):
            try:
                save()
            except Exception:
                pass

    def __bool__(self):
        try:
            return self._t() is not None
        except Exception:
            return False

    def __iter__(self):
        return iter(self._t())


def install():
    global _installed, _sb
    if _installed:
        return _sb
    from modules.selff import selfbot_core as sb

    sb.client = _Proxy("client")
    sb.store = _Proxy("store")
    sb.ME = _Proxy("me")
    _sb = sb
    _installed = True
    return sb


def use(uid: int):
    return _uid.set(uid)


def merge_commands(commands: dict) -> int:
    sb = install()
    added = 0
    for key, value in sb.COMMANDS.items():
        if key not in commands:
            commands[key] = value
            added += 1
    if isinstance(getattr(sb, "HELP", None), dict):
        pass
    return added


def attach_core(client, uid: int, store, commands: dict) -> int:
    """Register missing core commands and private-message / profile loops."""
    sb = install()
    box = _Box(client, store)
    _boxes[int(uid)] = box
    try:
        defaults = getattr(sb.Store, "DEFAULTS", None)
        if isinstance(defaults, dict) and hasattr(store, "ensure_defaults"):
            store.ensure_defaults(defaults)
            store.save()
    except Exception as e:
        log.warning("core defaults skipped: %s", e)

    added = 0
    for key, value in sb.COMMANDS.items():
        if key not in commands:
            commands[key] = value
            added += 1

    from telethon import events

    def _bind(handler):
        async def wrapped(event):
            token = _uid.set(int(uid))
            try:
                await handler(event)
            finally:
                _uid.reset(token)

        return wrapped

    client.add_event_handler(
        _bind(sb.on_incoming),
        events.NewMessage(incoming=True, func=lambda e: e.is_private),
    )
    client.add_event_handler(
        _bind(sb.on_group),
        events.NewMessage(incoming=True, func=lambda e: e.is_group),
    )
    client.add_event_handler(_bind(sb.on_deleted), events.MessageDeleted())
    client.add_event_handler(
        _bind(sb.on_edited), events.MessageEdited(incoming=True)
    )
    client.add_event_handler(
        _bind(sb.on_lock_edited), events.MessageEdited(incoming=True)
    )
    client.add_event_handler(_bind(sb.on_user_update), events.UserUpdate())
    client.add_event_handler(_bind(sb.on_chat_action), events.ChatAction())
    client.add_event_handler(
        _bind(sb.on_outgoing_autodel), events.NewMessage(outgoing=True)
    )

    async def _bg(coro_fn):
        _uid.set(int(uid))
        try:
            box.me = await client.get_me()
        except Exception as e:
            log.warning("get_me failed uid=%s: %s", uid, e)
        await coro_fn()

    asyncio.get_event_loop().create_task(_bg(sb.clock_loop))
    asyncio.get_event_loop().create_task(_bg(sb.tick_loop))
    log.info("core attached uid=%s added_cmds=%s total_core=%s", uid, added, len(sb.COMMANDS))
    return added
