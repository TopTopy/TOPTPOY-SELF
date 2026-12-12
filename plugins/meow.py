"""
Meow Game automation plugin — ported from MeowAce.

Commands (all owner-only, Persian + English aliases):
  .میو / .automeow     → AutoMeow control
  .ماهی / .autofish    → AutoFish control
  .یخچال / .autofridge → AutoFridge control
  .نجات / .autocatch   → AutoCatch control
  .خفاش / .autobat     → AutoBat control
  .وضعیت‌میو / .meowstatus

Storage uses PostgreSQL (nx_settings) via bot.db so it survives Railway restarts.
"""
from __future__ import annotations

import asyncio
import logging
import random
import re
import time
from typing import Any, Optional

from telethon import events
from telethon.errors import FloodWaitError, MessageIdInvalidError, RPCError

from core.decorators import command
from core.utils import esc, fa_num

log = logging.getLogger("nexus.meow")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

MEOW_WORDS = ["مع", "میو", "میاو", "میو میو", "مع مع"]

_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def _fa_to_en(s: str) -> str:
    return (s or "").translate(_PERSIAN_DIGITS)


def _parse_cooldown(txt: str) -> Optional[int]:
    if not txt:
        return None
    t = _fa_to_en(txt)
    if any(k in t for k in ("ماهی", "خوابن", "قلاب", "طعمه", "یخچال")):
        return None
    m = re.search(r"(\d+):(\d+)", t)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    mins = re.search(r"(\d+)\s*دقیقه", t)
    secs = re.search(r"(\d+)\s*ثانیه", t)
    total = (int(mins.group(1)) if mins else 0) * 60 + (int(secs.group(1)) if secs else 0)
    return total or None


async def _get_cfg(bot, key: str) -> dict:
    raw = await bot.db.get_setting(key, {})
    return raw if isinstance(raw, dict) else {}


async def _set_cfg(bot, key: str, data: dict) -> None:
    await bot.db.set_setting(key, data)


def _chat_key(chat_id: int) -> str:
    return str(chat_id)


# In-memory active loops (per process)
_meow_loops: dict[tuple[int, int], asyncio.Task] = {}
_fish_loops: dict[tuple[int, int], asyncio.Task] = {}
_fridge_loops: dict[tuple[int, int], asyncio.Task] = {}
_catch_clicks: dict[tuple[int, int, int], tuple[int, float]] = {}


# ---------------------------------------------------------------------------
# AutoMeow
# ---------------------------------------------------------------------------

async def _run_meow_loop(bot, chat_id: int) -> None:
    client = bot.client
    key = (bot.owner_id, chat_id)
    try:
        while True:
            if not bot.feature("automeow"):
                break
            cfg = await _get_cfg(bot, f"meow_{bot.owner_id}")
            modes = cfg.get("modes", {})
            mode_info = modes.get(_chat_key(chat_id), {})
            if not mode_info or mode_info.get("mode") == "off":
                break

            word = random.choice(MEOW_WORDS)
            try:
                await client.send_message(chat_id, word)
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds + 1)
                continue
            except Exception as exc:
                log.warning("automeow send failed: %s", exc)
                await asyncio.sleep(30)
                continue

            # Default cooldown; refined by response parsing if possible
            cd = int(cfg.get("cooldown", 255))
            await asyncio.sleep(max(30, cd) + random.uniform(0.5, 2.5))
    except asyncio.CancelledError:
        pass
    finally:
        _meow_loops.pop(key, None)


