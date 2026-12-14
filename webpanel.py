# -*- coding: utf-8 -*-
"""webpanel — وب‌پنل پیشرفته MeowAce (کاربر + ادمین + API کنترل)."""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets
import threading
import time
from pathlib import Path

log = logging.getLogger("meowace.webpanel")
HERE = Path(__file__).parent
VERSION = "2.0.0-meowace"
STARTED = time.time()
CODE_TTL = 900

STATUS_FA = {
    "active": "فعال",
    "paused": "متوقف",
    "expired": "منقضی",
    "banned": "مسدود",
    "pending": "در انتظار",
}

TOGGLE_FLAGS = [
    ("secretary", "🧑‍💼 منشی"),
    ("autoreply", "💬 پاسخ خودکار"),
    ("react_chat", "😊 واکنش پیوی"),
    ("stay_online", "🟢 آنلاین ماندن"),
    ("bio_clock", "📝 ساعت بایو"),
    ("anti_delete", "🗑 ضد حذف"),
    ("anti_edit", "✏️ ضد ویرایش"),
    ("pm_lock", "🔒 قفل پیوی"),
    ("word_filter", "🚫 فیلتر کلمات"),
    ("force_join", "📣 عضویت اجباری"),
    ("anti_login", "🔐 آنتی‌لاگین"),
    ("first_comment", "💬 کامنت اول"),
]


def _secret() -> bytes:
    base = os.getenv("PANEL_SECRET") or os.getenv("HOST_KEY") or ""
    if not base:
        base = secrets.token_hex(32)
        log.warning("PANEL_SECRET/HOST_KEY تنظیم نیست؛ نشست‌های وب با ری‌استارت باطل می‌شوند.")
    return hashlib.sha256(("meowace-webpanel:" + base).encode()).digest()


SECRET = _secret()


def make_code(uid: int) -> str:
    ts = int(time.time())
    sig = hmac.new(SECRET, f"{uid}.{ts}".encode(), hashlib.sha256).hexdigest()[:24]
    return f"{ts}-{sig}"


def check_code(uid: int, code: str) -> bool:
    try:
        ts, sig = str(code).strip().split("-", 1)
        if time.time() - int(ts) > CODE_TTL or int(ts) > time.time() + 60:
            return False
        good = hmac.new(SECRET, f"{uid}.{ts}".encode(), hashlib.sha256).hexdigest()[:24]
        return hmac.compare_digest(good, sig)
    except Exception:
        return False


def public_url() -> str:
    u = os.getenv("PANEL_URL", "").strip().rstrip("/")
    if not u and os.getenv("RAILWAY_PUBLIC_DOMAIN"):
        u = "https://" + os.environ["RAILWAY_PUBLIC_DOMAIN"]
    return u


