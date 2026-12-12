# -*- coding: utf-8 -*-
"""ورود Railway / یک‌سرویسی: ساخت bot_config از env و اجرای main.py."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

# پوشه‌های لازم
for d in ("data", "sessions", "settings", "data/saved_media", "data/eventlog"):
    Path(d).mkdir(parents=True, exist_ok=True)

# ── ساخت bot_config.json از متغیرهای محیطی (اگر فایل نباشد یا از env پر شود) ──
BOT_CFG_PATH = Path("bot_config.json")

def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()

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
        if key in existing and existing[key] not in (None, "", "YOUR_BOT_TOKEN_HERE", 123456, "PASTE_BOT_API_HASH_HERE"):
            return existing[key]
        return default

    cfg = {
        "bot_token": pick("bot_token", "BOT_TOKEN", "TELEGRAM_BOT_TOKEN", default="YOUR_BOT_TOKEN_HERE"),
        "admin_id": pick("admin_id", "ADMIN_ID", cast=int, default=0),
        "bot_api_id": pick("bot_api_id", "API_ID", "BOT_API_ID", "TG_API_ID", cast=int, default=0),
        "bot_api_hash": pick("bot_api_hash", "API_HASH", "BOT_API_HASH", "TG_API_HASH", default=""),
        "card_number": pick("card_number", "CARD_NUMBER", default=""),
        "mode": pick("mode", "BOT_MODE", default="private"),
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
    return cfg


def main():
    # وب‌پنل روی پورت Railway
    if not os.getenv("ENABLE_WEBPANEL"):
        os.environ["ENABLE_WEBPANEL"] = "1"
    if not os.getenv("PANEL_PORT") and os.getenv("PORT"):
        os.environ["PANEL_PORT"] = os.environ["PORT"]
    # PANEL_URL را خودت در Railway بگذار (دامنه عمومی سرویس)

    cfg = build_bot_config()
    BOT_CFG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    # config.json مولتی‌سشن
    conf_path = Path("config.json")
    conf = {}
    if conf_path.exists():
        try:
            conf = json.loads(conf_path.read_text(encoding="utf-8"))
        except Exception:
            conf = {}
    conf["multi_session"] = True
    # api برای سلف‌ها (از همان API_ID/HASH)
    if cfg.get("bot_api_id"):
        conf.setdefault("api_id", cfg["bot_api_id"])
    if cfg.get("bot_api_hash"):
        conf.setdefault("api_hash", cfg["bot_api_hash"])
    conf_path.write_text(json.dumps(conf, ensure_ascii=False, indent=2), encoding="utf-8")

    missing = []
    if not cfg.get("bot_token") or cfg["bot_token"] == "YOUR_BOT_TOKEN_HERE":
        missing.append("BOT_TOKEN")
    if not cfg.get("admin_id"):
        missing.append("ADMIN_ID")
    if not cfg.get("bot_api_id"):
        missing.append("API_ID")
    if not cfg.get("bot_api_hash"):
        missing.append("API_HASH")
    if missing:
        print("[!] متغیرهای لازم تنظیم نشده:", ", ".join(missing))
        print("    در Railway → Variables این‌ها را اضافه کن و Redeploy بزن.")
        sys.exit(1)

        db_url = (
        os.getenv("DATABASE_URL")
        or os.getenv("DATABASE_PUBLIC_URL")
        or os.getenv("POSTGRES_URL")
        or ""
    )
    if db_url:
        print("[+] Database: PostgreSQL (DATABASE_URL)")
    else:
        print("[!] DATABASE_URL نیست — از SQLite محلی استفاده می‌شود. برای Railway حتماً Postgres اضافه کن.")

    print("[+] Railway start → multi-session bot_manager via main.py")
    print(f"[+] PORT={os.getenv('PORT')} PANEL_URL={os.getenv('PANEL_URL', '')}")
    # اجرای main
    import runpy
    sys.argv = ["main.py"]
    runpy.run_path(str(ROOT / "main.py"), run_name="__main__")


if __name__ == "__main__":
    main()
