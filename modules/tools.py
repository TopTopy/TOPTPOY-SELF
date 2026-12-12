# -*- coding: utf-8 -*-
"""ابزارها: ترجمه، آب‌وهوا، قیمت ارز/طلا، ماشین‌حساب ساده."""
from __future__ import annotations

import json
import re
from urllib.parse import quote

from modules.utils import convert_persian_digits

COMMANDS = (".ترجمه", ".آب‌وهوا", ".اب‌وهوا", ".هوا", ".ارز", ".طلا", ".قیمت", ".کریپتو", ".crypto")


def is_tools_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMANDS:
        if t == p or t.startswith(p + " "):
            return True
    return False


async def _http_get_json(url: str, timeout: float = 15.0):
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
                if resp.status != 200:
                    return None, f"HTTP {resp.status}"
                return await resp.json(content_type=None), None
    except ImportError:
        # fallback urllib
        import asyncio
        import urllib.request

        def _fetch():
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "ignore"))

        try:
            data = await asyncio.get_event_loop().run_in_executor(None, _fetch)
            return data, None
        except Exception as e:
            return None, str(e)
    except Exception as e:
        return None, str(e)


async def _http_get_text(url: str, timeout: float = 15.0):
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
                if resp.status != 200:
                    return None, f"HTTP {resp.status}"
                return await resp.text(), None
    except ImportError:
        import asyncio
        import urllib.request

        def _fetch():
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.read().decode("utf-8", "ignore")

        try:
            data = await asyncio.get_event_loop().run_in_executor(None, _fetch)
            return data, None
        except Exception as e:
            return None, str(e)
    except Exception as e:
        return None, str(e)


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split(None, 1)
    cmd = parts[0]
    arg = parts[1].strip() if len(parts) > 1 else ""

    # ── ترجمه ──
    if cmd == ".ترجمه":
        if not arg and event.is_reply:
            r = await event.get_reply_message()
            arg = (r.raw_text if r else "") or ""
        if not arg:
            await event.respond("🌐 `.ترجمه متن` یا ریپلای + `.ترجمه`\nمثال: `.ترجمه en سلام` یا `.ترجمه hello`")
            return
        # optional target lang as first token: en/fa/ar/...
        tokens = arg.split(None, 1)
        target = "fa"
        body = arg
        if len(tokens) == 2 and re.fullmatch(r"[a-zA-Z\-]{2,5}", tokens[0]):
            target = tokens[0].lower()
            body = tokens[1]
        # auto: if Persian chars, translate to en; else to fa
        if target == "fa" and re.search(r"[\u0600-\u06FF]", body) and not re.fullmatch(r"[a-zA-Z\-]{2,5}", tokens[0] if tokens else ""):
            # user didn't specify lang and text is Persian → to English
            if not (len(tokens) == 2 and re.fullmatch(r"[a-zA-Z\-]{2,5}", tokens[0])):
                target = "en"
        url = f"https://api.mymemory.translated.net/get?q={quote(body[:500])}&langpair=autodetect|{target}"
        data, err = await _http_get_json(url)
        if err or not data:
            await event.respond(f"❌ ترجمه ناموفق: {err or 'no data'}")
            return
        translated = (data.get("responseData") or {}).get("translatedText") or ""
        if not translated:
            await event.respond("❌ پاسخی از سرویس ترجمه نیامد.")
            return
        await event.respond(f"🌐 **ترجمه → {target}:**\n{translated}")
        return

    # ── آب‌وهوا ──
    if cmd in (".آب‌وهوا", ".اب‌وهوا", ".هوا"):
        city = arg or "Tehran"
        # wttr.in JSON
        url = f"https://wttr.in/{quote(city)}?format=j1"
        data, err = await _http_get_json(url)
        if err or not data:
            # simple text fallback
            txt, err2 = await _http_get_text(f"https://wttr.in/{quote(city)}?format=3")
            if txt:
                await event.respond(f"🌤 {txt.strip()}")
            else:
                await event.respond(f"❌ آب‌وهوا: {err or err2}")
            return
        try:
            cur = data["current_condition"][0]
            area = (data.get("nearest_area") or [{}])[0]
            name = (area.get("areaName") or [{"value": city}])[0].get("value", city)
            country = (area.get("country") or [{"value": ""}])[0].get("value", "")
            temp = cur.get("temp_C", "?")
            feels = cur.get("FeelsLikeC", "?")
            desc = (cur.get("weatherDesc") or [{"value": ""}])[0].get("value", "")
            humidity = cur.get("humidity", "?")
            wind = cur.get("windspeedKmph", "?")
            await event.respond(
                f"🌤 **آب‌وهوا — {name}{', ' + country if country else ''}**\n"
                f"• دما: **{temp}°C** (احساس: {feels}°C)\n"
                f"• وضعیت: {desc}\n"
                f"• رطوبت: {humidity}%\n"
                f"• باد: {wind} km/h"
            )
        except Exception as e:
            await event.respond(f"❌ پردازش آب‌وهوا: {type(e).__name__}")
        return

    # ── ارز / طلا / قیمت ──
    if cmd in (".ارز", ".طلا", ".قیمت"):
        # try tgju-like free endpoints; fallback to exchangerate
        status = await event.respond("💱 در حال دریافت قیمت...")
        lines = []
        # USD/EUR via open.er-api.com (free, no key)
        data, err = await _http_get_json("https://open.er-api.com/v6/latest/USD")
        if data and data.get("result") == "success":
            rates = data.get("rates") or {}
            # approximate IRR not always accurate on free APIs; show major pairs
            eur = rates.get("EUR")
            gbp = rates.get("GBP")
            try:
                if eur:
                    lines.append(f"• EUR/USD: `{1/float(eur):.4f}`" if eur else "")
            except Exception:
                pass
            lines.append(f"• نرخ پایه: **USD** (به‌روز: {data.get('time_last_update_utc', '?')})")
            # show IRR if present
            irr = rates.get("IRR")
            if irr:
                lines.append(f"• دلار آزاد (تقریبی API): `{float(irr):,.0f}` ریال")
            try:
                gold_oz = None  # optional
            except Exception:
                pass

        # bonbast-style alternative: metals via gold-api style free
        metal, merr = await _http_get_json("https://api.metals.live/v1/spot/gold")
        # metals.live sometimes returns list
        if isinstance(metal, list) and metal:
            try:
                price = metal[0].get("price") or metal[0].get("bid")
                if price:
                    lines.append(f"• طلای جهانی: **${float(price):,.2f}** / اونس")
            except Exception:
                pass
        elif isinstance(metal, dict) and metal.get("price"):
            lines.append(f"• طلای جهانی: **${float(metal['price']):,.2f}** / اونس")

        # Iranian market via navasan-like public mirror is unstable; give guidance
        if cmd == ".طلا":
            lines.append("\nℹ️ برای نرخ دقیق داخلی طلا/سکه سایت‌های معتبر ایرانی را چک کن.")
        if not lines:
            await status.edit(f"❌ دریافت قیمت ناموفق: {err or merr or 'unknown'}")
            return
        await status.edit("💱 **قیمت‌ها**\n" + "\n".join(lines))
        return


    # ── کریپتو ──
    if cmd in (".کریپتو", ".crypto"):
        status = await event.respond("🪙 در حال دریافت قیمت کریپتو...")
        # CoinGecko simple price API (no key)
        ids = "bitcoin,ethereum,tether,toncoin,tron,binancecoin,solana"
        data, err = await _http_get_json(
            f"https://api.coingecko.com/api/v3/simple/price?ids={ids}&vs_currencies=usd&include_24hr_change=true"
        )
        if not data:
            await status.edit(f"❌ کریپتو: {err or 'no data'}")
            return
        labels = {
            "bitcoin": "BTC", "ethereum": "ETH", "tether": "USDT",
            "toncoin": "TON", "tron": "TRX", "binancecoin": "BNB", "solana": "SOL",
        }
        lines = []
        for cid, lab in labels.items():
            row = data.get(cid) or {}
            price = row.get("usd")
            ch = row.get("usd_24h_change")
            if price is None:
                continue
            arrow = "🟢" if (ch or 0) >= 0 else "🔴"
            ch_s = f"{ch:+.2f}%" if ch is not None else "—"
            lines.append(f"• **{lab}**: `${float(price):,.4g}`  {arrow} `{ch_s}`")
        if not lines:
            await status.edit("❌ داده‌ای دریافت نشد.")
            return
        await status.edit("🪙 **قیمت کریپتو** (CoinGecko)\n" + "\n".join(lines))
        return

    await event.respond("⚠️ ابزار ناشناخته.")

