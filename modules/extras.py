# -*- coding: utf-8 -*-
"""🧩 Extras (multi-user)"""
import ast
import asyncio
import operator
import os
import random
import re
import time
import weakref
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from telethon import events, functions, types
from telethon.errors import FloodWaitError
from modules.utils import load_json_setting, save_json_setting, convert_persian_digits
from modules.show import safe_edit_or_silent

try:
    TZ_OFFSET_MIN = int(os.environ.get("MEOWACE_TZ_OFFSET", "210"))
except ValueError:
    TZ_OFFSET_MIN = 210
LOCAL_TZ = timezone(timedelta(minutes=TZ_OFFSET_MIN))

def now_local() -> datetime:
    return datetime.now(LOCAL_TZ)

FLAG_INFO = {
    "bio_clock": ("📝 ساعت بایو", "ساعت زنده داخل بیو"),
    "autoreply": ("💬 پاسخ‌ها", "پاسخ خودکار به کلمات کلیدی در پیوی"),
    "secretary": ("🧑‍💼 منشی", "جواب خودکار پیوی"),
    "react_chat": ("😊 ری اکشن پیوی", "واکنش خودکار به پیام‌های پیوی"),
    "stay_online": ("🟢 آنلاین ماندن", "همیشه آنلاین بمون"),
    "anti_delete": ("🗑 ضد حذف", "نسخه‌ی پیام‌های حذف‌شده در Saved Messages"),
    "anti_edit": ("✏️ ضد ویرایش", "متن قبلی پیام‌های ویرایش‌شده"),
    "pm_lock": ("🔒 قفل پیوی", "پیام افراد ناشناس برای خودت حذف میشه"),
    "word_filter": ("🚫 فیلتر کلمات", "حذف پیام‌های پیوی حاوی کلمات سیاه"),
    "force_join": ("📣 عضویت اجباری", "قبل از پاسخ در پیوی، جوین کانال‌ها چک می‌شود"),
    "anti_login": ("🔐 آنتی‌لاگین", "کد ورود را به Saved می‌فرستد و نشست‌های جدید را قطع می‌کند"),
    "first_comment": ("💬 کامنت اول", "کامنت خودکار زیر پست کانال‌های انتخابی"),
}
FLAGS = list(FLAG_INFO.keys())
FLAG_COMMANDS = {
    ".بایوساعت": "bio_clock", ".آنلاین": "stay_online",
    ".ضدحذف": "anti_delete", ".ضدویرایش": "anti_edit", ".قفلپیوی": "pm_lock",
    ".آنتیلاگین": "anti_login", ".آنتی‌لاگین": "anti_login",
}
COMMAND_PREFIXES = tuple(FLAG_COMMANDS) + (
    ".پاسخ", ".منشی", ".واکنش", ".خوشامد", ".حساب", ".اکشن",
    ".دشمن", ".دوست", ".سکوت", ".فیلتر", ".عضویت", ".کامنتاول",
    ".اکشنچت", ".اکشن‌چت",
)
CHAT_LISTS = {
    "react_channels": "📢 ری اکشن کانال",
    "welcome_chats": "👋 خوش‌آمدگویی",
    "first_comment_channels": "💬 کامنت اول",
}
DEFAULTS = {
    "flags": {k: False for k in FLAGS},
    "react_channels": [], "welcome_chats": [],
    "first_comment_channels": [],
    "force_join_channels": [],
    "enemies": [], "friends": [], "mutes": [],
    "filter_words": [],
    "react_users": {},  # {user_id_str: emoji}
    "action_chats": {},  # {chat_id_str: "typing"|"game"|"record-audio"|...}
    "rules": {},
    "secretary_text": "سلام! الان در دسترس نیستم، در اولین فرصت جواب میدم 🙏",
    "enemy_text": "🚫 شما در لیست دشمن هستید.",
    "first_comment_text": "🔥",
    "work_hours": None,
    "react_emoji": "👍",
    "welcome_text": "سلام {name} 👋 به گروه خوش اومدی!",
    "bio_base": None,
    "force_join_text": "برای پیام دادن اول عضو این کانال‌ها شو:\n{channels}",
}
MAX_CACHE = 3000
REPLY_COOLDOWN = 30
SECRETARY_COOLDOWN = 6 * 3600
BIO_LIMIT = 70
_cache = {}
active_extra_tasks = {}
_attached = weakref.WeakSet()

def _load(uid: int) -> dict:
    saved = load_json_setting(f"extras_{uid}.json", default={"_": 1})
    if not isinstance(saved, dict):
        saved = {}
    out = {}
    for k, v in DEFAULTS.items():
        out[k] = dict(v) if isinstance(v, dict) else (list(v) if isinstance(v, list) else v)
    for k, v in saved.items():
        if k == "flags" and isinstance(v, dict):
            out["flags"].update({kk: bool(vv) for kk, vv in v.items() if kk in out["flags"]})
        elif k == "action_chats" and isinstance(v, dict):
            out["action_chats"] = {str(kk): str(vv) for kk, vv in v.items()}
        elif k in out:
            out[k] = v
    # ensure new flags exist even on old saves
    for fk in FLAGS:
        out["flags"].setdefault(fk, False)
    return out


def _as_int_list(vals) -> list:
    out = []
    for x in vals or []:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            continue
    return out


def list_has(uid: int, key: str, user_id) -> bool:
    return int(user_id) in _as_int_list(get(uid).get(key, []))


def list_add(uid: int, key: str, user_id) -> bool:
    s = get(uid)
    ids = _as_int_list(s.get(key, []))
    uid_i = int(user_id)
    if uid_i in ids:
        return False
    ids.append(uid_i)
    s[key] = ids
    save(uid)
    return True


def list_remove(uid: int, key: str, user_id) -> bool:
    s = get(uid)
    ids = _as_int_list(s.get(key, []))
    uid_i = int(user_id)
    if uid_i not in ids:
        return False
    ids.remove(uid_i)
    s[key] = ids
    save(uid)
    return True


def list_toggle(uid: int, key: str, user_id) -> bool:
    if list_has(uid, key, user_id):
        list_remove(uid, key, user_id)
        return False
    list_add(uid, key, user_id)
    return True

