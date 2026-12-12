# -*- coding: utf-8 -*-
"""ارسال تکرارشونده‌ی متن در همان چت، با حداقل فاصله‌ی ایمن."""
import asyncio
import time
from modules.utils import load_json_setting, save_json_setting, convert_persian_digits

MIN_INTERVAL_MINUTES = 10
MAX_INTERVAL_MINUTES = 10080  # یک هفته
MAX_TEXT_LENGTH = 3500
_tasks = {}


def _load(uid: int) -> dict:
    data = load_json_setting(f"self_repeat_{uid}.json", default={})
    return data if isinstance(data, dict) else {}


def _save(uid: int, data: dict) -> None:
    save_json_setting(f"self_repeat_{uid}.json", data)


async def _repeat_loop(client, uid: int, chat_id: int):
    key = (uid, int(chat_id))
    try:
        while True:
            cfg = _load(uid)
            item = cfg.get(str(chat_id))
            if not isinstance(item, dict) or not item.get("enabled"):
                return

            interval = int(item.get("interval", MIN_INTERVAL_MINUTES))
            text = str(item.get("text", ""))
            if interval < MIN_INTERVAL_MINUTES or not text:
                cfg.pop(str(chat_id), None)
                _save(uid, cfg)
                return

            due_at = float(item.get("next_at", time.time() + interval * 60))
            await asyncio.sleep(max(0, due_at - time.time()))

            # دوباره وضعیت را بخوان تا خاموش‌کردن در زمان انتظار فوراً اعمال شود.
            cfg = _load(uid)
            item = cfg.get(str(chat_id))
            if not isinstance(item, dict) or not item.get("enabled"):
                return

            try:
                await client.send_message(chat_id, str(item["text"]))
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                print(f"[SELF-REPEAT] send failed in {chat_id}: {type(exc).__name__}: {exc}")
                # در خطا پشت‌سرهم تلاش نمی‌کند؛ نوبت بعدی پس از همان فاصله است.

            cfg = _load(uid)
            item = cfg.get(str(chat_id))
            if not isinstance(item, dict) or not item.get("enabled"):
                return
            item["next_at"] = time.time() + int(item["interval"]) * 60
            cfg[str(chat_id)] = item
            _save(uid, cfg)
    except asyncio.CancelledError:
        raise
    finally:
        current = _tasks.get(key)
        if current is asyncio.current_task():
            _tasks.pop(key, None)


def _launch(client, uid: int, chat_id: int):
    key = (uid, int(chat_id))
    old = _tasks.get(key)
    if old and not old.done():
        old.cancel()
    _tasks[key] = asyncio.create_task(_repeat_loop(client, uid, int(chat_id)))


async def handle_self_repeat_command(ev):
    """Syntax: .سلف <minutes> <message> | .سلف خاموش"""
    client = ev.client
    uid = getattr(client, "uid", None) or (await client.get_me()).id
    if ev.sender_id != uid:
        return

    raw = convert_persian_digits((ev.raw_text or "").strip())
    parts = raw.split(maxsplit=2)
    if len(parts) == 1 or (len(parts) > 1 and parts[1].lower() in {"help", "راهنما"}):
        await ev.edit(
            "🔁 **ارسال تکراری در همین چت**\n\n"
            "شروع: `.سلف 10 جیک`\n"
            "متن و فاصله‌ی زمانی دلخواه‌اند.\n"
            f"حداقل فاصله: {MIN_INTERVAL_MINUTES} دقیقه؛ حداکثر: ۷ روز.\n"
            "خاموش‌کردن در همین چت: `.سلف خاموش`"
        )
        return

    cfg = _load(uid)
    chat_key = str(ev.chat_id)
    action = parts[1].strip().lower()
    if action in {"خاموش", "off", "stop", "disable"}:
        cfg.pop(chat_key, None)
        _save(uid, cfg)
        task = _tasks.pop((uid, int(ev.chat_id)), None)
        if task and not task.done():
            task.cancel()
        await ev.edit("🔴 ارسال تکراری در این چت خاموش شد.")
        return

    if len(parts) < 3:
        await ev.edit("⚠️ قالب درست: `.سلف 10 جیک`\nبرای خاموش‌کردن: `.سلف خاموش`")
        return

    try:
        minutes = int(parts[1])
    except ValueError:
        await ev.edit("⚠️ فاصله باید عدد صحیح برحسب دقیقه باشد. مثال: `.سلف 10 جیک`")
        return

    message = parts[2].strip()
    if not MIN_INTERVAL_MINUTES <= minutes <= MAX_INTERVAL_MINUTES:
        await ev.edit(f"⚠️ فاصله باید بین {MIN_INTERVAL_MINUTES} دقیقه تا ۷ روز باشد.")
        return
    if not message or len(message) > MAX_TEXT_LENGTH:
        await ev.edit(f"⚠️ متن پیام باید بین ۱ تا {MAX_TEXT_LENGTH} نویسه باشد.")
        return

    cfg[chat_key] = {
        "enabled": True,
        "interval": minutes,
        "text": message,
        "next_at": time.time() + minutes * 60,
    }
    _save(uid, cfg)
    _launch(client, uid, int(ev.chat_id))
    await ev.edit(
        "✅ **ارسال تکراری فعال شد.**\n"
        f"⏱ فاصله: هر {minutes} دقیقه\n"
        f"💬 متن: {message}\n\n"
        "برای توقف فقط در همین چت بفرست: `.سلف خاموش`"
    )


async def resume_self_repeat(client):
    """Resume saved schedules after the selfbot reconnects; no catch-up bursts."""
    uid = getattr(client, "uid", None) or (await client.get_me()).id
    cfg = _load(uid)
    now = time.time()
    changed = False
    for chat_key, item in list(cfg.items()):
        if not isinstance(item, dict) or not item.get("enabled"):
            cfg.pop(chat_key, None)
            changed = True
            continue
        try:
            chat_id = int(chat_key)
            interval = int(item.get("interval", MIN_INTERVAL_MINUTES))
            text = str(item.get("text", ""))
            if interval < MIN_INTERVAL_MINUTES or interval > MAX_INTERVAL_MINUTES or not text:
                cfg.pop(chat_key, None)
                changed = True
                continue
            # اگر برنامه خاموش بوده، پیام‌های عقب‌افتاده را یک‌جا نمی‌فرستد.
            if float(item.get("next_at", 0)) <= now:
                item["next_at"] = now + interval * 60
                cfg[chat_key] = item
                changed = True
            _launch(client, uid, chat_id)
        except (TypeError, ValueError):
            cfg.pop(chat_key, None)
            changed = True
    if changed:
        _save(uid, cfg)
