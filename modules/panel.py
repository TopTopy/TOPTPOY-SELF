# -*- coding: utf-8 -*-
"""پنل متنی تک‌سشن؛ در حالت مولتی‌سشن پنل شیشه‌ای modules.userpanel استفاده می‌شود.

اکانت کاربری تلگرام نمی‌تواند پیام دارای Inline Keyboard مثل ربات بفرستد؛
بنابراین این پنل با دستورهای کوتاه متنی کار می‌کند و بدون ربات واسط هم در دسترس است.
"""

PAGES = {
    "1": ("🌐 عمومی", [
        ("clock", "⏰ ساعت نام", "روشن/خاموش: .پنل on clock"),
        ("bio_clock", "📝 ساعت بایو", "روشن/خاموش: .پنل on bio_clock"),
        ("show", "👁 حالت مخفی", "تغییر وضعیت: .پنل on show"),
        ("info", "👤 اطلاعات حساب", "نمایش: .پنل info"),
    ]),
    "2": ("🤖 خودکار", [
        ("autoreply", "💬 پاسخ خودکار", "روشن/خاموش: .پنل on autoreply"),
        ("secretary", "🧑‍💼 منشی", "روشن/خاموش: .پنل on secretary"),
        ("stay_online", "🟢 آنلاین ماندن", "روشن/خاموش: .پنل on stay_online"),
        ("react_chat", "😊 واکنش پیوی", "روشن/خاموش: .پنل on react_chat"),
        ("self_repeat", "🔁 تکرار پیام", "نمونه: .سلف 10 سلام | توقف: .سلف خاموش"),
        ("read_all", "📖 خواندن همه", "اجرا: .پنل readall"),
        ("fake_action", "🎭 فیک اکشن", "نمونه: .اکشن تایپ 5 یا .اکشن ویس 10"),
        ("first_comment", "💬 کامنت اول", "روشن/خاموش: .پنل on first_comment | مدیریت: .کامنتاول"),
        ("textmode", "✍️ حالت متن", "مثال: .حالت بولد | .حالت خاموش | .بولد سلام"),
        ("tabchi", "📣 تبچی", "مثال: .تبچی افزودن | .تبچی ارسال متن | .تبچی توقف"),
    ]),
    "3": ("🎮 بازی", [
        ("meow", "🐱 میو", "روشن/خاموش: .پنل on meow | زمان‌دار: .پنل meow schedule"),
        ("fish", "🐟 ماهی", "روشن/خاموش: .پنل on fish | تنظیم: .پنل fish feed|sell|fridge instant|schedule"),
        ("fridge", "🧊 یخچال", "روشن/خاموش: .پنل on fridge | تنظیم: .پنل fridge sell|feed instant|schedule"),
        ("catch", "🐈 نجات گربه", "روشن/خاموش: .پنل on catch"),
        ("autobat", "🦇 شکار خفاش", "روشن/خاموش: .پنل on autobat"),
    ]),
    "4": ("🛡 امنیت و ظاهر", [
        ("anti_delete", "🗑 ضد حذف", "روشن/خاموش: .پنل on anti_delete"),
        ("anti_edit", "✏️ ضد ویرایش", "روشن/خاموش: .پنل on anti_edit"),
        ("pm_lock", "🔒 قفل پیوی", "روشن/خاموش: .پنل on pm_lock"),
        ("word_filter", "🚫 فیلتر کلمات", "روشن/خاموش: .پنل on word_filter | مدیریت: .فیلتر"),
        ("force_join", "📣 عضویت اجباری", "روشن/خاموش: .پنل on force_join | مدیریت: .عضویت"),
        ("anti_login", "🔐 آنتی‌لاگین", "روشن/خاموش: .پنل on anti_login"),
        ("react_channels", "📢 واکنش کانال", "افزودن/حذف همین کانال: .پنل on react_channels / .پنل off react_channels"),
        ("welcome", "👋 خوش‌آمدگویی", "افزودن/حذف همین گروه: .پنل on welcome / .پنل off welcome"),
    ]),
}


def _prefs(uid):
    """همان تنظیمات پیش‌فرض ماهی/یخچال که پنل شیشه‌ای هم استفاده می‌کند (panel_<uid>.json)."""
    from modules.utils import load_json_setting
    defaults = {"meow_mode": "instant", "fish_action": "feed", "fish_mode": "instant",
                "fridge_action": "sell", "fridge_mode": "instant"}
    saved = load_json_setting(f"panel_{uid}.json", default={"_": 1})
    if isinstance(saved, dict):
        defaults.update({k: v for k, v in saved.items() if k in defaults})
    return defaults


