# -*- coding: utf-8 -*-
"""امضا، هشتگ، نقل‌قول، ترجمه خودکار خروجی"""
import asyncio
from modules.utils import load_json_setting, save_json_setting
try:
    from deep_translator import GoogleTranslator
except ImportError:
    GoogleTranslator = None
COMMANDS = (".امضا","امضا",".هشتگ","هشتگ",".نقل قول","نقل قول",".نقل‌قول","نقل‌قول",".ترجمه خودکار","ترجمه خودکار",".ترجمه خروجی","ترجمه خروجی")
_ON=("روشن","on"); _OFF=("خاموش","off")
def _cfg(uid):
    d=load_json_setting(f"auto_text_{uid}.json", default={})
    if not isinstance(d, dict): d={}
    for k,v in (("sig_on",False),("sig_text",""),("tags_on",False),("tags_text",""),("quote_on",False),("tr_out","")):
        d.setdefault(k,v)
    return d
def _save(uid,d): save_json_setting(f"auto_text_{uid}.json", d)
def is_auto_text_command(text):
    t=(text or "").replace("\u200c","").strip()
    for p in COMMANDS:
        if t==p or t.startswith(p+" "): return True
    return False
def _norm(text):
    t=(text or "").replace("\u200c","").strip()
    if not t.startswith("."): t="."+t
    parts=t.split(None,1); return parts[0].lstrip("."), (parts[1].strip() if len(parts)>1 else "")
async def handle_command(event, client, uid, text):
    cmd, arg = _norm(text); cfg=_cfg(uid); sub=(arg.split()[0].lower() if arg else "")
    if cmd=="امضا":
        if sub in _ON: cfg["sig_on"]=True; _save(uid,cfg); return await event.respond("✅ امضا روشن")
        if sub in _OFF: cfg["sig_on"]=False; _save(uid,cfg); return await event.respond("🔴 امضا خاموش")
        body = arg[len("تنظیم"):].strip() if arg.startswith("تنظیم") else (arg if sub not in _ON+_OFF else "")
        if body:
            cfg["sig_text"]=body; cfg["sig_on"]=True; _save(uid,cfg); return await event.respond(f"✅ امضا: {body}")
        return await event.respond(f"✍️ {'✅' if cfg['sig_on'] else '🔴'} `{cfg.get('sig_text') or '—'}`\n`امضا روشن|خاموش|تنظیم متن`")
    if cmd=="هشتگ":
        if sub in _ON: cfg["tags_on"]=True; _save(uid,cfg); return await event.respond("✅ هشتگ روشن")
        if sub in _OFF: cfg["tags_on"]=False; _save(uid,cfg); return await event.respond("🔴 هشتگ خاموش")
        body = arg[len("تنظیم"):].strip() if arg.startswith("تنظیم") else (arg if sub not in _ON+_OFF else "")
        if body:
            cfg["tags_text"]=body; cfg["tags_on"]=True; _save(uid,cfg); return await event.respond(f"✅ هشتگ: {body}")
        return await event.respond(f"#️⃣ {'✅' if cfg['tags_on'] else '🔴'}\n`هشتگ روشن|خاموش|تنظیم #تگ`")
    if cmd in ("نقل قول","نقل‌قول"):
        if sub in _ON: cfg["quote_on"]=True; _save(uid,cfg); return await event.respond("✅ نقل‌قول روشن")
        if sub in _OFF: cfg["quote_on"]=False; _save(uid,cfg); return await event.respond("🔴 نقل‌قول خاموش")
        return await event.respond(f"💬 {'✅' if cfg['quote_on'] else '🔴'}")
    if cmd in ("ترجمه خودکار","ترجمه خروجی"):
        if sub in _OFF or arg in _OFF:
            cfg["tr_out"]=""; _save(uid,cfg); return await event.respond("🔴 ترجمه خاموش")
        lang=sub or arg
        if not lang or lang in _ON: return await event.respond("❌ مثال: ترجمه خودکار en")
        if GoogleTranslator is None: return await event.respond("❌ pip install deep-translator")
        cfg["tr_out"]=lang; _save(uid,cfg); return await event.respond(f"✅ ترجمه به {lang}")
    await event.respond("⚠️")
async def apply_outgoing_transforms(client, uid, event):
    if not getattr(event,"out",False): return
    text=event.raw_text or ""
    if not text or text.startswith(".") or text.startswith("/"): return
    cfg=_cfg(uid); new=text; changed=False
    if cfg.get("quote_on") and event.is_reply:
        try:
            r=await event.get_reply_message()
            if r and (r.raw_text or "").strip():
                q=(r.raw_text or "").strip().splitlines()[0][:120]; new=f"«{q}»\n{new}"; changed=True
        except Exception: pass
    if cfg.get("tr_out") and GoogleTranslator is not None:
        try:
            tr=await asyncio.to_thread(lambda: GoogleTranslator(source="auto", target=cfg["tr_out"]).translate(new))
            if tr and tr!=new: new=tr; changed=True
        except Exception: pass
    if cfg.get("sig_on") and cfg.get("sig_text"): new=f"{new}\n\n{cfg['sig_text']}"; changed=True
    if cfg.get("tags_on") and cfg.get("tags_text"): new=f"{new}\n{cfg['tags_text']}"; changed=True
    if changed and new!=text:
        try: await event.edit(new)
        except Exception: pass
def attach(client, uid):
    from telethon import events
    @client.on(events.NewMessage(outgoing=True))
    async def _out(ev):
        try: await apply_outgoing_transforms(client, uid, ev)
        except Exception as e: print(f"[AUTO-TEXT] {e}")
