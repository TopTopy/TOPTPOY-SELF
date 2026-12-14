# -*- coding: utf-8 -*-
"""🎛 پنل شیشه‌ای کاربران (Inline Panel)"""
import asyncio
import time
import json
from telethon import events, Button
from telethon.errors import MessageNotModifiedError

from modules.utils import load_json_setting, save_json_setting
from modules import edit_guard
from modules.show import get_show_mode, set_show_mode
from modules.clock import (
    start as clock_start, stop as clock_stop, is_active as clock_is_active,
    get_font as clock_get_font, set_font as clock_set_font, FONT_NAMES as CLOCK_FONT_NAMES,
)
from modules.automeow import (
    get_meow_config, get_chat_meow_mode, set_chat_meow_mode,
    start_automeow, stop_automeow, start_automeow_schedule,
)
from modules.autofish import (
    get_fish_cfg, get_chat_fish_mode, set_chat_fish_mode,
    start_autofish, stop_autofish, start_autofish_schedule,
)
from modules.autofridge import (
    get_fridge_cfg, get_chat_fridge_mode, set_chat_fridge_mode,
    start_autofridge, stop_autofridge, start_autofridge_schedule,
)
from modules.autocatch import get_catch_cfg, set_catch_cfg
from modules import extras

PREFIX = "up"
user_panel_prompts = {}
GROUPS_PER_PAGE = 8
DIALOG_CACHE_TTL = 300
MEOW_SCHEDULE_COUNT = 30
PANEL_TITLE = "🎛 **پنل مدیریت**"

KIND_NAMES = {
    "m": "🐱 میو خودکار", "f": "🐟 ماهی‌گیری", "r": "🧊 یخچال خودکار",
    "c": "🐾 گرفتن خودکار گربه",
    "x": "📢 واکنش خودکار کانال", "w": "👋 خوش‌آمدگویی",
}
KIND_CATEGORY = {"m": "gm", "f": "gm", "r": "gm", "c": "gm", "y": "gm", "n": "gm", "x": "au", "w": "sc"}

CATEGORIES = {
    "ap": ("🎨", "ظاهر", "ظاهر پروفایل و ساعت‌ها"),
    "au": ("🤖", "خودکارسازی", "کارهایی که خودش انجام می‌شه"),
    "gm": ("🎮", "بازی‌ها", "ابزارهای ربات میویی"),
    "sc": ("🛡", "نظارت و امنیت", "حفاظت از پیوی و گروه‌ها"),
    "tl": ("🧰", "ابزارها", "ابزارهای کوچیک و تنظیمات"),
}
CATEGORY_ORDER = ["ap", "au", "gm", "sc", "tl"]

_dialog_cache = {}

def _cb(owner, cmd, a="", b="", ctx=0) -> bytes:
    raw = f"{PREFIX}|{owner}|{cmd}|{a}|{b}|{ctx}".encode("utf-8")
    if len(raw) > 64:
        raise ValueError(f"callback_data too long ({len(raw)})")
    return raw

def _mark(flag: bool) -> str:
    return "✅" if flag else "❌"

def _prefs(uid: int) -> dict:
    defaults = {"meow_mode": "instant", "fish_action": "feed", "fish_mode": "instant", "fridge_action": "sell", "fridge_mode": "instant"}
    saved = load_json_setting(f"panel_{uid}.json", default={"_": 1})
    if isinstance(saved, dict):
        defaults.update({k: v for k, v in saved.items() if k in defaults})
    return defaults

def _set_pref(uid: int, key: str, value: str):
    saved = load_json_setting(f"panel_{uid}.json", default={"_": 1})
    if not isinstance(saved, dict): saved = {}
    saved[key] = value
    save_json_setting(f"panel_{uid}.json", saved)

def _back(owner, cat, ctx):
    if cat == "acc":
        return Button.inline("🔙 بازگشت", _cb(owner, "acc", "", "", ctx))
    return Button.inline("🔙 بازگشت", _cb(owner, "cg", cat, "", ctx))

