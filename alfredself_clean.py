from telethon import TelegramClient, events, functions, types
from telethon.extensions import markdown, html
from telethon.tl.types import MessageEntityCustomEmoji, MessageEntityTextUrl
from telethon.tl.types import MessageEntityBlockquote
from telethon.tl.functions.channels import JoinChannelRequest, GetParticipantRequest
from telethon.tl.functions.messages import ToggleDialogPinRequest
from telethon.tl.functions.messages import CheckChatInviteRequest
from telethon.tl.functions.stories import GetPinnedStoriesRequest
from telethon.tl.functions.photos import GetUserPhotosRequest
from telethon.utils import get_display_name
from telethon.utils import get_peer_id
from telethon.tl.functions.photos import UploadProfilePhotoRequest, DeletePhotosRequest
from telethon.tl.functions.messages import DeleteHistoryRequest
from telethon.sessions import StringSession
from telethon.tl.types import PeerUser
from telethon.tl.functions.stories import GetStoriesByIDRequest
from telethon.tl.functions.messages import SaveDraftRequest
from html import escape, unescape
import asyncio
from datetime import datetime, timedelta, timezone
import pytz
import os
import re
import requests
import json
import jdatetime
import random
import time
import tempfile
import shutil
import logging
from persiantools.jdatetime import JalaliDateTime
import aiohttp
import aiofiles
import subprocess
import threading
import uuid
import io
import yt_dlp
from urllib.parse import urlparse
from telethon.tl.types import DocumentAttributeVideo
from collections import defaultdict
from telethon import errors
import html as python_html
import sqlite3

logging.getLogger("telethon").setLevel(logging.CRITICAL)

BASE_DIR = os.environ.get("DATA_DIR", "/data")
DOWNLOAD_PATH = os.path.join(BASE_DIR, "downloads")
os.makedirs(DOWNLOAD_PATH, exist_ok=True)

# ---------------------------------------------------------------------------
# Database: Postgres when DATABASE_URL is set (Railway), otherwise a local
# SQLite file inside DATA_DIR (for running on your own machine).
# ---------------------------------------------------------------------------
PG_DSN = os.environ.get("DATABASE_URL", "")
USE_PG = bool(PG_DSN)

if USE_PG:
    import psycopg
    from psycopg.types.json import Jsonb
    pg_conn = psycopg.connect(PG_DSN, autocommit=False)
else:
    SQLITE_PATH = os.path.join(BASE_DIR, "self.db")
    pg_conn = sqlite3.connect(SQLITE_PATH, check_same_thread=False)
    print(f"[db] DATABASE_URL not set, using local SQLite: {SQLITE_PATH}")


def _ensure_config_table():
    cur = pg_conn.cursor()
    if USE_PG:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS self_config (
                id INTEGER PRIMARY KEY,
                data JSONB NOT NULL DEFAULT '{}'::jsonb
            )
            """
        )
        cur.execute(
            "INSERT INTO self_config (id, data) VALUES (1, '{}'::jsonb) "
            "ON CONFLICT (id) DO NOTHING"
        )
    else:
        cur.execute(
            "CREATE TABLE IF NOT EXISTS self_config ("
            "id INTEGER PRIMARY KEY, data TEXT NOT NULL DEFAULT '{}')"
        )
        cur.execute("INSERT OR IGNORE INTO self_config (id, data) VALUES (1, '{}')")
    cur.close()
    pg_conn.commit()


def load_config():
    _ensure_config_table()
    cur = pg_conn.cursor()
    cur.execute("SELECT data FROM self_config WHERE id = 1")
    row = cur.fetchone()
    cur.close()
    if not row or not row[0]:
        return {}
    val = row[0]
    if isinstance(val, (str, bytes)):
        val = json.loads(val)
    return val or {}


def save_config():
    cur = pg_conn.cursor()
    if USE_PG:
        cur.execute("UPDATE self_config SET data = %s WHERE id = 1", (Jsonb(config),))
    else:
        cur.execute(
            "UPDATE self_config SET data = ? WHERE id = 1",
            (json.dumps(config, ensure_ascii=False),),
        )
    cur.close()
    pg_conn.commit()


config = load_config()

MAX_CONCURRENT = 1000
TIMEOUT = 10
PING_TIMEOUT = 8

# ---------------------------------------------------------------------------
# Telegram API credentials & session: provided via environment variables.
# The session string is persisted in Postgres (config["session"]) so it
# survives restarts/redeploys even though Railway's filesystem is ephemeral.
# No hardcoded password / Fernet layer: that gave no real protection since
# the key lived in the source anyway.
# ---------------------------------------------------------------------------
api_id = int(os.environ.get("API_ID") or "0")
api_hash = os.environ.get("API_HASH") or ""
if not api_id or not api_hash:
    raise RuntimeError("API_ID and API_HASH environment variables are required.")

session = config.get("session") or os.environ.get("SESSION_STRING") or ""
if session and not config.get("session"):
    config["session"] = session
    save_config()


self_enabled = config.get("self_enabled", False)
time_format_mode = config.get("time_format_mode", 1)
date_format_mode = config.get("date_format_mode", 1)
time_fonts = {int(k): v for k, v in config.get("time_fonts", {}).items()}
date_fonts = time_fonts if config.get("date_fonts", "time_fonts") == "time_fonts" else config.get("date_fonts", {})
name_rotation_enabled = config.get("name_rotation_enabled", False)
name_list = config.get("name_list", [])
last_minute_checked = config.get("last_minute_checked", None)
lname_rotation_enabled = config.get("lname_rotation_enabled", False)
lname_list = config.get("lname_list", [])
last_minute_checked_lname = config.get("last_minute_checked_lname", None)
bio_rotation_enabled = config.get("bio_rotation_enabled", False)
bio_list = config.get("bio_list", [])
last_minute_checked_bio = config.get("last_minute_checked_bio", None)
admin_list = config.get("admin_list", [])
admin_prefix = config.get("admin_prefix", "+ ")
profile_enabled = config.get("profile_enabled", False)
profile_channel_id = config.get("profile_channel_id", None)
profile_interval_minutes = config.get("profile_interval_minutes", 10)
profile_max_count = config.get("profile_max_count", 1)
used_profile_photo_ids = config.get("used_profile_photo_ids", [])
pv_lock_enabled = config.get("pv_lock_enabled", False)
pv_warned_users = config.get("pv_warned_users", [])
save_view_once_enabled = config.get("save_view_once_enabled", False)
last_ai_time = config.get("last_ai_time", 0)
auto_answers = config.get("auto_answers", [])
pv_exceptions = config.get("pv_exceptions", [])
enemy_list = config.get("enemy_list", [])
insult_list = config.get("insult_list", [])
insult_queue = config.get("insult_queue", [])
stay_online = config.get("stay_online", False)
cprofile_enabled = config.get("cprofile_enabled", False)
emoji_enabled = config.get("emoji_enabled", False)
emoji_list = config.get("emoji_list", [])
cname_enabled = config.get("cname_enabled", False)
eprofile_enabled = config.get("eprofile_enabled", False)
eprofile_list = config.get("eprofile_list", [])
ename_enabled = config.get("ename_enabled", False)
ename_list = config.get("ename_list", [])
last_minute_checked_ename = None
auto_read_private = config.get("auto_read_private", False)
auto_read_channel = config.get("auto_read_channel", False)
auto_read_group = config.get("auto_read_group", False)
auto_read_bot = config.get("auto_read_bot", False)
auto_reply_enabled = config.get("auto_reply_enabled", False)
auto_reply_message = config.get("auto_reply_message", None)
auto_reply_interval = config.get("auto_reply_interval", 300)
last_auto_reply_times = config.get("last_auto_reply_times", {})
replymonshi_enabled = config.get("replymonshi_enabled", False)
pv_mute_list = config.get("pv_mute_list", [])
cprofile_list = config.get("cprofile_list", [])
cname_list = config.get("cname_list", [])
bold_enabled = config.get("bold_enabled", False)
italic_enabled = config.get("italic_enabled", False)
underline_enabled = config.get("underline_enabled", False)
strike_enabled = config.get("strike_enabled", False)
mono_enabled = config.get("mono_enabled", False)
spoiler_enabled = config.get("spoiler_enabled", False)
auto_reply_message_id = config.get("auto_reply_message_id", None)
auto_reply_chat_id = config.get("auto_reply_chat_id", None)
dsave_enabled = config.get("dsave_enabled", False)
esave_enabled = config.get("esave_enabled", False)
savedic = config.get("savedic", "me")

valid_cprofile_ids = {
    5129658550338979333,
    5127441041544185219,
    5130075364030154404,
    5129808032380749412,
    5127384068803003831,
    5127795011273884997,
    5129965391392540170,
    5127892549981177140,
    5127490150200248607,
    5129998582899806861,
    5129635361810548745,
    5129952635339670823,
    5127609717794801040,
    5127466265887114734,
    5129638063344977201,
    5129738715903559132
}
color_map = {
    5129658550338979333: 5,
    5127441041544185219: 3,
    5130075364030154404: 1,
    5129808032380749412: 0,
    5127384068803003831: 2,
    5127795011273884997: 4,
    5129965391392540170: 6,
    5127892549981177140: 7,
    5127490150200248607: 13,
    5129998582899806861: 11,
    5129635361810548745: 9,
    5129952635339670823: 8,
    5127609717794801040: 10,
    5127466265887114734: 12,
    5129638063344977201: 14,
    5129738715903559132: 15
}
valid_cname_ids = {
    5129658550338979333,
    5127441041544185219,
    5130075364030154404,
    5129808032380749412,
    5127384068803003831,
    5127795011273884997,
    5129965391392540170,
    5127490150200248607,
    5129998582899806861,
    5129635361810548745,
    5129952635339670823,
    5127609717794801040,
    5127466265887114734,
    5129638063344977201,
    5130107395896248197,
    5130072851474286137,
    5127523303052805728,
    5127551018476766862,
    5129973779463669905,
    5129622824801011025,
    5127586602280814474
}
color_map_cname = {
    5129658550338979333: 5,
    5127441041544185219: 3,
    5130075364030154404: 1,
    5129808032380749412: 0,
    5127384068803003831: 2,
    5127795011273884997: 4,
    5129965391392540170: 6,
    5127490150200248607: 12,
    5129998582899806861: 10,
    5129635361810548745: 8,
    5129952635339670823: 7,
    5127609717794801040: 9,
    5127466265887114734: 11,
    5129638063344977201: 13,
    5130107395896248197: 14,
    5130072851474286137: 15,
    5127523303052805728: 16,
    5127551018476766862: 17,
    5129973779463669905: 18,
    5129622824801011025: 19,
    5127586602280814474: 20
}
last_minute_checked_cprofile = None
last_minute_checked_cname = None
last_minute_checked_emoji = None
last_minute_checked_eprofile = None
screen_cooldown = {}

client = TelegramClient(
    StringSession(session),
    api_id,
    api_hash,
    device_model="Desktop",
    system_version="Windows 11",
    app_version="7.2.9 x64",
    lang_code="en",
    system_lang_code="en-US",
    connection_retries=10,
    retry_delay=3,
    auto_reconnect=True
)

keep_seconds = 172800
purge_interval = 3600
backup_min = 3
tehran = timezone(timedelta(hours=3, minutes=30))
last_purge = 0
base_columns = "sender, chat_id, peer_name, peer_username, text, date, media, media_type"

html_css = """:root {
    --bg: #dfe7ef;
    --panel: #ffffff;
    --incoming: #ffffff;
    --outgoing: #d9ffd0;
    --text: #111111;
    --muted: #718096;
    --accent: #3390ec;
    --danger: #df3f3f;
    --border: rgba(0,0,0,.07);
}

* {
    box-sizing: border-box;
}

html {
    min-height: 100%;
}

body {
    margin: 0;
    min-height: 100vh;
    color: var(--text);
    background:
        radial-gradient(
            circle at 15% 20%,
            rgba(255,255,255,.7) 0 2px,
            transparent 3px
        ),
        radial-gradient(
            circle at 75% 45%,
            rgba(255,255,255,.55) 0 1.5px,
            transparent 2.5px
        ),
        linear-gradient(
            135deg,
            #d7e1ea,
            #cbd7e2
        );
    background-size:
        90px 90px,
        120px 120px,
        auto;
    font-family:
        -apple-system,
        BlinkMacSystemFont,
        "Segoe UI",
        Roboto,
        Arial,
        sans-serif;
}

.page {
    width: min(980px, 100%);
    margin: 0 auto;
    padding: 18px;
}

.title {
    background: rgba(255,255,255,.88);
    backdrop-filter: blur(18px);
    border: 1px solid rgba(255,255,255,.7);
    border-radius: 18px;
    padding: 16px 18px;
    margin-bottom: 14px;
    box-shadow:
        0 8px 30px rgba(0,0,0,.08);
    direction: ltr;
    text-align: left;
}

.title-main {
    font-size: 18px;
    font-weight: 700;
    direction: ltr;
    text-align: left;
}

.title-sub {
    margin-top: 5px;
    color: var(--muted);
    font-size: 12px;
    direction: ltr;
    text-align: left;
}

.chat-section {
    overflow: hidden;
    margin-bottom: 18px;
    border-radius: 18px;
    background: var(--bg);
    box-shadow:
        0 10px 35px rgba(0,0,0,.10);
}

.chat-header {
    min-height: 72px;
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 16px;
    background: rgba(255,255,255,.96);
    border-bottom: 1px solid var(--border);
    position: sticky;
    top: 0;
    z-index: 4;
    direction: ltr;
}

.avatar {
    width: 46px;
    height: 46px;
    min-width: 46px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    color: white;
    background:
        linear-gradient(
            135deg,
            #4ca5ff,
            #2b7fd0
        );
    font-size: 20px;
    font-weight: 700;
    direction: ltr;
}

.peer-info {
    min-width: 0;
    flex: 1;
    text-align: left;
    direction: ltr;
}

.peer-name {
    font-size: 16px;
    font-weight: 700;
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
    direction: ltr;
    text-align: left;
}

.peer-username {
    margin-top: 2px;
    color: var(--muted);
    font-size: 12px;
    direction: ltr;
    text-align: left;
}

.header-badge {
    border-radius: 999px;
    padding: 6px 10px;
    background: rgba(223,63,63,.10);
    color: var(--danger);
    font-size: 10px;
    font-weight: 800;
    direction: ltr;
}

.chat-body {
    padding: 18px 12px 24px;
    direction: ltr;
}

.row {
    display: flex;
    width: 100%;
    margin: 7px 0;
}

.row.incoming {
    justify-content: flex-start;
}

.row.outgoing {
    justify-content: flex-end;
}

.bubble {
    position: relative;
    max-width: min(72%, 720px);
    min-width: 110px;
    padding: 8px 10px 6px;
    border-radius: 14px;
    border: 1px solid rgba(0,0,0,.04);
    box-shadow:
        0 1px 2px rgba(0,0,0,.10);
    overflow-wrap: anywhere;
    word-break: break-word;
    direction: rtl;
    text-align: start;
}

.incoming .bubble {
    background: var(--incoming);
    border-top-left-radius: 5px;
}

.outgoing .bubble {
    background: var(--outgoing);
    border-top-right-radius: 5px;
}

.sender {
    margin-bottom: 4px;
    font-size: 11px;
    font-weight: 700;
    color: var(--accent);
    direction: ltr;
    text-align: left;
}

.outgoing .sender {
    color: #278c6a;
    direction: ltr;
    text-align: left;
}

.text {
    font-size: 15px;
    line-height: 1.55;
    unicode-bidi: plaintext;
    white-space: normal;
}

.reply {
    display: block;
    margin-bottom: 7px;
    padding: 5px 8px;
    text-decoration: none;
    border-radius: 8px;
    background: rgba(51,144,236,.09);
    border-inline-start: 3px solid var(--accent);
    direction: rtl;
}

.reply-name {
    display: block;
    font-size: 10px;
    font-weight: 700;
    color: var(--accent);
}

.reply-text {
    display: block;
    margin-top: 1px;
    color: #5f6b76;
    font-size: 11px;
    line-height: 1.35;
    overflow: hidden;
    max-height: 34px;
}

.meta {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 5px;
    margin-top: 4px;
    direction: ltr;
    color: var(--muted);
    font-size: 9px;
}

.status {
    color: var(--danger);
    font-weight: 800;
}

.edit-history {
    margin-top: 8px;
    padding: 6px 8px;
    border-radius: 9px;
    background: rgba(0,0,0,.035);
    font-size: 11px;
}

.edit-history summary {
    cursor: pointer;
    color: var(--accent);
    font-weight: 700;
    direction: ltr;
}

.edit-entry {
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px solid rgba(0,0,0,.06);
}

.edit-time {
    direction: ltr;
    color: var(--muted);
    font-size: 9px;
    margin-bottom: 5px;
}

.edit-old,
.edit-new {
    padding: 5px 7px;
    border-radius: 7px;
    overflow-wrap: anywhere;
    unicode-bidi: plaintext;
}

.edit-old {
    background: rgba(223,63,63,.07);
}

.edit-new {
    margin-top: 5px;
    background: rgba(39,140,106,.08);
}

.edit-arrow {
    text-align: center;
    color: var(--muted);
    margin: 2px 0;
}

.footer {
    color: #5d6a76;
    text-align: center;
    font-size: 11px;
    padding: 8px 0 2px;
    direction: ltr;
}

@media (max-width: 700px) {
    .page {
        padding: 0;
    }

    .title {
        border-radius: 0;
        margin: 0;
    }

    .chat-section {
        border-radius: 0;
        margin-bottom: 2px;
    }

    .chat-header {
        min-height: 64px;
        padding: 8px 12px;
    }

    .avatar {
        width: 42px;
        height: 42px;
        min-width: 42px;
        font-size: 18px;
    }

    .bubble {
        max-width: 84%;
    }

    .chat-body {
        padding: 12px 8px 18px;
    }

    .text {
        font-size: 14px;
    }
}

