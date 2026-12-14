import asyncio
import json
import os
import re
import sys
import time
import traceback
import weakref
import uuid
from pathlib import Path

from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession
from telethon.tl.types import MessageMediaContact
from telethon.errors import (
    SessionPasswordNeededError,
    PhoneCodeInvalidError,
    PhoneCodeExpiredError,
    PhoneNumberInvalidError,
    PasswordHashInvalidError,
    FloodWaitError,
    MessageIdInvalidError,
)

# ⚠️ این توابع باید فقط از multisession ایمپورت بشن (قبلاً نسخه‌های ناقص‌شون
# اینجا دوباره تعریف شده بود و باعث می‌شد کلاینت‌های فعال، پروکسی و قفل
# فایل داده بین دو ماژول جدا بشن).
from multisession import (
    load_bot_config, save_bot_config,
    load_bot_data, save_bot_data,
    get_bot_data_lock,
    is_admin, can_user_access,
    start_user_client, stop_user_client,
    get_session_filepath, active_user_clients,
    ensure_environment_directories,
    resume_all_sessions, subscription_monitor_loop,
    set_panel_bot_username, get_owner_api,
    set_bot_loop, user_has_stored_session,
)
from modules import edit_guard
from modules.utils import load_json_setting, save_json_setting, convert_persian_digits
from modules.proxy import get_proxy_kwargs
from modules.info import get_info_text_and_entity
from modules.userpanel import register_user_panel, build_panel, user_panel_prompts
from modules.extras import safe_eval, format_number
from modules.anime_media import (
    get_media as get_anime_media,
    media_for_send,
    remember_telegram_media,
    reset_failures as reset_gif_failures,
    note_upload_flood,
)


def _note_media_flood(exc) -> None:
    """هر FloodWait مربوط به مدیا را به cooldown سراسری وصل کن تا آپلود تکراری نشود."""
    try:
        from telethon.errors import FloodWaitError
        secs = None
        if isinstance(exc, FloodWaitError):
            secs = getattr(exc, "seconds", None)
        msg = str(exc)
        if secs is None and ("FloodWait" in type(exc).__name__ or "wait of" in msg or "A wait of" in msg):
            import re
            m = re.search(r"(\d+)\s*seconds?", msg)
            secs = int(m.group(1)) if m else 300
        if secs is not None:
            note_upload_flood(secs)
    except Exception:
        pass

# وضعیت‌های مشترک ربات مدیریت
user_login_states = {}
user_admin_states = {}
last_code_request_time = {}
bot_client_instance = None


# پیام‌های تازه‌ی ربات: پیام قبلی ربات برای همان کاربر پاک می‌شود و پیام جدید ارسال می‌گردد.
_last_bot_message_ids = {}
# چند رویداد هم‌زمان (مثلاً callback و پاسخ ورود) ممکن است برای یک کاربر پیام تازه بسازند.
# قفل per-user مانع می‌شود دو فراخوانی هم‌زمان هر دو پیام قبلی را بخوانند و پیام یتیم باقی بگذارند.
_fresh_message_locks = weakref.WeakValueDictionary()

def _fresh_message_lock(user_id):
    lock = _fresh_message_locks.get(user_id)
    if lock is None:
        lock = asyncio.Lock()
        _fresh_message_locks[user_id] = lock
    return lock

async def send_fresh_user_message(bot, user_id, text, **kwargs):
    """پیام قبلی ربات را به‌صورت سریالی جایگزین می‌کند.

    با file=... می‌تواند رسانه را هم با همان سیاست جایگزینی ارسال کند.
    درخواست‌های هم‌زمان یک کاربر پشت سر هم اجرا می‌شوند تا پیام یتیم باقی نماند.
    """
    async with _fresh_message_lock(user_id):
        old_id = _last_bot_message_ids.get(user_id)
        if old_id:
            try:
                await bot.delete_messages(user_id, old_id)
            except Exception:
                pass
        media = kwargs.pop("file", None)
        if media is not None:
            msg = await bot.send_file(user_id, media, caption=text, **kwargs)
        else:
            msg = await bot.send_message(user_id, text, **kwargs)
        _last_bot_message_ids[user_id] = msg.id
        # Keep the in-memory message tracker bounded for long-running public bots.
        while len(_last_bot_message_ids) > 10000:
            oldest_user = next(iter(_last_bot_message_ids))
            if oldest_user == user_id and len(_last_bot_message_ids) == 1:
                break
            _last_bot_message_ids.pop(oldest_user, None)
        return msg

async def _drop_reply_keyboard(bot, user_id):
    # کیبورد «ارسال شماره من» با پیام inline پاک نمی‌شه؛ یه پیام موقت با Button.clear می‌فرستیم و حذفش می‌کنیم
    try:
        tmp = await bot.send_message(user_id, "⌨️", buttons=Button.clear())
        await bot.delete_messages(user_id, tmp.id)
    except Exception:
        pass

async def _answer_quietly(ev, text=None):
    try:
        if text:
            await ev.answer(text[:200])
        else:
            await ev.answer()
    except Exception:
        pass


async def replace_callback_message(ev, bot, text, **kwargs):
    """ویرایش پیام کلیک‌شده.

    - موفق/بدون تغییر: پیام همان‌جا به‌روز می‌شود.
    - FloodWait یا ویرایش در حال انتظار: هیچ ویرایش، حذف یا ارسال جدیدی انجام نمی‌شود (جلوگیری از پیام تکراری).
    - پیام حذف‌شده/نامعتبر: بدون تلاش برای حذف، فقط ارسال پیام تازه.
    - خطای دیگر: لاگ می‌شود و به‌عنوان پیام تازه ارسال می‌شود.
    """
    media = kwargs.pop("file", None)
    buttons = kwargs.pop("buttons", None)
    link_preview = kwargs.pop("link_preview", False)

    status, info = await edit_guard.edit_callback(
        ev, text, buttons=buttons, file=media, link_preview=link_preview, tag="bot", **kwargs)
    if status == edit_guard.OK:
        _remember_msg_id(ev, info)
        await _answer_quietly(ev)
        return info
    if status == edit_guard.UNCHANGED:
        await _answer_quietly(ev)
        return None
    if status in (edit_guard.THROTTLED, edit_guard.FLOOD):
        try:
            await ev.answer(edit_guard.wait_notice(info))
        except Exception:
            pass
        return None

    # status == ERROR
    if not isinstance(info, MessageIdInvalidError):
        print(f"[!] [BOT] edit failed ({type(info).__name__}): {info}")
        try:
            await ev.delete()
        except Exception:
            pass
    try:
        if media is not None:
            msg = await bot.send_file(ev.chat_id, media, caption=text, buttons=buttons)
        else:
            msg = await bot.send_message(ev.chat_id, text, buttons=buttons, link_preview=link_preview, **kwargs)
    except FloodWaitError:
        await _answer_quietly(ev)
        return None
    _remember_msg_id(ev, msg)
    await _answer_quietly(ev)
    return msg


def _remember_msg_id(ev, msg) -> None:
    mid = getattr(msg, "id", None) or getattr(ev, "message_id", None)
    if mid:
        _last_bot_message_ids[ev.sender_id] = mid


def _login_session_sidecars(prefix: str):
    """Return a temporary Telethon session file and its SQLite sidecars."""
    session_path = Path(prefix + ".session")
    return (session_path, Path(str(session_path) + "-journal"),
            Path(str(session_path) + "-wal"), Path(str(session_path) + "-shm"))


def _remove_login_session_files(prefix: str) -> None:
    for path in _login_session_sidecars(prefix):
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            print(f"[LOGIN] Could not remove temporary session file {path.name}: {type(exc).__name__}")