def meow_active_chats(uid: int) -> list:
    modes = get_meow_config(uid).get("modes", {})
    return [c for c in modes if get_chat_meow_mode(uid, c)[0] in ("instant", "schedule")]

def _mode_keys(cfg: dict) -> set:
    modes = cfg.get("modes") if isinstance(cfg.get("modes"), dict) else {}
    return set(modes.keys()) | {k for k in cfg.keys() if k != "modes"}

def fish_active_chats(uid: int) -> list:
    return [c for c in _mode_keys(get_fish_cfg(uid)) if get_chat_fish_mode(uid, c).get("active")]

def fridge_active_chats(uid: int) -> list:
    return [c for c in _mode_keys(get_fridge_cfg(uid)) if get_chat_fridge_mode(uid, c).get("active")]

def catch_active_chats(uid: int) -> list:
    return [c for c, d in get_catch_cfg(uid).items() if isinstance(d, dict) and d.get("status")]

_LAST_PANEL_GIF = {}


async def _edit(ev, text: str, kb, bot=None, media_key=None, media=None):
    """ویرایش پنل. گیف مدیریت سلف جدا از دو گیف ولکام است."""
    if media is None and media_key and media_key not in ("welcome", "welcome2"):
        try:
            from modules.anime_media import media_for_send
            media = await media_for_send(media_key)
        except Exception as e:
            print(f"[!] [USERPANEL] GIF lookup: {type(e).__name__}: {e}")
            media = None
    status, info = await edit_guard.edit_callback(
        ev, text, buttons=kb, file=media, link_preview=False, tag="userpanel")
    if status == edit_guard.ERROR and media is not None:
        status, info = await edit_guard.edit_callback(
            ev, text, buttons=kb, file=None, link_preview=False, tag="userpanel")
    if status == edit_guard.ERROR:
        print(f"[!] [USERPANEL] edit error: {type(info).__name__}: {info}")
    return status, info

