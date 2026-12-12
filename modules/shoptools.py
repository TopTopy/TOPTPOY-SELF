# -*- coding: utf-8 -*-
"""ولت بلاکچین، گیفت تلگرام، استعلام دیجی‌کالا — دستورات بدون نقطه."""
from __future__ import annotations

import json
import re
from modules.utils import load_json_setting, save_json_setting, convert_persian_digits

# بدون نقطه (اصلی) + با نقطه (سازگاری)
_RAW = (
    "ولت", "wallet",
    "گیفت", "گیفت‌ها", "gift", "gifts",
    "دیجی", "دیجیکالا", "digi", "digikala",
    "راهنماولت", "راهنما_ولت", "helpwallet",
)
COMMANDS = tuple(f".{c}" for c in _RAW) + _RAW


def _first_token(text: str) -> str:
    t = (text or "").replace("\u200c", "").strip()
    return t.split(None, 1)[0] if t else ""


def _norm_cmd(cmd: str) -> str:
    """برگرداندن کلید یکسان بدون نقطه."""
    c = (cmd or "").replace("\u200c", "").strip()
    if c.startswith("."):
        c = c[1:]
    return c.lower()


def is_shop_command(text: str) -> bool:
    first = _first_token(text)
    if not first:
        return False
    # exact match only (با یا بدون نقطه)
    bare = first[1:] if first.startswith(".") else first
    return first in COMMANDS or bare in _RAW


HELP_TEXT = (
    "╭──────────────────────────────╮\n"
    "│   🛍  **راهنمای ابزارها**   │\n"
    "╰──────────────────────────────╯\n"
    "\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "💼  **ولت**\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "استعلام موجودی زنجیره‌های اصلی:\n"
    "\n"
    "`ولت TON <آدرس>`\n"
    "`ولت TRX <آدرس>`\n"
    "`ولت ETH <آدرس>`\n"
    "`ولت BTC <آدرس>`\n"
    "\n"
    "ذخیره و مدیریت:\n"
    "`ولت ذخیره <نام> <آدرس>`\n"
    "`ولت لیست`\n"
    "`ولت حذف <نام>`\n"
    "\n"
    "مثال:\n"
    "`ولت TON EQ...`\n"
    "`ولت ذخیره اصلی EQ...`\n"
    "\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "🎁  **گیفت تلگرام**\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "لیست گیفت‌های ذخیره‌شده حساب خودت:\n"
    "\n"
    "`گیفت`\n"
    "\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "🛒  **دیجی‌کالا**\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "استعلام نام، قیمت و امتیاز کالا:\n"
    "\n"
    "`دیجی <کد کالا>`\n"
    "`دیجی <لینک محصول>`\n"
    "یا ریپلای روی پیام لینک + `دیجی`\n"
    "\n"
    "مثال:\n"
    "`دیجی 12345678`\n"
    "`دیجی https://www.digikala.com/product/dkp-12345678/`\n"
    "\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "💡 دستورات **بدون نقطه** نوشته می‌شوند.\n"
    "برای این راهنما: `راهنماولت`"
)


async def _http_get_json(url: str, headers=None, timeout: float = 18.0):
    headers = headers or {}
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url, headers=headers, timeout=aiohttp.ClientTimeout(total=timeout)
            ) as resp:
                if resp.status != 200:
                    return None, f"HTTP {resp.status}"
                return await resp.json(content_type=None), None
    except ImportError:
        import asyncio
        import urllib.request

        def _fetch():
            req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "ignore"))

        try:
            data = await asyncio.get_event_loop().run_in_executor(None, _fetch)
            return data, None
        except Exception as e:
            return None, str(e)
    except Exception as e:
        return None, str(e)


def _wallets_path(uid: int) -> str:
    return f"wallets_{uid}.json"


def _load_wallets(uid: int) -> dict:
    data = load_json_setting(_wallets_path(uid), default={})
    return data if isinstance(data, dict) else {}


def _save_wallets(uid: int, data: dict):
    save_json_setting(_wallets_path(uid), data)


