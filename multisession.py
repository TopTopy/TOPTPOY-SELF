import os
import sys
import json
import time
import asyncio
import tempfile
import threading
import weakref
from pathlib import Path
from typing import Dict, Tuple, Optional, Callable
from telethon import TelegramClient, events
from telethon.errors import RPCError
from telethon.sessions import StringSession

from modules.autocatch import autocatch_command, handle_autocatch_trigger
from modules.autobat import autobat_command, handle_autobat_trigger, handle_manual_bat
from modules.automeow import automeow_command, resume_automeow_tasks, process_schedule_event
from modules.autofish import autofish_command, resume_autofish_tasks, process_fish_schedule_event
from modules.autofridge import autofridge_command, resume_autofridge_tasks, process_fridge_schedule_event
from modules.show import show_command
from modules.sched import sched_command
from modules.alias import alias_command, resolve_alias
from modules.self_repeat import handle_self_repeat_command, resume_self_repeat
from modules.info import info_command
from modules.proxy import get_proxy_kwargs
from modules.extras import resume_extras

# File paths and directory definitions
BOT_CONFIG_FILE = Path("bot_config.json")
EXAMPLE_BOT_CONFIG_FILE = Path("bot_config.example.json")
BOT_DATA_FILE = Path("bot_data.json")
SESSIONS_DIR = Path("sessions")
SETTINGS_DIR = Path("settings")

# Global dict tracking currently active Telethon client instances for each user
active_user_clients: Dict[int, TelegramClient] = {}

# قفل هر کاربر: جلوگیری از اتصال همزمان دو بار یک سشن (مثلاً resume و دکمه‌ی ورود با هم)
# Weak references avoid retaining one lock for every historical user.
_start_locks = weakref.WeakValueDictionary()
# دلیل آخرین شکست شروع سشن: "unauthorized" یعنی سشن معتبر نیست (نه خطای موقتی شبکه)
last_start_failure: Dict[int, str] = {}


def get_owner_api(bot_config: dict) -> tuple:
    """API مالک (از bot_config) — تنها منبع api_id/api_hash برای همه‌ی کاربران."""
    owner_id = bot_config.get("owner_api_id") or bot_config.get("bot_api_id")
    owner_hash = bot_config.get("owner_api_hash") or bot_config.get("bot_api_hash")
    return owner_id, owner_hash

# یوزرنیم ربات واسط (برای پنل شیشه‌ای). bot_manager بعد از بالا اومدن ربات ست می‌کنه.
PANEL_BOT_USERNAME: Optional[str] = None


def set_panel_bot_username(username: Optional[str]) -> None:
    global PANEL_BOT_USERNAME
    PANEL_BOT_USERNAME = username


async def send_inline_panel(client: TelegramClient, chat_id: int) -> Tuple[bool, str]:
    """
    اکانت کاربری نمی‌تونه دکمه شیشه‌ای بفرسته؛ پس از ربات واسط (Inline Mode) نتیجه می‌گیره
    و توی چت می‌فرسته. chat_id داخل query فرستاده می‌شه تا پنل بدونه توی کدوم چته.
    """
    bot_username = PANEL_BOT_USERNAME
    if not bot_username:
        cfg = load_bot_config()
        bot_username = cfg.get("panel_bot_username") or cfg.get("bot_username")
    if not bot_username:
        return False, "یوزرنیم ربات واسط مشخص نیست."
    try:
        results = await client.inline_query(bot_username, str(chat_id))
        if not results:
            return False, "ربات واسط جواب نداد. Inline Mode ربات روشنه؟ (BotFather → /setinline)"
        await results[0].click(chat_id)
        return True, "ok"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _cancel_user_tasks(uid: int) -> None:
    """
    وقتی سشن کاربر قطع می‌شه (لاگ‌اوت / انقضای اشتراک) تسک‌های در حال اجرای اون کاربر هم باید
    متوقف بشن؛ وگرنه روی یک کلاینت قطع‌شده تا ابد خطا می‌دن.
    تنظیمات روی دیسک دست‌نخورده می‌مونه تا با لاگین بعدی دوباره resume بشن.
    """
    registries = []
    try:
        from modules.automeow import active_meow_loops
        registries.append(active_meow_loops)
    except Exception:
        pass
    try:
        from modules.autofish import fish_tasks
        registries.append(fish_tasks)
    except Exception:
        pass
    try:
        from modules.autofridge import fridge_tasks
        registries.append(fridge_tasks)
    except Exception:
        pass
    for reg in registries:
        for key in [k for k in list(reg.keys()) if isinstance(k, tuple) and k and k[0] == uid]:
            task = reg.pop(key, None)
            if task and not task.done():
                task.cancel()
    try:
        from modules.extras import cancel_tasks as cancel_extra_tasks
        cancel_extra_tasks(uid)
    except Exception:
        pass
    try:
        from modules.self_repeat import _tasks as _sr_tasks
        for key in [k for k in list(_sr_tasks) if isinstance(k, tuple) and k and k[0] == uid]:
            task = _sr_tasks.pop(key, None)
            if task and not task.done():
                task.cancel()
    except Exception:
        pass
    try:
        from modules.clock import _clock_tasks
        task = _clock_tasks.pop(uid, None)
        if task and not task.done():
            task.cancel()
    except Exception:
        pass

def ensure_environment_directories() -> None:
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
    if hasattr(os, 'chmod'):
        try:
            os.chmod(SESSIONS_DIR, 0o700)
            os.chmod(SETTINGS_DIR, 0o700)
        except Exception:
            pass