@command(
    "automeow", "میو", "میوخودکار",
    category="meow",
    description="کنترل میو خودکار",
    usage=".میو [instant|schedule|off] [تعداد]",
)
async def cmd_automeow(ctx) -> None:
    bot = ctx.bot
    args = (ctx.args or "").strip().split()
    action = (args[0].lower() if args else "status")
    count = 1
    if len(args) > 1 and args[1].isdigit():
        count = max(1, min(90, int(args[1])))

    chat_id = ctx.chat_id
    cfg = await _get_cfg(bot, f"meow_{bot.owner_id}")
    modes = cfg.setdefault("modes", {})
    ck = _chat_key(chat_id)

    if action in ("off", "خاموش", "stop"):
        modes.pop(ck, None)
        await _set_cfg(bot, f"meow_{bot.owner_id}", cfg)
        key = (bot.owner_id, chat_id)
        task = _meow_loops.pop(key, None)
        if task:
            task.cancel()
        await ctx.reply("🐱 میو خودکار در این چت خاموش شد.")
        return

    if action in ("instant", "زنده", "on", "روشن"):
        modes[ck] = {"mode": "instant", "count": count}
        await _set_cfg(bot, f"meow_{bot.owner_id}", cfg)
        await bot.set_feature("automeow", True)
        key = (bot.owner_id, chat_id)
        if key not in _meow_loops or _meow_loops[key].done():
            _meow_loops[key] = asyncio.create_task(_run_meow_loop(bot, chat_id))
        await ctx.reply(f"🐱 میو خودکار (زنده) روشن شد — تعداد: {fa_num(count)}")
        return

    if action in ("schedule", "زماندار", "زمان‌دار"):
        modes[ck] = {"mode": "schedule", "count": count}
        await _set_cfg(bot, f"meow_{bot.owner_id}", cfg)
        await bot.set_feature("automeow", True)
        # Schedule via Telegram scheduled messages when possible
        try:
            word = random.choice(MEOW_WORDS)
            from datetime import datetime, timedelta, timezone
            when = datetime.now(timezone.utc) + timedelta(seconds=30)
            await bot.client.send_message(chat_id, word, schedule=when)
            await ctx.reply(f"🐱 میو زمان‌دار تنظیم شد (تا {fa_num(count)} پیام).")
        except Exception as exc:
            await ctx.reply(f"⚠️ زمان‌بندی با خطا مواجه شد: {esc(str(exc))}")
        return

    # status
    info = modes.get(ck, {})
    mode = info.get("mode", "off")
    await ctx.reply(
        f"🐱 <b>وضعیت میو</b>\n"
        f"چت فعلی: <code>{mode}</code>\n"
        f"قابلیت کلی: {'🟢' if bot.feature('automeow') else '⚪️'}"
    )


# ---------------------------------------------------------------------------
# AutoCatch
# ---------------------------------------------------------------------------

@command(
    "autocatch", "نجات", "گربه",
    category="meow",
    description="نجات خودکار گربه خیابونی",
    usage=".نجات [on|off|delay N|times N]",
)
async def cmd_autocatch(ctx) -> None:
    bot = ctx.bot
    args = (ctx.args or "").strip().split()
    action = (args[0].lower() if args else "status")

    cfg = await _get_cfg(bot, f"catch_{bot.owner_id}")
    if action in ("on", "روشن"):
        cfg["enabled"] = True
        await _set_cfg(bot, f"catch_{bot.owner_id}", cfg)
        await bot.set_feature("autocatch", True)
        await ctx.reply("🐈 نجات خودکار روشن شد.")
        return
    if action in ("off", "خاموش"):
        cfg["enabled"] = False
        await _set_cfg(bot, f"catch_{bot.owner_id}", cfg)
        await bot.set_feature("autocatch", False)
        await ctx.reply("🐈 نجات خودکار خاموش شد.")
        return
    if action == "delay" and len(args) > 1:
        try:
            delay = max(0.0, min(10.0, float(_fa_to_en(args[1]))))
            cfg["delay"] = delay
            await _set_cfg(bot, f"catch_{bot.owner_id}", cfg)
            await ctx.reply(f"⏱ تاخیر نجات: {delay} ثانیه")
        except ValueError:
            await ctx.reply("عدد معتبر وارد کن.")
        return
    if action == "times" and len(args) > 1:
        try:
            times = max(1, min(3, int(_fa_to_en(args[1]))))
            cfg["times"] = times
            await _set_cfg(bot, f"catch_{bot.owner_id}", cfg)
            await ctx.reply(f"🔁 تعداد تلاش روی ادیت: {times}")
        except ValueError:
            await ctx.reply("عدد معتبر وارد کن.")
        return

    await ctx.reply(
        f"🐈 <b>نجات خودکار</b>\n"
        f"وضعیت: {'🟢' if cfg.get('enabled') else '⚪️'}\n"
        f"تاخیر: {cfg.get('delay', 0)}\n"
        f"تلاش ادیت: {cfg.get('times', 2)}"
    )


