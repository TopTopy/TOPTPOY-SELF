"""
Multi-session subscription system (admin + user helpers).

Architecture for Railway:
- Owner runs the main MeowNexus instance (this process).
- User StringSessions and subscription data live in PostgreSQL.
- Admin can approve payments, grant days, list users, revoke sessions.
- Interactive OTP login for customers is designed to run via BOT_TOKEN
  management bot (same process can host a minimal bot handler).

Full per-user concurrent Telethon clients on a single Railway service
is limited by memory; recommended pattern:
  1) Store sessions in DB after login
  2) Run user workloads on Node services / separate workers
  3) Or keep a small pool of active sessions in this process
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from core import cluster
from core.decorators import command
from core.utils import esc, fa_num, now

log = logging.getLogger("nexus.multi")


def _utc() -> datetime:
    return datetime.now(timezone.utc)


async def _ensure_user(db, user_id: int) -> None:
    async with db.pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO nx_users (user_id) VALUES ($1)
            ON CONFLICT (user_id) DO NOTHING
            """,
            user_id,
        )



async def _store_session(db, user_id: int, session_plain: str) -> None:
    """Encrypt session with HOST_KEY when available, then save."""
    try:
        stored = cluster.enc(session_plain)
    except Exception:
        stored = session_plain
    async with db.pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE nx_users
            SET session_str = $2, status = 'active', updated_at = NOW()
            WHERE user_id = $1
            """,
            user_id,
            stored,
        )


async def _assign_after_activate(db, user_id: int) -> Optional[int]:
    """Assign user to a live node after subscription activation."""
    try:
        await cluster.ensure_cluster_tables(db)
        nid = await cluster.assign_user(db, user_id)
        if nid is not None:
            log.info("user %s assigned to node %s", user_id, nid)
        return nid
    except Exception as exc:  # noqa: BLE001
        log.warning("assign_user failed for %s: %s", user_id, exc)
        return None


@command("کاربران سلف", "list users", category="مولتی", description="لیست کاربران مولتی‌سشن")
async def list_users(ctx):
    if not ctx.bot.db.connected:
        await ctx.reply("دیتابیس وصل نیست.")
        return
    async with ctx.bot.db.pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT user_id, plan, status, expires_at, balance FROM nx_users ORDER BY updated_at DESC LIMIT 30"
        )
    if not rows:
        await ctx.reply("هنوز کاربری ثبت نشده.")
        return
    lines = []
    for r in rows:
        exp = r["expires_at"].strftime("%Y-%m-%d") if r["expires_at"] else "—"
        lines.append(
            f"• `{r['user_id']}` · {r['status']} · {r['plan']} · انقضا {exp} · موجودی {fa_num(r['balance'])}"
        )
    await ctx.reply("👥 کاربران:\n" + "\n".join(lines))


@command("اعطای اشتراک", "grant sub", category="مولتی", usage=".اعطای اشتراک USER_ID DAYS")
async def grant_sub(ctx):
    parts = (ctx.args or "").split()
    if len(parts) < 2 or not parts[0].isdigit() or not parts[1].isdigit():
        await ctx.reply("فرمت: `.اعطای اشتراک 123456789 30`")
        return
    uid, days = int(parts[0]), int(parts[1])
    await _ensure_user(ctx.bot.db, uid)
    exp = _utc() + timedelta(days=days)
    async with ctx.bot.db.pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE nx_users
            SET plan = 'paid', status = 'active', expires_at = $2, updated_at = NOW()
            WHERE user_id = $1
            """,
            uid,
            exp,
        )
    nid = await _assign_after_activate(ctx.bot.db, uid)
    node_txt = f" · Node `{nid}`" if nid is not None else " · (هنوز Node زنده‌ای برای تخصیص نیست)"
    await ctx.reply(
        f"✅ اشتراک {fa_num(days)} روزه برای `{uid}` فعال شد تا {exp.date()}.{node_txt}"
    )