def load_bot_config() -> dict:
    """خواندن bot_config: اول PostgreSQL، بعد فایل، بعد env."""
    ensure_environment_directories()
    cfg = {}
    # 1) DB
    try:
        from cluster_db import get_db
        rec = get_db().get("config", "bot_config", None)
        if isinstance(rec, dict) and rec:
            cfg = dict(rec)
    except Exception as exc:
        print(f"[!] load bot_config from DB: {type(exc).__name__}: {exc}")

    # 2) فایل
    if not cfg:
        if not BOT_CONFIG_FILE.exists():
            if EXAMPLE_BOT_CONFIG_FILE.exists():
                template_text = EXAMPLE_BOT_CONFIG_FILE.read_text(encoding="utf-8")
                BOT_CONFIG_FILE.write_text(template_text, encoding="utf-8")
            else:
                print(f"[!] Critical Error: Template file '{EXAMPLE_BOT_CONFIG_FILE}' is missing!")
                sys.exit(1)
        try:
            with open(BOT_CONFIG_FILE, "r", encoding="utf-8") as file_stream:
                cfg = json.load(file_stream)
            if not isinstance(cfg, dict):
                cfg = {}
        except Exception as config_err:
            print(f"[!] Critical Error: Could not read '{BOT_CONFIG_FILE}': {config_err}")
            sys.exit(1)
    else:
        # همگام‌سازی فایل از DB
        try:
            _atomic_write_json(BOT_CONFIG_FILE, cfg)
        except Exception:
            pass

    # اولویت با متغیرهای محیطی (Railway) برای اسرار
    env_token = (os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    if env_token:
        cfg["bot_token"] = env_token
    env_admin = (os.getenv("ADMIN_ID") or "").strip()
    if env_admin:
        try:
            cfg["admin_id"] = int(env_admin)
        except ValueError:
            pass
    env_api_id = (os.getenv("API_ID") or os.getenv("BOT_API_ID") or os.getenv("TG_API_ID") or "").strip()
    if env_api_id:
        try:
            cfg["bot_api_id"] = int(env_api_id)
        except ValueError:
            pass
    env_api_hash = (os.getenv("API_HASH") or os.getenv("BOT_API_HASH") or os.getenv("TG_API_HASH") or "").strip()
    if env_api_hash:
        cfg["bot_api_hash"] = env_api_hash
    cfg["card_number"] = "5892101760002549"

    return cfg

def _atomic_write_json(path: Path, payload: dict) -> None:
    """Atomically persist JSON using a unique temporary file.

    A failed write is raised to the caller; it is never reported as success.
    """
    ensure_environment_directories()
    fd = None
    tmp_name = None
    try:
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
        )
        with os.fdopen(fd, "w", encoding="utf-8") as file_stream:
            fd = None
            json.dump(payload, file_stream, ensure_ascii=False, indent=2)
            file_stream.flush()
            os.fsync(file_stream.fileno())
        os.replace(tmp_name, path)
        tmp_name = None
        # Best-effort sync of the containing directory on POSIX.
        try:
            dir_fd = os.open(str(path.parent), getattr(os, "O_DIRECTORY", 0) | os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except (AttributeError, OSError):
            pass
    except Exception as save_err:
        raise RuntimeError(f"ذخیره‌سازی فایل {path} ناموفق بود: {save_err}") from save_err
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if tmp_name is not None:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


def save_bot_config(config_payload: dict) -> None:
    if not isinstance(config_payload, dict):
        raise TypeError("bot_config باید یک شیء از نوع dict باشد.")
    _atomic_write_json(BOT_CONFIG_FILE, config_payload)
    try:
        from cluster_db import get_db
        get_db().put("config", "bot_config", config_payload)
    except Exception as exc:
        print(f"[!] save bot_config to DB failed: {type(exc).__name__}: {exc}")


_bot_data_lock = None


_bot_loop = None
_web_write_lock = threading.Lock()


def set_bot_loop(loop) -> None:
    global _bot_loop
    _bot_loop = loop


def update_bot_data_from_thread(mutate):
    """خواندن، تغییر و ذخیره‌ی اتمی bot_data از ترد وب‌پنل."""
    def _apply():
        data = load_bot_data()
        result = mutate(data)
        save_bot_data(data)
        return result

    if _bot_loop is not None and _bot_loop.is_running():
        async def _locked():
            async with get_bot_data_lock():
                return _apply()
        return asyncio.run_coroutine_threadsafe(_locked(), _bot_loop).result(15)
    with _web_write_lock:
        return _apply()


def get_bot_data_lock() -> asyncio.Lock:
    global _bot_data_lock
    if _bot_data_lock is None:
        _bot_data_lock = asyncio.Lock()
    return _bot_data_lock


def _bot_data_default() -> dict:
    return {
        "users": {},
        "whitelist": [],
        "pending_payments": {},
    }


def _normalize_bot_data(stored_data: dict, source: str = "bot_data") -> dict:
    default_schema = _bot_data_default()
    if not isinstance(stored_data, dict):
        raise RuntimeError(f"ساختار {source} معتبر نیست؛ انتظار یک شیء JSON وجود داشت.")
    expected_types = {
        "users": dict,
        "whitelist": list,
        "pending_payments": dict,
    }
    for key, default_value in default_schema.items():
        if key not in stored_data:
            stored_data[key] = default_value
        elif not isinstance(stored_data[key], expected_types[key]):
            raise RuntimeError(
                f"ساختار بخش '{key}' در {source} معتبر نیست؛ "
                "برای جلوگیری از آسیب به اطلاعات، داده تغییر داده نشد."
            )
    return stored_data


def load_bot_data() -> dict:
    ensure_environment_directories()
    default_schema = _bot_data_default()

    # اولویت: PostgreSQL اگر DATABASE_URL باشد
    try:
        from cluster_db import get_db, using_postgres
        if using_postgres():
            rec = get_db().get("bot_data", "main", None)
            # گاهی jsonb به‌صورت str برمی‌گردد
            if isinstance(rec, str):
                try:
                    rec = json.loads(rec)
                except Exception:
                    rec = None
            if isinstance(rec, dict) and rec:
                return _normalize_bot_data(rec, "postgres:bot_data")
            # مهاجرت یک‌باره از فایل محلی اگر وجود داشته باشد
            if BOT_DATA_FILE.exists():
                try:
                    with open(BOT_DATA_FILE, "r", encoding="utf-8") as file_stream:
                        stored_data = json.load(file_stream)
                    stored_data = _normalize_bot_data(stored_data, str(BOT_DATA_FILE))
                    get_db().put("bot_data", "main", stored_data)
                    # فقط یک‌بار در عمر پروسس لاگ کن
                    if not getattr(load_bot_data, "_migrated_logged", False):
                        print("[+] bot_data از فایل به PostgreSQL منتقل شد.")
                        load_bot_data._migrated_logged = True
                    return stored_data
                except Exception as mig_err:
                    print(f"[!] مهاجرت bot_data به PG ناموفق: {mig_err}")
            return dict(default_schema)
    except Exception as pg_err:
        # اگر PG در دسترس نبود، به فایل برگرد
        if "DATABASE_URL" in os.environ or "POSTGRES_URL" in os.environ:
            print(f"[!] خواندن bot_data از PostgreSQL: {pg_err}")

    if BOT_DATA_FILE.exists():
        try:
            with open(BOT_DATA_FILE, "r", encoding="utf-8") as file_stream:
                stored_data = json.load(file_stream)
        except (OSError, UnicodeError, json.JSONDecodeError) as read_err:
            raise RuntimeError(
                f"فایل {BOT_DATA_FILE} قابل خواندن نیست؛ فایل اصلی حفظ شده و برای جلوگیری "
                "از پاک‌شدن اطلاعات، اجرای عملیات متوقف شد. ابتدا فایل را از بکاپ بازیابی کنید."
            ) from read_err
        return _normalize_bot_data(stored_data, str(BOT_DATA_FILE))
    return default_schema


def save_bot_data(data_payload: dict) -> None:
    if not isinstance(data_payload, dict):
        raise TypeError("bot_data باید یک شیء از نوع dict باشد.")
    # همیشه فایل + DB (تا اگر یکی نبود داده نپرد)
    try:
        _atomic_write_json(BOT_DATA_FILE, data_payload)
    except Exception as file_err:
        print(f"[!] ذخیره bot_data در فایل: {file_err}")
    try:
        from cluster_db import get_db
        get_db().put("bot_data", "main", data_payload)
    except Exception as pg_err:
        print(f"[!] ذخیره bot_data در PostgreSQL: {pg_err}")


def is_admin(user_id: int, bot_config: dict) -> bool:
    primary_admin_id = bot_config.get("admin_id", 0)
    return str(user_id) == str(primary_admin_id) or user_id == primary_admin_id

def can_user_access(user_id: int, bot_config: dict, bot_data: dict) -> bool:
    if is_admin(user_id, bot_config):
        return True
    user_key = str(user_id)
    user_data = bot_data.get("users", {}).get(user_key, {})
    expiration_timestamp = user_data.get("subscription_expire", 0)
    current_mode = bot_config.get("mode", "private")

    if current_mode == "private":
        whitelisted_ids = [str(item) for item in bot_data.get("whitelist", [])]
        if user_key in whitelisted_ids:
            return True
        if user_data.get("phone") and user_data.get("active", False):
            if expiration_timestamp == -1:
                return True
        return False
    elif current_mode == "public":
        public_sub_type = bot_config.get("public_type", "free")
        if public_sub_type == "free":
            return True
        elif public_sub_type == "paid":
            return expiration_timestamp > time.time()
    return False

def attach_selfbot_handlers(client: TelegramClient, user_id: int) -> None:
    client.uid = user_id

    # ═══════════════════════════════════════════════════════════════
    # 🇮🇷 دستورات فارسی (نسخه نهایی)
    # ═══════════════════════════════════════════════════════════════
    @client.on(events.NewMessage(pattern=r'^\.[^\.]', outgoing=True))
    async def _persian_handler(event):
        try:
            text = (event.raw_text or "").strip()

            # 🎛 .پنل رو هندلر مخصوص خودش جواب می‌ده
            if text == ".پنل":
                return
            
            # 🆕 دستورات ساعت رو به _clock_handler واگذار کن
            if text.startswith(".ساعت") or text.startswith(".فونت"):
                return

            # 🔁 .سلف رو هندلر مخصوص خودش جواب می‌ده
            if text == ".سلف" or text.startswith(".سلف "):
                return
            
            if text == ".راهنما":
                help_text = (
                    "📚 **راهنمای دستورات فارسی SelfSazNuLlBoT-Self**\n\n"
                    "🐱 **میو خودکار:**\n"
                    "`.میو خودکار روشن` ── فعال‌سازی\n"
                    "`.میو خودکار خاموش` ── غیرفعال‌سازی\n"
                    "`.میو روشن` / `.میو خاموش` ── میانبر\n\n"
                    "🐟 **ماهی‌گیری:**\n"
                    "`.ماهی فروش` ── ماهیگیری + فروش\n"
                    "`.ماهی پیشی` ── ماهیگیری + غذادادن\n"
                    "`.ماهی یخچال` ── ماهیگیری + یخچال\n"
                    "`.ماهی خاموش` ── غیرفعال‌سازی\n\n"
                    "🧊 **یخچال خودکار:**\n"
                    "`.یخچال فروش` ── پخت + فروش\n"
                    "`.یخچال پیشی` ── پخت + غذادادن\n"
                    "`.یخچال خاموش` ── غیرفعال‌سازی\n\n"
                    "🆘 **نجات پیشی:**\n"
                    "`.نجات روشن` / `.نجات خاموش`\n\n"
                    "👁 **حالت مخفی:**\n"
                    "`.حالت مخفی` ── خاموش کردن پاسخ‌ها\n"
                    "`.نمایش` ── روشن کردن پاسخ‌ها\n\n"
                    "⏰ **ساعت:**\n"
                    "`.ساعت روشن` / `.ساعت خاموش`\n\n"
                    "🎛 **پنل شیشه‌ای:**\n"
                    "`.پنل` ── نمایش پنل دکمه‌ای (از طریق ربات واسط)\n\n"
                    "📊 **سایر:**\n"
                    "`.وضعیت` ── وضعیت فعلی\n"
                    "`.راهنما` ── همین راهنما"
                )
                try: await event.respond(help_text)
                except: pass
                return
            
            if text == ".وضعیت":
                try:
                    from main import status_command
                    await status_command(event)
                except: pass
                return
            
            # 🆕 حالت مخفی و نمایش — مستقیم set_show_mode
            if text == ".حالت مخفی":
                try:
                    from modules.show import set_show_mode
                    set_show_mode(user_id, False)
                    try:
                        note = await event.respond("👁️ **حالت مخفی روشن شد.** پاسخ‌های بعدی حذف خواهند شد.")
                        await asyncio.sleep(2)
                        await event.delete()
                        await note.delete()
                    except: pass
                except Exception as e:
                    print(f"[!] Show off error: {e}")
                return
            
            if text == ".نمایش":
                try:
                    from modules.show import set_show_mode
                    set_show_mode(user_id, True)
                    try:
                        await event.respond("👁️ **حالت نمایش روشن شد.** پاسخ‌ها نمایش داده خواهند شد.")
                    except: pass
                except Exception as e:
                    print(f"[!] Show on error: {e}")
                return
            
            from modules.automeow import automeow_command
            from modules.autofish import autofish_command
            from modules.autofridge import autofridge_command
            from modules.autocatch import autocatch_command
            
            translate = {
                ".میو خودکار روشن": ("/automeow instant", automeow_command),
                ".میو خودکار خاموش": ("/automeow off", automeow_command),
                ".میو روشن": ("/automeow instant", automeow_command),
                ".میو خاموش": ("/automeow off", automeow_command),
                ".ماهی فروش": ("/autofish sell instant", autofish_command),
                ".ماهی پیشی": ("/autofish feed instant", autofish_command),
                ".ماهی یخچال": ("/autofish fridge instant", autofish_command),
                ".ماهی خاموش": ("/autofish off", autofish_command),
                ".نجات روشن": ("/autocatch on", autocatch_command),
                ".نجات خاموش": ("/autocatch off", autocatch_command),
                ".یخچال فروش": ("/autofridge sell instant", autofridge_command),
                ".یخچال پیشی": ("/autofridge feed instant", autofridge_command),
                ".یخچال خاموش": ("/autofridge off", autofridge_command),
            }
            
            if text in translate:
                eng_text, func = translate[text]
                original_text = event.message.message
                try:
                    event.message.message = eng_text
                    await func(event)
                except Exception as e:
                    print(f"[!] خطا در اجرای دستور فارسی: {e}")
                finally:
                    event.message.message = original_text
                return
            
            # همه ماژول‌های دستور فارسی
            from modules.textmode import is_textmode_command, handle_command as textmode_handle_command
            from modules.tabchi import is_tabchi_command, handle_command as tabchi_handle_command
            from modules.guard import is_guard_command, handle_command as guard_handle_command
            from modules.cleaner import is_cleaner_command, handle_command as cleaner_handle_command
            from modules.downloader import is_downloader_command, handle_command as downloader_handle_command
            from modules.tools import is_tools_command, handle_command as tools_handle_command
            from modules.news import is_news_command, handle_command as news_handle_command
            from modules.shoptools import is_shop_command, handle_command as shop_handle_command
            from modules.watch import is_watch_command, handle_command as watch_handle_command
            from modules.joinqueue import is_join_command, handle_command as join_handle_command
            from modules.autodelete import is_autodelete_command, handle_command as autodelete_handle_command
            from modules.fun_edit import is_fun_edit_command, handle_command as fun_edit_handle_command
            from modules.backup import is_backup_command, handle_command as backup_handle_command
            from modules.extras import is_extras_command, handle_command as extras_handle_command
            for check, handler, name in (
                (is_textmode_command, textmode_handle_command, "textmode"),
                (is_tabchi_command, tabchi_handle_command, "tabchi"),
                (is_guard_command, guard_handle_command, "guard"),
                (is_cleaner_command, cleaner_handle_command, "cleaner"),
                (is_downloader_command, downloader_handle_command, "downloader"),
                (is_tools_command, tools_handle_command, "tools"),
                (is_news_command, news_handle_command, "news"),
                (is_shop_command, shop_handle_command, "shop"),
                (is_watch_command, watch_handle_command, "watch"),
                (is_join_command, join_handle_command, "join"),
                (is_autodelete_command, autodelete_handle_command, "autodelete"),
                (is_fun_edit_command, fun_edit_handle_command, "fun_edit"),
                (is_backup_command, backup_handle_command, "backup"),
                (is_extras_command, extras_handle_command, "extras"),
            ):
                if check(text):
                    try:
                        from modules.show import run_command
                        await run_command(handler, name, event, event.client, user_id, text)
                    except Exception as err:
                        print(f"[!] {name} command error (user {user_id}): {type(err).__name__}: {err}")
                    return
            # هر متن ناشناخته‌ی دیگر بی‌صدا رد می‌شود
                
        except Exception as e:
            err = str(e)
            if "UserBannedInChannel" in err or "ALLOW_PAYMENT" in err:
                print(f"[i] Persian handler: چت محدود")
            else:
                print(f"[!] Persian handler: {e}")

    # ═══════════════════════════════════════════════════════════════

    @client.on(events.NewMessage)
    async def _automeow_schedule_listener(event):
        await process_schedule_event(event)

    @client.on(events.NewMessage)
    async def _autofish_schedule_listener(event):
        await process_fish_schedule_event(event)

    @client.on(events.NewMessage)
    async def _autofridge_schedule_listener(event):
        await process_fridge_schedule_event(event)

    @client.on(events.NewMessage)
    async def _autocatch_trigger_new(event):
        await handle_autocatch_trigger(event, is_edit=False)

    @client.on(events.MessageEdited)
    async def _autocatch_trigger_edit(event):
        await handle_autocatch_trigger(event, is_edit=True)

    @client.on(events.NewMessage)
    async def _autobat_trigger_new(event):
        await handle_autobat_trigger(event)

    @client.on(events.NewMessage(pattern='(?i)^/?automeow($|\\s+)'))
    async def _automeow_handler(event):
        await automeow_command(event)

    @client.on(events.NewMessage(pattern='(?i)^/?autofish($|\\s+)'))
    async def _autofish_handler(event):
        await autofish_command(event)

    @client.on(events.NewMessage(pattern='(?i)^/?autofridge($|\\s+)'))
    async def _autofridge_handler(event):
        await autofridge_command(event)

    @client.on(events.NewMessage(pattern='(?i)^/?autocatch($|\\s+)'))
    async def _autocatch_handler(event):
        await autocatch_command(event)

    @client.on(events.NewMessage(pattern='(?i)^/?autobat($|\\s+)'))
    async def _autobat_handler(event):
        await autobat_command(event)

    @client.on(events.NewMessage(outgoing=True))
    async def _manual_bat_handler(event):
        try:
            await handle_manual_bat(event)
        except Exception as bat_err:
            print(f"[!] Manual bat error (user {user_id}): {bat_err}")

    @client.on(events.NewMessage(pattern='(?i)^/?show(?:\\s+(.+))?'))
    async def _show_handler(event):
        await show_command(event)

    @client.on(events.NewMessage(pattern='(?i)^/?sched(?:\\s+(.+))?'))
    async def _sched_handler(event):
        await sched_command(event)

    @client.on(events.NewMessage(pattern=r'(?i)^[/.=]?alias(?:\s+(.+))?$'))
    async def _alias_handler(event):
        await alias_command(event)

    @client.on(events.NewMessage(pattern=r'^\.سلف(?:\s+.*)?$', outgoing=True))
    async def _self_repeat_handler(event):
        await handle_self_repeat_command(event)

    @client.on(events.NewMessage(pattern=r'(?i)^[/.=!]?(?:info|id)($|\s+.*)'))
    async def _info_handler(event):
        await info_command(event)

    @client.on(events.NewMessage(pattern='(?i)^/?(status|meowhelp|help)($|\\s+)'))
    async def _status_handler(event):
        from main import status_command
        await status_command(event)

    _dispatched_alias_ids = set()

    @client.on(events.NewMessage(outgoing=True))
    async def _alias_interceptor(event):
        if event.id in _dispatched_alias_ids:
            _dispatched_alias_ids.discard(event.id)
            return
        message_text = event.raw_text or ""
        if not message_text:
            return
        if message_text.strip().lower().lstrip("/.=!") == "batt" and getattr(event, 'is_reply', False):
            return
        matched_alias, target_commands = resolve_alias(client.uid, message_text)
        if matched_alias and target_commands:
            for cmd_str in target_commands:
                try:
                    sent = await client.send_message(event.chat_id, cmd_str)
                    if sent:
                        _dispatched_alias_ids.add(sent.id)
                        if len(_dispatched_alias_ids) > 1000:
                            _dispatched_alias_ids.clear()
                except RPCError as rpc_err:
                    print(f"[!] Alias send RPC error: {rpc_err}")
                except Exception as send_err:
                    print(f"[!] Alias send exception: {send_err}")

    # ═══════════════════════════════════════════════════════════════
    # 🎛 پنل شیشه‌ای (از طریق ربات واسط)
    # ═══════════════════════════════════════════════════════════════
    # 🧩 هندلرهای قابلیت‌های اضافه (ضد حذف، منشی، پاسخ‌ها، واکنش، ...)
    try:
        from modules.extras import attach as attach_extras
        attach_extras(client, user_id)
    except Exception as e:
        print(f"[!] Extras attach error: {e}")
    try:
        from modules.textmode import attach as attach_textmode
        attach_textmode(client, user_id)
    except Exception as e:
        print(f"[!] Textmode attach error: {e}")
    try:
        from modules.guard import attach as attach_guard
        attach_guard(client, user_id)
    except Exception as e:
        print(f"[!] Guard attach error: {e}")
    try:
        from modules.watch import attach as attach_watch
        attach_watch(client, user_id)
    except Exception as e:
        print(f"[!] Watch attach error: {e}")
    try:
        from modules.joinqueue import attach as attach_join
        attach_join(client, user_id)
    except Exception as e:
        print(f"[!] Joinqueue attach error: {e}")
    try:
        from modules.autodelete import attach as attach_autodelete
        attach_autodelete(client, user_id)
        try:
            from modules.fun_edit import attach as attach_fun_edit
            attach_fun_edit(client, user_id)
        except Exception as e:
            print(f"[!] fun_edit attach: {e}")
        try:
            from modules.shoptools import attach as attach_shop
            attach_shop(client, user_id)
        except Exception as e:
            print(f"[!] shop attach: {e}")
    except Exception as e:
        print(f"[!] Autodelete attach error: {e}")


    @client.on(events.NewMessage(outgoing=True))
    async def _shop_nodot_handler(event):
        text = (event.raw_text or "").strip()
        if not text or text.startswith("."):
            return
        try:
            from modules.shoptools import is_shop_command, handle_command as shop_handle_command
            if is_shop_command(text):
                await shop_handle_command(event, client, user_id, text)
        except Exception as e:
            print(f"[!] shop nodot: {type(e).__name__}: {e}")

    @client.on(events.NewMessage(pattern=r'^\.پنل$', outgoing=True))
    async def _panel_handler(event):
        chat_id = event.chat_id
        try:
            await event.delete()
        except Exception:
            pass
        ok, info = await send_inline_panel(client, chat_id)
        if not ok:
            print(f"[!] Panel error (user {user_id}): {info}")
            try:
                warn = await client.send_message(
                    chat_id,
                    "⚠️ **ارسال پنل ناموفق بود.**\n"
                    "مطمئن شو Inline Mode ربات واسط روشنه (BotFather ← /setinline)."
                )
                await asyncio.sleep(6)
                await warn.delete()
            except Exception:
                pass

    # ساعت خودکار
    from modules.clock import (
        start as clock_start,
        stop as clock_stop,
        set_font as clock_set_font,
        get_font as clock_get_font,
        is_active as clock_is_active,
        FONT_NAMES as CLOCK_FONT_NAMES,
    )

    @client.on(events.NewMessage(pattern=r'^(?:/clock|\.ساعت)(?:\s+(.+))?$', outgoing=True))
    async def _clock_handler(event):

        text = (event.raw_text or "").strip()
        parts = text.split()
        arg = " ".join(parts[1:]).strip().lower()

        try:
            # 🆕 استفاده از safe_edit_or_silent برای رعایت حالت مخفی
            from modules.show import safe_edit_or_silent

            if arg in ("on", "روشن"):
                res = await clock_start(client, user_id)
                await safe_edit_or_silent(event, res)
            elif arg in ("off", "خاموش"):
                res = await clock_stop(user_id, client)
                await safe_edit_or_silent(event, res)
            elif arg in ("random", "تصادفی"):
                clock_set_font(user_id, "random")
                await safe_edit_or_silent(event, "✅ **فونت ساعت: تصادفی**")
            elif arg.startswith("font ") or arg.startswith("فونت "):
                try:
                    idx = int(arg.split()[1])
                    if 0 <= idx < len(CLOCK_FONT_NAMES):
                        clock_set_font(user_id, idx)
                        await safe_edit_or_silent(event, f"✅ **فونت: {CLOCK_FONT_NAMES[idx]}**")
                except ValueError:
                    pass
            else:
                current = clock_get_font(user_id)
                status = "🟢 فعال" if clock_is_active(user_id) else "🔴 غیرفعال"
                msg = f"⏰ **ساعت خودکار**\n\nوضعیت: {status}\nفونت: `{current}`\n\nدستورات:\n`/clock on`\n`/clock off`\n`/clock font 2`"
                await safe_edit_or_silent(event, msg)
        except Exception as e:
            print(f"[!] Clock error: {e}")

    try:
        from modules.utils import load_json_setting
        _cfg = load_json_setting(f"clock_{user_id}.json", default={})
        if _cfg.get("active"):
            asyncio.create_task(clock_start(client, user_id, save=False))
    except Exception:
        pass


def get_session_filepath(user_id: int) -> str:
    ensure_environment_directories()
    return str(SESSIONS_DIR / f"session_{user_id}.session")


def _validate_session_string(session_str: str):
    """اگر رشته سشن معتبر باشد همان را برمی‌گرداند، وگرنه None."""
    if not session_str or not isinstance(session_str, str):
        return None
    s = session_str.strip()
    if len(s) < 10:
        return None
    try:
        StringSession(s)
        return s
    except Exception as exc:
        print(f"[!] invalid session string ignored: {type(exc).__name__}: {exc}")
        return None


def _load_session_string_from_db(user_id: int):
    """اول جدول users.session_string (خام مثل Onyx)، بعد kv قدیمی."""
    try:
        from cluster_db import get_db
        row = get_db().get_user_row(int(user_id))
        if row and row.get("session_string"):
            valid = _validate_session_string(row["session_string"])
            if valid:
                return valid
    except Exception as exc:
        print(f"[!] users.session_string load {user_id}: {type(exc).__name__}: {exc}")
    try:
        from cluster_db import get_db
        rec = get_db().get("sessions", str(user_id), None)
        if not rec:
            return None
        raw = rec.get("sess") if isinstance(rec, dict) else rec
        if not raw or not isinstance(raw, str):
            return None
        # اگر رمز شده باشد، تلاش برای رمزگشایی؛ وگرنه خود رشته
        try:
            from cluster import dec
            decoded = dec(raw)
        except Exception:
            decoded = raw
        return _validate_session_string(decoded) or _validate_session_string(raw)
    except Exception as exc:
        print(f"[!] load session from DB failed for {user_id}: {type(exc).__name__}: {exc}")
        return None



def persist_user_session(user_id: int, client: TelegramClient, *, phone: str = None,
                          first_name: str = None, last_name: str = None) -> bool:
    """سشن Telethon را به‌صورت StringSession در PostgreSQL/SQLite ذخیره می‌کند.

    لایه اصلی پایداری (مثل Onyx):
      - جدول users: session_string + phone + name + is_active + settings(JSONB)
      - با هر دیپلوی که فایل‌سیستم پاک شود، از DATABASE_URL دوباره بازیابی می‌شود.
    """
    try:
        session_str = StringSession.save(client.session)
        if not session_str:
            return False
        # مثل Onyx: session_string خام داخل جدول users
        try:
            from cluster_db import get_db
            kwargs = dict(session_string=session_str, is_active=True)
            if phone is not None:
                kwargs['phone'] = phone
            if first_name is not None:
                kwargs['first_name'] = first_name
            if last_name is not None:
                kwargs['last_name'] = last_name
            # اگر متادیتا نداده شده، از خود کلاینت بگیر
            if phone is None or first_name is None:
                try:
                    me = getattr(client, '_self_id', None)
                    # me ممکن است بعداً ست شود؛ تلاش سبک
                except Exception:
                    pass
            get_db().upsert_user(int(user_id), **kwargs)
        except Exception as exc:
            print(f"[!] users table save failed for {user_id}: {type(exc).__name__}: {exc}")
        # نسخه قدیمی kv هم نگه داشته می‌شود تا resumeهای قبلی نشکند
        payload = {
            "sess": session_str,
            "enc": False,
            "saved_at": time.time(),
            "user_id": int(user_id),
        }
        try:
            from cluster_db import get_db
            get_db().put("sessions", str(user_id), payload)
        except Exception as exc:
            print(f"[!] kv session save failed for {user_id}: {exc}")
        # همگام‌سازی فلگ در bot_data برای resume
        try:
            data = load_bot_data()
            u = data.setdefault("users", {}).setdefault(str(user_id), {})
            u["has_session"] = True
            u["active"] = True
            u["session_saved_at"] = payload["saved_at"]
            save_bot_data(data)
        except Exception as meta_err:
            print(f"[!] session meta update failed: {type(meta_err).__name__}")
        # کش لوکال اختیاری (کمک وقتی DB موقتاً در دسترس نیست)
        try:
            ensure_environment_directories()
            cache = SESSIONS_DIR / f"session_{user_id}.string"
            cache.write_text(session_str, encoding="utf-8")
            try:
                os.chmod(cache, 0o600)
            except OSError:
                pass
        except Exception:
            pass
        print(f"[+] Session persisted to DB for user {user_id}")
        return True
    except Exception as exc:
        print(f"[!] persist_user_session({user_id}) failed: {type(exc).__name__}: {exc}")
        return False


def clear_persisted_session(user_id: int) -> None:
    """پاک‌کردن سشن از DB و کش لوکال (لاگ‌اوت)."""
    try:
        from cluster_db import get_db
        get_db().delete("sessions", str(user_id))
        get_db().clear_user_session(int(user_id))
    except Exception as exc:
        print(f"[!] clear session DB failed for {user_id}: {type(exc).__name__}")
    for path in (
        Path(get_session_filepath(user_id)),
        SESSIONS_DIR / f"session_{user_id}.string",
        Path(get_session_filepath(user_id) + "-journal"),
        Path(get_session_filepath(user_id) + "-wal"),
        Path(get_session_filepath(user_id) + "-shm"),
    ):
        try:
            if path.exists():
                path.unlink()
        except OSError:
            pass


def _resolve_session_for_user(user_id: int, prefer_file: bool = False):
    """DB → کش → فایل. با prefer_file اول فایل SQLite (بعد از لاگین تازه)."""
    session_file_prefix = str(SESSIONS_DIR / f"session_{user_id}")
    file_exists = Path(session_file_prefix + ".session").exists()
    if prefer_file and file_exists:
        return session_file_prefix

    session_str = _load_session_string_from_db(user_id)
    if not session_str:
        cache = SESSIONS_DIR / f"session_{user_id}.string"
        if cache.exists():
            try:
                session_str = _validate_session_string(cache.read_text(encoding="utf-8").strip())
            except OSError:
                session_str = None
    if session_str:
        try:
            return StringSession(session_str)
        except Exception as exc:
            print(f"[!] StringSession construct failed for {user_id}: {exc}")

    if file_exists:
        return session_file_prefix
    return StringSession()



def user_has_stored_session(user_id: int) -> bool:
    if _load_session_string_from_db(user_id):
        return True
    if (SESSIONS_DIR / f"session_{user_id}.string").exists():
        return True
    if Path(get_session_filepath(user_id)).exists():
        return True
    return False

async def start_user_client(user_id, api_id, api_hash, proxy_kwargs=None, device_model=None, system_version=None, app_version=None, lang_code="en", system_lang_code="en", prefer_file: bool = False):
    """شروع سشن یک کاربر؛ با قفل کاربر، تا دو اتصال همزمان برای یک سشن ساخته نشود."""
    lock = _start_locks.get(user_id)
    if lock is None:
        lock = asyncio.Lock()
        _start_locks[user_id] = lock
    async with lock:
        return await _start_user_client_locked(
            user_id, api_id, api_hash, proxy_kwargs,
            device_model=device_model, system_version=system_version, app_version=app_version,
            lang_code=lang_code, system_lang_code=system_lang_code, prefer_file=prefer_file)


async def _start_user_client_locked(user_id, api_id, api_hash, proxy_kwargs=None, device_model=None, system_version=None, app_version=None, lang_code="en", system_lang_code="en", prefer_file: bool = False):
    last_start_failure.pop(user_id, None)
    if user_id in active_user_clients:
        existing_client = active_user_clients[user_id]
        if existing_client.is_connected():
            return True, "ربات شما هم‌اکنون آنلاین و در حال اجرا است."
        # کلاینت قبلی قطع شده ولی هنوز ثبت است: تسک‌ها و اتصال قدیمی باید پاک شوند
        for stale_key in [k for k, v in list(active_user_clients.items()) if v is existing_client]:
            active_user_clients.pop(stale_key, None)
        _cancel_user_tasks(getattr(existing_client, "uid", user_id))
        try:
            await existing_client.disconnect()
        except Exception:
            pass
    
    ensure_environment_directories()
    try:
        api_id = int(api_id)
    except Exception:
        return False, f"api_id نامعتبر است: {api_id!r}"
    if not api_hash or not str(api_hash).strip():
        return False, "api_hash خالی است"
    session_obj = _resolve_session_for_user(user_id, prefer_file=prefer_file)
    proxy_options = proxy_kwargs or {}
    client_kwargs = {**proxy_options}
    if device_model: client_kwargs["device_model"] = device_model
    if system_version: client_kwargs["system_version"] = system_version
    if app_version: client_kwargs["app_version"] = app_version
    if lang_code: client_kwargs["lang_code"] = lang_code
    if system_lang_code: client_kwargs["system_lang_code"] = system_lang_code

    try:
        user_client = TelegramClient(session_obj, api_id, api_hash, **client_kwargs)
    except Exception as build_err:
        print(f"[!] TelegramClient build failed for {user_id}: {type(build_err).__name__}: {build_err}")
        return False, f"ساخت کلاینت ناموفق: {type(build_err).__name__}: {build_err}"
    try:
        # 🆕 timeout 30 ثانیه‌ای برای connect (جلوگیری از قفل شدن)
        try:
            await asyncio.wait_for(user_client.connect(), timeout=30)
        except asyncio.TimeoutError:
            try:
                await user_client.disconnect()
            except Exception:
                pass
            return False, "timeout در اتصال (تلگرام جواب نداد — احتمالاً rate limit)"
        if not await user_client.is_user_authorized():
            last_start_failure[user_id] = "unauthorized"
            await user_client.disconnect()
            return False, "سشن شما معتبر نیست یا لاگ‌اوت شده است. لطفاً مجدداً لاگین کنید."
        account_info = await user_client.get_me()
        actual_user_id = account_info.id
        attach_selfbot_handlers(user_client, actual_user_id)
        asyncio.create_task(resume_extras(user_client))
        asyncio.create_task(resume_automeow_tasks(user_client))
        asyncio.create_task(resume_autofish_tasks(user_client))
        asyncio.create_task(resume_autofridge_tasks(user_client))
        asyncio.create_task(resume_self_repeat(user_client))
        active_user_clients[actual_user_id] = user_client
        if user_id != actual_user_id:
            active_user_clients[user_id] = user_client
        # ذخیره دائمی سشن + متادیتا در PostgreSQL (لایه اصلی مثل Onyx)
        try:
            _phone = getattr(account_info, 'phone', None) or ''
            _fn = getattr(account_info, 'first_name', None) or ''
            _ln = getattr(account_info, 'last_name', None) or ''
            persist_user_session(actual_user_id, user_client, phone=_phone, first_name=_fn, last_name=_ln)
            if user_id != actual_user_id:
                persist_user_session(user_id, user_client, phone=_phone, first_name=_fn, last_name=_ln)
        except Exception as persist_err:
            print(f"[!] Could not persist session for {actual_user_id}: {persist_err}")
        full_name = account_info.first_name or "User"
        handle_name = f"@{account_info.username}" if account_info.username else "N/A"
        return True, f"سشن با موفقیت آنلاین شد: {full_name} ({handle_name})"
    except Exception as connect_err:
        try: await user_client.disconnect()
        except: pass
        return False, f"خطا در اتصال سشن: {connect_err}"

async def stop_user_client(user_id: int, logout: bool = False) -> bool:
    target_client = active_user_clients.pop(user_id, None)
    if target_client:
        # کلید دوم (وقتی آیدی چت با آیدی اکانت فرق داره) هم باید پاک بشه
        for alias_key in [k for k, v in list(active_user_clients.items()) if v is target_client]:
            active_user_clients.pop(alias_key, None)
        _cancel_user_tasks(getattr(target_client, "uid", user_id))
        try:
            if logout and target_client.is_connected():
                try: await target_client.log_out()
                except Exception as e: pass
            await target_client.disconnect()
        except Exception as e: pass
    if logout:
        clear_persisted_session(user_id)
    return True

async def resume_all_sessions(main_config: dict) -> None:
    """بازیابی سشن‌ها و تنظیمات بعد از هر دیپلوی (لایه اصلی مثل Onyx).

    ترتیب:
      1) init از bot_data (در PG یا فایل)
      2) لیست کامل از جدول users (session_string + settings + is_active)
      3) SPEED BOOT موازی: start_user_client برای هر سشن فعال
      4) همگام‌سازی مجدد bot_data تا پنل/دسترسی درست بماند

    با وجود DATABASE_URL حتی اگر کل فایل‌سیستم کانتینر پاک شده باشد
    سلف‌ها با همان تنظیمات قبلی برمی‌گردند.
    """
    proxy_options = get_proxy_kwargs(main_config)
    current_bot_config = load_bot_config()
    current_bot_data = load_bot_data()
    registered_users = dict(current_bot_data.get("users") or {})

    session_ids = set()
    db_rows_by_uid = {}
    try:
        from cluster_db import get_db, using_postgres
        db = get_db()
        print(f"[RESUME] DB kind={getattr(db, 'kind', '?')} postgres={using_postgres()}")
        for k in db.keys("sessions"):
            if str(k).isdigit():
                session_ids.add(str(k))
        try:
            for row in db.list_users():
                uid = row.get("user_id")
                if uid is None:
                    continue
                db_rows_by_uid[int(uid)] = row
                if row.get("session_string"):
                    session_ids.add(str(uid))
                    # اگر bot_data بعد از دیپلوی خالی است، از DB متادیتا را پر کن
                    key = str(uid)
                    if key not in registered_users:
                        registered_users[key] = {
                            "active": bool(row.get("is_active", True)),
                            "has_session": True,
                            "phone": row.get("phone") or "",
                            "first_name": row.get("first_name") or "",
                            "last_name": row.get("last_name") or "",
                            "subscription_expire": 0,
                        }
            print(f"[RESUME] users table with session: {sum(1 for r in db_rows_by_uid.values() if r.get('session_string'))}")
        except Exception as exc:
            print(f"[RESUME] users table: {type(exc).__name__}: {exc}")
        print(f"[RESUME] sessions in DB: {len(session_ids)}")
    except Exception as exc:
        print(f"[RESUME] could not list DB sessions: {type(exc).__name__}: {exc}")

    all_ids = set(registered_users.keys()) | session_ids
    try:
        ensure_environment_directories()
        for path in SESSIONS_DIR.glob("session_*.session"):
            stem = path.stem
            if stem.startswith("session_"):
                uid = stem[len("session_"):]
                if uid.isdigit():
                    all_ids.add(uid)
        for path in SESSIONS_DIR.glob("session_*.string"):
            stem = path.stem
            if stem.startswith("session_"):
                uid = stem[len("session_"):]
                if uid.isdigit():
                    all_ids.add(uid)
    except Exception as exc:
        print(f"[RESUME] local session scan: {exc}")

    print(f"[RESUME] Scanning {len(all_ids)} candidate user(s) "
          f"(bot_data={len(registered_users)}, db_sessions={len(session_ids)})...")

    async def _boot_one(target_user_id: int):
        user_id_str = str(target_user_id)
        user_record = registered_users.get(user_id_str) or registered_users.get(str(target_user_id)) or {}
        if not isinstance(user_record, dict):
            user_record = {}
        has_sess = user_has_stored_session(target_user_id)
        if not has_sess:
            return ("skip", target_user_id, "no stored session")

        api_id, api_hash = get_owner_api(current_bot_config)
        if not api_id or not api_hash:
            api_id = user_record.get("api_id") or current_bot_config.get("api_id")
            api_hash = user_record.get("api_hash") or current_bot_config.get("api_hash")
        if not api_id or not api_hash:
            return ("skip", target_user_id, "missing api_id/hash")

        db_row = db_rows_by_uid.get(target_user_id)
        if db_row is None:
            try:
                from cluster_db import get_db
                db_row = get_db().get_user_row(target_user_id)
            except Exception as exc:
                print(f"[RESUME] user row {target_user_id}: {type(exc).__name__}: {exc}")

        stored_active = bool(db_row and db_row.get("session_string") and db_row.get("is_active", True))
        if not can_user_access(target_user_id, current_bot_config, current_bot_data) and not stored_active:
            return ("skip", target_user_id, "no access")

        last_error = None
        for attempt in range(2):
            try:
                is_ok, message = await start_user_client(
                    target_user_id, api_id, api_hash, proxy_options,
                    device_model=user_record.get("device_model"),
                    system_version=user_record.get("system_version"),
                    app_version=user_record.get("app_version"),
                    lang_code=user_record.get("lang_code", "en"),
                    system_lang_code=user_record.get("system_lang_code", "en"),
                )
                if is_ok:
                    async with get_bot_data_lock():
                        bd = load_bot_data()
                        u = bd.setdefault("users", {}).setdefault(str(target_user_id), {})
                        u["active"] = True
                        u["has_session"] = True
                        if db_row:
                            if db_row.get("phone") and not u.get("phone"):
                                u["phone"] = db_row.get("phone")
                            if db_row.get("first_name") and not u.get("first_name"):
                                u["first_name"] = db_row.get("first_name")
                            if db_row.get("last_name") and not u.get("last_name"):
                                u["last_name"] = db_row.get("last_name")
                        if user_record:
                            for k, v in user_record.items():
                                u.setdefault(k, v)
                        save_bot_data(bd)
                    return ("ok", target_user_id, None)
                last_error = message
                if last_start_failure.get(target_user_id) == "unauthorized":
                    break
                if attempt == 0:
                    await asyncio.sleep(1.2)
            except Exception as e:
                last_error = e
                if attempt == 0:
                    await asyncio.sleep(1.2)
        return ("fail", target_user_id, last_error)

    boot_ids = []
    for user_id_str in sorted(all_ids, key=lambda x: int(x) if str(x).isdigit() else 0):
        try:
            boot_ids.append(int(user_id_str))
        except Exception:
            pass

    successful_resumes = 0
    skipped_users = 0
    reconnected = []

    if boot_ids:
        print(f"[RESUME] SPEED BOOT: اتصال موازی {len(boot_ids)} سلف...")
        # دسته‌های کوچک تا rate-limit تلگرام نخوریم
        batch_size = 8
        for i in range(0, len(boot_ids), batch_size):
            batch = boot_ids[i:i + batch_size]
            results = await asyncio.gather(*[_boot_one(uid) for uid in batch], return_exceptions=True)
            for res in results:
                if isinstance(res, Exception):
                    print(f"[RESUME] boot exception: {res}")
                    skipped_users += 1
                    continue
                status, uid, detail = res
                if status == "ok":
                    successful_resumes += 1
                    reconnected.append(uid)
                    print(f"[+] Resumed session for user {uid}")
                elif status == "fail":
                    print(f"[!] Resume failed for user {uid}: {detail}")
                    if last_start_failure.pop(uid, None) == "unauthorized":
                        try:
                            await _mark_user_inactive(uid)
                            clear_persisted_session(uid)
                        except Exception:
                            pass
                    skipped_users += 1
                else:
                    print(f"[RESUME] skip {uid}: {detail}")
                    skipped_users += 1
            if i + batch_size < len(boot_ids):
                await asyncio.sleep(0.8)

    print(f"[+] MultiSession: Resumed {successful_resumes} session(s), skipped {skipped_users}.")
    return reconnected


async def _mark_user_inactive(user_id: int) -> None:
    async with get_bot_data_lock():
        data = load_bot_data()
        record = data.get("users", {}).get(str(user_id))
        if isinstance(record, dict) and record.get("active"):
            record["active"] = False
            save_bot_data(data)


async def subscription_monitor_loop(notify_callback: Optional[Callable] = None) -> None:
    while True:
        try:
            await asyncio.sleep(60)
            latest_bot_config = load_bot_config()
            latest_bot_data = load_bot_data()
            active_user_ids = list(active_user_clients.keys())
            for current_user_id in active_user_ids:
                if not can_user_access(current_user_id, latest_bot_config, latest_bot_data):
                    await stop_user_client(current_user_id, logout=True)
                    await _mark_user_inactive(current_user_id)
                    if notify_callback:
                        try:
                            await notify_callback(current_user_id, "⚠️ **اشتراک/تست شما به پایان رسید!**\n\nسشن حساب کاربری شما متوقف و لاگ‌اوت شد.")
                        except: pass
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"[!] Error inside subscription monitor loop: {e}")
