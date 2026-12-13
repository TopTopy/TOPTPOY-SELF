# -*- coding: utf-8 -*-
import random
from pathlib import Path
from modules.utils import load_json_setting, save_json_setting
COMMANDS=(".فحش","فحش",".دشمن فحش","دشمن فحش")
def _load_fosh():
    for p in (Path("data/fosh.txt"), Path("fosh.txt")):
        try:
            if p.is_file():
                lines=[ln.strip() for ln in p.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
                if lines: return lines
        except Exception: pass
    return []
def _cfg(uid):
    d=load_json_setting(f"enemy_curse_{uid}.json", default={})
    if not isinstance(d, dict): d={}
    d.setdefault("enabled", False); d.setdefault("custom", []); d.setdefault("every_n", 1)
    return d
def _save(uid,d): save_json_setting(f"enemy_curse_{uid}.json", d)
def is_enemy_curse_command(text):
    t=(text or "").replace("\u200c","").strip()
    for p in COMMANDS:
        if t==p or t.startswith(p+" "): return True
    return False
def _norm(text):
    t=(text or "").replace("\u200c","").strip()
    if not t.startswith("."): t="."+t
    parts=t.split(None,1); return parts[0].lstrip("."), (parts[1].strip() if len(parts)>1 else "")
async def handle_command(event, client, uid, text):
    cmd, arg=_norm(text); cfg=_cfg(uid); sub=(arg.split()[0].lower() if arg else ""); rest=arg.split(None,1)[1] if arg and " " in arg else ""
    if sub in ("روشن","on"): cfg["enabled"]=True; _save(uid,cfg); return await event.respond(f"✅ فحش دشمن روشن ({len(_load_fosh())+len(cfg.get('custom') or [])} متن)")
    if sub in ("خاموش","off"): cfg["enabled"]=False; _save(uid,cfg); return await event.respond("🔴 خاموش")
    if sub in ("افزودن","add"):
        body=rest
        if not body and event.is_reply:
            r=await event.get_reply_message(); body=(r.raw_text or "").strip() if r else ""
        if not body: return await event.respond("❌ متن")
        cfg.setdefault("custom",[]).append(body); _save(uid,cfg); return await event.respond("✅ اضافه شد")
    if sub in ("هر","every") and rest.isdigit():
        cfg["every_n"]=max(1,int(rest)); _save(uid,cfg); return await event.respond(f"✅ هر {cfg['every_n']} پیام")
    return await event.respond(f"🤬 {'✅' if cfg['enabled'] else '🔴'}\n`فحش روشن|خاموش|افزودن|هر 3`\nفایل: data/fosh.txt")
_counts={}
def pick_curse(uid):
    cfg=_cfg(uid)
    if not cfg.get("enabled"): return None
    pool=list(cfg.get("custom") or [])+_load_fosh()
    return random.choice(pool) if pool else None
def should_curse(uid, enemy_id):
    cfg=_cfg(uid)
    if not cfg.get("enabled"): return False
    every=max(1,int(cfg.get("every_n") or 1)); key=(uid, enemy_id)
    _counts[key]=_counts.get(key,0)+1
    if _counts[key]>=every: _counts[key]=0; return True
    return False