def register_user_panel(bot, get_client, can_access):
    @bot.on(events.InlineQuery)
    async def _inline_handler(ev):
        try:
            owner = ev.sender_id
            client = get_client(owner)
            if not client or not can_access(owner):
                await ev.answer([], cache_time=0, private=True, switch_pm="🔐 اول توی ربات وارد حسابت شو", switch_pm_param="start")
                return
            q = (ev.text or "").strip()
            try: ctx = int(q)
            except ValueError: ctx = 0
            from modules import ltmpanel
            await ltmpanel.prefetch(client, getattr(client, "uid", owner))
            text, kb = ltmpanel.build_main(owner, getattr(client, "uid", owner), ctx)
            from modules.anime_media import media_for_send
            # اگر فایل GIF قبلاً توسط ربات آپلود شده، از ارجاع تلگرام استفاده کن؛
            # در غیر این صورت فایل محلی فقط برای اولین بار آپلود می‌شود.
            media = await media_for_send("welcome")
            result = await ltmpanel.make_result(ev, text, kb, media=media)
            try:
                await ev.answer([result], cache_time=0, private=True)
            except Exception as e:
                print(f"[!] [USERPANEL] inline answer error: {e}")
        except Exception as e:
            print(f"[!] [USERPANEL] inline handler error: {type(e).__name__}: {e}")

    @bot.on(events.CallbackQuery(pattern=rb"^up\|"))
    async def _callback_handler(ev):
        try:
            parts = ev.data.decode("utf-8").split("|")
            if len(parts) < 6: return await ev.answer("⚠️ دکمه نامعتبره.", alert=True)
            _, owner_s, cmd, a, b, ctx_s = parts[:6]
            owner = int(owner_s)
            ctx = int(ctx_s or 0)
            
            if ev.sender_id != owner: return await ev.answer("❌ این پنل مال شما نیست.", alert=True)
            if cmd == "noop": return await ev.answer()
            if cmd == "cl":
                sender = await ev.get_sender()
                name = " ".join(filter(None, [getattr(sender, "first_name", None),
                                              getattr(sender, "last_name", None)])) or str(owner)
                name = name.replace("*", "").replace("[", "").replace("`", "")
                await _edit(ev, f"**پنل توسط ( {name} ) بسته شد**", None)
                return await ev.answer()
                
            client = get_client(owner)
            if not client or not can_access(owner):
                return await ev.answer("⛔ سشن شما فعال نیست یا اشتراکتون تموم شده.", alert=True)
                
            uid = getattr(client, "uid", owner)
            from modules import ltmpanel
            await ltmpanel.prefetch(client, uid)

            # قابلیت‌های نمایشی (پینگ، لیست ها و ...) با همان لمس اول اجرا می‌شوند
            if cmd == "desc" and ltmpanel.FEATURES.get(a, {}).get("kind") == "run":
                cmd = "tog"

            # لیست‌ها، خواندن همه، فیک اکشن، فونت، بازنشانی و روشن/خاموش‌های جدید
            if await ltmpanel.handle(ev, client, owner, uid, cmd, a, b, ctx):
                return

            async def show(text, kb, toast=None, alert=False):
                from modules.anime_media import media_for_send, panel_media_key, remember_telegram_media
                key = panel_media_key(cmd, a, b)
                query = getattr(ev, "query", None)
                mid = getattr(query, "msg_id", None) if query is not None else None
                slot = (getattr(ev, "chat_id", None), mid or getattr(ev, "message_id", None))
                media = None
                if key and _LAST_PANEL_GIF.get(slot) != key:
                    media = await media_for_send(key)
                status, info = await _edit(ev, text, kb, bot=bot, media=media)
                if key and status == edit_guard.OK:
                    _LAST_PANEL_GIF[slot] = key
                    if media is not None:
                        remember_telegram_media(key, info)
                if status in (edit_guard.THROTTLED, edit_guard.FLOOD):
                    return await ev.answer()
                if toast is None: await ev.answer()
                else: await ev.answer(toast, alert=alert)

            if cmd == "sm":
                text, kb = ltmpanel.build_self_manager_menu(owner, uid, ctx, page=1)
                return await show(text, kb)
            if cmd == "ss":
                text, kb = ltmpanel.build_self_settings_menu(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "sp":
                try:
                    page = int(a or "1")
                except Exception:
                    page = 1
                text, kb = ltmpanel.build_self_manager_menu(owner, uid, ctx, page=page)
                return await show(text, kb)
            if cmd == "ax":
                text, kb = ltmpanel.build_action_submenu(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "rx":
                text, kb = ltmpanel.build_react_submenu(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "mg":
                text, kb = ltmpanel.build_meow_game_submenu(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "en":
                text, kb = ltmpanel.build_enemy_submenu(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "tl":
                text, kb = ltmpanel.build_tools_submenu(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "mk":
                text, kb = ltmpanel.build_shop_submenu(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "acc":
                text, kb = ltmpanel.build_account_page(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "cg":
                text, kb = ltmpanel.build_page(owner, uid, ctx, a)
                return await show(text, kb)
            if cmd == "mn":
                text, kb = ltmpanel.build_main(owner, uid, ctx)
                return await show(text, kb)
            if cmd == "desc":
                text, kb = ltmpanel.build_feature_page(owner, uid, ctx, a, b)
                return await show(text, kb)
            if cmd == "tog":
                feat_id, page = a, b
                msg = "✅ انجام شد."
                if feat_id == "ping":
                    t = time.perf_counter()
                    await client.get_me()
                    msg = f"📡 پینگ: {int((time.perf_counter() - t) * 1000)} ms"
                elif feat_id == "info":
                    msg = f"👤 نام: {getattr(client, 'first_name', '')}\n🆔 آیدی: `{uid}`"
                elif feat_id in ("online", "stay_online"):
                    val = await extras.toggle_flag(client, uid, "stay_online")
                    msg = f"آنلاین ماندن: {'روشن' if val else 'خاموش'}"
                elif feat_id == "antidelete":
                    val = await extras.toggle_flag(client, uid, "anti_delete")
                    msg = f"ضد حذف: {'روشن' if val else 'خاموش'}"
                elif feat_id == "antiedit":
                    val = await extras.toggle_flag(client, uid, "anti_edit")
                    msg = f"ضد ویرایش: {'روشن' if val else 'خاموش'}"
                elif feat_id == "pm_lock":
                    val = await extras.toggle_flag(client, uid, "pm_lock")
                    msg = f"قفل پیوی: {'روشن' if val else 'خاموش'}"
                elif feat_id == "autoreply":
                    val = await extras.toggle_flag(client, uid, "autoreply")
                    msg = f"پاسخ خودکار: {'روشن' if val else 'خاموش'}"
                elif feat_id == "secretary":
                    val = await extras.toggle_flag(client, uid, "secretary")
                    msg = f"منشی: {'روشن' if val else 'خاموش'}"
                elif feat_id == "clock":
                    if clock_is_active(uid):
                        await clock_stop(uid, client); msg = "⏰ ساعت خاموش شد"
                    else:
                        await clock_start(client, uid); msg = "⏰ ساعت روشن شد"
                elif feat_id == "meow":
                    mode, _ = get_chat_meow_mode(uid, str(ctx))
                    if mode in ["instant", "schedule"]:
                        set_chat_meow_mode(uid, str(ctx), "off")
                        await stop_automeow(client, ctx); msg = "🔴 میو خاموش شد"
                    else:
                        set_chat_meow_mode(uid, str(ctx), "instant")
                        await start_automeow(client, ctx); msg = "🟢 میو روشن شد"
                elif feat_id == "fish":
                    if get_chat_fish_mode(uid, str(ctx)).get("active"):
                        set_chat_fish_mode(uid, str(ctx), "feed", "off")
                        await stop_autofish(client, ctx); msg = "🔴 ماهیگیری خاموش شد"
                    else:
                        set_chat_fish_mode(uid, str(ctx), "feed", "instant")
                        await start_autofish(client, ctx); msg = "🟢 ماهیگیری روشن شد"
                elif feat_id == "catch":
                    cfg = get_catch_cfg(uid)
                    st = cfg.get(str(ctx), {}).get("status", False)
                    if str(ctx) not in cfg: cfg[str(ctx)] = {}
                    cfg[str(ctx)]["status"] = not st
                    set_catch_cfg(uid, cfg)
                    msg = f"نجات خودکار: {'روشن' if not st else 'خاموش'}"

                elif feat_id == "calc":
                    user_panel_prompts[owner] = {"type": "calc"}
                    try: await bot.send_message(owner, "🧮 **محاسبات**\n\nعبارت ریاضی خود را بفرستید:")
                    except: pass
                    msg = "به پیوی ربات بروید."
                
                text, kb = ltmpanel.build_feature_page(owner, uid, ctx, feat_id, page)
                return await show(text, kb, msg)

            await ev.answer("⚠️ دستور ناشناخته", alert=True)
        except Exception as e:
            print(f"[!] [USERPANEL] callback error: {type(e).__name__}: {e}")
            try: await ev.answer(f"❌ خطا: {str(e)[:150]}", alert=True)
            except: pass

try:
    from modules import ltmpanel as _ltm
    _ltm.apply()
except Exception as _e:
    print(f"[!] [LTMPANEL] apply error: {_e}")


def build_panel(owner: int, client, ctx: int = 0):
    uid = getattr(client, "uid", owner)
    from modules import ltmpanel
    return ltmpanel.build_main(owner, uid, ctx)
