# -*- coding: utf-8 -*-
"""اخبار ساده از منابع عمومی (Hacker News + Crypto headlines)."""
from __future__ import annotations

import html
import re
from modules.utils import convert_persian_digits

COMMANDS = (".اخبار", ".خبر", ".news")


def is_news_command(text: str) -> bool:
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
        import asyncio, json, urllib.request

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


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    parts = t.split(None, 1)
    cmd = parts[0]
    arg = (parts[1] if len(parts) > 1 else "").strip().lower()
    arg = convert_persian_digits(arg)

    status = await event.respond("📰 در حال دریافت اخبار...")
    lines = []

    # category: crypto | tech | general
    want_crypto = arg in ("کریپتو", "crypto", "ارز", "ارزدیجیتال")
    want_tech = arg in ("تکنولوژی", "tech", "فناوری") or not arg

    if want_crypto or arg in ("همه", "all", ""):
        data, err = await _http_get_json(
            "https://api.coingecko.com/api/v3/news?per_page=5"
        )
        # coingecko news endpoint shape may vary; also try status updates alternative
        items = []
        if isinstance(data, dict):
            items = data.get("data") or data.get("news") or []
        elif isinstance(data, list):
            items = data
        if items:
            lines.append("🪙 **کریپتو:**")
            for it in items[:5]:
                title = it.get("title") or it.get("description") or ""
                title = re.sub(r"\s+", " ", html.unescape(str(title)))[:120]
                url = it.get("url") or it.get("news_site") or ""
                if title:
                    if url and str(url).startswith("http"):
                        lines.append(f"• [{title}]({url})")
                    else:
                        lines.append(f"• {title}")

    if want_tech or arg in ("همه", "all", ""):
        data, err = await _http_get_json(
            "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=5"
        )
        hits = (data or {}).get("hits") or []
        if hits:
            lines.append("💻 **تکنولوژی (HN):**")
            for h in hits[:5]:
                title = (h.get("title") or "")[:120]
                url = h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"
                if title:
                    lines.append(f"• [{title}]({url})")

    if not lines:
        await status.edit(
            "❌ خبری دریافت نشد.\n"
            "`.اخبار` · `.اخبار کریپتو` · `.اخبار تکنولوژی`"
        )
        return
    body = "\n".join(lines)
    try:
        await status.edit("📰 **آخرین اخبار**\n\n" + body, link_preview=False)
    except Exception:
        await status.edit("📰 **آخرین اخبار**\n\n" + re.sub(r"\[(.*?)\]\((.*?)\)", r"\1", body))