def _save_pref(uid, **kv):
    from modules.utils import load_json_setting, save_json_setting
    saved = load_json_setting(f"panel_{uid}.json", default={"_": 1})
    if not isinstance(saved, dict):
        saved = {}
    saved.update(kv)
    save_json_setting(f"panel_{uid}.json", saved)


def _uid(client):
    return getattr(client, "uid", None)


def _root_text():
    return (
        "👑 **MeowAce — پنل تک‌سشن**\n\n"
        "این پنل بدون ربات واسط کار می‌کند. برای ورود به هر بخش، دستور زیر را بفرست:\n\n"
        "`.پنل 1`  🌐 عمومی\n"
        "`.پنل 2`  🤖 خودکار\n"
        "`.پنل 3`  🎮 بازی\n"
        "`.پنل 4`  🛡 امنیت و ظاهر\n\n"
        "برای روشن/خاموش‌کردن قابلیت‌ها: `.پنل on نام_قابلیت`\n"
        "برای راهنمای هر قابلیت، شماره بخش را باز کن."
    )


def _page_text(page):
    title, items = PAGES[page]
    lines = [f"👑 **MeowAce — {title}**", ""]
    for key, label, help_text in items:
        lines.append(f"{label} (`{key}`)")
        lines.append(f"  ↳ {help_text}")
    lines += ["", "بازگشت: `.پنل`", "روشن/خاموش: `.پنل on نام_قابلیت`"]
    return "\n".join(lines)


async def _toggle(client, uid, chat_id, key):
    if key in ("meow", "fish", "fridge", "catch", "autobat"):
        if key == "meow":
            from modules.automeow import get_chat_meow_mode, set_chat_meow_mode, start_automeow, stop_automeow
            mode, _ = get_chat_meow_mode(uid, str(chat_id))
            if mode in ("instant", "schedule"):
                set_chat_meow_mode(uid, str(chat_id), "off")
                await stop_automeow(client, chat_id, clear_scheduled=True)
                return False
            set_chat_meow_mode(uid, str(chat_id), "instant", 1)
            await start_automeow(client, chat_id)
            return True
        if key == "fish":
            from modules.autofish import get_chat_fish_mode, set_chat_fish_mode, start_autofish, stop_autofish
            current = get_chat_fish_mode(uid, str(chat_id))
            if current.get("active"):
                set_chat_fish_mode(uid, str(chat_id), "feed", "off")
                await stop_autofish(client, chat_id, clear_scheduled=True)
                return False
            p = _prefs(uid)
            set_chat_fish_mode(uid, str(chat_id), p["fish_action"], p["fish_mode"], 1)
            await stop_autofish(client, chat_id, clear_scheduled=True)
            if p["fish_mode"] == "schedule":
                import asyncio
                from modules.autofish import start_autofish_schedule
                asyncio.create_task(start_autofish_schedule(client, chat_id))
            else:
                await start_autofish(client, chat_id)
            return True
        if key == "fridge":
            from modules.autofridge import get_chat_fridge_mode, set_chat_fridge_mode, start_autofridge, stop_autofridge
            current = get_chat_fridge_mode(uid, str(chat_id))
            if current.get("active"):
                set_chat_fridge_mode(uid, str(chat_id), "sell", "off")
                await stop_autofridge(client, chat_id, clear_scheduled=True)
                return False
            p = _prefs(uid)
            set_chat_fridge_mode(uid, str(chat_id), p["fridge_action"], p["fridge_mode"], 1)
            await stop_autofridge(client, chat_id, clear_scheduled=True)
            if p["fridge_mode"] == "schedule":
                import asyncio
                from modules.autofridge import start_autofridge_schedule
                asyncio.create_task(start_autofridge_schedule(client, chat_id))
            else:
                await start_autofridge(client, chat_id)
            return True
        if key == "catch":
            from modules.autocatch import get_catch_cfg, set_catch_cfg
            cfg = get_catch_cfg(uid)
            item = cfg.setdefault(str(chat_id), {})
            item["status"] = not bool(item.get("status"))
            set_catch_cfg(uid, cfg)
            return item["status"]
        if key == "autobat":
            from modules.autobat import get_bat_cfg, set_bat_cfg
            cfg = get_bat_cfg(uid)
            item = cfg.setdefault(str(chat_id), {"delay": 1})
            item["status"] = not bool(item.get("status"))
            set_bat_cfg(uid, cfg)
            return item["status"]

    if key == "show":
        from modules.show import get_show_mode, set_show_mode
        new_hidden = get_show_mode(uid)
        set_show_mode(uid, not new_hidden)
        return new_hidden
    if key == "clock":
        from modules.clock import is_active, start, stop
        if is_active(uid):
            await stop(uid, client)
            return False
        await start(client, uid)
        return True

    from modules import extras
    if key in ("react_channels", "welcome"):
        list_key = "react_channels" if key == "react_channels" else "welcome_chats"
        return extras.toggle_chat_list(uid, list_key, chat_id)
    if key in extras.FLAG_INFO:
        return await extras.toggle_flag(client, uid, key)
    raise ValueError("نام قابلیت معتبر نیست؛ ابتدا یکی از صفحه‌های پنل را باز کن.")