def get(uid: int) -> dict:
    uid = int(uid)
    if uid not in _cache:
        _cache[uid] = _load(uid)
    return _cache[uid]

def save(uid: int):
    save_json_setting(f"extras_{uid}.json", get(uid))

def flag_on(uid: int, flag: str) -> bool:
    return bool(get(uid)["flags"].get(flag))

def active_count(uid: int, names) -> int:
    s = get(uid)
    n = 0
    for name in names:
        if name in s["flags"]:
            n += 1 if s["flags"][name] else 0
        elif name in s and isinstance(s[name], list):
            n += 1 if s[name] else 0
    return n

def chat_list_has(uid: int, key: str, chat_id) -> bool:
    return int(chat_id) in [int(x) for x in get(uid).get(key, [])]

def toggle_chat_list(uid: int, key: str, chat_id) -> bool:
    s = get(uid)
    ids = [int(x) for x in s.get(key, [])]
    cid = int(chat_id)
    if cid in ids:
        ids.remove(cid)
        on = False
    else:
        ids.append(cid)
        on = True
    s[key] = ids
    save(uid)
    return on

def _name(user) -> str:
    if user is None:
        return "ناشناس"
    parts = [getattr(user, "first_name", None), getattr(user, "last_name", None)]
    name = " ".join(p for p in parts if p).strip()
    return name or getattr(user, "title", None) or getattr(user, "username", None) or str(getattr(user, "id", "؟"))

def _is_self(user) -> bool:
    return bool(getattr(user, "is_self", False) or getattr(user, "self", False))

def secretary_should_reply(s: dict, now=None) -> bool:
    wh = s.get("work_hours")
    if not wh:
        return True
    now = now or now_local()
    start, end = int(wh[0]), int(wh[1])
    h = now.hour + now.minute / 60.0
    inside = (start <= h < end) if start <= end else (h >= start or h < end)
    return not inside

_SAFE_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}

def safe_eval(expr: str):
    expr = convert_persian_digits(expr or "")
    for a, b in (("×", "*"), ("÷", "/"), ("^", "**"), ("٫", ".")):
        expr = expr.replace(a, b)
    # فقط کاماهای جداکننده‌ی هزارگان حذف می‌شن (1,000,000)، نه کاماهای بین اعداد
    expr = re.sub(r"(?<=\d)[,،](?=\d{3}(?!\d))", "", expr)
    expr = expr.strip()
    if not expr or len(expr) > 200:
        raise ValueError("عبارت نامعتبره")
    tree = ast.parse(expr, mode="eval")
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _SAFE_OPS:
            left, right = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and (abs(right) > 1000 or abs(left) > 1e6):
                raise ValueError("عدد خیلی بزرگه")
            return _SAFE_OPS[type(n.op)](left, right)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _SAFE_OPS:
            return _SAFE_OPS[type(n.op)](ev(n.operand))
        raise ValueError("عبارت نامعتبره")
    return ev(tree)

def format_number(v) -> str:
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return f"{int(v):,}"
        return f"{v:,.10g}"
    return f"{v:,}"

_CLOCK_RE = re.compile(r"\s*\|?\s*🕒\s*[^\s|:]{1,8}:[^\s|:]{1,8}\s*$")

def strip_clock(about: str) -> str:
    return _CLOCK_RE.sub("", about or "").strip()

# فاصله پینگ آنلاین (ثانیه). پیش‌فرض ۱۲۰؛ با متغیر محیطی STAY_ONLINE_INTERVAL قابل تغییره (حداقل ۶۰)
STAY_ONLINE_INTERVAL = max(60, int(os.environ.get("STAY_ONLINE_INTERVAL", "120")))

async def _stay_online_loop(client, uid: int):
    try:
        while True:
            try:
                await client(functions.account.UpdateStatusRequest(offline=False))
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds + 1)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                print(f"[!] [EXTRAS] stay_online ({uid}): {type(e).__name__}: {e}")
            await asyncio.sleep(STAY_ONLINE_INTERVAL)
    except asyncio.CancelledError:
        pass
    finally:
        active_extra_tasks.pop((uid, "stay_online"), None)

# هر چند دقیقه یک‌بار ساعت بیو آپدیت بشه. پیش‌فرض ۱؛ با متغیر محیطی BIO_CLOCK_INTERVAL (دقیقه) قابل تغییره
BIO_CLOCK_INTERVAL = max(1, int(os.environ.get("BIO_CLOCK_INTERVAL", "1")))

async def _bio_clock_loop(client, uid: int):
    s = get(uid)
    try:
        while s.get("bio_base") is None:
            try:
                full = await client(functions.users.GetFullUserRequest(types.InputUserSelf()))
                about = getattr(getattr(full, "full_user", full), "about", "") or ""
                s["bio_base"] = strip_clock(about)
                save(uid)
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds + 1)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                print(f"[!] [EXTRAS] bio_clock ({uid}): {type(e).__name__}: {e}")
                await asyncio.sleep(30)
        last = None
        while True:
            _dt = now_local()
            now = _dt.strftime("%H:%M")
            if now != last and (last is None or _dt.minute % BIO_CLOCK_INTERVAL == 0):
                from modules.clock import get_bio_font, style_time
                shown = style_time(now, get_bio_font(uid))
                base = s.get("bio_base") or ""
                text = f"{base} | 🕒 {shown}" if base else f"🕒 {shown}"
                if len(text) > BIO_LIMIT:
                    tail = f" | 🕒 {shown}"
                    text = (base[:max(0, BIO_LIMIT - len(tail))] + tail).strip()[:BIO_LIMIT]
                try:
                    await client(functions.account.UpdateProfileRequest(about=text))
                    last = now
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 1)
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    if "ABOUT_NOT_MODIFIED" not in str(e):
                        print(f"[!] [EXTRAS] bio_clock ({uid}): {type(e).__name__}: {e}")
                    last = now
            await asyncio.sleep(max(1, 61 - now_local().second))
    except asyncio.CancelledError:
        pass
    finally:
        active_extra_tasks.pop((uid, "bio_clock"), None)

