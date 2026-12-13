import os
import sys
import json
import asyncio
from telethon import TelegramClient, events
from telethon.errors import RPCError

from modules.panel import panel_command, panel_callback
from modules.autocatch import autocatch_command, handle_autocatch_trigger, get_catch_cfg
from modules.autobat import autobat_command, handle_autobat_trigger, handle_manual_bat, get_bat_cfg
from modules.automeow import automeow_command, resume_automeow_tasks, get_meow_config, get_chat_meow_mode, process_schedule_event
from modules.autofish import autofish_command, resume_autofish_tasks, get_fish_cfg, get_chat_fish_mode, process_fish_schedule_event
from modules.autofridge import autofridge_command, resume_autofridge_tasks, get_fridge_cfg, get_chat_fridge_mode, process_fridge_schedule_event
from modules.show import show_command, get_show_mode
from modules.sched import sched_command
from modules.self_repeat import handle_self_repeat_command, resume_self_repeat
from modules.alias import alias_command, resolve_alias
from modules.info import info_command
from modules.proxy import get_proxy_kwargs
from modules.extras import attach as attach_extras, is_extras_command, handle_command as extras_handle_command, resume_extras
from modules.textmode import attach as attach_textmode, is_textmode_command, handle_command as textmode_handle_command
from modules.tabchi import is_tabchi_command, handle_command as tabchi_handle_command
from modules.guard import attach as attach_guard, is_guard_command, handle_command as guard_handle_command
from modules.cleaner import is_cleaner_command, handle_command as cleaner_handle_command
from modules.downloader import is_downloader_command, handle_command as downloader_handle_command
from modules.tools import is_tools_command, handle_command as tools_handle_command
from modules.news import is_news_command, handle_command as news_handle_command
from modules.shoptools import is_shop_command, handle_command as shop_handle_command
from modules.watch import attach as attach_watch, is_watch_command, handle_command as watch_handle_command
from modules.joinqueue import is_join_command, handle_command as join_handle_command, attach as attach_join
from modules.autodelete import attach as attach_autodelete, is_autodelete_command, handle_command as autodelete_handle_command
from modules.fun_edit import attach as attach_fun_edit, is_fun_edit_command, handle_command as fun_edit_handle_command
from modules.backup import is_backup_command, handle_command as backup_handle_command
from modules.ai_chat import is_ai_command, handle_command as ai_handle_command
from modules.info_tools import is_info_tools_command, handle_command as info_tools_handle_command
from modules.auto_text import is_auto_text_command, handle_command as auto_text_handle_command, attach as attach_auto_text
from modules.banner_comment import is_banner_command, handle_command as banner_handle_command, attach as attach_banner
from modules.enemy_curse import is_enemy_curse_command, handle_command as enemy_curse_handle_command
from modules.settings_backup import is_settings_backup_command, handle_command as settings_backup_handle_command
from modules.selff.bridge import attach_selff
from modules.help_panel import is_help_command, handle_help_command


# configuration filenames
CONFIG_FILE = "config.json"
EXAMPLE_CONFIG_FILE = "config.example.json"