@command("لغو اشتراک", "revoke sub", category="مولتی", usage=".لغو اشتراک USER_ID")
async def revoke_sub(ctx):
    parts = (ctx.args or "").split()
    if not parts or not parts[0].isdigit():
        await ctx.reply("آیدی عددی کاربر را بفرست.")
        return
    uid = int(parts[0])
    async with ctx.bot.db.pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE nx_users
            SET status = 'inactive', plan = 'none', session_str = NULL, updated_at = NOW()
            WHERE user_id = $1
            """,
            uid,
        )
    try:
        await cluster.release_user(ctx.bot.db, uid)
    except Exception as exc:  # noqa: BLE001
        log.warning("release_user %s: %s", uid, exc)
    await ctx.reply(f"🚫 اشتراک `{uid}` لغو، سشن پاک و از Node آزاد شد.")


@command("افزودن موجودی", "add balance", category="مولتی", usage=".افزودن موجودی USER_ID AMOUNT")
async def add_balance(ctx):
    parts = (ctx.args or "").split()
    if len(parts) < 2 or not parts[0].isdigit() or not parts[1].isdigit():
        await ctx.reply("فرمت: `.افزودن موجودی 123456789 50000`")
        return
    uid, amount = int(parts[0]), int(parts[1])
    await _ensure_user(ctx.bot.db, uid)
    async with ctx.bot.db.pool.acquire() as conn:
        await conn.execute(
            "UPDATE nx_users SET balance = balance + $2, updated_at = NOW() WHERE user_id = $1",
            uid,
            amount,
        )
    await ctx.reply(f"💰 {fa_num(amount)} به موجودی `{uid}` اضافه شد.")


@command("وایت‌لیست", "whitelist add", category="مولتی", usage=".وایت‌لیست USER_ID")
async def whitelist_add(ctx):
    parts = (ctx.args or "").split()
    if not parts or not parts[0].isdigit():
        await ctx.reply("آیدی عددی را بفرست.")
        return
    uid = int(parts[0])
    async with ctx.bot.db.pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO nx_whitelist (user_id) VALUES ($1)
            ON CONFLICT DO NOTHING
            """,
            uid,
        )
    await ctx.reply(f"✅ `{uid}` به وایت‌لیست اضافه شد.")


@command("حذف وایت‌لیست", "whitelist del", category="مولتی", usage=".حذف وایت‌لیست USER_ID")
async def whitelist_del(ctx):
    parts = (ctx.args or "").split()
    if not parts or not parts[0].isdigit():
        await ctx.reply("آیدی عددی را بفرست.")
        return
    uid = int(parts[0])
    async with ctx.bot.db.pool.acquire() as conn:
        await conn.execute("DELETE FROM nx_whitelist WHERE user_id = $1", uid)
    await ctx.reply(f"حذف شد: `{uid}`")


@command("ثبت فیش", "submit receipt", category="مولتی", description="کاربر: ثبت درخواست خرید")
async def submit_receipt(ctx):
    """User-facing: record a pending payment for admin review."""
    parts = (ctx.args or "").split()
    days = int(parts[0]) if parts and parts[0].isdigit() else 30
    amount = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    uid = ctx.bot.owner_id  # in single-session this is owner; multi uses sender
    if hasattr(ctx.event, "sender_id") and ctx.event.sender_id:
        uid = ctx.event.sender_id
    await _ensure_user(ctx.bot.db, uid)
    async with ctx.bot.db.pool.acquire() as conn:
        rid = await conn.fetchval(
            """
            INSERT INTO nx_payments (user_id, amount, days, status)
            VALUES ($1, $2, $3, 'pending') RETURNING id
            """,
            uid,
            amount,
            days,
        )
    await ctx.reply(
        f"🧾 درخواست #{rid} ثبت شد ({fa_num(days)} روز / {fa_num(amount)}).\n"
        f"ادمین با `.تایید فیش {rid}` تایید می‌کند."
    )


@command("تایید فیش", "approve payment", category="مولتی", usage=".تایید فیش PAYMENT_ID")
async def approve_payment(ctx):
    parts = (ctx.args or "").split()
    if not parts or not parts[0].isdigit():
        await ctx.reply("شماره فیش را بفرست.")
        return
    pid = int(parts[0])
    async with ctx.bot.db.pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM nx_payments WHERE id = $1", pid)
        if not row:
            await ctx.reply("فیش پیدا نشد.")
            return
        if row["status"] == "approved":
            await ctx.reply("قبلاً تایید شده.")
            return
        await conn.execute("UPDATE nx_payments SET status = 'approved' WHERE id = $1", pid)
        exp = _utc() + timedelta(days=int(row["days"]))
        await conn.execute(
            """
            INSERT INTO nx_users (user_id, plan, status, expires_at, updated_at)
            VALUES ($1, 'paid', 'active', $2, NOW())
            ON CONFLICT (user_id) DO UPDATE
            SET plan = 'paid', status = 'active',
                expires_at = GREATEST(COALESCE(nx_users.expires_at, NOW()), $2),
                updated_at = NOW()
            """,
            row["user_id"],
            exp,
        )
    nid = await _assign_after_activate(ctx.bot.db, int(row["user_id"]))
    node_txt = f" · Node `{nid}`" if nid is not None else " · (Node زنده نیست — بعد از بالا آمدن Node تخصیص می‌شود)"
    await ctx.reply(
        f"✅ فیش #{pid} تایید و اشتراک کاربر `{row['user_id']}` فعال شد.{node_txt}"
    )