_LOOPS = {"stay_online": _stay_online_loop, "bio_clock": _bio_clock_loop}

# حلقه‌های پس‌زمینه همیشه فعال‌اند (حالت کم‌مصرف برداشته شده)
BG_LOOPS_ENABLED = True

def _start_loop(client, uid: int, name: str):
    if not BG_LOOPS_ENABLED:
        return
    t = active_extra_tasks.get((uid, name))
    if t is not None and not t.done():
        return
    active_extra_tasks[(uid, name)] = asyncio.create_task(_LOOPS[name](client, uid))

async def _stop_loop(client, uid: int, name: str):
    t = active_extra_tasks.pop((uid, name), None)
    if t is not None and not t.done():
        t.cancel()
        try:
            await t
        except BaseException:
            pass
    if name == "bio_clock":
        base = get(uid).get("bio_base")
        if base is not None:
            try:
                await client(functions.account.UpdateProfileRequest(about=base[:BIO_LIMIT]))
            except Exception:
                pass
            get(uid)["bio_base"] = None
            save(uid)

async def set_flag(client, uid: int, flag: str, value: bool) -> bool:
    if flag not in FLAG_INFO:
        raise ValueError(f"flag invalid: {flag}")
    if flag in _LOOPS and not BG_LOOPS_ENABLED:
        value = False
    s = get(uid)
    s["flags"][flag] = bool(value)
    save(uid)
    if flag in _LOOPS:
        if value:
            _start_loop(client, uid, flag)
        else:
            await _stop_loop(client, uid, flag)
    return bool(value)

async def toggle_flag(client, uid: int, flag: str) -> bool:
    return await set_flag(client, uid, flag, not flag_on(uid, flag))

async def resume_extras(client) -> None:
    try:
        uid = int(getattr(client, "uid", 0) or (await client.get_me()).id)
        for name in _LOOPS:
            if flag_on(uid, name):
                if BG_LOOPS_ENABLED:
                    _start_loop(client, uid, name)
                else:
                    await set_flag(client, uid, name, False)
        resume_action_loops(client, uid)
    except Exception as e:
        print(f"[!] [EXTRAS] resume error: {e}")

def cancel_tasks(uid: int) -> None:
    for key in [k for k in list(active_extra_tasks) if k[0] == uid]:
        t = active_extra_tasks.pop(key, None)
        if t is not None and not t.done():
            t.cancel()

async def read_all(client, limit: int = 400) -> int:
    n = 0
    async for d in client.iter_dialogs(limit=limit):
        if getattr(d, "unread_count", 0):
            try:
                await client.send_read_acknowledge(d.entity)
                n += 1
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds + 1)
            except Exception:
                pass
            await asyncio.sleep(0.15)
    return n

def reset_user_settings(uid: int) -> int:
    uid = int(uid)
    cancel_tasks(uid)
    _cache.pop(uid, None)
    removed = 0
    pat = re.compile(rf"^[A-Za-z_]+_{uid}\.json$")
    if os.path.isdir("settings"):
        for fn in os.listdir("settings"):
            if pat.match(fn):
                try:
                    os.remove(os.path.join("settings", fn))
                    removed += 1
                except OSError:
                    pass
    try:
        from modules.autocatch import _catch_cfg_cache
        _catch_cfg_cache.pop(uid, None)
    except Exception:
        pass

    return removed

async def _react(client, chat_id, msg_id, emoji):
    try:
        await asyncio.sleep(random.uniform(1.0, 3.0))
        await client(functions.messages.SendReactionRequest(
            peer=chat_id, msg_id=msg_id, reaction=[types.ReactionEmoji(emoticon=emoji)],
        ))
    except FloodWaitError as e:
        await asyncio.sleep(min(e.seconds, 30))
    except Exception:
        pass


async def _lookup_contact_status(client, cache: dict, user_id: int):
    """Return True/False for known contacts, or None when Telegram cannot confirm."""
    if time.time() - cache.get("ts", 0.0) > 600:
        try:
            res = await client(functions.contacts.GetContactsRequest(hash=0))
            cache["ids"] = {u.id for u in getattr(res, "users", [])}
            cache["ts"] = time.time()
        except Exception as exc:
            cache["ts"] = time.time()  # avoid hammering Telegram during an outage
            print(f"[!] [EXTRAS] contact lookup unavailable: {type(exc).__name__}: {exc}")
            return None
    return int(user_id) in cache.get("ids", set())

async def _check_force_join(client, s: dict) -> list:
    """Return list of missing channel titles/usernames the user must join."""
    missing = []
    for ch in _as_int_list(s.get("force_join_channels", [])):
        try:
            await client.get_permissions(ch, "me")
        except Exception:
            try:
                ent = await client.get_entity(ch)
                missing.append(getattr(ent, "title", None) or getattr(ent, "username", None) or str(ch))
            except Exception:
                missing.append(str(ch))
    return missing


async def _terminate_other_sessions(client):
    try:
        result = await client(functions.account.GetAuthorizationsRequest())
        auths = list(getattr(result, "authorizations", []) or [])
        current_hash = None
        for a in auths:
            if getattr(a, "current", False):
                current_hash = getattr(a, "hash", None)
                break
        for a in auths:
            h = getattr(a, "hash", None)
            if h is None or h == current_hash or getattr(a, "current", False):
                continue
            try:
                await client(functions.account.ResetAuthorizationRequest(hash=h))
            except Exception:
                pass
    except Exception as e:
        print(f"[!] [EXTRAS] terminate sessions: {type(e).__name__}: {e}")


def _start_action_loop(client, uid: int, chat_id: int, action: str):
    key = (uid, f"act:{chat_id}")
    t = active_extra_tasks.get(key)
    if t is not None and not t.done():
        return

    async def _loop():
        try:
            while True:
                s = get(uid)
                acts = s.get("action_chats") or {}
                act = acts.get(str(chat_id))
                if not act:
                    break
                try:
                    async with client.action(chat_id, act):
                        await asyncio.sleep(4.5)
                except FloodWaitError as e:
                    await asyncio.sleep(min(e.seconds, 60))
                except asyncio.CancelledError:
                    raise
                except Exception:
                    await asyncio.sleep(3)
        except asyncio.CancelledError:
            pass
        finally:
            active_extra_tasks.pop(key, None)

    active_extra_tasks[key] = asyncio.create_task(_loop())