def _fmt_expire(ts) -> str:
    if not ts:
        return "نامحدود"
    try:
        ts = float(ts)
        if ts <= 0:
            return "نامحدود"
        left = ts - time.time()
        if left <= 0:
            return "منقضی"
        d = int(left // 86400)
        h = int((left % 86400) // 3600)
        if d > 0:
            return f"{d} روز و {h} ساعت"
        return f"{h} ساعت"
    except Exception:
        return "—"


def _hb_ago(hb) -> str:
    if not hb:
        return "—"
    try:
        ago = int(time.time() - float(hb))
        if ago < 60:
            return f"{ago}ث پیش"
        if ago < 3600:
            return f"{ago // 60}د پیش"
        return f"{ago // 3600}س پیش"
    except Exception:
        return "—"


def _extras_state(uid: int) -> dict:
    try:
        from modules import extras
        extras._cache.pop(int(uid), None)
        s = extras.get(int(uid))
        if not isinstance(s, dict):
            return {"flags": {}}
        s.setdefault("flags", {})
        return s
    except Exception as e:
        log.exception("extras_state(%s): %s", uid, e)
        return {"flags": {}}


def _log(uid, kind, msg):
    try:
        from modules.eventlog import log_event
        log_event(uid, kind, msg)
    except Exception:
        pass


_LOGIN_FAILS: dict = {}
_LOGIN_MAX = 5
_LOGIN_WINDOW = 900


def _login_blocked(ip: str) -> bool:
    recent = [t for t in _LOGIN_FAILS.get(ip, []) if time.time() - t < _LOGIN_WINDOW]
    _LOGIN_FAILS[ip] = recent
    return len(recent) >= _LOGIN_MAX


def create_app():
    from flask import (
        Flask, redirect, render_template, request, session,
        url_for, jsonify, send_from_directory,
    )

    app = Flask(
        __name__,
        template_folder=str(HERE / "templates"),
        static_folder=str(HERE / "static"),
    )
    app.secret_key = SECRET
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["PERMANENT_SESSION_LIFETIME"] = 86400 * 7

    def _require_user():
        uid = session.get("uid")
        return int(uid) if uid else None

    def _require_admin():
        return bool(session.get("admin"))

    @app.errorhandler(Exception)
    def _handle_exception(err):
        log.exception("webpanel error: %s", err)
        # JSON for API routes
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": type(err).__name__, "message": str(err)}), 500
        return (
            f"<html dir=rtl><body style='font-family:sans-serif;background:#111;color:#eee;padding:24px'>"
            f"<h2>خطای داخلی وب‌پنل</h2><pre style='white-space:pre-wrap'>{type(err).__name__}: {err}</pre>"
            f"<p><a href='/login' style='color:#8b5cf6'>بازگشت به ورود</a></p></body></html>"
        ), 500

    @app.route("/static/<path:filename>")
    def static_files(filename):
        return send_from_directory(app.static_folder, filename)

    @app.route("/")
    def index():
        uid = _require_user()
        if not uid:
            return redirect(url_for("login"))

        rec, st, node_id, node_info = {}, "pending", None, {}
        try:
            import cluster
            rec = cluster.get_user(uid) or {}
            st = cluster.user_state(rec)
            nodes = cluster.nodes_info() or {}
            node_id = rec.get("node")
            if node_id is not None:
                try:
                    node_info = nodes.get(int(node_id), {}) or {}
                except Exception:
                    node_info = {}
        except Exception as e:
            log.exception("cluster read for dashboard: %s", e)
            # fallback: وضعیت از bot_data
            try:
                from multisession import load_bot_data, load_bot_config, is_admin
                bd = load_bot_data()
                u = (bd.get("users") or {}).get(str(uid), {})
                exp = u.get("subscription_expire", 0)
                if is_admin(uid, load_bot_config()):
                    st = "active"
                elif exp == -1 or (isinstance(exp, (int, float)) and exp > time.time()):
                    st = "active"
                else:
                    st = "expired"
                rec = {"expire_at": exp if exp not in (0, None, -1) else None}
            except Exception:
                st = "pending"

        s = _extras_state(uid)
        flags_map = s.get("flags") if isinstance(s.get("flags"), dict) else {}
        flags = {k: bool(flags_map.get(k)) for k, _ in TOGGLE_FLAGS}

        return render_template(
            "dashboard.html",
            uid=uid,
            status=st,
            status_fa=STATUS_FA.get(st, st),
            node_id=node_id,
            node_assigned=node_info.get("assigned", 0),
            node_cap=node_info.get("cap", "—"),
            node_host=node_info.get("host", ""),
            node_alive=node_info.get("alive", False),
            expire_str=_fmt_expire(rec.get("expire_at")),
            version=VERSION,
            flags=flags,
            toggle_flags=TOGGLE_FLAGS,
            secretary_text=s.get("secretary_text") or "",
            enemy_text=s.get("enemy_text") or "",
            filter_words=s.get("filter_words") or [],
            enemies=s.get("enemies") or [],
            friends=s.get("friends") or [],
            mutes=s.get("mutes") or [],
            force_join_channels=s.get("force_join_channels") or [],
        )

    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        uid_val = ""
        # ورود مستقیم از لینک ربات: /login?uid=123&code=...
        if request.method == "GET":
            q_uid = request.args.get("uid", "").strip()
            q_code = request.args.get("code", "").strip()
            if q_uid and q_code:
                try:
                    uid = int(q_uid)
                except Exception:
                    uid = 0
                if uid and check_code(uid, q_code):
                    session["uid"] = uid
                    session.pop("admin", None)
                    session.permanent = True
                    _log(uid, "auth", "ورود مستقیم از لینک ربات")
                    return redirect(url_for("index"))
                error = "لینک ورود نامعتبر یا منقضی است. از ربات دوباره «وب‌پنل» را بزن."
                uid_val = q_uid
        if request.method == "POST":
            try:
                uid = int(request.form.get("uid", "0"))
            except Exception:
                uid = 0
            code = request.form.get("code", "").strip()
            uid_val = str(uid) if uid else request.form.get("uid", "")
            if uid and check_code(uid, code):
                session["uid"] = uid
                session.pop("admin", None)
                session.permanent = True
                _log(uid, "auth", "ورود به وب‌پنل")
                return redirect(url_for("index"))
            error = "کد نامعتبر یا منقضی شده است."
        return render_template("login.html", error=error, uid=uid_val, version=VERSION)

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        user = os.getenv("PANEL_USER", "admin")
        pw = os.getenv("PANEL_PASS", "")
        if not pw:
            return render_template("admin_login.html", disabled=True, error=None, version=VERSION)
        error = None
        if request.method == "POST":
            # آخرین مقدار X-Forwarded-For را پروکسی (Railway) اضافه می‌کند
            ip = (request.headers.get("X-Forwarded-For") or request.remote_addr or "?").split(",")[-1].strip()
            if _login_blocked(ip):
                error = "تلاش زیاد. ۱۵ دقیقه بعد دوباره امتحان کنید."
                return render_template("admin_login.html", disabled=False, error=error, version=VERSION), 429
            ok_user = hmac.compare_digest(request.form.get("user", "").encode(), user.encode())
            ok_pass = hmac.compare_digest(request.form.get("pass", "").encode(), pw.encode())
            if ok_user and ok_pass:
                _LOGIN_FAILS.pop(ip, None)
                session["admin"] = True
                session.pop("uid", None)
                return redirect(url_for("admin"))
            _LOGIN_FAILS.setdefault(ip, []).append(time.time())
            error = "نام کاربری یا رمز اشتباه است."
        return render_template("admin_login.html", disabled=False, error=error, version=VERSION)

    @app.route("/admin")
    def admin():
        if not _require_admin():
            return redirect(url_for("admin_login"))
        import cluster

        raw_users = cluster.all_users()
        nodes_raw = cluster.nodes_info()
        users_list = []
        active_count = 0
        for uid, rec in sorted(raw_users.items(), key=lambda x: str(x[0])):
            st = cluster.user_state(rec)
            if st == "active":
                active_count += 1
            users_list.append((
                uid,
                {
                    "state": st,
                    "node": rec.get("node"),
                    "banned": bool(rec.get("banned")),
                    "paused": bool(rec.get("paused")),
                    "expire_str": _fmt_expire(rec.get("expire_at")),
                    "expire_at": rec.get("expire_at") or 0,
                },
            ))
        nodes = {}
        for nid, n in sorted(nodes_raw.items()):
            nodes[nid] = {**n, "hb_ago": _hb_ago(n.get("hb"))}
        return render_template(
            "admin.html",
            users=users_list,
            nodes=nodes,
            active_count=active_count,
            version=VERSION,
            uptime=int(time.time() - STARTED),
        )

    @app.route("/api/me")
    def api_me():
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        import cluster
        rec = cluster.get_user(uid)
        s = _extras_state(uid)
        return jsonify({
            "ok": True,
            "uid": uid,
            "status": cluster.user_state(rec),
            "flags": {k: bool(s["flags"].get(k)) for k, _ in TOGGLE_FLAGS},
            "secretary_text": s.get("secretary_text"),
            "filter_words": s.get("filter_words") or [],
            "enemies": s.get("enemies") or [],
            "friends": s.get("friends") or [],
            "mutes": s.get("mutes") or [],
            "force_join_channels": s.get("force_join_channels") or [],
        })

    @app.route("/api/toggle", methods=["POST"])
    def api_toggle():
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        data = request.get_json(silent=True) or {}
        flag = str(data.get("flag", ""))
        if flag not in dict(TOGGLE_FLAGS):
            return jsonify({"ok": False, "error": "flag invalid"}), 400
        from modules import extras
        extras._cache.pop(int(uid), None)
        want = data.get("value")
        if want is None:
            val = not extras.flag_on(uid, flag)
        else:
            val = bool(want)
        s = extras.get(uid)
        s["flags"][flag] = val
        extras.save(uid)
        try:
            import cluster
            rec = cluster.get_user(uid)
            nid = rec.get("node")
            if nid is not None:
                cluster.send_cmd(int(nid), uid, f"reload_extras:{flag}:{int(val)}")
        except Exception:
            pass
        _log(uid, "toggle", f"{flag} → {'on' if val else 'off'}")
        return jsonify({"ok": True, "flag": flag, "value": val})

    @app.route("/api/settings", methods=["POST"])
    def api_settings():
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        data = request.get_json(silent=True) or {}
        from modules import extras
        extras._cache.pop(int(uid), None)
        s = extras.get(uid)
        if "secretary_text" in data:
            s["secretary_text"] = str(data["secretary_text"])[:500]
        if "enemy_text" in data:
            s["enemy_text"] = str(data["enemy_text"])[:300]
        if "force_join_text" in data:
            s["force_join_text"] = str(data["force_join_text"])[:500]
        if "react_emoji" in data:
            s["react_emoji"] = str(data["react_emoji"])[:8]
        extras.save(uid)
        _log(uid, "settings", "به‌روزرسانی تنظیمات سریع")
        return jsonify({"ok": True})

    @app.route("/api/list", methods=["POST"])
    def api_list():
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        data = request.get_json(silent=True) or {}
        kind = str(data.get("kind", ""))
        action = str(data.get("action", "add"))
        value = data.get("value")
        allowed = {"enemies", "friends", "mutes", "filter_words", "force_join_channels"}
        if kind not in allowed:
            return jsonify({"ok": False, "error": "kind"}), 400
        from modules import extras
        extras._cache.pop(int(uid), None)
        s = extras.get(uid)
        if kind == "filter_words":
            words = list(s.get("filter_words") or [])
            w = str(value or "").strip()
            if not w:
                return jsonify({"ok": False, "error": "empty"}), 400
            if action == "add" and w not in words:
                words.append(w)
            elif action == "remove" and w in words:
                words.remove(w)
            s["filter_words"] = words
            extras.save(uid)
            _log(uid, "list", f"filter {action}: {w}")
            return jsonify({"ok": True, "items": words})
        try:
            item_id = int(str(value).strip())
        except Exception:
            return jsonify({"ok": False, "error": "id"}), 400
        ids = []
        for x in s.get(kind) or []:
            try:
                ids.append(int(x))
            except Exception:
                pass
        if action == "add" and item_id not in ids:
            ids.append(item_id)
        elif action == "remove" and item_id in ids:
            ids.remove(item_id)
        s[kind] = ids
        extras.save(uid)
        _log(uid, "list", f"{kind} {action}: {item_id}")
        return jsonify({"ok": True, "items": ids})


    @app.route("/api/shop", methods=["GET"])
    def api_shop_info():
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        from multisession import load_bot_config, load_bot_data, is_admin
        cfg = load_bot_config()
        data = load_bot_data()
        u = (data.get("users") or {}).get(str(uid), {})
        sub = cfg.get("subscription") or {}
        trial = cfg.get("trial") or {}
        exp = u.get("subscription_expire", 0)
        now = time.time()
        if is_admin(uid, cfg):
            status = "admin"
            expire_str = "نامحدود (ادمین)"
        elif exp == -1:
            status = "permanent"
            expire_str = "دائم"
        elif isinstance(exp, (int, float)) and exp > now:
            status = "active"
            expire_str = _fmt_expire(exp)
        else:
            status = "expired"
            expire_str = "منقضی / بدون اشتراک"
        running = False
        try:
            from multisession import active_user_clients
            running = int(uid) in getattr(active_user_clients, "keys", lambda: [])() or int(uid) in (active_user_clients or {})
        except Exception:
            running = False
        return jsonify({
            "ok": True,
            "status": status,
            "expire_str": expire_str,
            "expire_at": exp,
            "price": int(sub.get("price_toman") or 50000),
            "days": int(sub.get("duration_days") or 30),
            "card_number": "5892101760002549",
            "trial_enabled": bool(trial.get("enabled")),
            "trial_hours": int(trial.get("duration_hours") or 24),
            "trial_used": bool(u.get("trial_used")),
            "running": running,
        })

    @app.route("/api/shop/buy", methods=["POST"])
    def api_shop_buy():
        """ثبت درخواست خرید اشتراک (همان جریان ربات)."""
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        import time as _t
        from multisession import update_bot_data_from_thread, load_bot_config
        def _add(data):
            pending = data.setdefault("pending_payments", {})
            # درخواست تکراری نساز
            for old_pid, info in pending.items():
                if info.get("user_id") == int(uid):
                    return old_pid
            new_pid = f"pay_{uid}_{int(_t.time())}"
            pending[new_pid] = {
                "user_id": int(uid),
                "status": "awaiting_admin_approval",
                "created_at": _t.time(),
                "source": "webpanel",
            }
            return new_pid

        pid = update_bot_data_from_thread(_add)
        cfg = load_bot_config()
        sub = cfg.get("subscription") or {}
        _log(uid, "shop", f"درخواست خرید #{pid}")
        return jsonify({
            "ok": True,
            "payment_id": pid,
            "message": "درخواست خرید برای ادمین ارسال شد. بعد از تایید، شماره کارت اعلام می‌شود.",
            "price": int(sub.get("price_toman") or 50000),
            "days": int(sub.get("duration_days") or 30),
            "card_number": "5892101760002549",
        })

    @app.route("/api/shop/trial", methods=["POST"])
    def api_shop_trial():
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        import time as _t
        from multisession import load_bot_config, update_bot_data_from_thread, is_admin
        cfg = load_bot_config()
        trial = cfg.get("trial") or {}
        if not trial.get("enabled"):
            return jsonify({"ok": False, "error": "trial_disabled"}), 400
        hours = int(trial.get("duration_hours") or 24)

        def _grant(data):
            u = data.setdefault("users", {}).setdefault(str(uid), {})
            if u.get("trial_used") and not is_admin(uid, cfg):
                return None
            u["subscription_expire"] = max(float(u.get("subscription_expire") or 0), _t.time()) + hours * 3600
            u["trial_used"] = True
            return u["subscription_expire"]

        expire_at = update_bot_data_from_thread(_grant)
        if expire_at is None:
            return jsonify({"ok": False, "error": "trial_used"}), 400
        _log(uid, "shop", f"فعال‌سازی تست {hours}h")
        return jsonify({"ok": True, "expire_at": expire_at, "expire_str": _fmt_expire(expire_at)})

    @app.route("/api/shop/activate", methods=["POST"])
    def api_shop_activate():
        """تلاش برای resume/start سشن کاربر از طریق دستور به نود یا فلگ."""
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        from multisession import load_bot_data, can_user_access, load_bot_config
        cfg = load_bot_config()
        data = load_bot_data()
        if not can_user_access(uid, cfg, data):
            return jsonify({"ok": False, "error": "no_subscription", "message": "اشتراک فعال ندارید."}), 403
        # درخواست start به کلاستر اگر نود دارد
        try:
            import cluster
            rec = cluster.get_user(uid)
            nid = rec.get("node")
            if nid is not None:
                cluster.send_cmd(int(nid), int(uid), "start")
        except Exception:
            pass
        # فلگ برای bot_manager (process_web_requests)
        from multisession import update_bot_data_from_thread
        update_bot_data_from_thread(
            lambda d: d.setdefault("users", {}).setdefault(str(uid), {}).update(web_activate_request=time.time()))
        _log(uid, "shop", "درخواست فعال‌سازی سلف")
        return jsonify({"ok": True, "message": "درخواست فعال‌سازی ثبت شد. اگر سشن ذخیره شده باشد طی چند لحظه بالا می‌آید."})

    @app.route("/api/logs")

    def api_logs():
        uid = _require_user()
        if not uid:
            return jsonify({"ok": False, "error": "auth"}), 401
        limit = request.args.get("limit", 40, type=int)
        from modules.eventlog import get_events
        return jsonify({"ok": True, "events": get_events(uid, limit=limit)})

    @app.route("/api/admin/user", methods=["POST"])
    def api_admin_user():
        if not _require_admin():
            return jsonify({"ok": False, "error": "auth"}), 401
        data = request.get_json(silent=True) or {}
        try:
            uid = int(data.get("uid"))
        except Exception:
            return jsonify({"ok": False, "error": "uid"}), 400
        action = str(data.get("action", ""))
        import cluster
        rec = cluster.get_user(uid) or {}

        if action == "ban":
            rec["banned"] = True
            cluster.put_user(uid, rec)
            if rec.get("node") is not None:
                cluster.send_cmd(int(rec["node"]), uid, "stop")
            _log(uid, "admin", "ban")
        elif action == "unban":
            rec["banned"] = False
            cluster.put_user(uid, rec)
            _log(uid, "admin", "unban")
        elif action == "pause":
            rec["paused"] = True
            cluster.put_user(uid, rec)
            if rec.get("node") is not None:
                cluster.send_cmd(int(rec["node"]), uid, "pause")
            _log(uid, "admin", "pause")
        elif action == "resume":
            rec["paused"] = False
            cluster.put_user(uid, rec)
            if rec.get("node") is not None:
                cluster.send_cmd(int(rec["node"]), uid, "resume")
            _log(uid, "admin", "resume")
        elif action == "extend":
            days = int(data.get("days") or 30)
            now = time.time()
            base = max(float(rec.get("expire_at") or 0), now)
            rec["expire_at"] = base + days * 86400
            cluster.put_user(uid, rec)
            _log(uid, "admin", f"extend +{days}d")
        elif action == "move_node":
            try:
                nid = int(data.get("node"))
            except Exception:
                return jsonify({"ok": False, "error": "node"}), 400
            old = rec.get("node")
            if old is not None:
                cluster.send_cmd(int(old), uid, "stop")
            rec["node"] = nid
            cluster.put_user(uid, rec)
            cluster.send_cmd(nid, uid, "start")
            _log(uid, "admin", f"move node {old} → {nid}")
        elif action == "clear_node":
            old = rec.get("node")
            if old is not None:
                cluster.send_cmd(int(old), uid, "stop")
            rec["node"] = None
            cluster.put_user(uid, rec)
            _log(uid, "admin", "clear node")
        else:
            return jsonify({"ok": False, "error": "action"}), 400
        return jsonify({"ok": True, "uid": uid, "action": action, "rec": {
            "banned": bool(rec.get("banned")),
            "paused": bool(rec.get("paused")),
            "node": rec.get("node"),
            "expire_at": rec.get("expire_at"),
            "expire_str": _fmt_expire(rec.get("expire_at")),
            "state": cluster.user_state(rec),
        }})

    @app.route("/api/admin/logs")
    def api_admin_logs():
        if not _require_admin():
            return jsonify({"ok": False, "error": "auth"}), 401
        from modules.eventlog import get_events
        uid = request.args.get("uid", type=int)
        return jsonify({"ok": True, "events": get_events(uid, limit=80)})


    @app.route("/api/admin/force_join", methods=["GET", "POST"])
    def api_admin_force_join():
        if not _require_admin():
            return jsonify({"ok": False, "error": "auth"}), 401
        from multisession import load_bot_config, save_bot_config
        cfg = load_bot_config()
        fj = cfg.get("force_join") if isinstance(cfg.get("force_join"), dict) else {
            "enabled": False, "channels": [], "text": "برای استفاده عضو کانال شوید."
        }
        if request.method == "GET":
            return jsonify({
                "ok": True,
                "force_join": fj,
                "channel_url": cfg.get("channel_url") or "",
                "anime_gif_enabled": bool(cfg.get("anime_gif_enabled", True)),
            })
        data = request.get_json(silent=True) or {}
        if "enabled" in data:
            fj["enabled"] = bool(data["enabled"])
        if "text" in data:
            fj["text"] = str(data["text"])[:500]
        if "channels" in data and isinstance(data["channels"], list):
            fj["channels"] = [str(c).strip() for c in data["channels"] if str(c).strip()]
        if "add_channel" in data and str(data["add_channel"]).strip():
            ch = str(data["add_channel"]).strip()
            chans = list(fj.get("channels") or [])
            if ch not in chans:
                chans.append(ch)
            fj["channels"] = chans
            fj["enabled"] = True
        if "remove_channel" in data and str(data["remove_channel"]).strip():
            ch = str(data["remove_channel"]).strip()
            fj["channels"] = [c for c in (fj.get("channels") or []) if c != ch]
        if "channel_url" in data:
            cfg["channel_url"] = str(data["channel_url"]).strip()
        if "anime_gif_enabled" in data:
            cfg["anime_gif_enabled"] = bool(data["anime_gif_enabled"])
        cfg["force_join"] = fj
        save_bot_config(cfg)
        _log(None, "admin", f"force_join updated enabled={fj.get('enabled')}")
        return jsonify({"ok": True, "force_join": fj, "channel_url": cfg.get("channel_url") or ""})

    @app.route("/api/health")

    def health():
        return jsonify({"ok": True, "version": VERSION, "uptime": int(time.time() - STARTED)})

    return app


_app = None
_thread = None


def start(host: str = "0.0.0.0", port: int | None = None):
    global _app, _thread
    if _thread and _thread.is_alive():
        return _app
    port = int(port or os.getenv("PANEL_PORT") or os.getenv("PORT") or 8080)
    _app = create_app()

    def _run():
        log.info("Web panel on %s:%s", host, port)
        try:
            from werkzeug.serving import WSGIRequestHandler
            WSGIRequestHandler.log_request = lambda *a, **k: None  # type: ignore
        except Exception:
            pass
        _app.run(host=host, port=port, threaded=True, use_reloader=False)

    _thread = threading.Thread(target=_run, name="meowace-webpanel", daemon=True)
    _thread.start()
    return _app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app = create_app()
    port = int(os.getenv("PORT", os.getenv("PANEL_PORT", "8080")))
    app.run(host="0.0.0.0", port=port, threaded=True)