def _detect_chain(addr: str) -> str | None:
    a = (addr or "").strip()
    if not a:
        return None
    if re.match(r"^(EQ|UQ)[A-Za-z0-9_-]{46}$", a) or a.startswith("0:"):
        return "ton"
    if re.match(r"^T[1-9A-HJ-NP-Za-km-z]{33}$", a):
        return "trx"
    if re.match(r"^0x[a-fA-F0-9]{40}$", a):
        return "eth"
    if re.match(r"^(bc1|[13])[a-zA-HJ-NP-Z0-9]{25,62}$", a):
        return "btc"
    return None


async def _balance_ton(addr: str) -> str:
    data, err = await _http_get_json(f"https://tonapi.io/v2/accounts/{addr}")
    if not data:
        return f"❌ TON: {err or 'no data'}"
    bal = data.get("balance")
    try:
        ton = int(bal) / 1e9
        return (
            "╭─ 💎 **TON** ─────────\n"
            f"│ `{addr[:10]}…{addr[-8:]}`\n"
            f"│ موجودی: **{ton:,.4f} TON**\n"
            "╰────────────────────"
        )
    except Exception:
        return f"❌ TON parse: {data}"


async def _balance_trx(addr: str) -> str:
    data, err = await _http_get_json(f"https://api.trongrid.io/v1/accounts/{addr}")
    if not data:
        return f"❌ TRX: {err or 'no data'}"
    rows = data.get("data") if isinstance(data, dict) else None
    if not rows:
        return (
            "╭─ 🔴 **TRX** ─────────\n"
            f"│ `{addr[:10]}…`\n"
            "│ موجودی: **0 TRX**\n"
            "╰────────────────────"
        )
    row = rows[0] if isinstance(rows, list) else rows
    sun = row.get("balance") or 0
    try:
        trx = int(sun) / 1e6
        return (
            "╭─ 🔴 **TRX** ─────────\n"
            f"│ `{addr[:10]}…{addr[-8:]}`\n"
            f"│ موجودی: **{trx:,.4f} TRX**\n"
            "╰────────────────────"
        )
    except Exception:
        return "❌ TRX parse error"


async def _balance_eth(addr: str) -> str:
    data, err = await _http_get_json(
        f"https://api.blockchair.com/ethereum/dashboards/address/{addr}"
    )
    if data and isinstance(data, dict) and data.get("data"):
        try:
            info = data["data"][addr.lower()]["address"]
            eth = int(info.get("balance") or 0) / 1e18
            return (
                "╭─ ⬡ **ETH** ─────────\n"
                f"│ `{addr[:10]}…{addr[-8:]}`\n"
                f"│ موجودی: **{eth:,.6f} ETH**\n"
                "╰────────────────────"
            )
        except Exception:
            pass
    data2, err2 = await _http_get_json(
        f"https://eth.blockscout.com/api?module=account&action=balance&address={addr}"
    )
    if data2 and str(data2.get("status")) == "1":
        try:
            eth = int(data2.get("result") or 0) / 1e18
            return (
                "╭─ ⬡ **ETH** ─────────\n"
                f"│ `{addr[:10]}…{addr[-8:]}`\n"
                f"│ موجودی: **{eth:,.6f} ETH**\n"
                "╰────────────────────"
            )
        except Exception:
            pass
    return f"❌ ETH: {err or err2 or 'no data'}"


async def _balance_btc(addr: str) -> str:
    data, err = await _http_get_json(f"https://blockstream.info/api/address/{addr}")
    if not data:
        return f"❌ BTC: {err or 'no data'}"
    try:
        funded = int(data.get("chain_stats", {}).get("funded_txo_sum") or 0)
        spent = int(data.get("chain_stats", {}).get("spent_txo_sum") or 0)
        btc = (funded - spent) / 1e8
        return (
            "╭─ ₿ **BTC** ─────────\n"
            f"│ `{addr[:10]}…{addr[-8:]}`\n"
            f"│ موجودی: **{btc:,.8f} BTC**\n"
            "╰────────────────────"
        )
    except Exception as e:
        return f"❌ BTC parse: {e}"