@command("فیش‌های در انتظار", "pending payments", category="مولتی")
async def pending_payments(ctx):
    if not ctx.bot.db.connected:
        await ctx.reply("دیتابیس وصل نیست.")
        return
    async with ctx.bot.db.pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id, user_id, amount, days, created_at
            FROM nx_payments WHERE status = 'pending'
            ORDER BY id DESC LIMIT 20
            """
        )
    if not rows:
        await ctx.reply("📭 فیش در انتظاری نیست.")
        return
    lines = ["🧾 <b>فیش‌های در انتظار</b>", "━━━━━━━━━━━━━━━━"]
    for r in rows:
        lines.append(
            f"#{r['id']} · کاربر <code>{r['user_id']}</code> · "
            f"{fa_num(r['days'])} روز · {fa_num(r['amount'])}"
        )
    lines.append("\nتایید: <code>.تایید فیش ID</code>")
    await ctx.reply("\n".join(lines))


@command("ثبت سشن کاربر", "set user session", category="مولتی", usage=".ثبت سشن کاربر USER_ID STRING")
async def set_user_session(ctx):
    parts = (ctx.args or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[0].isdigit():
        await ctx.reply("فرمت: `.ثبت سشن کاربر USER_ID STRING_SESSION`")
        return
    uid = int(parts[0])
    session = parts[1].strip()
    await _ensure_user(ctx.bot.db, uid)
    await _store_session(ctx.bot.db, uid, session)
    nid = await _assign_after_activate(ctx.bot.db, uid)
    node_txt = f" · Node `{nid}`" if nid is not None else " · منتظر Node"
    await ctx.reply(f"✅ سشن کاربر `{uid}` (رمزنگاری‌شده) ذخیره شد{node_txt}.")


@command("ریستارت سلف", "restart self", category="مولتی", usage=".ریستارت سلف USER_ID")
async def restart_self_cmd(ctx):
    parts = (ctx.args or "").split()
    if not parts or not parts[0].isdigit():
        await ctx.reply("آیدی کاربر را بده.")
        return
    uid = int(parts[0])
    row = await ctx.bot.db.fetchrow(
        "SELECT node_id FROM nx_assignments WHERE user_id=$1 AND status='active'", uid
    )
    if not row:
        await ctx.reply("این کاربر به Nodeی تخصیص داده نشده.")
        return
    await cluster.send_cmd(ctx.bot.db, int(row["node_id"]), uid, "restart")
    await ctx.reply(f"♻️ دستور ریستارت برای `{uid}` به Node `{row['node_id']}` ارسال شد.")


@command("وضعیت نودها", "nodes status", category="مولتی")
async def nodes_status(ctx):
    if not ctx.bot.db.connected:
        await ctx.reply("دیتابیس وصل نیست.")
        return
    try:
        await cluster.ensure_cluster_tables(ctx.bot.db)
        rows = await ctx.bot.db.fetch(
            """
            SELECT node_id, capacity, load_count, last_seen
            FROM nx_nodes ORDER BY node_id
            """
        )
    except Exception as exc:  # noqa: BLE001
        await ctx.reply(f"خطا: {esc(exc)}")
        return
    if not rows:
        await ctx.reply("هنوز Nodeی ثبت نشده. با `ROLE=node NODE_ID=1` یک سرویس بالا بیاور.")
        return
    lines = ["🖥 <b>وضعیت Nodeها</b>", "━━━━━━━━━━━━━━━━"]
    now_ts = _utc()
    for r in rows:
        last = r["last_seen"]
        alive = bool(last and (now_ts - last.replace(tzinfo=timezone.utc)).total_seconds() < 180)
        flag = "🟢" if alive else "🔴"
        lines.append(
            f"{flag} Node <b>{r['node_id']}</b> · "
            f"load {fa_num(r['load_count'])}/{fa_num(r['capacity'])} · "
            f"seen {last}"
        )
    await ctx.reply("\n".join(lines))


@command("راهنما مولتی", "multi help", category="مولتی")
async def multi_help(ctx):
    await ctx.reply(
        "🏗 <b>سیستم مولتی‌سشن / فروش اشتراک</b>\n"
        "━━━━━━━━━━━━━━━━\n"
        "<b>ادمین</b>\n"
        "• <code>.کاربران سلف</code>\n"
        "• <code>.اعطای اشتراک USER_ID DAYS</code>\n"
        "• <code>.لغو اشتراک USER_ID</code>\n"
        "• <code>.ثبت سشن کاربر USER_ID STRING</code>\n"
        "• <code>.افزودن موجودی USER_ID AMOUNT</code>\n"
        "• <code>.وایت‌لیست USER_ID</code> / <code>.حذف وایت‌لیست USER_ID</code>\n"
        "• <code>.فیش‌های در انتظار</code> / <code>.تایید فیش ID</code>\n"
        "• <code>.وضعیت نودها</code>\n"
        "━━━━━━━━━━━━━━━━\n"
        "<b>کاربر</b>\n"
        "• <code>.ثبت فیش DAYS AMOUNT</code>\n"
        "━━━━━━━━━━━━━━━━\n"
        "بعد از فعال‌سازی، کاربر به کم‌بارترین Node زنده تخصیص می‌یابد.\n"
        "Node با <code>ROLE=node NODE_ID=1</code> سشن‌ها را لود می‌کند.\n"
        "جزئیات: <code>DEPLOY.md</code> · داشبورد وب هم Nodeها را نشان می‌دهد."
    )


def setup(bot: Any) -> None:
    log.info("multisession plugin loaded")
