# -*- coding: utf-8 -*-
import os, zipfile
from datetime import datetime
from pathlib import Path
COMMANDS=(".بکاپ تنظیمات","بکاپ تنظیمات",".بازیابی تنظیمات","بازیابی تنظیمات",".settings backup","settings backup",".settings restore","settings restore")
DATA_GLOBS=("panel_*.json","extras_*.json","auto_text_*.json","banner_comment_*.json","enemy_curse_*.json","automeow_*.json","autofish_*.json","autofridge_*.json","self_repeat_*.json")
def is_settings_backup_command(text):
    t=(text or "").replace("\u200c","").strip().lower()
    for p in COMMANDS:
        if t==p.lower() or t.startswith(p.lower()+" "): return True
    return False
async def handle_command(event, client, uid, text):
    t=(text or "").replace("\u200c","").strip().lower()
    if not t.startswith("."): t="."+t
    if "بازیابی" in t or "restore" in t:
        if not event.is_reply: return await event.respond("❌ ریپلای روی zip بکاپ")
        r=await event.get_reply_message()
        if not r or not r.file: return await event.respond("❌ فایل نیست")
        path=await r.download_media(file=f"/tmp/restore_{uid}.zip")
        try:
            n=0
            with zipfile.ZipFile(path,"r") as zf:
                Path("data").mkdir(parents=True, exist_ok=True)
                for name in zf.namelist():
                    if name.endswith(".json"):
                        (Path("data")/os.path.basename(name)).write_bytes(zf.read(name)); n+=1
            await event.respond(f"✅ {n} فایل بازیابی شد")
        except Exception as e: await event.respond(f"❌ {e}")
        return
    data_dir=Path("data"); tmp=Path(f"/tmp/settings_backup_{uid}.zip"); count=0
    with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_DEFLATED) as zf:
        if data_dir.is_dir():
            for pat in DATA_GLOBS:
                for f in data_dir.glob(pat):
                    zf.write(f, arcname=f.name); count+=1
    if count==0: return await event.respond("ℹ️ چیزی برای بکاپ نبود")
    await client.send_file(event.chat_id, str(tmp), caption=f"📦 بکاپ تنظیمات ({count} فایل)")
    try: tmp.unlink()
    except Exception: pass