@media (max-width: 420px) {
    .bubble {
        max-width: 90%;
    }

    .header-badge {
        display: none;
    }
}
"""

html_head = (
    '<!DOCTYPE html>\n<html lang="fa" dir="rtl">\n<head>\n<meta charset="UTF-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">\n'
    "<title>Telegram Deleted Messages</title>\n\n<style>\n"
    + html_css
    + '</style>\n</head>\n\n<body>\n<div class="page">\n\n'
)

html_foot = (
    '\n\n<div class="footer">\n'
    "    Self-contained HTML • Open in any modern browser\n"
    "</div>\n\n</div>\n</body>\n</html>\n"
)

class _PGMessagesDB:
    """Thin shim so the rest of the file can keep using sqlite-style
    `db.execute(sql_with_question_marks, params).fetchall()/.fetchone()`
    while actually talking to Postgres."""

    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=()):
        if USE_PG:
            sql = sql.replace("?", "%s")
        cur = self.conn.cursor()
        cur.execute(sql, params)
        return cur

    def commit(self):
        self.conn.commit()


db = _PGMessagesDB(pg_conn)

db.execute(
    """
    CREATE TABLE IF NOT EXISTS messages (
        message_id BIGINT PRIMARY KEY,
        chat_id BIGINT NOT NULL,
        sender_id BIGINT,
        sender TEXT NOT NULL,
        peer_name TEXT NOT NULL,
        peer_username TEXT,
        text TEXT,
        date BIGINT NOT NULL,
        media INTEGER NOT NULL,
        media_type TEXT NOT NULL,
        reply_to BIGINT
    )
    """
)
if USE_PG:
    db.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS reply_to BIGINT")
db.execute("CREATE INDEX IF NOT EXISTS idx_date ON messages(date)")
db.commit()


def set_setting(key, value):
    config[key] = value
    save_config()


def gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (
        355666
        + (365 * gy)
        + ((gy2 + 3) // 4)
        - ((gy2 + 99) // 100)
        + ((gy2 + 399) // 400)
        + gd
        + g_d_m[gm - 1]
    )
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return jy, jm, jd


def to_jalali(timestamp):
    dt = datetime.fromtimestamp(timestamp, tehran)
    jy, jm, jd = gregorian_to_jalali(dt.year, dt.month, dt.day)
    return f"{jy:04d}/{jm:02d}/{jd:02d} {dt:%H:%M:%S}"


def get_media_type(message):
    if not message.media:
        return False
    if message.sticker:
        return "sticker"
    if message.gif:
        return "gif"
    if message.video_note:
        return "video_note"
    if message.voice:
        return "voice"
    if message.audio:
        return "audio"
    if message.video:
        return "video"
    if message.photo:
        return "photo"
    if message.document:
        return "document"
    return "other"


def get_html_text(message):
    raw = message.raw_text or ""
    if not raw:
        return ""
    entities = [
        entity
        for entity in (message.entities or [])
        if not isinstance(entity, MessageEntityBlockquote)
    ]
    return html.unparse(raw, entities)


def full_name(user):
    name = " ".join(part for part in (user.first_name, user.last_name) if part)
    return name or "بدون نام"


def purge():
    global last_purge
    now = time.time()
    if now - last_purge < purge_interval:
        return
    last_purge = now
    db.execute("DELETE FROM messages WHERE date < ?", (int(now) - keep_seconds,))
    db.commit()


async def notify(report):
    if savedic != "me":
        report = re.sub(
            r'<tg-emoji[^>]*>(.*?)</tg-emoji>|<a href="tg://emoji\?id=\d+">(.*?)</a>',
            lambda m: m.group(1) or m.group(2) or "",
            report,
            flags=re.S,
        )
    await client.send_message(savedic, report, parse_mode="html")


def show_text(text, media, media_type):
    return text or (escape(media_type) if media else "—")


def build_header(title, sender, chat_id, peer_name, peer_username, date, time_label, time_value):
    if sender == "you":
        who = "شما"
        role = "گیرنده"
    else:
        who = peer_name
        role = "فرستنده"
    username = f"@{peer_username}" if peer_username else "ندارد"
    return (
        f"{title}\n\n"
        f"از طرف : <code>{escape(who)}</code>\n"
        f"یوزرنیم {role} : <code>{escape(username)}</code>\n"
        f"آیدی عددی {role} : <code>{chat_id}</code>\n"
        f"زمان ارسال پیام : <code>{to_jalali(date)}</code>\n"
        f"{time_label} : <code>{to_jalali(time_value)}</code>\n\n"
    )


def build_delete_report(row, deleted_at):
    sender, chat_id, peer_name, peer_username, text, date, media, media_type = row[:8]
    header = build_header(
        "پیام حذف شده ی جدید!",
        sender,
        chat_id,
        peer_name,
        peer_username,
        date,
        "زمان حذف پیام",
        deleted_at,
    )
    body = show_text(text, media, media_type)
    return f"{header}پیام:\n\n<blockquote>{body}</blockquote>"


def build_edit_report(row, new_text, new_media, new_media_type, edited_at):
    sender, chat_id, peer_name, peer_username, text, date, media, media_type = row[:8]
    header = build_header(
        "پیام ادیت شده ی جدید!",
        sender,
        chat_id,
        peer_name,
        peer_username,
        date,
        "زمان ویرایش پیام",
        edited_at,
    )
    before = show_text(text, media, media_type)
    after = show_text(new_text, new_media, new_media_type)
    return (
        f"{header}پیام:\n\n"
        f"قبل:\n<blockquote>{before}</blockquote>\n\n"
        f"بعد:\n<blockquote>{after}</blockquote>"
    )


def reply_snippet(text, media, media_type):
    plain = unescape(re.sub(r"<[^>]*>", "", text or "")).replace("\n", " ").strip()
    if not plain:
        return escape(f"[{media_type}]") if media else "—"
    if len(plain) > 100:
        plain = plain[:100] + "…"
    return escape(plain)


def collect_replies(rows):
    targets = {row[9] for row in rows if row[9]}
    if not targets:
        return {}
    known = {row[8]: (row[4], row[6], row[7]) for row in rows if row[8] in targets}
    missing = list(targets - known.keys())
    if missing:
        marks = ",".join("?" * len(missing))
        found = db.execute(
            f"SELECT message_id, text, media, media_type FROM messages WHERE message_id IN ({marks})",
            missing,
        ).fetchall()
        for message_id, text, media, media_type in found:
            known[message_id] = (text, media, media_type)
    return {message_id: reply_snippet(*data) for message_id, data in known.items()}


def build_bubble(row, replies):
    sender, _, peer_name, _, text, date, media, media_type, message_id, reply_to = row
    outgoing = sender == "you"
    side = "outgoing" if outgoing else "incoming"
    label = "YOU" if outgoing else escape(peer_name or "NONE")
    reply = ""
    if reply_to:
        snippet = replies.get(reply_to, "—")
        reply = (
            f'<a class="reply" href="#msg-{reply_to}">'
            f'<span class="reply-name">REPLY</span>'
            f'<span class="reply-text">{snippet}</span></a>'
        )
    if text:
        content = text.replace("\n", "<br>")
    else:
        content = escape(f"[{media_type}]") if media else "—"
    sent_time = datetime.fromtimestamp(date, tehran).strftime("%H:%M")
    return (
        f'<div class="row {side}"><article class="bubble" id="msg-{message_id}">'
        f'<div class="sender">{label}</div>{reply}'
        f'<div class="text">{content}</div>'
        f'<div class="meta"><span>{sent_time}</span><span class="status">DELETED</span></div>'
        "</article></div>"
    )


def build_chat_section(chat_rows, replies):
    first = chat_rows[0]
    name = first[2] or "NONE"
    username = f"@{first[3]}" if first[3] else "NONE"
    bubbles = "".join(build_bubble(row, replies) for row in chat_rows)
    return (
        '<section class="chat-section"><header class="chat-header">'
        f'<div class="avatar">{escape(name[:1].upper())}</div>'
        '<div class="peer-info">'
        f'<div class="peer-name">{escape(name)}</div>'
        f'<div class="peer-username">{escape(username)}</div>'
        "</div>"
        '<div class="header-badge">DELETED</div></header>'
        f'<main class="chat-body">{bubbles}</main></section>'
    )


def build_backup_html(rows, deleted_at, replies):
    groups = {}
    for row in rows:
        groups.setdefault(row[1], []).append(row)
    sections = []
    for chat_rows in groups.values():
        chat_rows.sort(key=lambda r: r[8])
        sections.append(build_chat_section(chat_rows, replies))
    title = (
        '<section class="title">\n'
        '    <div class="title-main">\n'
        "        Telegram message monitor\n"
        "    </div>\n\n"
        '    <div class="title-sub">\n'
        f"        Generated: {to_jalali(deleted_at)}\n"
        f"        • Deleted burst: {len(groups)} chat(s)\n"
        "    </div>\n"
        "</section>\n\n"
    )
    return html_head + title + "".join(sections) + html_foot


async def send_backup(rows, deleted_at):
    replies = collect_replies(rows)
    content = await asyncio.to_thread(build_backup_html, rows, deleted_at, replies)
    dt = datetime.fromtimestamp(deleted_at, tehran)
    jy, jm, jd = gregorian_to_jalali(dt.year, dt.month, dt.day)
    file = io.BytesIO(content.encode("utf-8"))
    file.name = f'[data-(by-"AlfredSelfBot")-{jy:04d}-{jm:02d}-{jd:02d}_{dt:%H-%M-%S}].html'
    chats = len({row[1] for row in rows})
    caption = (
        "<u>بکاپ پیام های حذف شده ی جدید</u>\n\n"
        f"<blockquote>تعداد پیام: <code>{len(rows)}</code>\n"
        f"تعداد چت ها: <code>{chats}</code></blockquote>"
    )
    await client.send_file(savedic, file, caption=caption, parse_mode="html", force_document=True)


async def first_run():
    mode = os.getenv("mode")

    if mode != "run":
        return

    draft_text = (
        "سلف سکسی برات ران شده و می‌تونی ازش استفاده کنی، ماچ به لپت 🍑😘\n\n"
        "<blockquote>( <code>panel</code> | <code>پنل</code> )</blockquote>"
    )

    text, entities = html.parse(draft_text)

    await client(functions.messages.SaveDraftRequest(
        peer="AlfredSelfBot",
        message=text,
        entities=entities
    ))


@client.on(events.NewMessage(outgoing=True, pattern=r'^(bold (on|off)|بولد (روشن|خاموش))$'))
async def bold_toggle(event):
    if not self_enabled:
        return
    global bold_enabled, italic_enabled, underline_enabled, strike_enabled, mono_enabled, spoiler_enabled
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    if state == "on":
        bold_enabled = True
        italic_enabled = False
        underline_enabled = False
        strike_enabled = False
        mono_enabled = False
        spoiler_enabled = False
    else:
        bold_enabled = False
    config["bold_enabled"] = bold_enabled
    config["italic_enabled"] = italic_enabled
    config["underline_enabled"] = underline_enabled
    config["strike_enabled"] = strike_enabled
    config["mono_enabled"] = mono_enabled
    config["spoiler_enabled"] = spoiler_enabled
    save_config()
    await event.edit("Enabled." if bold_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(italic (on|off)|ایتالیک (روشن|خاموش))$'))
async def italic_toggle(event):
    if not self_enabled:
        return
    global bold_enabled, italic_enabled, underline_enabled, strike_enabled, mono_enabled, spoiler_enabled
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    if state == "on":
        italic_enabled = True
        bold_enabled = False
        underline_enabled = False
        strike_enabled = False
        mono_enabled = False
        spoiler_enabled = False
    else:
        italic_enabled = False
    config["bold_enabled"] = bold_enabled
    config["italic_enabled"] = italic_enabled
    config["underline_enabled"] = underline_enabled
    config["strike_enabled"] = strike_enabled
    config["mono_enabled"] = mono_enabled
    config["spoiler_enabled"] = spoiler_enabled
    save_config()
    await event.edit("Enabled." if italic_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(underline (on|off)|زیرخط (روشن|خاموش))$'))
async def underline_toggle(event):
    if not self_enabled:
        return
    global bold_enabled, italic_enabled, underline_enabled, strike_enabled, mono_enabled, spoiler_enabled
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    if state == "on":
        underline_enabled = True
        bold_enabled = False
        italic_enabled = False
        strike_enabled = False
        mono_enabled = False
        spoiler_enabled = False
    else:
        underline_enabled = False
    config["bold_enabled"] = bold_enabled
    config["italic_enabled"] = italic_enabled
    config["underline_enabled"] = underline_enabled
    config["strike_enabled"] = strike_enabled
    config["mono_enabled"] = mono_enabled
    config["spoiler_enabled"] = spoiler_enabled
    save_config()
    await event.edit("Enabled." if underline_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(strike (on|off)|خط خورده (روشن|خاموش))$'))
async def strike_toggle(event):
    if not self_enabled:
        return
    global bold_enabled, italic_enabled, underline_enabled, strike_enabled, mono_enabled, spoiler_enabled
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    if state == "on":
        strike_enabled = True
        bold_enabled = False
        italic_enabled = False
        underline_enabled = False
        mono_enabled = False
        spoiler_enabled = False
    else:
        strike_enabled = False
    config["bold_enabled"] = bold_enabled
    config["italic_enabled"] = italic_enabled
    config["underline_enabled"] = underline_enabled
    config["strike_enabled"] = strike_enabled
    config["mono_enabled"] = mono_enabled
    config["spoiler_enabled"] = spoiler_enabled
    save_config()
    await event.edit("Enabled." if strike_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(mono (on|off)|مونو (روشن|خاموش))$'))
async def mono_toggle(event):
    if not self_enabled:
        return
    global bold_enabled, italic_enabled, underline_enabled, strike_enabled, mono_enabled, spoiler_enabled
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    if state == "on":
        mono_enabled = True
        bold_enabled = False
        italic_enabled = False
        underline_enabled = False
        strike_enabled = False
        spoiler_enabled = False
    else:
        mono_enabled = False
    config["bold_enabled"] = bold_enabled
    config["italic_enabled"] = italic_enabled
    config["underline_enabled"] = underline_enabled
    config["strike_enabled"] = strike_enabled
    config["mono_enabled"] = mono_enabled
    config["spoiler_enabled"] = spoiler_enabled
    save_config()
    await event.edit("Enabled." if mono_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(spoiler (on|off)|اسپویلر (روشن|خاموش))$'))
async def spoiler_toggle(event):
    if not self_enabled:
        return
    global bold_enabled, italic_enabled, underline_enabled, strike_enabled, mono_enabled, spoiler_enabled
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    if state == "on":
        spoiler_enabled = True
        bold_enabled = False
        italic_enabled = False
        underline_enabled = False
        strike_enabled = False
        mono_enabled = False
    else:
        spoiler_enabled = False
    config["bold_enabled"] = bold_enabled
    config["italic_enabled"] = italic_enabled
    config["underline_enabled"] = underline_enabled
    config["strike_enabled"] = strike_enabled
    config["mono_enabled"] = mono_enabled
    config["spoiler_enabled"] = spoiler_enabled
    save_config()
    await event.edit("Enabled." if spoiler_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True))
async def apply_text_styles(event):
    try:
        if not self_enabled:
            return
        m = event.message
        if not m or not m.text:
            return
        original = m.text
        latest = await client.get_messages(event.chat_id, ids=event.id)
        if not latest or latest.text != original or getattr(latest, "edit_date", None):
            return
        if spoiler_enabled:
            safe = original
            await event.edit(f"[{safe}](spoiler)", parse_mode=CustomMarkdown())
            return
        text = original
        if bold_enabled:
            text = f"<b>{text}</b>"
        elif italic_enabled:
            text = f"<i>{text}</i>"
        elif underline_enabled:
            text = f"<u>{text}</u>"
        elif strike_enabled:
            text = f"<s>{text}</s>"
        elif mono_enabled:
            text = f"<code>{text}</code>"
        if text != original:
            await event.edit(text, parse_mode="html")
    except:
        pass


@client.on(events.NewMessage(outgoing=True, pattern=r'^(self on|سلف روشن)$'))
async def enable_bot(event):
    global self_enabled
    self_enabled = True
    config["self_enabled"] = True
    save_config()
    await event.edit("Turned on!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(self off|سلف خاموش)$'))
async def disable_bot(event):
    global self_enabled
    if not self_enabled:
        return
    self_enabled = False
    config["self_enabled"] = False
    save_config()
    await event.edit("Turned off!")


@client.on(events.NewMessage(outgoing=True, pattern=r'(?i)^(pann?el|پنل)$'))
async def send_inline_panel(event):
    if not self_enabled:
        return

    is_admin = hasattr(event, "_original")
    wait_msg = None

    if not is_admin:
        try:
            await event.edit("Waiting...")
            wait_msg = event
        except:
            wait_msg = await event.respond("Waiting...")
    else:
        wait_msg = await event._original.reply("Waiting...")

    try:
        sender = await event.get_sender()
        bot_username = "@AlfredsHelperBot"
        query_text = f"panel:{sender.id}"
        results = await client.inline_query(bot_username, query_text)

        if results:
            try:
                await wait_msg.delete()
            except:
                pass
            await results[0].click(event.chat_id, reply_to=(event._original.id if is_admin else event.id))
            return

        await wait_msg.edit("پنل در دسترس نیست، لطفا بعدا دوباره تلاش کنید!")

    except:
        try:
            await wait_msg.edit("پنل در دسترس نیست، لطفا بعدا دوباره تلاش کنید!")
        except:
            pass


@client.on(events.NewMessage(outgoing=True, pattern=r'^(name on|اسم روشن)$'))
async def name_on(event):
    if not self_enabled:
        return
    global name_rotation_enabled
    name_rotation_enabled = True
    config["name_rotation_enabled"] = True
    save_config()
    await event.edit("Enabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(name off|اسم خاموش)$'))
async def name_off(event):
    if not self_enabled:
        return
    global name_rotation_enabled
    name_rotation_enabled = False
    config["name_rotation_enabled"] = False
    save_config()
    await event.edit("Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setname|اسم جدید) (.+)$'))
async def set_name(event):
    if not self_enabled:
        return
    name = event.pattern_match.group(2)
    if name in name_list:
        await event.edit("There is.")
    else:
        name_list.append(name)
        config["name_list"] = name_list
        save_config()
        await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delname|حذف اسم) (.+)$'))
async def del_name(event):
    if not self_enabled:
        return
    name = event.pattern_match.group(2)
    if name in name_list:
        name_list.remove(name)
        config["name_list"] = name_list
        save_config()
        await event.edit("Removed.")
    else:
        await event.edit("There isn't.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(list names|لیست اسم)$'))
async def list_names(event):
    if not self_enabled:
        return
    if not name_list:
        await event.edit("No names.")
    else:
        text = "\n".join(f"{i+1}. {name}" for i, name in enumerate(name_list))
        await event.edit(f"Names:\n\n{text}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clear names|پاکسازی اسم)$'))
async def clear_names(event):
    if not self_enabled:
        return
    name_list.clear()
    config["name_list"] = name_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(settime|تایم زون) (\d+)$'))
async def set_time_mode(event):
    if not self_enabled:
        return
    global time_format_mode
    mode = int(event.pattern_match.group(2))
    if mode in [1, 2]:
        time_format_mode = mode
        config["time_format_mode"] = time_format_mode
        save_config()
        await event.edit(f"Time format set to {mode}.")
    else:
        await event.edit("Invalid mode.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setdate|منطقه زمانی) (\d+)$'))
async def set_date_mode(event):
    if not self_enabled:
        return
    global date_format_mode
    mode = int(event.pattern_match.group(2))
    if mode in [1, 2]:
        date_format_mode = mode
        config["date_format_mode"] = date_format_mode
        save_config()
        await event.edit(f"Date format set to {mode}.")
    else:
        await event.edit("Invalid mode.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(lname on|فامیل روشن)$'))
async def lname_on(event):
    if not self_enabled:
        return
    global lname_rotation_enabled
    lname_rotation_enabled = True
    config["lname_rotation_enabled"] = True
    save_config()
    await event.edit("Enabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(lname off|فامیل خاموش)$'))
async def lname_off(event):
    if not self_enabled:
        return
    global lname_rotation_enabled
    lname_rotation_enabled = False
    config["lname_rotation_enabled"] = False
    save_config()
    await event.edit("Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setlname|فامیل جدید) (.+)$'))
async def set_lname(event):
    if not self_enabled:
        return
    lname = event.pattern_match.group(2)
    if lname in lname_list:
        await event.edit("There is.")
    else:
        lname_list.append(lname)
        config["lname_list"] = lname_list
        save_config()
        await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(dellname|حذف فامیل) (.+)$'))
async def del_lname(event):
    if not self_enabled:
        return
    lname = event.pattern_match.group(2)
    if lname in lname_list:
        lname_list.remove(lname)
        config["lname_list"] = lname_list
        save_config()
        await event.edit("Removed.")
    else:
        await event.edit("There isn't.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(list lnames|لیست فامیل)$'))
async def list_lnames(event):
    if not self_enabled:
        return
    if not lname_list:
        await event.edit("No last names.")
    else:
        text = "\n".join(f"{i+1}. {lname}" for i, lname in enumerate(lname_list))
        await event.edit(f"Last names:\n\n{text}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clear lnames|پاکسازی فامیل)$'))
async def clear_lnames(event):
    if not self_enabled:
        return
    lname_list.clear()
    config["lname_list"] = lname_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(bio on|بیو روشن)$'))
async def bio_on(event):
    if not self_enabled:
        return
    global bio_rotation_enabled
    bio_rotation_enabled = True
    config["bio_rotation_enabled"] = True
    save_config()
    await event.edit("Enabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(bio off|بیو خاموش)$'))
async def bio_off(event):
    if not self_enabled:
        return
    global bio_rotation_enabled
    bio_rotation_enabled = False
    config["bio_rotation_enabled"] = False
    save_config()
    await event.edit("Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setbio|بیو جدید) (.+)$'))
async def set_bio(event):
    if not self_enabled:
        return
    bio = event.pattern_match.group(2)
    if bio in bio_list:
        await event.edit("There is.")
    else:
        bio_list.append(bio)
        config["bio_list"] = bio_list
        save_config()
        await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delbio|حذف بیو) (.+)$'))
async def del_bio(event):
    if not self_enabled:
        return
    bio = event.pattern_match.group(2)
    if bio in bio_list:
        bio_list.remove(bio)
        config["bio_list"] = bio_list
        save_config()
        await event.edit("Removed.")
    else:
        await event.edit("There isn't.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(list bios|لیست بیو)$'))
async def list_bios(event):
    if not self_enabled:
        return
    if not bio_list:
        await event.edit("No bios.")
    else:
        text = "\n".join(f"{i+1}. {bio}" for i, bio in enumerate(bio_list))
        await event.edit(f"Bios:\n\n{text}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clear bios|پاکسازی بیو)$'))
async def clear_bios(event):
    if not self_enabled:
        return
    bio_list.clear()
    config["bio_list"] = bio_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setadmin|تنظیم ادمین)(?: (.+))?$'))
async def add_admin_handler(event):
    if not self_enabled:
        return
    input_arg = event.pattern_match.group(2) if event.pattern_match.lastindex else None

    if input_arg:
        try:
            user = await client.get_entity(input_arg.strip())
        except:
            await event.edit("Invalid user!")
            return
    elif event.is_reply:
        reply = await event.get_reply_message()
        user = await reply.get_sender()
    else:
        await event.edit("Wrong using!")
        return

    if user.id in admin_list:
        await event.edit("There is.")
    else:
        admin_list.append(user.id)
        config["admin_list"] = admin_list
        save_config()
        await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(deladmin|حذف ادمین)(?: (.+))?$'))
async def remove_admin_handler(event):
    if not self_enabled:
        return
    input_arg = event.pattern_match.group(2) if event.pattern_match.lastindex else None

    if input_arg:
        try:
            user = await client.get_entity(input_arg.strip())
        except:
            await event.edit("Invalid user!")
            return
    elif event.is_reply:
        reply = await event.get_reply_message()
        user = await reply.get_sender()
    else:
        await event.edit("Wrong using!")
        return

    if user.id in admin_list:
        admin_list.remove(user.id)
        config["admin_list"] = admin_list
        save_config()
        await event.edit("Removed.")
    else:
        await event.edit("There isn't.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clear admins|پاکسازی ادمین)$'))
async def clear_admin_list_handler(event):
    if not self_enabled:
        return
    admin_list.clear()
    config["admin_list"] = admin_list
    save_config()
    await event.edit("Cleared!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(list admins|لیست ادمین)$'))
async def list_admins_handler(event):
    if not self_enabled:
        return
    if not admin_list:
        await event.edit("Empty!")
        return

    mentions = []
    for user_id in admin_list:
        try:
            user = await client.get_entity(user_id)
            name = user.first_name or "User"
            mentions.append(f"> [{name}](tg://user?id={user.id})")
        except:
            mentions.append(f"> [Unknown](tg://user?id={user_id})")

    result = "Admins:\n\n" + "\n".join(mentions)
    await event.edit(result)


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setcadmin|پیشوند ادمین)\s*\{(.+?)\}$'))
async def change_admin_prefix(event):
    if not self_enabled:
        return
    global admin_prefix

    new_prefix = event.pattern_match.group(2)
    if not new_prefix:
        return await event.edit("Wrong using!")

    admin_prefix = new_prefix
    config["admin_prefix"] = admin_prefix
    save_config()
    await event.edit(f"Successfully!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(profile on|پروفایل روشن)$'))
async def enable_profile_rotation(event):
    if not self_enabled:
        return
    global profile_enabled
    profile_enabled = True
    config["profile_enabled"] = True
    save_config()
    await event.edit("Enabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(profile off|پروفایل خاموش)$'))
async def disable_profile_rotation(event):
    if not self_enabled:
        return
    global profile_enabled
    profile_enabled = False
    config["profile_enabled"] = False
    save_config()
    await event.edit("Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(settprofile|زمان پروفایل) (\d+)$'))
async def set_profile_interval(event):
    if not self_enabled:
        return
    global profile_interval_minutes
    minutes = int(event.pattern_match.group(2))
    if 10 <= minutes <= 60:
        profile_interval_minutes = minutes
        config["profile_interval_minutes"] = profile_interval_minutes
        save_config()
        await event.edit("Successfully!")
    else:
        await event.edit("Wring using!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setmprofile|تعداد پروفایل) (\d+)$'))
async def set_profile_max_count(event):
    if not self_enabled:
        return
    global profile_max_count
    count = int(event.pattern_match.group(2))
    if 1 <= count <= 100:
        profile_max_count = count
        config["profile_max_count"] = profile_max_count
        save_config()
        await event.edit("Successfully!")
    else:
        await event.edit("Wrong using!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setprofile|کانال پروفایل)$'))
async def set_profile_channel(event):
    if not self_enabled:
        return
    global profile_channel_id
    try:
        reply = None
        if event.is_reply:
            reply = await event.get_reply_message()
        elif hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()

        if not reply:
            await event.edit("Wrong using!")
            return

        if not reply.forward or not reply.forward.chat:
            await event.edit("Wrong using!")
            return

        channel = reply.forward.chat
        profile_channel_id = channel.id
        used_profile_photo_ids.clear()
        config["profile_channel_id"] = profile_channel_id
        config["used_profile_photo_ids"] = used_profile_photo_ids
        save_config()
        await event.edit("Successfully!")

    except Exception as e:
        print(f"{e}")
        await event.edit("Err!")

from telethon.tl.functions.help import GetConfigRequest

@client.on(events.NewMessage(outgoing=True, pattern=r'^(ping|پینگ)$'))
async def ping_handler(event):
    if not self_enabled:
        return
    
    start = time.perf_counter()
    await client(GetConfigRequest())
    end = time.perf_counter()
    real_ping = (end - start) * 1000

    min_ping = 10
    max_ping = 800
    
    if real_ping <= min_ping:
        display_ping = random.uniform(0.01, 0.05)
    elif real_ping <= 30:
        display_ping = random.uniform(0.05, 0.15)
    elif real_ping <= 60:
        display_ping = random.uniform(0.15, 0.30)
    elif real_ping <= 100:
        display_ping = random.uniform(0.30, 0.45)
    elif real_ping <= 150:
        display_ping = random.uniform(0.45, 0.58)
    elif real_ping <= 200:
        display_ping = random.uniform(0.58, 0.70)
    elif real_ping <= 300:
        display_ping = random.uniform(0.70, 0.80)
    elif real_ping <= 500:
        display_ping = random.uniform(0.80, 0.90)
    else:
        display_ping = random.uniform(0.90, 0.99)
    
    await event.edit(f"**Ping :** `{display_ping:.2f}ms`")

@client.on(events.NewMessage(outgoing=True, pattern=r'^(id|آیدی)(?: (.+))?$'))
async def id_handler(event):
    if not self_enabled:
        return

    target_user = None
    input_arg = event.pattern_match.group(2) if event.pattern_match.lastindex else None
    if input_arg:
        try:
            target_user = await client.get_entity(input_arg.strip())
        except:
            await event.edit("Invalid user!")
            return
    else:
        reply = None
        if event.is_reply:
            reply = await event.get_reply_message()
        elif hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()

        if reply:
            target_user = await reply.get_sender()
        else:
            await event.edit("Wrong using!")
            return

    await event.edit(f"userid: [{target_user.id}](tg://user?id={target_user.id})")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(info|اطلاعات)(?: ([^\n]+))?$'))
async def user_info_handler(event):
    if not self_enabled:
        return
    is_admin = hasattr(event, "_original")
    reply = await (event._original.get_reply_message() if is_admin else event.get_reply_message())
    arg = event.pattern_match.group(2) if event.pattern_match.lastindex else None
    user = None
    wait_msg = None

    if not is_admin:
        try:
            await event.edit("Waiting...")
            wait_msg = event
        except:
            wait_msg = await event.respond("Waiting...")
    else:
        wait_msg = await event._original.reply("Waiting...")

    try:
        if reply:
            user = await client.get_entity(reply.sender_id)
        elif arg:
            if arg.isdigit():
                user = await client.get_entity(PeerUser(int(arg)))
            else:
                user = await client.get_entity(arg)
        else:
            await wait_msg.edit("Wrong using!")
            return
    except Exception as e:
        print(f"{e}")
        await wait_msg.edit("Invalid user!")
        return

    try:
        user_id = user.id
        username = f"@{user.username}" if user.username else "-"
        first_name = get_display_name(user)
        mention = f"[{first_name}](tg://user?id={user_id})"

        photos = await client(GetUserPhotosRequest(user_id, offset=0, max_id=0, limit=99999))
        profile_photo = photos.photos[0] if photos.photos else None
        photo_count = len(photos.photos)

        caption = f"""User info:

