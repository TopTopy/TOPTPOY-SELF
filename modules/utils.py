"""توابع کمکی و ابزارهای مشترک (Utils)."""

import os
import copy
import json
import time
import random
import asyncio
from telethon.errors import SlowModeWaitError, RPCError

# global state tracking for rate limiting & locks
_locks = {}
_last_sent = {}
_slowmode_cache = {}

# کلمه‌هایی که سلف خودش زمان‌بندی می‌کنه؛ فقط تطابق کامل حساب می‌شه
# (تا پیام‌های دستی مثل «جمعه» یا «ماهیتابه» اشتباهی شمرده/حذف نشن)
MEOW_WORDS = ("مع", "میو", "میو میو", "معو")
FISH_WORDS = ("ماهی", "ماهیگیری")
FRIDGE_WORDS = ("یخچال میویی", "یخچال")

def is_meow_text(txt) -> bool:
    return (txt or "").strip() in MEOW_WORDS

def is_fish_text(txt) -> bool:
    return (txt or "").strip() in FISH_WORDS

def is_fridge_text(txt) -> bool:
    return (txt or "").strip() in FRIDGE_WORDS

def convert_persian_digits(txt: str) -> str:
    # convert fa/ar numbers to en for math and regex parsing
    if not txt:
        return ""
    fa = "۰۱۲۳۴۵۶۷۸۹"
    ar = "٠١٢٣٤٥٦٧٨٩"
    en = "0123456789"
    for i in range(10):
        txt = txt.replace(fa[i], en[i]).replace(ar[i], en[i])
    return txt

def get_chat_lock(u_id: int, c_id: int) -> asyncio.Lock:
    # lock per user and chat to avoid concurrent message collisions
    k = (u_id, c_id)
    if k not in _locks:
        _locks[k] = asyncio.Lock()
    return _locks[k]

def _check_dir():
    if not os.path.exists("settings"):
        try:
            os.makedirs("settings", exist_ok=True)
            if hasattr(os, 'chmod'):
                try: os.chmod("settings", 0o700)
                except Exception: pass
        except Exception as err:
            print(f"[!] cant create settings dir: {err}")

# کش خواندن فایل‌های تنظیمات: با هر پیام ورودی، همه‌ی ماژول‌ها JSON را دوباره نمی‌خوانند.
# کلید = مسیر فایل؛ مقدار = (mtime_ns, size, داده). هر نوشتن، کش همان فایل را پاک می‌کند.
_json_cache = {}


