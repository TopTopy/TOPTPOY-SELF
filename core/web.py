"""
Web dashboard + session generator.

On Railway there is no terminal to type a phone number into, so the login
flow lives in the browser:

    /            → dashboard (or setup screen when no session exists)
    /login       → phone → code → 2FA password → StringSession
    /health      → healthcheck for the platform
    /api/stats   → JSON snapshot

The generated StringSession is stored in PostgreSQL, so the bot comes online
immediately — no redeploy needed.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import os
import secrets
import time
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware

from telethon import TelegramClient
from telethon.errors import (
    FloodWaitError,
    PhoneCodeExpiredError,
    PhoneCodeInvalidError,
    PhoneNumberInvalidError,
    SessionPasswordNeededError,
)
from telethon.sessions import StringSession

from . import __version__
from .features import FEATURES

log = logging.getLogger("nexus.web")

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "web" / "templates"))
TEMPLATES.env.globals["version"] = __version__
COOKIE = "nx_auth"
USER_COOKIE = "nx_uid"
COOKIE_MAX_AGE = 60 * 60 * 12
USER_COOKIE_MAX_AGE = 60 * 60 * 24 * 7
PENDING_TTL = 15 * 60

_pending: dict[str, dict[str, Any]] = {}


# --------------------------------------------------------------------- auth
def _sign(secret: str, payload: str) -> str:
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


def make_token(secret: str) -> str:
    expiry = str(int(time.time()) + COOKIE_MAX_AGE)
    return f"{expiry}.{_sign(secret, expiry)}"



def make_user_token(secret: str, uid: int) -> str:
    expiry = str(int(time.time()) + USER_COOKIE_MAX_AGE)
    payload = f"{uid}.{expiry}"
    return f"{payload}.{_sign(secret, payload)}"


def verify_user_token(secret: str, token: Optional[str]) -> Optional[int]:
    if not token or token.count(".") != 2:
        return None
    uid_s, expiry, signature = token.split(".", 2)
    if not uid_s.lstrip("-").isdigit() or not expiry.isdigit():
        return None
    if int(expiry) < time.time():
        return None
    payload = f"{uid_s}.{expiry}"
    if not hmac.compare_digest(signature, _sign(secret, payload)):
        return None
    return int(uid_s)

def verify_token(secret: str, token: Optional[str]) -> bool:
    if not token or "." not in token:
        return False
    expiry, signature = token.split(".", 1)
    if not expiry.isdigit() or int(expiry) < time.time():
        return False
    return hmac.compare_digest(signature, _sign(secret, expiry))


def _cleanup_pending() -> None:
    now = time.time()
    for token in [key for key, value in _pending.items() if now - value["created"] > PENDING_TTL]:
        entry = _pending.pop(token, None)
        if entry and entry.get("client"):
            asyncio.create_task(_safe_disconnect(entry["client"]))


async def _safe_disconnect(client: TelegramClient) -> None:
    try:
        await client.disconnect()
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------- app
def create_app(bot: Any, config: Any, bootstrap: Any = None) -> FastAPI:
    app = FastAPI(title="NEXUS SELF", docs_url=None, redoc_url=None)
    app.state.bot = bot
    app.state.config = config
    app.state.bootstrap = bootstrap

    class SecurityHeaders(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):  # type: ignore[override]
            response = await call_next(request)
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"
            return response

    app.add_middleware(SecurityHeaders)

    def authed(request: Request) -> bool:
        return verify_token(config.dashboard_secret, request.cookies.get(COOKIE))

    # ---------------------------------------------------------------- pages
    @app.get("/health")
    async def health() -> JSONResponse:
        running = bool(bot.client and bot.client.is_connected() and bot.me)
        return JSONResponse(
            {
                "status": "ok",
                "version": __version__,
                "bot": running,
                "database": bool(bot.db.connected),
                "uptime": bot.uptime() if running else None,
            }
        )

    @app.get("/api/stats")
    async def stats(request: Request) -> JSONResponse:
        if not authed(request):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        running = bool(bot.client and bot.me)
        payload: dict[str, Any] = {
            "version": __version__,
            "running": running,
            "uptime": bot.uptime() if running else None,
            "plugins": len(bot.plugins),
            "features": {key: bot.feature(key) for key in [f.key for f in FEATURES]},
            "role": getattr(app.state, "role", "single"),
            "node_id": getattr(app.state, "node_id", None),
        }
        if bot.db.connected:
            payload["counters"] = {
                "commands": await bot.db.counter("commands"),
                "messages": await bot.db.counter("messages"),
                "deleted": await bot.db.table_size("nx_deleted"),
            }
            try:
                from core import cluster as cluster_mod
                await cluster_mod.ensure_cluster_tables(bot.db)
                rows = await bot.db.fetch(
                    "SELECT node_id, capacity, load_count, last_seen FROM nx_nodes ORDER BY node_id"
                )
                now_ts = time.time()
                payload["nodes"] = [
                    {
                        "id": int(r["node_id"]),
                        "capacity": int(r["capacity"] or 0),
                        "load": int(r["load_count"] or 0),
                        "alive": bool(r["last_seen"] and (now_ts - r["last_seen"].timestamp()) < 180),
                    }
                    for r in rows
                ]
            except Exception:
                payload["nodes"] = []
        runner = getattr(app.state, "node_runner", None)
        if runner:
            payload["local_runner"] = runner.snapshot()
        return JSONResponse(payload)

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request):
        if authed(request):
            return TEMPLATES.TemplateResponse(
                request=request,
                name="dashboard.html",
                context=await _dashboard_context(bot, config, app),
            )
        if user_id_from(request) is not None:
            return RedirectResponse("/u", status_code=302)
        # multi-user default landing: user panel login
        return RedirectResponse("/u/login", status_code=302)

    @app.get("/logout")
    async def logout() -> RedirectResponse:
        response = RedirectResponse("/login", status_code=302)
        response.delete_cookie(COOKIE)
        return response


    # ---------------------------------------------------------------- multi-user panel (TOP TOPY style)
    def user_id_from(request: Request) -> Optional[int]:
        return verify_user_token(config.dashboard_secret, request.cookies.get(USER_COOKIE))

    @app.get("/u/login", response_class=HTMLResponse)
    async def user_login_page(request: Request):
        if user_id_from(request) is not None:
            return RedirectResponse("/u", status_code=302)
        return TEMPLATES.TemplateResponse(
            request=request,
            name="user_login.html",
            context={"error": None, "uid": request.query_params.get("uid", ""), "code": request.query_params.get("code", "")},
        )

    @app.post("/u/login", response_class=HTMLResponse)
    async def user_login_submit(request: Request, uid: str = Form(""), code: str = Form("")):
        from core.panel_auth import check_code
        err = None
        uid = (uid or "").strip()
        code = (code or "").strip()
        if not uid.isdigit():
            err = "آیدی عددی نامعتبر است."
        elif not check_code(int(uid), code):
            await asyncio.sleep(0.8)
            err = "کد نامعتبر یا منقضی است. دوباره از ربات /webpanel را بزن."
        else:
            # must be a registered multi user (or allow first login if exists in nx_users)
            ok = True
            if bot.db.connected:
                row = await bot.db.fetchrow("SELECT user_id FROM nx_users WHERE user_id=$1", int(uid))
                # also allow if assignment or any staff - staff use admin login
                if row is None:
                    # still allow code-valid users so they can see empty state / login flow
                    ok = True
            if ok:
                resp = RedirectResponse("/u", status_code=302)
                resp.set_cookie(
                    USER_COOKIE,
                    make_user_token(config.dashboard_secret, int(uid)),
                    max_age=USER_COOKIE_MAX_AGE,
                    httponly=True,
                    samesite="lax",
                )
                return resp
        return TEMPLATES.TemplateResponse(
            request=request,
            name="user_login.html",
            context={"error": err, "uid": uid, "code": ""},
        )

    @app.get("/u/logout")
    async def user_logout():
        resp = RedirectResponse("/u/login", status_code=302)
        resp.delete_cookie(USER_COOKIE)
        return resp

    @app.get("/u", response_class=HTMLResponse)
    async def user_home(request: Request):
        uid = user_id_from(request)
        if uid is None:
            return RedirectResponse("/u/login", status_code=302)
        status_fa = "ثبت‌نشده"
        plan = "—"
        expires = "—"
        node_id = None
        running = False
        pbot = None
        phone = None
        days_left = 0
        if bot.db.connected:
            try:
                row = await bot.db.fetchrow(
                    """
                    SELECT u.status, u.plan, u.expires_at, u.phone, u.pbot_user,
                           a.node_id, r.running
                    FROM nx_users u
                    LEFT JOIN nx_assignments a ON a.user_id = u.user_id AND a.status='active'
                    LEFT JOIN nx_runtime r ON r.user_id = u.user_id
                    WHERE u.user_id = $1
                    """,
                    uid,
                )
            except Exception:
                row = await bot.db.fetchrow(
                    "SELECT status, plan, expires_at, phone FROM nx_users WHERE user_id=$1", uid
                )
            if row:
                status_fa = {
                    "active": "🟢 فعال",
                    "inactive": "⚪️ غیرفعال",
                }.get(row["status"], row["status"] or "—")
                plan = row.get("plan") or "—"
                exp = row.get("expires_at")
                expires = str(exp) if exp else "—"
                if exp:
                    import datetime as _dt
                    now = _dt.datetime.now(exp.tzinfo) if getattr(exp, "tzinfo", None) else _dt.datetime.utcnow()
                    try:
                        days_left = max(0, (exp - now).days)
                    except Exception:
                        days_left = 0
                node_id = row.get("node_id")
                running = bool(row.get("running"))
                pbot = row.get("pbot_user")
                phone = row.get("phone")
        return TEMPLATES.TemplateResponse(
            request=request,
            name="user_dashboard.html",
            context={
                "uid": uid,
                "status_fa": status_fa,
                "plan": plan,
                "expires": expires,
                "node_id": node_id,
                "running": running,
                "pbot": pbot,
                "phone": phone,
                "days_left": days_left,
                "is_admin": authed(request),
            },
        )

    @app.get("/admin/login", response_class=HTMLResponse)
    async def admin_login_page(request: Request):
        if authed(request):
            return RedirectResponse("/", status_code=302)
        return TEMPLATES.TemplateResponse(
            request=request, name="admin_login.html", context={"error": None}
        )

    @app.post("/admin/login", response_class=HTMLResponse)
    async def admin_login_submit(request: Request, password: str = Form("")):
        if not hmac.compare_digest(password, config.dashboard_password):
            await asyncio.sleep(1.0)
            return TEMPLATES.TemplateResponse(
                request=request, name="admin_login.html", context={"error": "رمز اشتباه است."}
            )
        resp = RedirectResponse("/", status_code=302)
        resp.set_cookie(COOKIE, make_token(config.dashboard_secret), max_age=COOKIE_MAX_AGE, httponly=True, samesite="lax")
        return resp

    # ---------------------------------------------------------------- login
    @app.get("/login", response_class=HTMLResponse)
    async def login_page(request: Request):
        if authed(request):
            return RedirectResponse("/", status_code=302)
        return TEMPLATES.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "step": "password" if config.has_session else "auth",
                "error": None,
                "has_session": config.has_session,
                "default_password": config.dashboard_password == "nexus",
            },
        )

    @app.post("/login", response_class=HTMLResponse)
    async def login_submit(request: Request, password: str = Form("")):
        if not hmac.compare_digest(password, config.dashboard_password):
            await asyncio.sleep(1.0)
            return TEMPLATES.TemplateResponse(
                request=request,
                name="login.html",
                context={
                    "step": "password" if config.has_session else "auth",
                    "error": "رمز اشتباه است.",
                    "has_session": config.has_session,
                    "default_password": config.dashboard_password == "nexus",
                },
                status_code=401,
            )
        response = RedirectResponse("/", status_code=302)
        response.set_cookie(
            COOKIE, make_token(config.dashboard_secret), max_age=COOKIE_MAX_AGE, httponly=True, samesite="lax"
        )
        return response

    @app.get("/login/session", response_class=HTMLResponse)
    async def session_page(request: Request):
        if not authed(request):
            return RedirectResponse("/login", status_code=302)
        return TEMPLATES.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "step": "phone",
                "error": None,
                "has_session": config.has_session,
                "default_password": False,
            },
        )

    @app.post("/login/session", response_class=HTMLResponse)
    async def session_start(request: Request, phone: str = Form(...)):
        if not authed(request):
            return RedirectResponse("/login", status_code=302)
        _cleanup_pending()
        phone = phone.strip().replace(" ", "")
        if not phone.startswith("+"):
            phone = "+" + phone.lstrip("0")

        client = TelegramClient(
            StringSession(), config.api_id, config.api_hash,
            device_model="Nexus Self", system_version="Railway", app_version=__version__,
        )
        try:
            await client.connect()
            sent = await client.send_code_request(phone)
        except FloodWaitError as exc:
            await _safe_disconnect(client)
            return _login_error(request, f"محدودیت تلگرام: {exc.seconds} ثانیه صبر کن.", "phone")
        except PhoneNumberInvalidError:
            await _safe_disconnect(client)
            return _login_error(request, "شماره نامعتبر است. با فرمت +98912… بفرست.", "phone")
        except Exception as exc:  # noqa: BLE001
            await _safe_disconnect(client)
            return _login_error(request, f"خطا: {exc}", "phone")

        token = secrets.token_urlsafe(18)
        _pending[token] = {
            "client": client,
            "phone": phone,
            "hash": sent.phone_code_hash,
            "created": time.time(),
        }
        response = TEMPLATES.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "step": "code",
                "error": None,
                "token": token,
                "phone": phone,
                "has_session": config.has_session,
                "default_password": False,
            },
        )
        response.set_cookie("nx_pending", token, max_age=PENDING_TTL, httponly=True, samesite="lax")
        return response

    @app.post("/login/code", response_class=HTMLResponse)
    async def session_code(request: Request, token: str = Form(...), code: str = Form(...)):
        if not authed(request):
            return RedirectResponse("/login", status_code=302)
        entry = _pending.get(token)
        if not entry:
            return _login_error(request, "جلسه منقضی شده. دوباره شروع کن.", "phone")

        client: TelegramClient = entry["client"]
        code = code.strip().replace(" ", "").replace("-", "")
        try:
            await client.sign_in(phone=entry["phone"], code=code, phone_code_hash=entry["hash"])
        except SessionPasswordNeededError:
            entry["stage"] = "password"
            return TEMPLATES.TemplateResponse(
                request=request,
                name="login.html",
                context={
                    "step": "twofa",
                    "error": None,
                    "token": token,
                    "phone": entry["phone"],
                    "has_session": config.has_session,
                    "default_password": False,
                },
            )
        except PhoneCodeInvalidError:
            return _login_error(request, "کد اشتباه است.", "code", token, entry["phone"])
        except PhoneCodeExpiredError:
            return _login_error(request, "کد منقضی شده. دوباره بفرست.", "phone")
        except FloodWaitError as exc:
            return _login_error(request, f"{exc.seconds} ثانیه صبر کن.", "code", token, entry["phone"])
        except Exception as exc:  # noqa: BLE001
            return _login_error(request, f"خطا: {exc}", "code", token, entry["phone"])

        return await _finish_login(request, token, client)

    @app.post("/login/2fa", response_class=HTMLResponse)
    async def session_password(request: Request, token: str = Form(...), password: str = Form(...)):
        if not authed(request):
            return RedirectResponse("/login", status_code=302)
        entry = _pending.get(token)
        if not entry:
            return _login_error(request, "جلسه منقضی شده. دوباره شروع کن.", "phone")

        client: TelegramClient = entry["client"]
        try:
            await client.sign_in(password=password)
        except Exception as exc:  # noqa: BLE001
            return _login_error(request, f"رمز دو مرحله‌ای اشتباه است: {exc}", "twofa", token, entry["phone"])

        return await _finish_login(request, token, client)

    async def _finish_login(request: Request, token: str, client: TelegramClient):
        _pending.pop(token, None)
        session_string = client.session.save()
        me = await client.get_me()
        await _safe_disconnect(client)

        if bot.db.connected:
            await bot.db.set_setting("session_string", session_string)
            await bot.db.set_setting(
                "login_info",
                {"id": me.id, "name": me.first_name, "username": me.username, "at": time.time()},
            )
        if app.state.bootstrap and not (bot.client and bot.me):
            asyncio.create_task(app.state.bootstrap())

        response = TEMPLATES.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "step": "done",
                "error": None,
                "session": session_string,
                "me": me,
                "env_ready": bool(os.getenv("SESSION_STRING")),
                "has_session": config.has_session,
                "default_password": False,
            },
        )
        response.delete_cookie("nx_pending")
        return response

    def _login_error(request: Request, message: str, step: str, token: str = "", phone: str = ""):
        return TEMPLATES.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "step": step,
                "error": message,
                "token": token,
                "phone": phone,
                "has_session": config.has_session,
                "default_password": False,
            },
            status_code=400,
        )

    return app


async def _dashboard_context(bot: Any, config: Any, app: Any = None) -> dict[str, Any]:
    running = bool(bot.client and bot.me)
    context: dict[str, Any] = {
        "version": __version__,
        "running": running,
        "me": bot.me,
        "uptime": bot.uptime() if running else "—",
        "plugins": len(bot.plugins),
        "db_ok": bot.db.connected,
        "db_size": await bot.db.db_size() if bot.db.connected else "—",
        "features": [{"label": f.label, "emoji": f.emoji, "on": bot.feature(f.key)} for f in FEATURES],
        "features_on": sum(1 for f in FEATURES if bot.feature(f.key)),
        "commands": 0,
        "messages": 0,
        "deleted": 0,
        "top": [],
        "timezone": config.timezone,
        "owner_id": bot.owner_id,
        "default_password": config.dashboard_password == "nexus",
        "log_channel": config.log_channel,
    }
    if bot.db.connected:
        context["commands"] = await bot.db.counter("commands")
        context["messages"] = await bot.db.counter("messages")
        context["deleted"] = await bot.db.table_size("nx_deleted")
        context["top"] = [
            {"name": row["name"], "uses": row["uses"]} for row in await bot.db.top_commands(6)
        ]
        # multi-user stats
        try:
            async with bot.db.pool.acquire() as conn:
                multi = await conn.fetchrow(
                    """
                    SELECT
                      COUNT(*) FILTER (WHERE status = 'active') AS active,
                      COUNT(*) AS total,
                      COUNT(*) FILTER (WHERE expires_at IS NOT NULL AND expires_at > NOW()) AS valid
                    FROM nx_users
                    """
                )
                pending_pay = await conn.fetchval(
                    "SELECT COUNT(*) FROM nx_payments WHERE status = 'pending'"
                )
            context["multi_active"] = int(multi["active"] or 0) if multi else 0
            context["multi_total"] = int(multi["total"] or 0) if multi else 0
            context["multi_valid"] = int(multi["valid"] or 0) if multi else 0
            context["pending_payments"] = int(pending_pay or 0)
        except Exception:
            context["multi_active"] = 0
            context["multi_total"] = 0
            context["multi_valid"] = 0
            context["pending_payments"] = 0

        # cluster / nodes
        try:
            from core import cluster as cluster_mod
            await cluster_mod.ensure_cluster_tables(bot.db)
            node_rows = await bot.db.fetch(
                """
                SELECT node_id, capacity, load_count, last_seen
                FROM nx_nodes ORDER BY node_id
                """
            )
            now_ts = time.time()
            nodes = []
            for r in node_rows:
                last = r["last_seen"]
                age = (now_ts - last.timestamp()) if last else 99999
                nodes.append(
                    {
                        "id": int(r["node_id"]),
                        "capacity": int(r["capacity"] or 0),
                        "load": int(r["load_count"] or 0),
                        "last_seen": str(last) if last else "—",
                        "alive": age < 180,
                    }
                )
            context["nodes"] = nodes
            context["nodes_alive"] = sum(1 for n in nodes if n["alive"])
            context["nodes_load"] = sum(n["load"] for n in nodes)
        except Exception:
            context["nodes"] = []
            context["nodes_alive"] = 0
            context["nodes_load"] = 0
    else:
        context["multi_active"] = 0
        context["multi_total"] = 0
        context["multi_valid"] = 0
        context["pending_payments"] = 0
        context["nodes"] = []
        context["nodes_alive"] = 0
        context["nodes_load"] = 0

    # local runner snapshot (if this process is a node)
    try:
        runner = getattr(app.state, "node_runner", None) if app else None
        context["local_runner"] = runner.snapshot() if runner else None
        context["process_role"] = getattr(app.state, "role", "single") if app else "single"
    except Exception:
        context["local_runner"] = None
        context["process_role"] = "single"
    return context