async def _wallet_balance(addr: str, chain: str | None = None) -> str:
    chain = (chain or _detect_chain(addr) or "").lower()
    if chain in ("ton", "تون"):
        return await _balance_ton(addr)
    if chain in ("trx", "tron", "ترون"):
        return await _balance_trx(addr)
    if chain in ("eth", "ethereum", "اتر", "اتریوم"):
        return await _balance_eth(addr)
    if chain in ("btc", "bitcoin", "بیتکوین", "بیت‌کوین"):
        return await _balance_btc(addr)
    return HELP_TEXT


async def _list_gifts(client, peer="me", limit: int = 20) -> str:
    from telethon import functions

    try:
        result = await client(functions.payments.GetSavedStarGiftsRequest(
            peer=peer,
            offset="",
            limit=min(max(limit, 1), 50),
        ))
    except AttributeError:
        return (
            "╭─ 🎁 **گیفت** ────────\n"
            "│ نسخه Telethon متد گیفت ندارد.\n"
            "│ لطفاً Telethon را به‌روز کن.\n"
            "╰────────────────────"
        )
    except Exception as e:
        return f"❌ دریافت گیفت: `{type(e).__name__}: {e}`"

    gifts = getattr(result, "gifts", None) or []
    count = getattr(result, "count", len(gifts))
    if not gifts:
        return (
            "╭─ 🎁 **گیفت** ────────\n"
            "│ گیفتی پیدا نشد.\n"
            "╰────────────────────"
        )

    lines = [
        "╭─ 🎁 **گیفت‌های تو** ───",
        f"│ نمایش {len(gifts)} از {count}",
        "├────────────────────",
    ]
    for i, g in enumerate(gifts[:limit], 1):
        gift = getattr(g, "gift", None) or g
        title = (
            getattr(gift, "title", None)
            or getattr(gift, "slug", None)
            or getattr(gift, "id", None)
            or type(gift).__name__
        )
        stars = getattr(gift, "stars", None) or getattr(g, "stars", None)
        unsaved = getattr(g, "unsaved", False)
        pin = "📌" if not unsaved else "•"
        star_s = f"  ⭐{stars}" if stars is not None else ""
        lines.append(f"│ {pin} {i}. {title}{star_s}")
    lines.append("╰────────────────────")
    return "\n".join(lines)


_DK_ID_RE = re.compile(r"(?:dkp-)?(\d{5,})")


def _extract_dk_id(text: str) -> str | None:
    t = convert_persian_digits(text or "")
    m = re.search(r"digikala\.com/product/[^/]*?dkp-(\d+)", t, re.I)
    if m:
        return m.group(1)
    m = re.search(r"digikala\.com/product/(\d+)", t, re.I)
    if m:
        return m.group(1)
    m = _DK_ID_RE.search(t.strip())
    if m:
        return m.group(1)
    return None