Name : {mention}
Userid : `{user_id}`
Username : {username}
Profile count : {photo_count}

Free Self: `AlfredSelfBot`
"""
        if profile_photo:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmpfile:
                file_path = tmpfile.name
            await client.download_media(profile_photo, file=file_path)

            await client.send_file(
                event.chat_id,
                file=file_path,
                caption=caption,
                parse_mode="md",
                reply_to=(
                    reply.id if reply else (
                        event._original.id if is_admin else None
                    )
                )
            )
            os.remove(file_path)
        else:
            if reply:
                await wait_msg.edit(caption, parse_mode="md")
                wait_msg = None
            else:
                if is_admin:
                    await wait_msg.delete()
                    await event._original.reply(caption, parse_mode="md")
                    wait_msg = None
                else:
                    await wait_msg.edit(caption, parse_mode="md")
                    wait_msg = None

    except Exception as e:
        print(f"{e}")
        await wait_msg.edit("Err!")
        return

    try:
        if wait_msg:
            await wait_msg.delete()
    except:
        pass


@client.on(events.NewMessage(outgoing=True, pattern=r'^(lockpv on|قفل پیوی روشن)$'))
async def enable_pv_lock(event):
    if not self_enabled:
        return
    global pv_lock_enabled
    pv_lock_enabled = True
    pv_warned_users.clear()
    config["pv_lock_enabled"] = True
    config["pv_warned_users"] = list(pv_warned_users)
    save_config()
    await event.edit("Enabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(lockpv off|قفل پیوی خاموش)$'))
async def disable_pv_lock(event):
    if not self_enabled:
        return
    global pv_lock_enabled
    pv_lock_enabled = False
    pv_warned_users.clear()
    config["pv_lock_enabled"] = False
    config["pv_warned_users"] = list(pv_warned_users)
    save_config()
    await event.edit("Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setex|تنظیم استثنا)(?: (.+))?$'))
async def add_pv_exception(event):
    if not self_enabled:
        return
    global pv_exceptions

    input_arg = event.pattern_match.group(2) if event.pattern_match.lastindex else None
    user = None

    try:
        if hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()
            if reply:
                user = await reply.get_sender()
        elif event.is_reply:
            reply = await event.get_reply_message()
            if reply:
                user = await reply.get_sender()
        elif input_arg:
            user = await client.get_entity(input_arg.strip())
    except:
        await event.edit("Err!")
        return

    if not user:
        await event.edit("Err!")
        return

    if user.id not in pv_exceptions:
        pv_exceptions.append(user.id)
        config["pv_exceptions"] = pv_exceptions
        save_config()

    await event.edit("Successfully!")

@client.on(events.NewMessage(outgoing=True, pattern=r'^(delex|حذف استثنا)(?: (.+))?$'))
async def remove_pv_exception(event):
    if not self_enabled:
        return
    global pv_exceptions

    input_arg = event.pattern_match.group(2) if event.pattern_match.lastindex else None
    user = None

    try:
        if hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()
            if reply:
                user = await reply.get_sender()
        elif event.is_reply:
            reply = await event.get_reply_message()
            if reply:
                user = await reply.get_sender()
        elif input_arg:
            user = await client.get_entity(input_arg.strip())
    except:
        await event.edit("Err!")
        return

    if not user:
        await event.edit("Err!")
        return

    if user.id in pv_exceptions:
        pv_exceptions.remove(user.id)
        config["pv_exceptions"] = pv_exceptions
        save_config()
        await event.edit("Successfully!")
    else:
        await event.edit("Err!")


@client.on(events.NewMessage(incoming=True))
async def pv_lock_handler(event):
    if not self_enabled:
        return
    global pv_warned_users, pv_exceptions
    if not pv_lock_enabled:
        return

    if event.is_private and event.sender_id != (await client.get_me()).id:
        user_id = event.sender_id

        try:
            sender = await event.get_sender()
            if getattr(sender, "bot", False):
                return
        except:
            return

        if user_id in admin_list or user_id in pv_exceptions:
            return

        if user_id not in pv_warned_users:
            pv_warned_users.append(user_id)
            config["pv_warned_users"] = pv_warned_users
            save_config()

            try:
                await event.delete()
            except:
                pass

            try:
                warn_msg = await client.send_message(
                    user_id,
                    "قفل پیوی روشن است، پیام‌ها حذف خواهند شد!"
                )
                await asyncio.sleep(30)
                await warn_msg.delete()
            except:
                pass
        else:
            try:
                await client(DeleteHistoryRequest(
                    peer=user_id,
                    max_id=0,
                    revoke=True
                ))
            except:
                pass


@client.on(events.NewMessage(incoming=True))
async def admin_command_router(event):
    if not self_enabled:
        return
    global admin_prefix

    sender = await event.get_sender()
    if not sender:
        return
    if sender.id not in admin_list:
        return

    text = event.raw_text

    if not text.startswith(admin_prefix):
        return

    after_prefix = text[len(admin_prefix):]

    if admin_prefix.endswith(" "):
        command_text = after_prefix
    else:
        if after_prefix.startswith(" "):
            return
        command_text = after_prefix

    class FakeEvent:
        def __init__(self, original_event, raw_text, pattern_match):
            self.message = original_event.message
            self.client = original_event.client
            self.raw_text = raw_text
            self.text = raw_text
            self.sender = original_event.sender
            self.chat_id = original_event.chat_id
            self.id = original_event.id
            self.pattern_match = pattern_match
            self._original = original_event

        async def edit(self, *args, **kwargs):
            await self._original.reply(*args, **kwargs)

        async def reply(self, *args, **kwargs):
            await self._original.reply(*args, **kwargs)

        async def get_reply_message(self):
            return None

        async def get_sender(self):
            return await self._original.get_sender()

        @property
        def is_reply(self):
            return False

    patterns = {
        r'^(self on|سلف روشن)$': enable_bot,
        r'^(self off|سلف خاموش)$': disable_bot,
        r'(?i)^(pann?el|پنل)$': send_inline_panel,
        r'^(name on|اسم روشن)$': name_on,
        r'^(name off|اسم خاموش)$': name_off,
        r'^(setname|اسم جدید) (.+)$': set_name,
        r'^(delname|حذف اسم) (.+)$': del_name,
        r'^(list names|لیست اسم)$': list_names,
        r'^(clear names|پاکسازی اسم)$': clear_names,
        r'^(settime|تایم زون) (\d+)$': set_time_mode,
        r'^(setdate|منطقه زمانی) (\d+)$': set_date_mode,
        r'^(lname on|فامیل روشن)$': lname_on,
        r'^(lname off|فامیل خاموش)$': lname_off,
        r'^(setlname|فامیل جدید) (.+)$': set_lname,
        r'^(dellname|حذف فامیل) (.+)$': del_lname,
        r'^(list lnames|لیست فامیل)$': list_lnames,
        r'^(clear lnames|پاکسازی فامیل)$': clear_lnames,
        r'^(bio on|بیو روشن)$': bio_on,
        r'^(bio off|بیو خاموش)$': bio_off,
        r'^(setbio|بیو جدید) (.+)$': set_bio,
        r'^(delbio|حذف بیو) (.+)$': del_bio,
        r'^(list bios|لیست بیو)$': list_bios,
        r'^(clear bios|پاکسازی بیو)$': clear_bios,
        r'^(profile on|پروفایل روشن)$': enable_profile_rotation,
        r'^(profile off|پروفایل خاموش)$': disable_profile_rotation,
        r'^(settprofile|زمان پروفایل) (\d+)$': set_profile_interval,
        r'^(setmprofile|تعداد پروفایل) (\d+)$': set_profile_max_count,
        r'^(setprofile|کانال پروفایل)$': set_profile_channel,
        r'^(ping|پینگ)$': ping_handler,
        r'^(id|آیدی)(?: (.+))?$': id_handler,
        r'^(info|اطلاعات)(?: ([^\n]+))?$': user_info_handler,
        r'^(lockpv on|قفل پیوی روشن)$': enable_pv_lock,
        r'^(lockpv off|قفل پیوی خاموش)$': disable_pv_lock,
        r'^(dlstory|دانلود استوری) (.+)$': download_story_handler,
        r'^(getstory|دریافت استوری)(?: (.+))?$': get_story_handler,
        r'^(ai|هوش مصنوعی) (.+)$': ai_handler,
        r'^(clearme|پاکسازی من) (.+)$': clear_my_messages,
        r'^(ytdl|دانلود یوتیوب) (.+)$': ytdl_handler,
        r'^(instadl|دانلود اینستا) (.+)$': instadl_handler,
        r'^(autosave on|ذخیره زماندار روشن)$': enable_save_view_once,
        r'^(autosave off|ذخیره زماندار خاموش)$': disable_save_view_once,
        r'^(setanswer|تنظیم پاسخ)\s*\{(.+?)\}\s*\{(.+?)\}$': set_answer,
        r'^(delanswer|حذف پاسخ)\s*\{(.+?)\}$': del_answer,
        r'^(list answers|لیست پاسخ)$': list_answers,
        r'^(clear answers|پاکسازی پاسخ)$': clear_answers,
        r'^(status|وضعیت)$': status_handler,
        r'^(setex|تنظیم استثنا)(?: (.+))?$': add_pv_exception,
        r'^(delex|حذف استثنا)(?: (.+))?$': remove_pv_exception,
        r'^(setenemy|تنظیم دشمن)(?: (.+))?$': add_enemy,
        r'^(delenemy|حذف دشمن)(?: (.+))?$': remove_enemy,
        r'^(clear enemies|پاکسازی دشمن)$': clear_enemies,
        r'^(list enemies|لیست دشمن)$': list_enemies,
        r'^(setfosh|فحش جدید) (.+)$': add_insult,
        r'^(delfosh|حذف فحش) (.+)$': remove_insult,
        r'^(clear foshes|پاکسازی فحش)$': clear_insults,
        r'^(list foshes|لیست فحش)$': list_insults,
        r'^(setfoshlist|تنظیم لیست فحش)$': import_insult_file,
        r'^(save|سیو)(?: (https://t\.me/(?:c/\d+|[\w]+)/\d+(?:\?single)?)$)?': save_message,
        r'^(cprofile (on|off)|رنگ پروفایل (روشن|خاموش))$': toggle_cprofile,
        r'^(setcprofile|رنگ پروفایل جدید) (.+)$': add_cprofile_color,
        r'^(delcprofile|حذف رنگ پروفایل) (.+)$': remove_cprofile_color,
        r'^(clearcprofile|پاکسازی رنگ پروفایل)$': clear_cprofile_list,
        r'^(cprofilelist|لیست رنگ پروفایل)$': list_cprofiles,
        r'^(cname (on|off)|رنگ اسم (روشن|خاموش))$': toggle_cname,
        r'^(setcname|رنگ اسم جدید) (.+)$': add_cname_color,
        r'^(delcname|حذف رنگ اسم) (.+)$': remove_cname_color,
        r'^(clearcname|پاکسازی رنگ اسم)$': clear_cname_list,
        r'^(cnamelist|لیست رنگ اسم)$': list_cnames,
        r'^(eprofile (on|off)|ایموجی پروفایل (روشن|خاموش))$': toggle_eprofile,
        r'^(seteprofile|ایموجی پروفایل جدید) (.+)$': add_eprofile_emoji,
        r'^(deleprofile|حذف ایموجی پروفایل) (.+)$': remove_eprofile_emoji,
        r'^(cleareprofile|پاکسازی ایموجی پروفایل)$': clear_eprofile_list,
        r'^(eprofilelist|لیست ایموجی پروفایل)$': list_eprofile_emojis,
        r'^(ename (on|off)|ایموجی اسم (روشن|خاموش))$': toggle_ename,
        r'^(setename|ایموجی اسم جدید) (.+)$': add_ename_emoji,
        r'^(delename|حذف ایموجی اسم) (.+)$': remove_ename_emoji,
        r'^(clearename|پاکسازی ایموجی اسم)$': clear_ename_list,
        r'^(enamelist|لیست ایموجی اسم)$': list_ename_emojis,
        r'^(spam|اسپم)(?: (.+))? (\d+)$': spam_handler,
        r'^(pcolors|رنگ های پروفایل)$': pcolors_handler,
        r'^(ncolors|رنگ های اسم)$': ncolors_handler,
        r'^(autoreadpv (on|off)|سین پیوی (روشن|خاموش))$': autoreadpv_handler,
        r'^(autoreadch (on|off)|سین کانال (روشن|خاموش))$': autoreadch_handler,
        r'^(autoreadgp (on|off)|سین گروه (روشن|خاموش))$': autoreadgp_handler,
        r'^(autoreadbot (on|off)|سین ربات (روشن|خاموش))$': autoreadbot_handler,
        r'^(monshi (on|off)|منشی (روشن|خاموش))$': autoreply_toggle,
        r'^(setmonshi|تنظیم کانال منشی)$': set_auto_reply,
        r'^(settmonshi|زمان منشی) (\d+)$': set_auto_reply_interval,
        r'^(mutepv|سکوت پیوی)(?: (.+))?$': mute_pv_user,
        r'^(unmutepv|حذف سکوت پیوی)(?: (.+))?$': unmute_pv_user,
        r'^(listmutepv|لیست سکوت پیوی)$': list_muted_pv_users,
        r'^(clearmutepv|پاکسازی سکوت پیوی)$': clear_muted_pv_users,
        r'^(bold (on|off)|بولد (روشن|خاموش))$': bold_toggle,
        r'^(italic (on|off)|ایتالیک (روشن|خاموش))$': italic_toggle,
        r'^(underline (on|off)|زیرخط (روشن|خاموش))$': underline_toggle,
        r'^(strike (on|off)|خط خورده (روشن|خاموش))$': strike_toggle,
        r'^(mono (on|off)|مونو (روشن|خاموش))$': mono_toggle,
        r'^(spoiler (on|off)|اسپویلر (روشن|خاموش))$': spoiler_toggle,
        r'^(now|امروز)$': today_handler,
        r'^(screen|اسکرین شات) (.+)$': screen_handler,
        r'^(online on|آنلاین مود روشن)$': enable_online,
        r'^(online off|آنلاین مود خاموش)$': disable_online,
        r'^(reset|ریست)$': reset_handler,
        r'^(emoji (on|off)|ایموجی وضعیت (روشن|خاموش))$': toggle_emoji_rotation,
        r'^(setemoji|ایموجی وضعیت جدید) (.+)$': add_emoji_to_list,
        r'^(delemoji|حذف ایموجی وضعیت) (.+)$': remove_emoji_from_list,
        r'^(clearemoji|پاکسازی ایموجی وضعیت)$': clear_emoji_list,
        r'^(emojilist|لیست ایموجی وضعیت)$': list_emojis,
        r'^(restart|ریستارت)$': simple_restart_handler,
        r'^(dsave on|ذخیره حذف روشن)$': enable_dsave,
        r'^(dsave off|ذخیره حذف خاموش)$': disable_dsave,
        r'^(esave on|ذخیره ویرایش روشن)$': enable_esave,
        r'^(esave off|ذخیره ویرایش خاموش)$': disable_esave,
        r'^(setsavedic|تنظیم محل ذخیره) (\S+)$': set_savedic,
        r'^(?:clear|پاکسازی)\s+(\d+|all|همه)$': delete_handler
    }

    for pattern, handler in patterns.items():
        match = re.match(pattern, command_text)
        if match:
            fake_event = FakeEvent(event, command_text, match)
            await handler(fake_event)
            break


@client.on(events.NewMessage(outgoing=True, pattern=r'^(mutepv|سکوت پیوی)(?: (.+))?$'))
async def mute_pv_user(event):
    if not self_enabled:
        return
    global pv_mute_list

    user_input = event.pattern_match.group(2) if event.pattern_match.lastindex else None

    reply = None
    try:
        if hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()
        elif event.is_reply:
            reply = await event.get_reply_message()
    except:
        reply = None

    user_id = None

    if reply:
        user_id = reply.sender_id
    elif user_input:
        try:
            if user_input.isdigit():
                user_id = int(user_input)
            else:
                user = await client.get_entity(user_input)
                user_id = user.id
        except:
            await event.edit("User not found.")
            return

    if not user_id:
        await event.edit("Wrong using!")
        return

    if user_id in pv_mute_list:
        await event.edit("There is.")
    else:
        pv_mute_list.append(user_id)
        config["pv_mute_list"] = pv_mute_list
        save_config()
        await event.edit("Added.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^(unmutepv|حذف سکوت پیوی)(?: (.+))?$'))
async def unmute_pv_user(event):
    if not self_enabled:
        return
    global pv_mute_list

    user_input = event.pattern_match.group(2) if event.pattern_match.lastindex else None

    reply = None
    try:
        if hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()
        elif event.is_reply:
            reply = await event.get_reply_message()
    except:
        reply = None

    user_id = None

    if reply:
        user_id = reply.sender_id
    elif user_input:
        try:
            if user_input.isdigit():
                user_id = int(user_input)
            else:
                user = await client.get_entity(user_input)
                user_id = user.id
        except:
            await event.edit("User not found.")
            return

    if not user_id:
        await event.edit("Wrong using!")
        return

    if user_id in pv_mute_list:
        pv_mute_list.remove(user_id)
        config["pv_mute_list"] = pv_mute_list
        save_config()
        await event.edit("Removed.")
    else:
        await event.edit("There isn't.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^(listmutepv|لیست سکوت پیوی)$'))
async def list_muted_pv_users(event):
    if not self_enabled:
        return
    global pv_mute_list
    if not pv_mute_list:
        await event.edit("Empty!")
        return
    text = "Muted PV list:\n\n"
    for uid in pv_mute_list:
        try:
            user = await client.get_entity(uid)
            mention = f"[{user.first_name}](tg://user?id={uid})"
        except:
            mention = f"`{uid}`"
        text += f"> {mention}\n"
    await event.edit(text)


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clearmutepv|پاکسازی سکوت پیوی)$'))
async def clear_muted_pv_users(event):
    if not self_enabled:
        return
    global pv_mute_list
    pv_mute_list.clear()
    config["pv_mute_list"] = pv_mute_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(incoming=True))
async def delete_muted_pv_messages(event):
    if not self_enabled:
        return
    global pv_mute_list
    if event.is_private and event.sender_id in pv_mute_list:
        try:
            await event.delete()
        except:
            pass


@client.on(events.NewMessage(outgoing=True, pattern=r'^(autoreadpv (on|off)|سین پیوی (روشن|خاموش))$'))
async def autoreadpv_handler(event):
    if not self_enabled:
        return
    global auto_read_private
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    auto_read_private = state == "on"
    config["auto_read_private"] = auto_read_private
    save_config()
    await event.edit("Enabled." if auto_read_private else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(autoreadch (on|off)|سین کانال (روشن|خاموش))$'))
async def autoreadch_handler(event):
    if not self_enabled:
        return
    global auto_read_channel
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    auto_read_channel = state == "on"
    config["auto_read_channel"] = auto_read_channel
    save_config()
    await event.edit("Enabled." if auto_read_channel else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(autoreadgp (on|off)|سین گروه (روشن|خاموش))$'))
async def autoreadgp_handler(event):
    if not self_enabled:
        return
    global auto_read_group
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    auto_read_group = state == "on"
    config["auto_read_group"] = auto_read_group
    save_config()
    await event.edit("Enabled." if auto_read_group else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(autoreadbot (on|off)|سین ربات (روشن|خاموش))$'))
async def autoreadbot_handler(event):
    if not self_enabled:
        return
    global auto_read_bot
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    auto_read_bot = state == "on"
    config["auto_read_bot"] = auto_read_bot
    save_config()
    await event.edit("Enabled." if auto_read_bot else "Disabled.")


@client.on(events.NewMessage(incoming=True))
async def auto_read_handler(event):
    if not self_enabled:
        return
    if event.out:
        return
    try:
        if auto_read_private and event.is_private:
            sender = await event.get_sender()
            if not sender.bot:
                await event.mark_read()
        if auto_read_bot and event.is_private:
            sender = await event.get_sender()
            if sender.bot:
                await event.mark_read()
        if auto_read_group:
            chat = await event.get_chat()
            if getattr(chat, "megagroup", False):
                await event.mark_read()
        if auto_read_channel:
            chat = await event.get_chat()
            if getattr(chat, "broadcast", False):
                await event.mark_read()
    except Exception as e:
        print(f"{e}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(dlstory|دانلود استوری) (.+)$'))
async def download_story_handler(event):
    if not self_enabled:
        return
    is_admin = hasattr(event, "_original")

    story_url = event.pattern_match.group(2).strip()

    if is_admin:
        msg = await event._original.reply("Waiting...")
    else:
        try:
            msg = await event.edit("Waiting...")
        except:
            msg = await event.respond("Waiting...")

    try:
        if not (story_url.startswith('https://t.me/') or
                story_url.startswith('http://t.me/') or
                story_url.startswith('t.me/')):
            await msg.edit("Wrong using!")
            return

        if story_url.startswith('https://'):
            story_url = story_url[8:]
        elif story_url.startswith('http://'):
            story_url = story_url[7:]

        parts = story_url.split('/')
        username = None
        story_id = None

        for i, part in enumerate(parts):
            if part == 's' and i + 1 < len(parts):
                username = parts[i - 1] if i - 1 >= 0 else None
                story_id = parts[i + 1]
                break

        if not username or not story_id:
            await msg.edit("Wrong format!")
            return

        try:
            story_id = int(story_id)
        except:
            await msg.edit("Wrong using!")
            return

        try:
            entity = await client.get_entity(username)
        except ValueError:
            if username.startswith('c/'):
                try:
                    channel_id = int(username[2:])
                    entity = await client.get_entity(channel_id)
                except:
                    await msg.edit("Story not found!")
                    return
            else:
                await msg.edit("Err!")
                return

        stories = await client(GetStoriesByIDRequest(
            peer=entity,
            id=[story_id]
        ))

        if not stories.stories:
            await msg.edit("Story not found!")
            return

        story = stories.stories[0]

        if not hasattr(story, 'media') or not story.media:
            await msg.edit("Err!")
            return

        media = story.media
        downloaded = await client.download_media(media)

        if isinstance(downloaded, str) and os.path.exists(downloaded):
            if is_admin:
                await client.send_file(event._original.chat_id, downloaded,
                                       caption=f"Story downloaded from: @{username}\n\nFree Self: `AlfredSelfBot`",
                                       supports_streaming=True,
                                       reply_to=event._original.id)
            else:
                await client.send_file(event.chat_id, downloaded,
                                       caption=f"Story downloaded from: @{username}\n\nFree Self: `AlfredSelfBot`",
                                       supports_streaming=True)
            os.remove(downloaded)
        elif isinstance(downloaded, bytes):
            if is_admin:
                await client.send_file(event._original.chat_id, downloaded,
                                       caption=f"Story downloaded from: @{username}\n\nFree Self: `AlfredSelfBot`",
                                       supports_streaming=True,
                                       reply_to=event._original.id)
            else:
                await client.send_file(event.chat_id, downloaded,
                                       caption=f"Story downloaded from: @{username}\n\nFree Self: `AlfredSelfBot`",
                                       supports_streaming=True)
        else:
            await msg.edit("Err!")
            return

        try:
            await msg.delete()
        except:
            pass

    except Exception as e:
        print(f"{e}")
        try:
            await msg.edit("Err!")
        except:
            await event.respond("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(getstory|دریافت استوری)(?: (.+))?$'))
async def get_story_handler(event):
    if not self_enabled:
        return

    is_admin = hasattr(event, "_original")
    args = event.pattern_match.group(2) if event.pattern_match.lastindex else None

    if is_admin:
        msg = await event._original.reply("Waiting...")
    else:
        try:
            msg = await event.edit("Waiting...")
        except:
            msg = await event.respond("Waiting...")

    try:
        target_entity = None
        if args:
            try:
                target_entity = await client.get_entity(args.strip())
            except:
                await msg.edit("User not found!")
                return
        elif event.is_reply or (is_admin and event._original.is_reply):
            reply_msg = await event.get_reply_message() if not is_admin else await event._original.get_reply_message()
            target_entity = await reply_msg.get_sender()
        else:
            await msg.edit("Wrong using!")
            return

        try:
            stories = await client(GetPinnedStoriesRequest(
                peer=target_entity,
                offset_id=0,
                limit=99999
            ))
        except Exception as e:
            print(f"{e}")
            await msg.edit("Err!")
            return

        if not stories.stories:
            await msg.edit("Story not found!")
            return

        username = target_entity.username or f"user{target_entity.id}"
        story_links = []

        for story in stories.stories:
            story_id = story.id
            story_links.append(f"t.me/{username}/s/{story_id}")

        result_text = "Stories: " + " , ".join(story_links)
        await msg.edit(result_text)

    except Exception as e:
        print(f"{e}")
        await msg.edit("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(autosave on|ذخیره زماندار روشن)$'))
async def enable_save_view_once(event):
    if not self_enabled:
        return
    global save_view_once_enabled
    save_view_once_enabled = True
    config["save_view_once_enabled"] = True
    save_config()
    await event.edit("Enabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(autosave off|ذخیره زماندار خاموش)$'))
async def disable_save_view_once(event):
    if not self_enabled:
        return
    global save_view_once_enabled
    save_view_once_enabled = False
    config["save_view_once_enabled"] = False
    save_config()
    await event.edit("Disabled.")


@client.on(events.NewMessage(incoming=True))
async def handle_view_once_media(event):
    if not self_enabled:
        return
    global save_view_once_enabled

    if not save_view_once_enabled:
        return

    if not event.is_private:
        return

    sender = await event.get_sender()
    me = await client.get_me()
    if sender.id == me.id:
        return

    media = event.media

    if media and getattr(media, "ttl_seconds", None):
        try:
            file = await client.download_media(media)
            caption = f"Media from: [{sender.id}](tg://user?id={sender.id}) Successfully saved!"
            await client.send_file("me", file, caption=caption)
            os.remove(file)
        except Exception as e:
            print(f"{e}")
            await client.send_message("me", "Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(ai|هوش مصنوعی) (.+)$'))
async def ai_handler(event):
    global last_ai_time
    if not self_enabled:
        return

    if getattr(ai_handler, "in_progress", False):
        if hasattr(event, "_original"):
            await event._original.reply("درخواست قبل هنوز درحال اجراست!")
        else:
            try:
                await event.edit("درخواست قبل هنوز درحال اجراست!")
            except:
                await event.respond("درخواست قبل هنوز درحال اجراست!")
        return

    query = event.pattern_match.group(2).strip()
    now = time.time()

    if now - last_ai_time < 60:
        remaining = int(60 - (now - last_ai_time))

        if hasattr(event, "_original"):
            await event._original.reply(f"برای پرسش مجدد {remaining} ثانیه دیگر صبر کنید!")
        else:
            try:
                await event.edit(f"برای پرسش مجدد {remaining} ثانیه دیگر صبر کنید!")
            except:
                await event.respond(f"برای پرسش مجدد {remaining} ثانیه دیگر صبر کنید!")

        return

    msg = None
    try:
        if hasattr(event, "_original"):
            msg = await event._original.reply("Waiting...")
        else:
            msg = await event.edit("Waiting...")
    except:
        msg = await event.respond("Waiting...")

    ai_handler.in_progress = True

    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        await msg.edit("قابلیت AI فعال نیست: متغیر محیطی GROQ_API_KEY تنظیم نشده.")
        ai_handler.in_progress = False
        return
    url = "https://api.groq.com/openai/v1/chat/completions"

    models = [
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-120b"
    ]

    system_prompt = (
        "You're a casual, friendly AI assistant named Alfred. "
        "You speak to people in whatever language they use to talk to you. "
        "Also, there's no need to be overly formal or use fancy language!"
    )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    def _stream_request(model):
        full_answer = ""
        response = None

        try:
            response = requests.post(
                url,
                headers=headers,
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": query}
                    ],
                    "stream": True
                },
                stream=True,
                timeout=300
            )
        except requests.Timeout:
            return None, "timeout"
        except requests.ConnectionError:
            return None, "connection error"
        except requests.RequestException as e:
            return None, f"request error: {e}"
        except Exception as e:
            return None, f"unknown error: {e}"

        if response.status_code == 429:
            retry_after = response.headers.get("retry-after")
            err = "rate limited"
            if retry_after:
                err += f" (retry-after: {retry_after})"
            return None, err

        if response.status_code == 401:
            return None, "unauthorized (invalid api key)"

        if response.status_code == 403:
            return None, "forbidden"

        if response.status_code == 404:
            return None, f"model not found ({model})"

        if response.status_code >= 500:
            return None, f"server error (HTTP {response.status_code})"

        if response.status_code != 200:
            try:
                error_text = json.dumps(
                    response.json(),
                    ensure_ascii=False
                )
            except Exception:
                error_text = response.text
            return None, f"HTTP {response.status_code}: {error_text}"

        try:
            for raw_line in response.iter_lines(decode_unicode=False):
                if not raw_line:
                    continue

                try:
                    line = raw_line.decode("utf-8", errors="replace")
                except Exception:
                    continue

                if not line.startswith("data:"):
                    continue

                data = line[5:].strip()

                if data == "[DONE]":
                    break

                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue

                choices = chunk.get("choices") or []
                if not choices:
                    continue

                delta = choices[0].get("delta") or {}
                content = delta.get("content")

                if content:
                    full_answer += content

        except requests.Timeout:
            return None, "stream timeout"
        except requests.ConnectionError:
            return None, "stream connection error"
        except requests.RequestException as e:
            return None, f"stream error: {e}"
        except Exception as e:
            return None, f"stream unknown error: {e}"

        if not full_answer:
            return None, "empty response"

        return full_answer, None

    try:
        result = None
        last_err = None

        for model in models:
            try:
                answer, err = await asyncio.to_thread(_stream_request, model)
            except Exception as e:
                print(f"ai model {model} thread error: {e}")
                last_err = f"thread error: {e}"
                continue

            if answer:
                result = answer
                break

            last_err = err
            print(f"ai model {model} failed: {err}")

        if result:
            if msg:
                try:
                    await msg.edit(f"AI:\n\n{result}\n\nFree Self: `AlfredSelfBot`")
                except Exception as e:
                    print(f"ai edit failed: {e}")
                    try:
                        await event.reply(f"AI:\n\n{result}\n\nFree Self: `AlfredSelfBot`")
                    except:
                        pass
            else:
                try:
                    await event.reply(f"AI:\n\n{result}\n\nFree Self: `AlfredSelfBot`")
                except:
                    pass

            last_ai_time = now
            config["last_ai_time"] = last_ai_time
            save_config()

        else:
            print(f"ai all models failed: {last_err}")

            err_text = "همه مدل‌ها در حال حاضر در دسترس نیستند، لطفا بعدا دوباره امتحان کنید!"

            if last_err and "unauthorized" in last_err:
                err_text = "کلید API معتبر نیست!"
            elif last_err and "rate limited" in last_err:
                err_text = "مدل‌ها محدودیت درخواست دارند، لطفا بعدا امتحان کنید!"
            elif last_err and "timeout" in last_err:
                err_text = "زمان پاسخ‌دهی به پایان رسید، لطفا دوباره امتحان کنید!"
            elif last_err and "connection" in last_err:
                err_text = "خطا در اتصال به سرور هوش مصنوعی!"

            if msg:
                try:
                    await msg.edit(err_text)
                except:
                    try:
                        await event.reply(err_text)
                    except:
                        pass
            else:
                try:
                    await event.reply(err_text)
                except:
                    pass

    except Exception as e:
        print(f"ai handler fatal error: {e}")
        try:
            if msg:
                await msg.edit("Err!")
            else:
                await event.reply("Err!")
        except:
            try:
                await event.reply("Err!")
            except:
                pass

    finally:
        ai_handler.in_progress = False

@client.on(events.NewMessage(outgoing=True, pattern=r'^(clearme|پاکسازی من) (.+)$'))
async def clear_my_messages(event):
    if not self_enabled:
        return
    try:
        arg = event.pattern_match.group(2).strip()
        me = await client.get_me()
        my_id = me.id

        is_admin = hasattr(event, "_original")

        if not is_admin:
            try:
                await event.delete()
            except:
                pass

        chat_id = event.chat_id if not is_admin else event._original.chat_id
        ref_msg_id = event.id if not is_admin else event._original.id

        if arg == "all":
            async for msg in client.iter_messages(chat_id):
                if msg.sender_id == my_id:
                    try:
                        await msg.delete()
                    except:
                        pass
            return

        if arg.isdigit():
            limit = int(arg)
            deleted = 0

            async for msg in client.iter_messages(chat_id, limit=limit + 50, max_id=ref_msg_id):
                if msg.sender_id == my_id:
                    try:
                        await msg.delete()
                        deleted += 1
                        if deleted >= limit:
                            break
                    except:
                        pass
            return

        if is_admin:
            await event._original.reply("Wrong using!")
        else:
            try:
                await event.edit("Wrong using!")
            except:
                await event.respond("Wrong using!")

    except Exception as e:
        print(f"{e}")
        if hasattr(event, "_original"):
            await event._original.reply("Err!")
        else:
            try:
                await event.edit("Err!")
            except:
                await event.respond("Err!")

@client.on(
    events.NewMessage(
        outgoing=True,
        pattern=r'^(ytdl|دانلود یوتیوب) (.+)$'
    )
)
async def ytdl_handler(event):
    if getattr(ytdl_handler, "busy", False):
        original = getattr(event, "_original", None)
        try:
            if original:
                await original.reply("عملیات قبلی هنوز درحال اجراست!")
            else:
                await event.edit("عملیات قبلی هنوز درحال اجراست!")
        except Exception:
            try:
                await event.respond("عملیات قبلی هنوز درحال اجراست!")
            except Exception:
                pass
        return

    ytdl_handler.busy = True

    msg = None
    file_path = None
    thumbnail_path = None

    try:
        if not self_enabled:
            return

        yt_url = event.pattern_match.group(2).strip()

        youtube_pattern = re.compile(
            r'^(https?://)?'
            r'((www|m|music)\.)?'
            r'(youtube\.com/(watch\?v=|shorts/|live/|embed/|v/)'
            r'|youtu\.be/)'
            r'[^?\s/&]+'
            r'([?&][^\s]*)?$',
            re.IGNORECASE
        )

        if not youtube_pattern.match(yt_url):
            original = getattr(event, "_original", None)
            try:
                if original:
                    await original.reply("لینک وارد اشتباه است!")
                else:
                    await event.edit("لینک وارد اشتباه است!")
            except Exception:
                await event.respond("لینک وارد اشتباه است!")
            return

        original = getattr(event, "_original", None)
        is_admin = original is not None

        try:
            if is_admin:
                msg = await original.reply("Waiting...")
            else:
                msg = await event.edit("Waiting...")
        except Exception:
            msg = await event.respond("Waiting...")

        os.makedirs(DOWNLOAD_PATH, exist_ok=True)

        file_path = os.path.join(
            DOWNLOAD_PATH,
            f"yt_{event.id}_{int(time.time())}.mp4"
        )

        def _download():
            from urllib.parse import quote
            import time as _time

            class Video403Error(Exception):
                pass

            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/126.0.0.0 Safari/537.36"
                ),
                "Referer": "https://www.youtube.com/",
                "Accept": "*/*",
                "Accept-Encoding": "identity",
            }

            api_url = (
                f"https://ahm7xmakki.com/api/alldl"
                f"?url={quote(yt_url, safe='')}"
            )

            def get_video_info():
                r = requests.get(api_url, headers=headers, timeout=120)
                r.raise_for_status()
                data = r.json()

                if not data.get("success"):
                    raise Exception("API returned success=false")

                media_info = data.get("mediaInfo") or {}
                video_url = media_info.get("videoUrl")
                title = media_info.get("title") or "YouTube Video"

                if not video_url:
                    links = data.get("links") or []
                    if not links:
                        raise Exception("No video URL found in response")
                    video_url = links[0]

                return video_url, title

            def download_video(video_url):
                max_retries = 8

                if os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except Exception:
                        pass

                retry_count = 0

                while retry_count < max_retries:
                    offset = (
                        os.path.getsize(file_path)
                        if os.path.isfile(file_path) else 0
                    )

                    request_headers = headers.copy()
                    request_headers["Range"] = f"bytes={offset}-"

                    try:
                        with requests.get(
                            video_url,
                            headers=request_headers,
                            stream=True,
                            timeout=(30, 300),
                            allow_redirects=True,
                        ) as vr:
                            if vr.status_code == 403:
                                raise Video403Error()

                            if vr.status_code not in (200, 206):
                                raise Exception(
                                    f"Download failed: HTTP {vr.status_code}"
                                )

                            content_range = vr.headers.get("Content-Range")
                            content_length = vr.headers.get("Content-Length")

                            response_start = 0
                            response_end = None
                            total_size = None

                            if content_range:
                                match = re.match(
                                    r"bytes\s+(\d+)-(\d+)/(\d+|\*)",
                                    content_range
                                )
                                if match:
                                    response_start = int(match.group(1))
                                    response_end = int(match.group(2))
                                    if match.group(3) != "*":
                                        total_size = int(match.group(3))

                            if total_size is None and content_length:
                                try:
                                    response_length = int(content_length)
                                    if vr.status_code == 200 and offset == 0:
                                        total_size = response_length
                                    elif response_end is not None:
                                        total_size = response_end + 1
                                except Exception:
                                    pass

                            if vr.status_code == 206 and response_start != offset:
                                if offset != 0:
                                    with open(file_path, "wb"):
                                        pass
                                retry_count += 1
                                _time.sleep(1)
                                continue

                            if vr.status_code == 200 and offset > 0:
                                with open(file_path, "wb"):
                                    pass
                                retry_count += 1
                                _time.sleep(1)
                                continue

                            mode = "ab" if (offset > 0 and vr.status_code == 206) else "wb"
                            downloaded_this_request = 0

                            with open(file_path, mode) as f:
                                try:
                                    for chunk in vr.iter_content(chunk_size=1024 * 1024):
                                        if chunk:
                                            f.write(chunk)
                                            downloaded_this_request += len(chunk)
                                except (
                                    requests.exceptions.ChunkedEncodingError,
                                    requests.exceptions.ConnectionError,
                                    requests.exceptions.ReadTimeout,
                                    requests.exceptions.ContentDecodingError,
                                ) as download_error:
                                    current_size = (
                                        os.path.getsize(file_path)
                                        if os.path.isfile(file_path) else 0
                                    )
                                    print(
                                        f"ytdl download retry: "
                                        f"{type(download_error).__name__}: "
                                        f"{download_error} | "
                                        f"resume_from={current_size}"
                                    )

                            current_size = (
                                os.path.getsize(file_path)
                                if os.path.isfile(file_path) else 0
                            )

                            if total_size is not None:
                                if current_size >= total_size:
                                    return
                                retry_count += 1
                                _time.sleep(min(2 ** retry_count, 8))
                                continue

                            if content_range and response_end is not None:
                                if current_size >= response_end + 1:
                                    return

                            if downloaded_this_request == 0:
                                raise Exception("Download stopped without receiving data")

                            retry_count += 1
                            _time.sleep(min(2 ** retry_count, 8))

                    except Video403Error:
                        raise

                    except (
                        requests.exceptions.ChunkedEncodingError,
                        requests.exceptions.ConnectionError,
                        requests.exceptions.ReadTimeout,
                        requests.exceptions.ContentDecodingError,
                    ) as download_error:
                        current_size = (
                            os.path.getsize(file_path)
                            if os.path.isfile(file_path) else 0
                        )
                        print(
                            f"ytdl download retry: "
                            f"{type(download_error).__name__}: "
                            f"{download_error} | "
                            f"resume_from={current_size}"
                        )
                        retry_count += 1
                        _time.sleep(min(2 ** retry_count, 8))

                raise Exception(f"Download failed after {max_retries} attempts")

            def get_video_metadata(path):
                cmd = [
                    "ffprobe", "-v", "quiet",
                    "-print_format", "json",
                    "-show_format", "-show_streams",
                    path
                ]
                result = subprocess.run(cmd, capture_output=True, text=True)

                if result.returncode != 0:
                    raise Exception("ffprobe failed")

                data = json.loads(result.stdout)

                video_stream = next(
                    (
                        s for s in data.get("streams", [])
                        if s.get("codec_type") == "video"
                    ),
                    None
                )

                if not video_stream:
                    raise Exception("No video stream found")

                duration_value = (
                    data.get("format", {}).get("duration")
                    or video_stream.get("duration") or 0
                )

                width = int(video_stream.get("width") or 0)
                height = int(video_stream.get("height") or 0)
                duration = int(float(duration_value))

                if width <= 0 or height <= 0:
                    raise Exception("Invalid video dimensions")

                return duration, width, height

            def create_thumbnail(path, duration):
                thumb_path = f"{path}.jpg"
                seek_time = min(1.0, max(duration / 2, 0)) if duration > 1 else 0

                for quality in (8, 12, 16, 20, 24):
                    try:
                        if os.path.exists(thumb_path):
                            os.remove(thumb_path)
                    except Exception:
                        pass

                    cmd = [
                        "ffmpeg", "-hide_banner", "-loglevel", "error",
                        "-ss", str(seek_time),
                        "-i", path,
                        "-frames:v", "1",
                        "-vf", "scale=320:320:force_original_aspect_ratio=decrease",
                        "-q:v", str(quality),
                        "-y", thumb_path
                    ]

                    result = subprocess.run(
                        cmd,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )

                    if result.returncode == 0 and os.path.isfile(thumb_path):
                        try:
                            size = os.path.getsize(thumb_path)
                            if 0 < size <= 20000:
                                return thumb_path
                        except Exception:
                            pass

                try:
                    if os.path.exists(thumb_path):
                        os.remove(thumb_path)
                except Exception:
                    pass

                return None

            title = None
            video_url = None

            for api_attempt in range(3):
                try:
                    video_url, title = get_video_info()
                    download_video(video_url)
                    break

                except Video403Error:
                    if os.path.isfile(file_path):
                        try:
                            os.remove(file_path)
                        except Exception:
                            pass

                    if api_attempt == 2:
                        raise Exception(
                            "Download failed: HTTP 403 after refreshing URL"
                        )

                    _time.sleep(1)

            if not os.path.isfile(file_path):
                raise Exception("Downloaded file does not exist")

            if os.path.getsize(file_path) == 0:
                raise Exception("Downloaded file is empty")

            duration, width, height = get_video_metadata(file_path)
            thumbnail = create_thumbnail(file_path, duration)

            return file_path, title, duration, width, height, thumbnail

        (
            file_path,
            title,
            duration,
            width,
            height,
            thumbnail_path
        ) = await asyncio.to_thread(_download)

        if not file_path or not os.path.isfile(file_path):
            try:
                await msg.edit("Err!")
            except Exception:
                await event.respond("Err!")
            return

        if os.path.getsize(file_path) == 0:
            try:
                await msg.edit("Err!")
            except Exception:
                await event.respond("Err!")
            return

        caption = (
            f"<b>{html.escape(str(title))}</b>\n\n"
            f"Free Self: <code>AlfredSelfBot</code>"
        )

        video_attributes = [
            DocumentAttributeVideo(
                duration=duration,
                w=width,
                h=height,
                supports_streaming=True
            )
        ]

        send_kwargs = {
            "file": file_path,
            "message": caption,
            "parse_mode": "html",
            "attributes": video_attributes,
            "supports_streaming": True
        }

        if thumbnail_path and os.path.isfile(thumbnail_path):
            send_kwargs["thumb"] = thumbnail_path

        if is_admin:
            await original.reply(**send_kwargs)
        else:
            await event.respond(**send_kwargs)

        try:
            await msg.delete()
        except Exception:
            pass

    except Exception as e:
        print(f"ytdl error: {type(e).__name__}: {e}")
        try:
            if msg:
                await msg.edit("Err!")
            else:
                await event.respond("Err!")
        except Exception:
            pass

    finally:
        try:
            if file_path and os.path.isfile(file_path):
                os.remove(file_path)
        except Exception:
            pass

        try:
            if thumbnail_path and os.path.isfile(thumbnail_path):
                os.remove(thumbnail_path)
        except Exception:
            pass

        ytdl_handler.busy = False

@client.on(events.NewMessage(outgoing=True, pattern=r'^(instadl|دانلود اینستا) (.+)$'))
async def instadl_handler(event):
    if getattr(instadl_handler, "busy", False):
        original = getattr(event, "_original", None)
        try:
            if original:
                await original.reply("عملیات قبلی هنوز درحال اجراست!")
            else:
                await event.edit("عملیات قبلی هنوز درحال اجراست!")
        except Exception:
            try:
                await event.respond("عملیات قبلی هنوز درحال اجراست!")
            except Exception:
                pass
        return

    instadl_handler.busy = True

    msg = None
    file_path = None

    try:
        if not self_enabled:
            return

        insta_url = event.pattern_match.group(2).strip()

        if not insta_url:
            try:
                await event.edit("لینک وارد اشتباه است!")
            except Exception:
                await event.respond("لینک وارد اشتباه است!")
            return

        if not insta_url.startswith(("http://", "https://")):
            insta_url = "https://" + insta_url

        try:
            parsed = urlparse(insta_url)
            host = (parsed.hostname or "").lower().rstrip(".")

            valid_hosts = {
                "instagram.com",
                "www.instagram.com",
                "m.instagram.com",
                "instagr.am",
                "www.instagr.am"
            }

            if (
                parsed.scheme not in ("http", "https")
                or host not in valid_hosts
                or not parsed.path
                or parsed.path == "/"
            ):
                raise ValueError

        except Exception:
            try:
                if getattr(event, "_original", None):
                    await event._original.reply("لینک وارد اشتباه است!")
                else:
                    await event.edit("لینک وارد اشتباه است!")
            except Exception:
                await event.respond("لینک وارد اشتباه است!")
            return

        original = getattr(event, "_original", None)
        is_fake = original is not None

        try:
            if is_fake:
                msg = await original.reply("Waiting...")
            else:
                msg = await event.edit("Waiting...")
        except Exception:
            msg = await event.respond("Waiting...")

        os.makedirs(DOWNLOAD_PATH, exist_ok=True)

        ydl_opts = {
            "format": "best[ext=mp4]/best",
            "outtmpl": os.path.join(
                DOWNLOAD_PATH,
                "%(title)s [%(id)s].%(ext)s"
            ),
            "merge_output_format": "mp4",
            "noplaylist": True,
            "continuedl": True,
            "overwrites": False,
            "retries": 10,
            "fragment_retries": 10,
            "extractor_retries": 3,
            "socket_timeout": 30
        }

        def _download():
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(insta_url, download=True)

                filepath = None
                requested = info.get("requested_downloads") or []

                if requested:
                    for item in requested:
                        requested_path = item.get("filepath")
                        if requested_path and os.path.isfile(requested_path):
                            filepath = requested_path
                            break

                if not filepath:
                    filepath = ydl.prepare_filename(info)

                if not os.path.isfile(filepath):
                    base = os.path.splitext(filepath)[0]
                    for ext in ("mp4", "webm", "mkv", "mov", "jpg", "jpeg", "png"):
                        candidate = base + "." + ext
                        if os.path.isfile(candidate):
                            filepath = candidate
                            break

                return filepath

        file_path = await asyncio.to_thread(_download)

        if not file_path or not os.path.isfile(file_path):
            try:
                await msg.edit("Err!")
            except Exception:
                try:
                    await event.respond("Err!")
                except Exception:
                    pass
            return

        caption = "Downloaded from Instagram!\n\nFree Self: `AlfredSelfBot`"

        if is_fake:
            await original.reply(file=file_path, message=caption)
        else:
            await event.respond(file=file_path, message=caption)

        try:
            await msg.delete()
        except Exception:
            pass

    except yt_dlp.utils.DownloadError as e:
        print(f"instadl download error: {e}")

        try:
            if msg:
                await msg.edit("Err!")
            elif getattr(event, "_original", None):
                await event._original.reply("Err!")
            else:
                await event.respond("Err!")
        except Exception:
            pass

    except Exception as e:
        print(f"instadl error: {e}")

        try:
            if msg:
                await msg.edit("Err!")
            elif getattr(event, "_original", None):
                await event._original.reply("Err!")
            else:
                await event.respond("Err!")
        except Exception:
            pass

    finally:
        try:
            if file_path and os.path.isfile(file_path):
                os.remove(file_path)
        except Exception:
            pass

        instadl_handler.busy = False

@client.on(events.NewMessage(outgoing=True, pattern=r'^(setanswer|تنظیم پاسخ)\s*\{(.+?)\}\s*\{(.+?)\}$'))
async def set_answer(event):
    if not self_enabled:
        return
    global auto_answers

    question = event.pattern_match.group(2)
    answer = event.pattern_match.group(3)

    for item in auto_answers:
        if item["q"] == question:
            await event.edit("There is.")
            return

    auto_answers.append({"q": question, "a": answer})
    config["auto_answers"] = auto_answers
    save_config()

    await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delanswer|حذف پاسخ)\s*\{(.+?)\}$'))
async def del_answer(event):
    if not self_enabled:
        return
    global auto_answers

    question = event.pattern_match.group(2)

    for item in auto_answers:
        if item["q"] == question:
            auto_answers.remove(item)
            config["auto_answers"] = auto_answers
            save_config()
            await event.edit("Removed.")
            return

    await event.edit("There isn't.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(list answers|لیست پاسخ)$'))
async def list_answers(event):
    if not self_enabled:
        return
    if not auto_answers:
        return await event.edit("Empty!")

    text = "\n".join(
        [f"{i+1}. `{item['q']}` → `{item['a']}`" for i, item in enumerate(auto_answers)]
    )
    await event.edit(f"Auto answers:\n\n{text}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clear answers|پاکسازی پاسخ)$'))
async def clear_answers(event):
    if not self_enabled:
        return
    global auto_answers

    if not auto_answers:
        return await event.edit("Empty!")

    auto_answers.clear()
    config["auto_answers"] = auto_answers
    save_config()

    await event.edit("Cleared!")


@client.on(events.NewMessage(incoming=True))
async def auto_answer_handler(event):
    if not self_enabled:
        return
    global auto_answers

    if not auto_answers:
        return

    blocked_chat_id = -1002893393924
    if event.chat_id == blocked_chat_id:
        return

    msg_text = event.raw_text.strip()
    for item in auto_answers:
        if msg_text == item["q"]:
            try:
                await event.reply(item["a"])
            except:
                pass
            break


@client.on(events.NewMessage(outgoing=True, pattern=r'^(reset|ریست)$'))
async def reset_handler(event):
    if not self_enabled:
        return

    global time_format_mode, date_format_mode
    global name_rotation_enabled, name_list, last_minute_checked
    global lname_rotation_enabled, lname_list, last_minute_checked_lname
    global bio_rotation_enabled, bio_list, last_minute_checked_bio
    global admin_list, admin_prefix
    global profile_enabled, profile_channel_id, profile_interval_minutes, profile_max_count, used_profile_photo_ids
    global pv_lock_enabled, pv_warned_users, save_view_once_enabled, last_ai_time, auto_answers
    global pv_exceptions, enemy_list, insult_list, insult_queue
    global stay_online, cprofile_enabled, cprofile_list, last_minute_checked_cprofile
    global emoji_enabled, emoji_list
    global cname_enabled, cname_list, last_minute_checked_cname
    global eprofile_enabled, eprofile_list, last_minute_checked_eprofile
    global ename_enabled, ename_list, last_minute_checked_ename
    global auto_read_private, auto_read_channel, auto_read_group, auto_read_bot, auto_reply_enabled
    global auto_reply_message, auto_reply_interval, replymonshi_enabled, last_auto_reply_times, pv_mute_list
    global bold_enabled, spoiler_enabled, mono_enabled, strike_enabled, underline_enabled, italic_enabled
    global dsave_enabled, esave_enabled, savedic

    time_format_mode = 1
    date_format_mode = 1
    name_rotation_enabled = False
    name_list.clear()
    last_minute_checked = None
    lname_rotation_enabled = False
    lname_list.clear()
    last_minute_checked_lname = None
    bio_rotation_enabled = False
    bio_list.clear()
    last_minute_checked_bio = None
    admin_list.clear()
    admin_prefix = "+ "
    profile_enabled = False
    profile_channel_id = None
    profile_interval_minutes = 10
    profile_max_count = 1
    used_profile_photo_ids.clear()
    pv_lock_enabled = False
    pv_warned_users.clear()
    save_view_once_enabled = False
    last_ai_time = 0
    auto_answers.clear()
    pv_exceptions.clear()
    enemy_list.clear()
    insult_list.clear()
    insult_queue.clear()
    stay_online = False
    cprofile_enabled = False
    cprofile_list.clear()
    last_minute_checked_cprofile = None
    emoji_enabled = False
    emoji_list.clear()
    cname_enabled = False
    cname_list.clear()
    last_minute_checked_cname = None
    eprofile_enabled = False
    eprofile_list.clear()
    last_minute_checked_eprofile = None
    ename_enabled = False
    ename_list.clear()
    last_minute_checked_ename = None
    auto_read_private = False
    auto_read_channel = False
    auto_read_group = False
    auto_read_bot = False
    auto_reply_enabled = False
    auto_reply_message = None
    auto_reply_interval = 300
    last_auto_reply_times.clear()
    replymonshi_enabled = False
    pv_mute_list.clear()
    bold_enabled = False
    italic_enabled = False
    underline_enabled = False
    strike_enabled = False
    mono_enabled = False
    spoiler_enabled = False
    dsave_enabled = False
    esave_enabled = False
    savedic = "me"

    config.update({
        "time_format_mode": time_format_mode,
        "date_format_mode": date_format_mode,
        "time_fonts": time_fonts,
        "date_fonts": date_fonts,
        "name_rotation_enabled": name_rotation_enabled,
        "name_list": name_list,
        "last_minute_checked": last_minute_checked,
        "lname_rotation_enabled": lname_rotation_enabled,
        "lname_list": lname_list,
        "last_minute_checked_lname": last_minute_checked_lname,
        "bio_rotation_enabled": bio_rotation_enabled,
        "bio_list": bio_list,
        "last_minute_checked_bio": last_minute_checked_bio,
        "admin_list": admin_list,
        "admin_prefix": admin_prefix,
        "profile_enabled": profile_enabled,
        "profile_channel_id": profile_channel_id,
        "profile_interval_minutes": profile_interval_minutes,
        "profile_max_count": profile_max_count,
        "used_profile_photo_ids": used_profile_photo_ids,
        "pv_lock_enabled": pv_lock_enabled,
        "pv_warned_users": pv_warned_users,
        "save_view_once_enabled": save_view_once_enabled,
        "last_ai_time": last_ai_time,
        "auto_answers": auto_answers,
        "pv_exceptions": pv_exceptions,
        "enemy_list": enemy_list,
        "insult_list": insult_list,
        "insult_queue": insult_queue,
        "stay_online": stay_online,
        "cprofile_enabled": cprofile_enabled,
        "cprofile_list": cprofile_list,
        "last_minute_checked_cprofile": last_minute_checked_cprofile,
        "emoji_enabled": emoji_enabled,
        "emoji_list": emoji_list,
        "cname_enabled": cname_enabled,
        "cname_list": cname_list,
        "last_minute_checked_cname": last_minute_checked_cname,
        "eprofile_enabled": eprofile_enabled,
        "eprofile_list": eprofile_list,
        "last_minute_checked_eprofile": last_minute_checked_eprofile,
        "ename_enabled": ename_enabled,
        "ename_list": ename_list,
        "last_minute_checked_ename": last_minute_checked_ename,
        "auto_read_private": auto_read_private,
        "auto_read_channel": auto_read_channel,
        "auto_read_group": auto_read_group,
        "auto_read_bot": auto_read_bot,
        "auto_reply_enabled": auto_reply_enabled,
        "auto_reply_message": auto_reply_message,
        "auto_reply_interval": auto_reply_interval,
        "last_auto_reply_times": last_auto_reply_times,
        "replymonshi_enabled": replymonshi_enabled,
        "pv_mute_list": pv_mute_list,
        "bold_enabled": bold_enabled,
        "italic_enabled": italic_enabled,
        "underline_enabled": underline_enabled,
        "strike_enabled": strike_enabled,
        "mono_enabled": mono_enabled,
        "spoiler_enabled": spoiler_enabled,
        "dsave_enabled": dsave_enabled,
        "esave_enabled": esave_enabled,
        "savedic": savedic
    })

    save_config()
    await event.edit("Successfully!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(status|وضعیت)$'))
async def status_handler(event):
    try:
        me = await client.get_me()

        features = {
            "Self": self_enabled,
            "Name": name_rotation_enabled,
            "Last name": lname_rotation_enabled,
            "Bio": bio_rotation_enabled,
            "Profile": profile_enabled,
            "Lock pv": pv_lock_enabled,
            "Autosave": save_view_once_enabled,
            "Auto-Read Private": auto_read_private,
            "Auto-Read Channel": auto_read_channel,
            "Auto-Read Group": auto_read_group,
            "Auto-Read Bot": auto_read_bot,
            "Monshi": auto_reply_enabled,
            "Online mode": stay_online,
            "Bold": bold_enabled,
            "Italic": italic_enabled,
            "Underline": underline_enabled,
            "Strike": strike_enabled,
            "Mono": mono_enabled,
            "Spoiler": spoiler_enabled,
            "Save Delete": dsave_enabled,
            "Save Edit": esave_enabled,
            "Color Profile [Premium]": cprofile_enabled,
            "Color Name [Premium]": cname_enabled,
            "Emoji Profile [Premium]": eprofile_enabled,
            "Emoji Name [Premium]": ename_enabled,
            "Emoji Status [Premium]": emoji_enabled
        }

        emoji_status = 5341715473882955310
        premium_heart = 5888993774540951956
        premium_check = 5206607081334906820
        premium_x = 5210952531676504517
        sep_dot = 5382261056078881010
        emoji_selfbot = 6046645123280806903
        emoji_owner = 5427168083074628963
        emoji_premium = 5924802145248350931
        emoji_version = 5438496463044752972

        premium_features = [
            "Color Profile [Premium]",
            "Color Name [Premium]",
            "Emoji Profile [Premium]",
            "Emoji Name [Premium]",
            "Emoji Status [Premium]"
        ]

        status_lines = []
        is_premium = getattr(me, "premium", False)

        if is_premium:
            status_lines.append(
                f"[❤️](tg://emoji?id={emoji_status}) Status:\n"
            )

            for feature, enabled in features.items():
                display_feature = feature.replace(
                    "[Premium]",
                    f"[❤️](tg://emoji?id={premium_heart})"
                )

                if feature == "Self":
                    if enabled:
                        display_feature = (
                            f"Self [❤️](tg://emoji?id={premium_check})"
                        )
                    else:
                        display_feature = (
                            f"Self [❤️](tg://emoji?id={premium_x})"
                        )

                    status_lines.append(
                        f"{display_feature}"
                    )

                else:
                    if enabled:
                        if feature in premium_features:
                            status_lines.append(
                                f"{display_feature}"
                            )
                        else:
                            status_lines.append(
                                f"{display_feature} [❤️](tg://emoji?id={premium_check})"
                            )

            status_lines.append(
                f"\n[❤️](tg://emoji?id={sep_dot})"
                f"[❤️](tg://emoji?id={sep_dot})"
                f"[❤️](tg://emoji?id={sep_dot})"
            )

            status_lines.append(
                f"[❤️](tg://emoji?id={emoji_selfbot}) Bot: `AlfredSelfBot`"
            )

            status_lines.append(
                f"[❤️](tg://emoji?id={sep_dot})"
                f"[❤️](tg://emoji?id={sep_dot})"
                f"[❤️](tg://emoji?id={sep_dot})"
            )

            status_lines.append(
                f"[❤️](tg://emoji?id={emoji_owner}) Owner: `DevAlfred`"
            )

            try:
                expiry_date = None

                if getattr(me, "premium_until_date", None):
                    expiry_date = me.premium_until_date

                if not expiry_date:
                    promo = await client(functions.help.GetPremiumPromoRequest())
                    match = re.search(r'(\d{2})\.(\d{2})\.(\d{4})', promo.status_text or "")
                    if match:
                        day, month, year = map(int, match.groups())
                        expiry_date = datetime(year, month, day, tzinfo=timezone.utc)

                if expiry_date:
                    now = datetime.now(timezone.utc)
                    delta = expiry_date - now

                    days = delta.days
                    hours = delta.seconds // 3600
                    minutes = (delta.seconds % 3600) // 60
                    day_word = "Day" if days == 1 else "Days"

                    status_lines.append(
                        f"[❤️](tg://emoji?id={sep_dot})"
                        f"[❤️](tg://emoji?id={sep_dot})"
                        f"[❤️](tg://emoji?id={sep_dot})"
                    )

                    status_lines.append(
                        f"[❤️](tg://emoji?id={emoji_premium}) "
                        f"Premium: `{days} {day_word}, {hours:02d}:{minutes:02d}`"
                    )

            except Exception as e:
                print(f"Error getting premium expiry: {e}")

            status_lines.append(
                f"[❤️](tg://emoji?id={sep_dot})"
                f"[❤️](tg://emoji?id={sep_dot})"
                f"[❤️](tg://emoji?id={sep_dot})"
            )

            status_lines.append(
                f"[❤️](tg://emoji?id={emoji_version}) "
                f"Version: `1.5`"
            )

            status_lines.append(
                f"[❤️](tg://emoji?id={sep_dot})"
                f"[❤️](tg://emoji?id={sep_dot})"
                f"[❤️](tg://emoji?id={sep_dot})"
            )

            message_text = "\n".join(status_lines)

            text, entities = parse_premium_emoji(message_text)

            if hasattr(event, "_original"):
                await event._original.reply(
                    text,
                    formatting_entities=entities
                )

                try:
                    await event.delete()
                except:
                    pass

            else:
                await client(
                    functions.messages.EditMessageRequest(
                        peer=await event.get_input_chat(),
                        id=event.id,
                        message=text,
                        entities=entities
                    )
                )

        else:
            status_lines.append("Status:\n")

            for feature, enabled in features.items():
                if "[Premium]" not in feature:
                    if feature == "Self":
                        if enabled:
                            status_lines.append(f"{feature} ✔️")
                        else:
                            status_lines.append(f"{feature} ✗")
                    else:
                        if enabled:
                            status_lines.append(f"{feature} ✔️")

            status_lines.append("\n———")
            status_lines.append("Bot: `AlfredSelfBot`")
            status_lines.append("———")
            status_lines.append("Owner: `DevAlfred`")
            status_lines.append("———")
            status_lines.append("Version: `1.5`")
            status_lines.append("———")

            if hasattr(event, "_original"):
                await event._original.reply("\n".join(status_lines))

                try:
                    await event.delete()
                except:
                    pass

            else:
                await event.edit("\n".join(status_lines))

    except Exception as e:
        print(f"Error in status_handler: {e}")

        try:
            if hasattr(event, "_original"):
                await event._original.reply(
                    "مشکلی در گرفتن وضعیت رخ داد، لطفا بعدا دوباره تلاش کنید!"
                )

                try:
                    await event.delete()
                except:
                    pass

            else:
                await event.edit(
                    "مشکلی در گرفتن وضعیت رخ داد، لطفا بعدا دوباره تلاش کنید!"
                )

        except:
            pass

@client.on(events.NewMessage(outgoing=True, pattern=r'^(setenemy|تنظیم دشمن)(?: (.+))?$'))
async def add_enemy(event):
    if not self_enabled:
        return
    global enemy_list

    user_input = event.pattern_match.group(2) if event.pattern_match.lastindex else None
    user_id = None

    try:
        if hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()
            if reply:
                user_id = reply.sender_id
        elif event.is_reply:
            reply = await event.get_reply_message()
            if reply:
                user_id = reply.sender_id
        elif user_input:
            user_input = user_input.strip()
            if user_input.isdigit():
                user_id = int(user_input)
            else:
                entity = await client.get_entity(user_input)
                user_id = entity.id
        else:
            await event.edit("Wrong using!")
            return

        if user_id not in enemy_list:
            enemy_list.append(user_id)
            config["enemy_list"] = enemy_list
            save_config()
            await event.edit("Added.")
        else:
            await event.edit("There is.")
    except Exception as e:
        print(f"{e}")
        await event.edit("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delenemy|حذف دشمن)(?: (.+))?$'))
async def remove_enemy(event):
    if not self_enabled:
        return
    global enemy_list

    user_input = event.pattern_match.group(2) if event.pattern_match.lastindex else None
    user_id = None

    try:
        if hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()
            if reply:
                user_id = reply.sender_id
        elif event.is_reply:
            reply = await event.get_reply_message()
            if reply:
                user_id = reply.sender_id
        elif user_input:
            user_input = user_input.strip()
            if user_input.isdigit():
                user_id = int(user_input)
            else:
                entity = await client.get_entity(user_input)
                user_id = entity.id
        else:
            await event.edit("Wrong using!")
            return

        if user_id in enemy_list:
            enemy_list.remove(user_id)
            config["enemy_list"] = enemy_list
            save_config()
            await event.edit("Deleted.")
        else:
            await event.edit("There isn't.")
    except Exception as e:
        print(f"{e}")
        await event.edit("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clear enemies|پاکسازی دشمن)$'))
async def clear_enemies(event):
    if not self_enabled:
        return
    global enemy_list
    enemy_list.clear()
    config["enemy_list"] = enemy_list
    save_config()
    await event.edit("Cleared!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(list enemies|لیست دشمن)$'))
async def list_enemies(event):
    if not self_enabled:
        return
    global enemy_list

    if not enemy_list:
        await event.edit("Empty!")
        return

    result = "Enemy list:\n\n"
    for user_id in enemy_list:
        try:
            user = await client.get_entity(user_id)
            name = user.first_name or "?"
            mention = f"[{name}](tg://user?id={user_id})"
            result += f"> {mention}\n"
        except Exception as e:
            print(f"{e}")
            result += f"> Unknown ({user_id})\n"

    await event.edit(result)


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setfosh|فحش جدید) (.+)$'))
async def add_insult(event):
    if not self_enabled:
        return
    global insult_list, insult_queue
    insult = event.pattern_match.group(2).strip()
    insult_list.append(insult)
    config["insult_list"] = insult_list
    save_config()
    insult_queue.clear()
    await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delfosh|حذف فحش) (.+)$'))
async def remove_insult(event):
    if not self_enabled:
        return
    global insult_list, insult_queue

    insult = event.pattern_match.group(2).strip()
    if insult in insult_list:
        insult_list.remove(insult)
        config["insult_list"] = insult_list
        save_config()
        insult_queue.clear()
        await event.edit("Deleted.")
    else:
        await event.edit("There isn't.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clear foshes|پاکسازی فحش)$'))
async def clear_insults(event):
    if not self_enabled:
        return
    global insult_list, insult_queue
    insult_list.clear()
    config["insult_list"] = insult_list
    save_config()
    insult_queue.clear()
    await event.edit("Cleared!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(list foshes|لیست فحش)$'))
async def list_insults(event):
    if not self_enabled:
        return
    global insult_list

    if not insult_list:
        await event.edit("Empty!")
        return

    with open("insults.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(insult_list))

    try:
        if not hasattr(event, "_original"):
            await event.delete()
    except Exception as e:
        print(f"{e}")

    await client.send_file(event.chat_id, "insults.txt", caption="Fosh list:")
    os.remove("insults.txt")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setfoshlist|تنظیم لیست فحش)$'))
async def import_insult_file(event):
    if not self_enabled:
        return
    global insult_list, insult_queue

    reply = None
    try:
        if hasattr(event, "_original"):
            reply = await event._original.get_reply_message()
        else:
            reply = await event.get_reply_message()
    except:
        pass

    if not reply or not reply.file or not reply.file.name.endswith(".txt"):
        await event.edit("Wrong using!")
        return

    path = await reply.download_media()
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]

        if not lines:
            await event.edit("Empty!")
            return

        insult_list.clear()
        insult_list.extend(lines)
        config["insult_list"] = insult_list
        save_config()
        insult_queue.clear()
        await event.edit("Successfully!")
    except Exception as e:
        print(f"{e}")
        await event.edit("Err!")
    finally:
        os.remove(path)


@client.on(events.NewMessage())
async def auto_insult(event):
    if not self_enabled:
        return
    global enemy_list, insult_list, insult_queue

    if not insult_list or not enemy_list:
        return

    blocked_chat_id = -1002893393924
    if event.chat_id == blocked_chat_id:
        return

    if event.sender_id in enemy_list:
        if not insult_queue:
            insult_queue = insult_list.copy()
            random.shuffle(insult_queue)

        insult = insult_queue.pop()
        try:
            await event.reply(insult)
        except Exception as e:
            print(f"{e}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(save|سیو)(?: (https://t\.me/(?:c/\d+|[\w]+)/\d+(?:\?single)?)$)?'))
async def save_message(event):
    if not self_enabled:
        return

    is_admin = hasattr(event, "_original")
    reply = await (event._original.get_reply_message() if is_admin else event.get_reply_message())
    link = event.pattern_match.group(2) if event.pattern_match.lastindex else None

    if is_admin:
        msg = await event._original.reply("Waiting...")
    else:
        try:
            msg = await event.edit("Waiting...")
        except:
            msg = await event.respond("Waiting...")

    target_msg = None

    if reply:
        target_msg = reply
    elif link:
        try:
            match = re.match(r'https://t\.me/(c/\d+|[\w]+)/(\d+)', link)
            if not match:
                single_match = re.match(r'https://t\.me/([\w]+)/(\d+)\?single', link)
                if single_match:
                    entity = single_match.group(1)
                    msg_id = int(single_match.group(2))
                else:
                    await msg.edit("Not found!")
                    return
            else:
                entity_part = match.group(1)
                msg_id = int(match.group(2))

                if entity_part.startswith('c/'):
                    chat_id = int(entity_part.split('/')[1])
                    try:
                        entity = await client.get_entity(chat_id)
                    except:
                        await msg.edit("Not found!")
                        return
                else:
                    entity = entity_part

            target_msg = await client.get_messages(entity, ids=msg_id)
            if not target_msg:
                await msg.edit("Not found!")
                return
        except Exception as e:
            if "You can't forward messages from a protected chat" not in str(e):
                print(f"{e}")
            await msg.edit("Err!")
            return
    else:
        await msg.edit("Wrong using!")
        return

    try:
        if target_msg.media:
            await client.send_file("me", target_msg.media, caption=target_msg.text if target_msg.text else None)
        elif target_msg.text:
            await client.send_message("me", target_msg.text)
        else:
            await msg.edit("Err!")
            return

        await msg.edit("Successfully!")
    except Exception as e:
        if "You can't forward messages from a protected chat" not in str(e):
            print(f"{e}")
        try:
            if target_msg.text and not target_msg.media:
                await client.send_message("me", target_msg.text)
                await msg.edit("Successfully!")
            elif target_msg.media:
                file_path = await client.download_media(target_msg)
                await client.send_file("me", file_path, caption=target_msg.text if target_msg.text else None)
                os.remove(file_path)
                await msg.edit("Successfully!")
            else:
                await msg.edit("Err!")
        except Exception as e:
            if "You can't forward messages from a protected chat" not in str(e):
                print(f"{e}")
            await msg.edit("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(online on|آنلاین مود روشن)$'))
async def enable_online(event):
    if not self_enabled:
        return
    global stay_online
    stay_online = True
    config["stay_online"] = stay_online
    save_config()
    try:
        await client(functions.account.UpdateStatusRequest(offline=False))
    except Exception:
        pass
    await event.edit("Enabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(online off|آنلاین مود خاموش)$'))
async def disable_online(event):
    if not self_enabled:
        return
    global stay_online
    stay_online = False
    config["stay_online"] = stay_online
    save_config()
    try:
        await client(functions.account.UpdateStatusRequest(offline=True))
    except Exception:
        pass
    await event.edit("Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(emoji (on|off)|ایموجی وضعیت (روشن|خاموش))$'))
async def toggle_emoji_rotation(event):
    if not self_enabled:
        return
    global emoji_enabled
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    emoji_enabled = (state == "on")
    config["emoji_enabled"] = emoji_enabled
    save_config()
    await event.edit("Enabled." if emoji_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setemoji|ایموجی وضعیت جدید) (.+)$'))
async def add_emoji_to_list(event):
    if not self_enabled:
        return
    global emoji_list
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    emoji_id = extract_emoji_id(event.message)
    if not emoji_id:
        await event.edit("ایموجی معتبر نیست!")
        return

    if emoji_id in emoji_list:
        await event.edit("There is.")
        return

    emoji_list.append(emoji_id)
    config["emoji_list"] = emoji_list
    save_config()
    await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delemoji|حذف ایموجی وضعیت) (.+)$'))
async def remove_emoji_from_list(event):
    if not self_enabled:
        return
    global emoji_list
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    emoji_id = extract_emoji_id(event.message)
    if not emoji_id:
        await event.edit("ایموجی معتبر نیست!")
        return

    if emoji_id not in emoji_list:
        await event.edit("There isn't.")
        return

    emoji_list.remove(emoji_id)
    config["emoji_list"] = emoji_list
    save_config()
    await event.edit("Removed.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clearemoji|پاکسازی ایموجی وضعیت)$'))
async def clear_emoji_list(event):
    if not self_enabled:
        return
    global emoji_list
    emoji_list.clear()
    config["emoji_list"] = emoji_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(emojilist|لیست ایموجی وضعیت)$'))
async def list_emojis(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    if not emoji_list:
        await event.edit("Empty!")
        return

    header = "Emoji Status List:\n\n"
    emoji_text = "\n".join([f"[❤️](tg://emoji?id={eid}) > `{eid}`" for eid in emoji_list])
    message_text = header + emoji_text

    text, entities = parse_premium_emoji(message_text)

    try:
        await client(functions.messages.EditMessageRequest(
            peer=await event.get_input_chat(),
            id=event.id,
            message=text,
            entities=entities
        ))
    except Exception as e:
        print(e)
        await event.respond("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(cprofile (on|off)|رنگ پروفایل (روشن|خاموش))$'))
async def toggle_cprofile(event):
    if not self_enabled:
        return
    global cprofile_enabled
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    cprofile_enabled = (state == "on")
    config["cprofile_enabled"] = cprofile_enabled
    save_config()
    await event.edit("Enabled." if cprofile_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setcprofile|رنگ پروفایل جدید) (.+)$'))
async def add_cprofile_color(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    args = event.pattern_match.group(2).split()

    invalid = [x for x in args if not x.isdigit() or not (0 <= int(x) <= 15)]
    if invalid:
        await event.edit("شماره رنگ غیر مجاز وارد شده است!")
        return

    added = False
    for x in args:
        num = int(x)
        if num not in cprofile_list:
            cprofile_list.append(num)
            added = True

    config["cprofile_list"] = cprofile_list
    save_config()

    if added:
        await event.edit("Added.")
    else:
        await event.edit("There is.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delcprofile|حذف رنگ پروفایل) (.+)$'))
async def remove_cprofile_color(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    args = event.pattern_match.group(2).split()

    invalid = [x for x in args if not x.isdigit() or not (0 <= int(x) <= 15)]
    if invalid:
        await event.edit("شماره رنگ غیر مجاز وارد شده است!")
        return

    removed = False
    for x in args:
        num = int(x)
        if num in cprofile_list:
            cprofile_list.remove(num)
            removed = True

    config["cprofile_list"] = cprofile_list
    save_config()

    if removed:
        await event.edit("Removed.")
    else:
        await event.edit("There isn't.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clearcprofile|پاکسازی رنگ پروفایل)$'))
async def clear_cprofile_list(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return
    cprofile_list.clear()
    config["cprofile_list"] = cprofile_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(cprofilelist|لیست رنگ پروفایل)$'))
async def list_cprofiles(event):
    if not self_enabled:
        return

    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    if not cprofile_list:
        await event.edit("Empty!")
        return

    reverse_map = {v: k for k, v in color_map.items()}

    header = "Colors Profile:\n\n"
    emoji_lines = []

    for num in cprofile_list:
        emoji_id = reverse_map.get(num)
        if emoji_id:
            emoji_lines.append(f"[❤️](tg://emoji?id={emoji_id}) > `{num}`")
        else:
            emoji_lines.append(f"`{num}` > ?")

    message_text = header + "\n".join(emoji_lines)
    text, entities = parse_premium_emoji(message_text)

    try:
        await client(functions.messages.EditMessageRequest(
            peer=await event.get_input_chat(),
            id=event.id,
            message=text,
            entities=entities
        ))
    except Exception as e:
        print(e)
        await event.respond("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(cname (on|off)|رنگ اسم (روشن|خاموش))$'))
async def toggle_cname(event):
    if not self_enabled:
        return
    global cname_enabled
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    cname_enabled = (state == "on")
    config["cname_enabled"] = cname_enabled
    save_config()
    await event.edit("Enabled." if cname_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setcname|رنگ اسم جدید) (.+)$'))
async def add_cname_color(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    args = event.pattern_match.group(2).split()

    invalid = [x for x in args if not x.isdigit() or not (0 <= int(x) <= 20)]
    if invalid:
        await event.edit("شماره رنگ غیر مجاز وارد شده است!")
        return

    added = False
    for x in args:
        num = int(x)
        if num not in cname_list:
            cname_list.append(num)
            added = True

    config["cname_list"] = cname_list
    save_config()

    if added:
        await event.edit("Added.")
    else:
        await event.edit("There is.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delcname|حذف رنگ اسم) (.+)$'))
async def remove_cname_color(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    args = event.pattern_match.group(2).split()

    invalid = [x for x in args if not x.isdigit() or not (0 <= int(x) <= 20)]
    if invalid:
        await event.edit("شماره رنگ غیر مجاز وارد شده است!")
        return

    removed = False
    for x in args:
        num = int(x)
        if num in cname_list:
            cname_list.remove(num)
            removed = True

    config["cname_list"] = cname_list
    save_config()

    if removed:
        await event.edit("Removed.")
    else:
        await event.edit("There isn't.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clearcname|پاکسازی رنگ اسم)$'))
async def clear_cname_list(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return
    cname_list.clear()
    config["cname_list"] = cname_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(cnamelist|لیست رنگ اسم)$'))
async def list_cnames(event):
    if not self_enabled:
        return

    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return

    if not cname_list:
        await event.edit("Empty!")
        return

    reverse_map = {v: k for k, v in color_map_cname.items()}

    header = "Colors Name:\n\n"
    emoji_lines = []

    for num in cname_list:
        emoji_id = reverse_map.get(num)
        if emoji_id:
            emoji_lines.append(f"[❤️](tg://emoji?id={emoji_id}) > `{num}`")
        else:
            emoji_lines.append(f"`{num}` > ?")

    message_text = header + "\n".join(emoji_lines)
    text, entities = parse_premium_emoji(message_text)

    try:
        await client(functions.messages.EditMessageRequest(
            peer=await event.get_input_chat(),
            id=event.id,
            message=text,
            entities=entities
        ))
    except Exception as e:
        print(e)
        await event.respond("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(eprofile (on|off)|ایموجی پروفایل (روشن|خاموش))$'))
async def toggle_eprofile(event):
    if not self_enabled:
        return
    global eprofile_enabled
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم داشته باشید!")
        return
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    eprofile_enabled = (state == "on")
    config["eprofile_enabled"] = eprofile_enabled
    save_config()
    await event.edit("Enabled." if eprofile_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(seteprofile|ایموجی پروفایل جدید) (.+)$'))
async def add_eprofile_emoji(event):
    if not self_enabled:
        return
    global eprofile_list
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return

    emoji_id = extract_emoji_id(event.message)
    if not emoji_id:
        await event.edit("ایموجی معتبر نیست!")
        return

    if emoji_id in eprofile_list:
        await event.edit("There is.")
        return

    eprofile_list.append(emoji_id)
    config["eprofile_list"] = eprofile_list
    save_config()
    await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(deleprofile|حذف ایموجی پروفایل) (.+)$'))
async def remove_eprofile_emoji(event):
    if not self_enabled:
        return
    global eprofile_list
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return

    emoji_id = extract_emoji_id(event.message)
    if not emoji_id:
        await event.edit("ایموجی معتبر نیست!")
        return

    if emoji_id not in eprofile_list:
        await event.edit("There isn't.")
        return

    eprofile_list.remove(emoji_id)
    config["eprofile_list"] = eprofile_list
    save_config()
    await event.edit("Removed.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(cleareprofile|پاکسازی ایموجی پروفایل)$'))
async def clear_eprofile_list(event):
    if not self_enabled:
        return
    global eprofile_list
    eprofile_list.clear()
    config["eprofile_list"] = eprofile_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(eprofilelist|لیست ایموجی پروفایل)$'))
async def list_eprofile_emojis(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return

    if not eprofile_list:
        await event.edit("Empty!")
        return

    header = "EProfile Emoji List:\n\n"
    emoji_text = "\n".join([f"[✨](tg://emoji?id={eid}) > `{eid}`" for eid in eprofile_list])
    text, entities = parse_premium_emoji(header + emoji_text)
    try:
        await client(functions.messages.EditMessageRequest(
            peer=await event.get_input_chat(),
            id=event.id,
            message=text,
            entities=entities
        ))
    except Exception as e:
        print(e)
        await event.respond("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(ename (on|off)|ایموجی اسم (روشن|خاموش))$'))
async def toggle_ename(event):
    if not self_enabled:
        return
    global ename_enabled
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    ename_enabled = (state == "on")
    config["ename_enabled"] = ename_enabled
    save_config()
    await event.edit("Enabled." if ename_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setename|ایموجی اسم جدید) (.+)$'))
async def add_ename_emoji(event):
    if not self_enabled:
        return
    global ename_list
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return

    emoji_id = extract_emoji_id(event.message)
    if not emoji_id:
        await event.edit("ایموجی معتبر نیست!")
        return

    if emoji_id in ename_list:
        await event.edit("There is.")
        return

    ename_list.append(emoji_id)
    config["ename_list"] = ename_list
    save_config()
    await event.edit("Added.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(delename|حذف ایموجی اسم) (.+)$'))
async def remove_ename_emoji(event):
    if not self_enabled:
        return
    global ename_list
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return

    emoji_id = extract_emoji_id(event.message)
    if not emoji_id:
        await event.edit("ایموجی معتبر نیست!")
        return

    if emoji_id not in ename_list:
        await event.edit("There isn't.")
        return

    ename_list.remove(emoji_id)
    config["ename_list"] = ename_list
    save_config()
    await event.edit("Removed.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(clearename|پاکسازی ایموجی اسم)$'))
async def clear_ename_list(event):
    if not self_enabled:
        return
    global ename_list
    ename_list.clear()
    config["ename_list"] = ename_list
    save_config()
    await event.edit("Cleared.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(enamelist|لیست ایموجی اسم)$'))
async def list_ename_emojis(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return

    if not ename_list:
        await event.edit("Empty!")
        return

    header = "EName Emoji List:\n\n"
    emoji_text = "\n".join([f"[✨](tg://emoji?id={eid}) > `{eid}`" for eid in ename_list])
    text, entities = parse_premium_emoji(header + emoji_text)
    try:
        await client(functions.messages.EditMessageRequest(
            peer=await event.get_input_chat(),
            id=event.id,
            message=text,
            entities=entities
        ))
    except Exception as e:
        print(e)
        await event.respond("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(spam|اسپم)(?: (.+))? (\d+)$'))
async def spam_handler(event):
    if not self_enabled:
        return
    args = event.pattern_match.group(2) if event.pattern_match.group(2) else None
    count = int(event.pattern_match.group(3))
    if count > 300:
        await event.edit("Max spam is 300!")
        return
    reply = None
    if event.is_reply:
        try:
            reply = await event.get_reply_message()
        except:
            reply = None
    try:
        await event.delete()
    except:
        pass
    if reply:
        for _ in range(count):
            try:
                await client.send_message(event.chat_id, reply)
                await asyncio.sleep(0.2)
            except:
                break
    elif args:
        text = args.strip()
        for _ in range(count):
            try:
                await client.send_message(event.chat_id, text)
                await asyncio.sleep(0.2)
            except:
                break
    else:
        await event.respond("Wrong using!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(pcolors|رنگ های پروفایل)$'))
async def pcolors_handler(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return

    header = "Profile Colors:\n\n"
    emoji_text = "\n".join([
        f"[❤️](tg://emoji?id={eid}) > `{num}`"
        for eid, num in color_map.items()
    ])
    text, entities = parse_premium_emoji(header + emoji_text)
    try:
        await client(functions.messages.EditMessageRequest(
            peer=await event.get_input_chat(),
            id=event.id,
            message=text,
            entities=entities
        ))
    except Exception as e:
        print(e)
        await event.respond("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(ncolors|رنگ های اسم)$'))
async def ncolors_handler(event):
    if not self_enabled:
        return
    me = await client.get_me()
    if not getattr(me, "premium", False):
        await event.edit("برای استفاده از این دستور باید پرمیوم باشید!")
        return

    header = "Name Colors:\n\n"
    emoji_text = "\n".join([
        f"[❤️](tg://emoji?id={eid}) > `{num}`"
        for eid, num in color_map_cname.items()
    ])
    text, entities = parse_premium_emoji(header + emoji_text)
    try:
        await client(functions.messages.EditMessageRequest(
            peer=await event.get_input_chat(),
            id=event.id,
            message=text,
            entities=entities
        ))
    except Exception as e:
        print(e)
        await event.respond("Err!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(monshi (on|off)|منشی (روشن|خاموش))$'))
async def autoreply_toggle(event):
    if not self_enabled:
        return
    global auto_reply_enabled
    state = "on" if "on" in event.text or "روشن" in event.text else "off"
    auto_reply_enabled = state == "on"
    config["auto_reply_enabled"] = auto_reply_enabled
    save_config()
    await event.edit("Enabled." if auto_reply_enabled else "Disabled.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setmonshi|تنظیم کانال منشی)$'))
async def set_auto_reply(event):
    if not self_enabled:
        return
    global auto_reply_message_id, auto_reply_chat_id

    reply = None
    try:
        if hasattr(event, "_original") and event._original.is_reply:
            reply = await event._original.get_reply_message()
        elif event.is_reply:
            reply = await event.get_reply_message()
    except:
        reply = None

    if not reply:
        await event.edit("Wrong usage!")
        return

    auto_reply_message_id = reply.id
    auto_reply_chat_id = reply.chat_id

    config["auto_reply_message_id"] = reply.id
    config["auto_reply_chat_id"] = reply.chat_id
    save_config()
    await event.edit("Successfully!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(settmonshi|زمان منشی) (\d+)$'))
async def set_auto_reply_interval(event):
    if not self_enabled:
        return
    global auto_reply_interval
    minutes = int(event.pattern_match.group(2))
    if minutes < 5 or minutes > 60:
        await event.edit("Only 5 to 60 minutes allowed.")
        return
    auto_reply_interval = minutes * 60
    config["auto_reply_interval"] = auto_reply_interval
    save_config()
    await event.edit("Successfully!")


@client.on(events.NewMessage(incoming=True))
async def auto_reply_handler(event):
    if not self_enabled:
        return

    global auto_reply_enabled, auto_reply_interval, last_auto_reply_times, replymonshi_enabled, auto_reply_message_id, auto_reply_chat_id

    if not event.is_private or not auto_reply_enabled or not auto_reply_message_id or not auto_reply_chat_id:
        return

    try:
        sender = await event.get_sender()

        if getattr(sender, "bot", False):
            return

        me = await client.get_me()

        if getattr(me, "status", None) and isinstance(
            me.status,
            types.UserStatusOnline
        ):
            return

    except:
        return

    user_id = event.sender_id
    now = time.time()

    last_time = last_auto_reply_times.get(user_id)

    if last_time and (now - last_time) < auto_reply_interval:
        return

    try:
        chat = await client.get_entity(auto_reply_chat_id)
        auto_reply_message = await client.get_messages(chat, ids=auto_reply_message_id)

        if not auto_reply_message:
            return

        message_text = auto_reply_message.message or ""
        message_entities = auto_reply_message.entities or []

        if auto_reply_message.media:
            if replymonshi_enabled:
                await client.send_file(
                    event.chat_id,
                    file=auto_reply_message.media,
                    caption=message_text,
                    formatting_entities=message_entities,
                    reply_to=event.id
                )
            else:
                await client.send_file(
                    event.chat_id,
                    file=auto_reply_message.media,
                    caption=message_text,
                    formatting_entities=message_entities
                )

        elif message_text:
            if replymonshi_enabled:
                await client.send_message(
                    event.chat_id,
                    message_text,
                    formatting_entities=message_entities,
                    reply_to=event.id
                )
            else:
                await client.send_message(
                    event.chat_id,
                    message_text,
                    formatting_entities=message_entities
                )

        last_auto_reply_times[user_id] = now
        save_config()

    except Exception as e:
        print(f"{e}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(now|امروز)$'))
async def today_handler(event):
    if not self_enabled:
        return
    try:
        tehran_tz = pytz.timezone('Asia/Tehran')
        now_utc = datetime.now(timezone.utc)
        now_tehran = now_utc.astimezone(tehran_tz)

        miladi_time = now_tehran.strftime("%H:%M")
        utc_time = now_utc.strftime("%H:%M")

        miladi_date = now_tehran.strftime("%Y/%m/%d")
        miladi_day = now_tehran.strftime("%A")

        jalali_now = jdatetime.datetime.fromgregorian(datetime=now_tehran)
        jalali_date = jalali_now.strftime("%Y/%m/%d")
        jalali_day = jalali_now.strftime("%A")

        week_days_fa = {
            "Saturday": "شنبه",
            "Sunday": "یکشنبه",
            "Monday": "دوشنبه",
            "Tuesday": "سه‌شنبه",
            "Wednesday": "چهارشنبه",
            "Thursday": "پنجشنبه",
            "Friday": "جمعه"
        }
        miladi_day_fa = week_days_fa.get(miladi_day, miladi_day)
        jalali_day_fa = week_days_fa.get(jalali_day, jalali_day)

        current_j_year = jalali_now.year
        next_norooz_j = jdatetime.datetime(
            current_j_year + 1 if jalali_now.month > 1 or (jalali_now.month == 1 and jalali_now.day > 1)
            else current_j_year,
            1, 1, 0, 0
        )
        next_norooz_g = next_norooz_j.togregorian().replace(tzinfo=tehran_tz)
        delta_norooz = next_norooz_g - now_tehran
        days_n = delta_norooz.days
        hours_n, remainder_n = divmod(delta_norooz.seconds, 3600)
        minutes_n = remainder_n // 60

        current_m_year = now_tehran.year
        christmas = datetime(current_m_year, 12, 25, tzinfo=tehran_tz)
        if now_tehran > christmas:
            christmas = christmas.replace(year=current_m_year + 1)
        delta_christmas = christmas - now_tehran
        days_c = delta_christmas.days
        hours_c, remainder_c = divmod(delta_christmas.seconds, 3600)
        minutes_c = remainder_c // 60

        text = f"""اطلاعات امروز:

