# -*- coding: utf-8 -*-
"""سرگرمی ویرایشی: انیمیشن متن با ویرایش پیام."""
from __future__ import annotations

import asyncio
from telethon import events
from modules.utils import load_json_setting, save_json_setting

COMMANDS = (".انیمیشن", ".سرگرمی", ".جق", ".قلب", ".رقص")

FRAMES = {
    "قلب": ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "❤️"],
    "رقص": ["💃", "🕺", "💃", "🕺", "✨💃✨", "✨🕺✨", "💃"],
    "موج": ["▁", "▂", "▃", "▄", "▅", "▆", "▇", "█", "▇", "▆", "▅", "▄", "▃", "▂"],
    "بار": ["[          ]", "[=         ]", "[==        ]", "[===       ]",
            "[====      ]", "[=====     ]", "[======    ]", "[=======   ]",
            "[========  ]", "[========= ]", "[==========]", "✅ تمام"],
    "جق": ["💦", "💦💦", "💦💦💦", "💦💦", "💦", "✨"],
}

DEFAULT_ROUNDS = 2
_attached = set()


def is_fun_edit_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    first = t.split(None, 1)[0] if t else ""
    return first in COMMANDS or first.startswith(".انیمیشن")


async def _animate(msg, frames, rounds=DEFAULT_ROUNDS, delay=0.45):
    seq = frames * max(1, rounds)
    for i, frame in enumerate(seq):
        try:
            await msg.edit(frame)
        except Exception:
            break
        await asyncio.sleep(delay)


async def handle_command(event, client=None, uid=None, text=None):
    t = (text if text is not None else (event.raw_text or "")).replace("\u200c", "").strip()
    parts = t.split(None, 1)
    cmd = parts[0] if parts else ""
    arg = (parts[1] if len(parts) > 1 else "").strip().lower()

    # map short commands
    key = None
    if cmd in (".قلب",):
        key = "قلب"
    elif cmd in (".رقص",):
        key = "رقص"
    elif cmd in (".جق",):
        key = "جق"
    elif cmd in (".انیمیشن", ".سرگرمی"):
        if not arg or arg in ("لیست", "help", "راهنما"):
            names = " · ".join(FRAMES.keys())
            await event.respond(
                "✨ **سرگرمی ویرایشی**\n\n"
                f"انیمیشن‌ها: {names}\n"
                "`.انیمیشن قلب` · `.انیمیشن رقص` · `.انیمیشن موج` · `.انیمیشن بار`\n"
                "یا: `.قلب` · `.رقص`"
            )
            return
        # normalize
        for k in FRAMES:
            if arg.startswith(k) or k in arg:
                key = k
                break
        if key is None:
            await event.respond("⚠️ انیمیشن پیدا نشد. `.انیمیشن لیست`")
            return

    if key is None or key not in FRAMES:
        return

    msg = await event.respond(FRAMES[key][0])
    await _animate(msg, FRAMES[key])


def attach(client, uid: int):
    if client in _attached:
        return
    _attached.add(client)

    @client.on(events.NewMessage(outgoing=True))
    async def _out(ev):
        if not is_fun_edit_command(ev.raw_text or ""):
            return
        await handle_command(ev)