async def _digikala_product(pid: str) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json",
    }
    data, err = await _http_get_json(
        f"https://api.digikala.com/v2/product/{pid}/", headers=headers
    )
    if not data:
        data, err = await _http_get_json(
            f"https://api.digikala.com/v1/product/{pid}/", headers=headers
        )
    if not data:
        return f"❌ دیجی‌کالا: {err or 'no data'} — شناسه `{pid}`"

    product = None
    if isinstance(data, dict):
        product = (data.get("data") or {}).get("product") or data.get("product")
    if not product:
        return f"❌ پاسخ نامعتبر برای `{pid}`."

    title = product.get("title_fa") or product.get("title_en") or product.get("title") or "—"
    status = product.get("status")
    rating = (product.get("rating") or {}) if isinstance(product.get("rating"), dict) else {}
    rate = rating.get("rate")
    count = rating.get("count")
    price = None
    rrp = None
    variant = product.get("default_variant") or {}
    price_obj = (variant.get("price") or {}) if isinstance(variant, dict) else {}
    if isinstance(price_obj, dict):
        price = price_obj.get("selling_price") or price_obj.get("price")
        rrp = price_obj.get("rrp_price")
    if price is None and isinstance(product.get("price"), dict):
        price = product["price"].get("selling_price")

    def _toman(v):
        try:
            n = int(v)
            if n >= 1000:
                return f"{n // 10:,} تومان"
            return f"{n:,}"
        except Exception:
            return str(v)

    lines = [
        "╭─ 🛒 **دیجی‌کالا** ─────",
        f"│ کد: `{pid}`",
        f"│ {title}",
        "├────────────────────",
    ]
    if price is not None:
        lines.append(f"│ 💰 **{_toman(price)}**")
    if rrp and rrp != price:
        lines.append(f"│ قبل: {_toman(rrp)}")
    if rate is not None:
        lines.append(f"│ ⭐ {rate}" + (f" ({count} نظر)" if count else ""))
    if status:
        lines.append(f"│ وضعیت: `{status}`")
    lines.append(f"│ 🔗 digikala.com/product/dkp-{pid}/")
    lines.append("╰────────────────────")
    return "\n".join(lines)


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split(None, 2)
    raw_cmd = parts[0] if parts else ""
    cmd = _norm_cmd(raw_cmd)
    arg1 = parts[1] if len(parts) > 1 else ""
    arg2 = parts[2] if len(parts) > 2 else ""

    # راهنما — پنل دکمه‌ای
    if cmd in ("راهنماولت", "راهنما_ولت", "helpwallet", "راهنما", "help"):
        try:
            await send_shop_help_panel(event, int(uid), 0)
        except Exception:
            await event.respond(HELP_TEXT)
        return

    if cmd in ("ولت", "wallet"):
        sub = convert_persian_digits(arg1).lower()
        rest = (arg2 or "").strip()
        if not sub or sub in ("راهنما", "help"):
            try:
                await send_shop_help_panel(event, int(uid), 0)
            except Exception:
                await event.respond(HELP_TEXT)
            return
        if sub in ("لیست", "list"):
            w = _load_wallets(uid)
            if not w:
                await event.respond("📭 ولت ذخیره‌شده‌ای نیست.\nبا `ولت ذخیره نام آدرس` اضافه کن.")
                return
            lines = ["╭─ 💼 **ولت‌های ذخیره‌شده** ─"]
            for name, info in w.items():
                if isinstance(info, dict):
                    lines.append(f"│ **{name}** (`{info.get('chain', '?')}`)")
                    lines.append(f"│ `{info.get('address', '')}`")
                else:
                    lines.append(f"│ **{name}**: `{info}`")
            lines.append("╰────────────────────")
            await event.respond("\n".join(lines))
            return
        if sub in ("حذف", "del", "delete") and rest:
            w = _load_wallets(uid)
            if rest in w:
                w.pop(rest)
                _save_wallets(uid, w)
                await event.respond(f"✅ `{rest}` حذف شد.")
            else:
                await event.respond("⚠️ پیدا نشد.")
            return
        if sub in ("ذخیره", "save", "add") and rest:
            bits = rest.split(None, 1)
            if len(bits) < 2:
                await event.respond("⚠️ `ولت ذخیره نام آدرس`")
                return
            name, addr = bits[0], bits[1].strip()
            chain = _detect_chain(addr) or "unknown"
            w = _load_wallets(uid)
            w[name] = {"address": addr, "chain": chain}
            _save_wallets(uid, w)
            await event.respond(f"✅ ذخیره شد: **{name}** (`{chain}`)")
            return
        chain_map = {
            "ton": "ton", "تون": "ton",
            "trx": "trx", "tron": "trx", "ترون": "trx",
            "eth": "eth", "ethereum": "eth", "اتر": "eth", "اتریوم": "eth",
            "btc": "btc", "bitcoin": "btc", "بیتکوین": "btc", "بیت‌کوین": "btc",
        }
        if sub in chain_map and rest:
            status = await event.respond("⏳ در حال استعلام...")
            msg = await _wallet_balance(rest, chain_map[sub])
            await status.edit(msg)
            return
        w = _load_wallets(uid)
        if sub in w:
            info = w[sub]
            addr = info.get("address") if isinstance(info, dict) else info
            chain = info.get("chain") if isinstance(info, dict) else None
            status = await event.respond("⏳ در حال استعلام...")
            msg = await _wallet_balance(addr, chain)
            await status.edit(msg)
            return
        if _detect_chain(sub):
            status = await event.respond("⏳ در حال استعلام...")
            msg = await _wallet_balance(sub)
            await status.edit(msg)
            return
        await event.respond("⚠️ ورودی نامعتبر.\n" + HELP_TEXT)
        return

    if cmd in ("گیفت", "گیفت‌ها", "gift", "gifts"):
        status = await event.respond("🎁 در حال دریافت گیفت‌ها...")
        msg = await _list_gifts(client, peer="me", limit=20)
        try:
            await status.edit(msg)
        except Exception:
            await event.respond(msg)
        return

    if cmd in ("دیجی", "دیجیکالا", "digi", "digikala"):
        body = t.split(None, 1)[1] if len(t.split(None, 1)) > 1 else ""
        if event.is_reply and not body:
            reply = await event.get_reply_message()
            body = (reply.raw_text if reply else "") or ""
        pid = _extract_dk_id(body)
        if not pid:
            await event.respond(
                "╭─ 🛒 **دیجی‌کالا** ─────\n"
                "│ `دیجی 12345678`\n"
                "│ `دیجی <لینک محصول>`\n"
                "│ یا ریپلای + `دیجی`\n"
                "╰────────────────────"
            )
            return
        status = await event.respond("🛒 در حال دریافت اطلاعات کالا...")
        msg = await _digikala_product(pid)
        try:
            await status.edit(msg, link_preview=False)
        except Exception:
            await event.respond(msg)
        return

    await event.respond(HELP_TEXT)