def load_json_setting(fn: str, default=None):
    """خواندن تنظیمات: اول DB (پایدار)، بعد فایل settings/."""
    _check_dir()
    fp = os.path.join("settings", fn)
    fallback = default if default is not None else {}
    if not isinstance(fallback, (dict, list)):
        fallback_copy = fallback
    else:
        fallback_copy = copy.deepcopy(fallback)

    # 1) جدول users.settings (مثل Onyx) سپس kv
    try:
        from cluster_db import get_db
        db = get_db()
        row = None
        uid = None
        import re as _re
        m = _re.match(r"^(.+)_(\d+)\.json$", fn)
        if m:
            uid = int(m.group(2))
            row = db.get_user_row(uid)
        if row and isinstance(row.get("settings"), dict) and fn in row["settings"]:
            data = row["settings"][fn]
            if isinstance(data, (dict, list)):
                return copy.deepcopy(data)
        rec = db.get("settings", fn, None)
        if isinstance(rec, dict):
            data = rec["data"] if "data" in rec and isinstance(rec.get("data"), (dict, list)) else rec
            if isinstance(data, (dict, list)):
                _json_cache[f"db:{fn}"] = data
                try:
                    with open(fp, "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass
                return copy.deepcopy(data)
    except Exception as exc:
        if any(os.getenv(k) for k in ("DATABASE_URL", "DATABASE_PUBLIC_URL", "POSTGRES_URL")):
            print(f"[!] load_json_setting DB ({fn}): {type(exc).__name__}: {exc}")

    # 2) فایل لوکال
    try:
        st = os.stat(fp)
    except OSError:
        return fallback_copy
    if not os.path.isfile(fp):
        return fallback_copy
    sig = (st.st_mtime_ns, st.st_size)
    hit = _json_cache.get(fp)
    if hit is not None and hit[0] == sig:
        return copy.deepcopy(hit[1])
    try:
        with open(fp, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return fallback_copy
    _json_cache[fp] = (sig, data)
    return copy.deepcopy(data)

def save_json_setting(fn: str, data):
    """ذخیره تنظیمات در فایل + PostgreSQL تا با دیپلوی پاک نشود."""
    _check_dir()
    fp = os.path.join("settings", fn)
    tmp_fp = f"{fp}.tmp_{random.randint(1000, 9999)}"
    try:
        with open(tmp_fp, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_fp, fp)
        _json_cache.pop(fp, None)
        _json_cache.pop(f"db:{fn}", None)
    except Exception as ex:
        print(f"[!] error saving {fn}: {ex}")
        if os.path.exists(tmp_fp):
            try:
                os.remove(tmp_fp)
            except Exception:
                pass
    # پایدار در DB
    try:
        from cluster_db import get_db
        payload = data
        if isinstance(data, list):
            payload = {"data": data}
        elif isinstance(data, dict):
            payload = data
        else:
            payload = {"data": data}
        get_db().put("settings", fn, payload)
        import re as _re
        m = _re.match(r"^(.+)_(\d+)\.json$", fn)
        if m:
            get_db().upsert_user(int(m.group(2)), settings_key=fn, settings_value=data)
    except Exception as ex:
        print(f"[!] error saving {fn} to DB: {ex}")

async def get_slowmode_delay(client, chat_id: int) -> int:
    # slowmode_seconds فقط روی ChannelFull هست، نه روی Channel؛ پس یه بار می‌گیریم و یک ساعت کش می‌کنیم
    now = time.time()
    hit = _slowmode_cache.get(chat_id)
    if hit and now - hit[0] < 3600:
        return hit[1]
    delay = 0
    try:
        ent = await client.get_entity(chat_id)
        if getattr(ent, "megagroup", False):
            from telethon.tl.functions.channels import GetFullChannelRequest
            full = await client(GetFullChannelRequest(ent))
            delay = getattr(full.full_chat, "slowmode_seconds", 0) or 0
    except Exception:
        delay = 0
    _slowmode_cache[chat_id] = (now, delay)
    return delay

async def send_message_safe(client, chat_id: int, text: str, **kwargs):
    # safe sender with slowmode wait handling
    uid = getattr(client, 'uid', 0)
    key = (uid, chat_id)

    sm_delay = await get_slowmode_delay(client, chat_id)
    if sm_delay > 0:
        prev = _last_sent.get(key, 0)
        diff = time.time() - prev
        if diff < sm_delay:
            wait = sm_delay - diff + random.uniform(1.5, 3.5)
            await asyncio.sleep(wait)

    retry_count = 0
    last_exc = None
    while retry_count < 3:
        try:
            res = await client.send_message(chat_id, text, **kwargs)
            _last_sent[key] = time.time()
            return res
        except SlowModeWaitError as e:
            last_exc = e
            w = e.seconds + random.randint(2, 5)
            await asyncio.sleep(w)
            retry_count += 1
        except RPCError as rpc_e:
            print(f"[!] send_message_safe RPC error in {chat_id}: {rpc_e}")
            raise rpc_e
        except Exception as ex:
            last_exc = ex
            retry_count += 1
            if retry_count >= 3:
                raise ex
            await asyncio.sleep(2)
    # قبلاً اینجا بی‌صدا None برمی‌گشت و لوپ‌ها بدون مکث پیام می‌فرستادن
    raise last_exc if last_exc else RuntimeError("send_message_safe: retries exhausted")
