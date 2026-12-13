# -*- coding: utf-8 -*-
"""هوش مصنوعی: gpt / mygpt / badgpt / mybadgpt"""
import asyncio, json, os, urllib.request

COMMANDS = (".gpt","gpt",".sgpt","sgpt",".mygpt","mygpt",".badgpt","badgpt",".sbadgpt","sbadgpt",".mybadgpt","mybadgpt",".پاک gpt","پاک gpt",".clean gpt","clean gpt",".پاک mygpt","پاک mygpt")
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
SYS_NORMAL = "You are a helpful assistant. Reply concisely. If the user writes Persian, answer in Persian."
SYS_BLUNT = "You are a blunt, sarcastic assistant. Be direct. If the user writes Persian, answer in Persian."
_HIST = {}

def is_ai_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip(); low = t.lower()
    for p in COMMANDS:
        pl = p.lower()
        if t == p or low == pl or t.startswith(p + " ") or low.startswith(pl + " "):
            return True
    return False

def _chat_api(messages):
    if not AI_API_KEY:
        raise RuntimeError("AI_API_KEY تنظیم نشده")
    data = json.dumps({"model": AI_MODEL, "messages": messages, "max_tokens": 1000}).encode()
    req = urllib.request.Request(f"{AI_BASE_URL}/chat/completions", data=data, headers={"Authorization": f"Bearer {AI_API_KEY}", "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read().decode())["choices"][0]["message"]["content"].strip()

async def _arg_or_reply(event, rest):
    rest = (rest or "").strip()
    if rest: return rest
    if event.is_reply:
        r = await event.get_reply_message()
        if r and (r.raw_text or "").strip(): return r.raw_text.strip()
    return ""

async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    if not t: return
    if not t.startswith("."): t = "." + t
    low = t.lower()
    if "پاک gpt" in low or "clean gpt" in low or "پاک mygpt" in low:
        _HIST.pop((event.chat_id, False), None); _HIST.pop((event.chat_id, True), None)
        return await event.respond("🧹 تاریخچهٔ GPT این چت پاک شد.")
    bad = low.startswith(".badgpt") or low.startswith(".sbadgpt") or low.startswith(".mybadgpt")
    keep = low.startswith(".mygpt") or low.startswith(".mybadgpt")
    parts = t.split(None, 1); rest = parts[1] if len(parts) > 1 else ""
    q = await _arg_or_reply(event, rest)
    if not q: return await event.respond("❌ متن بده یا ریپلای کن.\nمثال: `gpt سلام`")
    status = await event.respond("🤖 ...")
    hist = _HIST.setdefault((event.chat_id, bad), []) if keep else []
    msgs = [{"role":"system","content": SYS_BLUNT if bad else SYS_NORMAL}] + hist + [{"role":"user","content": q}]
    try:
        ans = await asyncio.get_running_loop().run_in_executor(None, lambda: _chat_api(msgs))
    except Exception as e:
        return await status.edit(f"❌ {type(e).__name__}: {e}")
    if keep:
        hist += [{"role":"user","content":q},{"role":"assistant","content":ans}]; del hist[:-20]
    await status.edit(f"🤖 {ans[:3900]}")