# ═══════════════════════════════════════════════════════════════════════════
# 🆕 دیکشنری ترجمه دستورات فارسی به انگلیسی
# ═══════════════════════════════════════════════════════════════════════════
PERSIAN_COMMANDS = {
    ".میو خودکار روشن": "/automeow instant",
    ".میو خودکار خاموش": "/automeow off",
    ".میو زمان‌دار": "/automeow schedule 30",
    ".میو روشن": "/automeow instant",
    ".میو خاموش": "/automeow off",
    ".ماهی خودکار روشن": "/autofish sell instant",
    ".ماهی خودکار خاموش": "/autofish off",
    ".ماهی فروش": "/autofish sell instant",
    ".ماهی پیشی": "/autofish feed instant",
    ".ماهی یخچال": "/autofish fridge instant",
    ".ماهی فروش زمان‌دار": "/autofish sell schedule",
    ".ماهی پیشی زمان‌دار": "/autofish feed schedule",
    ".ماهی یخچال زمان‌دار": "/autofish fridge schedule",
    ".نجات پیشی روشن": "/autocatch on",
    ".نجات پیشی خاموش": "/autocatch off",
    ".نجات روشن": "/autocatch on",
    ".نجات خاموش": "/autocatch off",
    ".یخچال خودکار روشن": "/autofridge sell instant",
    ".یخچال خودکار خاموش": "/autofridge off",
    ".یخچال روشن": "/autofridge sell instant",
    ".یخچال خاموش": "/autofridge off",
    ".یخچال فروش": "/autofridge sell instant",
    ".یخچال پیشی": "/autofridge feed instant",
    ".حالت مخفی": "/show off",
    ".مخفی": "/show off",
    ".نمایش": "/show on",
    ".زمان‌بندی": "/sched",
    ".میانبر": "/alias",
    ".وضعیت": "/status",
    ".راهنما": "/help",
    ".کمک": "/help",
    "میو خودکار روشن": "/automeow instant",
    "میو خودکار خاموش": "/automeow off",
    "میو زمان‌دار": "/automeow schedule 30",
    "میو روشن": "/automeow instant",
    "میو خاموش": "/automeow off",
    "ماهی خودکار روشن": "/autofish sell instant",
    "ماهی خودکار خاموش": "/autofish off",
    "ماهی فروش": "/autofish sell instant",
    "ماهی پیشی": "/autofish feed instant",
    "ماهی یخچال": "/autofish fridge instant",
    "ماهی فروش زمان‌دار": "/autofish sell schedule",
    "ماهی پیشی زمان‌دار": "/autofish feed schedule",
    "ماهی یخچال زمان‌دار": "/autofish fridge schedule",
    "نجات پیشی روشن": "/autocatch on",
    "نجات پیشی خاموش": "/autocatch off",
    "نجات روشن": "/autocatch on",
    "نجات خاموش": "/autocatch off",
    "یخچال خودکار روشن": "/autofridge sell instant",
    "یخچال خودکار خاموش": "/autofridge off",
    "یخچال روشن": "/autofridge sell instant",
    "یخچال خاموش": "/autofridge off",
    "یخچال فروش": "/autofridge sell instant",
    "یخچال پیشی": "/autofridge feed instant",
    "حالت مخفی": "/show off",
    "مخفی": "/show off",
    "نمایش": "/show on",
    "زمان‌بندی": "/sched",
    "میانبر": "/alias",
    "وضعیت": "/status",
    "راهنما": "/help",
    "کمک": "/help",
}