def _current_state(uid, chat_id, key):
    if key == "meow":
        from modules.automeow import get_chat_meow_mode
        return get_chat_meow_mode(uid, str(chat_id))[0] in ("instant", "schedule")
    if key == "fish":
        from modules.autofish import get_chat_fish_mode
        return bool(get_chat_fish_mode(uid, str(chat_id)).get("active"))
    if key == "fridge":
        from modules.autofridge import get_chat_fridge_mode
        return bool(get_chat_fridge_mode(uid, str(chat_id)).get("active"))
    if key == "catch":
        from modules.autocatch import get_catch_cfg
        return bool(get_catch_cfg(uid).get(str(chat_id), {}).get("status"))
    if key == "autobat":
        from modules.autobat import get_bat_cfg
        return bool(get_bat_cfg(uid).get(str(chat_id), {}).get("status"))
    if key == "show":
        from modules.show import get_show_mode
        return not get_show_mode(uid)
    if key == "clock":
        from modules.clock import is_active
        return is_active(uid)
    from modules import extras
    if key == "react_channels":
        return extras.chat_list_has(uid, "react_channels", chat_id)
    if key == "welcome":
        return extras.chat_list_has(uid, "welcome_chats", chat_id)
    return extras.flag_on(uid, key)


async def _configure_game(client, uid, chat_id, kind, action, mode):
    if mode not in ("instant", "schedule"):
        raise ValueError("حالت باید instant یا schedule باشد.")
    if kind == "meow":
        from modules.automeow import set_chat_meow_mode, stop_automeow, start_automeow, start_automeow_schedule
        await stop_automeow(client, chat_id, clear_scheduled=True)
        set_chat_meow_mode(uid, str(chat_id), mode, 1)
        if mode == "schedule":
            import asyncio
            asyncio.create_task(start_automeow_schedule(client, chat_id, target_count=1))
        else:
            await start_automeow(client, chat_id)
        return
    if kind == "fish":
        if action not in ("feed", "sell", "fridge"):
            raise ValueError("عملیات ماهی باید feed، sell یا fridge باشد.")
        from modules.autofish import set_chat_fish_mode, stop_autofish, start_autofish, start_autofish_schedule
        await stop_autofish(client, chat_id, clear_scheduled=True)
        set_chat_fish_mode(uid, str(chat_id), action, mode, 1)
        _save_pref(uid, fish_action=action, fish_mode=mode)
        if mode == "schedule":
            import asyncio
            asyncio.create_task(start_autofish_schedule(client, chat_id))
        else:
            await start_autofish(client, chat_id)
        return
    if kind == "fridge":
        if action not in ("feed", "sell"):
            raise ValueError("عملیات یخچال باید feed یا sell باشد.")
        from modules.autofridge import set_chat_fridge_mode, stop_autofridge, start_autofridge, start_autofridge_schedule
        await stop_autofridge(client, chat_id, clear_scheduled=True)
        set_chat_fridge_mode(uid, str(chat_id), action, mode, 1)
        _save_pref(uid, fridge_action=action, fridge_mode=mode)
        if mode == "schedule":
            import asyncio
            asyncio.create_task(start_autofridge_schedule(client, chat_id))
        else:
            await start_autofridge(client, chat_id)
        return
    raise ValueError("نوع قابلیت نامعتبر است.")