def _stop_action_loop(uid: int, chat_id: int):
    key = (uid, f"act:{chat_id}")
    t = active_extra_tasks.pop(key, None)
    if t is not None and not t.done():
        t.cancel()


def resume_action_loops(client, uid: int):
    s = get(uid)
    for cid_s, act in (s.get("action_chats") or {}).items():
        try:
            _start_action_loop(client, uid, int(cid_s), act)
        except Exception:
            pass


def attach(client, uid: int):
    if client in _attached:
        return
    try:
        _attached.add(client)
    except TypeError:
        pass
    recent = OrderedDict()
    last_reply = {}
    contacts = {"ids": set(), "ts": 0.0}
    login_seen = {}

    async def _is_contact(user_id: int):
        return await _lookup_contact_status(client, contacts, user_id)

    # resume persistent chat actions
    try:
        resume_action_loops(client, uid)
    except Exception as e:
        print(f"[!] [EXTRAS] resume actions ({uid}): {e}")

    @client.on(events.NewMessage(incoming=True))
    async def _incoming(ev):
        try:
            s = get(uid)
            f = s["flags"]
            msg = ev.message
            text = msg.raw_text or ""
            sender = await ev.get_sender()

            # ── anti-login: Telegram official account 777000 ──
            if f.get("anti_login") and sender and getattr(sender, "id", None) == 777000:
                now = time.time()
                if now - login_seen.get("ts", 0) > 2:
                    login_seen["ts"] = now
                    try:
                        await client.forward_messages("me", msg)
                    except Exception:
                        try:
                            await client.send_message("me", "🔐 **کد ورود تلگرام:**\n\n" + (text or "(بدون متن)"))
                        except Exception:
                            pass
                    asyncio.create_task(_terminate_other_sessions(client))
                return

            # ── ری اکشن مخصوص یک نفر (پیوی و گروه) ──
            per_user = (s.get("react_users") or {}).get(str(getattr(sender, "id", "")))
            if per_user and (ev.is_private or ev.is_group):
                asyncio.create_task(_react(client, ev.chat_id, msg.id, per_user))

            # ── channel posts: react + first comment ──
            if ev.is_channel and not ev.is_group:
                ch_ids = _as_int_list(s.get("react_channels", []))
                if ch_ids and ev.chat_id in ch_ids:
                    await _react(client, ev.chat_id, msg.id, s["react_emoji"])
                if f.get("first_comment") and ev.chat_id in _as_int_list(s.get("first_comment_channels", [])):
                    try:
                        await asyncio.sleep(random.uniform(0.8, 2.2))
                        await client.send_message(
                            entity=ev.chat_id,
                            message=s.get("first_comment_text") or "🔥",
                            comment_to=msg.id,
                        )
                    except Exception as e:
                        try:
                            full = await client(functions.channels.GetFullChannelRequest(ev.chat_id))
                            linked = getattr(getattr(full, "full_chat", None), "linked_chat_id", None)
                            if linked:
                                await client.send_message(linked, s.get("first_comment_text") or "🔥", reply_to=msg.id)
                        except Exception:
                            print(f"[!] [EXTRAS] first_comment ({uid}): {type(e).__name__}: {e}")
                return

            if not ev.is_private:
                return

            active_any = any(f.get(k) for k in (
                "autoreply", "secretary", "react_chat", "pm_lock",
                "anti_delete", "anti_edit", "word_filter", "force_join",
            )) or bool(s.get("mutes")) or bool(s.get("enemies"))
            if not active_any:
                return
            if sender is None or getattr(sender, "bot", False) or _is_self(sender):
                return

            sid = int(sender.id)
            is_friend = sid in _as_int_list(s.get("friends", []))
            is_enemy = sid in _as_int_list(s.get("enemies", []))
            is_mute = sid in _as_int_list(s.get("mutes", []))

            # mute → delete their PM (local)
            if is_mute:
                try:
                    await client.delete_messages(ev.chat_id, [msg.id], revoke=False)
                except Exception:
                    pass
                return

            # word filter
            if f.get("word_filter") and text and s.get("filter_words"):
                low = text.lower()
                for w in s["filter_words"]:
                    if w and w.lower() in low:
                        try:
                            await client.delete_messages(ev.chat_id, [msg.id], revoke=False)
                        except Exception:
                            pass
                        return

            # pm_lock (friends exempt)
            if f.get("pm_lock") and not is_friend:
                contact_status = await _is_contact(sid)
                if contact_status is False:
                    await client.delete_messages(ev.chat_id, [msg.id], revoke=False)
                    return
                if contact_status is None:
                    print(f"[EXTRAS] pm_lock skipped message {msg.id}: contact status unknown")

            if f.get("anti_delete") or f.get("anti_edit"):
                recent[msg.id] = {"chat": ev.chat_id, "name": _name(sender), "text": text}
                while len(recent) > MAX_CACHE:
                    recent.popitem(last=False)

            if f.get("react_chat") and not per_user:
                asyncio.create_task(_react(client, ev.chat_id, msg.id, s["react_emoji"]))

            now = time.time()

            # enemy auto-reply
            if is_enemy:
                key = ("enemy", ev.chat_id)
                if now - last_reply.get(key, 0) > REPLY_COOLDOWN:
                    last_reply[key] = now
                    try:
                        await msg.reply(s.get("enemy_text") or "🚫")
                    except Exception:
                        pass
                return

            # force join gate (friends exempt)
            if f.get("force_join") and not is_friend and s.get("force_join_channels"):
                missing = await _check_force_join(client, s)
                if missing:
                    key = ("fj", ev.chat_id)
                    if now - last_reply.get(key, 0) > REPLY_COOLDOWN:
                        last_reply[key] = now
                        ch_lines = "\n".join(f"• {c}" for c in missing)
                        body = (s.get("force_join_text") or "اول عضو شو:\n{channels}").replace("{channels}", ch_lines)
                        try:
                            await msg.reply(body)
                        except Exception:
                            pass
                    return

            # friends skip secretary
            if f.get("autoreply") and text and s["rules"]:
                low = text.lower()
                for kw, answer in s["rules"].items():
                    if kw.lower() in low and now - last_reply.get(("kw", ev.chat_id), 0) > REPLY_COOLDOWN:
                        last_reply[("kw", ev.chat_id)] = now
                        await msg.reply(answer)
                        return
            if f.get("secretary") and not is_friend and secretary_should_reply(s):
                key = ("sec", ev.chat_id)
                if now - last_reply.get(key, 0) > SECRETARY_COOLDOWN:
                    last_reply[key] = now
                    await msg.reply(s["secretary_text"])
        except Exception as e:
            print(f"[!] [EXTRAS] incoming ({uid}): {type(e).__name__}: {e}")

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.?(تنظیم|حذف) ری[ \u200c]?اکشن(?:\s+(\S+))?$"))
    async def _react_user(ev):
        try:
            action, emoji = ev.pattern_match.group(1), ev.pattern_match.group(2)
            reply = await ev.get_reply_message() if ev.is_reply else None
            target = getattr(reply, "sender_id", None)
            s = get(uid)
            users = s.setdefault("react_users", {})
            if not target or target == uid:
                text = "**روی پیام شخص مورد نظر ریپلای کن**"
            elif action == "حذف":
                users.pop(str(target), None)
                save(uid)
                text = "**ری اکشن این شخص حذف شد**"
            elif not emoji:
                text = "**ایموجی را هم بنویس: تنظیم ری اکشن 🔥**"
            else:
                users[str(target)] = emoji
                save(uid)
                text = f"**ری اکشن {emoji} برای این شخص تنظیم شد**"
            await safe_edit_or_silent(ev, text)
        except Exception as e:
            print(f"[!] [EXTRAS] react_user ({uid}): {type(e).__name__}: {e}")

    @client.on(events.MessageDeleted())
    async def _deleted(ev):
        try:
            if not flag_on(uid, "anti_delete"):
                return
            for mid in ev.deleted_ids or []:
                info = recent.pop(mid, None)
                if info:
                    body = info["text"] or "(media or empty)"
                    msg_text = "🗑 **Deleted message** from " + info["name"] + ":\n\n" + body
                    await client.send_message("me", msg_text)
        except Exception as e:
            print(f"[!] [EXTRAS] deleted ({uid}): {type(e).__name__}: {e}")

    @client.on(events.MessageEdited(incoming=True))
    async def _edited(ev):
        try:
            if not ev.is_private:
                return
            f = get(uid)["flags"]
            if not (f.get("anti_edit") or f.get("anti_delete")):
                return
            new_text = ev.message.raw_text or ""
            old = recent.get(ev.message.id)
            if old is not None and f.get("anti_edit") and old["text"] != new_text:
                msg_text = "✏️ **Edited message** from " + old["name"] + ":\n\n**Before:** " + (old["text"] or "-") + "\n**After:** " + (new_text or "-")
                await client.send_message("me", msg_text)
            if old is not None:
                old["text"] = new_text
        except Exception as e:
            print(f"[!] [EXTRAS] edited ({uid}): {type(e).__name__}: {e}")

    @client.on(events.ChatAction)
    async def _action(ev):
        try:
            s = get(uid)
            if not s["welcome_chats"] or ev.chat_id not in [int(x) for x in s["welcome_chats"]]:
                return
            if not (ev.user_joined or ev.user_added):
                return
            user = await ev.get_user()
            if user is None or getattr(user, "bot", False) or _is_self(user):
                return
            mention = "[" + _name(user) + "](tg://user?id=" + str(user.id) + ")"
            await client.send_message(ev.chat_id, s["welcome_text"].replace("{name}", mention))
        except Exception as e:
            print(f"[!] [EXTRAS] welcome ({uid}): {type(e).__name__}: {e}")

