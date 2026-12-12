"""
NEXUS SELF — configuration loader.

Every value comes from environment variables so the same image can run
locally, on Railway, or on any container host.
"""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _env(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value is not None and str(value).strip() != "":
            return str(value).strip()
    return default


def _env_int(name: str, default: int = 0) -> int:
    raw = _env(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_bool(name: str, default: bool = False) -> bool:
    raw = _env(name).lower()
    if raw in {"1", "true", "yes", "on", "y"}:
        return True
    if raw in {"0", "false", "no", "off", "n"}:
        return False
    return default


def _normalize_dsn(raw: str) -> str:
    """Railway hands out postgres://, asyncpg only understands postgresql://."""
    if raw.startswith("postgres://"):
        raw = "postgresql://" + raw[len("postgres://"):]
    return raw


@dataclass
class Config:
    # --- Telegram -------------------------------------------------------
    api_id: int = 0
    api_hash: str = ""
    session_string: str = ""
    bot_token: str = ""          # optional helper-bot (notifications / logs)

    # --- Storage --------------------------------------------------------
    database_url: str = ""
    db_pool_min: int = 1
    db_pool_max: int = 8

    # --- Owner ----------------------------------------------------------
    owner_id: int = 0            # auto-detected from the session when empty
    sudo_ids: list[int] = field(default_factory=list)

    # --- Web dashboard --------------------------------------------------
    port: int = 8080
    dashboard_password: str = "nexus"
    dashboard_secret: str = ""

    # --- Behaviour ------------------------------------------------------
    timezone: str = "Asia/Tehran"
    prefix: str = "."
    log_level: str = "INFO"
    log_channel: int = 0         # channel/group id used for event logs
    startup_notice: bool = True
    healthcheck: bool = True
    auto_reconnect: bool = True

    @classmethod
    def load(cls) -> "Config":
        cfg = cls(
            api_id=_env_int("API_ID") or _env_int("TELEGRAM_API_ID"),
            api_hash=_env("API_HASH", "TELEGRAM_API_HASH"),
            session_string=_env("SESSION_STRING", "STRING_SESSION", "SESSION"),
            bot_token=_env("BOT_TOKEN", "HELPER_BOT_TOKEN"),
            database_url=_normalize_dsn(
                _env("DATABASE_URL", "POSTGRES_URL", "PG_URL")
            ),
            owner_id=_env_int("OWNER_ID") or _env_int("ADMIN_ID"),
            port=_env_int("PORT", default=8080),
            dashboard_password=_env("DASHBOARD_PASSWORD", "WEB_PASSWORD", default="nexus"),
            dashboard_secret=_env("DASHBOARD_SECRET") or secrets.token_hex(16),
            timezone=_env("TZ", "TIMEZONE", default="Asia/Tehran"),
            prefix=_env("PREFIX", default="."),
            log_level=_env("LOG_LEVEL", default="INFO").upper(),
            log_channel=_env_int("LOG_CHANNEL") or _env_int("LOG_CHANNEL_ID"),
            startup_notice=_env_bool("STARTUP_NOTICE", True),
            auto_reconnect=_env_bool("AUTO_RECONNECT", True),
        )

        sudo_raw = _env("SUDO_IDS", "SUDO_USERS")
        if sudo_raw:
            for chunk in sudo_raw.replace(";", ",").split(","):
                chunk = chunk.strip()
                if chunk.lstrip("-").isdigit():
                    cfg.sudo_ids.append(int(chunk))

        # Railway's internal Postgres is always reachable over the private
        # network, so TLS stays off unless the DSN asks for it explicitly.
        return cfg

    # ------------------------------------------------------------------
    @property
    def has_session(self) -> bool:
        return bool(self.session_string and self.api_id and self.api_hash)

    @property
    def has_db(self) -> bool:
        return bool(self.database_url)

    def validate(self) -> list[str]:
        problems: list[str] = []
        if not self.api_id:
            problems.append("API_ID is missing")
        if not self.api_hash:
            problems.append("API_HASH is missing")
        if not self.database_url:
            problems.append("DATABASE_URL is missing (add the PostgreSQL plugin on Railway)")
        return problems


config = Config.load()