# ═══════════════════════════════════════════════════════════
# پنل دکمه‌ای راهنما
# ═══════════════════════════════════════════════════════════

_attached_cb = set()


def build_shop_main_kb(owner: int, ctx: int = 0):
    """کیبورد منوی اصلی فروشگاهی با callback سیستم پنل (up|)."""
    from modules import userpanel as up
    from modules.ltmpanel import _btn
    kb = [
        [_btn("💼 ولت", up._cb(owner, "sh", "w", "", ctx), "b"),
         _btn("🎁 گیفت", up._cb(owner, "sh", "g", "", ctx), "b")],
        [_btn("🛒 دیجی‌کالا", up._cb(owner, "sh", "d", "", ctx), "g")],
        [_btn("📋 ولت‌های من", up._cb(owner, "sh", "list", "", ctx), "b")],
        [_btn("🔙 بازگشت", up._cb(owner, "sm", "", "", ctx), "r")],
    ]
    return kb


def build_shop_section_kb(owner: int, section: str, ctx: int = 0):
    from modules import userpanel as up
    from modules.ltmpanel import _btn
    kb = [
        [_btn("🏠 منوی ابزارها", up._cb(owner, "sh", "m", "", ctx), "b")],
        [_btn("🔙 مدیریت سلف", up._cb(owner, "sm", "", "", ctx), "r")],
    ]
    return kb


SHOP_MAIN_TEXT = (
    "╭──────────────────────────────╮\n"
    "│   🛍  **مرکز ابزار فروشگاهی**  │\n"
    "╰──────────────────────────────╯\n"
    "\n"
    "یکی از بخش‌ها را انتخاب کن:\n"
    "\n"
    "💼 **ولت** — موجودی TON / TRX / ETH / BTC\n"
    "🎁 **گیفت** — گیفت‌های تلگرام\n"
    "🛒 **دیجی‌کالا** — قیمت و مشخصات کالا\n"
    "\n"
    "👇 از دکمه‌ها استفاده کن"
)

SHOP_WALLET_TEXT = (
    "╭──────────────────────────────╮\n"
    "│   💼  **راهنمای ولت**         │\n"
    "╰──────────────────────────────╯\n"
    "\n"
    "استعلام موجودی (بدون نقطه):\n"
    "\n"
    "• `ولت TON <آدرس>`\n"
    "• `ولت TRX <آدرس>`\n"
    "• `ولت ETH <آدرس>`\n"
    "• `ولت BTC <آدرس>`\n"
    "\n"
    "ذخیره برچسب‌دار:\n"
    "• `ولت ذخیره <نام> <آدرس>`\n"
    "• `ولت لیست`\n"
    "• `ولت حذف <نام>`\n"
    "\n"
    "مثال:\n"
    "`ولت TON EQ...`\n"
    "`ولت ذخیره اصلی EQ...`"
)

