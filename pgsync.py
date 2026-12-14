"""
همگام‌سازی فایل‌های json/txt پروژه با PostgreSQL (برای Railway که دیسکش موقتیه).
- موقع استارت: فایل‌ها از دیتابیس روی دیسک برگردونده می‌شن
- حین اجرا: هر چند ثانیه تغییرات به دیتابیس ذخیره می‌شن
"""
import os
import time
import hashlib
import threading

DATABASE_URL = os.environ.get("DATABASE_URL")

SYNC_FILES = [
    "data.json", "database.json", "list.json", "userbio.txt", "user.txt",
    "time.txt", "fontn.txt", "fontb.txt", "welcome_add_text.txt",
    "firstcommentmsg.txt", "send_time_text.txt", "anti_del_chat.txt",
    "anauto_list.txt", "emo.txt", "results.txt", "db.txt", "UPLOAD_AUDIO.txt",
    "messages.json", "crashes.json", "crash_state.json", "admins.json",
    "state_time.json", "sad_data.json", "muted_users.json", "enemy_state.json",
    "enemies.json", "enemy_s.json", "enemy.json", "unicode_font_config.json",
    "typing_state.json", "textemoji.json", "rprofile_config.json",
    "rname_state.json", "rname.json", "quote_mode.json", "panelbot.json",
    "moon_users.json", "moon_texts.json", "moon_texhts.json",
    "monshi_user_counts.json", "monshi_config.json", "join_lock.json",
    "coding_style.json", "text.json", "delete_m_state.json", "bot_state.json",
    "fucking.json",
]

_hashes = {}


def _conn():
    import psycopg2
    return psycopg2.connect(DATABASE_URL)


def _init():
    with _conn() as c, c.cursor() as cur:
        cur.execute(
            """CREATE TABLE IF NOT EXISTS bot_files (
                name TEXT PRIMARY KEY,
                content BYTEA NOT NULL,
                updated_at TIMESTAMPTZ DEFAULT now())"""
        )


def restore():
    """بازگردانی فایل‌ها از دیتابیس به دیسک."""
    if not DATABASE_URL:
        print("[pgsync] DATABASE_URL تنظیم نشده؛ ذخیره در دیتابیس غیرفعاله")
        return False
    _init()
    with _conn() as c, c.cursor() as cur:
        cur.execute("SELECT name, content FROM bot_files")
        for name, content in cur.fetchall():
            data = bytes(content)
            with open(name, "wb") as f:
                f.write(data)
            _hashes[name] = hashlib.md5(data).hexdigest()
    print(f"[pgsync] {len(_hashes)} فایل از دیتابیس بازگردانی شد")
    return True


def _save_changed():
    changed = []
    for name in SYNC_FILES:
        if not os.path.exists(name):
            continue
        with open(name, "rb") as f:
            data = f.read()
        h = hashlib.md5(data).hexdigest()
        if _hashes.get(name) != h:
            changed.append((name, data, h))
    if not changed:
        return
    with _conn() as c, c.cursor() as cur:
        for name, data, h in changed:
            cur.execute(
                """INSERT INTO bot_files (name, content, updated_at)
                   VALUES (%s, %s, now())
                   ON CONFLICT (name) DO UPDATE
                   SET content = EXCLUDED.content, updated_at = now()""",
                (name, data),
            )
            _hashes[name] = h


def _loop(interval):
    while True:
        time.sleep(interval)
        try:
            _save_changed()
        except Exception as e:
            print(f"[pgsync] خطا در ذخیره: {e}")


def start(interval=10):
    """restore + شروع ذخیره‌ی خودکار در ترد پس‌زمینه."""
    if not restore():
        return
    try:
        _save_changed()  # فایل‌های اولیه‌ی پروژه برای بار اول ذخیره بشن
    except Exception as e:
        print(f"[pgsync] خطا: {e}")
    threading.Thread(target=_loop, args=(interval,), daemon=True).start()


# ---------- ذخیره‌ی سشن تلگرام ----------
def _init_session():
    with _conn() as c, c.cursor() as cur:
        cur.execute("CREATE TABLE IF NOT EXISTS bot_session (id INT PRIMARY KEY, s TEXT NOT NULL)")


def get_session():
    if not DATABASE_URL:
        return None
    _init_session()
    with _conn() as c, c.cursor() as cur:
        cur.execute("SELECT s FROM bot_session WHERE id = 1")
        row = cur.fetchone()
        return row[0] if row else None


def save_session(s):
    _init_session()
    with _conn() as c, c.cursor() as cur:
        cur.execute(
            "INSERT INTO bot_session (id, s) VALUES (1, %s) "
            "ON CONFLICT (id) DO UPDATE SET s = EXCLUDED.s", (s,))


def clear_session():
    _init_session()
    with _conn() as c, c.cursor() as cur:
        cur.execute("DELETE FROM bot_session WHERE id = 1")