def _write_json_atomic(path: str, payload: dict) -> None:
    """ذخیره‌ی امن JSON؛ فایل اصلی فقط بعد از نوشتن کامل جایگزین می‌شود."""
    tmp_path = f"{path}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as file_stream:
            json.dump(payload, file_stream, indent=2, ensure_ascii=False)
            file_stream.flush()
            os.fsync(file_stream.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise


def read_config():
    """خواندن تنظیمات؛ env اولویت دارد (مناسب Railway)."""
    def _env_api():
        api_id = os.getenv("API_ID") or os.getenv("BOT_API_ID") or os.getenv("TG_API_ID")
        api_hash = os.getenv("API_HASH") or os.getenv("BOT_API_HASH") or os.getenv("TG_API_HASH")
        out = {}
        if api_id:
            try:
                out["api_id"] = int(str(api_id).strip())
            except ValueError:
                pass
        if api_hash and str(api_hash).strip() not in ("", "YOUR_API_HASH_HERE", "PASTE_BOT_API_HASH_HERE"):
            out["api_hash"] = str(api_hash).strip()
        return out

    env_token = (os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    bot_config_path = "bot_config.json"
    b_cfg = None
    if os.path.exists(bot_config_path):
        try:
            with open(bot_config_path, "r", encoding="utf-8") as bf:
                b_cfg = json.load(bf)
        except (OSError, UnicodeError, json.JSONDecodeError):
            b_cfg = None

    token = None
    if isinstance(b_cfg, dict):
        token = b_cfg.get("bot_token")
    if env_token:
        token = env_token

    # حالت مولتی‌سشن اگر توکن ربات باشد
    if token and token not in ("YOUR_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE"):
        cfg = {}
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as cf:
                    cfg = json.load(cf)
                if not isinstance(cfg, dict):
                    cfg = {}
            except (OSError, UnicodeError, json.JSONDecodeError):
                cfg = {}
        cfg["multi_session"] = True
        cfg.update({k: v for k, v in _env_api().items()})
        # از bot_config هم api بگیر
        if isinstance(b_cfg, dict):
            if b_cfg.get("bot_api_id") and not cfg.get("api_id"):
                try:
                    cfg["api_id"] = int(b_cfg["bot_api_id"])
                except Exception:
                    pass
            if b_cfg.get("bot_api_hash") and not cfg.get("api_hash"):
                cfg["api_hash"] = str(b_cfg["bot_api_hash"])
        try:
            _write_json_atomic(CONFIG_FILE, cfg)
        except OSError:
            pass
        return cfg

    if not os.path.exists(CONFIG_FILE):
        if os.path.exists(EXAMPLE_CONFIG_FILE):
            with open(EXAMPLE_CONFIG_FILE, "r", encoding="utf-8") as s_file:
                c_data = s_file.read()
            with open(CONFIG_FILE, "w", encoding="utf-8") as d_file:
                d_file.write(c_data)
        else:
            with open(CONFIG_FILE, "w", encoding="utf-8") as d_file:
                d_file.write('{"multi_session": false}')

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg_json = json.load(f)
            if not isinstance(cfg_json, dict):
                raise ValueError("ریشه‌ی تنظیمات باید یک شیء JSON باشد.")
            cfg_json.update({k: v for k, v in _env_api().items() if v})
            if cfg_json.get("multi_session", False):
                return cfg_json
            a_id = cfg_json.get("api_id")
            a_hash = cfg_json.get("api_hash")
            if not a_id or a_id == 123456 or not a_hash or a_hash == "YOUR_API_HASH_HERE":
                print(f"[!] Invalid api_id/api_hash in '{CONFIG_FILE}'.")
                print("[!] در Railway این Variables را ست کن: API_ID, API_HASH, BOT_TOKEN")
                sys.exit(1)
            return cfg_json
    except SystemExit:
        raise
    except Exception as err:
        print(f"[!] Config load error: {err}")
        sys.exit(1)



async def status_command(ev):
    client = ev.client
    me_id = getattr(client, 'uid', None) or (await client.get_me()).id
    if ev.sender_id != me_id:
        return

    chat_id = ev.chat_id
    cid_str = str(chat_id)

    m_mode, m_count = get_chat_meow_mode(me_id, cid_str)
    if m_mode == "instant":
        meow_st = "🟢 فعال (لحظه‌ای ⚡)"
    elif m_mode == "schedule":
        meow_st = f"🟢 فعال (زماندار سرور 📅 - {m_count} پیام)"
    else:
        meow_st = "🔴 غیرفعال"

    f_info = get_chat_fish_mode(me_id, cid_str)
    if f_info.get("active"):
        f_type = f_info.get("type")
        f_act = f_info.get("action")
        if f_type == "instant":
            fish_st = f"🟢 فعال (لحظه‌ای ⚡ - {f_act})"
        else:
            fish_st = f"🟢 فعال (زماندار سرور 📅 - {f_act})"
    else:
        fish_st = "🔴 غیرفعال"

    fr_info = get_chat_fridge_mode(me_id, cid_str)
    if fr_info.get("active"):
        fr_type = fr_info.get("type")
        fr_act = fr_info.get("action")
        if fr_type == "instant":
            fridge_st = f"🟢 فعال (لحظه‌ای ⚡ - {fr_act})"
        else:
            fridge_st = f"🟢 فعال (زماندار سرور 📅 - {fr_act})"
    else:
        fridge_st = "🔴 غیرفعال"

    c_cfg = get_catch_cfg(me_id).get(cid_str, {})
    catch_st = "🟢 فعال" if c_cfg.get("status") else "🔴 غیرفعال"
    c_delay = c_cfg.get("delay", 0)
    c_times = c_cfg.get("times", 1)

    b_cfg = get_bat_cfg(me_id).get(cid_str, {})
    bat_st = "🟢 فعال" if b_cfg.get("status") else "🔴 غیرفعال"
    b_delay = b_cfg.get("delay", 1)

    sh_st = "🟢 ON" if get_show_mode(me_id) else "🔴 OFF"


    msg_out = (
        f"🐾 **وضعیت ربات خودکار SelfSazNuLlBoT-Self**\n\n"
        f"📍 **چت فعلی:** `{chat_id}`\n\n"
        f"🐱 **AutoMeow:** {meow_st}\n"
        f"🎣 **AutoFish:** {fish_st}\n"
        f"🧊 **AutoFridge:** {fridge_st}\n"
        f"🐈 **AutoCatch:** {catch_st} *(Delay: {c_delay}s, Times: {c_times})*\n"
        f"🦇 **AutoBat:** {bat_st} *(Delay: {b_delay}s)*\n"

        f"👁️ **Show Mode:** {sh_st}\n\n"
        f"💡 **دستورات راهنما:**\n"
        f"▸ `/automeow` ── مدیریت ارسال خودکار کلمات میو (instant/schedule/off)\n"
        f"▸ `/autofish` ── مدیریت ماهیگیری خودکار\n"
        f"▸ `/autofridge` ── مدیریت پخت و فروش خودکار یخچال\n"
        f"▸ `/autocatch` ── مدیریت نجات خودکار گربه‌ها\n"
        f"▸ `/autobat` ── مدیریت شکار خودکار خفاش 🦇\n"
        f"▸ `/show` ── خاموش/روشن کردن پاسخ به دستورات\n"
        f"▸ `/sched` ── زمانبندی پیام روی سرور تلگرام\n"
        f"▸ `.سلف [دقیقه] [متن]` ── تکرار پیام در همین چت؛ توقف با `.سلف خاموش` (حداقل ۱۰ دقیقه)\n"
        f"▸ `/alias` ── تعریف اسم کوتاه و میانبر دستورات\n"
        f"▸ `/info` ── دریافت آیدی و مشخصات کاربر/چت (با ریپلای یا یوزرنیم)\n"
        f"▸ `/status` ── مشاهده وضعیت در این چت\n"
        f"▸ `.پنل` ── پنل مدیریت (تک‌سشن متنی / مولتی‌سشن شیشه‌ای)"
    )
    await ev.edit(msg_out)


async def main():
    conf = read_config()

    # Route to MultiSession Bot Manager if enabled
    if conf.get("multi_session", False):
        print("[+] Multi-Session mode enabled. Starting Telegram Bot Manager...")
        from bot_manager import start_bot_manager
        await start_bot_manager(conf)
        return

    api_id = conf["api_id"]
    api_hash = conf["api_hash"]

    print("[+] Connecting Telethon client...")
    proxy_kwargs = get_proxy_kwargs(conf)
    client = TelegramClient("selfsaznullbot_self", api_id, api_hash, **proxy_kwargs)
    try:
        await client.start()
    except Exception as e:
        print(f"[!] Error starting Telethon client: {e}")
        if proxy_kwargs:
            print("[!] Note: Proxy is enabled. If connection fails or times out, please verify your proxy settings.")
        sys.exit(1)

    me = await client.get_me()
    client.uid = me.id
    print(f"[+] Logged in as: {me.first_name} (@{me.username or 'N/A'}) [ID: {me.id}]")

    @client.on(events.NewMessage)
    async def _automeow_schedule_listener(ev):
        await process_schedule_event(ev)

    @client.on(events.NewMessage)
    async def _autofish_schedule_listener(ev):
        await process_fish_schedule_event(ev)

    @client.on(events.NewMessage)
    async def _autofridge_schedule_listener(ev):
        await process_fridge_schedule_event(ev)

    # high priority autocatch trigger listeners
    @client.on(events.NewMessage)
    async def _autocatch_trigger_new(ev):
        await handle_autocatch_trigger(ev, is_edit=False)

    @client.on(events.MessageEdited)
    async def _autocatch_trigger_edit(ev):
        await handle_autocatch_trigger(ev, is_edit=True)

    @client.on(events.NewMessage)
    async def _autobat_trigger_new(ev):
        await handle_autobat_trigger(ev)

    # bind event handlers
    @client.on(events.NewMessage(pattern='(?i)^/?automeow($|\\s+)'))
    async def _automeow_h(ev):
        await automeow_command(ev)

    @client.on(events.NewMessage(pattern='(?i)^/?autofish($|\\s+)'))
    async def _autofish_h(ev):
        await autofish_command(ev)

    @client.on(events.NewMessage(pattern='(?i)^/?autofridge($|\\s+)'))
    async def _autofridge_h(ev):
        await autofridge_command(ev)

    @client.on(events.NewMessage(pattern='(?i)^/?autocatch($|\\s+)'))
    async def _autocatch_h(ev):
        await autocatch_command(ev)

    @client.on(events.NewMessage(pattern='(?i)^/?autobat($|\\s+)'))
    async def _autobat_h(ev):
        await autobat_command(ev)

    @client.on(events.NewMessage(outgoing=True))
    async def _manual_bat_h(ev):
        # حالت دستی bat باید قبل از alias اجرا شود؛ اگر مصرف شد دیگر کاری نکن
        try:
            handled = await handle_manual_bat(ev)
        except Exception as e:
            print(f"[!] manual bat handler error: {e}")
            handled = False
        # اگر handled بود، alias نباید دوباره همان پیام را پردازش کند (پیام حذف شده)

    @client.on(events.NewMessage(pattern='(?i)^/?show(?:\\s+(.+))?'))
    async def _show_h(ev):
        await show_command(ev)

    @client.on(events.NewMessage(pattern='(?i)^/?sched(?:\\s+(.+))?'))
    async def _sched_h(ev):
        await sched_command(ev)

    @client.on(events.NewMessage(pattern=r'^\.?سلف(?:\s+.*)?$', outgoing=True))
    async def _self_repeat_h(ev):
        await handle_self_repeat_command(ev)

    @client.on(events.NewMessage(pattern=r'(?i)^[/.=]?alias(?:\s+(.+))?$'))
    async def _alias_h(ev):
        await alias_command(ev)

    @client.on(events.NewMessage(pattern=r'(?i)^[/.=!]?(?:info|id)($|\s+.*)'))
    async def _info_h(ev):
        await info_command(ev)

    @client.on(events.NewMessage(pattern='(?i)^/?(status|meowhelp|help)($|\\s+)'))
    async def _status_h(ev):
        await status_command(ev)

    _dispatched_alias_ids = set()

    @client.on(events.NewMessage(outgoing=True))
    async def _alias_interceptor(ev):
        if ev.id in _dispatched_alias_ids:
            _dispatched_alias_ids.discard(ev.id)
            return

        raw = ev.raw_text or ""
        if not raw:
            return
        # پیام دستی batt قبلا مصرف (و حذف) شده؛ alias روی آن اجرا نشود
        if raw.strip().lower().lstrip("/.=!") == "batt" and getattr(ev, 'is_reply', False):
            return
        is_alias, cmds = resolve_alias(client.uid, raw)
        if is_alias and cmds:
            for c in cmds:
                try:
                    sent = await client.send_message(ev.chat_id, c)
                    if sent:
                        _dispatched_alias_ids.add(sent.id)
                        if len(_dispatched_alias_ids) > 1000:
                            _dispatched_alias_ids.clear()
                except RPCError as rpc:
                    print(f"[!] alias send error: {rpc}")
                except Exception:
                    pass

    # ═══════════════════════════════════════════════════════════════════════
    # 🆕 پنل شیشه‌ای
    # ═══════════════════════════════════════════════════════════════════════

    @client.on(events.NewMessage(pattern=r'^\.?پنل(?:\s+.*)?$', outgoing=True))
    async def force_panel(ev):
        """پنل متنی تک‌سشن؛ بدون نیاز به ربات واسط یا Inline Mode."""
        try:
            await panel_command(ev)
        except Exception as e:
            print(f"[!] Panel error: {type(e).__name__}: {e}")

    # ═══════════════════════════════════════════════════════════════════════
    # 🆕 دستورات فارسی
    # ═══════════════════════════════════════════════════════════════════════

    @client.on(events.NewMessage(outgoing=True))
    async def persian_command_handler(ev):
        raw_text = (ev.raw_text or "").strip()
        if not raw_text:
            return

        # پنل قبلاً هندل شده
        if raw_text in (".پنل", "پنل") or raw_text.startswith(".پنل ") or raw_text.startswith("پنل "):
            return

        # با نقطه و بدون نقطه
        english_command = PERSIAN_COMMANDS.get(raw_text)
        if english_command is None and not raw_text.startswith("."):
            english_command = PERSIAN_COMMANDS.get("." + raw_text)
        if english_command is None and raw_text.startswith("."):
            english_command = PERSIAN_COMMANDS.get(raw_text[1:])

        if english_command:
            try:
                await ev.respond(english_command)
                print(f"[+] Persian: {raw_text} -> {english_command}")
            except Exception as e:
                print(f"[!] Error translating: {e}")

    # ═══════════════════════════════════════════════════════════════════════
    # 🆕 هندلر کلیک روی دکمه‌های پنل
    # ═══════════════════════════════════════════════════════════════════════

    client.add_event_handler(
        panel_callback,
        events.CallbackQuery(pattern=r'^panel_')
    )

    # ═══════════════════════════════════════════════════════════════════════
    # دستورهای قابلیت‌های اضافه (.پاسخ .منشی .واکنش .خوشامد .حساب .اکشن .آنلاین ...)
    # در تک‌سشن هم مثل مولتی‌سشن listenerها وصل و دستورها هندل شوند.
    # ═══════════════════════════════════════════════════════════════════════
    attach_extras(client, client.uid)
    attach_textmode(client, client.uid)
    attach_guard(client, client.uid)
    attach_watch(client, client.uid)
    attach_join(client, client.uid)
    attach_autodelete(client, client.uid)
    attach_fun_edit(client, client.uid)
    attach_selff(client, client.uid)
    try:
        import os as _os
        from multisession import PANEL_BOT_USERNAME as _PBU
        client.help_bot_username = (
            _PBU
            or _os.environ.get("BOT_USERNAME")
            or _os.environ.get("PANEL_BOT_USERNAME")
            or (load_bot_config().get("bot_username") if "load_bot_config" in dir() else None)
        )
        if client.help_bot_username:
            client.help_bot_username = str(client.help_bot_username).lstrip("@")
    except Exception:
        import os as _os
        client.help_bot_username = (_os.environ.get("BOT_USERNAME") or "").lstrip("@")
    from modules.shoptools import attach as attach_shop
    attach_shop(client, client.uid)

    @client.on(events.NewMessage(outgoing=True))
    async def _extras_command_h(ev):
        """دستورات ماژول‌ها؛ با نقطه و بدون نقطه هر دو کار می‌کنند."""
        text = (ev.raw_text or "").strip()
        if not text:
            return
        # نرمال‌سازی: ماژول‌ها هنوز با پیشوند "." چک می‌کنند
        check_text = text if text.startswith(".") else ("." + text)
        handlers = [
            (is_help_command, handle_help_command, "help_panel"),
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
            (is_ai_command, ai_handle_command, "ai"),
            (is_info_tools_command, info_tools_handle_command, "info_tools"),
            (is_auto_text_command, auto_text_handle_command, "auto_text"),
            (is_banner_command, banner_handle_command, "banner"),
            (is_enemy_curse_command, enemy_curse_handle_command, "enemy_curse"),
            (is_settings_backup_command, settings_backup_handle_command, "settings_backup"),
            (is_extras_command, extras_handle_command, "extras"),
        ]
        for check, handler, name in handlers:
            if check(check_text) or check(text):
                try:
                    # به هندلر نسخه با نقطه بده تا منطق داخلی ماژول‌ها نشکنه
                    await handler(ev, client, client.uid, check_text if check(check_text) else text)
                except Exception as e:
                    print(f"[!] {name} command error: {type(e).__name__}: {e}")
                return

    print("[+] Persian commands & panel loaded.")

    # restore loops
    asyncio.create_task(resume_automeow_tasks(client))
    asyncio.create_task(resume_autofish_tasks(client))
    asyncio.create_task(resume_autofridge_tasks(client))
    asyncio.create_task(resume_self_repeat(client))
    asyncio.create_task(resume_extras(client))
    print("[+] SelfSazNuLlBoT-Self client ready.")

    await client.run_until_disconnected()



if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("\n[+] Exiting...")