async def panel_command(event):
    """ورودی `.پنل` و زیر‌دستورهای متنی پنل تک‌سشن."""
    client = event.client
    uid = _uid(client)
    if not uid:
        uid = (await client.get_me()).id
        client.uid = uid
    if getattr(event, "sender_id", uid) != uid:
        return

    raw = (getattr(event, "raw_text", "") or "").strip()
    parts = raw.split()
    if len(parts) == 1:
        await event.edit(_root_text())
        return

    if parts[1] in PAGES and len(parts) == 2:
        await event.edit(_page_text(parts[1]))
        return

    if parts[1].lower() in ("meow", "fish", "fridge"):
        kind = parts[1].lower()
        try:
            if kind == "meow" and len(parts) == 3:
                await _configure_game(client, uid, event.chat_id, kind, "feed", parts[2].lower())
            elif kind in ("fish", "fridge") and len(parts) == 4:
                await _configure_game(client, uid, event.chat_id, kind, parts[2].lower(), parts[3].lower())
            else:
                raise ValueError("فرمت: `.پنل fish feed instant` یا `.پنل fridge sell schedule` یا `.پنل meow schedule`")
            await event.edit(f"✅ تنظیم {kind} برای این چت ذخیره و اجرا شد.\nبازگشت: `.پنل 3`")
        except Exception as exc:
            await event.edit(f"⚠️ {str(exc)[:180]}")
        return

    if parts[1].lower() == "readall":
        from modules.extras import read_all
        count = await read_all(client)
        await event.edit(f"📖 {count} چت به‌عنوان خوانده‌شده علامت خورد.\nبازگشت: `.پنل 2`")
        return

    if parts[1].lower() == "info":
        me = await client.get_me()
        await event.edit(
            "👤 **اطلاعات حساب**\n\n"
            f"نام: {getattr(me, 'first_name', '') or ''}\n"
            f"یوزرنیم: @{getattr(me, 'username', '') or 'ندارد'}\n"
            f"آیدی: `{uid}`\n"
            f"شماره: `{getattr(me, 'phone', '') or 'نامشخص'}`"
        )
        return

    if len(parts) >= 3 and parts[1].lower() in ("on", "off"):
        key = parts[2].lower()
        toggle_keys = {"clock", "bio_clock", "show", "autoreply", "secretary", "stay_online",
                       "react_chat", "meow", "fish", "fridge", "catch", "autobat",
                       "anti_delete", "anti_edit", "pm_lock", "react_channels", "welcome",
                       "word_filter", "force_join", "anti_login", "first_comment"}
        if key not in toggle_keys:
            await event.edit("⚠️ این گزینه کلید روشن/خاموش ندارد یا نام قابلیت معتبر نیست. از `.پنل` راهنمایش را ببین.")
            return
        # فرمان on/off به معنی تعیین وضعیت است؛ اگر وضعیت فعلی با خواسته برابر باشد دوباره toggle نکن.
        desired = parts[1].lower() == "on"
        try:
            current = _current_state(uid, event.chat_id, key)
            if key in ("stay_online", "bio_clock") and desired:
                from modules import extras
                if not extras.BG_LOOPS_ENABLED:
                    await event.edit(
                        "⚠️ این قابلیت در حالت کم‌مصرف غیرفعال است.\n"
                        "برای فعال‌سازی: `export ENABLE_BG_LOOPS=1` و اجرای دوباره‌ی ربات.\n\nبازگشت: `.پنل`")
                    return
            if current != desired:
                current = await _toggle(client, uid, event.chat_id, key)
            await event.edit(f"{'🟢 روشن' if current else '🔴 خاموش'} است: `{key}`\n\nبازگشت: `.پنل`")
        except Exception as exc:
            await event.edit(f"❌ اجرای تنظیم ناموفق بود: `{type(exc).__name__}: {str(exc)[:120]}`")
        return

    await event.edit("راهنما: `.پنل` برای منوی اصلی، `.پنل 1` تا `.پنل 4` برای بخش‌ها.")


async def panel_callback(event):
    """در پنل تک‌سشن دکمه شیشه‌ای استفاده نمی‌شود؛ فقط پاسخ امن به callbackهای قدیمی."""
    try:
        await event.answer("پنل تک‌سشن متنی است؛ دستور `.پنل` را بفرست.", alert=True)
    except Exception:
        pass