ACTIONS = {"تایپ": "typing", "ویس": "record-audio", "ویدیو": "record-video", "عکس": "photo", "بازی": "game"}

HELP_TEXT = (
    "🧩 **دستورات قابلیت‌های اضافه:**\n"
    ".پاسخ افزودن کلمه | متن / .پاسخ حذف کلمه / .پاسخ لیست / .پاسخ روشن|خاموش\n"
    ".منشی روشن|خاموش / .منشی متن ... / .منشی ساعت 9-17 / .منشی ساعت حذف\n"
    ".واکنش روشن|خاموش / .واکنش ایموجی 🔥\n"
    ".خوشامد روشن|خاموش / .خوشامد متن ...\n"
    ".دشمن افزودن|حذف|لیست|متن ... (ریپلای یا آیدی)\n"
    ".دوست افزودن|حذف|لیست\n"
    ".سکوت افزودن|حذف|لیست\n"
    ".فیلتر افزودن کلمه / .فیلتر حذف کلمه / .فیلتر لیست / .فیلتر روشن|خاموش\n"
    ".عضویت افزودن|حذف|لیست|متن ... / .عضویت روشن|خاموش\n"
    ".آنتیلاگین روشن|خاموش\n"
    ".کامنتاول روشن|خاموش / .کامنتاول متن ... / .کامنتاول افزودن|حذف (داخل کانال)\n"
    ".اکشنچت تایپ|ویس|ویدیو|عکس|بازی — اکشن دائمی همین چت / .اکشنچت خاموش\n"
    ".آنلاین / .بایوساعت / .ضدحذف / .ضدویرایش / .قفلپیوی\n"
    ".حساب 2*(3+4)\n"
    ".اکشن تایپ|ویس|ویدیو|عکس|بازی [sec] — فیک اکشن موقت"
)

ON_WORDS = ("روشن", "on")
OFF_WORDS = ("خاموش", "off")

def is_extras_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMAND_PREFIXES:
        if t == p or t.startswith(p + " "):
            return True
    return False

def _flag_to_text(flag: str, value: bool) -> str:
    return "✅ " + FLAG_INFO[flag][0] + ": " + ("روشن" if value else "خاموش")