SHOP_GIFT_TEXT = (
    "╭──────────────────────────────╮\n"
    "│   🎁  **راهنمای گیفت**        │\n"
    "╰──────────────────────────────╯\n"
    "\n"
    "لیست گیفت‌های ذخیره‌شده حساب:\n"
    "\n"
    "• `گیفت`\n"
    "\n"
    "بعد از اجرا، عنوان و ستاره هر گیفت نمایش داده می‌شود."
)

SHOP_DIGI_TEXT = (
    "╭──────────────────────────────╮\n"
    "│   🛒  **راهنمای دیجی‌کالا**   │\n"
    "╰──────────────────────────────╯\n"
    "\n"
    "استعلام نام، قیمت و امتیاز:\n"
    "\n"
    "• `دیجی <کد کالا>`\n"
    "• `دیجی <لینک محصول>`\n"
    "• ریپلای روی لینک + `دیجی`\n"
    "\n"
    "مثال:\n"
    "`دیجی 12345678`"
)


def shop_section_text(section: str) -> str:
    if section in ("w", "wallet"):
        return SHOP_WALLET_TEXT
    if section in ("g", "gift", "gifts"):
        return SHOP_GIFT_TEXT
    if section in ("d", "digi", "digikala"):
        return SHOP_DIGI_TEXT
    return SHOP_MAIN_TEXT




def _shop_cb(section: str) -> bytes:
    data = f"shop|{section}".encode("utf-8")
    return data[:64]


def build_local_main_kb():
    from telethon import Button
    return [
        [Button.inline("💼 ولت", _shop_cb("w")), Button.inline("🎁 گیفت", _shop_cb("g"))],
        [Button.inline("🛒 دیجی‌کالا", _shop_cb("d"))],
        [Button.inline("📋 ولت‌های من", _shop_cb("list"))],
        [Button.inline("❌ بستن", _shop_cb("close"))],
    ]


def build_local_section_kb():
    from telethon import Button
    return [
        [Button.inline("🏠 منوی ابزارها", _shop_cb("m"))],
        [Button.inline("❌ بستن", _shop_cb("close"))],
    ]


async def send_shop_help_panel(event, owner: int = 0, ctx: int = 0):
    """ارسال منوی دکمه‌ای (callback محلی shop| روی همین کلاینت)."""
    await event.respond(SHOP_MAIN_TEXT, buttons=build_local_main_kb())


def attach(client, uid: int):
    """دکمه‌های راهنمای فروشگاهی روی پیام‌های خود سلف."""
    if client in _attached_cb:
        return
    _attached_cb.add(client)
    from telethon import events

    @client.on(events.CallbackQuery(pattern=rb"^shop\|"))
    async def _shop_cb_handler(ev):
        try:
            data = ev.data.decode("utf-8")
            sec = data.split("|", 1)[1] if "|" in data else "m"
            if sec == "close":
                try:
                    await ev.edit("❌ بسته شد.", buttons=None)
                except Exception:
                    pass
                await ev.answer()
                return
            if sec == "list":
                w = _load_wallets(uid)
                if not w:
                    body = "📭 ولت ذخیره‌شده‌ای نیست.\n`ولت ذخیره نام آدرس`"
                else:
                    lines = ["📋 **ولت‌های ذخیره‌شده**\n"]
                    for name, info in w.items():
                        if isinstance(info, dict):
                            lines.append(f"• **{name}** (`{info.get('chain', '?')}`)\n  `{info.get('address', '')}`")
                        else:
                            lines.append(f"• **{name}**: `{info}`")
                    body = "\n".join(lines)
                await ev.edit(body, buttons=build_local_section_kb())
                await ev.answer()
                return
            if sec in ("w", "g", "d"):
                await ev.edit(shop_section_text(sec), buttons=build_local_section_kb())
                await ev.answer()
                return
            await ev.edit(SHOP_MAIN_TEXT, buttons=build_local_main_kb())
            await ev.answer()
        except Exception as e:
            print(f"[!] shop callback: {type(e).__name__}: {e}")
            try:
                await ev.answer("⚠️ خطا", alert=True)
            except Exception:
                pass

