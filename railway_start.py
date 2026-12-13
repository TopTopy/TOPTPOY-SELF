# -*- coding: utf-8 -*-
"""ورود Railway / یک‌سرویسی: ساخت bot_config از env و اجرای main.py."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

for d in ("data", "sessions", "settings", "data/saved_media", "data/eventlog"):
    Path(d).mkdir(parents=True, exist_ok=True)

BOT_CFG_PATH = Path("bot_config.json")


def _mode_from_db():
    """اگر BOT_MODE ست نشده، حالت ذخیره‌شده در Postgres را برگردان."""
    url = (
        os.getenv("DATABASE_URL")
        or os.getenv("DATABASE_PUBLIC_URL")
        or os.getenv("POSTGRES_URL")
        or ""
    )
    if not url:
        return None
    try:
        import psycopg2
        conn = psycopg2.connect(url)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT v FROM kv WHERE ns=%s AND k=%s",
                    ("config", "bot_config"),
                )
                row = cur.fetchone()
        finally:
            conn.close()
        if not row:
            return None
        raw = row[0]
        if isinstance(raw, str):
            raw = json.loads(raw)
        if isinstance(raw, dict) and raw.get("mode") in ("public", "private"):
            return raw["mode"]
    except Exception as exc:
        print(f"[!] mode from DB: {type(exc).__name__}: {exc}")
    return None


def build_bot_config() -> dict:
    existing = {}
    if BOT_CFG_PATH.exists():
        try:
            existing = json.loads(BOT_CFG_PATH.read_text(encoding="utf-8"))
            if not isinstance(existing, dict):
                existing = {}
        except Exception:
            existing = {}

    def pick(key, *env_names, cast=str, default=None):
        for en in env_names:
            v = os.getenv(en)
            if v is not None and str(v).strip() != "":
                try:
                    return cast(v.strip())
                except Exception:
                    return v.strip()
        if key in existing and existing[key] not in (
            None, "", "YOUR_BOT_TOKEN_HERE", "YOUR_BOT_TOKEN",
            123456, "123456", "PASTE_BOT_API_HASH_HERE", "YOUR_API_HASH_HERE",
        ):
            return existing[key]
        return default

    env_mode = (os.getenv("BOT_MODE") or "").strip().lower()
    if env_mode in ("public", "private"):
        mode = env_mode
    else:
        mode = _mode_from_db() or (existing.get("mode") if existing.get("mode") in ("public", "private") else None) or "private"

    return {
        "bot_token": pick("bot_token", "BOT_TOKEN", "TELEGRAM_BOT_TOKEN", default="YOUR_BOT_TOKEN_HERE"),
        "admin_id": pick("admin_id", "ADMIN_ID", cast=int, default=0),
        "bot_api_id": pick("bot_api_id", "API_ID", "BOT_API_ID", "TG_API_ID", cast=int, default=0),
        "bot_api_hash": pick("bot_api_hash", "API_HASH", "BOT_API_HASH", "TG_API_HASH", default=""),
        "card_number": "5892101760002549",
        "mode": mode,
        "public_type": pick("public_type", "PUBLIC_TYPE", default="free"),
        "subscription": existing.get("subscription") or {
            "price_toman": int(os.getenv("SUB_PRICE", "50000") or 50000),
            "duration_days": int(os.getenv("SUB_DAYS", "30") or 30),
        },
        "trial": existing.get("trial") or {
            "enabled": os.getenv("TRIAL_ENABLED", "0") == "1",
            "duration_hours": int(os.getenv("TRIAL_HOURS", "24") or 24),
        },
        "anime_gif_enabled": os.getenv("ENABLE_ANIME_GIF", "0") == "1",
    }


def main():
    if not os.getenv("ENABLE_WEBPANEL"):
        os.environ["ENABLE_WEBPANEL"] = "1"
    if not os.getenv("PANEL_PORT") and os.getenv("PORT"):
        os.environ["PANEL_PORT"] = os.environ["PORT"]

    cfg = build_bot_config()
    BOT_CFG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    # همیشه از env روی config.json بنویس (جایگزین placeholder)
    conf_path = Path("config.json")
    conf = {}
    if conf_path.exists():
        try:
            conf = json.loads(conf_path.read_text(encoding="utf-8"))
            if not isinstance(conf, dict):
                conf = {}
        except Exception:
            conf = {}

    conf["multi_session"] = True
    if cfg.get("bot_api_id"):
        conf["api_id"] = int(cfg["bot_api_id"])
    if cfg.get("bot_api_hash"):
        conf["api_hash"] = str(cfg["bot_api_hash"])
    conf_path.write_text(json.dumps(conf, ensure_ascii=False, indent=2), encoding="utf-8")

    missing = []
    if not cfg.get("bot_token") or cfg["bot_token"] in ("YOUR_BOT_TOKEN_HERE", "YOUR_BOT_TOKEN"):
        missing.append("BOT_TOKEN")
    if not cfg.get("admin_id"):
        missing.append("ADMIN_ID")
    if not cfg.get("bot_api_id") or int(cfg.get("bot_api_id") or 0) in (0, 123456):
        missing.append("API_ID")
    if not cfg.get("bot_api_hash") or cfg.get("bot_api_hash") in ("", "YOUR_API_HASH_HERE", "PASTE_BOT_API_HASH_HERE"):
        missing.append("API_HASH")
    if missing:
        print("[!] متغیرهای لازم تنظیم نشده:", ", ".join(missing))
        print("    Railway → Variables → این کلیدها را با مقدار واقعی پر کن و Redeploy بزن.")
        sys.exit(1)

    db_url = (
        os.getenv("DATABASE_URL")
        or os.getenv("DATABASE_PUBLIC_URL")
        or os.getenv("POSTGRES_URL")
        or ""
    )
    if db_url:
        print("[+] Database: PostgreSQL")
    else:
        print("[!] DATABASE_URL نیست — SQLite محلی")

    print("[+] bot_config OK · multi_session=1 · api_id=", conf.get("api_id"), "· mode=", cfg.get("mode"))
    print(f"[+] PORT={os.getenv('PORT')} PANEL_URL={os.getenv('PANEL_URL', '')}")

    import runpy
    sys.argv = ["main.py"]
    runpy.run_path(str(ROOT / "main.py"), run_name="__main__")


if __name__ == "__main__":
    main()