async def _handle_catch(event, bot) -> None:
    if not bot.feature("autocatch"):
        return
    cfg = await _get_cfg(bot, f"catch_{bot.owner_id}")
    if not cfg.get("enabled"):
        return

    msg = event.message
    if not msg or not msg.buttons:
        return

    # Look for rescue-like buttons
    keywords = ("نجات", "rescue", "save", "بگیر", "صید")
    target = None
    for row in msg.buttons:
        for btn in row:
            text = (getattr(btn, "text", None) or "").lower()
            if any(k in text for k in keywords):
                target = btn
                break
        if target:
            break
    if not target:
        return

    delay = float(cfg.get("delay", 0) or 0)
    times = int(cfg.get("times", 2) or 2)
    key = (bot.owner_id, event.chat_id, msg.id)
    clicks, ts = _catch_clicks.get(key, (0, 0.0))
    if time.time() - ts > 120:
        clicks = 0
    if clicks >= times:
        return

    if delay > 0:
        await asyncio.sleep(delay)
    try:
        await msg.click(data=target.data) if getattr(target, "data", None) else await target.click()
        _catch_clicks[key] = (clicks + 1, time.time())
        log.info("autocatch clicked in chat %s", event.chat_id)
    except (MessageIdInvalidError, RPCError) as exc:
        log.debug("autocatch click failed: %s", exc)


# ---------------------------------------------------------------------------
# AutoFish (simplified reliable version)
# ---------------------------------------------------------------------------

@command(
    "autofish", "ماهی", "ماهیگیری",
    category="meow",
    description="ماهیگیری خودکار",
    usage=".ماهی [feed|sell|fridge] [instant|schedule|off]",
)
async def cmd_autofish(ctx) -> None:
    bot = ctx.bot
    args = (ctx.args or "").strip().split()
    action = args[0].lower() if args else "status"
    mode = args[1].lower() if len(args) > 1 else "instant"

    cfg = await _get_cfg(bot, f"fish_{bot.owner_id}")
    modes = cfg.setdefault("modes", {})
    ck = _chat_key(ctx.chat_id)

    if action in ("off", "خاموش"):
        modes.pop(ck, None)
        await _set_cfg(bot, f"fish_{bot.owner_id}", cfg)
        key = (bot.owner_id, ctx.chat_id)
        t = _fish_loops.pop(key, None)
        if t:
            t.cancel()
        await ctx.reply("🎣 ماهیگیری خودکار خاموش شد.")
        return

    if action in ("feed", "sell", "fridge", "غذا", "فروش", "یخچال"):
        act_map = {"غذا": "feed", "فروش": "sell", "یخچال": "fridge"}
        act = act_map.get(action, action)
        mtype = "schedule" if mode in ("schedule", "زماندار", "زمان‌دار") else "instant"
        modes[ck] = {"action": act, "type": mtype, "count": 1}
        await _set_cfg(bot, f"fish_{bot.owner_id}", cfg)
        await bot.set_feature("autofish", True)

        if mtype == "instant":
            key = (bot.owner_id, ctx.chat_id)
            if key not in _fish_loops or _fish_loops[key].done():
                _fish_loops[key] = asyncio.create_task(_run_fish_loop(bot, ctx.chat_id, act))
        await ctx.reply(f"🎣 ماهیگیری خودکار ({act} / {mtype}) روشن شد.")
        return

    info = modes.get(ck, {})
    await ctx.reply(
        f"🎣 <b>ماهیگیری</b>\n"
        f"وضعیت چت: <code>{info.get('action', 'off')} / {info.get('type', '-')}</code>\n"
        f"کلی: {'🟢' if bot.feature('autofish') else '⚪️'}"
    )