def _promote_login_session(user_id: int, state: dict):
    """Promote a successfully authenticated temporary session, preserving the old one for rollback."""
    prefix = state.get("login_session_prefix")
    if not prefix:
        return None
    source = Path(prefix + ".session")
    destination = Path(get_session_filepath(user_id))
    if not source.is_file():
        raise FileNotFoundError("فایل سشن موقت پس از ورود پیدا نشد.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    backup = None
    if destination.exists():
        backup = destination.with_name(
            f"{destination.name}.backup-{uuid.uuid4().hex}"
        )
        os.replace(destination, backup)
    try:
        os.replace(source, destination)
    except Exception:
        if backup and backup.exists():
            os.replace(backup, destination)
        raise
    return backup


def _rollback_login_session(user_id: int, backup_path) -> None:
    destination = Path(get_session_filepath(user_id))
    try:
        destination.unlink(missing_ok=True)
    except OSError:
        pass
    if backup_path and Path(backup_path).exists():
        os.replace(backup_path, destination)


async def cleanup_user_login_state(user_id: int, remove_session: bool = True):
    """Disconnect a temporary MTProto client and optionally remove its staged session."""
    old_st = user_login_states.pop(user_id, None)
    if old_st and old_st.get("temp_client"):
        try:
            await old_st["temp_client"].disconnect()
        except Exception:
            pass
    if old_st and remove_session and old_st.get("login_session_prefix"):
        _remove_login_session_files(old_st["login_session_prefix"])
    return old_st

async def cleanup_expired_login_states(now: float | None = None):
    """Expire abandoned login steps (including ENTER_PHONE before a temp client exists)."""
    now = time.time() if now is None else now
    login_steps = {"ENTER_PHONE", "ENTER_OTP", "ENTER_2FA"}
    expired = [
        uid for uid, state in list(user_login_states.items())
        if state.get("step") in login_steps
        and now - state.get("created_at", 0) > 300
    ]
    for uid in expired:
        await cleanup_user_login_state(uid)
    return expired


async def login_state_janitor():
    """Periodically disconnect and clear abandoned login sessions after five minutes."""
    while True:
        try:
            await asyncio.sleep(60)
            now = time.time()
            await cleanup_expired_login_states(now)
            # Code-request timestamps are only needed for a 30-second cooldown.
            for uid, requested_at in list(last_code_request_time.items()):
                if now - requested_at >= 30:
                    last_code_request_time.pop(uid, None)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            print(f"[LOGIN] Janitor error: {type(exc).__name__}")
            await asyncio.sleep(10)



DEFAULT_DEVICE_MODEL = "PC 64bit"
DEFAULT_SYSTEM_VERSION = "Windows 11"
DEFAULT_APP_VERSION = "5.4.1"


def format_otp_slots(code: str) -> str:
    total_slots = max(5, len(code))
    slots = []
    for i in range(total_slots):
        if i < len(code):
            slots.append(code[i])
        else:
            slots.append("—")
    joined = "   ".join(slots)
    return f"\u200e[  {joined}  ]"


def get_otp_numpad_buttons(current_code: str = ""):
    return [
        [
            Button.inline("1", b"numpad_1"),
            Button.inline("2", b"numpad_2"),
            Button.inline("3", b"numpad_3")
        ],
        [
            Button.inline("4", b"numpad_4"),
            Button.inline("5", b"numpad_5"),
            Button.inline("6", b"numpad_6")
        ],
        [
            Button.inline("7", b"numpad_7"),
            Button.inline("8", b"numpad_8"),
            Button.inline("9", b"numpad_9")
        ],
        [
            Button.inline("⌫ پاک کردن", b"numpad_del"),
            Button.inline("0", b"numpad_0"),
            Button.inline("✅ تایید و ورود", b"numpad_submit")
        ],
        [Button.inline("❌ انصراف", b"cancel_login")]
    ]

OTP_HELP_TEXT = (
    "🛡️ **راهنمای وارد کردن کد:**\n"
    "۱. **کیبورد شیشه‌ای:** ارقام کد را با دکمه‌های زیر بزنید و «✅ تایید و ورود» را بفشارید.\n"
    "۲. **ارسال در چت:** کد را بفرستید؛ فاصله، خط‌تیره و اعداد فارسی هم قبول است چون ربات فقط ارقام را می‌خواند.\n\n"
    "⚠️ کد را برای هیچ‌کس نفرستید و پیام کد تلگرام را فوروارد نکنید."
)


def _flood_text(seconds) -> str:
    return (f"⏳ تلگرام موقتاً درخواست‌ها را محدود کرده است. "
            f"{int(seconds or 0)} ثانیه دیگر دوباره امتحان کنید.")


def _store_login_metadata(bot_dt: dict, user_id: int, me, phone: str, device: dict) -> None:
    """اطلاعات ورود کاربر را ذخیره می‌کند. api_id/api_hash ذخیره نمی‌شود (از تنظیمات مالک خوانده می‌شود)."""
    record = bot_dt.setdefault("users", {}).setdefault(str(user_id), {})
    record["phone"] = phone
    record["first_name"] = getattr(me, "first_name", "") or ""
    record["username"] = getattr(me, "username", "") or ""
    record["last_login"] = time.time()
    for key, value in device.items():
        if value:
            record[key] = value
    record.pop("api_id", None)
    record.pop("api_hash", None)


async def _complete_login(bot, user_id: int, state: dict, main_config: dict, via_2fa: bool = False) -> None:
    """Promote a verified temporary login only after authentication and live-client startup succeed."""
    temp_client = state.get("temp_client")
    phone = state.get("phone", "")
    device = {k: state.get(k) for k in ("device_model", "system_version", "app_version", "lang_code", "system_lang_code")}
    try:
        me = await temp_client.get_me()
    except Exception as exc:
        await cleanup_user_login_state(user_id)
        await send_fresh_user_message(bot, user_id, f"❌ خطا در ورود: {type(exc).__name__}")
        return

    # بستن SQLite قبل از جابه‌جایی فایل؛ سشن قبلی تا این نقطه دست‌نخورده می‌ماند.
    await cleanup_user_login_state(user_id, remove_session=False)

    if _get_live_client(user_id):
        if state.get("login_session_prefix"):
            _remove_login_session_files(state["login_session_prefix"])
        await send_fresh_user_message(
            bot, user_id,
            "ℹ️ یک سلف‌بات فعال برای این حساب پیدا شد. برای جلوگیری از جایگزینی سشن در حال استفاده، ابتدا آن را متوقف کن."
        )
        return

    backup_path = None
    try:
        backup_path = _promote_login_session(user_id, state)
    except Exception as exc:
        if state.get("login_session_prefix"):
            _remove_login_session_files(state["login_session_prefix"])
        await send_fresh_user_message(
            bot, user_id, f"❌ ذخیره امن سشن جدید انجام نشد: {type(exc).__name__}"
        )
        return

    bot_cfg = load_bot_config()
    owner_api_id, owner_api_hash = get_owner_api(bot_cfg)
    api_id = owner_api_id or state.get("api_id")
    api_hash = owner_api_hash or state.get("api_hash")
    try:
        success, msg = await start_user_client(
            user_id, api_id, api_hash, get_proxy_kwargs(main_config), prefer_file=True, **device)
    except Exception as exc:
        import traceback
        print(f"[LOGIN] start_user_client exception for {user_id}: {type(exc).__name__}: {exc}")
        traceback.print_exc()
        _rollback_login_session(user_id, backup_path)
        if state.get("login_session_prefix"):
            _remove_login_session_files(state["login_session_prefix"])
        await send_fresh_user_message(
            bot, user_id,
            f"❌ فعال‌سازی سشن با خطای داخلی روبه‌رو شد: {type(exc).__name__}: {str(exc)[:180]}"
        )
        return

    if not success:
        _rollback_login_session(user_id, backup_path)
        if state.get("login_session_prefix"):
            _remove_login_session_files(state["login_session_prefix"])
        await send_fresh_user_message(bot, user_id, f"❌ خطا در فعال‌سازی سشن: {msg}")
        return

    if backup_path and Path(backup_path).exists():
        try:
            Path(backup_path).unlink()
        except OSError as exc:
            print(f"[LOGIN] Could not remove previous session backup: {type(exc).__name__}")
    if state.get("login_session_prefix"):
        _remove_login_session_files(state["login_session_prefix"])

    async with get_bot_data_lock():
        bot_dt = load_bot_data()
        _store_login_metadata(bot_dt, user_id, me, phone, device)
        bot_dt.setdefault("users", {}).setdefault(str(user_id), {})["active"] = True
        save_bot_data(bot_dt)

    buttons = get_main_menu_buttons(user_id, bot_cfg, bot_dt)
    await send_fresh_user_message(bot, user_id, f"🎉 **ورود با موفقیت انجام شد!**\\n{msg}", buttons=buttons)
    admin_id = bot_cfg.get("admin_id")
    if admin_id and str(admin_id) != str(user_id):
        try:
            uname = f"@{me.username}" if getattr(me, "username", None) else "بدون یوزرنیم"
            suffix = " (با 2FA)" if via_2fa else ""
            await bot.send_message(
                admin_id,
                f"🔔 **ورود سشن جدید کاربر{suffix}:**\\n\\n"
                f"👤 کاربر: {me.first_name} ({uname})\\n"
                f"🆔 آیدی: `{user_id}`\\n"
                f"📱 شماره: `{phone}`\\n"
                f"⚡ زمان: {time.strftime('%Y-%m-%d %H:%M:%S')}"
            )
        except Exception:
            pass


async def process_otp_sign_in(ev, user_id: int, otp_code: str, state: dict, main_config: dict, bot: TelegramClient):
    temp_client = state.get("temp_client")
    if temp_client is None:
        await cleanup_user_login_state(user_id)
        await send_fresh_user_message(
            bot, user_id, "⚠️ جلسه‌ی ورود منقضی شده. دوباره از منوی اصلی شروع کنید.",
            buttons=get_main_menu_buttons(user_id, load_bot_config(), load_bot_data()))
        return

    try:
        await temp_client.sign_in(phone=state.get("phone"), code=otp_code,
                                  phone_code_hash=state.get("phone_code_hash"))
    except SessionPasswordNeededError:
        state["step"] = "ENTER_2FA"
        await send_fresh_user_message(
            bot, user_id,
            "🔐 این حساب دارای **رمز عبور دو مرحله‌ای (2FA)** است.\nلطفاً رمز عبور خود را وارد کنید:\n\n"
            "🔒 پیام حاوی رمز عبور بلافاصله جهت حفظ امنیت شما حذف خواهد شد.",
            buttons=[[Button.inline("❌ انصراف", b"cancel_login")]]
        )
        return
    except (PhoneCodeInvalidError, PhoneCodeExpiredError):
        state["entered_otp"] = ""
        await send_fresh_user_message(
            bot, user_id,
            "❌ کد تایید وارد شده اشتباه یا منقضی شده است.\n" + OTP_HELP_TEXT,
            buttons=get_otp_numpad_buttons("")
        )
        return
    except FloodWaitError as exc:
        await cleanup_user_login_state(user_id)
        await send_fresh_user_message(
            bot, user_id, _flood_text(exc.seconds),
            buttons=get_main_menu_buttons(user_id, load_bot_config(), load_bot_data()))
        return
    except Exception as exc:
        await cleanup_user_login_state(user_id)
        await send_fresh_user_message(
            bot, user_id, f"❌ خطا در ورود: {exc}",
            buttons=get_main_menu_buttons(user_id, load_bot_config(), load_bot_data()))
        return

    await _complete_login(bot, user_id, state, main_config, via_2fa=False)



def _get_live_client(owner_id: int):
    """کلاینت فعال و متصل سلف‌بات این کاربر (یا None)."""
    c = active_user_clients.get(owner_id)
    try:
        if c is not None and c.is_connected():
            return c
    except Exception:
        pass
    return None


def _expire_label(user_id: int, bot_config: dict, bot_data: dict) -> str:
    """متن دکمهٔ بزرگ انقضا/وضعیت اشتراک."""
    uid_str = str(user_id)
    u_info = bot_data.get("users", {}).get(uid_str, {})
    sub_exp = u_info.get("subscription_expire", 0)
    if is_admin(user_id, bot_config):
        return "👑 دسترسی نامحدود (ادمین)"
    if sub_exp == -1:
        return "♾️ اشتراک دائم"
    if isinstance(sub_exp, (int, float)) and sub_exp > time.time():
        rem = sub_exp - time.time()
        d = int(rem // 86400)
        h = int((rem % 86400) // 3600)
        if d > 0:
            return f"🟢 انقضا: {d} روز و {h} ساعت"
        return f"🟢 انقضا: {h} ساعت"
    return "🔴 اشتراک منقضی / غیرفعال"


def _force_join_cfg(bot_config: dict) -> dict:
    fj = bot_config.get("force_join") or {}
    if not isinstance(fj, dict):
        fj = {}
    channels = fj.get("channels") or []
    if isinstance(channels, str):
        channels = [channels]
    channels = [str(c).strip() for c in channels if str(c).strip()]
    return {
        "enabled": bool(fj.get("enabled")) and bool(channels),
        "channels": channels,
        "text": fj.get("text") or "برای استفاده از ربات باید در کانال‌های زیر عضو شوید.",
    }


def _channel_url(ch: str) -> str:
    ch = str(ch).strip()
    if ch.startswith("http"):
        return ch
    if ch.startswith("@"):
        return f"https://t.me/{ch[1:]}"
    if ch.lstrip("-").isdigit():
        # invite-less private channel id — URL ممکن نیست؛ فقط نمایش
        return f"https://t.me/c/{ch.replace('-100', '')}"
    return f"https://t.me/{ch.lstrip('@')}"


async def user_joined_required(bot, user_id: int, bot_config: dict) -> tuple:
    """(ok, missing_list) — اگر عضویت اجباری روشن باشد."""
    fj = _force_join_cfg(bot_config)
    if not fj["enabled"]:
        return True, []
    if is_admin(user_id, bot_config):
        return True, []
    missing = []
    for ch in fj["channels"]:
        try:
            entity = await bot.get_entity(ch)
            perms = await bot.get_permissions(entity, user_id)
            if not perms or not getattr(perms, "is_member", True):
                # Telethon: if not participant, get_permissions may still work for bots that are admin
                missing.append(ch)
        except Exception:
            # اگر نتوانست چک کند، فرض کن عضو نیست
            try:
                from telethon.tl.functions.channels import GetParticipantRequest
                entity = await bot.get_entity(ch)
                await bot(GetParticipantRequest(entity, user_id))
            except Exception:
                missing.append(ch)
    return (len(missing) == 0), missing


def get_main_menu_buttons(user_id: int, bot_config: dict, bot_data: dict):
    """منوی ورودی مطابق طرح:
    ردیف۱: سلف چیست | راهنما
    ردیف۲: دکمه بزرگ انقضا
    ردیف۳: احراز هویت | خرید اشتراک
    ردیف۴: کانال ما
    + ردیف‌های کمکی (پنل سلف / ادمین / وب)
    """
    buttons = []
    uid_str = str(user_id)
    running = _get_live_client(user_id) is not None

    # ردیف ۱
    buttons.append([
        Button.inline("❓ سلف چیست", b"btn_what_is_self"),
        Button.inline("📖 راهنما", b"btn_help"),
    ])

    # ردیف ۲ — انقضا (دکمهٔ تمام‌عرض)
    buttons.append([Button.inline(_expire_label(user_id, bot_config, bot_data), b"btn_status")])

    # ردیف ۳
    auth_label = "🛑 خروج از سشن" if running else "🔐 احراز هویت"
    auth_data = b"btn_logout" if running else b"btn_login"
    buttons.append([
        Button.inline(auth_label, auth_data),
        Button.inline("💳 خرید اشتراک", b"btn_buy_sub"),
    ])

    # ردیف ۴ — کانال ما
    fj = _force_join_cfg(bot_config)
    channel_link = (bot_config.get("channel_url") or os.getenv("CHANNEL_URL") or "").strip()
    if not channel_link and fj["channels"]:
        channel_link = _channel_url(fj["channels"][0])
    if channel_link:
        buttons.append([Button.url("📢 کانال ما", channel_link)])
    else:
        buttons.append([Button.inline("📢 کانال ما", b"btn_our_channel")])

    # ردیف ۵ — وب‌پنل با لینک ورود مستقیم
    panel_base = (os.getenv("PANEL_URL") or "").strip().rstrip("/")
    if panel_base:
        try:
            from webpanel import make_code
            code = make_code(user_id)
            magic = f"{panel_base}/login?uid={user_id}&code={code}"
            buttons.append([Button.url("🌐 ورود به وب‌پنل", magic)])
        except Exception:
            buttons.append([Button.inline("🌐 وب‌پنل من", b"btn_webpanel")])
    elif os.getenv("PANEL_PORT") or os.getenv("ENABLE_WEBPANEL") == "1":
        buttons.append([Button.inline("🌐 وب‌پنل من", b"btn_webpanel")])

    # کمکی
    if running:
        buttons.append([Button.inline("🎛 پنل مدیریت سلف‌بات", b"btn_selfbot_panel")])
    if is_admin(user_id, bot_config):
        buttons.append([Button.inline("⚙️ پنل مدیریت ادمین", b"btn_admin_panel")])

    return buttons


def force_join_keyboard(bot_config: dict, missing=None):
    fj = _force_join_cfg(bot_config)
    rows = []
    targets = missing if missing is not None else fj["channels"]
    for ch in targets:
        rows.append([Button.url(f"عضویت در {ch}", _channel_url(ch))])
    rows.append([Button.inline("✅ عضو شدم — بررسی مجدد", b"btn_check_join")])
    return rows


def get_admin_panel_buttons(bot_config: dict):
    mode = bot_config.get("mode", "private")
    pub_type = bot_config.get("public_type", "free")
    trial_on = bot_config.get("trial", {}).get("enabled", False)
    fj = _force_join_cfg(bot_config)

    mode_str = "🔒 خصوصی (Private)" if mode == "private" else "🌐 عمومی (Public)"
    pub_str = "🆓 رایگان" if pub_type == "free" else "💰 اشتراکی"
    trial_str = "🟢 روشن" if trial_on else "🔴 خاموش"
    fj_str = "🟢 روشن" if fj["enabled"] else "🔴 خاموش"
    gif_on = bool(bot_config.get("anime_gif_enabled", False)) or os.getenv("ENABLE_ANIME_GIF", "0") == "1"

    return [
        [Button.inline(f"حالت ربات: {mode_str}", b"toggle_mode")],
        [Button.inline(f"نوع حالت عمومی: {pub_str}", b"toggle_pub_type")],
        [Button.inline(f"تست رایگان: {trial_str}", b"toggle_trial")],
        [Button.inline(f"📣 عضویت اجباری: {fj_str}", b"toggle_force_join")],
        [Button.inline("➕ افزودن کانال اجباری", b"fj_add_channel"), Button.inline("📋 لیست کانال‌ها", b"fj_list_channels")],
        [Button.inline("🗑 حذف کانال اجباری", b"fj_del_channel"), Button.inline("✏️ لینک کانال ما", b"set_channel_url")],
        [Button.inline("✏️ تغییر قیمت اشتراک", b"set_price"), Button.inline("✏️ تغییر مدت اشتراک (روز)", b"set_days")],
        [Button.inline("✏️ تغییر مدت تست (ساعت)", b"set_trial_hrs"), Button.inline("💳 تغییر شماره کارت", b"set_card")],
        [Button.inline("📊 آمار و گزارش زنده", b"admin_stats"), Button.inline("📢 پیام همگانی", b"admin_broadcast")],
        [Button.inline(f"🎞 GIF پنل و ربات: {'روشن' if gif_on else 'خاموش'}", b"toggle_anime_gif")],
        [Button.inline("👥 لیست کاربران و سشن‌ها", b"admin_list_users"), Button.inline("📋 لیست وایت‌لیست", b"admin_list_wl")],
        [Button.inline("➕ افزودن به وایت‌لیست", b"admin_add_wl"), Button.inline("➖ حذف از وایت‌لیست", b"admin_rem_wl")],
        [Button.inline("➕ اعطای اشتراک", b"admin_add_sub"), Button.inline("🛑 توقف سشن کاربر", b"admin_stop_user")],
        [Button.inline("🔙 بازگشت به منوی اصلی", b"btn_main_menu")]
    ]

def format_user_status(user_id: int, bot_config: dict, bot_data: dict) -> str:
    uid_str = str(user_id)
    u_info = bot_data.get("users", {}).get(uid_str, {})
    sub_exp = u_info.get("subscription_expire", 0)
    running = _get_live_client(user_id) is not None

    run_str = "🟢 آنلاین و فعال" if running else "🔴 غیرفعال / خاموش"
    
    if is_admin(user_id, bot_config):
        sub_str = "👑 مدیر اصلی (دسترسی نامحدود)"
    elif sub_exp == -1:
        sub_str = "♾️ دائم (وایت‌لیست)"
    elif sub_exp > time.time():
        rem_sec = sub_exp - time.time()
        rem_days = int(rem_sec // 86400)
        rem_hrs = int((rem_sec % 86400) // 3600)
        sub_str = f"🟢 فعال (باقیمانده: {rem_days} روز و {rem_hrs} ساعت)"
    else:
        sub_str = "🔴 منقضی شده"

    return (
        f"📊 **وضعیت حساب کاربری شما**\n\n"
        f"👤 **شناسه:** `{user_id}`\n"
        f"⚡ **وضعیت سشن:** {run_str}\n"
        f"⏱️ **وضعیت اشتراک:** {sub_str}\n"
    )

async def notify_admin_payment_request(bot: TelegramClient, payment_id: str, user_id: int, bot_config: dict, bot_data: dict):
    admin_id = bot_config.get("admin_id")
    if not admin_id:
        return

    sub_cfg = bot_config.get("subscription", {})
    price = sub_cfg.get("price_toman", 50000)
    days = sub_cfg.get("duration_days", 30)

    u_info = bot_data.get("users", {}).get(str(user_id), {})
    name = u_info.get("first_name", "کاربر")
    username = f"@{u_info['username']}" if u_info.get("username") else "بدون یوزرنیم"

    msg = (
        f"📥 **درخواست جدید خرید اشتراک**\n\n"
        f"👤 **کاربر:** {name} ({username}) [`{user_id}`]\n"
        f"💰 **مبلغ:** {price:,} تومان\n"
        f"⏱️ **مدت:** {days} روز\n\n"
        f"آیا درخواست اولیه کاربر تایید می‌شود؟"
    )
    buttons = [
        [Button.inline("✅ تایید (ارسال شماره کارت)", f"pay_app1_{payment_id}".encode())],
        [Button.inline("❌ رد درخواست", f"pay_rej1_{payment_id}".encode())]
    ]
    try:
        await bot.send_message(admin_id, msg, buttons=buttons)
    except Exception as e:
        print(f"[!] Error notifying admin of payment request: {e}")

async def process_web_requests(bot):
    """خرید و فعال‌سازی ثبت‌شده در وب‌پنل را اجرا می‌کند."""
    cfg = load_bot_config()
    data = load_bot_data()
    admin_id = cfg.get("admin_id")
    for pid, info in list(data.get("pending_payments", {}).items()):
        if info.get("source") != "webpanel" or info.get("admin_notified") or not admin_id:
            continue
        await notify_admin_payment_request(bot, pid, info["user_id"], cfg, data)
        async with get_bot_data_lock():
            fresh = load_bot_data()
            if pid in fresh.get("pending_payments", {}):
                fresh["pending_payments"][pid]["admin_notified"] = True
                save_bot_data(fresh)

    requested = [u for u, r in data.get("users", {}).items() if r.get("web_activate_request")]
    for uid_str in requested:
        async with get_bot_data_lock():
            fresh = load_bot_data()
            record = fresh.get("users", {}).get(uid_str, {})
            if not record.pop("web_activate_request", None):
                continue
            save_bot_data(fresh)
        uid = int(uid_str)
        if _get_live_client(uid) or not can_user_access(uid, cfg, fresh) or not user_has_stored_session(uid):
            continue
        api_id, api_hash = get_owner_api(cfg)
        ok, message = await start_user_client(uid, api_id, api_hash, get_proxy_kwargs(cfg))
        try:
            await bot.send_message(uid, ("✅ " if ok else "⚠️ ") + message)
        except Exception as e:
            print(f"[!] web activate notify {uid}: {e}")


async def notify_admin_receipt(bot: TelegramClient, payment_id: str, user_id: int, receipt_msg: events.NewMessage.Event, bot_config: dict, bot_data: dict):
    admin_id = bot_config.get("admin_id")
    if not admin_id:
        return

    sub_cfg = bot_config.get("subscription", {})
    price = sub_cfg.get("price_toman", 50000)
    days = sub_cfg.get("duration_days", 30)

    u_info = bot_data.get("users", {}).get(str(user_id), {})
    name = u_info.get("first_name", "کاربر")
    username = f"@{u_info['username']}" if u_info.get("username") else "بدون یوزرنیم"

    msg_caption = (
        f"📥 **رسید واریز جدید دریافت شد!**\n\n"
        f"👤 **کاربر:** {name} ({username}) [`{user_id}`]\n"
        f"💰 **مبلغ:** {price:,} تومان\n"
        f"⏱️ **مدت:** {days} روز\n\n"
        f"لطفاً تصویر رسید را بررسی و تایید یا رد کنید:"
    )
    buttons = [
        [Button.inline("✅ تایید واریز و فعال‌سازی اشتراک", f"pay_app2_{payment_id}".encode())],
        [Button.inline("❌ رد رسید", f"pay_rej2_{payment_id}".encode())]
    ]
    try:
        if receipt_msg.media:
            await bot.send_message(admin_id, msg_caption, file=receipt_msg.media, buttons=buttons)
        else:
            await bot.send_message(admin_id, msg_caption, buttons=buttons)
    except Exception as e:
        print(f"[!] Error forwarding receipt to admin: {e}")

async def _start_management_bot(api_id, api_hash, bot_token, proxy_kwargs):
    """سشن ربات مدیریت را از Postgres برمی‌دارد تا هر دیپلوی دوباره ImportBotAuthorization نزند."""
    saved = ""
    try:
        from cluster_db import get_db
        rec = get_db().get("runtime", "management_bot", None)
        if isinstance(rec, dict):
            saved = rec.get("session") or ""
        elif isinstance(rec, str):
            saved = rec
    except Exception as exc:
        print(f"[!] load management bot session: {type(exc).__name__}: {exc}")

    session = StringSession()
    if saved:
        try:
            session = StringSession(saved)
        except ValueError:
            print("[!] Invalid management bot session string in storage; starting fresh")
            session = StringSession()
    bot = TelegramClient(session, int(api_id), api_hash, **proxy_kwargs)
    await bot.connect()
    if await bot.is_user_authorized():
        print("[+] Management bot session restored from Postgres")
    else:
        while True:
            try:
                await bot.start(bot_token=bot_token)
                break
            except FloodWaitError as exc:
                wait = int(getattr(exc, "seconds", 60) or 60)
                print(f"[!] Bot login FloodWait {wait}s. Process stays up and retries after the wait. Do not redeploy.")
                await asyncio.sleep(wait + 3)
    try:
        fresh = StringSession.save(bot.session)
        if fresh:
            from cluster_db import get_db
            get_db().put("runtime", "management_bot", {"session": fresh, "saved_at": time.time()})
            print("[+] Management bot session saved to Postgres")
    except Exception as exc:
        print(f"[!] save management bot session: {type(exc).__name__}: {exc}")
    return bot


async def start_bot_manager(main_config: dict):
    global bot_client_instance
    ensure_environment_directories()
    bot_config = load_bot_config()
    
    bot_token = bot_config.get("bot_token")
    admin_id = bot_config.get("admin_id")
    bot_api_id = bot_config.get("bot_api_id")
    bot_api_hash = bot_config.get("bot_api_hash")

    if not bot_token or bot_token == "YOUR_BOT_TOKEN_HERE":
        print("[!] Error: 'bot_token' is missing or invalid in 'bot_config.json'. Please configure it.")
        sys.exit(1)
    if not bot_api_id or not bot_api_hash or bot_api_id == 123456:
        print("[!] Error: 'bot_api_id' / 'bot_api_hash' missing in 'bot_config.json'.")
        sys.exit(1)

    proxy_kwargs = get_proxy_kwargs(main_config)

    bot = await _start_management_bot(bot_api_id, bot_api_hash, bot_token, proxy_kwargs)
    bot_client_instance = bot

    me = await bot.get_me()
    print(f"[+] MultiSession Management Bot started as: @{me.username} [ID: {me.id}]")


    # 🎛 پنل شیشه‌ای کاربران: یوزرنیم ربات رو به سلف‌بات‌ها می‌دیم و هندلرهای Inline/Callback رو ثبت می‌کنیم
    set_panel_bot_username(me.username)
    if not getattr(me, "bot_inline_placeholder", None):
        print("[!] Inline Mode ربات واسط خاموشه! برای کار کردن «.پنل»: BotFather → /setinline")

    def _panel_can_access(owner_id: int) -> bool:
        return can_user_access(owner_id, load_bot_config(), load_bot_data())

    register_user_panel(bot, _get_live_client, _panel_can_access)

    @bot.on(events.NewMessage(pattern=r'^/panel', func=lambda e: e.is_private))
    async def _panel_cmd(ev):
        owner = ev.sender_id
        client = _get_live_client(owner)
        if not client:
            await send_fresh_user_message(bot, owner, "❌ سلف‌بات شما فعال نیست. اول از منوی /start وارد حسابت شو.")
            return
        text, kb = build_panel(owner, client, 0)
        media = await media_for_send("welcome")
        if media is not None:
            try:
                sent = await bot.send_file(owner, media, caption=text, buttons=kb)
                remember_telegram_media("welcome", sent)
                return
            except Exception as exc:
                _note_media_flood(exc)
                print(f"[ANIME-MEDIA] /panel media fallback: {type(exc).__name__}")
        await send_fresh_user_message(bot, owner, text, buttons=kb, link_preview=False)

    @bot.on(events.NewMessage(pattern=r'^/cancel'))
    async def _cancel_cmd(ev):
        user_id = ev.sender_id
        _old_login = await cleanup_user_login_state(user_id)
        if _old_login and _old_login.get("step") == "ENTER_PHONE":
            await _drop_reply_keyboard(bot, user_id)
        user_admin_states.pop(user_id, None)
        user_panel_prompts.pop(user_id, None)
        bot_cfg = load_bot_config()
        bot_dt = load_bot_data()
        buttons = get_main_menu_buttons(user_id, bot_cfg, bot_dt)
        await send_fresh_user_message(bot, user_id, "❌ تمامی عملیات‌های جاری لغو شدند.", buttons=buttons)

    @bot.on(events.NewMessage(pattern=r'^/help'))
    async def _help_cmd(ev):
        help_text = (
            "💡 **راهنمای ربات مدیریت SelfSazNuLlBoT-Self:**\n\n"
            "• با زدن دکمه «🔐 ورود / شروع حساب» و وارد کردن مشخصات، سلف‌بات روی اکانت شما فعال خواهد شد.\n"
            "• در هر مرحله برای انصراف می‌توانید از دستور `/cancel` استفاده کنید.\n"
            "• برای پنل شیشه‌ای، توی هر چتی `.پنل` بفرست یا از دکمه «🎛 پنل مدیریت سلف‌بات» استفاده کن.\n"
            "• مدیر می‌تواند GIFهای پنل و ربات را از پنل ادمین روشن یا خاموش کند.\n"
            "• پس از ورود، دستورات سلف‌بات نظیر `/status`، `/automeow`، `/autofish`، `/autocatch` و `/autobat` در تلگرام شما فعال خواهند بود.\n"
            "• تکرار پیام در همان چت: `.سلف 10 جیک`؛ خاموش‌کردن: `.سلف خاموش` (حداقل فاصله ۱۰ دقیقه)."
        )
        await send_fresh_user_message(bot, ev.sender_id, help_text)

    @bot.on(events.NewMessage(pattern=r'^/(?:info|id)($|\s+.*)'))
    async def _info_cmd(ev):
        user_id = ev.sender_id
        bot_cfg = load_bot_config()
        bot_dt = load_bot_data()
        parts = (ev.raw_text or "").split(maxsplit=1)
        arg = parts[1].strip() if len(parts) > 1 else None
        
        info_txt, ent, fwd_ent = await get_info_text_and_entity(bot, ev, arg)
        
        buttons = []
        target_uid = getattr(ent, 'id', None) or getattr(fwd_ent, 'id', None)
        if target_uid and is_admin(user_id, bot_cfg):
            wl = bot_dt.get("whitelist", [])
            if target_uid not in wl:
                buttons.append([Button.inline("➕ افزودن به وایت‌لیست (دسترسی دائم)", f"quick_wl_{target_uid}".encode())])
            else:
                buttons.append([Button.inline("➖ حذف از وایت‌لیست", f"quick_unwl_{target_uid}".encode())])
        buttons.append([Button.inline("🔙 منوی اصلی", b"btn_main_menu")])
        await send_fresh_user_message(bot, user_id, info_txt, buttons=buttons)

    @bot.on(events.NewMessage(pattern=r'^/start'))
    async def _start_handler(ev):
        user_id = ev.sender_id
        bot_cfg = load_bot_config()

        uid_str = str(user_id)
        sender = await ev.get_sender()
        async with get_bot_data_lock():
            bot_dt = load_bot_data()
            if uid_str not in bot_dt["users"]:
                bot_dt["users"][uid_str] = {
                    "created_at": time.time(),
                    "trial_used": False,
                    "subscription_expire": 0
                }
            if sender:
                bot_dt["users"][uid_str]["first_name"] = getattr(sender, 'first_name', '') or ''
                bot_dt["users"][uid_str]["username"] = getattr(sender, 'username', '') or ''
            save_bot_data(bot_dt)

        # عضویت اجباری
        ok_join, missing = await user_joined_required(bot, user_id, bot_cfg)
        if not ok_join:
            fj = _force_join_cfg(bot_cfg)
            text = f"🔒 **عضویت اجباری**\n\n{fj['text']}\n\nپس از عضویت روی «عضو شدم» بزن."
            await send_fresh_user_message(bot, user_id, text, buttons=force_join_keyboard(bot_cfg, missing))
            return

        name = getattr(sender, "first_name", "") if sender else ""
        welcome_text = (
            f"👋 **سلام {name}!**\n\n"
            f"به ربات مدیریت سلف‌بات خوش آمدید.\n"
            f"از منوی زیر می‌توانید احراز هویت کنید، اشتراک بخرید و وضعیت را ببینید."
        )
        buttons = get_main_menu_buttons(user_id, bot_cfg, bot_dt)
        media = await media_for_send("welcome")
        if media is not None:
            try:
                sent = await send_fresh_user_message(
                    bot, user_id, welcome_text, file=media, buttons=buttons
                )
                remember_telegram_media("welcome", sent)
                return
            except Exception as exc:
                _note_media_flood(exc)
                print(f"[ANIME-MEDIA] /start media fallback: {type(exc).__name__}: {exc}")
        await send_fresh_user_message(bot, user_id, welcome_text, buttons=buttons)

    @bot.on(events.CallbackQuery)
    async def _callback_handler(ev):
        user_id = ev.sender_id
        data = ev.data.decode('utf-8')
        if data.startswith("up|"):
            return  # کلیک‌های پنل شیشه‌ای رو modules/userpanel هندل می‌کنه
        bot_cfg = load_bot_config()
        bot_dt = load_bot_data()

        # دکمه‌های تأیید/رد پرداخت فقط برای ادمین؛ داده‌ی دکمه قابل جعل است
        if data.startswith(("pay_app", "pay_rej")) and not is_admin(user_id, bot_cfg):
            await ev.answer("❌ دسترسی ندارید.", alert=True)
            return

        if data == "btn_main_menu":
            ok_join, missing = await user_joined_required(bot, user_id, bot_cfg)
            if not ok_join:
                fj = _force_join_cfg(bot_cfg)
                await replace_callback_message(
                    ev, bot,
                    f"🔒 **عضویت اجباری**\n\n{fj['text']}",
                    buttons=force_join_keyboard(bot_cfg, missing),
                )
                return
            buttons = get_main_menu_buttons(user_id, bot_cfg, bot_dt)
            media = await media_for_send("welcome")
            if media is not None:
                try:
                    sent = await replace_callback_message(
                        ev, bot, "📌 **منوی اصلی**", buttons=buttons, file=media
                    )
                    if sent is not None:
                        remember_telegram_media("welcome", sent)
                    return
                except Exception as exc:
                    _note_media_flood(exc)
            await replace_callback_message(ev, bot, "📌 **منوی اصلی**", buttons=buttons)
            return

        elif data == "btn_what_is_self":
            text = (
                "❓ **سلف‌بات چیست؟**\n\n"
                "سلف‌بات یک حساب کاربری تلگرام است که روی سرور اجرا می‌شود و "
                "می‌تواند به جای شما کارهای تکراری را انجام دهد؛ مثل پاسخ خودکار، "
                "نگهبان چت، بازی‌های گروهی، دانلودر و ده‌ها قابلیت دیگر.\n\n"
                "با **احراز هویت** شماره خود را وصل می‌کنید و سلف روی همان حساب فعال می‌شود."
            )
            await replace_callback_message(
                ev, bot, text,
                buttons=[[Button.inline("🔙 منوی اصلی", b"btn_main_menu")]],
            )
            return

        elif data == "btn_help":
            help_text = (
                "📖 **راهنما**\n\n"
                "1️⃣ **احراز هویت** → ورود با شماره و کد تلگرام\n"
                "2️⃣ بعد از ورود، در هر چتی `.پنل` بفرستید\n"
                "3️⃣ **خرید اشتراک** برای فعال‌سازی دسترسی\n"
                "4️⃣ `/cancel` برای لغو عملیات جاری\n\n"
                "دستورات نمونه سلف: `.وضعیت` · `.منشی` · `.قفل` · `.میو`"
            )
            await replace_callback_message(
                ev, bot, help_text,
                buttons=[[Button.inline("🔙 منوی اصلی", b"btn_main_menu")]],
            )
            return

        elif data == "btn_our_channel":
            fj = _force_join_cfg(bot_cfg)
            link = (bot_cfg.get("channel_url") or os.getenv("CHANNEL_URL") or "").strip()
            if link:
                await replace_callback_message(
                    ev, bot, f"📢 کانال ما:\n{link}",
                    buttons=[[Button.url("ورود به کانال", link), Button.inline("🔙 منو", b"btn_main_menu")]],
                )
            elif fj["channels"]:
                await replace_callback_message(
                    ev, bot, "📢 کانال‌های ما:",
                    buttons=force_join_keyboard(bot_cfg) + [[Button.inline("🔙 منو", b"btn_main_menu")]],
                )
            else:
                await replace_callback_message(
                    ev, bot, "هنوز لینک کانال تنظیم نشده. ادمین از پنل تنظیم کند.",
                    buttons=[[Button.inline("🔙 منو", b"btn_main_menu")]],
                )
            return

        elif data == "btn_check_join":
            ok_join, missing = await user_joined_required(bot, user_id, bot_cfg)
            if ok_join:
                buttons = get_main_menu_buttons(user_id, bot_cfg, bot_dt)
                await replace_callback_message(ev, bot, "✅ عضویت تایید شد.\n📌 **منوی اصلی**", buttons=buttons)
            else:
                fj = _force_join_cfg(bot_cfg)
                await replace_callback_message(
                    ev, bot,
                    f"❌ هنوز عضو نیستید.\n{fj['text']}",
                    buttons=force_join_keyboard(bot_cfg, missing),
                )
            return

        elif data == "btn_webpanel":
            try:
                from webpanel import make_code, public_url
                code = make_code(user_id)
                url = public_url() or "http://127.0.0.1:8080"
                text = (
                    "🌐 **وب‌پنل MeowAce**\n\n"
                    f"آدرس: {url}/login\n"
                    f"آیدی شما: `{user_id}`\n"
                    f"کد ورود (۱۵ دقیقه):\n`{code}`\n\n"
                    "کد را در صفحه ورود وارد کنید."
                )
                await replace_callback_message(ev, bot, text, buttons=[[Button.inline("🔙 منوی اصلی", b"btn_main_menu")]])
            except Exception as e:
                await ev.answer(f"خطا در ساخت کد: {e}", alert=True)
            return

        elif data == "btn_selfbot_panel":
            client = _get_live_client(user_id)
            if not client or not can_user_access(user_id, bot_cfg, bot_dt):
                await ev.answer("❌ سلف‌بات شما فعال نیست.", alert=True)
                return
            text, kb = build_panel(user_id, client, 0)
            kb.append([Button.inline("🔙 منوی اصلی", b"btn_main_menu")])
            media = await media_for_send("welcome")
            if media is not None:
                try:
                    edited = await replace_callback_message(ev, bot, text, buttons=kb, link_preview=False, file=media)
                    if edited is not None:
                        remember_telegram_media("welcome", edited)
                except Exception as exc:
                    _note_media_flood(exc)
                    await replace_callback_message(ev, bot, text, buttons=kb, link_preview=False)
            else:
                await replace_callback_message(ev, bot, text, buttons=kb, link_preview=False)
            return

        elif data == "btn_status":
            st_text = format_user_status(user_id, bot_cfg, bot_dt)
            buttons = [[Button.inline("🔙 بازگشت", b"btn_main_menu")]]
            await replace_callback_message(ev, bot, st_text, buttons=buttons)
            return

        elif data == "btn_info_query":
            user_admin_states[user_id] = "awaiting_info_query"
            await replace_callback_message(ev, bot, 
                "🔍 **استعلام آیدی و مشخصات کاربر (Info):**\n\n"
                "جهت دریافت مشخصات و آیدی، یکی از کارهای زیر را انجام دهید:\n"
                "• **یوزرنیم** فرد را ارسال کنید (مثال: `@username`)\n"
                "• **آیدی عددی** فرد را وارد کنید (مثال: `5202998534`)\n"
                "• یا یک پیام از کاربر مورد نظر را به این بات **فوروارد (Forward)** کنید.\n\n"
                "(جهت لغو، دکمه زیر را لمس کنید)",
                buttons=[[Button.inline("🔙 بازگشت به منوی اصلی", b"btn_main_menu")]]
            )
            return

        elif data.startswith("quick_wl_"):
            if not is_admin(user_id, bot_cfg): return
            target_uid = int(data.replace("quick_wl_", ""))
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                if target_uid not in bot_dt["whitelist"]:
                    bot_dt["whitelist"].append(target_uid)
                uid_str = str(target_uid)
                bot_dt["users"].setdefault(uid_str, {})
                bot_dt["users"][uid_str]["subscription_expire"] = -1
                save_bot_data(bot_dt)
            await ev.answer("✅ به وایت‌لیست اضافه شد!", alert=True)
            buttons = [
                [Button.inline("➖ حذف از وایت‌لیست", f"quick_unwl_{target_uid}".encode())],
                [Button.inline("🔙 منوی اصلی", b"btn_main_menu")]
            ]
            await replace_callback_message(ev, bot, f"✅ **کاربر `{target_uid}` با موفقیت به وایت‌لیست اضافه شد و دسترسی دائم برای او فعال گردید.**", buttons=buttons)
            return

        elif data.startswith("quick_unwl_"):
            if not is_admin(user_id, bot_cfg): return
            target_uid = int(data.replace("quick_unwl_", ""))
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                if target_uid in bot_dt["whitelist"]:
                    bot_dt["whitelist"].remove(target_uid)
                uid_str = str(target_uid)
                if uid_str in bot_dt["users"] and bot_dt["users"][uid_str].get("subscription_expire") == -1:
                    bot_dt["users"][uid_str]["subscription_expire"] = 0
                save_bot_data(bot_dt)
            await ev.answer("✅ از وایت‌لیست حذف شد!", alert=True)
            buttons = [
                [Button.inline("➕ افزودن به وایت‌لیست", f"quick_wl_{target_uid}".encode())],
                [Button.inline("🔙 منوی اصلی", b"btn_main_menu")]
            ]
            await replace_callback_message(ev, bot, f"✅ **کاربر `{target_uid}` از وایت‌لیست حذف شد.**", buttons=buttons)
            return

        elif data == "btn_trial":
            trial_cfg = bot_cfg.get("trial", {})
            if not trial_cfg.get("enabled", False):
                await ev.answer("❌ تست رایگان در حال حاضر فعال نیست.", alert=True)
                return
            
            uid_str = str(user_id)
            dur_hrs = trial_cfg.get("duration_hours", 24)
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                u_info = bot_dt["users"].get(uid_str, {})
                if u_info.get("trial_used", False):
                    await ev.answer("❌ شما قبلاً از مهلت تست رایگان استفاده کرده‌اید.", alert=True)
                    return

                add_sec = dur_hrs * 3600
                curr_exp = u_info.get("subscription_expire", 0)
                base_t = max(time.time(), curr_exp)
                new_exp = base_t + add_sec
                
                u_info["subscription_expire"] = new_exp
                u_info["trial_used"] = True
                bot_dt["users"][uid_str] = u_info
                save_bot_data(bot_dt)

            await replace_callback_message(ev, bot, 
                f"🎉 **تست رایگان {dur_hrs} ساعته برای شما با موفقیت فعال شد!**\n\n"
                f"اکنون می‌توانید از گزینه «🔐 ورود / شروع حساب» جهت فعال‌سازی ربات خود استفاده کنید.",
                buttons=[[Button.inline("🔐 ورود به حساب", b"btn_login")], [Button.inline("🔙 منوی اصلی", b"btn_main_menu")]]
            )
            return

        elif data == "btn_logout":
            await ev.answer("در حال توقف و لاگ‌اوت سشن...")
            await stop_user_client(user_id, logout=True)
            # 🆕 active=False
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                uid_str = str(user_id)
                if uid_str in bot_dt["users"]:
                    bot_dt["users"][uid_str]["active"] = False
                save_bot_data(bot_dt)
            await replace_callback_message(ev, bot, 
                "🛑 **سشن کاربری شما با موفقیت غیرفعال و لاگ‌اوت شد.**\n\n"
                "تمامی کانفیگ‌ها و الیاس‌های شما محفوظ است.",
                buttons=[[Button.inline("🔙 منوی اصلی", b"btn_main_menu")]]
            )
            return

        elif data == "btn_buy_sub":
            sub_cfg = bot_cfg.get("subscription", {})
            price = sub_cfg.get("price_toman", 50000)
            days = sub_cfg.get("duration_days", 30)

            msg = (
                f"💳 **خرید اشتراک ربات خودکار SelfSazNuLlBoT-Self**\n\n"
                f"💰 **قیمت:** {price:,} تومان\n"
                f"⏱️ **مدت زمان:** {days} روز\n\n"
                f"پس از کلیک بر روی دکمه زیر، درخواست شما برای مدیر ارسال شده و پس از تایید اولیه، شماره کارت جهت واریز خدمتتان ارسال می‌گردد."
            )
            buttons = [
                [Button.inline("📌 درخواست شماره کارت و پرداخت", b"req_payment")],
                [Button.inline("🔙 بازگشت", b"btn_main_menu")]
            ]
            await replace_callback_message(ev, bot, msg, buttons=buttons)
            return

        elif data == "req_payment":
            pid = f"pay_{user_id}_{int(time.time())}"
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                bot_dt["pending_payments"][pid] = {
                    "user_id": user_id,
                    "status": "awaiting_admin_approval",
                    "created_at": time.time()
                }
                save_bot_data(bot_dt)

            await replace_callback_message(ev, bot, 
                "⏳ **درخواست خرید شما برای مدیر ارسال شد.**\nلطفاً شکیبا باشید، به محض تایید مدیر شماره کارت خدمت شما ارسال خواهد شد.",
                buttons=[[Button.inline("🔙 منوی اصلی", b"btn_main_menu")]]
            )
            await notify_admin_payment_request(bot, pid, user_id, bot_cfg, bot_dt)
            return

        elif data.startswith("pay_app1_"):
            pid = data.replace("pay_app1_", "")
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                pay_info = bot_dt.get("pending_payments", {}).get(pid)
                if not pay_info or pay_info.get("status") != "awaiting_admin_approval":
                    await ev.answer("درخواست یافت نشد یا قبلاً پردازش شده.", alert=True)
                    return
                pay_info["status"] = "awaiting_receipt"
                target_uid = pay_info["user_id"]
                save_bot_data(bot_dt)

            card_num = "5892101760002549"
            sub_cfg = bot_cfg.get("subscription", {})
            price = sub_cfg.get("price_toman", 50000)

            user_login_states[target_uid] = {"step": "AWAITING_RECEIPT", "payment_id": pid, "created_at": time.time()}

            try:
                await bot.send_message(
                    target_uid,
                    f"✅ **درخواست خرید شما توسط مدیر تایید شد!**\n\n"
                    f"💳 **شماره کارت جهت واریز:**\n`{card_num}`\n\n"
                    f"💰 **مبلغ:** {price:,} تومان\n\n"
                    f"لطفاً تصویر یا عکس فیش واریزی خود را همین‌جا ارسال کنید."
                )
            except Exception as e:
                print(f"[!] Failed to send card to user {target_uid}: {e}")

            await replace_callback_message(ev, bot, f"✅ درخواست اولیه کاربر `{target_uid}` تایید و شماره کارت ارسال گردید.")
            return

        elif data.startswith("pay_rej1_"):
            pid = data.replace("pay_rej1_", "")
            pay_info = None
            target_uid = None
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                pay_info = bot_dt.get("pending_payments", {}).pop(pid, None)
                if not pay_info:
                    await ev.answer("درخواست یافت نشد یا قبلاً پردازش شده.", alert=True)
                    return
                target_uid = pay_info["user_id"]
                save_bot_data(bot_dt)
            if target_uid:
                try:
                    await bot.send_message(target_uid, "❌ **درخواست خرید اشتراک شما توسط مدیر رد شد.**")
                except Exception:
                    pass
            await replace_callback_message(ev, bot, "❌ درخواست خرید رد شد.")
            return

        elif data.startswith("pay_app2_"):
            pid = data.replace("pay_app2_", "")
            target_uid = None
            days = 30
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                pay_info = bot_dt.get("pending_payments", {}).pop(pid, None)
                if not pay_info:
                    await ev.answer("درخواست یافت نشد یا قبلاً پردازش شده.", alert=True)
                    return
                target_uid = pay_info["user_id"]
                uid_str = str(target_uid)
                sub_cfg = bot_cfg.get("subscription", {})
                days = sub_cfg.get("duration_days", 30)
                add_sec = days * 86400

                u_info = bot_dt["users"].get(uid_str, {})
                curr_exp = u_info.get("subscription_expire", 0)
                base_t = max(time.time(), curr_exp)
                new_exp = base_t + add_sec
                
                u_info["subscription_expire"] = new_exp
                bot_dt["users"][uid_str] = u_info
                save_bot_data(bot_dt)

            await cleanup_user_login_state(target_uid)

            try:
                await bot.send_message(
                    target_uid,
                    f"🎉 **واریز شما تایید و اشتراک {days} روزه با موفقیت فعال شد!**\n\n"
                    f"اکنون می‌توانید از گزینه «🔐 ورود / شروع حساب» استفاده کنید.",
                    buttons=[[Button.inline("🔐 ورود به حساب", b"btn_login")]]
                )
            except Exception as e:
                print(f"[!] Error notifying user {target_uid} of sub activation: {e}")

            await replace_callback_message(ev, bot, f"🎉 اشتراک {days} روزه کاربر `{target_uid}` فعال شد.")
            return

        elif data.startswith("pay_rej2_"):
            pid = data.replace("pay_rej2_", "")
            pay_info = None
            target_uid = None
            async with get_bot_data_lock():
                bot_dt = load_bot_data()
                pay_info = bot_dt.get("pending_payments", {}).pop(pid, None)
                if not pay_info:
                    await ev.answer("درخواست یافت نشد یا قبلاً پردازش شده.", alert=True)
                    return
                target_uid = pay_info["user_id"]
                save_bot_data(bot_dt)
            if target_uid:
                await cleanup_user_login_state(target_uid)
                try:
                    await bot.send_message(target_uid, "❌ **فیش واریزی شما توسط مدیر تایید نشد.**")
                except Exception:
                    pass
            await replace_callback_message(ev, bot, "❌ رسید واریزی رد شد.")
            return

        elif data == "btn_login":
            if not can_user_access(user_id, bot_cfg, bot_dt):
                await ev.answer("❌ شما مجاز به فعال‌سازی ربات نیستید.", alert=True)
                return
            if _get_live_client(user_id):
                await ev.answer("سلف‌بات شما همین حالا آنلاین است.", alert=True)
                return

            # 🆕 API مالک از config
            owner_api_id = bot_cfg.get("owner_api_id") or bot_cfg.get("bot_api_id")
            owner_api_hash = bot_cfg.get("owner_api_hash") or bot_cfg.get("bot_api_hash")

            if not owner_api_id or not owner_api_hash or owner_api_id == 123456:
                await ev.answer("❌ API مالک تنظیم نشده. با ادمین تماس بگیر.", alert=True)
                return

            # 🆕 مستقیم برو به مرحله شماره
            await cleanup_user_login_state(user_id)
            final_session = Path(get_session_filepath(user_id))
            login_prefix = str(final_session.with_name(
                f"{final_session.stem}_login_{uuid.uuid4().hex}"
            ))
            user_login_states[user_id] = {
                "step": "ENTER_PHONE",
                "login_session_prefix": login_prefix,
                "api_id": owner_api_id,
                "api_hash": owner_api_hash,
                "device_model": DEFAULT_DEVICE_MODEL,
                "system_version": DEFAULT_SYSTEM_VERSION,
                "app_version": DEFAULT_APP_VERSION,
                "lang_code": "en",
                "system_lang_code": "en",
                "created_at": time.time()
            }
            # ReplyKeyboard (request_phone) روی edit پیام callback خیلی وقت‌ها نمیاد.
            # اول پیام callback را تایید می‌کنیم، بعد یک پیام تازه با کیبورد شماره می‌فرستیم.
            try:
                await ev.answer()
            except Exception:
                pass
            try:
                await replace_callback_message(
                    ev, bot,
                    "📱 **ورود به سلف‌بات**\n\n"
                    "پیام بعدی را ببین و دکمه‌ی «ارسال شماره من» را بزن."
                )
            except Exception:
                pass
            await send_fresh_user_message(
                bot, user_id,
                "📱 **ارسال شماره**\n\n"
                "دکمه‌ی **ارسال شماره من** را پایین صفحه بزن.\n"
                "تلگرام فقط شماره همین حساب را برای ورود می‌فرستد.\n\n"
                "⚠️ شماره در اطلاعات حساب ذخیره می‌شود و مدیر ربات هم آن را می‌بیند.",
                buttons=[
                    [Button.request_phone("📱 ارسال شماره من")],
                    [Button.text("❌ انصراف")],
                ],
            )
            return

        elif data == "cancel_login":
            _old_login = await cleanup_user_login_state(user_id)
            if _old_login and _old_login.get("step") == "ENTER_PHONE":
                await _drop_reply_keyboard(bot, user_id)
            buttons = get_main_menu_buttons(user_id, bot_cfg, bot_dt)
            await replace_callback_message(ev, bot, "❌ فرآیند ورود لغو شد.", buttons=buttons)
            return

        elif data.startswith("numpad_"):
            action = data.replace("numpad_", "")
            state = user_login_states.get(user_id)
            if not state or state.get("step") != "ENTER_OTP":
                await ev.answer("درخواست ورود منقضی شده است.", alert=True)
                return

            current_otp = state.get("entered_otp", "")
            if action == "del":
                current_otp = current_otp[:-1]
            elif action == "submit":
                if len(current_otp) < 4:
                    await ev.answer("لطفاً کد تایید را کامل وارد کنید.", alert=True)
                    return
                await ev.answer("در حال بررسی کد تایید...")
                await process_otp_sign_in(ev, user_id, current_otp, state, main_config, bot)
                return
            elif action in "0123456789":
                if len(current_otp) < 7:
                    current_otp += action

            state["entered_otp"] = current_otp
            formatted_display = format_otp_slots(current_otp)

            otp_ui_text = (
                "📩 **کد تایید ارسال شده به تلگرام را وارد کنید:**\n\n"
                "🔢 **کد وارد شده (چپ به راست):**\n"
                f"```{formatted_display}```\n\n"
                + OTP_HELP_TEXT
            )
            try:
                await replace_callback_message(ev, bot, otp_ui_text, buttons=get_otp_numpad_buttons(current_otp))
            except Exception:
                pass
            return

        elif data == "toggle_anime_gif":
            if not is_admin(user_id, bot_cfg):
                await ev.answer("❌ دسترسی غیرمجاز.", alert=True)
                return
            bot_cfg["anime_gif_enabled"] = not bot_cfg.get("anime_gif_enabled", False)
            save_bot_config(bot_cfg)
            if bot_cfg["anime_gif_enabled"]:
                reset_gif_failures()
            await ev.answer("GIFها " + ("روشن شدند." if bot_cfg["anime_gif_enabled"] else "خاموش شدند."))
            await replace_callback_message(ev, bot, "⚙️ **پنل مدیریت ادمین:**", buttons=get_admin_panel_buttons(bot_cfg))
            return

        # ADMIN PANEL BUTTONS
        elif data == "btn_admin_panel":
            if not is_admin(user_id, bot_cfg):
                await ev.answer("❌ دسترسی غیرمجاز.", alert=True)
                return
            buttons = get_admin_panel_buttons(bot_cfg)
            await replace_callback_message(ev, bot, "⚙️ **پنل مدیریت ادمین:**", buttons=buttons)
            return

        elif data == "toggle_mode":
            if not is_admin(user_id, bot_cfg): return
            curr = bot_cfg.get("mode", "private")
            bot_cfg["mode"] = "public" if curr == "private" else "private"
            save_bot_config(bot_cfg)
            await replace_callback_message(ev, bot, "⚙️ **پنل مدیریت ادمین:**", buttons=get_admin_panel_buttons(bot_cfg))
            return

        elif data == "toggle_pub_type":
            if not is_admin(user_id, bot_cfg): return
            curr = bot_cfg.get("public_type", "free")
            bot_cfg["public_type"] = "paid" if curr == "free" else "free"
            save_bot_config(bot_cfg)
            await replace_callback_message(ev, bot, "⚙️ **پنل مدیریت ادمین:**", buttons=get_admin_panel_buttons(bot_cfg))
            return

        elif data == "toggle_trial":
            if not is_admin(user_id, bot_cfg): return
            if "trial" not in bot_cfg: bot_cfg["trial"] = {}
            curr = bot_cfg["trial"].get("enabled", False)
            bot_cfg["trial"]["enabled"] = not curr
            save_bot_config(bot_cfg)
            await replace_callback_message(ev, bot, "⚙️ **پنل مدیریت ادمین:**", buttons=get_admin_panel_buttons(bot_cfg))
            return

        elif data == "toggle_force_join":
            if not is_admin(user_id, bot_cfg):
                return
            fj = bot_cfg.setdefault("force_join", {"enabled": False, "channels": [], "text": "برای استفاده عضو کانال شوید."})
            fj["enabled"] = not bool(fj.get("enabled"))
            bot_cfg["force_join"] = fj
            save_bot_config(bot_cfg)
            await ev.answer("عضویت اجباری " + ("روشن" if fj["enabled"] else "خاموش"))
            await replace_callback_message(ev, bot, "⚙️ **پنل مدیریت ادمین:**", buttons=get_admin_panel_buttons(bot_cfg))
            return

        elif data == "fj_list_channels":
            if not is_admin(user_id, bot_cfg):
                return
            fj = _force_join_cfg(bot_cfg)
            body = "📋 **کانال‌های عضویت اجباری:**\n"
            if not fj["channels"]:
                body += "خالی است."
            else:
                body += "\n".join(f"• `{c}`" for c in fj["channels"])
            body += f"\n\nوضعیت: {'🟢 روشن' if fj['enabled'] else '🔴 خاموش'}"
            await replace_callback_message(
                ev, bot, body,
                buttons=[[Button.inline("🔙 پنل ادمین", b"btn_admin_panel")]],
            )
            return

        elif data in ["set_price", "set_days", "set_trial_hrs", "set_card", "admin_add_wl", "admin_rem_wl", "admin_add_sub", "admin_stop_user", "fj_add_channel", "fj_del_channel", "set_channel_url"]:
            if not is_admin(user_id, bot_cfg): return
            user_admin_states[user_id] = data
            prompts = {
                "set_price": "💰 قیمت جدید اشتراک را به تومان وارد کنید (مثال: `50000`):",
                "set_days": "⏱️ مدت زمان جدید اشتراک را به روز وارد کنید (مثال: `30`):",
                "set_trial_hrs": "⏳ مدت زمان جدید تست رایگان را به ساعت وارد کنید (مثال: `24`):",
                "set_card": "💳 شماره کارت جدید را وارد کنید:",
                "fj_add_channel": "📣 یوزرنیم یا آیدی کانال را بفرست (مثال: `@mychannel` یا `-100123...`):\nربات باید ادمین کانال باشد.",
                "fj_del_channel": "🗑 یوزرنیم/آیدی کانالی که حذف شود را بفرست:",
                "set_channel_url": "🔗 لینک عمومی «کانال ما» را بفرست (مثال: `https://t.me/mychannel`):",
                "admin_add_wl": "➕ آیدی عددی (User ID) کاربر را جهت افزودن به وایت‌لیست وارد کنید:",
                "admin_rem_wl": "➖ آیدی عددی کاربر را جهت حذف از وایت‌لیست وارد کنید:",
                "admin_add_sub": "➕ آیدی کاربر و تعداد روز را با فاصله وارد کنید (مثال: `123456789 30`):",
                "admin_stop_user": "🛑 آیدی عددی کاربر را جهت متوقف کردن سشن وارد کنید:"
            }
            await replace_callback_message(ev, bot, prompts[data], buttons=[[Button.inline("🔙 لغو", b"btn_admin_panel")]])
            return

        elif data == "admin_stats":
            if not is_admin(user_id, bot_cfg): return
            users = bot_dt.get("users", {})
            total_users = len(users)
            online_users = len(active_user_clients)
            wl_count = len(bot_dt.get("whitelist", []))
            pending_pays = len(bot_dt.get("pending_payments", {}))
            stats_text = (
                f"📊 **آمار کلی ربات مدیریت:**\n\n"
                f"👥 کل کاربران ثبت شده: `{total_users}`\n"
                f"⚡ سشن‌های آنلاین و فعال: `{online_users}`\n"
                f"📋 کاربران وایت‌لیست: `{wl_count}`\n"
                f"💳 تراکنش‌های در انتظار تایید: `{pending_pays}`\n\n"
                f"⚙️ **وضعیت سیستم:**\n"
                f"• مود ربات: `{bot_cfg.get('mode', 'private')}`\n"
                f"• مود دسترسی: `{bot_cfg.get('public_type', 'free')}`\n"
                f"• تست رایگان: `{'روشن' if bot_cfg.get('trial', {}).get('enabled') else 'خاموش'}`"
            )
            await replace_callback_message(ev, bot, stats_text, buttons=[[Button.inline("🔙 بازگشت", b"btn_admin_panel")]])
            return

        elif data == "admin_broadcast":
            if not is_admin(user_id, bot_cfg): return
            user_admin_states[user_id] = "admin_broadcast"
            await replace_callback_message(ev, bot, 
                "📢 **ارسال پیام همگانی:**\n\n"
                "لطفاً متن پیامی که می‌خواهید برای تمام کاربران ارسال شود را وارد کنید:\n"
                "(جهت لغو، دستور `/cancel` را بفرستید)",
                buttons=[[Button.inline("🔙 لغو", b"btn_admin_panel")]]
            )
            return

        elif data == "admin_list_users":
            if not is_admin(user_id, bot_cfg): return
            users = bot_dt.get("users", {})
            out = "👥 **لیست کاربران و سشن‌ها:**\n\n"
            for uid, uinfo in users.items():
                running = int(uid) in active_user_clients
                st = "🟢 آنلاین" if running else "🔴 آفلاین"
                exp = uinfo.get("subscription_expire", 0)
                exp_str = "دائم" if exp == -1 else (f"تا {time.strftime('%Y-%m-%d %H:%M', time.localtime(exp))}" if exp > time.time() else "منقضی")
                out += f"• `{uid}` ({uinfo.get('first_name', '')}) ── {st} | اشتراک: {exp_str}\n"
            await replace_callback_message(ev, bot, out[:4000], buttons=[[Button.inline("🔙 بازگشت", b"btn_admin_panel")]])
            return

        elif data == "admin_list_wl":
            if not is_admin(user_id, bot_cfg): return
            wl = bot_dt.get("whitelist", [])
            out = "📋 **لیست وایت‌لیست:**\n\n" + "\n".join([f"• `{x}`" for x in wl])
            await replace_callback_message(ev, bot, out, buttons=[[Button.inline("🔙 بازگشت", b"btn_admin_panel")]])
            return

    @bot.on(events.NewMessage)
    async def _message_handler(ev):
        if ev.text and ev.text.startswith('/'):
            return

        user_id = ev.sender_id
        text = ev.text.strip() if ev.text else ""
        bot_cfg = load_bot_config()
        bot_dt = load_bot_data()

        # 🧮 Prompt handling برای ماشین حساب پنل
        if user_id in user_panel_prompts:
            prompt = user_panel_prompts.pop(user_id, None)
            if prompt and prompt.get("type") == "calc":
                expr = text.strip()
                if not expr:
                    await send_fresh_user_message(bot, user_id, "⚠️ عبارت خالی است.")
                    return
                try:
                    result = format_number(safe_eval(expr))
                    await send_fresh_user_message(bot, user_id, f"🧮 `{expr}` = **{result}**")
                except ZeroDivisionError:
                    await send_fresh_user_message(bot, user_id, "⚠️ تقسیم بر صفر!")
                except Exception:
                    await send_fresh_user_message(bot, user_id, "⚠️ عبارت نامعتبر. مثال: `2*(3+4)`")
                return

        # Handle Info Query State or Direct Forward to Bot
        is_info_query = user_admin_states.get(user_id) == "awaiting_info_query"
        is_forward = bool(getattr(ev, 'forward', None) or getattr(ev, 'fwd_from', None))
        if is_info_query or (is_forward and ev.is_private):
            user_admin_states.pop(user_id, None)
            target_arg = text if not is_forward else None
            info_txt, ent, fwd_ent = await get_info_text_and_entity(bot, ev, target_arg)
            
            buttons = []
            target_uid = getattr(ent, 'id', None) or getattr(fwd_ent, 'id', None)
            if target_uid and is_admin(user_id, bot_cfg):
                wl = bot_dt.get("whitelist", [])
                if target_uid not in wl:
                    buttons.append([Button.inline("➕ افزودن به وایت‌لیست (دسترسی دائم)", f"quick_wl_{target_uid}".encode())])
                else:
                    buttons.append([Button.inline("➖ حذف از وایت‌لیست", f"quick_unwl_{target_uid}".encode())])
            buttons.append([Button.inline("🔙 منوی اصلی", b"btn_main_menu")])
            await send_fresh_user_message(bot, user_id, info_txt, buttons=buttons)
            return

        # Handle Admin Input Prompt States
        if user_id in user_admin_states:
            action = user_admin_states.pop(user_id)
            if action == "set_price":
                try:
                    bot_cfg["subscription"]["price_toman"] = int(text)
                    save_bot_config(bot_cfg)
                    await send_fresh_user_message(bot, user_id, "✅ قیمت جدید اشتراک با موفقیت ثبت شد.")
                except Exception:
                    await send_fresh_user_message(bot, user_id, "❌ قیمت وارد شده معتبر نیست.")
            elif action == "set_days":
                try:
                    bot_cfg["subscription"]["duration_days"] = int(text)
                    save_bot_config(bot_cfg)
                    await send_fresh_user_message(bot, user_id, "✅ مدت زمان جدید اشتراک با موفقیت ثبت شد.")
                except Exception:
                    await send_fresh_user_message(bot, user_id, "❌ عدد وارد شده معتبر نیست.")
            elif action == "set_trial_hrs":
                try:
                    bot_cfg["trial"]["duration_hours"] = int(text)
                    save_bot_config(bot_cfg)
                    await send_fresh_user_message(bot, user_id, "✅ مدت زمان جدید تست رایگان با موفقیت ثبت شد.")
                except Exception:
                    await send_fresh_user_message(bot, user_id, "❌ عدد وارد شده معتبر نیست.")
            elif action == "set_card":
                bot_cfg["card_number"] = text
                save_bot_config(bot_cfg)
                await send_fresh_user_message(bot, user_id, "✅ شماره کارت جدید با موفقیت ثبت شد.")
            elif action == "fj_add_channel":
                ch = text.strip()
                fj = bot_cfg.setdefault("force_join", {"enabled": True, "channels": [], "text": "برای استفاده عضو کانال شوید."})
                chans = list(fj.get("channels") or [])
                if ch not in chans:
                    chans.append(ch)
                fj["channels"] = chans
                fj["enabled"] = True
                bot_cfg["force_join"] = fj
                save_bot_config(bot_cfg)
                await send_fresh_user_message(bot, user_id, f"✅ کانال `{ch}` اضافه و عضویت اجباری روشن شد.")
            elif action == "fj_del_channel":
                ch = text.strip()
                fj = bot_cfg.setdefault("force_join", {"enabled": False, "channels": [], "text": "برای استفاده عضو کانال شوید."})
                chans = [c for c in (fj.get("channels") or []) if c != ch]
                fj["channels"] = chans
                if not chans:
                    fj["enabled"] = False
                bot_cfg["force_join"] = fj
                save_bot_config(bot_cfg)
                await send_fresh_user_message(bot, user_id, f"✅ `{ch}` از لیست حذف شد.")
            elif action == "set_channel_url":
                bot_cfg["channel_url"] = text.strip()
                save_bot_config(bot_cfg)
                await send_fresh_user_message(bot, user_id, f"✅ لینک کانال ما ذخیره شد:\n{text.strip()}")
            elif action == "admin_add_wl":
                try:
                    target_uid = int(text)
                    async with get_bot_data_lock():
                        bot_dt = load_bot_data()
                        if target_uid not in bot_dt["whitelist"]:
                            bot_dt["whitelist"].append(target_uid)
                        uid_str = str(target_uid)
                        bot_dt["users"].setdefault(uid_str, {})
                        bot_dt["users"][uid_str]["subscription_expire"] = -1
                        save_bot_data(bot_dt)
                    await send_fresh_user_message(bot, user_id, f"✅ کاربر `{target_uid}` با موفقیت به وایت‌لیست اضافه شد (دسترسی دائم فعال شد).")
                except Exception:
                    await send_fresh_user_message(bot, user_id, "❌ آیدی وارد شده معتبر نیست.")
            elif action == "admin_rem_wl":
                try:
                    target_uid = int(text)
                    async with get_bot_data_lock():
                        bot_dt = load_bot_data()
                        if target_uid in bot_dt["whitelist"]:
                            bot_dt["whitelist"].remove(target_uid)
                        uid_str = str(target_uid)
                        if uid_str in bot_dt["users"] and bot_dt["users"][uid_str].get("subscription_expire") == -1:
                            bot_dt["users"][uid_str]["subscription_expire"] = 0
                        save_bot_data(bot_dt)
                    await send_fresh_user_message(bot, user_id, f"✅ کاربر `{target_uid}` از وایت‌لیست حذف شد.")
                except Exception:
                    await send_fresh_user_message(bot, user_id, "❌ آیدی وارد شده معتبر نیست.")
            elif action == "admin_add_sub":
                try:
                    parts = text.split()
                    target_uid = int(parts[0])
                    days = int(parts[1])
                    uid_str = str(target_uid)
                    async with get_bot_data_lock():
                        bot_dt = load_bot_data()
                        u_info = bot_dt["users"].get(uid_str, {})
                        curr_exp = u_info.get("subscription_expire", 0)
                        base_t = max(time.time(), curr_exp)
                        u_info["subscription_expire"] = base_t + days * 86400
                        bot_dt["users"][uid_str] = u_info
                        save_bot_data(bot_dt)
                    await send_fresh_user_message(bot, user_id, f"✅ {days} روز اشتراک با موفقیت برای کاربر `{target_uid}` فعال شد.")
                except Exception:
                    await send_fresh_user_message(bot, user_id, "❌ فرمت وارد شده اشتباه است. مثال: `123456789 30`")
            elif action == "admin_stop_user":
                try:
                    target_uid = int(text)
                    await stop_user_client(target_uid, logout=True)
                    await send_fresh_user_message(bot, user_id, f"🛑 سشن کاربر `{target_uid}` متوقف و لاگ‌اوت شد.")
                except Exception as e:
                    await send_fresh_user_message(bot, user_id, f"❌ خطا در متوقف سازی سشن: {e}")
            elif action == "admin_broadcast":
                users = bot_dt.get("users", {})
                sent_count = 0
                failed_count = 0
                progress_msg = await send_fresh_user_message(bot, user_id, "⏳ در حال ارسال پیام همگانی به تمامی کاربران...")
                for target_uid_str in list(users.keys()):
                    try:
                        t_uid = int(target_uid_str)
                        await bot.send_message(t_uid, f"📢 **اطلاعیه مدیریت:**\n\n{text}")
                        sent_count += 1
                        await asyncio.sleep(0.05)
                    except Exception:
                        failed_count += 1
                await progress_msg.edit(f"✅ پیام همگانی با موفقیت ارسال شد.\n\n📤 موفق: `{sent_count}`\n❌ ناموفق: `{failed_count}`")
            return

        # Handle Receipt Submission
        if user_id in user_login_states and user_login_states[user_id].get("step") == "AWAITING_RECEIPT":
            state = user_login_states[user_id]
            pid = state.get("payment_id")
            await send_fresh_user_message(bot, user_id, "✅ **فیش واریزی شما دریافت شد.** لطفا منتظر بررسی و تایید ادمین باشید.")
            await notify_admin_receipt(bot, pid, user_id, ev, bot_cfg, bot_dt)
            return

        # Handle Login States
        if user_id in user_login_states:
            state = user_login_states[user_id]
            step = state.get("step")
            cancel_btn = [[Button.inline("❌ انصراف", b"cancel_login")]]

            if step == "ENTER_PHONE":
                # شماره فقط از Contact خود کاربر پذیرفته می‌شود؛ ارسال Contact با رضایت صریح انجام می‌شود.
                contact = getattr(getattr(ev, "message", None), "media", None)
                if isinstance(contact, MessageMediaContact):
                    if not contact.user_id or int(contact.user_id) != int(user_id):
                        await send_fresh_user_message(bot, user_id, "❌ فقط شماره‌ی متعلق به حساب خودتان پذیرفته می‌شود.", buttons=[[Button.text("❌ انصراف")]])
                        return
                    phone = contact.phone_number or ""
                else:
                    if text.strip() == "❌ انصراف":
                        await cleanup_user_login_state(user_id)
                        await _drop_reply_keyboard(bot, user_id)
                        await send_fresh_user_message(bot, user_id, "❌ فرآیند ورود لغو شد.", buttons=get_main_menu_buttons(user_id, bot_cfg, bot_dt))
                        return
                    phone = text.strip()
                phone = re.sub(r"\s+", "", phone)
                if phone and not phone.startswith("+"):
                    phone = "+" + phone
                if not re.fullmatch(r"\+[0-9]{7,15}", phone):
                    await send_fresh_user_message(bot, user_id, "⚠️ شماره معتبر نیست. از دکمه ارسال شماره من استفاده کن.", buttons=[[Button.request_phone("📱 ارسال شماره من")], [Button.text("❌ انصراف")]])
                    return
                now = time.time()
                last_req = last_code_request_time.get(user_id, 0)
                if now - last_req < 30:
                    wait_s = int(30 - (now - last_req))
                    await send_fresh_user_message(bot, user_id, f"⏳ لطفاً {wait_s} ثانیه دیگر جهت درخواست مجدد کد شکیبا باشید.", buttons=cancel_btn)
                    return
                last_code_request_time[user_id] = now

                state["phone"] = phone
                api_id = state["api_id"]
                api_hash = state["api_hash"]
                device_model = state.get("device_model", DEFAULT_DEVICE_MODEL)
                system_version = state.get("system_version", DEFAULT_SYSTEM_VERSION)
                app_version = state.get("app_version", DEFAULT_APP_VERSION)
                lang_code = state.get("lang_code", "en")
                system_lang_code = state.get("system_lang_code", "en")

                await send_fresh_user_message(bot, user_id, "⚡ در حال اتصال به سرور تلگرام و ارسال کد تایید...", buttons=Button.clear())
                proxy_kw = get_proxy_kwargs(main_config)
                temp_client = TelegramClient(
                    state.get("login_session_prefix") or f"sessions/session_{user_id}_login",
                    api_id,
                    api_hash,
                    device_model=device_model,
                    system_version=system_version,
                    app_version=app_version,
                    lang_code=lang_code,
                    system_lang_code=system_lang_code,
                    **proxy_kw
                )
                # قبل از اولین await در state ثبتش کن تا cleanup در خطای
                # connect/send_code_request بتواند اتصال نیمه‌کاره را ببندد.
                state["temp_client"] = temp_client
                try:
                    await temp_client.connect()
                    res = await temp_client.send_code_request(phone)
                    state["phone_code_hash"] = res.phone_code_hash
                    state["step"] = "ENTER_OTP"
                    state["entered_otp"] = ""
                    
                    formatted_display = format_otp_slots("")
                    otp_msg_text = (
                        "📩 **کد تایید ورود به تلگرام شما ارسال شد!**\n\n"
                        "🔢 **کد وارد شده (چپ به راست):**\n"
                        f"```{formatted_display}```\n\n"
                        + OTP_HELP_TEXT + "\n"
                        "🔒 پیام‌های شما بلافاصله پس از دریافت جهت حفظ امنیت حذف خواهند شد."
                    )
                    await send_fresh_user_message(bot, user_id, otp_msg_text, buttons=get_otp_numpad_buttons(""))
                except PhoneNumberInvalidError:
                    try:
                        await temp_client.disconnect()
                    except Exception:
                        pass
                    finally:
                        if state.get("temp_client") is temp_client:
                            state.pop("temp_client", None)
                    if state.get("login_session_prefix"):
                        _remove_login_session_files(state["login_session_prefix"])
                    await send_fresh_user_message(bot, user_id, "❌ شماره تلفن وارد شده معتبر نیست. لطفاً مجدداً شماره تلفن را وارد کنید:", buttons=cancel_btn)
                except FloodWaitError as exc:
                    await cleanup_user_login_state(user_id)
                    await send_fresh_user_message(bot, user_id, _flood_text(exc.seconds))
                except Exception as e:
                    await cleanup_user_login_state(user_id)
                    await send_fresh_user_message(bot, user_id, f"❌ خطا در ارسال کد تایید: {e}\nلطفاً مجدداً تلاش کنید.")

            elif step == "ENTER_OTP":
                try:
                    await ev.delete()
                except Exception:
                    pass

                raw_txt = convert_persian_digits(text or "")
                otp_code = "".join(re.findall(r'\d', raw_txt))
                if not otp_code or len(otp_code) < 4:
                    await send_fresh_user_message(bot, user_id, "❌ کد تایید معتبر نیست. لطفاً از کیبورد شیشه‌ای استفاده کنید یا ارقام را با فاصله/اعداد فارسی ارسال نمایید:", buttons=get_otp_numpad_buttons(""))
                    return

                await process_otp_sign_in(ev, user_id, otp_code, state, main_config, bot)

            elif step == "ENTER_2FA":
                try:
                    await ev.delete()
                except Exception:
                    pass

                password = text
                temp_client = state.get("temp_client")
                if temp_client is None:
                    await cleanup_user_login_state(user_id)
                    await send_fresh_user_message(
                        bot, user_id, "⚠️ جلسه‌ی ورود منقضی شده. دوباره از منوی اصلی شروع کنید.",
                        buttons=get_main_menu_buttons(user_id, load_bot_config(), load_bot_data()))
                    return

                try:
                    await temp_client.sign_in(password=password)
                except PasswordHashInvalidError:
                    await send_fresh_user_message(bot, user_id, "❌ رمز عبور دو مرحله‌ای اشتباه است. لطفاً مجدداً وارد کنید:", buttons=cancel_btn)
                    return
                except FloodWaitError as exc:
                    await send_fresh_user_message(bot, user_id, _flood_text(exc.seconds), buttons=cancel_btn)
                    return
                except Exception as exc:
                    await cleanup_user_login_state(user_id)
                    await send_fresh_user_message(bot, user_id, f"❌ خطا در ورود: {exc}")
                    return

                await _complete_login(bot, user_id, state, main_config, via_2fa=True)

    # Start background auto-resumption and subscription monitor
    asyncio.create_task(resume_all_sessions(main_config))
    # # asyncio.create_task(_warmup_after_resume())  # safe task
    
    async def _notify_user(uid: int, msg: str):
        try:
            await bot.send_message(uid, msg)
        except Exception as e:
            print(f"[!] Notification error to {uid}: {e}")
    asyncio.create_task(subscription_monitor_loop(_notify_user))
    asyncio.create_task(login_state_janitor())

    set_bot_loop(asyncio.get_running_loop())

    async def _web_requests_loop():
        while True:
            try:
                await process_web_requests(bot)
            except Exception as e:
                print(f"[!] web requests: {type(e).__name__}: {e}")
            await asyncio.sleep(10)
    asyncio.create_task(_web_requests_loop())

    # وب‌پنل (اختیاری)
    if os.getenv("PANEL_URL") or os.getenv("PANEL_PORT") or os.getenv("ENABLE_WEBPANEL") == "1":
        try:
            from webpanel import start as start_webpanel
            start_webpanel()
            print("[+] Web panel started")
        except Exception as e:
            print(f"[!] Web panel failed to start: {e}")

    print("[+] MultiSession Management Bot is fully running and ready. Waiting for events...")
    await bot.run_until_disconnected()