async def handle_command(event, client, uid: int, text: str):
    raw = text.strip()
    t = raw.replace("\u200c", "")
    parts = t.split()
    cmd = parts[0]
    args = parts[1:]
    sub = args[0] if args else ""
    if cmd in FLAG_COMMANDS:
        flag = FLAG_COMMANDS[cmd]
        if sub in ON_WORDS + OFF_WORDS:
            want = sub in ON_WORDS
            val = await set_flag(client, uid, flag, want)
            if want and not val and flag in _LOOPS:
                # حالت کم‌مصرف: حلقه‌ی پس‌زمینه پیش‌فرض غیرفعال است؛ به‌جای پاسخ گمراه‌کننده توضیح بده.
                await safe_edit_or_silent(
                    event,
                    "⚠️ " + FLAG_INFO[flag][0] + " در حالت کم‌مصرف غیرفعال است.\n"
                    "برای فعال‌سازی: `export ENABLE_BG_LOOPS=1` و اجرای دوباره‌ی ربات.",
                    delete_after=6.0,
                )
            else:
                await safe_edit_or_silent(event, _flag_to_text(flag, val))
        else:
            cur = flag_on(uid, flag)
            msg = FLAG_INFO[flag][0] + ": " + ("🟢 روشن" if cur else "🔴 خاموش") + "\n" + "برای تغییر: `" + cmd + " روشن` یا `" + cmd + " خاموش`"
            await event.respond(msg)
        return
    if cmd == ".حساب":
        expr = t[len(cmd):].strip()
        try:
            result = format_number(safe_eval(expr))
            await safe_edit_or_silent(event, "🧮 `" + expr + "` = **" + result + "**")
        except ZeroDivisionError:
            await event.respond("⚠️ تقسیم بر صفر!")
        except Exception:
            await event.respond("⚠️ عبارت نامعتبره. مثال: .حساب 2*(3+4)")
        return
    if cmd == ".اکشن":
        action = ACTIONS.get(sub)
        if not action:
            await event.respond("⚠️ نوع اکشن: تایپ، ویس، ویدیو، عکس، بازی. مثال: .اکشن تایپ 10")
            return
        try:
            secs = int(convert_persian_digits(args[1])) if len(args) > 1 else 5
        except ValueError:
            secs = 5
        secs = max(1, min(secs, 120))
        chat_id = event.chat_id
        try:
            await event.delete()
        except Exception:
            pass
        async with client.action(chat_id, action):
            await asyncio.sleep(secs)
        return
    s = get(uid)
    if cmd == ".پاسخ":
        if sub in ON_WORDS + OFF_WORDS:
            val = await set_flag(client, uid, "autoreply", sub in ON_WORDS)
            await safe_edit_or_silent(event, _flag_to_text("autoreply", val))
        elif sub == "افزودن":
            body = t[len(cmd):].strip()[len("افزودن"):].strip()
            if "|" not in body:
                await event.respond("⚠️ فرمت: .پاسخ افزودن کلمه | متن پاسخ")
                return
            kw, answer = [x.strip() for x in body.split("|", 1)]
            if not kw or not answer:
                await event.respond("⚠️ کلمه و متن پاسخ نباید خالی باشن.")
                return
            s["rules"][kw] = answer
            save(uid)
            await safe_edit_or_silent(event, "✅ پاسخ برای «" + kw + "» ذخیره شد. (" + str(len(s["rules"])) + " قانون)")
        elif sub == "حذف" and len(args) > 1:
            kw = t[len(cmd):].strip()[len("حذف"):].strip()
            if s["rules"].pop(kw, None) is None:
                await event.respond("⚠️ همچین کلمه‌ای نیست.")
                return
            save(uid)
            await safe_edit_or_silent(event, "✅ «" + kw + "» حذف شد.")
        elif sub == "لیست":
            if not s["rules"]:
                await event.respond("📭 هیچ پاسخی تعریف نشده.")
            else:
                lines = ["• `" + k + "` ← " + v[:40] for k, v in s["rules"].items()]
                await event.respond("💬 **پاسخ‌ها:**\n" + "\n".join(lines))
        else:
            await event.respond(HELP_TEXT)
        return
    if cmd == ".منشی":
        if sub in ON_WORDS + OFF_WORDS:
            val = await set_flag(client, uid, "secretary", sub in ON_WORDS)
            await safe_edit_or_silent(event, _flag_to_text("secretary", val))
        elif sub == "متن" and len(args) > 1:
            s["secretary_text"] = t[len(cmd):].strip()[len("متن"):].strip()
            save(uid)
            await safe_edit_or_silent(event, "**متن منشی با موفقیت ذخیره شد**")
        elif sub == "ساعت":
            val = args[1] if len(args) > 1 else ""
            if val == "حذف":
                s["work_hours"] = None
                save(uid)
                await safe_edit_or_silent(event, "✅ ساعت کاری حذف شد.")
                return
            import re as _re
            m = _re.match(r"^(\d{1,2})\s*[-–]\s*(\d{1,2})$", convert_persian_digits(val))
            if not m or not (0 <= int(m.group(1)) <= 24 and 0 <= int(m.group(2)) <= 24):
                await event.respond("⚠️ فرمت: .منشی ساعت 9-17")
                return
            s["work_hours"] = [int(m.group(1)), int(m.group(2))]
            save(uid)
            await safe_edit_or_silent(event, "✅ ساعت کاری " + m.group(1) + " تا " + m.group(2) + " ثبت شد.")
        else:
            wh = s["work_hours"]
            await event.respond(
                "🧑‍💼 **منشی:** " + ("🟢 روشن" if flag_on(uid, "secretary") else "🔴 خاموش") + "\n"
                + "متن: " + s["secretary_text"] + "\n"
                + "ساعت کاری: " + (str(wh[0]) + " تا " + str(wh[1]) if wh else "تنظیم نشده")
            )
        return
    if cmd == ".واکنش":
        if sub in ON_WORDS + OFF_WORDS:
            val = await set_flag(client, uid, "react_chat", sub in ON_WORDS)
            await safe_edit_or_silent(event, _flag_to_text("react_chat", val))
        elif sub == "ایموجی" and len(args) > 1:
            s["react_emoji"] = args[1]
            save(uid)
            await safe_edit_or_silent(event, "✅ ایموجی واکنش: " + args[1])
        else:
            await event.respond("😊 ایموجی واکنش: " + s["react_emoji"])
        return
    if cmd == ".خوشامد":
        if sub in ON_WORDS + OFF_WORDS:
            cid = event.chat_id
            ids = [int(x) for x in s["welcome_chats"]]
            if sub in ON_WORDS and cid not in ids:
                ids.append(cid)
            if sub in OFF_WORDS and cid in ids:
                ids.remove(cid)
            s["welcome_chats"] = ids
            save(uid)
            await safe_edit_or_silent(event, "✅ خوش‌آمدگویی این چت: " + ("روشن" if sub in ON_WORDS else "خاموش"))
        elif sub == "متن" and len(args) > 1:
            s["welcome_text"] = t[len(cmd):].strip()[len("متن"):].strip()
            save(uid)
            await safe_edit_or_silent(event, "✅ متن خوش‌آمدگویی ذخیره شد. ({name} = نام عضو)")
        else:
            await event.respond("👋 متن: " + s["welcome_text"])
        return

    async def _resolve_target_id():
        if event.is_reply:
            r = await event.get_reply_message()
            if r and r.sender_id:
                return int(r.sender_id)
        if len(args) > 1:
            raw_id = convert_persian_digits(args[1]).lstrip("@")
            try:
                return int(raw_id)
            except ValueError:
                try:
                    ent = await client.get_entity(raw_id)
                    return int(ent.id)
                except Exception:
                    return None
        return None

    # ── دشمن ──
    if cmd == ".دشمن":
        if sub == "متن" and len(args) > 1:
            s["enemy_text"] = t[len(cmd):].strip()[len("متن"):].strip()
            save(uid)
            await safe_edit_or_silent(event, "✅ متن دشمن ذخیره شد.")
            return
        if sub == "لیست":
            ids = _as_int_list(s.get("enemies", []))
            if not ids:
                await event.respond("📭 لیست دشمن خالیه.")
            else:
                await event.respond("🚫 **دشمن‌ها:**\n" + "\n".join(f"• `{i}`" for i in ids))
            return
        if sub in ("افزودن", "حذف"):
            tid = await _resolve_target_id()
            if tid is None:
                await event.respond("⚠️ ریپلای کن یا آیدی بده. مثال: `.دشمن افزودن` (ریپلای) یا `.دشمن افزودن 123456`")
                return
            if sub == "افزودن":
                ok = list_add(uid, "enemies", tid)
                await safe_edit_or_silent(event, ("✅ به لیست دشمن اضافه شد: " if ok else "ℹ️ از قبل بود: ") + f"`{tid}`")
            else:
                ok = list_remove(uid, "enemies", tid)
                await safe_edit_or_silent(event, ("✅ از لیست دشمن حذف شد: " if ok else "ℹ️ تو لیست نبود: ") + f"`{tid}`")
            return
        await event.respond("🚫 `.دشمن افزودن|حذف|لیست|متن ...`")
        return

    # ── دوست ──
    if cmd == ".دوست":
        if sub == "لیست":
            ids = _as_int_list(s.get("friends", []))
            if not ids:
                await event.respond("📭 لیست دوست خالیه.")
            else:
                await event.respond("💚 **دوست‌ها:**\n" + "\n".join(f"• `{i}`" for i in ids))
            return
        if sub in ("افزودن", "حذف"):
            tid = await _resolve_target_id()
            if tid is None:
                await event.respond("⚠️ ریپلای کن یا آیدی بده.")
                return
            if sub == "افزودن":
                ok = list_add(uid, "friends", tid)
                await safe_edit_or_silent(event, ("✅ دوست اضافه شد: " if ok else "ℹ️ از قبل بود: ") + f"`{tid}`")
            else:
                ok = list_remove(uid, "friends", tid)
                await safe_edit_or_silent(event, ("✅ دوست حذف شد: " if ok else "ℹ️ تو لیست نبود: ") + f"`{tid}`")
            return
        await event.respond("💚 `.دوست افزودن|حذف|لیست`")
        return

    # ── سکوت ──
    if cmd == ".سکوت":
        if sub == "لیست":
            ids = _as_int_list(s.get("mutes", []))
            if not ids:
                await event.respond("📭 لیست سکوت خالیه.")
            else:
                await event.respond("🔇 **سکوت:**\n" + "\n".join(f"• `{i}`" for i in ids))
            return
        if sub in ("افزودن", "حذف"):
            tid = await _resolve_target_id()
            if tid is None:
                await event.respond("⚠️ ریپلای کن یا آیدی بده.")
                return
            if sub == "افزودن":
                ok = list_add(uid, "mutes", tid)
                await safe_edit_or_silent(event, ("✅ سکوت شد: " if ok else "ℹ️ از قبل بود: ") + f"`{tid}`")
            else:
                ok = list_remove(uid, "mutes", tid)
                await safe_edit_or_silent(event, ("✅ از سکوت درآمد: " if ok else "ℹ️ تو لیست نبود: ") + f"`{tid}`")
            return
        await event.respond("🔇 `.سکوت افزودن|حذف|لیست`")
        return

    # ── فیلتر کلمات (flag command handled above for on/off) ──
    if cmd == ".فیلتر":
        if sub in ON_WORDS + OFF_WORDS:
            val = await set_flag(client, uid, "word_filter", sub in ON_WORDS)
            await safe_edit_or_silent(event, _flag_to_text("word_filter", val))
            return
        if sub == "افزودن" and len(args) > 1:
            word = t[len(cmd):].strip()[len("افزودن"):].strip()
            if not word:
                await event.respond("⚠️ کلمه خالیه.")
                return
            words = list(s.get("filter_words") or [])
            if word not in words:
                words.append(word)
                s["filter_words"] = words
                save(uid)
            await safe_edit_or_silent(event, f"✅ کلمه «{word}» به فیلتر اضافه شد. ({len(words)} کلمه)")
            return
        if sub == "حذف" and len(args) > 1:
            word = t[len(cmd):].strip()[len("حذف"):].strip()
            words = list(s.get("filter_words") or [])
            if word in words:
                words.remove(word)
                s["filter_words"] = words
                save(uid)
                await safe_edit_or_silent(event, f"✅ «{word}» حذف شد.")
            else:
                await event.respond("⚠️ این کلمه تو فیلتر نیست.")
            return
        if sub == "لیست":
            words = s.get("filter_words") or []
            if not words:
                await event.respond("📭 فیلتر خالیه.")
            else:
                await event.respond("🚫 **کلمات فیلتر:**\n" + "\n".join(f"• `{w}`" for w in words))
            return
        await event.respond("🚫 `.فیلتر افزودن کلمه / حذف کلمه / لیست / روشن|خاموش`")
        return

    # ── عضویت اجباری ──
    if cmd == ".عضویت":
        if sub in ON_WORDS + OFF_WORDS:
            val = await set_flag(client, uid, "force_join", sub in ON_WORDS)
            await safe_edit_or_silent(event, _flag_to_text("force_join", val))
            return
        if sub == "متن" and len(args) > 1:
            s["force_join_text"] = t[len(cmd):].strip()[len("متن"):].strip()
            save(uid)
            await safe_edit_or_silent(event, "✅ متن عضویت اجباری ذخیره شد. ({channels} = لیست کانال‌ها)")
            return
        if sub == "لیست":
            ids = _as_int_list(s.get("force_join_channels", []))
            if not ids:
                await event.respond("📭 هیچ کانالی تنظیم نشده.")
            else:
                await event.respond("📣 **کانال‌های اجباری:**\n" + "\n".join(f"• `{i}`" for i in ids))
            return
        if sub in ("افزودن", "حذف"):
            target = None
            if len(args) > 1:
                raw = convert_persian_digits(args[1]).lstrip("@")
                try:
                    target = int(raw)
                except ValueError:
                    try:
                        ent = await client.get_entity(raw)
                        target = int(ent.id)
                    except Exception:
                        target = None
            if target is None and (event.is_channel or not event.is_private):
                target = int(event.chat_id)
            if target is None:
                await event.respond("⚠️ آیدی/یوزرنیم کانال بده یا دستور رو داخل کانال بزن.")
                return
            ids = _as_int_list(s.get("force_join_channels", []))
            if sub == "افزودن":
                if target not in ids:
                    ids.append(target)
                    s["force_join_channels"] = ids
                    save(uid)
                await safe_edit_or_silent(event, f"✅ کانال `{target}` اضافه شد.")
            else:
                if target in ids:
                    ids.remove(target)
                    s["force_join_channels"] = ids
                    save(uid)
                    await safe_edit_or_silent(event, f"✅ کانال `{target}` حذف شد.")
                else:
                    await event.respond("⚠️ این کانال تو لیست نیست.")
            return
        await event.respond("📣 `.عضویت افزودن|حذف|لیست|متن ... / روشن|خاموش`")
        return

    # ── کامنت اول ──
    if cmd == ".کامنتاول":
        if sub in ON_WORDS + OFF_WORDS:
            val = await set_flag(client, uid, "first_comment", sub in ON_WORDS)
            await safe_edit_or_silent(event, _flag_to_text("first_comment", val))
            return
        if sub == "متن" and len(args) > 1:
            s["first_comment_text"] = t[len(cmd):].strip()[len("متن"):].strip()
            save(uid)
            await safe_edit_or_silent(event, "✅ متن کامنت اول ذخیره شد.")
            return
        if sub == "لیست":
            ids = _as_int_list(s.get("first_comment_channels", []))
            if not ids:
                await event.respond("📭 هیچ کانالی برای کامنت اول نیست.")
            else:
                await event.respond("💬 **کانال‌های کامنت اول:**\n" + "\n".join(f"• `{i}`" for i in ids))
            return
        if sub in ON_WORDS + OFF_WORDS + ("افزودن", "حذف"):
            pass
        if sub in ("افزودن", "حذف") or (sub in ON_WORDS + OFF_WORDS and event.is_channel):
            # also allow adding current channel
            pass
        if sub in ("افزودن", "حذف"):
            on = toggle_chat_list(uid, "first_comment_channels", event.chat_id) if sub == "افزودن" or sub == "حذف" else False
            # explicit add/remove
            cid = int(event.chat_id)
            ids = _as_int_list(s.get("first_comment_channels", []))
            if sub == "افزودن":
                if cid not in ids:
                    ids.append(cid)
                    s["first_comment_channels"] = ids
                    save(uid)
                await safe_edit_or_silent(event, f"✅ کانال `{cid}` برای کامنت اول اضافه شد.")
            else:
                if cid in ids:
                    ids.remove(cid)
                    s["first_comment_channels"] = ids
                    save(uid)
                await safe_edit_or_silent(event, f"✅ کانال `{cid}` از کامنت اول حذف شد.")
            return
        # shorthand: .کامنتاول روشن inside channel adds it
        await event.respond("💬 `.کامنتاول روشن|خاموش / متن ... / افزودن|حذف (داخل کانال) / لیست`")
        return

    # ── اکشن دائمی چت ──
    if cmd in (".اکشنچت", ".اکشن‌چت"):
        if sub in OFF_WORDS + ("خاموش", "stop", "off"):
            acts = dict(s.get("action_chats") or {})
            acts.pop(str(event.chat_id), None)
            s["action_chats"] = acts
            save(uid)
            _stop_action_loop(uid, int(event.chat_id))
            await safe_edit_or_silent(event, "✅ اکشن دائمی این چت خاموش شد.")
            return
        action = ACTIONS.get(sub)
        if not action:
            await event.respond("⚠️ `.اکشنچت تایپ|ویس|ویدیو|عکس|بازی` یا `.اکشنچت خاموش`")
            return
        acts = dict(s.get("action_chats") or {})
        acts[str(event.chat_id)] = action
        s["action_chats"] = acts
        save(uid)
        _start_action_loop(client, uid, int(event.chat_id), action)
        try:
            await event.delete()
        except Exception:
            pass
        await client.send_message(event.chat_id, f"✅ اکشن دائمی «{sub}» برای این چت روشن شد.\nخاموش: `.اکشنچت خاموش`")
        return

    await event.respond(HELP_TEXT)