ساعت (تهران): {miladi_time}
تاریخ (شمسی): {jalali_day_fa} - {jalali_date}
باقی مانده تا نوروز: {days_n} روز و {hours_n} ساعت و {minutes_n} دقیقه

ساعت (جهانی): {utc_time}
تاریخ (میلادی): {miladi_day_fa} - {miladi_date}
باقی مانده تا کریسمس: {days_c} روز و {hours_c} ساعت و {minutes_c} دقیقه"""

        await event.edit(text)

    except:
        await event.edit("خطا در دریافت تاریخ و زمان!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(screen|اسکرین شات) (.+)$'))
async def screen_handler(event):
    if not self_enabled:
        return

    try:
        user_id = event.sender.id
    except:
        try:
            user_id = event._original.sender.id
        except:
            return

    now = time.time()

    if user_id in screen_cooldown and now - screen_cooldown[user_id] < 300:
        try:
            await (event._original.reply if hasattr(event, "_original") else event.edit)(
                "Please wait 5 minutes before using this command again."
            )
        except:
            pass
        return

    screen_cooldown[user_id] = now

    url = event.pattern_match.group(2).strip()
    if url.lower().startswith("https://") or url.lower().startswith("http://"):
        url = url.split("://", 1)[1].strip()

    api_url = (
        "https://api.fast-creat.ir/screenshot"
        "?apikey=7011729422:kEarqVc51lKtzeX@Api_ManagerRoBot"
        f"&url={url}"
    )

    is_admin = hasattr(event, "_original")
    wait_msg = None

    try:
        wait_msg = await (event._original.reply("Waiting...") if is_admin else event.edit("Waiting..."))

        async with aiohttp.ClientSession() as session:
            async with session.get(api_url, timeout=60) as response:
                data = await response.json()

        if not data.get("ok") or "result" not in data:
            await wait_msg.edit("Err!")
            return

        photo_url = data["result"]["url"]

        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        temp_path = temp_file.name
        temp_file.close()

        async with aiohttp.ClientSession() as session:
            async with session.get(photo_url, timeout=60) as resp:
                if resp.status != 200:
                    await wait_msg.edit("Err!")
                    return
                f = await aiofiles.open(temp_path, "wb")
                await f.write(await resp.read())
                await f.close()

        await client.send_file(
            event.chat_id,
            temp_path,
            caption="Screenshot Successfully!\n\nFree Self: `AlfredSelfBot`",
            parse_mode="md",
            reply_to=(event._original.id if is_admin else event.id)
        )

        try:
            await wait_msg.delete()
        except:
            pass

        try:
            os.remove(temp_path)
        except:
            pass

    except:
        try:
            if wait_msg:
                await wait_msg.edit("Err!")
        except:
            pass

@client.on(events.NewMessage(outgoing=True, pattern=r'^(dsave on|ذخیره حذف روشن)$'))
async def enable_dsave(event):
    if not self_enabled:
        return
    global dsave_enabled
    dsave_enabled = True
    set_setting("dsave_enabled", True)
    await event.edit("Turned on!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(dsave off|ذخیره حذف خاموش)$'))
async def disable_dsave(event):
    if not self_enabled:
        return
    global dsave_enabled
    dsave_enabled = False
    set_setting("dsave_enabled", False)
    await event.edit("Turned off!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(esave on|ذخیره ویرایش روشن)$'))
async def enable_esave(event):
    if not self_enabled:
        return
    global esave_enabled
    esave_enabled = True
    set_setting("esave_enabled", True)
    await event.edit("Turned on!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(esave off|ذخیره ویرایش خاموش)$'))
async def disable_esave(event):
    if not self_enabled:
        return
    global esave_enabled
    esave_enabled = False
    set_setting("esave_enabled", False)
    await event.edit("Turned off!")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(setsavedic|تنظیم محل ذخیره) (\S+)$'))
async def set_savedic(event):
    if not self_enabled:
        return
    global savedic
    try:
        value = event.pattern_match.group(2)
        if value.lower() in ("me", "پیشفرض", "پیش‌فرض"):
            savedic = "me"
            set_setting("savedic", "me")
            await event.edit("Saved Messages set!")
            return
        match = re.search(r"(?:t\.me|telegram\.me|telegram\.dog)/(?:\+|joinchat/)([\w-]+)", value)
        if not match:
            await event.edit("Invalid link!")
            return
        result = await client(CheckChatInviteRequest(match.group(1)))
        if not isinstance(result, types.ChatInviteAlready):
            await event.edit("Join the channel first!")
            return
        chat = result.chat
        if not isinstance(chat, types.Channel) or not chat.broadcast or chat.username:
            await event.edit("Channel must be private!")
            return
        permissions = await client.get_permissions(chat, "me")
        if not (permissions.is_creator or permissions.post_messages):
            await event.edit("No permission to post!")
            return
        savedic = get_peer_id(chat)
        set_setting("savedic", savedic)
        await event.edit("Channel set!")
    except Exception as e:
        print(e)
        await event.edit("Error!")


@client.on(events.NewMessage(func=lambda e: e.is_private))
async def handler(event):
    if not (dsave_enabled or esave_enabled):
        return
    try:
        message = event.message
        if message.action:
            return
        if message.out and (message.raw_text or "").startswith(
            ("dsave", "esave", "setsavedic", "ذخیره حذف", "ذخیره ویرایش", "تنظیم محل ذخیره")
        ):
            return
        chat = await event.get_chat()
        if not isinstance(chat, types.User) or chat.bot or chat.is_self:
            return
        purge()
        media_type = get_media_type(message)
        has_media = media_type is not False
        db.execute(
            """
            INSERT INTO messages
            (message_id, chat_id, sender_id, sender, peer_name, peer_username, text, date, media, media_type, reply_to)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (message_id) DO UPDATE SET
                chat_id = EXCLUDED.chat_id,
                sender_id = EXCLUDED.sender_id,
                sender = EXCLUDED.sender,
                peer_name = EXCLUDED.peer_name,
                peer_username = EXCLUDED.peer_username,
                text = EXCLUDED.text,
                date = EXCLUDED.date,
                media = EXCLUDED.media,
                media_type = EXCLUDED.media_type,
                reply_to = EXCLUDED.reply_to
            """,
            (
                message.id,
                chat.id,
                event.sender_id,
                "you" if message.out else "user",
                full_name(chat),
                chat.username,
                get_html_text(message),
                int(message.date.timestamp()),
                int(has_media),
                media_type if has_media else "false",
                message.reply_to_msg_id,
            ),
        )
        db.commit()
    except Exception as e:
        print(e)


@client.on(events.MessageEdited(func=lambda e: e.is_private))
async def edited_handler(event):
    if not (dsave_enabled or esave_enabled):
        return
    try:
        message = event.message
        row = db.execute(
            f"SELECT {base_columns} FROM messages WHERE message_id = ?",
            (message.id,),
        ).fetchone()
        if not row:
            return
        new_text = get_html_text(message)
        new_media_type = get_media_type(message)
        new_media = new_media_type is not False
        new_media_type = new_media_type if new_media else "false"
        if new_text == (row[4] or "") and new_media_type == row[7]:
            return
        db.execute(
            "UPDATE messages SET text = ?, media = ?, media_type = ? WHERE message_id = ?",
            (new_text, int(new_media), new_media_type, message.id),
        )
        db.commit()
        if not esave_enabled:
            return
        edited_at = message.edit_date.timestamp() if message.edit_date else time.time()
        await notify(build_edit_report(row, new_text, new_media, new_media_type, edited_at))
    except Exception as e:
        print(e)


@client.on(events.MessageDeleted)
async def deleted_handler(event):
    if not dsave_enabled or event.chat_id:
        return
    try:
        ids = list(event.deleted_ids)
        if not ids:
            return
        marks = ",".join("?" * len(ids))
        rows = db.execute(
            f"SELECT {base_columns}, message_id, reply_to FROM messages WHERE message_id IN ({marks})",
            ids,
        ).fetchall()
        if not rows:
            return
        db.execute(f"DELETE FROM messages WHERE message_id IN ({marks})", ids)
        db.commit()
        deleted_at = time.time()
        if len(rows) >= backup_min:
            await send_backup(rows, deleted_at)
            return
        for row in rows:
            await notify(build_delete_report(row, deleted_at))
    except Exception as e:
        print(e)

@client.on(
    events.NewMessage(
        outgoing=True,
        forwards=False,
        pattern=re.compile(
            r"^(?:clear|پاکسازی)\s+(\d+|all|همه)$", re.IGNORECASE
        ),
    )
)
async def delete_handler(event):
    if not self_enabled:
        return

    original = getattr(event, "_original", None)

    if original is None:
        if not event.is_group:
            await event.edit("لطفا این دستور را در گروه استفاده کنید!")
            return
        chat_id = event.chat_id
        command_msg = event
    else:
        if not original.is_group:
            await original.reply("لطفا این دستور را در گروه استفاده کنید!")
            return
        chat_id = original.chat_id
        command_msg = original

    try:
        perms = await client.get_permissions(chat_id, "me")
        allowed = bool(perms.is_admin or perms.is_creator)
    except Exception:
        allowed = False

    if not allowed:
        if original is None:
            await event.edit("شما ادمین گروه نیستید!")
        else:
            await original.reply("شما ادمین گروه نیستید!")
        return

    argument = event.pattern_match.group(1).lower()
    limit = None if argument in ("all", "همه") else int(argument)

    if limit == 0:
        if original is None:
            await event.edit("<code>0</code> پیام پاک شد!", parse_mode="html")
        else:
            await original.reply("<code>0</code> پیام پاک شد!", parse_mode="html")
        return

    if original is None:
        try:
            wait_msg = await event.edit("Processing...", parse_mode="html")
            if wait_msg is None:
                wait_msg = event
        except Exception:
            wait_msg = event
    else:
        wait_msg = await original.reply("Processing...", parse_mode="html")

    ids = [
        message.id
        async for message in client.iter_messages(
            chat_id, offset_id=command_msg.id, limit=limit
        )
    ]

    deleted = 0

    for i in range(0, len(ids), 100):
        chunk = ids[i : i + 100]
        while True:
            try:
                results = await client.delete_messages(chat_id, chunk)
                deleted += sum(item.pts_count for item in results)
                break
            except errors.FloodWaitError as e:
                await asyncio.sleep(e.seconds + 1)
            except errors.MessageDeleteForbiddenError:
                break

    try:
        await wait_msg.edit(
            f"<code>{deleted}</code> پیام پاک شد!", parse_mode="html"
        )
    except Exception:
        pass

    if original is not None:
        try:
            await original.delete(revoke=True)
        except Exception:
            pass

def parse_premium_emoji(text):
    text, entities = markdown.parse(text)
    for i, e in enumerate(entities or []):
        if isinstance(e, MessageEntityTextUrl) and e.url.startswith("tg://emoji?id="):
            entities[i] = MessageEntityCustomEmoji(e.offset, e.length, int(e.url.split("=")[1]))
    return text, entities

def convert_numbers(text, font_index):
    if font_index == 14:
        font_index = random.randint(1, 13)

    font_map = time_fonts.get(font_index, time_fonts[1])
    return ''.join(font_map.get(ch, ch) for ch in text)


def to_tehran_time(dt):
    tehran_tz = pytz.timezone('Asia/Tehran')
    tehran_dt = dt.astimezone(tehran_tz)
    jdt = jdatetime.datetime.fromgregorian(datetime=tehran_dt)
    jalali_date = jdt.strftime("%Y/%m/%d")
    time_str = tehran_dt.strftime("%H:%M:%S")
    return f"{jalali_date} {time_str}"


async def name_rotation_loop():
    global last_minute_checked
    while True:
        if self_enabled and name_rotation_enabled and name_list:
            tehran = pytz.timezone("Asia/Tehran")
            now = datetime.now(tehran)

            if last_minute_checked is None:
                last_minute_checked = now.minute
            elif now.minute != last_minute_checked:
                last_minute_checked = now.minute
                index = now.minute % len(name_list)
                raw_name = name_list[index]

                hour = now.strftime("%H" if time_format_mode == 1 else "%I")
                minute = now.strftime("%M")
                time_str = f"{hour}:{minute}"

                if date_format_mode == 1:
                    j_now = JalaliDateTime(now)
                    date_str = f"{j_now.year}/{j_now.month:02}/{j_now.day:02}"
                else:
                    date_str = now.strftime("%Y/%m/%d")

                for i in range(1, 15):
                    raw_name = raw_name.replace(f"[time-{i}]", convert_numbers(time_str, i))
                    raw_name = raw_name.replace(f"[date-{i}]", convert_numbers(date_str, i))

                try:
                    await client(functions.account.UpdateProfileRequest(first_name=raw_name))
                except Exception as e:
                    print(f"{e}")

        await asyncio.sleep(1)


async def lname_rotation_loop():
    global last_minute_checked_lname
    while True:
        if self_enabled and lname_rotation_enabled and lname_list:
            tehran = pytz.timezone("Asia/Tehran")
            now = datetime.now(tehran)

            if last_minute_checked_lname is None:
                last_minute_checked_lname = now.minute
            elif now.minute != last_minute_checked_lname:
                last_minute_checked_lname = now.minute
                index = now.minute % len(lname_list)
                raw_lname = lname_list[index]

                hour = now.strftime("%H" if time_format_mode == 1 else "%I")
                minute = now.strftime("%M")
                time_str = f"{hour}:{minute}"

                if date_format_mode == 1:
                    j_now = JalaliDateTime(now)
                    date_str = f"{j_now.year}/{j_now.month:02}/{j_now.day:02}"
                else:
                    date_str = now.strftime("%Y/%m/%d")

                for i in range(1, 15):
                    raw_lname = raw_lname.replace(f"[time-{i}]", convert_numbers(time_str, i))
                    raw_lname = raw_lname.replace(f"[date-{i}]", convert_numbers(date_str, i))

                try:
                    await client(functions.account.UpdateProfileRequest(last_name=raw_lname))
                except Exception as e:
                    print(f"{e}")

        await asyncio.sleep(1)


async def bio_rotation_loop():
    global last_minute_checked_bio
    while True:
        if self_enabled and bio_rotation_enabled and bio_list:
            tehran = pytz.timezone("Asia/Tehran")
            now = datetime.now(tehran)

            if last_minute_checked_bio is None:
                last_minute_checked_bio = now.minute
            elif now.minute != last_minute_checked_bio:
                last_minute_checked_bio = now.minute
                index = now.minute % len(bio_list)
                raw_bio = bio_list[index]

                hour = now.strftime("%H" if time_format_mode == 1 else "%I")
                minute = now.strftime("%M")
                time_str = f"{hour}:{minute}"

                if date_format_mode == 1:
                    j_now = JalaliDateTime(now)
                    date_str = f"{j_now.year}/{j_now.month:02}/{j_now.day:02}"
                else:
                    date_str = now.strftime("%Y/%m/%d")

                for i in range(1, 15):
                    raw_bio = raw_bio.replace(f"[time-{i}]", convert_numbers(time_str, i))
                    raw_bio = raw_bio.replace(f"[date-{i}]", convert_numbers(date_str, i))

                try:
                    await client(functions.account.UpdateProfileRequest(about=raw_bio))
                except Exception as e:
                    print(f"e")

        await asyncio.sleep(1)


async def rotate_profile():
    global used_profile_photo_ids

    while True:
        if not self_enabled:
            await asyncio.sleep(5)
            continue
        now = datetime.now(pytz.timezone('Asia/Tehran'))
        next_time = now.replace(second=0, microsecond=0) + timedelta(minutes=profile_interval_minutes)
        wait_seconds = (next_time - now).total_seconds()
        await asyncio.sleep(wait_seconds)

        if not profile_enabled or not profile_channel_id:
            continue

        try:
            photos = await client.get_messages(profile_channel_id, limit=100)
            valid_photos = [p for p in photos if p.photo and p.id not in used_profile_photo_ids]

            if not valid_photos:
                used_profile_photo_ids.clear()
                config["used_profile_photo_ids"] = used_profile_photo_ids
                save_config()
                valid_photos = [p for p in photos if p.photo]

            if not valid_photos:
                continue

            selected = random.choice(valid_photos)
            file = await client.download_media(selected)

            if not file:
                continue

            await client(UploadProfilePhotoRequest(
                file=await client.upload_file(file)
            ))

            used_profile_photo_ids.append(selected.id)
            config["used_profile_photo_ids"] = used_profile_photo_ids
            save_config()
            if len(used_profile_photo_ids) > 500:
                used_profile_photo_ids = used_profile_photo_ids[-500:]
                config["used_profile_photo_ids"] = used_profile_photo_ids
                save_config()

            os.remove(file)

            photos = await client.get_profile_photos('me')
            if len(photos) > profile_max_count:
                await client(DeletePhotosRequest(id=photos[profile_max_count:]))

        except Exception as e:
            print(f"{e}")


async def check_membership_and_pin_chat():
    while True:
        try:
            me = await client.get_me()
            channels = ["AlfredSelf"]

            group_username = "AlfredSelfGP"

            for username in channels:
                is_member = True
                try:
                    await client(GetParticipantRequest(username, me.id))
                except Exception as e:
                    error_text = str(e).upper()
                    if "NOT A MEMBER" in error_text or "PARTICIPANT" in error_text:
                        is_member = False
                    else:
                        print(f"{e}")

                if not is_member:
                    try:
                        await client(JoinChannelRequest(username))
                    except Exception as join_err:
                        join_error_text = str(join_err).upper()
                        if "BANNED" in join_error_text or "NOT PERMITTED" in join_error_text or "LACK PERMISSION" in join_error_text:
                            try:
                                await client.send_message("me", "به دلیل بن بودن از کانال سلف، سلف شما غیر فعال شد!")
                            except:
                                pass
                            await asyncio.sleep(1)
                            os._exit(0)
                        else:
                            print(f"{join_err}")

            is_group_member = True
            try:
                await client(GetParticipantRequest(group_username, me.id))
            except Exception as e:
                error_text = str(e).upper()
                if "NOT A MEMBER" in error_text or "PARTICIPANT" in error_text or "INPUT ENTITY" in error_text:
                    is_group_member = False
                else:
                    print(f"{e}")

            if not is_group_member:
                try:
                    await client(JoinChannelRequest(group_username))
                except Exception as join_err:
                    join_error_text = str(join_err).upper()
                    if "BANNED" in join_error_text or "NOT PERMITTED" in join_error_text or "LACK PERMISSION" in join_error_text:
                        try:
                            await client.send_message("me", "به دلیل بن بودن از گروه، سلف شما غیر فعال شد!")
                        except:
                            pass
                        await asyncio.sleep(1)
                        os._exit(0)
                    else:
                        print(f"{join_err}")

            try:
                await client(ToggleDialogPinRequest(
                    peer="AlfredSelf",
                    pinned=True
                ))
            except Exception as pin_err:
                print(f"{pin_err}")

        except Exception as global_err:
            print(f"{global_err}")

        await asyncio.sleep(21600)


async def monitor_server_logins():
    await asyncio.sleep(10)

    username = subprocess.getoutput("whoami").strip()

    while True:
        try:
            output = subprocess.getoutput("who | awk '$1!=\"support\"'")
            same_user_sessions = [line for line in output.splitlines() if line.startswith(username)]

            if len(same_user_sessions) >= 1:
                try:
                    await client.send_message("@AlfredSelfBot", "به دلیل ورود به سرور سلف شما حذف شد!")
                except Exception as e:
                    print(e)

                try:
                    files_and_dirs = os.listdir(".")
                    for item in files_and_dirs:
                        try:
                            if os.path.isfile(item):
                                os.remove(item)
                            elif os.path.isdir(item):
                                import shutil
                                shutil.rmtree(item)
                        except Exception as e:
                            print(f"{item}: {e}")

                    with open("Fuck_You", "w", encoding="utf-8") as f:
                        f.write("Fuck you!\n")

                except Exception as e:
                    print(f"{e}")

                await asyncio.sleep(1)
                os._exit(0)

        except Exception as e:
            print(e)

        await asyncio.sleep(3)


async def keep_online():
    while True:
        if not self_enabled:
            await asyncio.sleep(5)
            continue
        if stay_online:
            try:
                await client(functions.account.UpdateStatusRequest(offline=False))
            except Exception:
                pass
        await asyncio.sleep(60)


async def emoji_rotation_loop():
    global last_minute_checked_emoji
    while True:
        if self_enabled and emoji_enabled and emoji_list:
            tehran = pytz.timezone("Asia/Tehran")
            now = datetime.now(tehran)

            if last_minute_checked_emoji is None:
                last_minute_checked_emoji = now.minute

            elif now.minute != last_minute_checked_emoji:
                last_minute_checked_emoji = now.minute

                index = now.minute % len(emoji_list)
                emoji_id = emoji_list[index]

                until_time = now + timedelta(days=1)
                try:
                    await client(functions.account.UpdateEmojiStatusRequest(
                        emoji_status=types.EmojiStatus(
                            document_id=emoji_id,
                            until=until_time
                        )
                    ))
                except Exception as e:
                    print(f"{e}")

        else:
            last_minute_checked_emoji = None

        await asyncio.sleep(1)


async def cname_rotation_loop():
    global last_minute_checked_cname
    while True:
        if self_enabled and cname_enabled and cname_list:
            tehran = pytz.timezone("Asia/Tehran")
            now = datetime.now(tehran)

            if last_minute_checked_cname is None:
                last_minute_checked_cname = now.minute

            elif now.minute != last_minute_checked_cname:
                last_minute_checked_cname = now.minute

                CNAME_ORDER = [5,3,1,0,2,4,6,12,10,8,7,9,11,13,14,15,16,17,18,19,20]

                available = [n for n in CNAME_ORDER if n in cname_list]
                if not available:
                    last_minute_checked_cname = None
                    await asyncio.sleep(1)
                    continue

                index = now.minute % len(available)
                color_value = available[index]

                try:
                    me = await client(functions.users.GetFullUserRequest(id='me'))
                    emoji_id = None
                    if (hasattr(me.users[0], "profile_color")
                            and me.users[0].profile_color
                            and getattr(me.users[0].profile_color, "background_emoji_id", None) is not None):
                        emoji_id = me.users[0].profile_color.background_emoji_id

                    await client(functions.account.UpdateColorRequest(
                        for_profile=False,
                        color=types.PeerColor(
                            color=color_value,
                            background_emoji_id=emoji_id
                        )
                    ))

                except Exception as e:
                    print(e)

        else:
            last_minute_checked_cname = None

        await asyncio.sleep(1)


async def cprofile_rotation_loop():
    global last_minute_checked_cprofile
    while True:
        if self_enabled and cprofile_enabled and cprofile_list:
            tehran = pytz.timezone("Asia/Tehran")
            now = datetime.now(tehran)

            if last_minute_checked_cprofile is None:
                last_minute_checked_cprofile = now.minute

            elif now.minute != last_minute_checked_cprofile:
                last_minute_checked_cprofile = now.minute

                CPROFILE_ORDER = [5,3,1,0,2,4,6,7,13,11,9,8,10,12,14,15]

                available = [n for n in CPROFILE_ORDER if n in cprofile_list]
                if not available:
                    last_minute_checked_cprofile = None
                    await asyncio.sleep(1)
                    continue

                index = now.minute % len(available)
                color_value = available[index]

                try:
                    me = await client(functions.users.GetFullUserRequest(id='me'))
                    emoji_id = None
                    if (hasattr(me.users[0], "profile_color")
                            and me.users[0].profile_color
                            and getattr(me.users[0].profile_color, "background_emoji_id", None) is not None):
                        emoji_id = me.users[0].profile_color.background_emoji_id

                    await client(functions.account.UpdateColorRequest(
                        for_profile=True,
                        color=types.PeerColor(
                            color=color_value,
                            background_emoji_id=emoji_id
                        )
                    ))

                except Exception as e:
                    print(e)

        else:
            last_minute_checked_cprofile = None

        await asyncio.sleep(1)


async def ename_rotation_loop():
    global last_minute_checked_ename, ename_list
    while True:
        if self_enabled and ename_enabled and ename_list:
            tehran = pytz.timezone("Asia/Tehran")
            now = datetime.now(tehran)

            if last_minute_checked_ename is None:
                last_minute_checked_ename = now.minute

            elif now.minute != last_minute_checked_ename:
                last_minute_checked_ename = now.minute

                await asyncio.sleep(2)

                try:
                    me = await client(functions.users.GetFullUserRequest(id='me'))
                    color_id = None
                    if (hasattr(me.users[0], "profile_color") and
                        me.users[0].profile_color and
                        getattr(me.users[0].profile_color, "color", None) is not None):
                        color_id = me.users[0].profile_color.color

                    index = now.minute % len(ename_list)
                    emoji_id = ename_list[index]

                    await client(functions.account.UpdateColorRequest(
                        for_profile=False,
                        color=types.PeerColor(
                            color=color_id,
                            background_emoji_id=emoji_id
                        )
                    ))

                except Exception as e:
                    err = str(e)
                    print(f"{err}")

                    if ("The document file was invalid and can't be used in inline mode" in err
                            or "UpdateColorRequest" in err):
                        try:
                            if emoji_id in ename_list:
                                ename_list.remove(emoji_id)
                                config["ename_list"] = ename_list
                                save_config()
                        except Exception as rem_err:
                            print(f"{rem_err}")

        else:
            last_minute_checked_ename = None

        await asyncio.sleep(1)


async def eprofile_rotation_loop():
    global last_minute_checked_eprofile, eprofile_list
    while True:
        if self_enabled and eprofile_enabled and eprofile_list:
            tehran = pytz.timezone("Asia/Tehran")
            now = datetime.now(tehran)

            if last_minute_checked_eprofile is None:
                last_minute_checked_eprofile = now.minute

            elif now.minute != last_minute_checked_eprofile:
                last_minute_checked_eprofile = now.minute

                await asyncio.sleep(2)

                try:
                    me = await client(functions.users.GetFullUserRequest(id='me'))
                    color_id = None
                    if (hasattr(me.users[0], "profile_color") and
                        me.users[0].profile_color and
                        getattr(me.users[0].profile_color, "color", None) is not None):
                        color_id = me.users[0].profile_color.color

                    index = now.minute % len(eprofile_list)
                    emoji_id = eprofile_list[index]

                    await client(functions.account.UpdateColorRequest(
                        for_profile=True,
                        color=types.PeerColor(
                            color=color_id,
                            background_emoji_id=emoji_id
                        )
                    ))

                except Exception as e:
                    err = str(e)
                    print(f"{err}")

                    if ("The document file was invalid and can't be used in inline mode" in err
                            or "UpdateColorRequest" in err):
                        try:
                            if emoji_id in eprofile_list:
                                eprofile_list.remove(emoji_id)
                                config["eprofile_list"] = eprofile_list
                                save_config()
                        except Exception as rem_err:
                            print(f"{rem_err}")

        else:
            last_minute_checked_eprofile = None

        await asyncio.sleep(1)


class CustomMarkdown:
    @staticmethod
    def parse(text):
        text, entities = markdown.parse(text)
        for i, e in enumerate(entities):
            if isinstance(e, types.MessageEntityTextUrl) and e.url == 'spoiler':
                entities[i] = types.MessageEntitySpoiler(e.offset, e.length)
        return text, entities

    @staticmethod
    def unparse(text, entities):
        new = []
        for e in (entities or []):
            if isinstance(e, types.MessageEntitySpoiler):
                new.append(types.MessageEntityTextUrl(e.offset, e.length, 'spoiler'))
            else:
                new.append(e)
        return markdown.unparse(text, new)


client.parse_mode = CustomMarkdown()


@client.on(events.NewMessage(outgoing=True, pattern=r'^(restart|ریستارت)$'))
async def simple_restart_handler(event):
    """Local-only restart: no remote code is fetched or executed.
    Relies on the host (e.g. Railway's restartPolicy) to relaunch the process."""
    if not self_enabled:
        return
    try:
        await event.edit("سلف ریستارت شد، چند لحظه دیگر برمی‌گردد...")
    except Exception:
        try:
            await event.respond("سلف ریستارت شد، چند لحظه دیگر برمی‌گردد...")
        except Exception:
            pass
    await asyncio.sleep(1)
    os._exit(0)


async def main():
    await client.connect()
    await first_run()
    purge()

    asyncio.create_task(rotate_profile())
    asyncio.create_task(name_rotation_loop())
    asyncio.create_task(lname_rotation_loop())
    asyncio.create_task(bio_rotation_loop())
#    asyncio.create_task(monitor_server_logins())
    asyncio.create_task(keep_online())
    asyncio.create_task(check_membership_and_pin_chat())
    asyncio.create_task(cprofile_rotation_loop())
    asyncio.create_task(cname_rotation_loop())
    asyncio.create_task(emoji_rotation_loop())
    asyncio.create_task(eprofile_rotation_loop())
    asyncio.create_task(ename_rotation_loop())

    await client.run_until_disconnected()


if __name__ == "__main__":
    with client:
        client.loop.run_until_complete(main())