async def _run_fish_loop(bot, chat_id: int, action: str) -> None:
    client = bot.client
    key = (bot.owner_id, chat_id)
    fish_cmds = {
        "feed": ["ماهی", "غذا"],
        "sell": ["ماهی", "فروش"],
        "fridge": ["ماهی", "یخچال"],
    }
    try:
        while bot.feature("autofish"):
            cfg = await _get_cfg(bot, f"fish_{bot.owner_id}")
            modes = cfg.get("modes", {})
            info = modes.get(_chat_key(chat_id), {})
            if not info or info.get("type") == "off":
                break
            for word in fish_cmds.get(action, ["ماهی"]):
                try:
                    await client.send_message(chat_id, word)
                    await asyncio.sleep(random.uniform(1.2, 2.5))
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 1)
                except Exception:
                    await asyncio.sleep(20)
            await asyncio.sleep(random.uniform(40, 70))
    except asyncio.CancelledError:
        pass
    finally:
        _fish_loops.pop(key, None)


# ---------------------------------------------------------------------------
# AutoFridge
# ---------------------------------------------------------------------------

@command(
    "autofridge", "یخچال",
    category="meow",
    description="مدیریت خودکار یخچال",
    usage=".یخچال [sell|feed] [instant|schedule|off]",
)
async def cmd_autofridge(ctx) -> None:
    bot = ctx.bot
    args = (ctx.args or "").strip().split()
    action = args[0].lower() if args else "status"
    mode = args[1].lower() if len(args) > 1 else "instant"

    cfg = await _get_cfg(bot, f"fridge_{bot.owner_id}")
    modes = cfg.setdefault("modes", {})
    ck = _chat_key(ctx.chat_id)

    if action in ("off", "خاموش"):
        modes.pop(ck, None)
        await _set_cfg(bot, f"fridge_{bot.owner_id}", cfg)
        await ctx.reply("🧊 یخچال خودکار خاموش شد.")
        return

    if action in ("sell", "feed", "فروش", "غذا"):
        act = "sell" if action in ("sell", "فروش") else "feed"
        mtype = "schedule" if mode in ("schedule", "زماندار") else "instant"
        modes[ck] = {"action": act, "type": mtype}
        await _set_cfg(bot, f"fridge_{bot.owner_id}", cfg)
        await bot.set_feature("autofridge", True)
        await ctx.reply(f"🧊 یخچال خودکار ({act} / {mtype}) روشن شد.")
        return

    info = modes.get(ck, {})
    await ctx.reply(
        f"🧊 <b>یخچال</b>\n"
        f"وضعیت: <code>{info.get('action', 'off')} / {info.get('type', '-')}</code>"
    )


# ---------------------------------------------------------------------------
# Status
# ---------------------------------------------------------------------------

@command(
    "meowstatus", "وضعیت‌میو", "وضعیت میو",
    category="meow",
    description="وضعیت تمام ماژول‌های بازی میویی",
)
async def cmd_meowstatus(ctx) -> None:
    bot = ctx.bot
    lines = ["🎮 <b>وضعیت بازی میویی</b>", "━━━━━━━━━━━━━━━━"]
    for key, label in (
        ("automeow", "🐱 میو"),
        ("autofish", "🎣 ماهی"),
        ("autofridge", "🧊 یخچال"),
        ("autocatch", "🐈 نجات"),
        ("autobat", "🦇 خفاش"),
        ("show_silent", "👁 مخفی"),
    ):
        lines.append(f"{'🟢' if bot.feature(key) else '⚪️'} {label}")
    await ctx.reply("\n".join(lines))


# ---------------------------------------------------------------------------
# Plugin entry — register event handlers
# ---------------------------------------------------------------------------

def setup(bot) -> None:
    """Called by the plugin loader after import."""
    client = bot.client
    if client is None:
        return

    @client.on(events.NewMessage)
    async def _on_new(event):
        try:
            await _handle_catch(event, bot)
        except Exception as exc:
            log.debug("catch handler: %s", exc)

    @client.on(events.MessageEdited)
    async def _on_edit(event):
        try:
            await _handle_catch(event, bot)
        except Exception as exc:
            log.debug("catch edit handler: %s", exc)

    log.info("meow plugin handlers registered")
