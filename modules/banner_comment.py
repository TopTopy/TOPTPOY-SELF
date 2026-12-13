# -*- coding: utf-8 -*-
import asyncio, random
from telethon import events
from modules.utils import load_json_setting, save_json_setting
COMMANDS=(".بنر","بنر",".کامنت","کامنت",".زمان بنر","زمان بنر",".setbanertime","setbanertime")
_tasks={}
def _cfg(uid):
    d=load_json_setting(f"banner_comment_{uid}.json", default={})
    if not isinstance(d, dict): d={}
    for k,v in (("banner_on",False),("banners",[]),("banner_chats",[]),("banner_range",[20,40]),("comment_on",False),("comments",[]),("comment_channels",[])):
        d.setdefault(k,v)
    return d
def _save(uid,d): save_json_setting(f"banner_comment_{uid}.json", d)
def is_banner_command(text):
    t=(text or "").replace("\u200c","").strip()
    for p in COMMANDS:
        if t==p or t.startswith(p+" "): return True
    return False
def _norm(text):
    t=(text or "").replace("\u200c","").strip()
    if not t.startswith("."): t="."+t
    parts=t.split(None,1); return parts[0].lstrip(".").lower(), (parts[1].strip() if len(parts)>1 else "")
async def handle_command(event, client, uid, text):
    cmd, arg=_norm(text); cfg=_cfg(uid); sub=(arg.split()[0].lower() if arg else ""); rest=arg.split(None,1)[1] if arg and " " in arg else ""
    if cmd in ("بنر","زمان بنر","setbanertime"):
        if cmd in ("زمان بنر","setbanertime") or sub in ("زمان","time"):
            body=arg if cmd in ("زمان بنر","setbanertime") else rest
            try:
                nums=[int(x) for x in body.replace(","," ").split() if x.isdigit()]
                lo,hi=(nums[0],nums[0]) if len(nums)==1 else (min(nums[0],nums[1]), max(nums[0],nums[1]))
                cfg["banner_range"]=[max(1,lo),max(1,hi)]; _save(uid,cfg); return await event.respond(f"✅ بازه {cfg['banner_range']} دقیقه")
            except Exception: return await event.respond("❌ زمان بنر 20 40")
        if sub in ("روشن","on"): cfg["banner_on"]=True; _save(uid,cfg); await _ensure(client,uid); return await event.respond("✅ بنر روشن")
        if sub in ("خاموش","off"): cfg["banner_on"]=False; _save(uid,cfg); return await event.respond("🔴 بنر خاموش")
        if sub in ("افزودن","add"):
            body=rest
            if not body and event.is_reply:
                r=await event.get_reply_message(); body=(r.raw_text or "").strip() if r else ""
            if not body: return await event.respond("❌ متن")
            cfg.setdefault("banners",[]).append(body); _save(uid,cfg); return await event.respond(f"✅ ({len(cfg['banners'])})")
        if sub in ("چت","chat"):
            cid=int(event.chat_id); chats=[int(x) for x in cfg.get("banner_chats") or []]
            if cid in chats: chats=[x for x in chats if x!=cid]; msg="حذف شد"
            else: chats.append(cid); msg="اضافه شد"
            cfg["banner_chats"]=chats; _save(uid,cfg); return await event.respond(f"✅ چت {msg}")
        if sub in ("لیست","list"):
            return await event.respond(f"📢 {'✅' if cfg['banner_on'] else '🔴'} | {cfg['banner_range']}m | بنر {len(cfg.get('banners') or [])} | چت {len(cfg.get('banner_chats') or [])}")
        return await event.respond("`بنر روشن|خاموش|افزودن|چت|لیست` / `زمان بنر 20 40`")
    if cmd=="کامنت":
        if sub in ("روشن","on"): cfg["comment_on"]=True; _save(uid,cfg); return await event.respond("✅ کامنت روشن")
        if sub in ("خاموش","off"): cfg["comment_on"]=False; _save(uid,cfg); return await event.respond("🔴")
        if sub in ("افزودن","add"):
            body=rest
            if not body and event.is_reply:
                r=await event.get_reply_message(); body=(r.raw_text or "").strip() if r else ""
            if not body: return await event.respond("❌ متن")
            cfg.setdefault("comments",[]).append(body); _save(uid,cfg); return await event.respond("✅")
        if sub in ("کانال","channel"):
            cid=int(event.chat_id); ch=[int(x) for x in cfg.get("comment_channels") or []]
            if cid in ch: ch=[x for x in ch if x!=cid]
            else: ch.append(cid)
            cfg["comment_channels"]=ch; _save(uid,cfg); return await event.respond(f"✅ کانال‌ها: {ch}")
        return await event.respond("`کامنت روشن|خاموش|افزودن|کانال|لیست`")
    await event.respond("⚠️")
async def _loop(client, uid):
    while True:
        try:
            cfg=_cfg(uid)
            if not cfg.get("banner_on") or not cfg.get("banners") or not cfg.get("banner_chats"):
                await asyncio.sleep(60); continue
            lo,hi=cfg.get("banner_range") or [20,40]
            await asyncio.sleep(random.randint(max(1,int(lo)), max(1,int(hi)))*60)
            cfg=_cfg(uid)
            if not cfg.get("banner_on"): continue
            text=random.choice(cfg["banners"])
            for cid in list(cfg.get("banner_chats") or []):
                try: await client.send_message(int(cid), text)
                except Exception as e: print("[BANNER]", e)
        except asyncio.CancelledError: break
        except Exception as e:
            print("[BANNER loop]", e); await asyncio.sleep(30)
async def _ensure(client, uid):
    t=_tasks.get(uid)
    if t and not t.done(): return
    _tasks[uid]=asyncio.create_task(_loop(client, uid))
_commented=set()
def attach(client, uid):
    asyncio.create_task(_ensure(client, uid))
    @client.on(events.NewMessage(incoming=True))
    async def _ac(ev):
        try:
            cfg=_cfg(uid)
            if not cfg.get("comment_on") or not cfg.get("comments"): return
            if ev.chat_id not in [int(x) for x in cfg.get("comment_channels") or []]: return
            key=(ev.chat_id, ev.id)
            if key in _commented: return
            _commented.add(key)
            await asyncio.sleep(random.uniform(1.5,4))
            await client.send_message(ev.chat_id, random.choice(cfg["comments"]), comment_to=ev.id)
        except Exception: pass
