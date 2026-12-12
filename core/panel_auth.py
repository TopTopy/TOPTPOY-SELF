"""Signed web-panel login codes (TOP TOPY style).

Bot: /webpanel  →  link + code
Web: POST /u/login with uid + code
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
from typing import Optional

CODE_TTL = int(os.getenv("PANEL_CODE_TTL", "900"))


def _secret() -> bytes:
    base = (
        os.getenv("PANEL_SECRET")
        or os.getenv("HOST_KEY")
        or os.getenv("DASHBOARD_SECRET")
        or "nexus-dev-secret"
    )
    return hashlib.sha256(f"webpanel:{base}".encode()).digest()


def make_code(uid: int) -> str:
    ts = int(time.time())
    sig = hmac.new(_secret(), f"{uid}.{ts}".encode(), hashlib.sha256).hexdigest()[:24]
    return f"{ts}-{sig}"


def check_code(uid: int, code: str) -> bool:
    try:
        ts_s, sig = str(code).strip().split("-", 1)
        ts = int(ts_s)
        now = time.time()
        if now - ts > CODE_TTL or ts > now + 60:
            return False
        good = hmac.new(_secret(), f"{uid}.{ts}".encode(), hashlib.sha256).hexdigest()[:24]
        return hmac.compare_digest(good, sig)
    except Exception:
        return False


def public_url() -> str:
    u = (os.getenv("PANEL_URL") or "").strip().rstrip("/")
    if not u and os.getenv("RAILWAY_PUBLIC_DOMAIN"):
        u = "https://" + os.environ["RAILWAY_PUBLIC_DOMAIN"]
    return u
