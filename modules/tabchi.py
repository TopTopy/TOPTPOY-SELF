# -*- coding: utf-8 -*-
"""تبچی ساده: ارسال همگانی بنر به گروه‌های انتخابی با فاصله زمانی."""
from __future__ import annotations

import asyncio
import time
from telethon import events
from telethon.errors import FloodWaitError

from modules.utils import load_json_setting, save_json_setting, convert_persian_digits

COMMANDS = (".تبچی",)
_cache: dict = {}
_tasks: dict = {}  # uid -> asyncio.Task
_attached = set()

DEFAULTS = {
    "targets": [],          # list of chat ids
    "delay": 8,             # seconds between sends
    "last_banner": "",
    "running": False,
}


def _path(uid: int) -> str:
    return f"tabchi_{uid}.json"


def get(uid: int) -> dict:
    uid = int(uid)
    if uid not in _cache:
        saved = load_json_setting(_path(uid), default={})
        if not isinstance(saved, dict):
            saved = {}
        out = dict(DEFAULTS)
        out["targets"] = list(saved.get("targets") or [])
        try:
            out["delay"] = max(3, min(int(saved.get("delay", 8)), 300))
        except (TypeError, ValueError):
            out["delay"] = 8
        out["last_banner"] = saved.get("last_banner") or ""
        out["running"] = False
        _cache[uid] = out
    return _cache[uid]


def save(uid: int):
    s = get(uid)
    save_json_setting(_path(uid), {
        "targets": s["targets"],
        "delay": s["delay"],
        "last_banner": s.get("last_banner") or "",
    })


def is_tabchi_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    return t == ".تبچی" or t.startswith(".تبچی ")


def _as_ids(vals) -> list:
    out = []
    for x in vals or []:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            continue
    return out


async def _run_broadcast(client, uid: int, text: str):
    s = get(uid)
    targets = _as_ids(s.get("targets"))
    delay = int(s.get("delay") or 8)
    s["running"] = True
    s["last_banner"] = text
    save(uid)
    ok, fail = 0, 0
    try:
        for cid in targets:
            if not get(uid).get("running"):
                break
            try:
                await client.send_message(cid, text)
                ok += 1
            except FloodWaitError as e:
                await asyncio.sleep(min(e.seconds, 120))
                try:
                    await client.send_message(cid, text)
                    ok += 1
                except Exception:
                    fail += 1
            except Exception:
                fail += 1
            await asyncio.sleep(delay)
    finally:
        s = get(uid)
        s["running"] = False
        _tasks.pop(uid, None)
        try:
            await client.send_message("me", f"📣 تبچی تمام شد.\n✅ موفق: {ok}\n❌ ناموفق: {fail}")
        except Exception:
            pass


def stop(uid: int) -> bool:
    s = get(uid)
    was = bool(s.get("running"))
    s["running"] = False
    t = _tasks.pop(uid, None)
    if t and not t.done():
        t.cancel()
    return was


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split(None, 1)
    sub = ""
    body = ""
    if len(parts) > 1:
        rest = parts[1].strip()
        sp = rest.split(None, 1)
        sub = sp[0]
        body = sp[1].strip() if len(sp) > 1 else ""

    s = get(uid)

    if sub in ("", "راهنما", "help"):
        await event.respond(
            "📣 **تبچی ساده**\n\n"
            "`.تبچی افزودن` — افزودن همین گروه/چت به لیست\n"
            "`.تبچی حذف` — حذف همین چت از لیست\n"
            "`.تبچی لیست` — نمایش هدف‌ها\n"
            "`.تبچی تاخیر 10` — فاصله ارسال (ثانیه، حداقل ۳)\n"
            "`.تبچی ارسال متن بنر...` — شروع ارسال همگانی\n"
            "`.تبچی توقف` — توقف ارسال در حال اجرا\n"
            "`.تبچی وضعیت`"
        )
        return

    if sub == "افزودن":
        cid = int(event.chat_id)
        ids = _as_ids(s["targets"])
        if cid not in ids:
            ids.append(cid)
            s["targets"] = ids
            save(uid)
            await event.respond(f"✅ چت `{cid}` به تبچی اضافه شد. ({len(ids)} هدف)")
        else:
            await event.respond(f"ℹ️ از قبل تو لیست بود. ({len(ids)} هدف)")
        return

    if sub == "حذف":
        cid = int(event.chat_id)
        ids = _as_ids(s["targets"])
        if cid in ids:
            ids.remove(cid)
            s["targets"] = ids
            save(uid)
            await event.respond(f"✅ چت `{cid}` حذف شد. ({len(ids)} هدف)")
        else:
            await event.respond("⚠️ این چت تو لیست تبچی نیست.")
        return

    if sub == "لیست":
        ids = _as_ids(s["targets"])
        if not ids:
            await event.respond("📭 لیست تبچی خالیه. داخل گروه بزن: `.تبچی افزودن`")
        else:
            lines = "\n".join(f"• `{i}`" for i in ids)
            await event.respond(f"📣 **هدف‌های تبچی ({len(ids)}):**\n{lines}")
        return

    if sub in ("تاخیر", "تأخیر", "delay"):
        try:
            sec = int(convert_persian_digits(body or "8"))
        except ValueError:
            await event.respond("⚠️ عدد بده. مثال: `.تبچی تاخیر 10`")
            return
        sec = max(3, min(sec, 300))
        s["delay"] = sec
        save(uid)
        await event.respond(f"✅ فاصله ارسال: **{sec}** ثانیه")
        return

    if sub in ("توقف", "stop", "خاموش"):
        was = stop(uid)
        await event.respond("🛑 تبچی متوقف شد." if was else "ℹ️ تبچی در حال اجرا نبود.")
        return

    if sub in ("وضعیت", "status"):
        ids = _as_ids(s["targets"])
        st = "🟢 در حال ارسال" if s.get("running") else "🔴 متوقف"
        await event.respond(
            f"📣 **وضعیت تبچی**\n"
            f"• وضعیت: {st}\n"
            f"• تعداد هدف: {len(ids)}\n"
            f"• تاخیر: {s.get('delay', 8)} ثانیه"
        )
        return

    if sub in ("ارسال", "start", "بنر"):
        banner = body
        if not banner and event.is_reply:
            r = await event.get_reply_message()
            banner = (r.raw_text if r else "") or ""
        if not banner:
            await event.respond("⚠️ متن بنر را بعد از دستور بنویس یا روی پیام ریپلای کن.\nمثال: `.تبچی ارسال سلام به همه`")
            return
        ids = _as_ids(s["targets"])
        if not ids:
            await event.respond("⚠️ لیست هدف خالیه. اول داخل گروه‌ها `.تبچی افزودن` بزن.")
            return
        if s.get("running"):
            await event.respond("⚠️ تبچی در حال اجراست. اول `.تبچی توقف` بزن.")
            return
        await event.respond(f"🚀 ارسال به {len(ids)} چت شروع شد (هر {s.get('delay', 8)} ثانیه)...")
        task = asyncio.create_task(_run_broadcast(client, uid, banner))
        _tasks[uid] = task
        return

    await event.respond("⚠️ زیر‌دستور نامعتبر. `.تبچی راهنما` را ببین.")


def attach(client, uid: int):
    # no background listeners required; commands are handled via main
    _attached.add(id(client))
