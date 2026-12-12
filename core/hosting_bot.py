"""
Management bot on Main (TOP TOPY style):

- /start, /login  → OTP login (phone → code → 2FA) → encrypted session → assign node
- /panelbot TOKEN → register personal panel bot for the user
- /status         → subscription + node status

Requires BOT_TOKEN + API_ID + API_HASH + DATABASE_URL + HOST_KEY.
Started from main.py when ROLE is main/single and BOT_TOKEN is set.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import time
from typing import Any, Optional

from telethon import TelegramClient, events
from telethon.errors import SessionPasswordNeededError
from telethon.sessions import StringSession
from telethon.tl.custom import Button

from core import cluster

log = logging.getLogger("nexus.hosting_bot")

# uid -> login state
_login: dict[int, dict[str, Any]] = {}
_TTL = 15 * 60


def _clean_phone(raw: str) -> str:
    phone = re.sub(r"[\s\-()]", "", raw or "")
    if phone and not phone.startswith("+"):
        phone = "+" + phone
    return phone


def _phone_kb():
    return [[Button.request_phone("📱 اشتراک‌گذاری شماره", resize=True, single_use=True)]]


def _keypad(buf: str = ""):
    rows = []
    for r in (("1", "2", "3"), ("4", "5", "6"), ("7", "8", "9"), ("←", "0", "✓")):
        rows.append([Button.inline(x, f"k:{x}".encode()) for x in r])
    rows.append([Button.inline("انصراف", b"k:cancel")])
    return rows


async def _ensure_user_row(db, uid: int) -> None:
    await db.execute(
        "INSERT INTO nx_users (user_id) VALUES ($1) ON CONFLICT (user_id) DO NOTHING",
        uid,
    )


async def _ensure_pbot_columns(db) -> None:
    for col, typ in (
        ("pbot_token", "TEXT"),
        ("pbot_user", "TEXT"),
        ("pbot_fp", "TEXT"),
        ("phone", "TEXT"),
    ):
        try:
            await db.execute(f"ALTER TABLE nx_users ADD COLUMN IF NOT EXISTS {col} {typ}")
        except Exception:
            pass


async def save_session_and_activate(
    db,
    uid: int,
    session: str,
    days: int = 30,
    phone: str = "",
    name: str = "",
) -> Optional[int]:
    await _ensure_user_row(db, uid)
    await _ensure_pbot_columns(db)
    stored = cluster.enc(session)
    await db.execute(
        """
        UPDATE nx_users
        SET session_str = $2,
            status = 'active',
            plan = CASE WHEN plan = 'none' OR plan IS NULL THEN 'paid' ELSE plan END,
            expires_at = GREATEST(COALESCE(expires_at, NOW()), NOW()) + ($3 || ' days')::interval,
            phone = COALESCE(NULLIF($4, ''), phone),
            updated_at = NOW()
        WHERE user_id = $1
        """,
        uid,
        stored,
        str(int(days)),
        phone or "",
    )
    await cluster.ensure_cluster_tables(db)
    return await cluster.assign_user(db, uid)


async def set_panel_bot(db, uid: int, token: str, api_id: int, api_hash: str,
                        expected_username: Optional[str] = None) -> tuple[bool, str]:
    await _ensure_pbot_columns(db)
    if token.lower() in {"off", "حذف", "delete"}:
        await db.execute(
            "UPDATE nx_users SET pbot_token=NULL, pbot_user=NULL, pbot_fp=NULL WHERE user_id=$1",
            uid,
        )
        row = await db.fetchrow("SELECT node_id FROM nx_assignments WHERE user_id=$1", uid)
        if row:
            await cluster.send_cmd(db, int(row["node_id"]), uid, "restart")
        return True, "✅ ربات پنل حذف شد."

    token = token.strip()
    if not re.fullmatch(r"\d{6,12}:[A-Za-z0-9_-]{30,}", token):
        return False, "❌ فرمت توکن درست نیست."

    c = TelegramClient(StringSession(), api_id, api_hash)
    try:
        await c.start(bot_token=token)
        me = await c.get_me()
    except Exception as exc:
        log.info("panelbot validate failed: %s", type(exc).__name__)
        return False, "❌ توکن معتبر نیست یا باطل شده."
    finally:
        try:
            await c.disconnect()
        except Exception:
            pass

    actual = (getattr(me, "username", None) or "").lstrip("@")
    if not actual:
        return False, "❌ ربات یوزرنیم ندارد."
    if expected_username and expected_username.lstrip("@").casefold() != actual.casefold():
        return False, f"❌ یوزرنیم واقعی توکن: @{actual}"

    fp = hashlib.sha256(token.encode()).hexdigest()
    clash = await db.fetchrow(
        "SELECT user_id FROM nx_users WHERE pbot_fp=$1 AND user_id<>$2", fp, uid
    )
    if clash:
        return False, "❌ این ربات قبلاً برای کاربر دیگری ثبت شده."

    await _ensure_user_row(db, uid)
    await db.execute(
        """
        UPDATE nx_users
        SET pbot_token=$2, pbot_user=$3, pbot_fp=$4, updated_at=NOW()
        WHERE user_id=$1
        """,
        uid,
        cluster.enc(token),
        actual,
        fp,
    )
    row = await db.fetchrow("SELECT node_id FROM nx_assignments WHERE user_id=$1", uid)
    if row:
        await cluster.send_cmd(db, int(row["node_id"]), uid, "restart")
    warn = "\n⚠️ در BotFather حتماً /setinline را بزنید."
    return True, (
        f"✅ ربات پنل ثبت شد: @{actual}\n"
        "توکن رمز شد و پیام توکن را پاک کنید.\n"
        "حدود یک دقیقه بعد `.پنل` را بزنید."
        f"{warn}"
    )


class HostingBot:
    def __init__(self, api_id: int, api_hash: str, token: str, db: Any, default_days: int = 30):
        self.api_id = api_id
        self.api_hash = api_hash
        self.token = token
        self.db = db
        self.default_days = default_days
        self.client: Optional[TelegramClient] = None
        self._task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        await cluster.ensure_cluster_tables(self.db)
        await _ensure_pbot_columns(self.db)
        self.client = TelegramClient(StringSession(), self.api_id, self.api_hash)
        await self.client.start(bot_token=self.token)
        me = await self.client.get_me()
        log.info("hosting bot online @%s", me.username)
        self._register()
        self._task = asyncio.create_task(self._gc_loop(), name="hosting-gc")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        for st in list(_login.values()):
            c = st.get("client")
            if c:
                try:
                    await c.disconnect()
                except Exception:
                    pass
        _login.clear()
        if self.client:
            await self.client.disconnect()

    async def _gc_loop(self) -> None:
        while True:
            await asyncio.sleep(60)
            now = time.time()
            for uid in [u for u, s in _login.items() if now - s.get("ts", 0) > _TTL]:
                await self._drop_login(uid)

    async def _drop_login(self, uid: int) -> None:
        st = _login.pop(uid, None)
        if st and st.get("client"):
            try:
                await st["client"].disconnect()
            except Exception:
                pass

    def _register(self) -> None:
        bot = self.client
        assert bot is not None

        @bot.on(events.NewMessage(pattern=r"^/(start|login|ورود)(?:@\w+)?"))
        async def on_start(event):  # noqa: ANN001
            uid = event.sender_id
            await self._drop_login(uid)
            _login[uid] = {"step": "phone", "ts": time.time(), "days": self.default_days}
            await event.respond(
                "📱 برای اتصال اکانت سلف، شماره را بفرستید یا دکمه را بزنید.\n"
                "فرمت: <code>+98912...</code>",
                buttons=_phone_kb(),
                parse_mode="html",
            )


        @bot.on(events.NewMessage(pattern=r"^/(webpanel|وبپنل|پنل\s*وب)(?:@\w+)?"))
        async def on_webpanel(event):  # noqa: ANN001
            from core.panel_auth import make_code, public_url
            uid = event.sender_id
            code = make_code(uid)
            base = public_url() or "(دامنه Railway را در PANEL_URL بگذار)"
            link = f"{base}/u/login?uid={uid}&code={code}" if base.startswith("http") else ""
            text = (
                "🌐 <b>وب‌پنل اختصاصی شما</b>\n"
                f"آیدی: <code>{uid}</code>\n"
                f"کد ورود (۱۵ دقیقه):\n<code>{code}</code>\n"
            )
            if link:
                text += f"\n🔗 <a href=\"{link}\">ورود مستقیم</a>\nیا برو به /u/login و کد را وارد کن."
            else:
                text += "\nدر مرورگر برو به مسیر <code>/u/login</code> و آیدی + کد را بزن."
            await event.respond(text, parse_mode="html", link_preview=False)

        @bot.on(events.NewMessage(pattern=r"^/(status|وضعیت)(?:@\w+)?"))
        async def on_status(event):  # noqa: ANN001
            uid = event.sender_id
            row = await self.db.fetchrow(
                """
                SELECT u.status, u.expires_at, u.plan, u.pbot_user, a.node_id, r.running
                FROM nx_users u
                LEFT JOIN nx_assignments a ON a.user_id = u.user_id
                LEFT JOIN nx_runtime r ON r.user_id = u.user_id
                WHERE u.user_id = $1
                """,
                uid,
            )
            if not row:
                await event.respond("هنوز ثبت نشده‌اید. /login")
                return
            await event.respond(
                f"📊 وضعیت شما\n"
                f"• پلن: {row['plan']}\n"
                f"• وضعیت: {row['status']}\n"
                f"• انقضا: {row['expires_at']}\n"
                f"• Node: {row['node_id'] or '—'}\n"
                f"• در حال اجرا: {'بله' if row['running'] else 'خیر'}\n"
                f"• پنل‌بات: @{row['pbot_user'] or '—'}"
            )

        @bot.on(events.NewMessage(pattern=r"^/(panelbot|پنل‌بات|پنل بات)(?:@\w+)?(?:\s|$)"))
        async def on_panelbot(event):  # noqa: ANN001
            uid = event.sender_id
            text = (event.raw_text or "").split(maxsplit=1)
            if len(text) < 2:
                await event.respond(
                    "راهنما:\n"
                    "۱) @BotFather → /newbot\n"
                    "۲) /setinline روی ربات\n"
                    "۳) <code>/panelbot TOKEN</code>\n"
                    "حذف: <code>/panelbot off</code>",
                    parse_mode="html",
                )
                return
            rest = text[1].strip().split()
            token = rest[0]
            expected = rest[1] if len(rest) > 1 else None
            ok, msg = await set_panel_bot(
                self.db, uid, token, self.api_id, self.api_hash, expected
            )
            try:
                await event.delete()
            except Exception:
                pass
            await event.respond(msg)

        @bot.on(events.NewMessage(func=lambda e: e.contact is not None))
        async def on_contact(event):  # noqa: ANN001
            uid = event.sender_id
            st = _login.get(uid)
            if not st or st.get("step") != "phone":
                return
            phone = _clean_phone(event.contact.phone_number or "")
            await self._process(event, uid, st, phone)

        @bot.on(events.CallbackQuery(pattern=b"k:"))
        async def on_key(event):  # noqa: ANN001
            uid = event.sender_id
            st = _login.get(uid)
            if not st or st.get("step") != "code":
                await event.answer()
                return
            key = event.data.decode().split(":", 1)[1]
            if key == "cancel":
                await self._drop_login(uid)
                await event.edit("لغو شد.")
                return
            buf = st.get("buf", "")
            if key == "←":
                buf = buf[:-1]
            elif key == "✓":
                if len(buf) < 5:
                    await event.answer("کد ناقص است")
                    return
                await event.answer()
                await self._process(event, uid, st, buf)
                return
            else:
                if len(buf) < 8:
                    buf += key
            st["buf"] = buf
            st["ts"] = time.time()
            try:
                await event.edit(f"کد: <code>{buf or '—'}</code>", buttons=_keypad(buf), parse_mode="html")
            except Exception:
                pass
            await event.answer()

        @bot.on(events.NewMessage(func=lambda e: e.is_private and e.raw_text and not e.raw_text.startswith("/")))
        async def on_text(event):  # noqa: ANN001
            uid = event.sender_id
            st = _login.get(uid)
            if not st:
                return
            text = (event.raw_text or "").strip()
            if st.get("step") == "phone":
                await self._process(event, uid, st, _clean_phone(text))
            elif st.get("step") == "code":
                # prefer keypad; still accept typed code
                await self._process(event, uid, st, text)
            elif st.get("step") == "pass":
                try:
                    await event.delete()
                except Exception:
                    pass
                await self._process(event, uid, st, text)

    async def _process(self, event, uid: int, st: dict, text: str) -> None:
        try:
            if st["step"] == "phone":
                phone = _clean_phone(text)
                if len(phone) < 8:
                    await event.respond("شماره نامعتبر است.")
                    return
                if st.get("client"):
                    try:
                        await st["client"].disconnect()
                    except Exception:
                        pass
                c = TelegramClient(StringSession(), self.api_id, self.api_hash)
                await c.connect()
                try:
                    sent = await c.send_code_request(phone)
                except Exception as exc:
                    await c.disconnect()
                    await event.respond(f"ارسال کد ناموفق: {exc}")
                    return
                st.update(
                    step="code",
                    client=c,
                    phone=phone,
                    hash=sent.phone_code_hash,
                    buf="",
                    ts=time.time(),
                )
                tname = type(sent.type).__name__
                where = {
                    "SentCodeTypeApp": "داخل اپ تلگرام (چت Telegram)",
                    "SentCodeTypeSms": "پیامک",
                    "SentCodeTypeCall": "تماس",
                }.get(tname, tname)
                await event.respond(
                    f"✅ کد ارسال شد از طریق: {where}\n"
                    "با دکمه‌ها وارد کنید (تایپ مستقیم ممکن است کد را باطل کند).\nکد: —",
                    buttons=_keypad(),
                )
                return

            c = st.get("client")
            if not c:
                await event.respond("نشست لاگین منقضی شد. /login")
                await self._drop_login(uid)
                return

            if st["step"] == "code":
                try:
                    await c.sign_in(
                        st["phone"],
                        text.replace(" ", "").replace("-", ""),
                        phone_code_hash=st["hash"],
                    )
                except SessionPasswordNeededError:
                    st["step"] = "pass"
                    st["ts"] = time.time()
                    await event.respond("🔐 رمز دو مرحله‌ای را بفرستید (پیام پاک می‌شود).")
                    return
                except Exception as exc:
                    await event.respond(f"کد نادرست: {exc}")
                    return
            elif st["step"] == "pass":
                try:
                    await c.sign_in(password=text)
                except Exception as exc:
                    await event.respond(f"رمز نادرست: {exc}")
                    return

            sess = c.session.save()
            await c.disconnect()
            st.pop("client", None)
            sender = await event.get_sender()
            name = " ".join(
                x for x in [getattr(sender, "first_name", "") or "", getattr(sender, "last_name", "") or ""] if x
            )
            nid = await save_session_and_activate(
                self.db,
                uid,
                sess,
                days=int(st.get("days") or self.default_days),
                phone=st.get("phone") or "",
                name=name,
            )
            _login.pop(uid, None)
            node_txt = f"Node `{nid}`" if nid else "در انتظار Node زنده"
            await event.respond(
                "🎉 اکانت ثبت شد و سلف به‌زودی فعال می‌شود.\n"
                f"تخصیص: {node_txt}\n"
                "در هر چت `.راهنما` را بزنید.\n"
                "اختیاری: `/panelbot TOKEN` برای پنل دکمه‌ای."
            )
        except Exception:
            log.exception("login step failed for %s", uid)
            await event.respond("خطا در ورود. دوباره /login را بزنید.")
            await self._drop_login(uid)
