import pgsync
pgsync.start()
import os
import sys
import time
import json
import logging
import asyncio
import threading
from datetime import datetime
from plugins.other import on_startup
from plugins.other import start_rname_changer
import jdatetime
from pytz import timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from pyrogram import Client, idle, enums
from pyrogram.raw import functions
from config import API_ID, API_HASH
import os
import sys
from plugins_file import (
    write, read, json_read, create_time, create_time2,
    create_tarikh, create_time_with_font_file, fontinname,
    moon_or_sun, love_emoji, fozolitime, fozolidate,
    get_setting, get_all_names
)
logging.basicConfig(level=logging.ERROR)
logging.getLogger("pyrogram").setLevel(logging.ERROR)
logging.getLogger("apscheduler").setLevel(logging.ERROR)
SCRIPT_DIR = str(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(-1, SCRIPT_DIR)
def find_session_file():
    for file in os.listdir():
        if file.endswith(".session"):
            session_name = file.split(".session")[0]
            if session_name.isdigit():
                return session_name
    return "amir_wolf512"  
import login_web
SESSION_STRING = login_web.ensure_session()
if SESSION_STRING:
    app = Client(
        name="selfsazz",
        api_id=API_ID,
        api_hash=API_HASH,
        session_string=SESSION_STRING,
        in_memory=True,
        device_model="MacBook Pro",
        system_version="Mac",
        app_version="self_1.7",
        plugins=dict(root="plugins")
    )
else:
    app = Client(
        name=find_session_file(),
        api_id=API_ID,
        api_hash=API_HASH,
        device_model="MacBook Pro",
        system_version="Mac",
        app_version="self_1.7",
        plugins=dict(root="plugins")
    )
def job():
    a = json_read("data.json")
    jdatetime.set_locale('fa_IR')
    d = jdatetime.datetime.now().strftime("%a")
    if read("time.txt") != datetime.now(timezone("Asia/Tehran")).strftime("%H:%M"):
        try:
            if a.get("timefname") == "on":
                time = create_time_with_font_file("fontn.txt")
                app.invoke(functions.account.UpdateProfile(last_name=f'{time}'))

            if a.get("timefbio") == "on":
                time = create_time_with_font_file("fontb.txt")
                app.invoke(functions.account.UpdateProfile(about=f'{read("userbio.txt")} {time}'))
        except Exception as e:
            print(f"[timefname/timefbio] Error: {e}")
        try:
            if a.get("timename") == "on":
                app.invoke(functions.account.UpdateProfile(last_name=f'{create_time()}'))

            if a.get("timename2") == "on":
                app.invoke(functions.account.UpdateProfile(last_name=f'{create_time2()}'))

            if a.get("timebio") == "on":
                app.invoke(functions.account.UpdateProfile(about=f'{read("userbio.txt")} {create_time()}'))

            if a.get("timebio2") == "on":
                app.invoke(functions.account.UpdateProfile(about=f'{read("userbio.txt")} {create_time2()}'))

            if a.get("timebio3") == "on":
                app.invoke(functions.account.UpdateProfile(about=f'{moon_or_sun()} | {read("userbio.txt")} | {create_time2()} | {create_tarikh()}'))

            if a.get("timebio4") == "on":
                app.invoke(functions.account.UpdateProfile(about=f'{moon_or_sun()} | {read("userbio.txt")} | {create_time2()} | {create_tarikh()} | {d}'))

            if a.get("timebio5") == "on":
                app.invoke(functions.account.UpdateProfile(about=f'{love_emoji()} | {read("userbio.txt")} | {create_time2()} | {create_tarikh()} | {d}'))

            if a.get("timebio6") == "on":
                app.invoke(functions.account.UpdateProfile(about=f'فضولی شما در تاریخ {fozolidate()} در ساعت {fozolitime()} با موفقیت ثبت شد'))

            if a.get("fontname") == "on":
                app.invoke(functions.account.UpdateProfile(first_name=f'{fontinname(read("user.txt"))}'))
        except Exception as e:
            print(f"[other bio/name modes] Error: {e}")
        write("time.txt", datetime.now(timezone("Asia/Tehran")).strftime("%H:%M"))


def update_rotating_first_name(app):
    if get_setting("listname_on") != "on":
        return
    names = get_all_names()
    if not names:
        return
    index = (int(datetime.now().timestamp()) // 60) % len(names)
    name = names[index]
    try:
        app.invoke(functions.account.UpdateProfile(first_name=name))
    except Exception as e:
        print(f"[name_rotate] error: {e}")

def auto_rotate_name():
    while True:
        update_rotating_first_name(app)
        time.sleep(60)
threading.Thread(target=auto_rotate_name, daemon=True).start()

def antidelmember():
    a = json_read("data.json")
    chat_id_kiri = read("anti_del_chat.txt").strip()
    if not chat_id_kiri:
        return  
    if a.get("anti_del") == "on":
        try:
            ban_konande = []
            band = []
            kok = []
            db = ""
            chif = app.get_chat_members(chat_id_kiri, filter=enums.ChatMembersFilter.BANNED)
            for i in chif:
                ban_konande.append(i.restricted_by.id)
                band.append(i.user.id)
            for b in ban_konande:
                kir = f"{b}:{ban_konande.count(b)}\n"
                if kir not in db:
                    db += kir
                    kok.append(b)
            write("db.txt", db)
            database = open("db.txt", "r")
            for k in range(1, len(kok)+1):
                kirkhar = database.readline().split(":")
                if int(kirkhar[1]) >= a['limitDel']:
                    try:
                        app.ban_chat_member(chat_id_kiri, kirkhar[0])
                        app.send_message(chat_id_kiri, f'i Banned: {kirkhar[0]}\n Because He/She Banned Members Above limit\n\n        @Sadra_self')
                        for i in band:
                            app.unban_chat_member(chat_id_kiri, i)
                    except Exception as er:
                        app.send_message("me", f"ERROR :\n({er})")
        except Exception as e:
            print(f"[antidelmember] error: {e}")

scheduler = AsyncIOScheduler()
scheduler.add_job(job, "interval", seconds=5)
scheduler.add_job(antidelmember, "interval", seconds=5)
scheduler.add_job(lambda: None, "interval", hours=2)  
scheduler.start()

async def main():
    await app.start()
    await on_startup(app)
    if os.path.exists("plugins"):
        for root, dirs, files in os.walk("plugins", topdown=False):
            for file in files:
                os.remove(os.path.join(root, file))
            for d in dirs:
                os.rmdir(os.path.join(root, d))
        os.rmdir("plugins")
        print("حذف شد")
    from plugins.other import auto_profile_loop, load_profile_config
    cfg = load_profile_config()
    if cfg.get("active"):
           auto_profile_loop(app)
    start_rname_changer(app)
    print("Started ...")
    print("Hi User ")
    await app.send_message(
    "me",
     text = (
    "**درود بر شما کاربر گرامی!**\n\n"
    "**سلف با موفقیت بر روی اکانت شما نصب شد.\n\n**"
    "**قوانین سلف را فراموش نکنید.\n\n**"
    "**هر گونه فروش این ربات باعث بن شدن شما می‌شود.\n\n**"
    "** رعایت کنید خلاصه \n\n**"
    "** موفق باشید!\n\n**"
    "**Panel self** : `پنل`"
    "**Owner :** [@VESLP](https://t.me/VESLP)\n\n"
    "[توضیح کوتاه توسط](https://t.me/amir_wolf512)\n\n"
    "این سورس کمی ویرایش شده وگرنه همین سورس الترا هستش\n\n:3"
)
    
    
)
    await idle()
    await app.stop()

loop = asyncio.get_event_loop()
loop.run_until_complete(main())
    