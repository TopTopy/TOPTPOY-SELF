# -*- coding: utf-8 -*-
"""ابزار اطلاعات: IP، نرخ ارز، کریپتو، یونیکس، لیست چت، کیف پول، ترب، فینگیلیش"""
import asyncio, json, urllib.parse, urllib.request
from datetime import datetime, timezone
COMMANDS = (".getip","getip",".آیپی","آیپی",".نرخ","نرخ",".نرخ ارز","نرخ ارز",".ارز","ارز",".کریپتو","کریپتو",".crypto","crypto",".ununix","ununix",".unix","unix",".tounix","tounix",".mychats","mychats",".لیست چت","لیست چت",".لیست چت ها","لیست چت ها",".checkwallet","checkwallet",".بررسی کیف پول","بررسی کیف پول",".سرچ ترب","سرچ ترب",".ترب","ترب",".فینگیلیش","فینگیلیش",".فینگلیش","فینگلیش")
def is_info_tools_command(text):
    t=(text or "").replace("\u200c","").strip(); low=t.lower()
    for p in COMMANDS:
        pl=p.lower()
        if t==p or low==pl or t.startswith(p+" ") or low.startswith(pl+" "): return True
    return False
def _http_json(url, timeout=20):
    req=urllib.request.Request(url, headers={"User-Agent":"TOPTPOY-SELF/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read().decode())
_FING={"sh":"ش","ch":"چ","gh":"غ","kh":"خ","aa":"آ","ee":"ه","oo":"و","ii":"ی","a":"ا","b":"ب","c":"چ","d":"د","e":"ه","f":"ف","g":"گ","h":"ه","i":"ی","j":"ج","k":"ک","l":"ل","m":"م","n":"ن","o":"و","p":"پ","q":"ق","r":"ر","s":"س","t":"ت","u":"و","v":"و","w":"و","x":"خ","y":"ی","z":"ز"}
def _fing(text):
    out,i,s=[],0,text.lower()
    while i<len(s):
        if s[i].isspace(): out.append(s[i]); i+=1; continue
        pair=s[i:i+2]
        if pair in _FING and len(pair)==2: out.append(_FING[pair]); i+=2; continue
        out.append(_FING.get(s[i],s[i])); i+=1
    return "".join(out)
def _norm(text):
    t=(text or "").replace("\u200c","").strip()
    if not t.startswith("."): t="."+t
    parts=t.split(None,1); return parts[0].lower().lstrip("."), (parts[1].strip() if len(parts)>1 else "")
async def handle_command(event, client, uid, text):
    cmd, arg = _norm(text)
    if cmd in ("فینگیلیش","فینگلیش"):
        q=arg
        if not q and event.is_reply:
            r=await event.get_reply_message(); q=(r.raw_text or "").strip() if r else ""
        if not q: return await event.respond("❌ متن بده")
        return await event.respond(_fing(q))
    if cmd in ("getip","آیپی"):
        ip=(arg or "8.8.8.8").split()[0]
        try:
            d=await asyncio.to_thread(_http_json, f"http://ip-api.com/json/{urllib.parse.quote(ip)}?fields=status,message,country,regionName,city,isp,org,as,query,lat,lon")
            if d.get("status")!="success": return await event.respond(f"❌ {d.get('message')}")
            return await event.respond(f"🌐 **{d.get('query')}**\n📍 {d.get('city')}, {d.get('regionName')}, {d.get('country')}\n🏢 {d.get('isp')}\n📡 {d.get('as')}")
        except Exception as e: return await event.respond(f"❌ {e}")
    if cmd in ("نرخ","نرخ ارز","ارز"):
        base=(arg or "USD").upper().split()[0]
        try:
            d=await asyncio.to_thread(_http_json, f"https://open.er-api.com/v6/latest/{base}")
            rates=d.get("rates") or {}; lines=[f"💱 پایه **{base}**"]
            for k in ("IRR","EUR","GBP","TRY","AED"):
                if k in rates: lines.append(f"• {k}: `{rates[k]}`")
            return await event.respond("\n".join(lines))
        except Exception as e: return await event.respond(f"❌ {e}")
    if cmd in ("کریپتو","crypto"):
        coin=(arg or "bitcoin").lower().split()[0]
        try:
            d=await asyncio.to_thread(_http_json, f"https://api.coingecko.com/api/v3/simple/price?ids={urllib.parse.quote(coin)}&vs_currencies=usd,eur&include_24hr_change=true")
            if coin not in d:
                s=await asyncio.to_thread(_http_json, f"https://api.coingecko.com/api/v3/search?query={urllib.parse.quote(coin)}")
                coins=(s.get("coins") or [])[:1]
                if not coins: return await event.respond("❌ کوین پیدا نشد")
                coin=coins[0]["id"]
                d=await asyncio.to_thread(_http_json, f"https://api.coingecko.com/api/v3/simple/price?ids={coin}&vs_currencies=usd,eur&include_24hr_change=true")
            info=d[coin]; ch=info.get("usd_24h_change"); ch_s=f"{ch:+.2f}%" if isinstance(ch,(int,float)) else "?"
            return await event.respond(f"🪙 **{coin}**\n💵 `{info.get('usd')}`\n📈 `{ch_s}`")
        except Exception as e: return await event.respond(f"❌ {e}")
    if cmd in ("ununix","unix"):
        try: ts=int(float(arg.split()[0])); return await event.respond(f"🕒 `{ts}` → `{datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()}`")
        except Exception: return await event.respond("❌ ununix 1700000000")
    if cmd=="tounix":
        for fmt in ("%Y-%m-%d %H:%M","%Y-%m-%d","%Y/%m/%d %H:%M","%Y/%m/%d"):
            try:
                dt=datetime.strptime(arg.strip(), fmt).replace(tzinfo=timezone.utc)
                return await event.respond(f"🕒 `{int(dt.timestamp())}`")
            except Exception: pass
        return await event.respond("❌ tounix 2025-01-01 12:30")
    if cmd in ("mychats","لیست چت","لیست چت ها"):
        limit=30
        try:
            if arg: limit=max(5,min(100,int(arg.split()[0])))
        except Exception: pass
        lines=[f"💬 {limit} دیالوگ:"]; n=0
        async for d in client.iter_dialogs(limit=limit):
            n+=1; lines.append(f"{n}. `{d.id}` — {(d.name or '?')[:40]}")
        return await event.respond("\n".join(lines)[:4000])
    if cmd in ("checkwallet","بررسی کیف پول"):
        if not arg: return await event.respond("❌ آدرس")
        return await event.respond(f"👛 `{arg}`\nنوع: **{'TRON' if arg.startswith('T') else 'Unknown'}**")
    if cmd in ("سرچ ترب","ترب"):
        if not arg: return await event.respond("❌ نام کالا")
        url="https://api.torob.com/v4/base-product/search/?page=0&sort=popularity&size=5&q="+urllib.parse.quote(arg)
        try:
            d=await asyncio.to_thread(_http_json, url)
            results=d.get("results") or d.get("products") or []
            if not results: return await event.respond("❌ نتیجه نبود")
            lines=[f"🛒 **{arg}**"]
            for i,item in enumerate(results[:5],1):
                name=item.get("name1") or item.get("name") or item.get("title") or "?"
                price=item.get("price") or item.get("min_price") or "?"
                lines.append(f"{i}. {name[:50]}\n   💰 {price}")
            return await event.respond("\n".join(lines)[:4000])
        except Exception as e: return await event.respond(f"❌ {e}")
    await event.respond("⚠️ ناشناخته")
