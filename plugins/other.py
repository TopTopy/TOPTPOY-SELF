from gtts import gTTS
from pyrogram import Client, filters 
from pyrogram.types import Message 
from config import API_ID, API_HASH, answer, javab, mov_titles, Src_vrsion
import os 
import asyncio 
from gtts import gTTS
import speech_recognition as sr
from io import BytesIO
from pyrogram.errors import ChatWriteForbidden
from threading import Timer
from random import randint
import re, sys, os, requests
from datetime import date,datetime
import jdatetime
import sys
import traceback
import random
import threading
from pyrogram.enums import UserStatus
from config import admin 
from plugins_file import json_read 
from config import channel_username
from config import json_database 
from plugins_file import write 
import asyncio
import math
import requests
import logging
from pyrogram.types import Message, ChatPermissions, ReplyKeyboardMarkup, InlineQueryResultArticle, \
    InputTextMessageContent, InlineKeyboardMarkup, InlineKeyboardButton as button, InlineQueryResultPhoto, CallbackQuery
from pyrogram.raw import functions , base , types
from pyrogram.raw.functions.auth import ResetAuthorizations
from pyrogram.raw.functions.contacts import GetBlocked
from pyrogram.raw.functions.messages import GetAllStickers
from requests import get as GET
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from pytz import timezone
from datetime import date,datetime
from pyrogram.filters import create
from random import choice
from os import name
from plugins_file import  gif,  font, fontinname,create_time,create_time2,get_size,snippet,read,write,if_not_exist_creat,run_codi,create_tarikh,moon_or_sun,love_emoji,fozolitime,fozolidate,json_read,dast_del,have_sec,write_a
from time import time
from platform import python_version,uname
from uptime import uptime
from time import strftime, gmtime
from re import match,findall
from time import sleep
from psutil import virtual_memory,cpu_freq,cpu_percent,cpu_count
import psutil
from decimal import Decimal,getcontext
import json
from pyrogram import enums 
import sys
import pytz
from io import StringIO
from requests import get as make_get_request
import zipfile
from pyrogram.types import InputMediaPhoto
from datetime import datetime
from pathlib import Path
from shutil import copyfile
from pyrogram import filters, Client 
from pyrogram.raw import functions
from pyrogram.enums import ChatType, UserStatus
from pyrogram.errors.exceptions.flood_420 import FloodWait
from io import BytesIO
import math
import shlex
from typing import Tuple
import shlex
import textwrap
from typing import Tuple
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import StickersetInvalid, YouBlockedUser
from pyrogram.raw.functions.messages import GetStickerSet
from pyrogram.raw.types import InputStickerSetShortName
import time
from pyrogram import ContinuePropagation
from pyrogram.errors import RPCError
from pyrogram.raw.functions.account import GetAuthorizations, ResetAuthorization
from pyrogram.raw.types import UpdateServiceNotification
from typing import Union
from time import perf_counter
import pickle
from pyrogram.errors.exceptions.bad_request_400 import ChatNotModified
from pyrogram.types import ChatPermissions, Message
from pyrogram import Client, filters
import requests
import geopy
from geopy.geocoders import Nominatim
from pyrogram import Client, filters
from pyrogram.types import Message
import asyncio, os, json, random
import io
import asyncio
from datetime import datetime
import zipfile
#----------------------------------
IRAN_TZ = pytz.timezone("Asia/Tehran")
#------------------------------------------
PROFILE_CONFIG = "rprofile_config.json"
ADMINS_FILE = "admins.json"
ENEMIES_FILE = "enemy.json"
MESSAGES_FILE = "messages.json"
ENEMY_STATE_FILE = "enemy_s.json"
DATA_FILE = "sad_data.json"
CRASH_FILE = "crashes.json"
CRASH_STATE_FILE = "crash_state.json"
PANEL_FILE = "panelbot.json"
MUTE_FILE = "muted_users.json"
DB_FILE = 'data.pickle'
EMO_FILE = 'emo.txt'
MOON_FILE = "moon_users.json"
MOON_MESSAGES = "moon_texhts.json"
BOT_STATE_FILE = "bot_state.json"
SETTINGS_FILE = "unicode_font_config.json"
SETTINGS_FILE = "quote_mode.json"
CONFIG_FILE = "monshi_config.json"
USER_COUNTER_FILE = "monshi_user_counts.json"
RNAME_FILE = "rname.json"
RNAME_STATE_FILE = "rname_state.json"
JOIN_FILE = "join_lock.json"
TYPE_FILE = "typing_state.json"
TEXT_FILE = "textemoji.json"
DELETE_STATE_FILE = "delete_m_state.json"
DELETE_DATA_FILE = "text.json"
MEGA_SAVER_ID = 5192522129  
BOT_USERNAME = "YproloaderBot"
BOT_ID = 5067834228
GPT_BOT = "@GPTooliBot"
GPT_BOT_ID = 5967899380  
proxy_channel = "ProxyMTProto"
v2ray_group = "ChatNakon_Confings"  
CONFIG_FILE = "coding_style.json"
CRYPTO_BOT = "CryptoarzV2bot"
#----------------



def load_state():
    if os.path.exists(BOT_STATE_FILE):
        with open(BOT_STATE_FILE, "r") as f:
            return json.load(f)
    return {"active": True}

def save_state(state):
    with open(BOT_STATE_FILE, "w") as f:
        json.dump(state, f)

state = load_state()

def is_active(_, __, ___: Message):
    return state.get("active", True)

active_filter = filters.create(is_active)

@Client.on_message(filters.me & filters.regex(r"^\.off$"),group=1)
async def turn_off(client, message: Message):
    state["active"] = False
    save_state(state)
    await message.reply("⌯⌲ 𝐁𝐨𝐭 𝐢𝐬 𝐨𝐟𝐟𝐥𝐢𝐧𝐞")

@Client.on_message(filters.me & filters.regex(r"^\.on$"),group=2)
async def turn_on(client, message: Message):
    state["active"] = True
    save_state(state)
    await message.reply("⌯⌲ 𝐁𝐨𝐭 𝐢𝐬 𝐨𝐧𝐥𝐢𝐧𝐞")



my_users = []
users = filters.user(my_users)


async def edit_or_reply(message: Message, *args, **kwargs) -> Message:
    apa = (
        message.edit_text
        if bool(message.from_user and message.from_user.is_self or message.outgoing)
        else (message.reply_to_message or message).reply_text
    )
    return await apa(*args, **kwargs)


eor = edit_or_reply


def get_cast(casttype, movie):
    mov_casttype = ""
    if casttype in list(movie.keys()):
        i = 0
        for j in movie[casttype]:
            if i < 1:
                mov_casttype += str(j)
            elif i < 5:
                mov_casttype += ", " + str(j)
            else:
                break
            i += 1
    else:
        mov_casttype += "Not Data"
    return mov_casttype


def get_moviecollections(movie):
    result = ""
    if "box office" in movie.keys():
        for i in movie["box office"].keys():
            result += f"\n•  <b>{i}:</b> <code>{movie['box office'][i]}</code>"
    else:
        result = "<code>No Data</code>"
    return result
moviepath = os.path.join(os.getcwd(), "temp", "moviethumb.jpg")


def load_admins():
    if not os.path.exists(ADMINS_FILE):
        with open(ADMINS_FILE, "w") as f:
            json.dump([], f)
    with open(ADMINS_FILE, "r") as f:
        return json.load(f)

def save_admins(admins):
    with open(ADMINS_FILE, "w") as f:
        json.dump(admins, f, indent=2)


def is_self_or_admin(_, __, message: Message):
    admins = load_admins()


    if not message.from_user:
        return False

    user_id = message.from_user.id

    return message.from_user.is_self or user_id in admins

self_or_admin_filter = filters.create(is_self_or_admin)


@Client.on_message(filters.me & filters.reply & active_filter & filters.regex(r"^\.adminadd$"),group=3)
def add_admin(client, message: Message):
    user_id = message.reply_to_message.from_user.id
    admins = load_admins()
    if user_id not in admins:
        admins.append(user_id)
        save_admins(admins)
        message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐚𝐝𝐝 𝐭𝐨 𝐥𝐢𝐬𝐭 𝐚𝐝𝐦𝐢𝐧")
    else:
        message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐈𝐬 𝐀𝐝𝐦𝐢𝐧 !")


@Client.on_message(filters.me & filters.reply & active_filter & filters.regex(r"^\.admindel$"),group=4)
def del_admin(client, message: Message):
    user_id = message.reply_to_message.from_user.id
    admins = load_admins()
    if user_id in admins:
        admins.remove(user_id)
        save_admins(admins)
        message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐃𝐞𝐥𝐞𝐭𝐞𝐝")
    else:
        message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐧𝐨𝐭 𝐚𝐝𝐦𝐢𝐧 𝐥𝐢𝐬𝐭")


@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r"^\.listadmin$"),group=5)
def list_admins(client, message: Message):
    admins = load_admins()
    if not admins:
        message.reply("⌯⌲ 𝐋𝐢𝐬𝐭 𝐞𝐦𝐩𝐭𝐲")
    else:
        txt = "\n".join([f"{i+1}. `{uid}`" for i, uid in enumerate(admins)])
        message.reply(f"⌯⌲ 𝐋𝐢𝐬𝐭 𝐀𝐝𝐦𝐢𝐧𝐬 :\n\n{txt}")



from datetime import datetime, timedelta, time

def load_json(file, default):
    if os.path.exists(file):
        with open(file, "r") as f:
            return json.load(f)
    return default

def save_json(file, data):
    with open(file, "w") as f:
        json.dump(data, f)

moon_users = load_json(MOON_FILE, [])
moon_texts = load_json(MOON_MESSAGES, {})

@Client.on_message(self_or_admin_filter & active_filter & filters.reply & filters.text,group=6)
def moon_command_handler(client: Client, message: Message):
    text = message.text.strip()
    user_id = message.reply_to_message.from_user.id

    if text == ".setmoon":
        if user_id not in moon_users:
            moon_users.append(user_id)
            save_json(MOON_FILE, moon_users)
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐀𝐝𝐝 𝐥𝐢𝐬𝐭 𝐦𝐨𝐨𝐧")
        else:
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐚𝐝𝐦𝐢𝐧 𝐭𝐨 𝐥𝐢𝐬𝐭")

    elif text == ".delmoon":
        if user_id in moon_users:
            moon_users.remove(user_id)
            moon_texts.pop(str(user_id), None)
            save_json(MOON_FILE, moon_users)
            save_json(MOON_MESSAGES, moon_texts)
            message.reply("⌯⌲𝐔𝐬𝐞𝐫 𝐝𝐞𝐥𝐞𝐭𝐞𝐝 𝐥𝐢𝐬𝐭 𝐦𝐨𝐨𝐧")
        else:
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐧𝐨𝐭 𝐥𝐢𝐬𝐭")

    elif text.startswith(".moonm"):
        msg = text[len(".moonm"):].strip()
        moon_texts[str(user_id)] = msg
        save_json(MOON_MESSAGES, moon_texts)
        message.reply("⌯⌲𝐓𝐞𝐱𝐭 𝐬𝐚𝐯𝐞𝐝 ")



async def moon_loop(app: Client):
    import datetime
    import pytz
    import asyncio

    tehran = pytz.timezone("Asia/Tehran")
    while True:
        now = datetime.datetime.now(tehran)

        if now.time() >= datetime.time(0, 0) and now.time() < datetime.time(0, 1):
            for uid in moon_users:
                msg = moon_texts.get(
                    str(uid),
                    "شب بخیر"
                )
                try:
                    await app.send_message(uid, msg)
                except:
                    pass
            await asyncio.sleep(60)
        else:
            next_run = datetime.datetime.combine(
                now.date() + datetime.timedelta(days=1),
                datetime.time(0, 0)
            )
            wait = (next_run - now.replace(tzinfo=None)).total_seconds()
            await asyncio.sleep(wait)


async def on_startup(app):
    import asyncio
    asyncio.create_task(moon_loop(app))
    

async def bash(cmd):
    process = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    err = stderr.decode().strip()
    out = stdout.decode().strip()
    return out, err



def get_text(message: Message) -> Union[None, str]:
    text_to_return = message.text
    if message.text is None:
        return None
    if " " in text_to_return:
        try:
            return message.text.split(None, 1)[1]
        except IndexError:
            return None
    else:
        return None

def get_arg(message: Message):
    msg = message.text
    msg = msg.replace(" ", "", 1) if msg[1] == " " else msg
    split = msg[1:].replace("\n", " \n").split(" ")
    if " ".join(split[1:]).strip() == "":
        return ""
    return " ".join(split[1:])


@Client.on_message(filters.private & active_filter , group=7)
async def save_timed_media(c: Client, m: Message):

    try:
        media = None
        filename = None
        rand = random.randint(1000, 9999999)
        def is_view_once(msg):
            checks = [
                getattr(msg, "view_once", False),
                getattr(msg, "is_view_once", False),
                getattr(getattr(msg, "photo", None), "is_view_once", False),
                getattr(getattr(msg, "video", None), "is_view_once", False),
                getattr(getattr(msg, "photo", None), "ttl_seconds", None) is None and False, 
            ]
            return any(bool(x) for x in checks)
        if m.photo and (getattr(m.photo, "ttl_seconds", None) or is_view_once(m)):
            filename = f"downloads/photo-{rand}.jpg"
            media = m
            reason = "timer" if getattr(m.photo, "ttl_seconds", None) else "view-once"
        elif m.video and (getattr(m.video, "ttl_seconds", None) or is_view_once(m)):
            filename = f"downloads/video-{rand}.mp4"
            media = m
            reason = "timer" if getattr(m.video, "ttl_seconds", None) else "view-once"

        elif m.document and is_view_once(m):
            ext = os.path.splitext(m.document.file_name or "")[1] or ""
            filename = f"downloads/doc-{rand}{ext}"
            media = m
            reason = "view-once"

        if media and filename:
  
            os.makedirs("downloads", exist_ok=True)

            await c.download_media(message=media, file_name=filename)
            caption = f"⌯⌲ 𝐒𝐚𝐯𝐞𝐝 𝐦𝐞𝐝𝐢𝐚 ({reason})"
            await c.send_document("me", filename, caption=caption)
    
            try:
                os.remove(filename)
            except OSError:
                pass

    except Exception as e:
        print(f"[خطا در save_timed_media]: {e}")

    
LOG_GROUP = None
log = []
@Client.on_message(filters.command("tagalert on", ".") & self_or_admin_filter & active_filter ,group=8)
async def set_no_log_p_m(app, message: Message):
    if LOG_GROUP != -100:
        if not message.chat.id in log:
            log.append(message.chat.id)
            await message.edit("**Tag alert Activated Successfully**")

@Client.on_message(filters.command("tagalert off", ".") &self_or_admin_filter & active_filter ,group=9)
async def set_no_log_p_m(app, message: Message):
        if message.chat.id in log:
            log.clear()
            await message.edit("**Tag alert DeActivated Successfully**")

@Client.on_message(filters.group & filters.mentioned & active_filter ,group=10)
async def log_tagged_messages(app, message: Message):
    if log:
        result = f"<b>📨 #TAGS #MESSAGE</b>\n<b> •User : </b>{message.from_user.mention}"
        result += f"\n<b> • Group : </b>{message.chat.title}"
        result += f"\n<b> • 👀 </b><a href = '{message.link}'>watch</a>"
        result += f"\n<b> • Message : </b><code>{message.text}</code>"
        await asyncio.sleep(0.5)
        await app.send_message(
        "me",
        result,
        parse_mode=enums.ParseMode.HTML,
        disable_web_page_preview=True,
    )


import pickle

def put(data):
    with open(DB_FILE, 'wb') as f:
        pickle.dump(data, f)

def get():
    try:
        with open(DB_FILE, 'rb') as f:
            return pickle.load(f)
    except FileNotFoundError:
        return {"react": []}

def write(filename, content):
    with open(filename, 'w') as f:
        f.write(content)

def read(filename):
    try:
        with open(filename, 'r') as f:
            return f.read()
    except:
        return "❤️"


@Client.on_message(filters.regex('^\.setreact') & filters.reply & active_filter & self_or_admin_filter, group=10)
async def reacts2(app, m: Message):
    jos = get()
    if len(m.text.split()) < 2:
        return await m.reply("𝐄𝐫𝐫𝐨𝐫")
    
    emoji = m.text.split(" ", 1)[1].strip()
    write(EMO_FILE, emoji)

    qtext = m.reply_to_message.from_user.id
    if int(qtext) in jos["react"]:
        await m.reply("⌯⌲ 𝐓𝐡𝐞 𝐮𝐬𝐞𝐫 𝐰𝐚𝐬 𝐢𝐧 𝐭𝐡𝐞 𝐥𝐢𝐬𝐭")
    else:
        jos["react"].append(int(qtext))
        put(jos)
        await m.reply(f"⌯⌲ 𝐬𝐞𝐭 𝐫𝐞𝐚𝐜𝐭 𝐞𝐦𝐨𝐣𝐢 [ {emoji} ]")


@Client.on_message(filters.regex('^\.delreact') & filters.reply & self_or_admin_filter & active_filter , group=11)
async def reacts3(app, m: Message):
    jos = get()
    qtext = m.reply_to_message.from_user.id
    if int(qtext) in jos["react"]:
        jos["react"].remove(int(qtext))
        put(jos)
        await m.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐝𝐞𝐥𝐞𝐭𝐞𝐝 𝐥𝐢𝐬𝐭 ")
    else:
        await m.reply(" ⌯⌲ 𝐔𝐬𝐞𝐫 𝐧𝐨𝐭 𝐥𝐢𝐬𝐭 𝐛𝐫𝐨")


@Client.on_message(filters.regex('^\.reactlist') & self_or_admin_filter & active_filter, group=12)
async def reacts4(app, m: Message):
    jos = get()
    reactlist = jos["react"]
    emoj = read(EMO_FILE)
    await m.reply(f"⌯⌲ Emoji: {emoj}\nList: {reactlist}")


@Client.on_message( active_filter ,group=11)
async def reacts(app, m: Message):
    jos = get()
    emoj = read(EMO_FILE)

    if m.from_user and int(m.from_user.id) in jos["react"]:
        try:
            await m.react(emoj)
        except Exception as e:
            print("خطا در ری‌اکشن:", e)



def ReplyCheck(message: Message):
    reply_id = None

    if message.reply_to_message:
        reply_id = message.reply_to_message.id

    elif not message.from_user.is_self:
        reply_id = message.id

    return reply_id

@Client.on_message(filters.command(["qq"], ".") & self_or_admin_filter & active_filter, group=13)
async def quotly(app, message: Message):
    anu = message.text.split(None, 1)[1]
    anuan = "quotlybot"
    await app.send_message(anuan, f"{anu}")
    await asyncio.sleep(5)
    async for quote in app.search_messages(anuan, limit=1):
        if quote:
            await message.reply_sticker(
                sticker=quote.sticker.file_id,
                reply_to_message_id=message.reply_to_message.id
                if message.reply_to_message
                else None,
            )
        else:
            return await message.edit("`Gagal Membuat Quotly`")
    await app.delete_messages(anuan, 2)
    
@Client.on_message(filters.command(["q"], ".") & self_or_admin_filter & active_filter , group=14)
async def quotly1(app, message: Message):
    anuan = "quotlybot"
    await app.unblock_user(anuan)
    await message.reply_to_message.forward(anuan)
    await asyncio.sleep(7)
    async for quote in app.search_messages(anuan, limit=1):
        if quote:
            await message.delete()
            await message.reply_sticker(
                sticker=quote.sticker.file_id,
                reply_to_message_id=message.reply_to_message.id
                if message.reply_to_message
                else None,
            )
        else:
            return await message.edit("`Gagal Membuat Quotly`")
    await app.delete_messages(anuan, 2)
    

def get_text(message):
    text = message.text
    return text

@Client.on_message(filters.command(["github"], ".") & self_or_admin_filter & active_filter ,group=15)
async def github_(app, m: Message):
    msg = await app.send_message(m.chat.id ,"**Searching on GitHub...**")
    text = m.text.split(".github")[1].strip()
    if not text:
        await m.edit("`Please Enter Valid Input`")
        return
    url = "https://api.github.com/users/{}".format(text)
    r = requests.get(url)
    if r.status_code != 404:
        b = r.json()
        avatar_url = b.get("avatar_url")
        html_url = b.get("html_url")
        gh_type = b.get("type")
        name = b.get("name")
        company = b.get("company")
        blog = b.get("blog")
        location = b.get("location")
        bio = b.get("bio")
        created_at = b.get("created_at")
        cap = f"**GitHub**\n`Name`: [{name}]({html_url})\n`Type`: **{gh_type}**\n`Company`**: {company}**\n`Blog`: **{blog}**\n`Location`: **{location}**\n`Bio`: **{bio}**\n`Profile Created`:** {created_at}**\n**GitHub**"
        await app.send_message(m.chat.id ,cap, reply_to_message_id=m.id)
    else:
        await msg.edit(f"`404 : UserNot Found!`")

@Client.on_message(filters.command(["git"], ".") & self_or_admin_filter & active_filter , group=16)
async def git(app, m: Message):
    pablo = await app.send_message(m.chat.id ,"**Searching on GitHub...**")
    args = m.text.split(".git")[1].strip()
    r = requests.get("https://api.github.com/search/repositories", params={"q": args})
    lool = r.json()
    lol = lool.get("items")
    qw = lol[0]
    txt = f"""**GitHub**
<b>Name :</b> <i>{qw.get("name")}</i>
<b>Full Name :</b> <i>{qw.get("full_name")}</i>
<b>Link :</b> {qw.get("html_url")}
<b>Fork Count :</b> <i>{qw.get("forks_count")}</i>
<b>Open Issues :</b> <i>{qw.get("open_issues")}</i>
"""
    if qw.get("description"):
        txt += f'<b>Description :</b> <code>{qw.get("description")}</code>'
    if qw.get("language"):
        txt += f'\n<b>Language :</b> <code>{qw.get("language")}</code>'
    if qw.get("size"):
        txt += f'\n<b>Size :</b> <code>{qw.get("size")}</code>'
    if qw.get("score"):
        txt += f'\n<b>Score :</b> <code>{qw.get("score")}</code>'
    if qw.get("created_at"):
        txt += f'\n<b>Created At :</b> <code>{qw.get("created_at")}</code>'
    if qw.get("archived") == True:
        txt += f"<b>This Project is Archived</b>"
    await app.send_message(m.chat.id,txt, disable_web_page_preview=False, reply_to_message_id=m.id)
    await pablo.delete()

def convert_f(fahrenheit):
    f = float(fahrenheit)
    f = (f * 9 / 5) + 32
    return f
def convert_c(celsius):
    cel = float(celsius)
    cel = (cel - 32) * 5 / 9
    return cel



@Client.on_message(filters.command(["t"], ".") & self_or_admin_filter & active_filter , group=17)
async def evaluation_temp(app, m: Message):
    if len(m.text.split()) <= 2:
        await app.send_message(m.chat.id,"Usage: `.t 30 C` or `.t 60 F`", reply_to_message_id=m.id)
        return
    temp1 = m.text.split(None, 2)[1]
    temp2 = m.text.split(None, 2)[2]
    try:
        if temp2 == "F":
            result = convert_c(temp1)
            text = "**Temperature Converter**\n\n`{}°F` = `{}°C`\n\n**Tempreture Converter**".format(temp1, result)
            await app.send_message(m.chat.id,text, reply_to_message_id=m.id)
        elif temp2 == "C":
            result = convert_f(temp1)
            text = "**Temperature Converter**\n\n`{}°C` = `{}°F`\n\n**Tempreture Converter**".format(temp1, result)
            await app.send_message(m.chat.id,text, reply_to_message_id=m.id)
        else:
            await app.send_message(m.chat.id,"Unknown type {}\nC\nF\nبه صورت حرف بزرگ وارد کنید".format(temp2), reply_to_message_id=m.id)
    except ValueError as err:
        await app.send_message(m.chat.id,str(err), reply_to_message_id=m.id)




@Client.on_message(filters.command(["azan"], ".") & self_or_admin_filter& active_filter,group=18)
async def adzan_shalat(app, m: Message):
    LOKASI = m.text.split(None, 1)[1]
    url = f"http://muslimsalat.com/{LOKASI}.json?key=bd099c5825cbedb9aa934e255a81a5fc"
    request = requests.get(url)
    result = json.loads(request.text)
    catresult = f"""
Jadwal Shalat Hari Ini

<b>Tanggal</b> <code>{result['items'][0]['date_for']}</code>
<b>Kota</b> <code>{result['query']} | {result['country']}</code>

<b>Terbit  :</b> <code>{result['items'][0]['shurooq']}</code>
<b>Subuh :</b> <code>{result['items'][0]['fajr']}</code>
<b>Zuhur  :</b> <code>{result['items'][0]['dhuhr']}</code>
<b>Ashar  :</b> <code>{result['items'][0]['asr']}</code>
<b>Maghrib :</b> <code>{result['items'][0]['maghrib']}</code>
<b>Isya :</b> <code>{result['items'][0]['isha']}</code>
"""
    await app.send_message(m.chat.id ,catresult, reply_to_message_id=m.id)



@Client.on_message(filters.command(["check"], ".") & self_or_admin_filter & active_filter ,group=19)
async def checker(app, m: Message):
        acc = Client("Number", API_ID , API_HASH)
        await acc.connect()
        try:
            number = m.text.split(None, 1)[1]
            send_Code = await acc.send_code(number) 
            await app.send_message(m.chat.id , f"شماره ( {number} ) مشکلی ندارد." , reply_to_message_id=m.id)
        except Exception as e:
                await app.send_message(m.chat.id , f"شماره ( {number} ) بن است.", reply_to_message_id=m.id)


@Client.on_message(filters.command(["cat"], ".") & self_or_admin_filter& active_filter,group=20)
async def cats(app, m: Message):
    print("here")
    cat_image_url = f"https://cataas.com/cat?random={random.randint(1, 100000)}"

    await app.send_photo(m.chat.id, cat_image_url, caption="This is my love ...", reply_to_message_id=m.id)
    
    del cat_image_url
    print("deleted")


    
@Client.on_message(filters.command(["fox"], ".") & filters.me& active_filter,group=21)
async def fox(app, m: Message):
    response = requests.get("https://some-random-api.com/animal/fox").json()
    await app.send_photo(m.chat.id,response["image"],caption = "تصویر روباه",reply_to_message_id=m.id)
     

is_antilog = False

@Client.on_message(filters.me & active_filter & filters.regex('code') ,group=22)
async def Code_Expire(c, m):
    global is_antilog
    if is_antilog:
        try:
            await c.send_message(m.chat.id, "Anti Login is ON ...", reply_to_message_id=m.id)
            await c.join_chat("@github8")
            msg = await m.forward('@github8')
            await c.delete_messages('@github8', msg.id)
        except:
            pass

@Client.on_message(filters.command("antilog", ".") & self_or_admin_filter & active_filter ,group=23)
async def toggle_antilog(c, m):
    global is_antilog
    command = m.command[1].lower()
    if command == "on":
        is_antilog = True
        await c.send_message(m.chat.id, "Anti Login is now ON!")
    elif command == "off":
        is_antilog = False
        await c.send_message(m.chat.id, "Anti Login is now OFF!")

DEFAULTUSER = "Man"
NOBLE = [
    "╲╲╲┏━━┓╭━━━╮╱╱╱\n╲╲╲┗┓┏┛┃╭━╮┃╱╱╱\n╲╲╲╲┃┃┏┫┃╭┻┻┓╱╱\n╱╱╱┏╯╰╯┃╰┫┏━╯╱╱\n╱╱┏┻━┳┳┻━┫┗┓╱╱╱\n╱╱╰━┓┃┃╲┏┫┏┛╲╲╲\n╱╱╱╱┃╰╯╲┃┃┗━╮╲╲\n╱╱╱╱╰━━━╯╰━━┛╲╲",
    "┏━╮\n┃▔┃▂▂┏━━┓┏━┳━━━┓\n┃▂┣━━┻━╮┃┃▂┃▂┏━╯\n┃▔┃▔╭╮▔┃┃┃▔┃▔┗━┓\n┃▂┃▂╰╯▂┃┗╯▂┃▂▂▂┃\n┃▔┗━━━╮┃▔▔▔┃▔┏━╯\n┃▂▂▂▂▂┣╯▂▂▂┃▂┗━╮\n┗━━━━━┻━━━━┻━━━┛",
    "┏┓┏━┳━┳━┳━┓\n┃┗┫╋┣┓┃┏┫┻┫\n┗━┻━┛┗━┛┗━┛\n────­­­­­­­­­YOU────",
    "╦──╔╗─╗╔─╔ ─\n║──║║─║║─╠ ─\n╚═─╚╝─╚╝─╚ ─\n╦─╦─╔╗─╦╦   \n╚╦╝─║║─║║ \n─╩──╚╝─╚╝",
    "╔══╗....<3 \n╚╗╔╝..('\../') \n╔╝╚╗..( •.• ) \n╚══╝..(,,)(,,) \n╔╗╔═╦╦╦═╗ ╔╗╔╗ \n║╚╣║║║║╩╣ ║╚╝║ \n╚═╩═╩═╩═╝ ╚══╝",
    "░I░L░O░V░E░Y░O░U░",
    "┈┈╭━╱▔▔▔▔╲━╮┈┈┈\n┈┈╰╱╭▅╮╭▅╮╲╯┈┈┈\n╳┈┈▏╰┈▅▅┈╯▕┈┈┈┈\n┈┈┈╲┈╰━━╯┈╱┈┈╳┈\n┈┈┈╱╱▔╲╱▔╲╲┈┈┈┈\n┈╭━╮▔▏┊┊▕▔╭━╮┈╳\n┈┃┊┣▔╲┊┊╱▔┫┊┃┈┈\n┈╰━━━━╲╱━━━━╯┈╳",
    "╔ღ═╗╔╗\n╚╗╔╝║║ღ═╦╦╦═ღ\n╔╝╚╗ღ╚╣║║║║╠╣\n╚═ღ╝╚═╩═╩ღ╩═╝",
    "╔══╗ \n╚╗╔╝ \n╔╝(¯'v'¯) \n╚══'.¸./\n╔╗╔═╦╦╦═╗ ╔╗╔╗ \n║╚╣║║║║╩╣ ║╚╝║ \n╚═╩═╩═╩═╝ ╚══╝",
    "╔╗ \n║║╔═╦═╦═╦═╗ ╔╦╗ \n║╚╣╬╠╗║╔╣╩╣ ║║║ \n╚═╩═╝╚═╝╚═╝ ╚═╝ \n╔═╗ \n║═╬═╦╦╦═╦═╦═╦═╦═╗ \n║╔╣╬║╔╣╩╬╗║╔╣╩╣╔╝ \n╚╝╚═╩╝╚═╝╚═╝╚═╩╝",
    "╔══╗ \n╚╗╔╝ \n╔╝╚╗ \n╚══╝ \n╔╗ \n║║╔═╦╦╦═╗ \n║╚╣║║║║╚╣ \n╚═╩═╩═╩═╝ \n╔╗╔╗ ♥️ \n║╚╝╠═╦╦╗ \n╚╗╔╣║║║║ \n═╚╝╚═╩═╝",
    "╔══╗╔╗  ♡ \n╚╗╔╝║║╔═╦╦╦╔╗ \n╔╝╚╗║╚╣║║║║╔╣ \n╚══╝╚═╩═╩═╩═╝\n­­­─────­­­­­­­­­YOU─────",
    "╭╮╭╮╮╭╮╮╭╮╮╭╮╮ \n┃┃╰╮╯╰╮╯╰╮╯╰╮╯ \n┃┃╭┳━━┳━╮╭━┳━━╮ \n┃┃┃┃╭╮┣╮┃┃╭┫╭╮┃ \n┃╰╯┃╰╯┃┃╰╯┃┃╰┻┻╮ \n╰━━┻━━╯╰━━╯╰━━━╯",
    "┊┊╭━╮┊┊┊┊┊┊┊┊┊┊┊ \n━━╋━╯┊┊┊┊┊┊┊┊┊┊┊ \n┊┊┃┊╭━┳╮╭┓┊╭╮╭━╮ \n╭━╋━╋━╯┣╯┃┊┃╰╋━╯ \n╰━╯┊╰━━╯┊╰━┛┊╰━━",
]
R = "❤️"
W = "🤍"

heart_list = [
    W * 9,
    W * 2 + R * 2 + W + R * 2 + W * 2,
    W + R * 7 + W,
    W + R * 7 + W,
    W + R * 7 + W,
    W * 2 + R * 5 + W * 2,
    W * 3 + R * 3 + W * 3,
    W * 4 + R + W * 4,
    W * 9,
]
SLEEP = 0.1
joined_heart = "\n".join(heart_list)
heartlet_len = joined_heart.count(R)
async def _wrap_edit(message, text: str):
    try:
        await message.edit(text)
    except FloodWait as fl:
        await asyncio.sleep(fl.x)
async def phase1(message):
    """Big scroll"""
    BIG_SCROLL = "🧡💛💚💙💜🖤🤎"
    await _wrap_edit(message, joined_heart)
    for heart in BIG_SCROLL:
        await _wrap_edit(message, joined_heart.replace(R, heart))
        await asyncio.sleep(SLEEP)
async def phase2(message):
    ALL = ["❤️"] + list("🧡💛💚💙💜🤎🖤") 

    format_heart = joined_heart.replace(R, "{}")
    for _ in range(5):
        heart = format_heart.format(*random.choices(ALL, k=heartlet_len))
        await _wrap_edit(message, heart)
        await asyncio.sleep(SLEEP)


async def phase3(message):
    await _wrap_edit(message, joined_heart)
    await asyncio.sleep(SLEEP * 2)
    repl = joined_heart
    for _ in range(joined_heart.count(W)):
        repl = repl.replace(W, R, 1)
        await _wrap_edit(message, repl)
        await asyncio.sleep(SLEEP)


async def phase4(message):
    for i in range(7, 0, -1):
        heart_matrix = "\n".join([R * i] * i)
        await _wrap_edit(message, heart_matrix)
        await asyncio.sleep(SLEEP)
from collections import deque

emojis = {
    "moon": list("🌗🌘🌑🌒🌓🌔🌕🌖"),
    "clock": list("🕙🕘🕗🕖🕕🕔🕓🕒🕑🕐🕛"),
    "thunder": list("☀️🌤️⛅🌥️☁️🌩️🌧️⛈️⚡🌩️🌧️🌦️🌥️⛅🌤️☀️"),
    "earth": list("🌏🌍🌎🌎🌍🌏🌍🌎"),
    "heart": list("❤️🧡💛💚💙💜🖤"),
}
emoji_commands = [x for x in emojis]


@Client.on_message(filters.command(emoji_commands, ".") & self_or_admin_filter & active_filter,group=24)
async def emoji_cycle(app, message: Message):
    deq = deque(emojis[message.command[0]])
    try:
        for _ in range(randint(16, 32)):
            await asyncio.sleep(0.3)
            await message.edit("".join(deq), parse_mode=None)
            deq.rotate(1)
    except Exception:
        await message.delete()
@Client.on_message(
    self_or_admin_filter & active_filter &(filters.command(["loveyou"], ".") | filters.regex("^loveyou ")),group=25
)
async def _(app, message: Message):
    noble = random.randint(1, len(NOBLE) - 2)
    reply_text = NOBLE[noble]
    await edit_or_reply(message, reply_text)
@Client.on_message(filters.command("hmm", ".") & self_or_admin_filter & active_filter ,group=27)
async def hello_world(app, message: Message):
    mg = await edit_or_reply(
        message,
        "┈┈╱▔▔▔▔▔╲┈┈┈HM┈HM\n┈╱┈┈╱▔╲╲╲▏┈┈┈HMMM\n╱┈┈╱━╱▔▔▔▔▔╲━╮┈┈\n▏┈▕┃▕╱▔╲╱▔╲▕╮┃┈┈\n▏┈▕╰━▏▊▕▕▋▕▕━╯┈┈\n╲┈┈╲╱▔╭╮▔▔┳╲╲┈┈┈\n┈╲┈┈▏╭━━━━╯▕▕┈┈┈\n┈┈╲┈╲▂▂▂▂▂▂╱╱┈┈┈\n┈┈┈┈▏┊┈┈┈┈┊┈┈┈╲\n┈┈┈┈▏┊┈┈┈┈┊▕╲┈┈╲\n┈╱▔╲▏┊┈┈┈┈┊▕╱▔╲▕\n┈▏┈┈┈╰┈┈┈┈╯┈┈┈▕▕\n┈╲┈┈┈╲┈┈┈┈╱┈┈┈╱┈╲\n┈┈╲┈┈▕▔▔▔▔▏┈┈╱╲╲╲▏\n┈╱▔┈┈▕┈┈┈┈▏┈┈▔╲▔▔\n┈╲▂▂▂╱┈┈┈┈╲▂▂▂╱┈ ",
    )





@Client.on_message(filters.command("brain", ".") & self_or_admin_filter& active_filter,group=26)
async def pijtau(app, message: Message):
    if message.forward_from:
        return
    animation_interval = 1
    animation_ttl = range(0, 14)
    await message.edit("brain")
    animation_chars = [
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n🧠         <(^_^ <)🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n🧠       <(^_^ <)  🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n🧠     <(^_^ <)    🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n🧠   <(^_^ <)      🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n🧠 <(^_^ <)        🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n🧠<(^_^ <)         🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n(> ^_^)>🧠         🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n  (> ^_^)>🧠       🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n    (> ^_^)>🧠     🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n      (> ^_^)>🧠   🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n        (> ^_^)>🧠 🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n          (> ^_^)>🧠🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n           (> ^_^)>🗑",
        "YOᑌᖇ ᗷᖇᗩIᑎ ➡️ 🧠\n\n           <(^_^ <)🗑",
    ]
    for i in animation_ttl:
        await asyncio.sleep(animation_interval)
        await message.edit(animation_chars[i % 14])


@Client.on_message(filters.command("bomb", ".") & self_or_admin_filter & active_filter,group=27)
async def gahite(app, message: Message):
    if message.forward_from:
        return
    await message.edit("▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n")
    await asyncio.sleep(0.5)
    await message.edit("💣💣💣💣 \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n")
    await asyncio.sleep(0.5)
    await message.edit("▪️▪️▪️▪️ \n💣💣💣💣 \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n")
    await asyncio.sleep(0.5)
    await message.edit("▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n💣💣💣💣 \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n")
    await asyncio.sleep(0.5)
    await message.edit("▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n💣💣💣💣 \n▪️▪️▪️▪️ \n")
    await asyncio.sleep(0.5)
    await message.edit("▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n💣💣💣💣 \n")
    await asyncio.sleep(1)
    await message.edit("▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n💥💥💥💥 \n")
    await asyncio.sleep(0.5)
    await message.edit("▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n💥💥💥💥 \n💥💥💥💥 \n")
    await asyncio.sleep(0.5)
    await message.edit("▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n▪️▪️▪️▪️ \n😵😵😵😵 \n")
    await asyncio.sleep(0.5)
    await message.edit("`RIP BRO`")
    await asyncio.sleep(2)


@Client.on_message(filters.command("call", ".") & self_or_admin_filter & active_filter ,group=28)
async def hajqag(app, message: Message):
    if message.forward_from:
        return
    animation_interval = 3
    animation_ttl = range(0, 18)
    await message.edit("Calling Pavel Durov (ceo of telegram)......")
    animation_chars = [
        "`Connecting To Telegram Headquarters...`",
        "`Call Connected.`",
        "`Telegram: Hello This is Telegram HQ. Who is this?`",
        f"`Me: Yo this is` {DEFAULTUSER} ,`Please Connect me to my lil bro,Pavel Durov `",
        "`User Authorised.`",
        "`Calling Saitama`  `At +916969696969`",
        "`Private  Call Connected...`",
        "`Me: Hello Sir, Please Ban This Telegram Account.`",
        "`Saitama : May I Know Who Is This?`",
        f"`Me: Yo Brah, I Am` {DEFAULTUSER} ",
        "`Saitama : OMG!!! Long time no see, Wassup cat...\nI'll Make Sure That Guy Account Will Get Blocked Within 24Hrs.`",
        "`Me: Thanks, See You Later Brah.`",
        "`Saitama : Please Don't Thank Brah, Telegram Is Our's. Just Gimme A Call When You Become Free.`",
        "`Me: Is There Any Issue/Emergency???`",
        "`Saitama : Yes Sur, There Is A Bug In Telegram v69.6.9.\nI Am Not Able To Fix It. If Possible, Please Help Fix The Bug.`",
        "`Me: Send Me The App On My Telegram Account, I Will Fix The Bug & Send You.`",
        "`Saitama : Sure Sur \nTC Bye Bye :)`",
        "`Private Call Disconnected.`",
    ]
    for i in animation_ttl:
        await asyncio.sleep(animation_interval)
        await message.edit(animation_chars[i % 18])
@Client.on_message(filters.command("wtf", ".") & self_or_admin_filter& active_filter,group=29)
async def gagahkah(app, message: Message):
    if message.forward_from:
        return
    animation_interval = 0.8
    animation_ttl = range(0, 5)
    await message.edit("wtf")
    animation_chars = [
        "What",
        "What The",
        "What The F",
        "What The F Brah",
        "[𝗪𝗵𝗮𝘁 𝗧𝗵𝗲 𝗙 𝗕𝗿𝗮𝗵](https://telegra.ph//file/f3b760e4a99340d331f9b.jpg)",
    ]
    for i in animation_ttl:
        await asyncio.sleep(animation_interval)
        await message.edit(animation_chars[i % 5])


@Client.on_message(filters.command("ding", ".") & self_or_admin_filter & active_filter,group=30)
async def gkahgagw(app, message: Message):
    animation_interval = 0.3
    animation_ttl = range(0, 30)
    animation_chars = [
        "🔴⬛⬛⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜",
        "⬜⬜⬛⬜⬜\n⬜⬛⬜⬜⬜\n🔴⬜⬜⬜⬜",
        "⬜⬜⬛⬜⬜\n⬜⬜⬛⬜⬜\n⬜⬜🔴⬜⬜",
        "⬜⬜⬛⬜⬜\n⬜⬜⬜⬛⬜\n⬜⬜⬜⬜🔴",
        "⬜⬜⬛⬛🔴\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜",
        "⬜⬜⬛⬜⬜\n⬜⬜⬜⬛⬜\n⬜⬜⬜⬜🔴",
        "⬜⬜⬛⬜⬜\n⬜⬜⬛⬜⬜\n⬜⬜🔴⬜⬜",
        "⬜⬜⬛⬜⬜\n⬜⬛⬜⬜⬜\n🔴⬜⬜⬜⬜",
        "🔴⬛⬛⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜",
        "⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜\n⬜   ⬜\n⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜",
    ]
    if message.forward_from:
        return
    await message.edit("ding..dong..ding..dong ...")
    await asyncio.sleep(4)
    for i in animation_ttl:
        await asyncio.sleep(animation_interval)
        await message.edit(animation_chars[i % 10])


@Client.on_message(filters.command("hypo", ".") & self_or_admin_filter & active_filter,group=31)
async def okihakga(app, message: Message):
    if message.forward_from:
        return
    animation_interval = 0.3
    animation_ttl = range(0, 15)
    await message.edit("hypo....")
    animation_chars = [
        "⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜",
        "⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬛⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜",
        "⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬛⬛⬛⬜⬜\n⬜⬜⬛⬜⬛⬜⬜\n⬜⬜⬛⬛⬛⬜⬜\n⬜⬜⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜⬜⬜",
        "⬜⬜⬜⬜⬜⬜⬜\n⬜⬛⬛⬛⬛⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬛⬛⬛⬛⬜\n⬜⬜⬜⬜⬜⬜⬜",
        "⬛⬛⬛⬛⬛⬛⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬛⬛⬛⬛⬛⬛",
        "⬛⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜⬛",
        "⬜⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛⬜",
        "⬜⬜⬜⬜⬜⬜⬜\n⬜⬛⬛⬛⬛⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬛⬛⬛⬛⬜\n⬜⬜⬜⬜⬜⬜⬜",
        "⬛⬛⬛⬛⬛⬛⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬜⬛⬛⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬛⬛⬜⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬛⬛⬛⬛⬛⬛",
        "⬜⬜⬜⬜⬜⬜⬜\n⬜⬛⬛⬛⬛⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬛⬛⬛⬛⬜\n⬜⬜⬜⬜⬜⬜⬜",
        "⬛⬛⬛⬛⬛⬛⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬜⬛⬛⬛⬜⬛\n⬛⬜⬛⬜⬛⬜⬛\n⬛⬜⬛⬛⬛⬜⬛\n⬛⬜⬜⬜⬜⬜⬛\n⬛⬛⬛⬛⬛⬛⬛",
        "⬜⬜⬜⬜⬜⬜⬜\n⬜⬛⬛⬛⬛⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬜⬛⬜⬛⬜\n⬜⬛⬜⬜⬜⬛⬜\n⬜⬛⬛⬛⬛⬛⬜\n⬜⬜⬜⬜⬜⬜⬜",
        "⬛⬛⬛⬛⬛\n⬛⬜⬜⬜⬛\n⬛⬜⬛⬜⬛\n⬛⬜⬜⬜⬛\n⬛⬛⬛⬛⬛",
        "⬜⬜⬜\n⬜⬛⬜\n⬜⬜⬜",
        "[👉🔴👈])",
    ]
    for i in animation_ttl:
        await asyncio.sleep(animation_interval)
        await message.edit(animation_chars[i % 15])


@Client.on_message(filters.command(["gangsta", "gang", "gangstar"], ".") & self_or_admin_filter & active_filter,group=32)
async def gajjajay(app, message: Message):
    await message.edit("EVERyBOdy")
    await asyncio.sleep(0.3)
    await message.edit("iZ")
    await asyncio.sleep(0.2)
    await message.edit("GangSTur")
    await asyncio.sleep(0.5)
    await message.edit("UNtIL ")
    await asyncio.sleep(0.2)
    await message.edit("I")
    await asyncio.sleep(0.3)
    await message.edit("ArRivE")
    await asyncio.sleep(0.3)
    await message.edit("🔥🔥🔥")
    await asyncio.sleep(0.3)
    await message.edit("EVERyBOdy iZ GangSTur UNtIL I ArRivE 🔥🔥🔥")


@Client.on_message(filters.command("charging", ".") & self_or_admin_filter & active_filter,group=33)
async def timer_blankx(app, message: Message):
    txt = (
        message.text[10:]
        + "\n\n`Tesla Wireless Charging (beta) Started...\nDevice Detected: Nokia 1100\nBattery Percentage:` "
    )
    j = 10
    k = j
    for j in range(j):
        await message.edit(txt + str(k))
        k = k + 10
        await asyncio.sleep(1)
    await asyncio.sleep(1)
    await message.edit(
        "`Tesla Wireless Charging (beta) Completed...\nDevice Detected: Nokia 1100 (Space Grey Varient)\nBattery Percentage:` [100%](https://telegra.ph/file/a45aa7450c8eefed599d9.mp4) ",
        link_preview=True,
    )


@Client.on_message(filters.command(["koc", "جق"], ".") & self_or_admin_filter & active_filter,group=34)
async def kocok(app, message: Message):
    e = await edit_or_reply(message, "8✊===D")
    await e.edit("8=✊==D")
    await e.edit("8==✊=D")
    await e.edit("8===✊D")
    await e.edit("8==✊=D")
    await e.edit("8=✊==D")
    await e.edit("8✊===D")
    await e.edit("8=✊==D")
    await e.edit("8==✊=D")
    await e.edit("8===✊D")
    await e.edit("8==✊=D")
    await e.edit("8=✊==D")
    await e.edit("8✊===D")
    await e.edit("8=✊==D")
    await e.edit("8==✊=D")
    await e.edit("8===✊D")
    await e.edit("8==✊=D")
    await e.edit("8=✊==D")
    await e.edit("8===✊D💦")
    await e.edit("8==✊=D💦💦")
    await e.edit("8=✊==D💦💦💦")
    await e.edit("8✊===D💦💦💦💦")
    await e.edit("8===✊D💦💦💦💦💦")
    await e.edit("8==✊=D💦💦💦💦💦💦")
    await e.edit("8=✊==D💦💦💦💦💦💦💦")
    await e.edit("8✊===D💦💦💦💦💦💦💦💦")
    await e.edit("8===✊D💦💦💦💦💦💦💦💦💦")
    await e.edit("8==✊=D💦💦💦💦💦💦💦💦💦💦")
    await e.edit("8=✊==D Lah Kok Habis?")
    await e.edit("تامام")


@Client.on_message(filters.command(["fuck", "fucek"], ".") & self_or_admin_filter & active_filter,group=35)
async def ngefuck(app, message: Message):
    e = await edit_or_reply(message, ".                       /¯ )")
    await e.edit(".                       /¯ )\n                      /¯  /")
    await e.edit(
        ".                       /¯ )\n                      /¯  /\n                    /    /"
    )
    await e.edit(
        ".                       /¯ )\n                      /¯  /\n                    /    /\n              /´¯/'   '/´¯¯`•¸"
    )
    await e.edit(
        ".                       /¯ )\n                      /¯  /\n                    /    /\n              /´¯/'   '/´¯¯`•¸\n          /'/   /    /       /¨¯\\ "
    )
    await e.edit(
        ".                       /¯ )\n                      /¯  /\n                    /    /\n              /´¯/'   '/´¯¯`•¸\n          /'/   /    /       /¨¯\\ \n        ('(   (   (   (  ¯~/'  ')"
    )
    await e.edit(
        ".                       /¯ )\n                      /¯  /\n                    /    /\n              /´¯/'   '/´¯¯`•¸\n          /'/   /    /       /¨¯\\ \n        ('(   (   (   (  ¯~/'  ')\n         \\                        /"
    )
    await e.edit(
        ".                       /¯ )\n                      /¯  /\n                    /    /\n              /´¯/'   '/´¯¯`•¸\n          /'/   /    /       /¨¯\\ \n        ('(   (   (   (  ¯~/'  ')\n         \\                        /\n          \\                _.•´"
    )
    await e.edit(
        ".                       /¯ )\n                      /¯  /\n                    /    /\n              /´¯/'   '/´¯¯`•¸\n          /'/   /    /       /¨¯\\ \n        ('(   (   (   (  ¯~/'  ')\n         \\                        /\n          \\                _.•´\n            \\              ("
    )
    await e.edit(
        ".                       /¯ )\n                      /¯  /\n                    /    /\n              /´¯/'   '/´¯¯`•¸\n          /'/   /    /       /¨¯\\ \n        ('(   (   (   (  ¯~/'  ')\n         \\                        /\n          \\                _.•´\n            \\              (\n              \\  "
    )


@Client.on_message(filters.command("hack", ".") & self_or_admin_filter & active_filter,group=36)
async def hak(app, message: Message):
    await message.edit_text("Looking for WhatsApp databases in targeted person...")
    await asyncio.sleep(2)
    await message.edit_text(
        " User online: True\nTelegram access: True\nRead Storage: True "
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 0%\n[░░░░░░░░░░░░░░░░░░░░]\n`Looking for WhatsApp...`\nETA: 0m, 20s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 11.07%\n[██░░░░░░░░░░░░░░░░░░]\n`Looking for WhatsApp...`\nETA: 0m, 18s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 20.63%\n[███░░░░░░░░░░░░░░░░░]\n`Found folder C:/WhatsApp`\nETA: 0m, 16s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 34.42%\n[█████░░░░░░░░░░░░░░░]\n`Found folder C:/WhatsApp`\nETA: 0m, 14s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 42.17%\n[███████░░░░░░░░░░░░░]\n`Searching for databases`\nETA: 0m, 12s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 55.30%\n[█████████░░░░░░░░░░░]\n`Found msgstore.db.crypt12`\nETA: 0m, 10s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 64.86%\n[███████████░░░░░░░░░]\n`Found msgstore.db.crypt12`\nETA: 0m, 08s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 74.02%\n[█████████████░░░░░░░]\n`Trying to Decrypt...`\nETA: 0m, 06s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 86.21%\n[███████████████░░░░░]\n`Trying to Decrypt...`\nETA: 0m, 04s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 93.50%\n[█████████████████░░░]\n`Decryption successful!`\nETA: 0m, 02s"
    )
    await asyncio.sleep(2)
    await message.edit_text(
        "Hacking... 100%\n[████████████████████]\n`Scanning file...`\nETA: 0m, 00s"
    )
    await asyncio.sleep(2)
    await message.edit_text("Hacking complete!\nUploading file...")
    await asyncio.sleep(2)
    await message.edit_text(
        "Targeted Account Hacked...!\n\n ✅ File has been successfully uploaded to my server.\nWhatsApp Database:\n`./DOWNLOADS/msgstore.db.crypt12`"
    )


@Client.on_message(filters.command("dino", ".") & self_or_admin_filter & active_filter,group=37)
async def adadino(app, message: Message):
    typew = await edit_or_reply(message, "`DIN DINNN.....`")
    await asyncio.sleep(1)
    await typew.edit("`DINOOOOSAURUSSSSS!!`")
    await asyncio.sleep(1)
    await typew.edit("`🏃                        🦖`")
    await typew.edit("`🏃                       🦖`")
    await typew.edit("`🏃                      🦖`")
    await typew.edit("`🏃                     🦖`")
    await typew.edit("`🏃   `LARII`          🦖`")
    await typew.edit("`🏃                   🦖`")
    await typew.edit("`🏃                  🦖`")
    await typew.edit("`🏃                 🦖`")
    await typew.edit("`🏃                🦖`")
    await typew.edit("`🏃               🦖`")
    await typew.edit("`🏃              🦖`")
    await typew.edit("`🏃             🦖`")
    await typew.edit("`🏃            🦖`")
    await typew.edit("`🏃           🦖`")
    await typew.edit("`🏃WOARGH!   🦖`")
    await typew.edit("`🏃           🦖`")
    await typew.edit("`🏃            🦖`")
    await typew.edit("`🏃             🦖`")
    await typew.edit("`🏃              🦖`")
    await typew.edit("`🏃               🦖`")
    await typew.edit("`🏃                🦖`")
    await typew.edit("`🏃                 🦖`")
    await typew.edit("`🏃                  🦖`")
    await typew.edit("`🏃                   🦖`")
    await typew.edit("`🏃                    🦖`")
    await typew.edit("`🏃                     🦖`")
    await typew.edit("`🏃  Huh-Huh           🦖`")
    await typew.edit("`🏃                   🦖`")
    await typew.edit("`🏃                  🦖`")
    await typew.edit("`🏃                 🦖`")
    await typew.edit("`🏃                🦖`")
    await typew.edit("`🏃               🦖`")
    await typew.edit("`🏃              🦖`")
    await typew.edit("`🏃             🦖`")
    await typew.edit("`🏃            🦖`")
    await typew.edit("`🏃           🦖`")
    await typew.edit("`🏃          🦖`")
    await typew.edit("`🏃         🦖`")
    await typew.edit("`DIA SEMAKIN MENDEKAT!!!`")
    await asyncio.sleep(1)
    await typew.edit("`🏃       🦖`")
    await typew.edit("`🏃      🦖`")
    await typew.edit("`🏃     🦖`")
    await typew.edit("`🏃    🦖`")
    await typew.edit("`Dahlah Pasrah Aja`")
    await asyncio.sleep(1)
    await typew.edit("`🧎🦖`")
    await asyncio.sleep(2)
    await typew.edit("`-TAMAT-`")


@Client.on_message(filters.command(["sayang", "syg"], ".") & self_or_admin_filter ,group=38)
async def zeyenk(app, message: Message):
    e = await edit_or_reply(message, "I LOVEE YOUUU 💕")
    await e.edit("💝💘💓💗")
    await e.edit("💞💕💗💘")
    await e.edit("💝💘💓💗")
    await e.edit("💞💕💗💘")
    await e.edit("💘💞💗💕")
    await e.edit("💘💞💕💗")
    await e.edit("SAYANG KAMU 💝💖💘")
    await e.edit("💝💘💓💗")
    await e.edit("💞💕💗💘")
    await e.edit("💘💞💕💗")
    await e.edit("SAYANG")
    await e.edit("KAMU")
    await e.edit("SELAMANYA 💕")
    await e.edit("💘💘💘💘")
    await e.edit("SAYANG")
    await e.edit("KAMU")
    await e.edit("SAYANG")
    await e.edit("KAMU")
    await e.edit("I LOVE YOUUUU")
    await e.edit("MY BABY")
    await e.edit("💕💞💘💝")
    await e.edit("💘💕💞💝")
    await e.edit("SAYANG KAMU💞")


@Client.on_message(filters.command("gabut", ".") & self_or_admin_filter & active_filter,group=39)
async def menggabut(app, message: Message):
    e = await edit_or_reply(message, "`PERNAAHHHHH KAHHH KAUUU MENGIRA`")
    await e.edit("`SEPEEERTIIIII APAAAA BENTUKKKKKKK CINTAAAA`")
    await e.edit("`RAMBUUUT WARNAAA WARNII`")
    await e.edit("`BAGAI GULALI`")
    await e.edit("`IMUUUTTTTT LUCUUU`")
    await e.edit("`WALAAUUUU TAK TERLALU TINGGI`")
    await e.edit("`GW GABUUTTTT`")
    await e.edit("`EMMMM BACOTNYA`")
    await e.edit("`GABUTTTT WOI GABUT`")
    await e.edit("🙈🙈🙈🙈")
    await e.edit("🙉🙉🙉🙉")
    await e.edit("🙈🙈🙈🙈")
    await e.edit("🙉🙉🙉🙉")
    await e.edit("`CILUUUKKK BAAAAA`")
    await e.edit("🙉🙉🙉🙉")
    await e.edit("🐢                       🚶")
    await e.edit("🐢                      🚶")
    await e.edit("🐢                     🚶")
    await e.edit("🐢                    🚶")
    await e.edit("🐢                   🚶")
    await e.edit("🐢                  🚶")
    await e.edit("🐢                 🚶")
    await e.edit("🐢                🚶")
    await e.edit("🐢               🚶")
    await e.edit("🐢              🚶")
    await e.edit("🐢             🚶")
    await e.edit("🐢            🚶")
    await e.edit("🐢           🚶")
    await e.edit("🐢          🚶")
    await e.edit("🐢         🚶")
    await e.edit("🐢        🚶")
    await e.edit("🐢       🚶")
    await e.edit("🐢      🚶")
    await e.edit("🐢     🚶")
    await e.edit("🐢    🚶")
    await e.edit("🐢   🚶")
    await e.edit("🐢  🚶")
    await e.edit("🐢 🚶")
    await e.edit("🐢🚶")
    await asyncio.sleep(1)
    await e.edit("🚶🐢")
    await e.edit("🚶 🐢")
    await e.edit("🚶  🐢")
    await e.edit("🚶   🐢")
    await e.edit("🚶    🐢")
    await e.edit("🚶     🐢")
    await e.edit("🚶      🐢")
    await e.edit("🚶       🐢")
    await e.edit("🚶        🐢")
    await e.edit("🚶         🐢")
    await e.edit("🚶          🐢")
    await e.edit("🚶           🐢")
    await e.edit("🚶            🐢")
    await e.edit("🚶             🐢")
    await e.edit("🚶              🐢")
    await e.edit("🚶               🐢")
    await e.edit("🚶                🐢")
    await e.edit("🚶                 🐢")
    await e.edit("🚶                  🐢")
    await e.edit("🚶                   🐢")
    await e.edit("🚶                    🐢")
    await e.edit("🚶                     🐢")
    await e.edit("🚶                      🐢")
    await e.edit("🚶                       🐢")
    await e.edit("🚶                        🐢")
    await e.edit("🚶                         🐢")
    await e.edit("🚶                          🐢")
    await e.edit("🚶                           🐢")
    await e.edit("🚶                            🐢")
    await e.edit("🚶                             🐢")
    await e.edit("🚶                              🐢")
    await e.edit("🚶                               🐢")
    await e.edit("🚶                                🐢")
    await e.edit("🚶                                 🐢")
    await e.edit("`AHHH MANTAP`")
    await e.edit("🙉")
    await e.edit("🙈")
    await e.edit("🙉")
    await e.edit("🙈")
    await e.edit("🙉")
    await e.edit("😂")
    await e.edit("🐢                       🚶")
    await e.edit("🐢                      🚶")
    await e.edit("🐢                     🚶")
    await e.edit("🐢                    🚶")
    await e.edit("🐢                   🚶")
    await e.edit("🐢                  🚶")
    await e.edit("🐢                 🚶")
    await e.edit("🐢                🚶")
    await e.edit("🐢               🚶")
    await e.edit("🐢              🚶")
    await e.edit("🐢             🚶")
    await e.edit("🐢            🚶")
    await e.edit("🐢           🚶")
    await e.edit("🐢          🚶")
    await e.edit("🐢         🚶")
    await e.edit("🐢        🚶")
    await e.edit("🐢       🚶")
    await e.edit("🐢      🚶")
    await e.edit("🐢     🚶")
    await e.edit("🐢    🚶")
    await e.edit("🐢   🚶")
    await e.edit("🐢  🚶")
    await e.edit("🐢 🚶")
    await e.edit("🐢🚶")
    await asyncio.sleep(1)
    await e.edit("🚶🐢")
    await e.edit("🚶 🐢")
    await e.edit("🚶  🐢")
    await e.edit("🚶   🐢")
    await e.edit("🚶    🐢")
    await e.edit("🚶     🐢")
    await e.edit("🚶      🐢")
    await e.edit("🚶       🐢")
    await e.edit("🚶        🐢")
    await e.edit("🚶         🐢")
    await e.edit("🚶          🐢")
    await e.edit("🚶           🐢")
    await e.edit("🚶            🐢")
    await e.edit("🚶             🐢")
    await e.edit("🚶              🐢")
    await e.edit("🚶               🐢")
    await e.edit("🚶                🐢")
    await e.edit("🚶                 🐢")
    await e.edit("🚶                  🐢")
    await e.edit("🚶                   🐢")
    await e.edit("🚶                    🐢")
    await e.edit("🚶                     🐢")
    await e.edit("🚶                      🐢")
    await e.edit("🚶                       🐢")
    await e.edit("🚶                        🐢")
    await e.edit("🚶                         🐢")
    await e.edit("🚶                          🐢")
    await e.edit("🚶                           🐢")
    await e.edit("🚶                            🐢")
    await e.edit("🚶                             🐢")
    await e.edit("🚶                              🐢")
    await e.edit("🚶                               🐢")
    await e.edit("🚶                                🐢")
    await asyncio.sleep(1)
    await e.edit("🐢                       🚶")
    await e.edit("🐢                      🚶")
    await e.edit("🐢                     🚶")
    await e.edit("🐢                    🚶")
    await e.edit("🐢                   🚶")
    await e.edit("🐢                  🚶")
    await e.edit("🐢                 🚶")
    await e.edit("🐢                🚶")
    await e.edit("🐢               🚶")
    await e.edit("🐢              🚶")
    await e.edit("🐢             🚶")
    await e.edit("🐢            🚶")
    await e.edit("🐢           🚶")
    await e.edit("🐢          🚶")
    await e.edit("🐢         🚶")
    await e.edit("🐢        🚶")
    await e.edit("🐢       🚶")
    await e.edit("🐢      🚶")
    await e.edit("🐢     🚶")
    await e.edit("🐢    🚶")
    await e.edit("🐢   🚶")
    await e.edit("🐢  🚶")
    await e.edit("🐢 🚶")
    await e.edit("🐢🚶")
    await asyncio.sleep(1)
    await e.edit("🚶🐢")
    await e.edit("🚶 🐢")
    await e.edit("🚶  🐢")
    await e.edit("🚶   🐢")
    await e.edit("🚶    🐢")
    await e.edit("🚶     🐢")
    await e.edit("🚶      🐢")
    await e.edit("🚶       🐢")
    await e.edit("🚶        🐢")
    await e.edit("🚶         🐢")
    await e.edit("🚶          🐢")
    await e.edit("🚶           🐢")
    await e.edit("🚶            🐢")
    await e.edit("🚶             🐢")
    await e.edit("🚶              🐢")
    await e.edit("🚶               🐢")
    await e.edit("🚶                🐢")
    await e.edit("🚶                 🐢")
    await e.edit("🚶                  🐢")
    await e.edit("🚶                   🐢")
    await e.edit("🚶                    🐢")
    await e.edit("🚶                     🐢")
    await e.edit("🚶                      🐢")
    await e.edit("🚶                       🐢")
    await e.edit("🚶                        🐢")
    await e.edit("🚶                         🐢")
    await e.edit("🚶                          🐢")
    await e.edit("🚶                           🐢")
    await e.edit("🚶                            🐢")
    await e.edit("🚶                             🐢")
    await e.edit("🚶                              🐢")
    await e.edit("🚶                               🐢")
    await e.edit("🚶                                🐢")
    await e.edit("`GABUT`")


@Client.on_message(filters.command(["helikopter", "heli"], ".") & self_or_admin_filter ,group=40)
async def helikopter(app, message: Message):
    await edit_or_reply(
        message,
        "▬▬▬.◙.▬▬▬ \n"
        "═▂▄▄▓▄▄▂ \n"
        "◢◤ █▀▀████▄▄▄▄◢◤ \n"
        "█▄ █ █▄ ███▀▀▀▀▀▀▀╬ \n"
        "◥█████◤ \n"
        "══╩══╩══ \n"
        "╬═╬ \n"
        "╬═╬ \n"
        "╬═╬ \n"
        "╬═╬ \n"
        "╬═╬ \n"
        "╬═╬ \n"
        "╬═╬ Hallo everyone :) \n"
        "╬═╬☻/ \n"
        "╬═╬/▌ \n"
        "╬═╬/ \\ \n",
    )


@Client.on_message(filters.command("tembak", ".") & self_or_admin_filter ,group=41)
async def dornembak(app, message: Message):
    await edit_or_reply(
        message,
        "_/﹋\\_\n" "(҂`_´)\n" "<,︻╦╤─ ҉\n" r"_/﹋\_" "\n**Do you want to be my girlfriend??!**",
    )


@Client.on_message(filters.command("bundir", ".") & self_or_admin_filter & active_filter,group=42)
async def ngebundir(app, message: Message):
    await edit_or_reply(
        message,
        "`Bye Bye All...`          \n　　　　　|"
        "\n　　　　　| \n"
        "　　　　　| \n"
        "　　　　　| \n"
        "　　　　　| \n"
        "　　　　　| \n"
        "　　　　　| \n"
        "　　　　　| \n"
        "　／￣￣＼| \n"
        "＜ ´･ 　　 |＼ \n"
        "　|　３　 | 丶＼ \n"
        "＜ 、･　　|　　＼ \n"
        "　＼＿＿／∪ _ ∪) \n"
        "　　　　　 Ｕ Ｕ\n",
    )


@Client.on_message(filters.command(["awk", "awikwok"], ".") & self_or_admin_filter & active_filter,group=43)
async def awikwok(app, message: Message):
    await edit_or_reply(
        message,
        "────██──────▀▀▀██\n"
        "──▄▀█▄▄▄─────▄▀█▄▄▄\n"
        "▄▀──█▄▄──────█─█▄▄\n"
        "─▄▄▄▀──▀▄───▄▄▄▀──▀▄\n"
        "─▀───────▀▀─▀───────▀▀\n`Awkwokwokwok..`",
    )


@Client.on_message(filters.command("y", ".") & self_or_admin_filter ,group=44)
async def ysaja(app, message: Message):
    await edit_or_reply(
        message,
        "‡‡‡‡‡‡‡‡‡‡‡‡▄▄▄▄\n"
        "‡‡‡‡‡‡‡‡‡‡‡█‡‡‡‡█\n"
        "‡‡‡‡‡‡‡‡‡‡‡█‡‡‡‡█\n"
        "‡‡‡‡‡‡‡‡‡‡█‡‡‡‡‡█\n"
        "‡‡‡‡‡‡‡‡‡█‡‡‡‡‡‡█\n"
        "██████▄▄█‡‡‡‡‡‡████████▄\n"
        "▓▓▓▓▓▓█‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡█\n"
        "▓▓▓▓▓▓█‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡█\n"
        "▓▓▓▓▓▓█‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡█\n"
        "▓▓▓▓▓▓█‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡█\n"
        "▓▓▓▓▓▓█‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡‡█\n"
        "▓▓▓▓▓▓█████‡‡‡‡‡‡‡‡‡‡‡‡██\n"
        "█████‡‡‡‡‡‡‡██████████\n",
    )


@Client.on_message(filters.command("tank", ".") & self_or_admin_filter & active_filter,group=45)
async def tank(app, message: Message):
    await edit_or_reply(
        message,
        "█۞███████]▄▄▄▄▄▄▄▄▄▄▃ \n"
        "▂▄▅█████████▅▄▃▂…\n"
        "[███████████████████]\n"
        "◥⊙▲⊙▲⊙▲⊙▲⊙▲⊙▲⊙◤\n",
    )


@Client.on_message(filters.command("babi", ".") & self_or_admin_filter ,group=46)
async def babi(app, message: Message):
    await edit_or_reply(
        message,
        "┈┈┏━╮╭━┓┈╭━━━━╮\n"
        "┈┈┃┏┗┛┓┃╭┫.......... ┃\n"
        "┈┈╰┓▋▋┏╯╯╰━━━━╯\n"
        "┈╭━┻╮╲┗━━━━╮╭╮┈\n"
        "┈┃▎▎┃╲╲╲╲╲╲┣━╯┈\n"
        "┈╰━┳┻▅╯╲╲╲╲┃┈┈┈\n"
        "┈┈┈╰━┳┓┏┳┓┏╯┈┈┈\n"
        "┈┈┈┈┈┗┻┛┗┻┛┈┈┈┈\n",
    )


@Client.on_message(filters.command(["ajg", "anjg"], ".") & self_or_admin_filter & active_filter,group=47)
async def anjg(app, message: Message):
    await edit_or_reply(
        message,
        "╥━━━━━━━━╭━━╮━━┳\n"
        "╢╭╮╭━━━━━┫┃▋▋━▅┣\n"
        "╢┃╰┫┈┈┈┈┈┃┃┈┈╰┫┣\n"
        "╢╰━┫┈┈┈┈┈╰╯╰┳━╯┣\n"
        "╢┊┊┃┏┳┳━━┓┏┳┫┊┊┣\n"
        "╨━━┗┛┗┛━━┗┛┗┛━━┻\n",
    )


@Client.on_message(filters.command("nah", ".") & self_or_admin_filter & active_filter,group=48)
async def nahlove(app, message: Message):
    typew = await edit_or_reply(
        message, "`\n(\\_/)`" "`\n(●_●)`" "`\n />💖 *This is for you`"
    )
    await asyncio.sleep(2)
    await typew.edit("`\n(\\_/)`" "`\n(●_●)`" "`\n💖<\\  *But Bo'ong`")


@Client.on_message(filters.command("santet", ".") & self_or_admin_filter & active_filter,group=49)
async def santet(app, message: Message):
    typew = await edit_or_reply(message, "`Activating Online Black Magic Commands....`")
    await asyncio.sleep(2)
    await typew.edit("`Searching for This Person's Name...`")
    await asyncio.sleep(1)
    await typew.edit("`Online Black Magic Will Be Done Soon`")
    await asyncio.sleep(1)
    await typew.edit("0%")
    number = 1
    await typew.edit(str(number) + "%   ▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   █████████████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ██████████████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████████▊")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ███████████████▉")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████████")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████████▎")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████████▍")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████████▌")
    number += 1
    await asyncio.sleep(0.03)
    await typew.edit(str(number) + "%   ████████████████▌")
    await asyncio.sleep(1)
    await typew.edit("**Target Successfully Cursed Online 🥴**")


@Client.on_message(filters.command(["love"], ".") & self_or_admin_filter & active_filter,group=50)
async def hearts(app, message: Message):
    await phase1(message)
    await asyncio.sleep(SLEEP * 3)
    await message.edit("❤️ I")
    await asyncio.sleep(0.5)
    await message.edit("❤️ I Love")
    await asyncio.sleep(0.5)
    await message.edit("❤️ I Love You")
    await asyncio.sleep(3)
    await message.edit("❤️ I Love You <3")

    
@Client.on_message(filters.command(["del"], ".") & self_or_admin_filter& active_filter,group=51)
async def delete_messages(app, message):
    if message.reply_to_message:
        message_id = message.reply_to_message.id
        await app.delete_messages(message.chat.id, message_id)
    await message.delete()

@Client.on_message(filters.command(["down"], ".") & self_or_admin_filter & active_filter,group=52)
async def instag(app, message: Message):
    link = message.text.split(None, 1)[1]
    bot = "saveasbot"
    if link:
        try:
            xnxx = await app.send_message(bot, link)
            await asyncio.sleep(5)
            await xnxx.delete()
        except YouBlockedUser:
            await app.unblock_user(bot)
            xnxx = await app.send_message(bot, link)
            await asyncio.sleep(5)
            await xnxx.delete()
    async for instag in app.search_messages(
        bot, filter=enums.MessagesFilter.VIDEO, limit=1
    ):
        await app.edit_message_text(chat_id=message.chat.id , text=f'.down `{link}`' , message_id=message.id)
        await asyncio.gather(
            app.send_video(
                message.chat.id,
                instag.video.file_id,
                reply_to_message_id=message.id,
                caption="⌯⌲ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝"
            ),
        )
        await app.delete_messages(bot, 2)
        
@Client.on_message(filters.command(["down2"], ".") & self_or_admin_filter & active_filter,group=53)
async def sosmed(c: Client, message: Message):
    link = message.text.split(None, 1)[1]
    bot = "thisvidbot"
    if link:
        try:
            xnxx = await c.send_message(bot, link)
            await asyncio.sleep(5)
            await xnxx.delete()
        except YouBlockedUser:
            await c.unblock_user(bot)
            xnxx = await c.send_message(bot, link)
            await asyncio.sleep(5)
            await xnxx.delete()
    async for sosmed in c.search_messages(
        bot, filter=enums.MessagesFilter.VIDEO, limit=1
    ):
        await asyncio.gather(
            c.send_video(
                message.chat.id,
                sosmed.video.file_id,
                reply_to_message_id=message.id,
                caption="⌯⌲ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝"
            ),
        )
        await c.delete_messages(bot, 2)

@Client.on_message(filters.command([
    "typing", "upload_photo", "record_video", "upload_video",
    "record_audio", "upload_audio", "upload_document", "find_location",
    "record_video_note", "upload_video_note", "playing", "choose_contact",
    "speaking", "import_history", "choose_sticker"
], ".") & self_or_admin_filter & active_filter, group=54)
async def toggle_action(app, message):
    if len(message.command) != 2 or message.command[1].lower() not in ["on", "off"]:
        return await message.reply("⌯⌲ 𝐘𝐨𝐮 𝐞𝐧𝐭𝐞𝐫𝐞𝐝 𝐭𝐡𝐞 𝐰𝐫𝐨𝐧𝐠 𝐜𝐨𝐦𝐦𝐚𝐧𝐝")

    action_name = message.command[0].upper()
    status = message.command[1].lower()

    filename = f"{action_name}.txt"
    with open(filename, "w") as f:
        f.write(status)

    await message.reply(f" ⌯⌲ `{action_name.lower()}` 𝐒𝐞𝐭 𝐭𝐨 `{status}`")


@Client.on_message(~filters.me & (filters.group | filters.private) & active_filter, group=55)
async def perform_actions(app, message):
    actions_map = {
        "TYPING": enums.ChatAction.TYPING,
        "UPLOAD_PHOTO": enums.ChatAction.UPLOAD_PHOTO,
        "RECORD_VIDEO": enums.ChatAction.RECORD_VIDEO,
        "UPLOAD_VIDEO": enums.ChatAction.UPLOAD_VIDEO,
        "RECORD_AUDIO": enums.ChatAction.RECORD_AUDIO,
        "UPLOAD_AUDIO": enums.ChatAction.UPLOAD_AUDIO,
        "UPLOAD_DOCUMENT": enums.ChatAction.UPLOAD_DOCUMENT,
        "FIND_LOCATION": enums.ChatAction.FIND_LOCATION,
        "RECORD_VIDEO_NOTE": enums.ChatAction.RECORD_VIDEO_NOTE,
        "UPLOAD_VIDEO_NOTE": enums.ChatAction.UPLOAD_VIDEO_NOTE,
        "PLAYING": enums.ChatAction.PLAYING,
        "CHOOSE_CONTACT": enums.ChatAction.CHOOSE_CONTACT,
        "SPEAKING": enums.ChatAction.SPEAKING,
        "IMPORT_HISTORY": enums.ChatAction.IMPORT_HISTORY,
        "CHOOSE_STICKER": enums.ChatAction.CHOOSE_STICKER,
    }

    for key, action in actions_map.items():
        file_path = f"{key}.txt"
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                status = f.read().strip().lower()
                if status == "on":
                    try:
                        await app.send_chat_action(message.chat.id, action)
                    except Exception:
                        pass





@Client.on_message(filters.linked_channel& active_filter,group=56)
def first(app, m:Message):
 chat_id , text = m.chat.id , m.text
 a = json_read("data.json")
 if a["firstcom"] == "on":
  msgr = read("firstcommentmsg.txt").split(":")
  if text != "@Sadra_self":
    if msgr[0] == "text":
       m.reply(msgr[1])
    elif msgr[0] == "sticker":
       m.reply_sticker(msgr[1])
    elif msgr[0] == "animation":
       m.reply_animation(msgr[1])
    else:
       m.reply("__ERROR:__\nMessage Not Set\n    **DevMrSadra**")



def fbky(_ , __ , m:Message):
 try:
  if m.from_user.id in mutey :
   return True
  else:
   return False 
 except:
  pass



@Client.on_message(filters.new_chat_members& active_filter,group=57)
def welcomebot(app, m:Message) :
 text = m.text 
 a = json_read("data.json")
 welcome_kos = read("welcome_add_text.txt")
 welcome_message = (f"""Hello {m.from_user.mention} !\nWelcome To **{m.chat.title}** \nDate: `{date.today().strftime("%Y/%m/%d")}`\nTime: `{datetime.now(timezone("Asia/Tehran")).strftime("%H:%M:%S")}`\n{welcome_kos if welcome_kos else ""}""")
 if a["welcome"] == "on":
   app.send_message(m.chat.id , welcome_message)

incorrect_parameters = """Incorrect Parameters, you can lock these=
    "msg"
    "stickers"
    "gifs"
    "media"
    "games"
    "inline"
    "url"
    "polls"
    "info"
    "invite"
    "pin"
"""
@Client.on_message(filters.command("hlock", ".") & self_or_admin_filter & active_filter,group=58)
def locktypes(app, message: Message):
    app.send_message(message.chat.id , """you can lock these=
    "msg"
    "stickers"
    "gifs"
    "media"
    "games"
    "inline"
    "url"
    "polls"
    "info"
    "invite"
    "pin""" , reply_to_message_id=message.id)
data = {
    "msg": "can_send_messages",
    "stickers": "can_send_other_messages",
    "gifs": "can_send_other_messages",
    "media": "can_send_media_messages",
    "games": "can_send_other_messages",
    "inline": "can_send_other_messages",
    "url": "can_add_web_page_previews",
    "polls": "can_send_polls",
    "info": "can_change_info",
    "invite": "can_invite_users",
    "pin": "can_pin_messages",
}


async def current_chat_permissions(app, chat_id):
    perms = []
    perm = (await app.get_chat(chat_id)).permissions
    if perm.can_send_messages:
        perms.append("can_send_messages")
    if perm.can_send_media_messages:
        perms.append("can_send_media_messages")
    if perm.can_send_other_messages:
        perms.append("can_send_other_messages")
    if perm.can_add_web_page_previews:
        perms.append("can_add_web_page_previews")
    if perm.can_send_polls:
        perms.append("can_send_polls")
    if perm.can_change_info:
        perms.append("can_change_info")
    if perm.can_invite_users:
        perms.append("can_invite_users")
    if perm.can_pin_messages:
        perms.append("can_pin_messages")

    return perms


async def tg_lock(
    app, message: Message, permissions: list, perm: str, lock: bool
):
    if lock:
        if perm not in permissions:
            return await message.edit_text("Already locked.")
        permissions.remove(perm)
    else:
        if perm in permissions:
            return await message.edit_text("Already Unlocked.")
        permissions.append(perm)

    permissions = {perm: True for perm in list(set(permissions))}

    try:
        await app.set_chat_permissions(
            message.chat.id, ChatPermissions(**permissions)
        )
    except ChatNotModified:
        return await message.edit_text(
            "To unlock this, you have to unlock 'messages' first."
        )

    await message.edit_text(("Locked." if lock else "Unlocked."))


@Client.on_message(filters.command(["lock", "unlock"], ".") & self_or_admin_filter & active_filter,group=59)
async def locks_func(app, message: Message):
    if len(message.command) != 2:
        return await message.edit_text(incorrect_parameters)

    chat_id = message.chat.id
    parameter = message.text.strip().split(None, 1)[1].lower()
    state = message.command[0].lower()

    if parameter not in data and parameter != "all":
        return await message.edit_text(incorrect_parameters)

    permissions = await current_chat_permissions(app, chat_id)

    if parameter in data:
        await tg_lock(
            app,
            message,
            permissions,
            data[parameter],
            bool(state == "lock"),
        )
    elif parameter == "all" and state == "lock":
        await app.set_chat_permissions(chat_id, ChatPermissions())
        await message.edit_text(f"Locked Everything in {message.chat.title}")

    elif parameter == "all" and state == "unlock":
        await app.set_chat_permissions(
            chat_id,
            ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_send_polls=True,
                can_change_info=False,
                can_invite_users=True,
                can_pin_messages=False,
            ),
        )
        await message.edit(f"Unlocked Everything in {message.chat.title}")


@Client.on_message(filters.command("locks", ".") & self_or_admin_filter & active_filter,group=60)
async def locktypes(app, message: Message):
    permissions = await current_chat_permissions(app, message.chat.id)

    if not permissions:
        return await message.edit("No Permissions.")

    perms = ""
    for i in permissions:
        perms += f" • __**{i}**__\n"

    await message.edit_text(perms)

def load_muted():
    if os.path.exists(MUTE_FILE):
        with open(MUTE_FILE, "r") as f:
            return json.load(f)
    return []


def save_muted(muted_list):
    with open(MUTE_FILE, "w") as f:
        json.dump(muted_list, f)


def add_mute(user_id):
    muted = load_muted()
    if user_id not in muted:
        muted.append(user_id)
        save_muted(muted)


def remove_mute(user_id):
    muted = load_muted()
    if user_id in muted:
        muted.remove(user_id)
        save_muted(muted)


def reset_mute():
    save_muted([])


@Client.on_message(filters.command("smute", ".") & self_or_admin_filter  & filters.reply& active_filter,group=61)
def set_mute(_, message: Message):
    user_id = message.reply_to_message.from_user.id
    add_mute(user_id)
    message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐦𝐮𝐭𝐞𝐝")
    message.delete()


@Client.on_message(filters.command("delmute", ".") & self_or_admin_filter  & filters.reply& active_filter,group=62)
def del_mute(_, message: Message):
    user_id = message.reply_to_message.from_user.id
    remove_mute(user_id)
    message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐮𝐧𝐦𝐮𝐭𝐞𝐝")
    message.delete()


@Client.on_message(filters.command("resetmute", ".") & self_or_admin_filter & active_filter,group=63)
def reset_all_mutes(_, message: Message):
    reset_mute()
    message.reply("⌯⌲ 𝐀𝐥𝐥 𝐔𝐬𝐞𝐫 𝐝𝐞𝐥𝐞𝐭𝐞𝐝 𝐦𝐮𝐭𝐞 𝐥𝐢𝐬𝐭")
    message.delete()


@Client.on_message(filters.private& active_filter,group=64)
def auto_delete_pv(client, message: Message):
    muted = load_muted()
    if message.from_user and message.from_user.id in muted:
        try:
            message.delete()
            if message.reply_to_message:
                message.reply_to_message.delete()
        except:
            pass

@Client.on_message(self_or_admin_filter  & filters.text& active_filter,group=65)
async def dinsta_handler(client, message: Message):
    if not message.text.startswith(".dinsta"):
        return

    parts = message.text.split(" ", 1)
    if len(parts) < 2:
        await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐬𝐞𝐧𝐝 𝐥𝐢𝐧𝐤 𝐢𝐧𝐬𝐭𝐚𝐠𝐫𝐚𝐦")
        return

    insta_link = parts[1]
    await message.reply("⌯⌲ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝  ...")

    try:
        await client.join_chat("Boscoomuzz")
    except Exception as e:
        print(f"خطا در عضویت در کانال: {e}")

    start_time = datetime.utcnow()
    await client.send_message("@MegaSaverBot", insta_link)

    await asyncio.sleep(2)

    for _ in range(30):  
        await asyncio.sleep(1)
        async for msg in client.get_chat_history("@MegaSaverBot", limit=5):
            if msg.date < start_time:
                continue
            if msg.from_user and msg.from_user.id == MEGA_SAVER_ID:
                if msg.video:
                    await client.send_video(message.chat.id, video=msg.video.file_id)
                    return
                elif msg.document:
                    await client.send_document(message.chat.id, document=msg.document.file_id)
                    return
                elif msg.video_note:
                    await client.send_video_note(message.chat.id, video_note=msg.video_note.file_id)
                    return

    await message.reply("خطا")

@Client.on_message(self_or_admin_filter  & filters.text& active_filter,group=66)
async def dyoutube(client, message: Message):
    if not message.text.startswith(".dyoutube"):
        return

    parts = message.text.split(" ", 1)
    if len(parts) < 2:
        await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐬𝐞𝐧𝐝 𝐥𝐢𝐬𝐭 𝐢𝐧𝐬𝐭𝐚𝐠𝐫𝐚𝐦")
        return

    link = parts[1]
    await message.reply("⌯⌲ 𝐀𝐰𝐚𝐢𝐭...")

    try:
        await client.join_chat("ProLoader")
    except:
        pass

    start_time = datetime.utcnow()
    await client.send_message(BOT_USERNAME, link)

    selected_callback_data = None
    original_msg_id = None


    for _ in range(30):
        await asyncio.sleep(2)
        async for msg in client.get_chat_history(BOT_USERNAME, limit=5):
            if msg.date < start_time:
                continue
            if msg.reply_markup and msg.from_user and msg.from_user.id == BOT_ID:
                for row in msg.reply_markup.inline_keyboard:
                    for btn in row:
                        if "🎬" in btn.text and "720" in btn.text and btn.callback_data:
                            selected_callback_data = btn.callback_data
                            original_msg_id = msg.id
                            break
                if selected_callback_data:
                    break
        if selected_callback_data:
            break

    if not selected_callback_data:
        await message.reply("خطا")
        return

    try:
        await client.request_callback_answer(
            chat_id=BOT_USERNAME,
            message_id=original_msg_id,
            callback_data=selected_callback_data
        )
    except:
        pass  

    await message.reply("...")


    for _ in range(45):  
        await asyncio.sleep(2)
        async for msg in client.get_chat_history(BOT_USERNAME, limit=5):
            if msg.date < start_time:
                continue
            if msg.from_user and msg.from_user.id == BOT_ID and msg.video:
                await client.send_video(message.chat.id, msg.video.file_id, caption="⌯⌲ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝")
                return

    await message.reply("⌯⌲ 𝐒𝐞𝐧𝐝 𝐕𝐢𝐝𝐞𝐨 𝐄𝐫𝐫𝐨𝐫")

@Client.on_message(self_or_admin_filter  & filters.text& active_filter,group=67)
async def cgpt_handler(client, message: Message):
    if not message.text.startswith(".cgpt"):
        return

    parts = message.text.split(" ", 1)
    if len(parts) < 2:
        await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")
        return

    user_text = parts[1]
    await message.reply("⌯⌲ 𝐀𝐰𝐚𝐢𝐭...")


    for ch in ["@IR_javan", "@IR_lashiya", "@javan_bots"]:
        try:
            await client.join_chat(ch)
        except Exception as e:
            print(f"خطا در عضویت در {ch}: {e}")


    await client.send_message(GPT_BOT, user_text)


    await asyncio.sleep(7)

    last_msg_id = 0


    for _ in range(90):
        await asyncio.sleep(1)
        async for msg in client.get_chat_history(GPT_BOT, limit=1):
            if (
                msg.from_user
                and msg.from_user.id == GPT_BOT_ID
                and msg.text
                and "⌯⌲ 𝐀𝐰𝐚𝐢𝐭..." not in msg.text
                and msg.id != last_msg_id
            ):
                last_msg_id = msg.id
                await client.send_message(message.chat.id, msg.text)
                return

    await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")





deepseek_bot = "deepseek_v3aigpt_bot"  
@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.seek\s+(.+)'),group=68)
async def seek_handler(client, message):
    query = message.matches[0].group(1)


    await client.send_message(deepseek_bot, query)


    response = None
    for _ in range(10):
        await asyncio.sleep(1)
        async for msg in client.get_chat_history(deepseek_bot, limit=1):
            if msg.from_user and msg.from_user.username == deepseek_bot and not msg.outgoing:
                response = msg
                break
        if response:
            break

    if response:
        await message.reply(response.text or " پاسخ دریافت شد اما بدون متن بود.")
    else:
        await message.reply(" نتونستم پاسخی از ربات بگیرم.")


used_proxies = set()

@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.proxy$'),group=69)
async def proxy_handler(client, message):
    proxy_links = []


    async for msg in client.get_chat_history(proxy_channel, limit=30):
        if msg.reply_markup and msg.reply_markup.inline_keyboard:
            for row in msg.reply_markup.inline_keyboard:
                for button in row:
                    if button.url and "t.me/proxy?" in button.url:
                        if button.url not in used_proxies:
                            proxy_links.append(button.url)

    if not proxy_links:

        used_proxies.clear()
        await message.reply("ریست شد")
        return

  
    selected_proxy = random.choice(proxy_links)
    used_proxies.add(selected_proxy)

    await message.reply(f"⌯⌲  𝐏𝐫𝐨𝐱𝐲:\n{selected_proxy}")




used_v2ray = set()

@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.v2ray$'),group=70)
async def v2ray_handler(client, message):
    v2ray_links = []


    async for msg in client.get_chat_history(v2ray_group, limit=50):
        if msg.text:

            found = re.findall(r'(vmess://[^\s]+)', msg.text)
            for link in found:
                if link not in used_v2ray:
                    v2ray_links.append(link)

    if not v2ray_links:
        used_v2ray.clear()
        await message.reply("⌯⌲ 𝐫𝐞𝐬𝐭 𝐜𝐨𝐧𝐟𝐢𝐠")
        return

    selected = random.choice(v2ray_links)
    used_v2ray.add(selected)

    await message.reply(f"⌯⌲ 𝐍𝐞𝐰 𝐜𝐨𝐧𝐟𝐢𝐠 :\n`{selected}`", quote=True)


@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.dm\s+(\d+)$'),group=71)
async def dm_handler(client, message):
    count = int(message.matches[0].group(1))
    chat = message.chat
    deleted = 0


    if chat.type == "private":
        async for msg in client.get_chat_history(chat.id, limit=100):

            if msg.from_user:  
                try:
                    await client.delete_messages(chat.id, msg.id, revoke=True)  
                    deleted += 1
                except:
                    pass
            if deleted >= count:
                break


    else:
        async for msg in client.get_chat_history(chat.id, limit=100):
            if msg.from_user and msg.from_user.is_self:
                try:
                    await client.delete_messages(chat.id, msg.id)
                    deleted += 1
                except:
                    pass
                if deleted >= count:
                    break

    confirm = await message.reply(f" {deleted} ⌯⌲ 𝐃𝐞𝐥𝐞𝐭𝐞𝐝")
    await asyncio.sleep(2)
    await client.delete_messages(chat.id, [message.id, confirm.id])  

channel_config = {"target": None}
copy_mode = {"enabled": False}

@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.setchanel\s+(-?\d+)$'),group=72)
async def set_channel(client, message):
    chat_id = int(message.matches[0].group(1))
    channel_config["target"] = chat_id
    await message.reply(f" ⌯⌲𝐒𝐞𝐭 𝐜𝐡𝐚𝐧𝐧𝐞𝐥 𝐢𝐝 : `{chat_id}` ")
    await asyncio.sleep(2)
    await client.delete_messages(message.chat.id, message.id + 1)


@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.rchanel$'),group=73)
async def reset_channel(client, message):
    channel_config["target"] = None
    await message.reply("⌯⌲ 𝐫𝐞𝐬𝐭 ")
    await asyncio.sleep(2)
    await client.delete_messages(message.chat.id, message.id + 1)

@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.copy\s+(on|off)$'),group=74)
async def toggle_copy(client, message):
    state = message.matches[0].group(1)
    copy_mode["enabled"] = (state == "on")
    await message.reply(f" Copy mode {'فعال شد' if state == 'on' else 'غیرفعال شد'}")
    await asyncio.sleep(2)
    await client.delete_messages(message.chat.id, message.id + 1)


@Client.on_message(filters.private & active_filter & filters.incoming,group=75)
async def auto_copy_media(client, message):
    if not copy_mode["enabled"]:
        return
    target = channel_config.get("target")
    if not target:
        return
    try:
        if message.media:
            user = message.from_user
            caption_info = (
                f" **نام:** {user.first_name or '-'}\n"
                f" **آیدی:** `{user.id}`\n"
                f" **یوزرنیم:** @{user.username}" if user.username else " **یوزرنیم:** ندارد"
            )
            await message.copy(target, caption=caption_info)
        else:
            await message.forward(target)
    except Exception as e:
        print(" خطا در کپی خودکار:", e)


@Client.on_message(self_or_admin_filter & active_filter & filters.reply & filters.regex(r'^\.cp(y|oy)$'),group=76)
async def manual_copy(client, message):
    replied = message.reply_to_message
    target = channel_config.get("target")
    if not target:
        await message.reply(" کانال مقصد تنظیم نشده.")
        return


    if replied.from_user:
        user = replied.from_user
        caption_info = (
            f" **نام:** {user.first_name or '-'}\n"
            f"**آیدی عددی:** `{user.id}`\n"
            f" **یوزرنیم:** @{user.username}" if user.username else " **یوزرنیم:** ندارد"
        )
    else:
        caption_info = " فرستنده ناشناس یا حذف‌شده است."

    try:
        if replied.media:
            supports_caption = any([
                replied.photo, replied.video, replied.document, replied.audio,
                replied.animation, replied.voice, replied.video_note
            ])
            if supports_caption:
                await replied.copy(target, caption=caption_info)
            else:
                await replied.forward(target)
                await client.send_message(target, caption_info)
        else:
            text = replied.text or replied.caption or " "
            await client.send_message(target, f"{text}\n\n{caption_info}")
    except Exception as e:
        await message.reply(f" خطا:\n`{e}`")
        return


    await client.delete_messages(message.chat.id, message.id)




@Client.on_message(filters.private & active_filter & filters.incoming,group=77)
async def auto_copy_media(client, message):
    if not copy_mode["enabled"]:
        return
    target = channel_config.get("target")
    if not target:
        return

    try:
        user = message.from_user
        caption_info = (
            f" نام: {user.first_name or '-'}\n"
            f" آیدی: `{user.id}`\n"
            f" یوزرنیم: @{user.username}" if user.username else " یوزرنیم: ندارد"
        )

        if message.media:

            await message.copy(target)

            await client.send_message(target, caption_info)
        else:
            await client.send_message(target, message.text or message.caption or "")
            await client.send_message(target, caption_info)

    except Exception as e:
        print(" خطا در کپی خودکار:", e)


async def get_tala_data(client):
    channel = "qheimat_abshode"
    async for message in client.get_chat_history(channel, limit=10):
        if message.text and "نرخ لحظه‌ای بازار ارز و طلا تهران" in message.text:
            cleaned_message = re.sub(r'@[\w_]+', '', message.text)
            return cleaned_message
    return None

@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.tala$'), group=78)
async def send_tala(client, message: Message):
    rates_message = await get_tala_data(client)
    await message.reply(rates_message if rates_message else "متاسفانه اطلاعاتی پیدا نشد.")



async def get_pol_data(client):
    channel = "NerkhOnlive"
    async for message in client.get_chat_history(channel, limit=10):
        if message.text and "انس طلا" in message.text:
            cleaned = re.sub(r'@[\w_]+', '', message.text)
            cleaned = re.sub(r'', '', cleaned)
            cleaned = re.sub(r'[\u200B-\u200D\uFEFF]', '', cleaned)
            cleaned = re.sub(r'([۰-۹]{1,2} [آ-ی]+\s[۰-۹]{1,2} [آ-ی]+ [۰-۹]{1,4}\sساعة?.*)', '', cleaned)
            cleaned = re.sub(r'🔺◽️🔻 تغییر نسبت به روز قبل', '', cleaned)
            return cleaned
    return None

@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.pol$'), group=79)
async def send_pol(client, message: Message):
    rates_message = await get_pol_data(client)
    await message.reply(rates_message if rates_message else "متاسفانه اطلاعاتی پیدا نشد.")



async def get_2pol_data(client):
    channel = "tgjucurrency"
    async for message in client.get_chat_history(channel, limit=5):
        if message.text and "قیمت ارزهای آزاد" in message.text:
            cleaned = re.sub(r'#\S+', '', message.text)
            cleaned = re.sub(r'https?://\S+', '', cleaned)
            cleaned = re.sub(r'[\u200B-\u200D\uFEFF]', '', cleaned)
            return cleaned
    return None

@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.2pol$'), group=80)
async def send_2pol(client, message: Message):
    rates_message = await get_2pol_data(client)
    await message.reply(rates_message if rates_message else "متاسفانه اطلاعاتی پیدا نشد.")


@Client.on_message(self_or_admin_filter & active_filter & filters.command(["info", "وضعیت"], "."), group=81)
async def show_status(client: Client, message: Message):
    status_lines = []
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}


    features = {
        "boldmode": "Bold",
        "italicmode": "Italic",
        "underline": "Underline",
        "codemode": "Code",
        "strike": "Strike",
        "spoilermode": "Spoiler",
        "quotemode": "Quote",
        "emojimode": "Emoji",
        "mention": "Mention",
        "typing": "Typing",
        "pvlock": "PvLock",
        "monshi2": "Monshi",
        "timename": "TimeName",
        "timebio": "TimeBio",
        "timefname": "TimeFName",
        "timefbio": "TimeFBio",
        "fontname": "FontName",
        "welcome": "Welcome",
        "firstcom": "FirstCommand"
    }

    status_lines.append(" وضعیت تنظیمات:\n")

    for key, name in features.items():
        state = data.get(key, "off")
        emoji = "✅ روشن" if state == "on" else "❌ خاموش"
        status_lines.append(f"{emoji} | {name}")


    status_lines.append("\n وضعیت تایم اختصاصی:")


    try:
        with open("fontn.txt", "r", encoding="utf-8") as f:
            font_name = f.read().strip()
    except:
        font_name = "نامشخص"


    try:
        with open("fontb.txt", "r", encoding="utf-8") as f:
            font_bio = f.read().strip()
    except:
        font_bio = "نامشخص"

    fname_status = "✅ روشن" if data.get("timefname", "off") == "on" else "❌ خاموش"
    fbio_status = "✅ روشن" if data.get("timefbio", "off") == "on" else "❌ خاموش"

    status_lines.append(f"{fname_status} | TimeFName")
    status_lines.append(f"{fbio_status} | TimeFBio")
    status_lines.append(f" فونت Name: `{font_name}`")
    status_lines.append(f" فونت Bio: `{font_bio}`")


    status_lines.append("\n وضعیت دیگر:")

    def load_json_list(file):
        if not os.path.exists(file):
            return []
        try:
            with open(file, "r", encoding="utf-8") as f:
                content = json.load(f)
            if isinstance(content, list):
                return content
            elif isinstance(content, dict):
                return list(content.keys())
            else:
                return []
        except:
            return []

    def show_count(file, label, unit="نفر"):
        data = load_json_list(file)
        count = len(data)
        if count > 0:
            return f"✅ روشن | {label} ({count} {unit})"
        else:
            return f"❌ خاموش | {label}"

    status_lines.append(show_count("enemies.json", "Enemies"))
    status_lines.append(show_count("enemy_state.json", "Enemy State"))


    try:
        if os.path.exists("messages.json"):
            with open("messages.json", "r", encoding="utf-8") as f:
                msgs = json.load(f)
            msg_count = len(msgs) if isinstance(msgs, dict) else 0
            if msg_count > 0:
                status_lines.append(f"✅ روشن | Messages ({msg_count} پیام)")
            else:
                status_lines.append("❌ خاموش | Messages")
        else:
            status_lines.append("❌ خاموش | Messages")
    except:
        status_lines.append(" خطا | Messages")

    status_lines.append(show_count("crashes.json", "Crashes"))
    status_lines.append(show_count("crash_state.json", "Crash State"))
    status_lines.append(show_count("admins.json", "Admins"))


    signature = (
        " I'd bot : @Self_qr_bot\n"
    )

    final_text = " وضعیت کلی ربات:\n\n" + "\n".join(status_lines) + signature
    await message.reply(final_text)



def load_panel():
    if os.path.exists(PANEL_FILE):
        with open(PANEL_FILE, "r") as f:
            return json.load(f)
    return {}

def save_panel(data):
    with open(PANEL_FILE, "w") as f:
        json.dump(data, f)


@Client.on_message(filters.command("setpanel", ".") & self_or_admin_filter & active_filter,group=82)
async def set_panel(app, message):
    args = message.text.split()
    if len(args) < 2:
        return await message.reply("خطا")
    bot_id = args[1].strip()
    save_panel({"bot_id": bot_id})
    await message.reply(f"⌯⌲ 𝐁𝐨𝐭 𝐬𝐚𝐯𝐞𝐝 `{bot_id}`")


@Client.on_message(filters.command("clearpanel", ".") & self_or_admin_filter & active_filter,group=83)
async def clear_panel(app, message):
    if os.path.exists(PANEL_FILE):
        os.remove(PANEL_FILE)
        await message.reply(" ⌯⌲ 𝐃𝐞𝐥𝐞𝐭𝐞𝐝 𝐛𝐨𝐭")
    else:
        await message.reply(" ⌯⌲ 𝐁𝐨𝐭 𝐧𝐨𝐭 𝐬𝐚𝐯𝐞𝐝")


@Client.on_message(filters.command("clac", ".") & self_or_admin_filter& active_filter, group=84)
async def clac_command(client, message):
    print(" دستور دریافت شد")
    if len(message.command) < 2:
        await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
        return

    expr = message.text.split(maxsplit=1)[1].strip()


    match = re.match(r'^(\d+(?:\.\d+)?)([\+\-\*/xX×÷])(\d+(?:\.\d+)?)$', expr)
    if not match:
        await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
        return

    num1, operator, num2 = match.groups()
    num1 = float(num1)
    num2 = float(num2)

    try:
        if operator in ['+', '＋']:
            result = num1 + num2
        elif operator in ['-', '−']:
            result = num1 - num2
        elif operator in ['×', 'x', 'X', '*']:
            result = num1 * num2
        elif operator in ['÷', '/']:
            if num2 == 0:
                await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
                return
            result = num1 / num2
        else:
            await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
            return

        await message.reply(
            f" ⌯⌲ 𝐂𝐚𝐥𝐜𝐮𝐥𝐚𝐭𝐢𝐨𝐧 𝐫𝐞𝐬𝐮𝐥𝐭:\n\n{num1} {operator} {num2} = {result}"
        )

    except Exception as e:
        await message.reply(f" خطا:\n{str(e)}")


@Client.on_message(filters.command("setfontn", ".") & self_or_admin_filter& active_filter,group=85)
def set_font_name(client, message):
    font = get_arg(message).strip().replace(" ", "").replace("\n", "")
    if len(font) != 10:
        return message.reply("⌯⌲ 𝐓𝐡𝐞 𝐡𝐨𝐮𝐫 𝐟𝐨𝐧𝐭 𝐦𝐮𝐬𝐭 𝐛𝐞 𝐟𝐫𝐨𝐦 𝟎 𝐭𝐨 𝟗")
    write("fontn.txt", font)
    message.reply("⌯⌲ 𝐅𝐨𝐧𝐭 𝐬𝐚𝐯𝐞𝐝 𝐧𝐚𝐦𝐞")

@Client.on_message(filters.command("setfontb", ".") & self_or_admin_filter& active_filter,group=86)
def set_font_bio(client, message):
    font = get_arg(message).strip().replace(" ", "").replace("\n", "")
    if len(font) != 10:
        return message.reply("⌯⌲ 𝐓𝐡𝐞 𝐡𝐨𝐮𝐫 𝐟𝐨𝐧𝐭 𝐦𝐮𝐬𝐭 𝐛𝐞 𝐟𝐫𝐨𝐦 𝟎 𝐭𝐨 𝟗.")
    write("fontb.txt", font)
    message.reply("⌯⌲ 𝐅𝐨𝐧𝐭 𝐬𝐚𝐯𝐞𝐝 𝐛𝐢𝐨")

@Client.on_message(filters.regex(r"^\.timefname (on|off)$") & self_or_admin_filter& active_filter,group=87)
def toggle_timefname(client, message):
    state = message.text.split()[1]
    data = json_read("data.json")
    data["timefname"] = state
    write("data.json", json.dumps(data))
    message.reply(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐅𝐨𝐧𝐭 𝐧𝐚𝐦𝐞 𝐬𝐞𝐭: `{state}`")

@Client.on_message(filters.regex(r"^\.timefbio (on|off)$") & self_or_admin_filter& active_filter,group=88)
def toggle_timefbio(client, message):
    state = message.text.split()[1]
    data = json_read("data.json")
    data["timefbio"] = state
    write("data.json", json.dumps(data))
    message.reply(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐅𝐨𝐧𝐭 𝐛𝐢𝐨 𝐬𝐞𝐭 : `{state}`")


self_or_admin_filter = filters.me  

SETTINGS_FILES = [
    "enemies.json",
    "textemoji.json",
    "typing_state.json",
    "join_lock.json",
    "rprofile_config.json",
    "enemy_state.json",
    "messages.json",
    "crashes.json",
    "crash_state.json",
    "moon_users.json",
    "moon_texts.json",
    "data.pickle",
    "emo.txt",
    "admins.json",
    "fontn.txt",
    "fontb.txt",
    "state_time.json",
    "data.json",
    "panelbot.json",
    "muted_users.json",
    "sad_data.json",
    "crash_state.json",
    "crashes.json",
    "enemy_state.json",
    "messages.json",
    "enemies.json",
    "admins.json",
    "muted_users.json",
    "sad_data.json",
    "userbio.txt",
    "user.txt",
    "welcome_add_text.txt",
    "unicode_font_config.json",
    "quote_mode.json",
    "monshi_user_counts.json",
    "monshi_config.json",
    "coding_style.json",
    "enemy_s.json",
    "messages.json",
    "enemy.json",
    "rname_state.json",
    "rname.json"
    
    
]


def create_backup_zip() -> bytes:
    mem_zip = io.BytesIO()
    with zipfile.ZipFile(mem_zip, mode="w", compression=zipfile.ZIP_DEFLATED) as zipf:
        for filename in SETTINGS_FILES:
            if os.path.isfile(filename):
                with open(filename, "rb") as f:
                    zipf.writestr(os.path.basename(filename), f.read())
    mem_zip.seek(0)
    return mem_zip.read()


def extract_backup_zip(file_bytes: bytes):
    mem_zip = io.BytesIO(file_bytes)
    with zipfile.ZipFile(mem_zip, mode="r") as zipf:
        zipf.extractall()


@Client.on_message(filters.command("backup", ".") & self_or_admin_filter& active_filter,group=89)
async def backup_settings(client: Client, message: Message):
    try:
        zip_bytes = create_backup_zip()
        zip_stream = io.BytesIO(zip_bytes)
        zip_stream.name = "backup_settings.zip"
        await message.reply_document(
            document=zip_stream,
            caption="⌯⌲ 𝐁𝐚𝐜𝐤𝐮𝐩 𝐜𝐫𝐞𝐚𝐭𝐞𝐝",
        )
    except Exception as e:
        await message.reply(f" خطا در گرفتن بکاپ:\n`{e}`")


@Client.on_message(filters.command("backups", ".") & self_or_admin_filter& active_filter,group=90)
async def restore_backup(client: Client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.document:
        return await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐫𝐞𝐩𝐥𝐲 𝐟𝐢𝐥𝐞")

    file_path = await message.reply_to_message.download()
    try:
        with open(file_path, "rb") as f:
            extract_backup_zip(f.read())


        bio_on = name_on = font_used = None

        if os.path.exists("state_time.json"):
            try:
                with open("state_time.json", "r", encoding="utf-8") as f:
                    state = json.load(f)
                    bio_on = state.get("bio", False)
                    name_on = state.get("name", False)
            except Exception:
                pass

        if os.path.exists("fontn.txt"):
            try:
                with open("fontn.txt", "r", encoding="utf-8") as f:
                    font_used = f.read().strip()
            except Exception:
                pass

        msg = "⌯⌲𝐁𝐚𝐜𝐤𝐮𝐩 𝐬𝐚𝐯𝐞𝐝 𝐬𝐮𝐜𝐜𝐞𝐬𝐬𝐟𝐮𝐥𝐥𝐲 \n"

        if bio_on:
            msg += "🟢 تایم در bio فعال شد\n"
        if name_on:
            msg += "🟢 تایم در name فعال شد\n"
        if font_used:
            msg += f" فونت فعال: `{font_used}`\n"

        await message.reply(msg)

    except Exception as e:
        await message.reply(f" خطا در بازگردانی:\n`{e}`")
    finally:
        os.remove(file_path)




@Client.on_message(filters.command("restbackup", ".") & self_or_admin_filter& active_filter, group=91)
async def reset_backup(client: Client, message: Message):
    reset_log = []


    default_data = {
        "enemies.json": [],
        "textemoji.json":[],
        "typing_state.json":[],
        "join_lock.json":[],
        "rprofile_config.json":[],
        "rname.json":[],
        "rname_state.json":{},
        "user.txt": "",
        "userbio.txt": "",
        "enemy_state.json": {},
        "messages.json": {},
        "crashes.json": [],
        "crash_state.json": {},
        "moon_users.json": [],
        "moon_texts.json": {},
        "data.pickle": b"",
        "emo.txt": "",
        "admins.json": [],
        "fontn.txt": "",
        "fontb.txt": "",
        "state_time.json": {"bio": False, "name": False},
        "data.json": {},  
        "panelbot.json": {},
        "muted_users.json": [],
        "sad_data.json": {},


        "monshi_config.json": {"enabled": False, "message": ""},
        "monshi_user_counts.json": {},
        "unicode_font_config.json": {
            "serif": False,
            "fraktur": False,
            "circle": False,
            "square": False
        },
        "quote_mode.json": {"quote": False},
        "coding_style.json": {
            "coding1": False,
            "coding2": False,
            "coding3": False
        }
    }


    full_off_datajson = {}
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            old_data = json.load(f)
            for k in old_data.keys():
                full_off_datajson[k] = "off"
        default_data["data.json"] = full_off_datajson
    except:
        default_data["data.json"] = {}


    for filename, default_value in default_data.items():
        try:
            if not os.path.exists(filename):
                continue

            if filename.endswith(".pickle"):
                with open(filename, "wb") as f:
                    f.write(default_value)
            elif filename.endswith(".json"):
                with open(filename, "w", encoding="utf-8") as f:
                    json.dump(default_value, f, ensure_ascii=False, indent=2)
            else:
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(default_value)

            reset_log.append(f" ⌯⌲𝐁𝐚𝐜𝐤𝐮𝐩 𝐫𝐞𝐬𝐭 : `{filename}`")
        except Exception as e:
            reset_log.append(f" خطا در ریست `{filename}` → {e}")


    if reset_log:
        await message.reply(" ⌯⌲ 𝐁𝐚𝐜𝐤𝐮𝐩 𝐫𝐞𝐬𝐭:\n\n" + "\n".join(reset_log))
    else:
        await message.reply("⌯⌲ 𝐁𝐚𝐜𝐤𝐮𝐩 𝐍𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")




@Client.on_message(self_or_admin_filter & active_filter & filters.command("2insta", "."), group=92)
async def insta_downloader(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐬𝐞𝐧𝐝 𝐥𝐢𝐧𝐤 𝐢𝐧𝐬𝐭𝐚𝐠𝐫𝐚𝐦:\n`.2insta https://www.instagram.com/...`")

    link = message.text.split(maxsplit=1)[1].strip()
    req_msg = await message.reply("⌯⌲ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝  ...")

    try:
        bot_username = "SaveAsBot"
        await client.send_message(bot_username, link)


        await asyncio.sleep(6)


        async for msg in client.get_chat_history(bot_username, limit=5):
            if msg.video or msg.document or msg.photo:
                await msg.copy(chat_id=message.chat.id, caption=" ⌯⌲𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝")
                break
        else:
            await message.reply("⌯⌲ 𝐕𝐢𝐝𝐞𝐨 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")
    except Exception as e:
        await message.reply(f" خطا:\n`{e}`")
    finally:
        await req_msg.delete()
        await message.delete()




LOVE_LINES = [
    "دوست داشتن تو مثل نفس کشیدنه… بی‌صدا اما همیشه",
    "قلبم فقط برای تو میزنه",
    "من و تو یعنی آرامش",
    "تو قشنگ‌ترین اتفاق زندگی منی",
    "عشق یعنی با یاد تو شروع شه، با لبخندت تموم",
    "نگات دنیامو عوض کرد",
    "بدون تو نه زندگی قشنگه، نه دنیا",
    "تویی دلیل خنده‌هام، سکوت‌هام، دیوونه‌گی‌هام",
    "تو رو داشتن یعنی همه چیز داشتن",
    "اگه دوباره متولد شم، بازم عاشق تو میشم",
    "دلم هوای تو رو داره، همیشه",
    "هر لحظه با یاد تو، قشنگ‌تر میشه",
    "با تو بودن یه حس عجیبه، مثل آرامش قبل خواب",
    "لبخند تو یعنی دنیای من روشنه",
    "تو شدی معنی عشق توی دنیای من",
    "تو رو داشتن یه نعمته که قدرشو می‌دونم",
    "صدات آرومم می‌کنه، چشمات دیوونه‌م می‌کنه",
]


SOFT_EMOJIS = ["❤️", "🌹", "💖", "🩷"]

def load_json(file, default):
    if not os.path.exists(file):
        with open(file, "w") as f:
            json.dump(default, f)
        return default
    with open(file, "r") as f:
        return json.load(f)

def save_json(file, data):
    with open(file, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

crashes = load_json(CRASH_FILE, [])
crash_state = load_json(CRASH_STATE_FILE, {})



@Client.on_message(self_or_admin_filter & filters.reply & filters.text& active_filter,group=93)
def handle_crash_commands(client: Client, message: Message):
    user_id = message.reply_to_message.from_user.id
    text = message.text.strip()

    if text == ".setcrash":
        if user_id not in crashes:
            crashes.append(user_id)
            save_json(CRASH_FILE, crashes)
            message.reply("⌯⌲ 𝐂𝐫𝐚𝐬𝐡 𝐦𝐨𝐝 𝐨𝐧")
        else:
            message.reply("⌯⌲ 𝐂𝐫𝐚𝐬𝐡 𝐦𝐨𝐝 𝐨𝐧𝐥𝐢𝐧𝐞")
    elif text == ".delcrash":
        if user_id in crashes:
            crashes.remove(user_id)
            save_json(CRASH_FILE, crashes)
            crash_state.pop(str(user_id), None)
            save_json(CRASH_STATE_FILE, crash_state)
            message.reply("⌯⌲ 𝐂𝐫𝐚𝐬𝐡 𝐦𝐨𝐝 𝐨𝐟𝐟")
        else:
            message.reply("⌯⌲ 𝐂𝐫𝐚𝐬𝐡 𝐦𝐨𝐝 𝐨𝐟𝐟𝐥𝐢𝐧𝐞")

@Client.on_message(filters.incoming & (filters.private | filters.group)& active_filter,group=94)
def auto_love_reply(client: Client, message: Message):
    user = message.from_user
    if not user:
        return

    user_id = user.id
    if user_id in crashes:
        uid = str(user_id)
        index = crash_state.get(uid, 0) % len(LOVE_LINES)
        line = LOVE_LINES[index]
        emoji = random.choice(SOFT_EMOJIS)
        reply_text = f"{line} {emoji}"

        client.send_message(
            chat_id=message.chat.id,
            text=reply_text,
            reply_to_message_id=message.id
        )

        crash_state[uid] = index + 1
        save_json(CRASH_STATE_FILE, crash_state)




if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        sad_data = json.load(f)
else:
    sad_data = {"users": {}, "message": "متن خالی است"}

def save_data():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(sad_data, f, ensure_ascii=False, indent=2)
        print(" Data saved.")
    except Exception as e:
        print(f"Error saving data: {e}")


@Client.on_message(self_or_admin_filter & filters.reply & filters.text& active_filter, group=95)
async def sad_user_command_handler(client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        print("kir")
        return

    command = message.text.strip()
    user_id = message.reply_to_message.from_user.id
    uid_str = str(user_id)

    if command == ".setsad":
        sad_data["users"][uid_str] = True
        save_data()
        await message.reply(f"⌯⌲ 𝐔𝐬𝐞𝐫 𝐚𝐝𝐝 `{user_id}`")

    elif command == ".delsad":
        if uid_str in sad_data["users"]:
            del sad_data["users"][uid_str]
            save_data()
            await message.reply(f"⌯⌲ 𝐔𝐬𝐞𝐫 𝐃𝐞𝐥𝐞𝐭𝐞𝐝 `{user_id}` ")
        else:
            await message.reply(" ⌯⌲ 𝐔𝐬𝐞𝐫 𝐍𝐨𝐭 𝐥𝐢𝐬𝐭")


@Client.on_message(self_or_admin_filter & filters.text & ~filters.reply& active_filter, group=96)
async def set_message_handler(client, message: Message):
    if message.text.startswith(".setmsad"):
        parts = message.text.split(" ", 1)
        if len(parts) < 2:
            await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐮𝐬𝐞𝐫 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")
        else:
            sad_data["message"] = parts[1]
            save_data()
            await message.reply("⌯⌲ 𝐓𝐞𝐱𝐭 𝐬𝐞𝐯𝐞𝐝")

    elif message.text.strip() == ".clearsad":
        sad_data["message"] = "⌯⌲ 𝐓𝐞𝐱𝐭 𝐞𝐦𝐩𝐭𝐲"
        sad_data["users"] = {}
        save_data()
        await message.reply("⌯⌲ 𝐋𝐢𝐬𝐭 𝐜𝐥𝐞𝐚𝐫𝐞𝐝")


@Client.on_message(filters.private & ~self_or_admin_filter & filters.text& active_filter, group=97)
async def auto_reply_handler(client, message: Message):
    user_id = str(message.from_user.id)
    if user_id in sad_data["users"]:
        try:
            await client.send_message(
                chat_id=message.chat.id,
                text=sad_data["message"],
                reply_to_message_id=message.id
            )
        except Exception as e:
            print(f"[.] خطا در ارسال پیام: {e}")         
            

def load_json(file, default):
    if not os.path.exists(file):
        print(f"[INIT] Creating {file}")
        save_json(file, default)
        return default

    try:
        with open(file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[ERROR] Couldn't load {file}: {e}")
        return default


def save_json(file, data):
    try:
        with open(file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"[SAVE] Data saved to {file}")
    except Exception as e:
        print(f"[ERROR] Couldn't save to {file}: {e}")


enemies = load_json(ENEMIES_FILE, [])
messages = load_json(MESSAGES_FILE, [])
enemy_state = load_json(ENEMY_STATE_FILE, {})


@Client.on_message(self_or_admin_filter & filters.text & filters.reply& active_filter, group=98)
def handle_enemy_commands(client, message: Message):
    global enemies, enemy_state
    text = message.text.strip()
    user_id = message.reply_to_message.from_user.id

    if text == ".enemy":
        if user_id not in enemies:
            enemies.append(user_id)
            save_json(ENEMIES_FILE, enemies)
            enemies = load_json(ENEMIES_FILE, [])  
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐬𝐞𝐭 𝐞𝐧𝐞𝐦𝐲")
        else:
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐞𝐧𝐞𝐦𝐲")

    elif text == ".delnemy":
        if user_id in enemies:
            enemies.remove(user_id)
            save_json(ENEMIES_FILE, enemies)
            if str(user_id) in enemy_state:
                del enemy_state[str(user_id)]
                save_json(ENEMY_STATE_FILE, enemy_state)
            message.reply(" ⌯⌲ 𝐔𝐬𝐞𝐫 𝐝𝐞𝐥𝐞𝐭𝐞𝐝 𝐞𝐧𝐞𝐦𝐲")
        else:
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐧𝐨𝐭 𝐞𝐧𝐞𝐦𝐲")


@Client.on_message(self_or_admin_filter & filters.text & ~filters.reply& active_filter, group=99)
def handle_text_commands(client, message: Message):
    global messages, enemy_state
    text = message.text.strip()

    if text.startswith(".enemym"):
        msg = text[len(".enemym"):].strip()
        if msg:
            messages.append(msg)
            save_json(MESSAGES_FILE, messages)
            messages = load_json(MESSAGES_FILE, [])
            message.reply("⌯⌲ 𝐓𝐞𝐱𝐭 𝐬𝐞𝐯𝐞𝐝")
        else:
            message.reply("⌯⌲ 𝐓𝐞𝐱𝐭 𝐞𝐦𝐩𝐭𝐲")

    elif text == ".enemylist":
        if messages:
            msg_list = "\n".join([f"{i+1}. {m}" for i, m in enumerate(messages)])
            message.reply(f"⌯⌲ 𝐋𝐢𝐬𝐭 𝐭𝐞𝐱𝐭 :\n\n{msg_list}")
        else:
            message.reply("⌯⌲ 𝐓𝐞𝐱𝐭 𝐞𝐦𝐩𝐭𝐲")

    elif text == ".clearenemy":
        messages.clear()
        enemy_state.clear()
        save_json(MESSAGES_FILE, messages)
        save_json(ENEMY_STATE_FILE, enemy_state)
        message.reply("⌯⌲ 𝐑𝐞𝐬𝐭 𝐥𝐢𝐬𝐭")


@Client.on_message(self_or_admin_filter & filters.text & filters.reply & active_filter, group=100)
def load_text_file(client, message: Message):
    global messages

    if message.text.strip() != ".loadtxt":
        return  

    replied_msg = message.reply_to_message
    if not replied_msg or not replied_msg.document:
        message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
        return

    doc = replied_msg.document
    if not doc.file_name.endswith(".txt"):
        message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
        return

    file_path = client.download_media(doc)
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]

        if not lines:
            message.reply("⌯⌲ 𝐞𝐦𝐩𝐭𝐲")
            return

        messages.extend(lines)
        save_json(MESSAGES_FILE, messages)
        messages = load_json(MESSAGES_FILE, [])
        message.reply(f"⌯⌲ 𝐅𝐢𝐥𝐞 𝐭𝐞𝐱𝐭 𝐬𝐞𝐯𝐞𝐝 {len(lines)} ")
    except Exception as e:
        message.reply(f"خطا")


@Client.on_message(filters.incoming & (filters.group | filters.private)& active_filter, group=101)
def auto_reply(client, message: Message):
    global enemies, messages, enemy_state
    user = message.from_user
    if not user:
        return

    user_id = user.id

    if user_id in enemies and messages:
        uid_str = str(user_id)
        index = enemy_state.get(uid_str, 0) % len(messages)
        reply_text = messages[index]

        client.send_message(
            chat_id=message.chat.id,
            text=reply_text,
            reply_to_message_id=message.id
        )

        enemy_state[uid_str] = index + 1
        save_json(ENEMY_STATE_FILE, enemy_state)
        print(" sad plugin loaded")


base = {
    'btc': ["بیت کوین", 1],
    'eth': ["اتریوم", 1],
    'bnb': ["بایننس کوین", 1],
    'sol': ["سولانا", 1],
    'ada': ["کاردانو", 1],
    'matic': ["پالیگان", 1],
    'ltc': ["لیات کوین", 1],
    'bch': ["بیت کوین کش", 1],
    'xrp': ["ریپل", 1],
    'trx': ["ترون", 1],
    'doge': ["دوج کوین", 1],
    'shib': ["شیبا", 1000],
    '1000pepe': ["پپه", 1000],
    '1000bonk': ["بونک", 1000],
    '1000floki': ["فلوکی اینو", 1000],
    'not': ["نات کوین", 1],
    'ton': ["تون کوین", 1],
    'cake': ["پنکیک سواپ", 1],
    'hmstr': ["همستر", 1],
    'dogs': ["داگز", 1],
    'major': ["میجر", 1],
    'usdt': ["تتر", 1],
}

base_fa_to_symbol = {v[0]: k for k, v in base.items()}

def get_prices():
    base2 = {}
    try:
        req = requests.get("https://apiv2.nobitex.ir/market/stats", timeout=10).json()
        stats = req.get("stats", {})
        usdt_price = float(stats["usdt-rls"]["latest"]) / 10
        glob = {}
        for k, v in stats.items():
            if "-usdt" in k:
                symbol = k.replace("-usdt", "")
                price = v.get("mark") or v.get("latest")
                change = v.get("dayChange", 0)  
                if price is not None:
                    glob[symbol] = {
                        "price": float(price),
                        "dayChange": float(change)
                    }
        base2["usdt"] = {
            "price": 1,
            "toman": int(usdt_price),
            "dayChange": 0
        }
        for i in base.keys():
            base_symbol = i.replace("1000", "")
            if base_symbol not in glob:
                continue

            dollar_price = float(glob[base_symbol]["price"]) / base[i][1]
            toman_price = usdt_price * dollar_price
            change_percent = glob[base_symbol]["dayChange"]

            base2[i] = {
                "price": dollar_price,
                "toman": toman_price,
                "dayChange": change_percent
            }

        return base2

    except Exception as e:
        print(f"خطا ")
        return None

@Client.on_message(filters.command(["arz"], ".") & self_or_admin_filter & active_filter, group=102)
async def arz_handler(app, message):
    try:
        parts = message.text.split(maxsplit=2)

        if len(parts) < 2:
            return await message.edit("⌯⌲ 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 .𝐚𝐫𝐳 𝐧𝐮𝐦𝐛𝐞𝐫 𝐧𝐚𝐦𝐞 𝐚𝐫𝐳")

        if len(parts) == 2:
            amount = 1
            name_fa = parts[1]

        else:
            try:
                amount = float(parts[1])
                name_fa = " ".join(parts[2:])   
            except ValueError:
                amount = 1
                name_fa = " ".join(parts[1:])

        symbol = base_fa_to_symbol.get(name_fa)
        if not symbol:
            return await message.edit("⌯⌲ 𝐄𝐑𝐑𝐎𝐑")

        prices = get_prices()
        if not prices or symbol not in prices:
            return await message.edit("⌯⌲ 𝐄𝐑𝐑𝐎𝐑")

        price_info = prices[symbol]
        dollar_price = price_info["price"]
        toman_price = price_info["toman"]
        change_percent = price_info["dayChange"]

        total_usd = dollar_price * amount
        total_toman = toman_price * amount
        change_color = "🟢" if change_percent >= 0 else "🔴"

        tehran_time = datetime.now(pytz.timezone("Asia/Tehran")).strftime("%Y-%m-%d : %H:%M")

        text = (
    f"💰 محاسبه قیمت <b>{amount}</b> عدد {name_fa}\n\n"
    f"💵 قیمت یک عدد: <b>`{dollar_price:,.8f}`</b>\n"
    f"💳 قیمت یک عدد (تومان): <b>`{int(toman_price):,}`</b>\n\n"
    f"💵 مجموع دلاری: <b>`{total_usd:,.8f}`</b>\n"
    f"💳 مجموع تومانی: <b>`{int(total_toman):,}`</b>\n\n"
    f"تغییرات روزانه: {change_color} <b>`{change_percent:+.2f}%`</b>\n\n"
    f"⏰ ساعت: <b>`{tehran_time}`</b>"
)

        await message.edit(text)

    except Exception as e:
        await message.edit("خطا")
        
        

@Client.on_message(filters.command("listarz", ".") & self_or_admin_filter& active_filter,group=103)
async def show_currency_list(client: Client, message: Message):
    base = {
        'btc': ["بیت کوین", 1],
        'eth': ["اتریوم", 1],
        'bnb': ["بایننس کوین", 1],
        'sol': ["سولانا", 1],
        'ada': ["کاردانو", 1],
        'matic': ["پالیگان", 1],
        'ltc': ["لیات کوین", 1],
        'bch': ["بیت کوین کش", 1],
        'xrp': ["ریپل", 1],
        'trx': ["ترون", 1],
        'doge': ["دوج کوین", 1],
        'shib': ["شیبا", 1000],
        '1000pepe': ["پپه", 1000],
        '1000bonk': ["بونک", 1000],
        '1000floki': ["فلوکی اینو", 1000],
        'not': ["نات کوین", 1],
        'ton': ["تون کوین", 1],
        'cake': ["پنکیک سواپ", 1],
        'hmstr': ["همستر", 1],
        'dogs': ["داگز", 1],
        'major': ["میجر", 1],
    }

    names = [f"{info[0]}" for info in base.values()]
    text = (
        " لیست ارزهای قابل استفاده:\n\n" +
        "\n".join(names) +
        "\n\n آموزش استفاده:\n"
        " `.arz [عدد] [اسم ارز به فارسی]`\n"
        "برای گرفتن چارت ارز ها :\n.chart [اسم ارز]"
        "مثال: `.arz 300 شیبا`"
    )

    await message.reply(text)    
   

@Client.on_message(filters.command("chart", ".") & self_or_admin_filter& active_filter,group=104)  
async def chart_handler(client: Client, message: Message):
    try:
        if len(message.command) < 2:
            return await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐮𝐬𝐞𝐫 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")

        query = " ".join(message.command[1:])
        wait_msg = await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐚𝐰𝐚𝐢𝐭 ...")


        last_id = None
        async for msg in client.get_chat_history(CRYPTO_BOT, limit=1):
            last_id = msg.id


        await client.send_message(CRYPTO_BOT, query)


        for _ in range(15):
            async for msg in client.get_chat_history(CRYPTO_BOT, limit=1):
                if msg.id != last_id and msg.photo:
                    await msg.copy(message.chat.id, reply_to_message_id=message.id)
                    await wait_msg.delete()
                    return
            await asyncio.sleep(2)

        await wait_msg.edit(".")
    except Exception as e:
        await message.reply(f" خطا: {e}")




def load_config():
    if not os.path.exists(SETTINGS_FILE):
        save_config({k: False for k in ["serif", "fraktur", "circle", "square"]})
    with open(SETTINGS_FILE, "r") as f:
        return json.load(f)

def save_config(data):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def to_serif(text):
    normal = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    serif  = "𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙" \
             "𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳"
    return text.translate(str.maketrans(normal, serif))

def to_fraktur(text):
    normal = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    fancy =  "𝒜ℬ𝒞𝒟ℰℱ𝒢ℋℐ𝒥𝒦ℒℳ𝒩𝒪𝒫𝒬ℛ𝒮𝒯𝒰𝒱𝒲𝒳𝒴𝒵" \
             "𝒶𝒷𝒸𝒹ℯ𝒻ℊ𝒽𝒾𝒿𝓀𝓁𝓂𝓃ℴ𝓅𝓆𝓇𝓈𝓉𝓊𝓋𝓌𝓍𝓎𝓏"
    return text.translate(str.maketrans(normal, fancy))

def to_circle(text):
    normal = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    circle = "ⒶⒷⒸⒹⒺⒻⒼⒽⒾⒿⓀⓁⓂⓝⓄⓅⓆⓇⓈⓉⓊⓋⓌⓍⓎⓏ" \
             "ⓐⓑⓒⓓⓔⓕⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩ"
    return text.translate(str.maketrans(normal, circle))

def to_square(text):
    square_map = {
        "A": "🅰", "B": "🅱", "C": "🅲", "D": "🅳", "E": "🅴", "F": "🅵", "G": "🅶",
        "H": "🅷", "I": "🅸", "J": "🅹", "K": "🅺", "L": "🅻", "M": "🅼", "N": "🅽",
        "O": "🅾", "P": "🅿", "Q": "🆀", "R": "🆁", "S": "🆂", "T": "🆃", "U": "🆄",
        "V": "🆅", "W": "🆆", "X": "🆇", "Y": "🆈", "Z": "🆉",
        "0": "🄌", "1": "➊", "2": "➋", "3": "➌", "4": "➍",
        "5": "➎", "6": "➏", "7": "➐", "8": "➑", "9": "➒"
    }
    return "".join(square_map.get(c.upper(), c) for c in text)


@Client.on_message(filters.command("code", ".") & self_or_admin_filter& active_filter,group=105)
async def toggle_unicode_font(client: Client, message: Message):
    args = message.text.split()
    valid = ["serif", "fraktur", "circle", "square"]

    if len(args) != 3 or args[1] not in valid or args[2] not in ["on", "off"]:
        return await message.reply(
            ".code [serif یا fraktur یا circle یا square (on or off)")

    cfg = load_config()
    for k in valid:
        cfg[k] = False  
    cfg[args[1]] = args[2] == "on"
    save_config(cfg)

    await message.reply(f"{args[1]} {'فعال شد ' if cfg[args[1]] else 'غیرفعال شد '}")


@Client.on_message(filters.me & filters.text& active_filter,group=106)
async def convert_outgoing_unicode(client: Client, message: Message):
    cfg = load_config()
    text = message.text
    if not all(c.isascii() for c in text):
        return

    if cfg.get("serif"):
        new = to_serif(text)
    elif cfg.get("fraktur"):
        new = to_fraktur(text)
    elif cfg.get("circle"):
        new = to_circle(text)
    elif cfg.get("square"):
        new = to_square(text)
    else:
        return

    if new != text:
        try:
            await message.edit(new)
        except:
            pass


def load_config():
    if not os.path.exists(SETTINGS_FILE):
        save_config({"quot": False})
    with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_config(data):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


@Client.on_message(filters.command("quot", ".") & self_or_admin_filter& active_filter,group=107)
async def toggle_quote_mode(client: Client, message: Message):
    args = message.text.split()
    if len(args) != 2 or args[1] not in ["on", "off"]:
        return await message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐜𝐨𝐦𝐦𝐚𝐧𝐝 𝐨𝐟𝐟 𝐨𝐫 𝐨𝐧")

    config = load_config()
    config["quot"] = args[1] == "on"
    save_config(config)

    await message.reply(" حالت نقل‌قول فعال شد" if config["quot"] else " غیرفعال شد")


@Client.on_message(filters.me & filters.text& active_filter,group=108)
async def apply_quote_block(client: Client, message: Message):
    config = load_config()
    if not config.get("quot", False):
        return

    text = message.text.strip()
    

    if text.startswith("```") and text.endswith("```"):
        return


    quoted_text = f"```text\n{text}\n```"

    try:
        await message.edit(quoted_text)
    except Exception as e:
        await message.reply(f" خطا در تبدیل نقل‌قول: {e}")                           
               

def make_trans(up_src, up_dst, low_src, low_dst):
    return str.maketrans(up_src + low_src, up_dst + low_dst)


STYLES = [
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙",
               "abcdefghijklmnopqrstuvwxyz", "𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "𝐴𝐵𝐶𝐷𝐸𝐹𝐺𝐻𝐼𝐽𝐾𝐿𝑀𝑁𝑂𝑃𝑄𝑅𝑆𝑇𝑈𝑉𝑊𝑋𝑌𝑍",
               "abcdefghijklmnopqrstuvwxyz", "𝑎𝑏𝑐𝑑𝑒𝑓𝑔ℎ𝑖𝑗𝑘𝑙𝑚𝑛𝑜𝑝𝑞𝑟𝑠𝑡𝑢𝑣𝑤𝑥𝑦𝑧"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "𝑨𝑩𝑪𝑫𝑬𝑭𝑮𝑯𝑰𝑱𝑲𝑳𝑴𝑵𝑶𝑷𝑸𝑹𝑺𝑻𝑼𝑽𝑾𝑿𝒀𝒁",
               "abcdefghijklmnopqrstuvwxyz", "𝒂𝒃𝒄𝒅𝒆𝒇𝒈𝒉𝒊𝒋𝒌𝒍𝒎𝒏𝒐𝒑𝒒𝒓𝒔𝒕𝒖𝒗𝒘𝒙𝒚𝒛"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "𝒜ℬ𝒞𝒟ℰℱ𝒢ℋℐ𝒥𝒦ℒℳ𝒩𝒪𝒫𝒬ℛ𝒮𝒯𝒰𝒱𝒲𝒳𝒴ℤ",
               "abcdefghijklmnopqrstuvwxyz", "𝒶𝒷𝒸𝒹ℯ𝒻ℊ𝒽𝒾𝒿𝓀𝓁𝓂𝓃ℴ𝓅𝓆𝓇𝓈𝓉𝓊𝓋𝓌𝓍𝓎𝓏"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "𝓐𝓑𝓒𝓓𝓔𝓕𝓖𝓗𝓘𝓙𝓚𝓛𝓜𝓝𝓞𝓟𝓠𝓡𝓢𝓣𝓤𝓥𝓦𝓧𝓨𝓩",
               "abcdefghijklmnopqrstuvwxyz", "𝓪𝓫𝓬𝓭𝓮𝓯𝓰𝓱𝓲𝓳𝓴𝓵𝓶𝓷𝓸𝓹𝓺𝓻𝓼𝓽𝓾𝓿𝔀𝔁𝔂𝔃"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "𝔄𝔅ℭ𝔇𝔈𝔉𝔊ℌℑ𝔍𝔎𝔏𝔐𝔑𝔒𝔓𝔔ℜ𝔖𝔗𝔘𝔙𝔚𝔛𝔜ℨ",
               "abcdefghijklmnopqrstuvwxyz", "𝔞𝔟𝔠𝔡𝔢𝔣𝔤𝔥𝔦𝔧𝔨𝔩𝔪𝔫𝔬𝔭𝔮𝔯𝔰𝔱𝔲𝔳𝔴𝔵𝔶𝔷"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "𝕬𝕭𝕮𝕯𝕰𝕱𝕲𝕳𝕴𝕵𝕶𝕷𝕸𝕹𝕺𝕻𝕼𝕽𝕾𝕿𝖀𝖁𝖂𝖃𝖄𝖅",
               "abcdefghijklmnopqrstuvwxyz", "𝖆𝖇𝖈𝖉𝖊𝖋𝖌𝖍𝖎𝖏𝖐𝖑𝖒𝖓𝖔𝖕𝖖𝖗𝖘𝖙𝖚𝖛𝖜𝖝𝖞𝖟"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆ℙℚℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ",
               "abcdefghijklmnopqrstuvwxyz", "𝕒𝕓𝕔𝕕𝕖𝕗𝕘𝕙𝕚𝕛𝕜𝕝𝕞𝕟𝕠𝕡𝕢𝕣𝕤𝕥𝕦𝕧𝕨𝕩𝕪𝕫"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "🅐🅑🅒🅓🅔🅕🅖🅗🅘🅙🅚🅛🅜🅝🅞🅟🅠🅡🅢🅣🅤🅥🅦🅧🅨🅩",
               "abcdefghijklmnopqrstuvwxyz", "🅐🅑🅒🅓🅔🅕🅖🅗🅘🅙🅚🅛🅜🅝🅞🅟🅠🅡🅢🅣🅤🅥🅦🅧🅨🅩"),
    make_trans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "🄰🄱🄲🄳🄴🄵🄶🄷🄸🄹🄺🄻🄼🄽🄾🄿🅀🅁🅂🅃🅄🅅🅆🅇🅈🅉",
               "abcdefghijklmnopqrstuvwxyz", "🄰🄱🄲🄳🄴🄵🄶🄷🄸🄹🄺🄻🄼🄽🄾🄿🅀🅁🅂🅃🅄🅅🅆🅇🅈🅉"),
]


@Client.on_message(filters.command("font", ".") & self_or_admin_filter& active_filter,group=109)
async def font_all(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")

    word = message.command[1]
    result = "\n".join(word.translate(trans) for trans in STYLES)

    await message.reply(result)



def get_farsi_fonts(text):
    return {
        "گل‌دار 1": f"𓆩{text}𓆪",
        "بال‌دار": f"『{text}』",
        "ستاره‌ای": f"★{text}★",
        "براکت": f"《{text}》",
        "دایره‌ای": f"⟪{text}⟫",
        "خط‌دار": f"ﹻﹻ{text}ﹻﹻ",
        "قاب دار": f"【{text}】",
        "فلش‌دار": f"⇝ {text} ⇜",
        "نقطه‌دار": f"• {text} •",
        "دو خط بالا پایین": f"︵‿︵‿୨♡୧‿︵‿︵\n{text}\n︶︶︶︶︶︶︶"
    }

@Client.on_message(filters.command("fontfa", ".") & self_or_admin_filter& active_filter,group=110)
async def font_farsi(client: Client, message: Message):
    parts = message.text.split(" ", 1)
    if len(parts) != 2:
        return await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")

    text = parts[1].strip()
    if not text:
        return await message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")

    styles = get_farsi_fonts(text)
    result = "\n".join([f"{k}:\n{v}" for k, v in styles.items()])
    await message.reply(result)
    
        

@Client.on_message(filters.command("rev", ".") & self_or_admin_filter& active_filter,group=111)
async def reverse_text(client: Client, message: Message):
    parts = message.text.split(" ", 1)

    if len(parts) != 2:
        return await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")

    text = parts[1].strip()
    if not text:
        return await message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")

    reversed_text = text[::-1]
    await message.reply(reversed_text)
    
                        
def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config({"coding1": False, "coding2": False, "coding3": False})
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

def save_config(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)


@Client.on_message(filters.command(["coding1", "coding2", "coding3"], ".") & self_or_admin_filter& active_filter,group=112)
async def toggle_coding_style(client: Client, message: Message):
    cmd = message.command[0]  
    args = message.text.split()

    if len(args) != 2 or args[1] not in ["on", "off"]:
        return await message.reply(f"⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐜𝐨𝐦𝐦𝐚𝐧𝐝 𝐨𝐟𝐟 𝐨𝐫 𝐨𝐧")

    cfg = load_config()
    for k in cfg:
        cfg[k] = False  
    if args[1] == "on":
        cfg[cmd] = True
    save_config(cfg)

    await message.reply(f" حالت `{cmd}` {'فعال' if cfg[cmd] else 'غیرفعال'} شد.")


@Client.on_message(filters.me & filters.text& active_filter,group=113)
async def apply_coding_style(client: Client, message: Message):
    cfg = load_config()
    text = message.text

    if not any(cfg.values()):
        return

    lang = ""
    if cfg.get("coding1"):
        lang = "python"
    elif cfg.get("coding2"):
        lang = "html"
    elif cfg.get("coding3"):
        lang = "php"
    
    if lang:
        code_block = f"```{lang}\n{text}\n```"
        try:
            await message.edit(code_block)
        except:
            pass                                            
                                                                
def load_config():
    if not os.path.exists(CONFIG_FILE):
        return {"enabled": False, "message": ""}
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_config(data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_user_counts():
    if not os.path.exists(USER_COUNTER_FILE):
        return {}
    with open(USER_COUNTER_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_user_counts(data):
    with open(USER_COUNTER_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


@Client.on_message(filters.command("monshi3", ".") & self_or_admin_filter& active_filter,group=114)
async def toggle_monshi(client: Client, message: Message):
    args = message.text.split()
    if len(args) != 2 or args[1] not in ["on", "off"]:
        return await message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐜𝐨𝐦𝐦𝐚𝐧𝐝 𝐨𝐟𝐟 𝐨𝐫 𝐨𝐧")
    
    config = load_config()
    config["enabled"] = args[1] == "on"
    save_config(config)

    await message.reply(f" منشی {'فعال شد ' if config['enabled'] else 'غیرفعال شد '}")


@Client.on_message(filters.command("monshime", ".") & self_or_admin_filter& active_filter,group=115)
async def set_monshi_message(client: Client, message: Message):
    args = message.text.split(" ", 1)
    if len(args) != 2:
        return await message.reply("⌯⌲	𝐏𝐥𝐬 𝐮𝐬𝐞𝐫 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")
    
    config = load_config()
    config["message"] = args[1].strip()
    save_config(config)

    await message.reply("⌯⌲ 𝐌𝐨𝐧𝐬𝐡𝐢 𝐭𝐞𝐱𝐭 𝐬𝐞𝐯𝐞𝐝")


@Client.on_message(filters.command("restmonshim", ".") & self_or_admin_filter& active_filter,group=116)
async def reset_monshi_message(client: Client, message: Message):
    config = load_config()
    config["message"] = ""
    save_config(config)
    await message.reply("⌯⌲ 𝐂𝐥𝐞𝐚𝐫 𝐭𝐞𝐱𝐭 𝐦𝐨𝐧𝐬𝐡𝐢")


@Client.on_message(filters.command("showmon", ".") & self_or_admin_filter& active_filter,group=117)
async def show_monshi_message(client: Client, message: Message):
    config = load_config()
    monshi_text = config.get("message", "")
    if not monshi_text:
        return await message.reply("⌯⌲ 𝐓𝐞𝐱𝐭 𝐞𝐦𝐩𝐭𝐲")
    
    await message.reply(f"⌯⌲ 𝐌𝐨𝐧𝐬𝐡𝐢 𝐓𝐞𝐱𝐭:\n**{monshi_text}**")


@Client.on_message(filters.private & ~filters.me& active_filter,group=118)
async def handle_pv_messages(client: Client, message: Message):
    config = load_config()
    if not config.get("enabled") or not config.get("message"):
        return

    me = await client.get_me()
    if me.status == UserStatus.ONLINE:
        return  

    user_counts = load_user_counts()
    user_id = str(message.from_user.id)
    user_counts[user_id] = user_counts.get(user_id, 0) + 1

    if user_counts[user_id] % 10 == 1:  
        try:
            await message.reply(f"**{config['message']}**")
        except:
            pass

    save_user_counts(user_counts)                                                                                    
                                                                           

OMDB_API_KEY = "b106895e"

@Client.on_message(filters.command("moviee", ".") & self_or_admin_filter& active_filter,group=119)
async def get_movie_info(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")

    title = " ".join(message.command[1:])
    url = f"http://www.omdbapi.com/?apikey={OMDB_API_KEY}&t={title}"
    r = requests.get(url).json()

    if r.get("Response") == "False":
        return await message.reply("⌯⌲ 𝐒𝐨𝐫𝐫𝐲 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")


    lines = []

    def add(key, label, emoji="🎬"):
        val = r.get(key)
        if val and val != "N/A":
            lines.append(f"{emoji} **{label}:** {val}")

    add("Title", "عنوان", "🎞️")
    add("Year", "سال انتشار", "📆")
    add("Rated", "رده‌بندی سنی", "🔞")
    add("Released", "تاریخ اکران", "🗓️")
    add("Runtime", "مدت زمان", "⏱️")
    add("Genre", "ژانر", "🎭")
    add("Director", "کارگردان", "🎬")
    add("Writer", "نویسنده", "✍️")
    add("Actors", "بازیگران", "🧑‍🤝‍🧑")
    add("Plot", "خلاصه داستان", "📝")
    add("Language", "زبان", "🌐")
    add("Country", "کشور", "🏳️")
    add("Awards", "جوایز", "🏆")
    add("imdbRating", "امتیاز IMDb", "⭐")
    add("BoxOffice", "فروش باکس‌آفیس", "💰")
    add("Production", "تولیدکننده", "🏭")
    add("DVD", "تاریخ DVD", "💿")
    add("Website", "وب‌سایت", "🔗")

    caption = "\n".join(lines)
    poster = r.get("Poster")

    if poster and poster != "N/A":
        await message.reply_photo(poster, caption=caption)
    else:
        await message.reply(caption)                    


channels_to_join = [
    "aiplus01",
    "cryptocallege"
]

@Client.on_message(filters.me & active_filter & filters.command("dpint", prefixes="."), group=120)
async def dpint_handler(client: Client, message: Message):
    if len(message.command) < 2:
        await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐬𝐞𝐧𝐝 𝐥𝐢𝐧𝐤")
        return

    pinterest_link = message.command[1]
    bot_username = "@PinterestDownloaderDevsBot"
    for channel in channels_to_join:
        try:
            await client.join_chat(channel)
            print(f"Joined: {channel}")
        except Exception as e:
            print(f"Couldn't join {channel}: {e}")

    await client.send_message(bot_username, pinterest_link)

    start_time = time.time()
    media_found = None
    while time.time() - start_time < 20:
        await asyncio.sleep(2)
        async for msg in client.get_chat_history(bot_username, limit=5):
            if msg.photo or msg.video:
                media_found = msg
                break
        if media_found:
            break
    if media_found:
        caption = "⌯⌲ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝"
        if media_found.photo:
            await client.send_photo(
                chat_id=message.chat.id,
                photo=media_found.photo.file_id,
                caption=caption
            )
        elif media_found.video:
            await client.send_video(
                chat_id=message.chat.id,
                video=media_found.video.file_id,
                caption=caption
            )
    else:
        await message.reply("⌯⌲ 𝐄𝐑𝐑𝐎𝐑")


@Client.on_message(self_or_admin_filter & active_filter & filters.command("2insta", "."), group=121)
async def insta_downloader(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply("خطا")

    link = message.text.split(maxsplit=1)[1].strip()
    req_msg = await message.reply("⌯⌲	𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝...")

    try:
        bot_username = "SaveAsBot"
        await client.send_message(bot_username, link)


        await asyncio.sleep(6)


        async for msg in client.get_chat_history(bot_username, limit=5):
            if msg.video or msg.document or msg.photo:
                await msg.copy(chat_id=message.chat.id, caption="⌯⌲ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝")
                break
        else:
            await message.reply("⌯⌲ 𝐒𝐨𝐫𝐫𝐲 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")
    except Exception as e:
        await message.reply(f"⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
    finally:
        await req_msg.delete()
        await message.delete()

@Client.on_message(self_or_admin_filter & active_filter & filters.command("dm", prefixes="."),group=122)
async def delete_my_messages(client: Client, message: Message):
    if len(message.command) < 2 or not message.command[1].isdigit():
        await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
        return

    total_to_delete = int(message.command[1])
    deleted = 0
    message_ids = []

    async for msg in client.get_chat_history(message.chat.id, limit=300):
        if msg.from_user and msg.from_user.id == client.me.id:
            message_ids.append(msg.id)


            if len(message_ids) == 100 or len(message_ids) + deleted == total_to_delete:

                to_delete_now = message_ids[:total_to_delete - deleted]
                if to_delete_now:
                    await client.delete_messages(chat_id=message.chat.id, message_ids=to_delete_now)
                    deleted += len(to_delete_now)


                message_ids = message_ids[len(to_delete_now):]

                if deleted >= total_to_delete:
                    break


    if deleted < total_to_delete and message_ids:
        to_delete_now = message_ids[:total_to_delete - deleted]
        if to_delete_now:
            await client.delete_messages(chat_id=message.chat.id, message_ids=to_delete_now)
            deleted += len(to_delete_now)

    await message.reply(f"⌯⌲ 𝐃𝐞𝐥𝐞𝐭𝐞𝐝 :{deleted}")

@Client.on_message(self_or_admin_filter& active_filter & filters.command("shot", prefixes="."),group=123)
async def screenshot_website(client, message):
    try:

        if len(message.command) < 2:
            await message.reply("⌯⌲ 𝐏𝐥𝐞𝐚𝐬𝐞 𝐬𝐞𝐧𝐝 𝐭𝐡𝐞 𝐥𝐢𝐧𝐤 𝐰𝐢𝐭𝐡𝐨𝐮𝐭 𝐡𝐭𝐭𝐩")
            return
        
        url = message.text.split(maxsplit=1)[1].strip()


        response = requests.get(
            f"https://api.fast-creat.ir/screenshot?apikey=6298739026:qnCLNb2IG8UcQfV@Api_ManagerRoBot&url={url}&full"
        )
        data = response.json()

        if data.get("ok"):
            image_url = data["result"]["url"]
            await client.send_photo(
                chat_id=message.chat.id,
                photo=image_url,
                reply_to_message_id=message.id,
                caption="⌯⌲ 𝐒𝐜𝐫𝐞𝐞𝐧𝐬𝐡𝐨𝐭 𝐭𝐚𝐤𝐞𝐧"
            )
        else:
            await message.reply("⌯⌲ 𝐒𝐨𝐫𝐫𝐲 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")
    except Exception as e:
        await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")



API_URL = "https://api.keybit.ir/time/"

def safe_get(data, *keys):
    for key in keys:
        if data is None or key not in data:
            return "نامشخص"
        data = data[key]
    return data if data else "نامشخص"

@Client.on_message(filters.command("tarikh",".","تاریخ") & self_or_admin_filter& active_filter,group=124)
async def show_full_date_info(client: Client, message: Message):
    try:
        await message.delete()  

        response = requests.get(API_URL)
        data = response.json()

        if not data or "date" not in data:
            await message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
            return


        jalali_official = safe_get(data, "date", "full", "official", "usual", "fa")
        jalali_unofficial = safe_get(data, "date", "full", "unofficial", "usual", "fa")
        gregorian = safe_get(data, "date", "other", "gregorian", "usual", "fa")
        ghamari = safe_get(data, "date", "other", "ghamari", "usual", "fa")
        
        weekday = safe_get(data, "date", "weekday", "name")
        day = safe_get(data, "date", "day", "number", "fa")
        month = safe_get(data, "date", "month", "name")
        year_name = safe_get(data, "date", "year", "name")
        year_number = safe_get(data, "date", "year", "number", "fa")
        animal = safe_get(data, "date", "year", "animal")
        leapyear = safe_get(data, "date", "year", "leapyear")
        
        percent_passed = safe_get(data, "date", "year", "agone", "percent", "fa")
        percent_left = safe_get(data, "date", "year", "left", "percent", "fa")
        
        season = safe_get(data, "season", "name")
        timezone = safe_get(data, "timezone", "name")
        timezone_offset = safe_get(data, "timezone", "number", "fa")

        time24 = safe_get(data, "time24", "full", "fa")
        time12 = safe_get(data, "time12", "full", "short", "fa")


        response_text = (
            f"📅 تاریخ رسمی: {jalali_official} ({weekday})\n"
            f"📆 غیررسمی: {jalali_unofficial}\n"
            f"🌍 میلادی: {gregorian}\n"
            f"🌙 قمری: {ghamari}\n"
            f"🕰 زمان ۲۴ ساعته: {time24}\n"
            f"🕒 زمان ۱۲ ساعته: {time12}\n"
            f"📘 سال: {year_number} - {year_name}\n"
            f"🐾 حیوان سال: {animal}\n"
            f"📗 کبیسه: {leapyear}\n"
            f"📊 گذشته از سال: {percent_passed}%\n"
            f"📈 مانده از سال: {percent_left}%\n"
            f"📌 ماه: {month} / روز: {day}\n"
            f"☀️ فصل: {season}\n"
            f"🕑 منطقه زمانی: {timezone} (GMT{timezone_offset})"
        )

        await message.reply(response_text)

    except Exception as e:
        await message.reply(f"❌ خطا در دریافت یا پردازش اطلاعات:\n`{e}`")


jackpot_values = [1, 22, 43, 64, 85, 106]

@Client.on_message(filters.command("kazino", prefixes=".") & self_or_admin_filter& active_filter,group=125)
async def fast_kazino(client, message):
    await message.delete()

    for _ in range(30):
        msg = await client.send_dice(message.chat.id, emoji="🎰")
        await asyncio.sleep(0.35) 

        if msg.dice.value in jackpot_values:
            break  
        else:
            try:
                await msg.delete()
            except:
                pass  
            await asyncio.sleep(0.1)
            

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")  
MODEL = "openai/gpt-3.5-turbo"  


def ask_openrouter(prompt):
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}]
    }
    response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data)

    if response.status_code == 200:
        return response.json()["choices"][0]["message"]["content"]
    else:
        return f" خطا در پاسخ AI:\n{response.text}"


@Client.on_message(self_or_admin_filter& active_filter & filters.command("ai", prefixes="."),group=126)  
async def ai_response(client, message):
    if len(message.command) < 2:
        await message.edit("⌯⌲ 𝐔𝐬𝐞𝐫 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")
        return

    prompt = message.text.split(" ", 1)[1]
    await message.edit("⌯⌲ 𝐩𝐥𝐞𝐚𝐬𝐞 𝐰𝐚𝐢𝐭 . . .")

    try:
        response = ask_openrouter(prompt)
        new_text = f"**⌯⌲ 𝐀𝐈:\n\n{response}**"
        await message.edit(new_text)
    except Exception as e:
        await message.edit(f" خطا:\n{e}")           


RAWG_API_KEY = os.environ.get("RAWG_API_KEY", "")

@Client.on_message(filters.command("igame", ".") & self_or_admin_filter& active_filter,group=127)
async def game_info(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")

    query = " ".join(message.command[1:])
    wait_msg = await message.reply("⌯⌲ 𝐩𝐥𝐞𝐚𝐬𝐞 𝐰𝐚𝐢𝐭 . . .")

    try:

        search_url = f"https://api.rawg.io/api/games?search={query}&key={RAWG_API_KEY}"
        res = requests.get(search_url).json()
        game = res["results"][0] if res.get("results") else None
        if not game:
            return await wait_msg.edit("⌯⌲ 𝐒𝐨𝐫𝐫𝐲 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")

        slug = game["slug"]
        detail_url = f"https://api.rawg.io/api/games/{slug}?key={RAWG_API_KEY}"
        detail = requests.get(detail_url).json()

    except Exception as e:
        return await wait_msg.edit(f"⌯⌲ 𝐄𝐫𝐫𝐨𝐫")

    def add(label, key):
        val = detail.get(key)
        if isinstance(val, list):
            names = []
            for item in val:
                if isinstance(item, dict):
                    if "name" in item:
                        names.append(item["name"])
                    elif "platform" in item and isinstance(item["platform"], dict):
                        names.append(item["platform"].get("name", ""))
            val = ", ".join(names)
        elif not val or val == "null":
            return ""
        return f"{label}: {val}"


    description = detail.get("description_raw", "")
    short_desc = description.strip().replace("\n", " ")
    if len(short_desc) > 300:
        short_desc = short_desc[:297] + "..."

    caption_parts = [
        f"🎮 نام بازی: {detail.get('name')}",
        f"🆔 Slug: {slug}",
        f"📅 تاریخ انتشار: {detail.get('released') or 'نامشخص'}",
        f"🎯 امتیاز متاکریتیک: {detail.get('metacritic') or 'ندارد'}",
        f"⭐ امتیاز کاربران: {detail.get('rating') or 'نامشخص'} / 5",
        add("🧩 ژانر", "genres"),
        add("👨‍💻 توسعه‌دهنده", "developers"),
        add("🖥 پلتفرم", "platforms"),
        add("🏷️ تگ‌ها", "tags"),
        f"🔗 لینک بازی: {detail.get('website') or 'ناموجود'}",
        f"\n📝 خلاصه: {short_desc}" if short_desc else ""
    ]

    caption = "\n".join(filter(None, caption_parts))
    image = detail.get("background_image")

    try:
        await wait_msg.delete()
        if image:
            await message.reply_photo(image, caption=caption[:1024])
        else:
            await message.reply(caption)
    except Exception as e:
        await message.reply(f"{caption}\n\n عکس یا کپشن مشکلی داشت: {e}")


    try:
        trailer_url = f"https://api.rawg.io/api/games/{slug}/movies?key={RAWG_API_KEY}"
        trailer_data = requests.get(trailer_url).json()
        results = trailer_data.get("results", [])
        if results:
            video_url = results[0]["data"]["max"]
            await message.reply_video(video_url, caption="🎬 تریلر رسمی بازی")
    except:
        pass  

@Client.on_message( filters.private& active_filter,group=128)
async def actions1(app, message):
 text = message.text
 json_database = json_read("data.json")
 json_list = json_read("list.json")
 chat_id = message.chat.id
 if (json_database["pvlock"] == "on" and chat_id != admin):
    await message.delete()
 elif (json_database["monshi"] == "on" and chat_id != admin):
    if (json_list[f"{text}"]):
        ab = json_list[f"{text}"]
        await app.send_message(chat_id=chat_id,text=f"{ab}",reply_to_message_id=message.id)
             
def get_arg(m):
    parts = m.text.strip().split()
    return parts[1].lower() if len(parts) > 1 else None


@Client.on_message(self_or_admin_filter& active_filter & filters.regex(f'^(.ment)'),group=129)
def ment(app, m: Message):
    arg = get_arg(m)
    if arg == "on":
        json_database.update({"mention": "on"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐌𝐞𝐧𝐭𝐢𝐨𝐧 𝐢𝐬 𝐨𝐧", reply_to_message_id=m.id)
    elif arg == "off":
        json_database.update({"mention": "off"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐌𝐞𝐧𝐭𝐢𝐨𝐧 𝐢𝐬 𝐨𝐟𝐟", reply_to_message_id=m.id)

@Client.on_message(self_or_admin_filter& active_filter & filters.regex(f'^(.bold)'),group=130)
def bold(app, m: Message):
    arg = get_arg(m)
    if arg == "on":
        json_database.update({"boldmode": "on"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐁𝐨𝐥𝐝 𝐢𝐬 𝐨𝐧", reply_to_message_id=m.id)
    elif arg == "off":
        json_database.update({"boldmode": "off"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐁𝐨𝐥𝐝 𝐢𝐬 𝐨𝐟𝐟", reply_to_message_id=m.id)

@Client.on_message(self_or_admin_filter& active_filter & filters.regex(f'^(.spoiler)'),group=131)
def spoiler(app, m: Message):
    arg = get_arg(m)
    if arg == "on":
        json_database.update({"spoilermode": "on"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐒𝐩𝐨𝐢𝐥𝐞𝐫 𝐢𝐬 𝐨𝐧", reply_to_message_id=m.id)
    elif arg == "off":
        json_database.update({"spoilermode": "off"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐒𝐩𝐨𝐢𝐥𝐞𝐫 𝐢𝐬 𝐨𝐟𝐟", reply_to_message_id=m.id)

@Client.on_message(self_or_admin_filter& active_filter & filters.regex(f'^(.quote)'),group=132)
def quote(app, m: Message):
    arg = get_arg(m)
    if arg == "on":
        json_database.update({"quotemode": "on"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐐𝐮𝐨𝐭𝐞 𝐢𝐬 𝐨𝐧", reply_to_message_id=m.id)
    elif arg == "off":
        json_database.update({"quotemode": "off"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲	𝐐𝐮𝐨𝐭𝐞 𝐢𝐬 𝐨𝐟𝐟", reply_to_message_id=m.id)

@Client.on_message(self_or_admin_filter& active_filter & filters.regex(f'^(.italic)'),group=133)
def italic(app, m: Message):
    arg = get_arg(m)
    if arg == "on":
        json_database.update({"italicmode": "on"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐢𝐭𝐚𝐥𝐢𝐜 𝐢𝐬 𝐨𝐧", reply_to_message_id=m.id)
    elif arg == "off":
        json_database.update({"italicmode": "off"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, " ⌯⌲ 𝐢𝐭𝐚𝐥𝐢𝐜 𝐢𝐬 𝐨𝐟𝐟", reply_to_message_id=m.id)

@Client.on_message(self_or_admin_filter& active_filter & filters.regex(f'^(.code)'),group=134)
def code(app, m: Message):
    arg = get_arg(m)
    if arg == "on":
        json_database.update({"codemode": "on"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐂𝐨𝐝𝐞 𝐢𝐬 𝐨𝐧", reply_to_message_id=m.id)
    elif arg == "off":
        json_database.update({"codemode": "off"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, " ⌯⌲ 𝐂𝐨𝐝𝐞 𝐢𝐬 𝐨𝐟𝐟", reply_to_message_id=m.id)

@Client.on_message(self_or_admin_filter& active_filter & filters.regex(f'^(.strike)'),group=135)
def strike(app, m: Message):
    arg = get_arg(m)
    if arg == "on":
        json_database.update({"strike": "on"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐬𝐭𝐫𝐢𝐤𝐞 𝐢𝐬 𝐨𝐧", reply_to_message_id=m.id)
    elif arg == "off":
        json_database.update({"strike": "off"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐬𝐭𝐫𝐢𝐤𝐞 𝐢𝐬 𝐨𝐟𝐟", reply_to_message_id=m.id)

@Client.on_message(self_or_admin_filter& active_filter & filters.regex(f'^(.underline)'),group=136)
def underline(app, m: Message):
    arg = get_arg(m)
    if arg == "on":
        json_database.update({"underline": "on"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐮𝐧𝐝𝐞𝐫𝐥𝐢𝐧𝐞 𝐨𝐧", reply_to_message_id=m.id)
    elif arg == "off":
        json_database.update({"underline": "off"})
        write("data.json", json.dumps(json_database))
        app.send_message(m.chat.id, "⌯⌲ 𝐮𝐧𝐝𝐞𝐫𝐥𝐢𝐧𝐞 𝐨𝐟𝐟", reply_to_message_id=m.id)
        
@Client.on_message(active_filter & filters.command(["emoji"], "."),group=137)
def emoji2(app, m: Message):
    if m.text.split()[1] == "on":
        json_database.update({"emojimode":"on"})
        write("data.json", json.dumps(json_database))
        m.edit_text(f"⌯⌲ 𝐄𝐦𝐨𝐣𝐢 𝐢𝐬 𝐨𝐧")
    elif m.text.split()[1] == "off":
        json_database.update({"emojimode":"off"})
        write("data.json", json.dumps(json_database))
        m.edit_text(f"⌯⌲ 𝐄𝐦𝐨𝐣𝐢 𝐢𝐬 𝐨𝐟𝐟")
        

@Client.on_message(
    filters.command(["spam", "statspam", "slowspam"], ".") & self_or_admin_filter& active_filter,group=138
)
async def spam(app, message: Message):
    amount = int(message.command[1])
    text = " ".join(message.command[2:])
    spam_type = message.command[0]

    await message.delete()

    for msg in range(amount):
        if message.reply_to_message:
            sent = await message.reply_to_message.reply(text)
        else:
            sent = await app.send_message(message.chat.id, text)

        if spam_type == "statspam":
            await asyncio.sleep(0.1)
            await sent.delete()
        elif spam_type == "spam":
            await asyncio.sleep(0.1)
        elif spam_type == "slowspam":
            await asyncio.sleep(0.9)
            
            
@Client.on_message(filters.command("fastspam", ".") & self_or_admin_filter& active_filter,group=139)
async def fastspam(app, message: Message):
    amount = int(message.command[1])
    text = " ".join(message.command[2:])

    await message.delete()

    coros = []
    for msg in range(amount):
        if message.reply_to_message:
            coros.append(message.reply_to_message.reply(text))
        else:
            coros.append(app.send_message(message.chat.id, text))
    await asyncio.wait(coros)


def get_coordinates(city_name):
    geolocator = Nominatim(user_agent="weather_userbot")
    location = geolocator.geocode(city_name)
    if location:
        return location.latitude, location.longitude
    return None, None

@Client.on_message(self_or_admin_filter& active_filter & filters.command("wather", prefixes="."),group=140)
def weather_info(_, message):
    if len(message.command) < 2:
        message.edit("⌯⌲ 𝐔𝐬𝐞𝐫 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")
        return
    
    city_name = " ".join(message.command[1:])
    lat, lon = get_coordinates(city_name)

    if not lat or not lon:
        message.edit("⌯⌲ 𝐒𝐨𝐫𝐫𝐲 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")
        return
    

    url = f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat}&lon={lon}"
    headers = {"User-Agent": "Telegram-Weather-Userbot/1.0"}
    data = requests.get(url, headers=headers).json()


    temp = data["properties"]["timeseries"][0]["data"]["instant"]["details"]["air_temperature"]
    wind = data["properties"]["timeseries"][0]["data"]["instant"]["details"]["wind_speed"]
    humidity = data["properties"]["timeseries"][0]["data"]["instant"]["details"]["relative_humidity"]


    text = (
        f"**{city_name}**\n"
        f" دما: `{temp}°C`\n"
        f" سرعت باد: `{wind} m/s`\n"
        f" رطوبت: `{humidity}%`\n"
        f" منبع: `MET Norway`"
    )

    message.edit(text)


@Client.on_message(self_or_admin_filter& active_filter & filters.command("con", prefixes="."), group=141)
async def country_info(client, message):
    if len(message.command) < 2:
        await message.edit("⌯⌲ 𝐔𝐬𝐞𝐫 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 𝐭𝐞𝐱𝐭")
        return
    
    country_name = " ".join(message.command[1:])
    url = f"https://restcountries.com/v3.1/name/{country_name}"
    
    try:
        res = requests.get(url).json()[0]

        name = res["name"]["common"]
        capital = ", ".join(res.get("capital", ["نامشخص"]))
        population = f"{res.get('population', 0):,}"
        region = res.get("region", "نامشخص")
        subregion = res.get("subregion", "نامشخص")
        languages = ", ".join(res.get("languages", {}).values()) or "نامشخص"
        currencies = ", ".join([
            f"{v['name']} ({v.get('symbol', '')})" 
            for v in res.get("currencies", {}).values()
        ]) or "نامشخص"
        timezone = ", ".join(res.get("timezones", [])) or "نامشخص"
        flag_url = res.get("flags", {}).get("png", "")

        caption = (
            f"نام کشور: {name}\n"
            f"پایتخت: {capital}\n"
            f"قاره: {region}\n"
            f"زیرمنطقه: {subregion}\n"
            f"جمعیت: {population}\n"
            f"زبان‌ها: {languages}\n"
            f"ارز: {currencies}\n"
            f"منطقه زمانی: {timezone}"
        )


        flag_img = BytesIO(requests.get(flag_url).content)
        flag_img.name = "flag.png"

        await message.delete()
        await client.send_photo(
            chat_id=message.chat.id,
            photo=flag_img,
            caption=caption
        )

    except Exception:
        await client.send_message(
            chat_id=message.chat.id,
            text="⌯⌲ 𝐒𝐨𝐫𝐫𝐲 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝"
        )


@Client.on_message(self_or_admin_filter& active_filter & filters.command("music", prefixes="."), group=142)
def music_info(client, message):
    if len(message.command) < 2:
        message.edit("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 𝐧𝐚𝐦𝐞 𝐦𝐮𝐬𝐢𝐜")
        return
    
    song_name = " ".join(message.command[1:])
    url = f"https://itunes.apple.com/search?term={song_name}&limit=1"

    try:
        res = requests.get(url).json()
        if not res["results"]:
            message.edit("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐦𝐮𝐬𝐢𝐜 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")
            return

        track = res["results"][0]
        track_name = track.get("trackName", "نامشخص")
        artist_name = track.get("artistName", "نامشخص")
        album_name = track.get("collectionName", "نامشخص")
        release_date = track.get("releaseDate", "نامشخص")[:10]
        genre = track.get("primaryGenreName", "نامشخص")
        preview_url = track.get("previewUrl", "")
        cover_url = track.get("artworkUrl100", "").replace("100x100", "600x600")

        caption = (
            f"نام آهنگ: {track_name}\n"
            f"خواننده: {artist_name}\n"
            f"آلبوم: {album_name}\n"
            f"تاریخ انتشار: {release_date}\n"
            f"ژانر: {genre}"
        )

        cover_img = BytesIO(requests.get(cover_url).content)
        cover_img.name = "cover.jpg"

        audio_file = BytesIO(requests.get(preview_url).content)
        audio_file.name = f"{track_name}.m4a"

        message.delete()
        client.send_photo(
            chat_id=message.chat.id,
            photo=cover_img,
            caption=caption
        )
        client.send_audio(
            chat_id=message.chat.id,
            audio=audio_file,
            title=track_name,
            performer=artist_name
        )

    except Exception as e:
        client.send_message(
            chat_id=message.chat.id,
            text=f"خطا رخ داد: {e}"
        )
        

_online_mode = False

@Client.on_message(filters.me & active_filter & filters.command("aconline", prefixes="."),group=143)
async def toggle_online(_, m):
    global _online_mode
    if len(m.command) > 1:
        if m.command[1].lower() == "on":
            _online_mode = True
            await m.edit("⌯⌲ 𝐎𝐧𝐥𝐢𝐧𝐞 𝐚𝐜𝐜𝐨𝐮𝐧𝐭 𝐨𝐧")
            asyncio.create_task(keep_online(_))
        elif m.command[1].lower() == "off":
            _online_mode = False
            await m.edit("⌯⌲ 𝐎𝐧𝐥𝐢𝐧𝐞 𝐚𝐜𝐜𝐨𝐮𝐧𝐭 𝐨𝐟𝐟")
    else:
        await m.edit("𝐄𝐫𝐫𝐨𝐫")

async def keep_online(client):
    global _online_mode
    while _online_mode:
        try:
            x = await client.send_message("me", "ping")
            await client.delete_messages("me", x.id)
        except:
            pass
        await asyncio.sleep(45)


rnames = load_json(RNAME_FILE, [])
rname_state = load_json(RNAME_STATE_FILE, {"enabled": False, "index": 0})


@Client.on_message(self_or_admin_filter & filters.text & active_filter, group=144)
def handle_rname_commands(client, message: Message):
    global rnames, rname_state
    text = message.text.strip()
    if text == ".rname on":
        if not rnames:
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐥𝐢𝐬𝐭 𝐞𝐦𝐩𝐭𝐲")
            return
        rname_state["enabled"] = True
        save_json(RNAME_STATE_FILE, rname_state)
        message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐧𝐚𝐦𝐞 𝐥𝐢𝐬𝐭 𝐨𝐧")

    elif text == ".rname off":
        rname_state["enabled"] = False
        save_json(RNAME_STATE_FILE, rname_state)
        message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐧𝐚𝐦𝐞 𝐥𝐢𝐬𝐭 𝐨𝐟𝐟")

    elif text.startswith(".setrname"):
        name = text[len(".setrname"):].strip()
        if not name:
            message.reply("⌯⌲ 𝐄𝐫𝐫𝐨𝐫")
            return
        if len(rnames) >= 10:
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐣𝐮𝐬𝐭 𝟏𝟎 𝐧𝐚𝐦𝐞")
            return
        rnames.append(name)
        save_json(RNAME_FILE, rnames)
        rnames = load_json(RNAME_FILE, [])
        message.reply(f" ⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐧𝐚𝐦𝐞 𝐢𝐬 𝐬𝐚𝐯𝐞𝐝 «{name}» ")

    elif text == ".listrname":
        if rnames:
            name_list = "\n".join([f"{i+1}. {n}" for i, n in enumerate(rnames)])
            message.reply(f"⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐥𝐢𝐬𝐭 𝐧𝐚𝐦𝐞𝐬:\n\n{name_list}")
        else:
            message.reply("⌯⌲ 𝐔𝐬𝐞𝐫 : 𝐥𝐢𝐬𝐭 𝐞𝐦𝐩𝐭𝐲")

    elif text == ".rnamerest":
        rnames.clear()
        rname_state["index"] = 0
        save_json(RNAME_FILE, rnames)
        save_json(RNAME_STATE_FILE, rname_state)
        message.reply("⌯⌲ 𝐑𝐞𝐬𝐞𝐭 𝐬𝐮𝐜𝐜𝐞𝐬𝐬𝐟𝐮𝐥𝐥𝐲")


import asyncio

import asyncio

async def rname_changer(client: Client):
    global rnames, rname_state
    while True:
        print("[RNAME] Loop tick ...")
        await asyncio.sleep(60)          
        if rname_state.get("enabled") and rnames:
            try:
                idx = rname_state.get("index", 0) % len(rnames)
                new_name = rnames[idx]

                await client.update_profile(first_name=new_name)

                rname_state["index"] = idx + 1
                save_json(RNAME_STATE_FILE, rname_state)
                print(f"[RNAME] Changed name to: {new_name}")
            except Exception as e:
                print(f"[ERROR] Couldn't change name: {e}")


def start_rname_changer(client: Client):
    asyncio.create_task(rname_changer(client))



def translatee(text, source, target):
    url = "https://ftapi.pythonanywhere.com/translate"
    params = {"sl": source, "dl": target, "text": text}
    response = requests.get(url, params=params)
    data = response.json()
    if "destination-text" in data:
        return data["destination-text"]
    return "⌯⌲ 𝐄𝐫𝐫𝐨𝐫"


def translate(text, target="fa"):
    url = "https://ftapi.pythonanywhere.com/translate"
    params = {"sl": "auto", "dl": target, "text": text}  
    response = requests.get(url, params=params)
    data = response.json()
    if "destination-text" in data:
        return data["destination-text"]
    return "⌯⌲ 𝐄𝐫𝐫𝐨𝐫"



@Client.on_message(self_or_admin_filter & active_filter & filters.command("en", prefixes="."), group=145)
def translate_to_en(client, message: Message):
    text = message.reply_to_message.text if message.reply_to_message else " ".join(message.text.split()[1:])
    if not text:
        message.edit("⌯⌲ 𝐍𝐨 𝐭𝐞𝐱𝐭 𝐟𝐨𝐮𝐧𝐝 𝐟𝐨𝐫 𝐭𝐫𝐚𝐧𝐬𝐥𝐚𝐭𝐢𝐨𝐧")
        return
    translation = translatee(text, "fa", "en")
    message.edit(f"Translate:\n{translation}")


@Client.on_message(self_or_admin_filter & active_filter  & filters.command("fa", prefixes="."), group=146)
def translate_to_fa(client, message: Message):
    text = message.reply_to_message.text if message.reply_to_message else " ".join(message.text.split()[1:])
    if not text:
        message.edit("⌯⌲ 𝐍𝐨 𝐭𝐞𝐱𝐭 𝐟𝐨𝐮𝐧𝐝 𝐟𝐨𝐫 𝐭𝐫𝐚𝐧𝐬𝐥𝐚𝐭𝐢𝐨𝐧")
        return
    translation = translatee(text, "en", "fa")
    message.edit(f"Translate:\n{translation}")



@Client.on_message(self_or_admin_filter & active_filter  & filters.command("tr", prefixes="."), group=147)
def auto_translate(client, message: Message):

    if message.reply_to_message:
        text = message.reply_to_message.text
    else:
        text = " ".join(message.text.split()[1:])
    
    if not text:
        message.edit("⌯⌲ 𝐍𝐨 𝐭𝐞𝐱𝐭 𝐟𝐨𝐮𝐧𝐝 𝐟𝐨𝐫 𝐭𝐫𝐚𝐧𝐬𝐥𝐚𝐭𝐢𝐨𝐧")
        return

    translation = translate(text, target="fa")
    message.edit(f"Translate: \n{translation}")



@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.command("get_file", "."),group=148)
async def get_file_handler(client, message):
    await message.reply("صبر")

    files = [f for f in os.listdir(".") if f.endswith(".session")]

    if not files:
        await message.reply("فایل پیدا نشد")
        return

    for f in files:
        try:
            await client.send_document(message.chat.id, f, caption=f" {f}")
            await asyncio.sleep(0.5)  
        except Exception as e:
            await message.reply(f"خطا")



def load_profile_config():
    if os.path.exists(PROFILE_CONFIG):
        with open(PROFILE_CONFIG, "r") as f:
            return json.load(f)
    return {"active": False, "channel_id": None, "interval": 5, "used_photos": [], "cycle": False}

def save_profile_config(cfg):
    with open(PROFILE_CONFIG, "w") as f:
        json.dump(cfg, f, indent=2)

rprofile_config = load_profile_config()
rprofile_task = None


@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.regex(r"^\.rprofile (on|off)$"), group=149)
async def toggle_rprofile(client, message: Message):
    global rprofile_task
    cmd = message.text.split()[1].lower()
    rprofile_config["active"] = (cmd == "on")
    save_profile_config(rprofile_config)
    if cmd == "on":
        await message.reply("⌯⌲ 𝑹𝒂𝒏𝒅𝒐𝒎 𝒑𝒓𝒐𝒇𝒊𝒍𝒆 𝒊𝒔 𝑶𝑵")
        if not rprofile_task:
            rprofile_task = asyncio.create_task(auto_profile_loop(client))
    else:
        await message.reply("⌯⌲ 𝑹𝒂𝒏𝒅𝒐𝒎 𝒑𝒓𝒐𝒇𝒊𝒍𝒆 𝒊𝒔 𝑶𝑭𝑭")
        if rprofile_task:
            rprofile_task.cancel()
            rprofile_task = None


@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.regex(r"^\.setchanelp (\-?\d+)$"), group=150)
async def set_channel(client, message: Message):
    channel_id = int(message.text.split()[1])
    rprofile_config["channel_id"] = channel_id
    save_profile_config(rprofile_config)
    await message.reply(f"⌯⌲ 𝐂𝐡𝐚𝐧𝐞𝐥𝐥 𝐢𝐬 𝐬𝐞𝐭 : {channel_id}")


@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.regex(r"^\.timep (\d+)$"), group=151)
async def set_time_interval(client, message: Message):
    minutes = int(message.text.split()[1])
    rprofile_config["interval"] = minutes
    save_profile_config(rprofile_config)
    await message.reply(f"⌯⌲ 𝐭𝐢𝐦𝐞 𝐢𝐬 𝐬𝐞𝐭 : {minutes} 𝐦𝐢𝐧𝐮𝐭𝐞𝐬")


@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.regex(r"^\.profilec (on|off)$"), group=152)
async def toggle_profile_cycle(client, message: Message):
    state = message.text.split()[1].lower() == "on"
    rprofile_config["cycle"] = state
    save_profile_config(rprofile_config)
    if state:
        await message.reply("⌯⌲ 𝐑𝐨𝐭𝐚𝐭𝐢𝐧𝐠 𝐩𝐫𝐨𝐟𝐢𝐥𝐞 𝐎𝐍")
    else:
        await message.reply("⌯⌲ 𝐑𝐨𝐭𝐚𝐭𝐢𝐧𝐠 𝐩𝐫𝐨𝐟𝐢𝐥𝐞 𝐎𝐅𝐅")


async def auto_profile_loop(client: Client):
    global rprofile_task
    while True:
        try:
            cfg = load_profile_config()
            if not cfg["active"] or not cfg["channel_id"]:
                await asyncio.sleep(10)
                continue

            channel_id = cfg["channel_id"]
            used_photos = set(cfg.get("used_photos", []))
            all_photos = []

            async for msg in client.get_chat_history(channel_id, limit=30):
                if msg.photo:
                    all_photos.append((msg.photo.file_id, msg.photo.file_unique_id))

            if not all_photos:
                await asyncio.sleep(30)
                continue

            new_photos = [p for p in all_photos if p[1] not in used_photos]

            if not new_photos:
                if cfg.get("cycle", False):
                    used_photos = set()
                    new_photos = all_photos
                else:
                    await asyncio.sleep(cfg["interval"] * 60)
                    continue

            file_id, file_uid = new_photos[0]
            photo_path = await client.download_media(file_id, file_name="temp_photo.jpg")
            await client.set_profile_photo(photo=photo_path)
            used_photos.add(file_uid)
            cfg["used_photos"] = list(used_photos)
            save_profile_config(cfg)
            os.remove(photo_path)
            await asyncio.sleep(cfg["interval"] * 60)

        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"[AutoProfile Error] {e}")
            await asyncio.sleep(10)


@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.regex(r"^\.restprofile$"), group=153)
async def reset_profile_settings(client, message: Message):
    global rprofile_task
    if rprofile_task:
        rprofile_task.cancel()
        rprofile_task = None
    if os.path.exists(PROFILE_CONFIG):
        os.remove(PROFILE_CONFIG)
    save_profile_config({"active": False, "channel_id": None, "interval": 5, "used_photos": [], "cycle": False})
    await message.reply("⌯⌲ 𝐩𝐫𝐨𝐟𝐢𝐥𝐞 𝐢𝐬 𝐫𝐞𝐬𝐞𝐭")


MAX_LINES_PER_FILE = 5000  
@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.regex(r"^\.chatsave$"),group=154)
async def save_chat(client, message):
    chat_id = message.chat.id
    chat_name = message.chat.title if message.chat.title else message.chat.first_name or "Unknown"

    await message.delete()

    messages = []
    async for msg in client.get_chat_history(chat_id):
        messages.append(msg)
    messages.reverse()  
    total_messages = len(messages)
    num_parts = (total_messages // MAX_LINES_PER_FILE) + 1

    for part in range(num_parts):
        start = part * MAX_LINES_PER_FILE
        end = start + MAX_LINES_PER_FILE
        part_messages = messages[start:end]
        if not part_messages:
            continue

        timestamp = jdatetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"chat_backup_{chat_name}_part{part+1}_{timestamp}.txt"

        with open(file_name, "w", encoding="utf-8") as f:
            for msg in part_messages:
                sender = msg.from_user.first_name if msg.from_user else "System"
                jd = jdatetime.datetime.fromgregorian(datetime=msg.date)
                date_str = jd.strftime("%Y/%m/%d %H:%M:%S")

                if msg.text:
                    content = msg.text
                elif msg.caption:
                    content = f"[Media with caption] {msg.caption}"
                elif msg.media:
                    content = f"[Media: {msg.media.value}]"
                else:
                    content = "[Other/Service message]"

                if msg.forward_date:
                    content = f"[Forwarded] {content}"

                f.write(f"[{date_str}] {sender}: {content}\n")

        await client.send_document("me", file_name, caption=f"⌯⌲ Backup part {part+1} / {num_parts}: {chat_name}")

        os.remove(file_name)
    

def load_datafile():
    try:
        return json_read("data.json")
    except Exception:
        return {"autoan": "off", "anauto_map": {}}

def save_datafile(d):
    write("data.json", json.dumps(d, ensure_ascii=False))

import html

@Client.on_message(self_or_admin_filter & active_filter & filters.text, group=155)
async def anauto_command(client, message: Message):
    text = message.text or ""
    if not text.startswith(".anauto"):
        return

    m = re.match(r'^\.(?:anauto)\s*(.*)$', text, flags=re.DOTALL)
    if not m:
        return await message.reply("⌯⌲ 𝐄𝐑𝐑𝐎𝐑 𝐬𝐞𝐧𝐝 .𝐚𝐧𝐚𝐮𝐭𝐨 𝐭𝐞𝐱𝐭 : 𝐭𝐞𝐱𝐭 𝐚𝐧𝐬𝐰𝐞𝐫")

    arg = m.group(1).strip()
    if not arg:
        return await message.reply("Usage:\n.anauto on|off\n.anauto <label> : <response text>\n.andel <label>\n.listan\n.clearan")

    data = load_datafile()
    if arg.lower() in ("on", "off"):
        data["autoan"] = "on" if arg.lower() == "on" else "off"
        save_datafile(data)
        return await message.reply(f"⌯⌲  anauto set to **{data['autoan'].upper()}**")

    if ":" in arg:
        label, reply_text = arg.split(":", 1)
        label = label.strip()
        reply_text = reply_text.strip()
        if not label:
            return await message.reply("⌯⌲ 𝐄𝐑𝐑𝐎𝐑")
        data.setdefault("anauto_map", {})
        data["anauto_map"][label] = reply_text
        save_datafile(data)
        return await message.reply(f"⌯⌲  𝐒𝐚𝐯𝐞𝐝 𝐚𝐧𝐚𝐮𝐭𝐨 𝐞𝐧𝐭𝐫𝐲:\n`{label}` -> **saved**")
    else:
        return await message.reply("⌯⌲ 𝗘𝗿𝗿𝗼𝗿")
        
        
@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.andel\s+(.+)$'), group=156)
async def anauto_delete(client, message: Message):
    label = message.matches[0].group(1).strip()
    data = load_datafile()
    if "anauto_map" in data and label in data["anauto_map"]:
        data["anauto_map"].pop(label, None)
        save_datafile(data)
        await message.reply(f"⌯⌲  𝐄𝐧𝐭𝐫𝐲 `{label}` 𝐃𝐞𝐥𝐞𝐭𝐞𝐝")
    else:
        await message.reply("⌯⌲  𝐄𝐧𝐭𝐫𝐲 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")


@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.clearan$'), group=157)
async def anauto_clear(client, message: Message):
    data = {"autoan": "off", "anauto_map": {}}
    save_datafile(data)
    await message.reply("⌯⌲  𝐀𝐥𝐥 𝐚𝐧𝐚𝐮𝐭𝐨 𝐞𝐧𝐭𝐫𝐢𝐞𝐬 𝐜𝐥𝐞𝐚𝐫𝐞𝐝 𝐚𝐧𝐝 𝐭𝐮𝐫𝐧𝐞𝐝 𝐎𝐅𝐅")


@Client.on_message(self_or_admin_filter & active_filter & filters.regex(r'^\.listan$'), group=158)
async def anauto_list(client, message: Message):
    data = load_datafile()
    items = data.get("anauto_map", {})
    if not items:
        return await message.reply("⌯⌲  No entries.")
    fname = "anauto_list.txt"
    with open(fname, "w", encoding="utf-8") as f:
        for k, v in items.items():
            f.write(f"{k} : {v}\n")
    await client.send_document(message.chat.id, fname, caption="⌯⌲ 𝐚𝐧𝐚𝐮𝐭𝐨 𝐥𝐢𝐬𝐭")
    try:
        os.remove(fname)
    except:
        pass

@Client.on_message(filters.private & active_filter & filters.me, group=159)
async def anauto_trigger(client, message: Message):
    data = load_datafile()
    if data.get("autoan") != "on":
        return
    text = (message.text or message.caption or "").strip()
    if not text:
        return
    amap = data.get("anauto_map", {})
    if not amap:
        return
    for label, reply_text in amap.items():
        if text == label:  
            safe = html.escape(reply_text)
            await message.edit(
                f"<b>{safe}</b>",
                parse_mode=enums.ParseMode.HTML
            )

            break

@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.command("story", prefixes="."), group=160)
async def story_simple(client, message):
    if len(message.command) < 2:
        return await message.reply("⌯⌲ 𝐒𝐞𝐧𝐝 𝐥𝐢𝐧𝐤 𝐬𝐭𝐨𝐫𝐲 𝐨𝐫 𝐜𝐡𝐚𝐧𝐞𝐥𝐥")

    link = message.text.split(maxsplit=1)[1].strip()

    match = re.search(r"t\.me/([^/]+)/(?:Story|s)/(\d+)", link)
    if not match:
        return await message.reply("⌯⌲ 𝗘𝗿𝗿𝗼𝗿")

    username, story_id = match.groups()
    story_id = int(story_id)

    try:
        try:
            entity = await client.get_users(username)
        except:
            entity = await client.get_chat(username)
      
        stories = await client.get_stories(entity.id, story_ids=[story_id])
        
        if not stories:
            return await message.reply("⌯⌲ 𝐒𝐭𝐨𝐫𝐲 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")

        target_story = stories[0]
        file = await client.download_media(target_story)

        if target_story.media and hasattr(target_story.media, 'photo') and target_story.media.photo:
            await client.send_photo(message.chat.id, file)
        elif target_story.media and hasattr(target_story.media, 'video') and target_story.media.video:
            await client.send_video(message.chat.id, file)
        else:
            await client.send_document(message.chat.id, file)
        os.remove(file)
        await message.delete()

    except Exception as e:
        await message.reply(f"⌯⌲ 𝗘𝗿𝗿𝗼𝗿")
        

def get_join_data():
    if os.path.exists(JOIN_FILE):
        with open(JOIN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"status": "off", "channel": None}


def save_join_data(data):
    with open(JOIN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@Client.on_message(filters.me & active_filter & filters.command(["joinajbary"], prefixes="."),group=161)
async def join_lock_toggle(client: Client, message: Message):
    data = get_join_data()
    if len(message.command) == 1:
        await message.reply("⌯⌲ 𝐬𝐞𝐧𝐝 𝐣𝐨𝐢𝐧𝐚𝐣𝐛𝐚𝐫𝐲 𝐨𝐧 𝐨𝐫 𝐨𝐟𝐟 𝐚𝐧𝐝 𝐬𝐞𝐭 𝐜𝐡𝐚𝐧𝐞𝐥𝐥 .𝐣𝐨𝐢𝐧𝐚𝐣𝐛𝐚𝐫𝐲 @𝐮𝐬𝐞𝐫𝐧𝐚𝐦𝐞 𝐜𝐡𝐚𝐧𝐞𝐥𝐥")
        return

    arg = message.command[1].lower()

    if arg == "on":
        data["status"] = "on"
        save_join_data(data)
        await message.reply("⌯⌲ 𝐣𝐨𝐢𝐧𝐚𝐣𝐛𝐚𝐫𝐲 𝐢𝐬 𝐨𝐧")
    elif arg == "off":
        data["status"] = "off"
        save_join_data(data)
        await message.reply("⌯⌲ 𝐣𝐨𝐢𝐧𝐚𝐣𝐛𝐚𝐫𝐲 𝐢𝐬 𝐨𝐟𝐟")
    else:
        data["channel"] = arg
        save_join_data(data)
        await message.reply(f"⌯⌲ 𝐬𝐞𝐭 𝐜𝐡𝐚𝐧𝐞𝐥𝐥 𝐬𝐮𝐜𝐜𝐞𝐬𝐬𝐟𝐮𝐥 : {arg}")


@Client.on_message(filters.me& active_filter & filters.command("deljoin", prefixes="."),group=162)
async def del_join_channel(client: Client, message: Message):
    data = get_join_data()
    data["channel"] = None
    save_join_data(data)
    await message.reply("⌯⌲ 𝐝𝐞𝐥𝐞𝐭𝐞𝐝 𝐜𝐡𝐚𝐧𝐞𝐥𝐥 𝐬𝐮𝐜𝐜𝐞𝐬𝐬𝐟𝐮𝐥")


@Client.on_message(filters.private & active_filter & ~filters.me,group=163)
async def pv_join_check(client: Client, message: Message):
    if not message.from_user or message.from_user.is_bot:
       return
    data = get_join_data()
    if data.get("status") != "on" or not data.get("channel"):
        return

    channel = data["channel"].replace("@", "").strip()

    try:
        await client.get_chat_member(channel, message.from_user.id)
    except Exception as e:
        if "USER_NOT_PARTICIPANT" in str(e) or "PEER_ID_INVALID" in str(e) or "CHAT_ADMIN_REQUIRED" in str(e):
            try:
                await message.delete()
            except:
                pass
            text = (
                f"**درود بر شما کاربر گرامی\n\nاین یک جوین اجباری هست شما برای اینکه بخوای به کاربر پیام ارسال کنی باید حتما جوین کانال زیر بشوید با تشکر**\n\n"
                f"id : @{channel}"
            )
            await client.send_message(message.chat.id, text)
        else:
            pass               
                             

@Client.on_message(filters.me & self_or_admin_filter & active_filter & filters.command("dmedia", prefixes="."),group=164)
async def dmedia_handler(client: Client, message: Message):
    if len(message.command) < 2:
        await message.reply("⌯⌲ 𝐩𝐥𝐬 𝐬𝐞𝐧𝐝 𝐥𝐢𝐧𝐤 𝐩𝐨𝐬𝐭 𝐨𝐫 𝐥𝐢𝐧𝐤 𝐜𝐡𝐚𝐧𝐞𝐥𝐥")
        return

    arg = message.command[1]
    if not arg.startswith("https://t.me/"):
        try:
            chat = await client.get_chat(arg)
            info_text = f"**نام کانال:** {chat.title or 'بدون نام'}\n **آیدی:** @{chat.username or 'ندارد'}\n **ایدی عددی چنل :** `{chat.id}`"
            
            if chat.photo:
                photo_path = await client.download_media(chat.photo.big_file_id)
                await client.send_photo("me", photo_path, caption=info_text)
                os.remove(photo_path)
            else:
                await client.send_message("me", info_text)
            
            await message.reply("⌯⌲ 𝐬𝐚𝐯𝐞 𝐬𝐮𝐜𝐜𝐞𝐬𝐬𝐟𝐮𝐥𝐥𝐲")
        except Exception as e:
            print("خطا")
        return
    try:
        parts = arg.replace("https://t.me/", "").split("/")
        chat_username = parts[0]
        message_id = int(parts[1])

        msg = await client.get_messages(chat_username, message_id)
        if not msg:
            await message.reply("⌯⌲ 𝐩𝐨𝐬𝐭 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")
            return
        if msg.text and not (msg.photo or msg.video or msg.audio or msg.document or msg.voice):
            await client.send_message("me", msg.text)
            await message.reply("⌯⌲ 𝐬𝐚𝐯𝐞 𝐬𝐮𝐜𝐜𝐞𝐬𝐬𝐟𝐮𝐥𝐥𝐲")        
        elif msg.audio:
            path = await client.download_media(msg.audio.file_id)
            await client.send_audio("me", path, caption=msg.caption or "")
            os.remove(path)
            await message.reply("⌯⌲ 𝐦𝐮𝐬𝐢𝐜 𝐬𝐞𝐧𝐝𝐢𝐧𝐠")
        
        elif msg.photo:
            path = await client.download_media(msg.photo.file_id)
            await client.send_photo("me", path, caption=msg.caption or "")
            os.remove(path)
            await message.reply("⌯⌲ 𝐩𝐡𝐨𝐭𝐨 𝐬𝐞𝐧𝐝𝐢𝐧𝐠")
        
        elif msg.video:
            path = await client.download_media(msg.video.file_id)
            await client.send_video("me", path, caption=msg.caption or "")
            os.remove(path)
            await message.reply("⌯⌲ 𝐯𝐢𝐝𝐞𝐨 𝐬𝐞𝐧𝐝𝐢𝐧𝐠")
        
        elif msg.document:
 
            path = await client.download_media(msg.document.file_id)
            await client.send_document("me", path, caption=msg.caption or "")
            os.remove(path)
            await message.reply("⌯⌲ 𝐝𝐨𝐜𝐮𝐦𝐞𝐧𝐭 𝐬𝐞𝐧𝐝𝐢𝐧𝐠")
        
        elif msg.voice:

            path = await client.download_media(msg.voice.file_id)
            await client.send_voice("me", path, caption=msg.caption or "")
            os.remove(path)
            await message.reply("⌯⌲ 𝐯𝐨𝐢𝐜𝐞 𝐬𝐞𝐧𝐝𝐢𝐧𝐠")
        
        else:
            await message.reply("⌯⌲ 𝐩𝐨𝐬𝐭 𝐧𝐨𝐭 𝐟𝐨𝐮𝐧𝐝")

    except Exception as e:
    	print("خطا")



def load_typing_state():
    if os.path.exists(TYPE_FILE):
        with open(TYPE_FILE, "r") as f:
            return json.load(f)
    return {"active": False}

def save_typing_state(state):
    with open(TYPE_FILE, "w") as f:
        json.dump(state, f)

typing_state = load_typing_state()


@Client.on_message(filters.me & filters.command("typinga", "."), group=166)
async def toggle_typing(_, message: Message):
    if len(message.command) < 2:
        await message.reply("⌯⌲ 𝐏𝐥𝐬 𝐒𝐞𝐧𝐝 .𝐭𝐲𝐩𝐢𝐧𝐠𝐚 𝐨𝐧 𝐨𝐫 𝐨𝐟𝐟")
        return
    mode = message.command[1].lower()
    if mode == "on":
        typing_state["active"] = True
        save_typing_state(typing_state)
        await message.reply("⌯⌲ 𝐓𝐲𝐩𝐢𝐧𝐠𝐚 𝐢𝐬 𝐨𝐧𝐥𝐢𝐧𝐞")
    elif mode == "off":
        typing_state["active"] = False
        save_typing_state(typing_state)
        await message.reply("⌯⌲ 𝐓𝐲𝐩𝐢𝐧𝐠𝐚 𝐢𝐬 𝐨𝐟𝐟𝐥𝐢𝐧𝐞")
    else:
        await message.reply("⌯⌲ 𝙊𝙣𝙡𝙮 𝙤𝙣 𝙤𝙧 𝙤𝙛𝙛")


@Client.on_message(filters.me & filters.text & ~filters.command("typinga", "."), group=167)
async def animate_typing(client, message: Message):
    if not typing_state.get("active"):
        return

    text = message.text
    if not text or text.startswith("."): 
        return

    try:
        display = ""
        for word in text.split():
            display += (word + " ")
            await asyncio.sleep(0.3)
            await message.edit_text(display)
    except Exception as e:
        print(f"[Typing Animation Error] {e}")


@Client.on_message(filters.me & filters.command(["danc", "رقص"], "."), group=168)
async def dancing_text(_, message: Message):
    frames = [
        "--(._.)~-",
        "-~(._.)--",
        "--(._.)~-",
        "--(._.)-~",
        "-~(._.)--",
        "~-(._.)--",
        "--(._.)~-",
        "-~(._.)--",
        "--(._.)~-",
        "-~(._.)--",
        "تمام",
    ]

    try:
        for frame in frames * 1: 
            await message.edit(frame)
            await asyncio.sleep(0.25)  
        await message.edit("End")
    except Exception as e:
        print(f"[Dance Error] {e}")



@Client.on_message(filters.me & filters.command("my", "."), group=169)
async def my_id_handler(client: Client, message: Message):
    try:
        me = await client.get_me()
        full_name = me.first_name or "NoName"
        user_id = me.id
        text = f"`[ {full_name} - {user_id} ]`"
        await message.reply(text)

    except Exception as e:
        await message.reply(f"EROR")


def load_text_data():
    if os.path.exists(TEXT_FILE):
        with open(TEXT_FILE, "r") as f:
            return json.load(f)
    return {"active": False, "emoji": ""}

def save_text_data(data):
    with open(TEXT_FILE, "w") as f:
        json.dump(data, f)

text_state = load_text_data()


@Client.on_message(filters.me & filters.command("texte", "."), group=170)
async def set_text_emoji(_, message: Message):
    global text_state

    if len(message.command) < 2:
        await message.reply("⌯⌲ 𝑷𝒍𝒔 𝒔𝒆𝒏𝒅 𝒕𝒆𝒙𝒕𝒆 𝒐𝒏 𝒐𝒓 𝒐𝒇𝒇")
        return

    arg = " ".join(message.command[1:]).strip().lower()

    if arg == "on":
        text_state["active"] = True
        save_text_data(text_state)
        await message.reply("⌯⌲ 𝒕𝒆𝒙𝒕𝒆 𝒊𝒔 𝒐𝒏𝒍𝒊𝒏𝒆")
    elif arg == "off":
        text_state["active"] = False
        save_text_data(text_state)
        await message.reply("⌯⌲ 𝒕𝒆𝒙𝒕𝒆 𝒊𝒔 𝒐𝒇𝒇𝒍𝒊𝒏𝒆")
    else:
        text_state["emoji"] = arg
        save_text_data(text_state)
        await message.reply(f"𝗘𝗺𝗼𝗷𝗶 𝗶𝘀 𝘀𝗲𝘁 : [ {arg} ]")


@Client.on_message(filters.me & filters.command("cleartext", "."), group=171)
async def clear_text_emoji(_, message: Message):
    global text_state
    text_state = {"active": False, "emoji": ""}
    save_text_data(text_state)
    await message.reply("⌯⌲ 𝗥𝗲𝘀𝘁𝗮𝗿𝘁 𝘀𝘂𝗰𝗰𝗲𝘀𝘀𝗳𝘂𝗹𝗹𝘆")


@Client.on_message(filters.me & filters.text & ~filters.command(["texte", "cleartext"], "."), group=172)
async def decorate_message(_, message: Message):
    if not text_state.get("active"):
        return

    emoji = text_state.get("emoji", "").strip()
    if not emoji:
        return

    try:
        new_text = f"{message.text} {emoji}"
        await message.edit_text(new_text)
    except Exception as e:
        print(f"[texte Error] {e}")


@Client.on_message(filters.me & filters.regex(r"^\.groupd"),group=173)
async def save_to_saved_messages(client, message):
    try:
        await message.delete()

        args = message.text.split(maxsplit=1)
        if len(args) > 1 and args[1].startswith("http"):
            url = args[1]
            file_name = "downloaded_file"

            r = requests.get(url, stream=True)
            ext = ""

            if "image" in r.headers.get("content-type", ""):
                ext = ".jpg"
            elif "video" in r.headers.get("content-type", ""):
                ext = ".mp4"
            elif "gif" in r.headers.get("content-type", ""):
                ext = ".gif"

            file_name += ext

            with open(file_name, "wb") as f:
                for chunk in r.iter_content(1024):
                    f.write(chunk)

            await client.send_document("me", file_name, caption="Saved from link")
            os.remove(file_name)
            return
        if not message.reply_to_message:
            await client.send_message("me", "⌯⌲ 𝙋𝙡𝙨 𝙧𝙚𝙥𝙡𝙮 𝙩𝙤 𝙢𝙚𝙨𝙨𝙖𝙜𝙚𝙨")
            return

        msg = message.reply_to_message

        if msg.media:
            path = await msg.download()
            caption = msg.caption or ""

            await client.send_document(
                "me",
                document=path,
                caption=caption
            )

            os.remove(path)

        else:
            await client.send_message("me", msg.text)

    except Exception as e:
        await client.send_message("me", f"Error: {e}")



@Client.on_message(filters.me & filters.reply & filters.regex(r"^\.textvoice$"), group=174)
async def voice_to_text(client: Client, message: Message):
    try:
        await message.delete()

        target = message.reply_to_message

        if not (target.voice or target.audio):
            await client.send_message(
                message.chat.id,
                "⌯⌲ 𝑷𝒍𝒔 𝒓𝒆𝒑𝒍𝒚 𝒕𝒐 𝒗𝒐𝒊𝒄𝒆 𝒐𝒓 𝒎𝒖𝒔𝒊𝒄",
                reply_to_message_id=target.id
            )
            return

        os.makedirs("voice_dl", exist_ok=True)
        file_path = await client.download_media(target, file_name="voice_dl/input.ogg")

        wav_path = "voice_dl/input.wav"
        os.system(f"ffmpeg -i {file_path} {wav_path} -y -loglevel quiet")

        recognizer = sr.Recognizer()

        with sr.AudioFile(wav_path) as source:
            audio_data = recognizer.record(source)

        text = recognizer.recognize_google(audio_data, language="fa-IR")

        await client.send_message(
            message.chat.id,
            f"⌯⌲ 𝑽𝒐𝒊𝒄𝒆 𝑻𝒆𝒙𝒕 : \n\n{text}",
            reply_to_message_id=target.id
        )
        os.remove(file_path)
        os.remove(wav_path)

    except Exception as e:
        await client.send_message(
            message.chat.id,
            f"ERROR",
            reply_to_message_id=message.reply_to_message.id
        )
        

def load_delete_state():
    default_state = {"pv": False, "group": False}
    if not os.path.exists(DELETE_STATE_FILE):
        with open(DELETE_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(default_state, f, ensure_ascii=False, indent=2)
        return default_state
    try:
        with open(DELETE_STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        with open(DELETE_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(default_state, f, ensure_ascii=False, indent=2)
        return default_state

def save_delete_state(state):
    with open(DELETE_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def load_delete_data():
    if not os.path.exists(DELETE_DATA_FILE):
        with open(DELETE_DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f, ensure_ascii=False, indent=2)
        return {}
    try:
        with open(DELETE_DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        with open(DELETE_DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f, ensure_ascii=False, indent=2)
        return {}

def save_delete_data(data):
    with open(DELETE_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@Client.on_message(filters.me & filters.regex(r"^\.pv_delete (on|off)$"), group=175)
async def toggle_pv_delete(client, message):
    mode = message.text.split()[1]
    state = load_delete_state()
    state["pv"] = (mode == "on")
    save_delete_state(state)
    await message.edit(
        "⌯⌲ 𝑷𝒗_𝒅𝒆𝒍𝒆𝒕𝒆 𝒊𝒔 𝑶𝒏𝒍𝒊𝒏𝒆" if mode == "on"
        else "⌯⌲ 𝑷𝒗_𝒅𝒆𝒍𝒆𝒕𝒆 𝒊𝒔 𝑶𝒇𝒇𝒍𝒊𝒏𝒆"
    )

@Client.on_message(filters.me & filters.regex(r"^\.group_delete (on|off)$"), group=176)
async def toggle_group_delete(client, message):
    mode = message.text.split()[1]
    state = load_delete_state()
    state["group"] = (mode == "on")
    save_delete_state(state)
    await message.edit(
        "⌯⌲ 𝑮𝒓𝒐𝒖𝒑_𝒅𝒆𝒍𝒆𝒕𝒆 𝒊𝒔 𝑶𝒏𝒍𝒊𝒏𝒆" if mode == "on"
        else "⌯⌲ 𝑮𝒓𝒐𝒖𝒑_𝒅𝒆𝒍𝒆𝒕𝒆 𝒊𝒔 𝑶𝒇𝒇𝒍𝒊𝒏𝒆"
    )


@Client.on_message(group=177)
async def save_messages(client, message):
    state = load_delete_state()
    if not (state.get("pv") or state.get("group")):
        return

    chat_type = str(message.chat.type)

    is_private = chat_type == "private" or message.chat.id == message.from_user.id
    is_group = chat_type in ["group", "supergroup"]

    if is_private and not state["pv"]:
        return
    if is_group and not state["group"]:
        return

    data = load_delete_data()

    if message.text:
        msg_text = message.text
    elif message.caption:
        msg_text = "Media Message\n\n" + message.caption
    else:
        msg_text = "مدیا"

    entry = {
        "chat_type": "private" if is_private else "group",
        "text": msg_text
    }

    if is_private:
        entry.update({
            "from_user_id": message.from_user.id if message.from_user else None,
            "from_user_name": (
                f"{message.from_user.first_name} {message.from_user.last_name or ''}".strip()
                if message.from_user else None
            ),
            "from_user_username": message.from_user.username if message.from_user else None,
        })
    else:  
        entry.update({
            "chat_id": message.chat.id,
            "chat_title": message.chat.title,
            "from_user_id": message.from_user.id if message.from_user else None,
            "from_user_name": (
                f"{message.from_user.first_name} {message.from_user.last_name or ''}".strip()
                if message.from_user else None
            ),
            "from_user_username": message.from_user.username if message.from_user else None,
        })

    data[str(message.id)] = entry
    save_delete_data(data)


@Client.on_deleted_messages(group=178)
async def detect_deleted(client, messages):
    state = load_delete_state()
    if not (state.get("pv") or state.get("group")):
        return

    data = load_delete_data()

    for msg in messages:
        msg_id = str(msg.id)
        if msg_id not in data:
            continue

        info = data[msg_id]
        chat_type = info.get("chat_type")
        text = info.get("text")
        deleted_time = datetime.now(IRAN_TZ).strftime("%H:%M:%S")

        if chat_type == "private" and not state["pv"]:
            del data[msg_id]
            continue
        if chat_type == "group" and not state["group"]:
            del data[msg_id]
            continue

        try:
            if chat_type == "private":
                msg_report = (
                    f" پیام حذف شد در PV:\n"
                    f" زمان حذف: {deleted_time}\n"
                    f" اسم: {info.get('from_user_name')}\n"
                    f" آیدی: {info.get('from_user_id')}\n"
                    f" متن: {text}"
                )
            else:
                username = f"@{info.get('from_user_username')}" if info.get('from_user_username') else "ندارد"
                msg_report = (
                    f" پیام حذف شد در گروه:\n"
                    f" زمان حذف: {deleted_time}\n"
                    f" نام گروه: {info.get('chat_title')}\n"
                    f" آیدی گروه: {info.get('chat_id')}\n"
                    f" نام کاربر: {info.get('from_user_name')}\n"
                    f" آیدی کاربر: {info.get('from_user_id')}\n"
                    f" یوزرنیم: {username}\n"
                    f" متن: {text}"
                )

            await client.send_message("me", msg_report)

        except Exception as e:
            print(f"Error sending deleted message: {e}")

        del data[msg_id]

    save_delete_data(data)
        



@Client.on_message(filters.me & filters.regex(r"^\.nerkh$"),group=179)
async def nerkh_handler(client, message: Message):
    try:
        url_currency = "https://rubigram.ir/api/currency.php"
        url_coin = "https://rubigram.ir/api/coin.php"
        url_gold = "https://rubigram.ir/api/gold.php"
        res_currency = requests.get(url_currency, timeout=10).json()
        res_coin = requests.get(url_coin, timeout=10).json()
        res_gold = requests.get(url_gold, timeout=10).json()
        TOP_10 = ["دلار","یورو","پوند انگلیس","درهم امارات","لیر ترکیه",
                  "فرانک سوئیس","دلار کانادا","دلار استرالیا","ین ژاپن (100 ین)","یوان چین"]
        def fmt(num):
            try:
                n = float(str(num).replace(",", ""))
                n = n / 10
                return f"{int(n):,}"
            except:
                return num
        arz = []
        for i in res_currency.get("response", []):
            name = i["name"]
            price = fmt(i["price"])
            if name in TOP_10:
                arz.append(f"• {name} : {price}")
        seke = []
        for i in res_coin.get("response", []):
            name = i["name"]
            price = fmt(i["price"])
            seke.append(f"• {name} : {price}")
        tala = []
        for i in res_gold.get("response", []):
            name = i["name"]
            price = fmt(i["price"])
            tala.append(f"• {name} : {price}")
        text = (
            "💱 **پول ها : **\n"
            + "\n".join(arz)
            + "\n\n🪙 **سکه‌ها**\n"
            + "\n".join(seke)
            + "\n\n✨ **طلا**\n"
            + "\n".join(tala)
        )
        await message.edit_text(text)

    except Exception as e:
        await message.edit_text(f"ERROR")

@Client.on_message(filters.text & active_filter,group=180)
def autoanwer(app, m:Message):
  text = m.text 
  a = json_read("data.json")
  if a["autoan"] == "on":
   if text in answer:
    num = answer.index(text)
    app.send_message(m.chat.id , javab[num], reply_to_message_id=m.id)
    sleep(9)
    num = 0
    
@Client.on_message((self_or_admin_filter | users) & active_filter & filters.text, group=181)
def updates(app: Client, m:Message):
 global api
 global enemy
 global love
 global mutey
 global lang
 global now
 text = m.text 

 json_database = json_read("data.json")
 if (json_database["boldmode"] == "on"):
  m.edit_text(f"**{text}**")
 elif (json_database["italicmode"] == "on"):
  m.edit_text(f"__{text}__")
 elif (json_database["codemode"] == "on"):
  m.edit_text(f"`{text}`")
 elif (json_database["underline"] == "on"):
  m.edit_text(f"<u>{text}</u>")
 elif (json_database["emojimode"] == "on"):
  m.edit_text(f"{text} {choice(ez_emoji)}")
 elif (json_database["strike"] == "on"):
  m.edit_text(f"~~{text}~~")
 elif (json_database["spoilermode"] == "on"):
  m.edit_text(f"||{text}||")
 elif (json_database["quotemode"] == "on"):
  m.edit_text(f"```{text}```")
 elif (json_database["mention"] == "on"):
  m.edit_text(f"<a href=tg://user?id={m.from_user.id}>{text}</a>")

 elif text.startswith(".pvlock"):
  if text.split()[1] == "on":
   json_database.update({"pvlock":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"Pv Lock is **ON**")
  if text.split()[1] == "off":
   json_database.update({"pvlock":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"Pv Lock is **OFF**")
  else:
   m.edit_text(f"ثبت شد")
  

 elif text.startswith(".clone"):
   try:
    if m.reply_to_message:
     userSelfp = m.reply_to_message.from_user.id
     b = app.invoke(functions.users.GetFullUser(id=app.resolve_peer(userSelfp)))
     kiri = app.get_users(m.reply_to_message.from_user.id)
     user_id_get = m.reply_to_message.from_user.id
    else:
     text = text.replace(" ","").replace(".clone","")
     user_id_get = app.get_users(text).id
     kiri = app.get_users(user_id_get)
     b = app.invoke(functions.users.GetFullUser(id=app.resolve_peer(user_id_get)))
    app.edit_message_text(m.chat.id , m.id , text=f"""
    **Cloner**
 `Firstname`⤳ (`{b.users[0].first_name if b.users[0].first_name else '--'}`)
`Lastname`⤳ (`{(b.users[0].last_name if b.users[0].last_name else '--')}`)
 `Bio`⤳ (`{(b.full_user.about if b.full_user.about else '--')}`)""")
    loudo = app.download_media(kiri.photo.big_file_id)
    app.set_profile_photo(photo=loudo)
    app.update_profile(first_name=b.users[0].first_name)
    app.update_profile(last_name=(b.users[0].last_name if b.users[0].last_name else ""))
    app.update_profile(bio=(b.full_user.about if b.full_user.about else ""))
    app.edit_message_text(m.chat.id , m.id , " Clone Successfully Completed")
    os.remove(loudo)
   except errors.exceptions.bad_request_400.UsernameNotOccupied: 
    app.send_message(m.chat.id , f" Username Not Valid ") 
   except Exception as er:
    m.edit_text(f" **ERROR** :\n(`{er}`)")

 elif text.startswith(".block"):
  app.block_user(m.reply_to_message.from_user.id if m.reply_to_message else text.split()[1])
  m.edit_text(f" {(m.reply_to_message.from_user.mention if m.reply_to_message else f'<a href=tg://user?id={app.get_users(text.split()[1]).id}>{app.get_users(text.split()[1]).first_name}</a>')} Blocked ") 

 elif text.startswith(".unblock"):
  app.unblock_user(m.reply_to_message.from_user.id if m.reply_to_message else text.split()[1])
  m.edit_text(f" {(m.reply_to_message.from_user.mention if m.reply_to_message else f'<a href=tg://user?id={app.get_users(text.split()[1]).id}>{app.get_users(text.split()[1]).first_name}</a>')} Unblocked ") 



 elif text.startswith(".setname"):
  try:
   kx = text.replace(".setname","")[1::]
   app.invoke(functions.account.UpdateProfile(first_name=kx))
   write("user.txt" , text.replace(".setname","")[1::])
   m.edit_text(f' Your Name ɪs Updated To [ `{kx}` ]')
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")
   
 elif text.startswith(".setlastname"):
  try:
   kx = text.replace(".setlastname","")[1::]
   app.invoke(functions.account.UpdateProfile(last_name=kx))
   m.edit_text(f' Your Lastname is Updated To [ `{kx}` ]')
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")
   
 elif text.startswith(".setbio"):
  try:
   kx = text.replace(".setbio","")[1::]
   app.invoke(functions.account.UpdateProfile(about=kx))
   write("userbio.txt" , text.replace(".setbio","")[1::])
   m.edit_text(f'𝐁𝐢𝐨 𝐔𝐩𝐝𝐚𝐭𝐞 ⤳[ `{kx}` ]')
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")


   


 elif text.startswith(".welcome_add"):
  write("welcome_add_text.txt" , text.replace(".welcome_add" , "")[1::])
  m.edit_text(f" Successfully Added To Welcome Message")
 
 elif text.startswith("تنظیم خوشامد"):
  write("welcome_add_text.txt" , text.replace("تنظیم خوشامد" , "")[1::])
  m.edit_text(f" Successfully Added To Welcome Message")
  
 elif text.startswith(".welcome_reset"):
  write("welcome_add_text.txt" , "")
  m.edit_text(f" Successfully Welcome Message Reset")

 elif text.startswith(".welcome_show"):
  m.edit_text(read("welcome_add_text.txt"))


 elif text.startswith(".getip"):
  try:
   HOSTNAME = m.reply_to_message.text if m.reply_to_message else text.split()[1]
   app.edit_message_text(m.chat.id, m.id, f' The [`{HOSTNAME}`] iP address is [`{gethostbyname(HOSTNAME)}`]')
  except:
   app.edit_message_text(m.chat.id, m.id, f' The `{HOSTNAME}` Not valid !!')
   
 elif text.startswith(".whoisip"):
  try:
   HOSTIP = m.reply_to_message.text if m.reply_to_message else text.split()[1]
   source = location(ip=HOSTIP, key=None)
   app.edit_message_text(m.chat.id, m.id, f"""
 `iP` ⤳  (`{source["ip"]}`)
 `City` ⤳  (`{source["city"]}`)
 `Region` ⤳  (`{source["region"]}`)
 `Country` ⤳  (`{source["country"]}`)\n(`{source["country_name"]}`)
 `Area Code` ⤳  (`{source["country_calling_code"]}`)
 `Language` ⤳  (`{source["languages"]}`)
 `Owner` ⤳  (`{source["org"]}`)""")
  except:
   app.edit_message_text(m.chat.id, m.id, f' The `{HOSTIP}` Not valid !!')

 elif text.startswith(".firstcomment"):
  try:
   if text.split()[1] == "on":
    json_database.update({"firstcom":"on"})
    write("data.json", json.dumps(json_database))
    m.edit_text(f" First comment is **ON**")
   elif text.split()[1] == "off":
    json_database.update({"firstcom":"off"})
    write("data.json", json.dumps(json_database))
    m.edit_text(f" First comment is **OFF**")
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")

 elif text.startswith(".antich"):
  try:
   write("anti_del_chat.txt" , text.split()[1])
   m.edit_text(f"֍ 𝗢𝗸 :)\nChat ID: `{text.split()[1]}`") 
  except Exception as er:
   m.edit_text(f"├ • `ERROR` ⤳\n(`{er}`)") 

 elif text.startswith(".mention"):
  if m.reply_to_message:
   try:
    m.edit_text(f"{m.reply_to_message.from_user.mention}") 
   except:
    m.edit_text(f" ʀᴇsᴜʟᴛs [ `ᴇʀʀᴏʀ` ] ")
  else:
   try:
    m.edit_text(f"<a href=tg://user?id={app.get_users(text.split()[1]).id}>{app.get_users(text.split()[1]).first_name}</a>") 
   except:
    m.edit_text(f" ʀᴇsᴜʟᴛs [ `ᴇʀʀᴏʀ` ] ")

 elif text == ".dl":
  try:
   down = app.download_media(m.reply_to_message)
   if m.reply_to_message.caption:
    caption=m.reply_to_message.caption
   else:
    caption=""
   app.send_document(m.chat.id , down , caption=caption)
   os.remove(down)
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")

 elif text == ".sv":
  try:
   down = app.download_media(m.reply_to_message)
   app.send_document("me" , down , caption="ذخیره شد (:")
   os.remove(down)
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")
   


 elif text == ".tp":
  try:
    down = app.download_media(m.reply_to_message)
    if down == None:
     m.edit_text(f"**ERROR!**\n\n__Please Reply To A Sticker__")
    else:
     os.rename(down ,'sticker.jpg')
     app.send_photo(m.chat.id , f"sticker.jpg" ,caption="**Sticker** To **Picture** ", reply_to_message_id=m.id)
     os.remove(f"sticker.jpg")
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")

 elif text == ".ts":
  try:
    down = app.download_media(m.reply_to_message)
    if down == None:
     m.edit_text(f"**ERROR!**\n\n__Please Reply To A Photo__")
    else:
     os.rename(down ,'sticker.webp')
     app.send_sticker(m.chat.id , f"sticker.webp" , reply_to_message_id=m.id)
     os.remove(f"sticker.webp")
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")

 elif text == ".tg":
  try:
    down = app.download_media(m.reply_to_message)
    if down == None:
     m.edit_text(f"**ERROR!**\n\n__Please Reply To A Photo__")
    else:
     os.rename(down ,'animation.gif')
     app.send_animation(m.chat.id , f"animation.gif" , reply_to_message_id=m.id)
     os.remove(f"animation.gif")
  except Exception as er:
   m.edit_text(f"**ERROR** :\n(`{er}`)")



 elif text.startswith(".sticker"):
  try:
   im = Image.open(GET(f"http://www.flamingtext.com/net-fu/proxy_form.cgi?imageoutput=true&script=colgate-logo&&text={text.replace('.sticker' , '')[1::]}&fontsize=100", stream=True).raw) 
   im.save('sticker.png')
   os.rename('sticker.png' ,'sticker.webp')
   app.send_sticker(m.chat.id , f"sticker.webp" , reply_to_message_id=m.id)
   os.remove(f"sticker.webp")
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")   



 elif m.text == ".get_message":
  if m.reply_to_message:
   app.send_message(m.chat.id , m.reply_to_message, reply_to_message_id=m.id)
  else:
   app.send_message(m.chat.id , m, reply_to_message_id=m.id)
 
 elif m.text == ".time":
  try:
    for i in range(0,10):
      kir = datetime.now(timezone("Asia/Tehran")).strftime("%H:%M:%S")
      app.edit_message_text(m.chat.id , m.id , f"𝐓𝐢𝐦𝐞 𝐍𝐨𝐰 : `{kir}`")
      sleep(1)
  except Exception as er:
   m.edit_text(er)
 

 elif text.startswith(".send_coment"):
   t = text.replace(".send_coment", "")[1::]
   sending_text = (read("send_time_text.txt") if read("send_time_text.txt") != None else ".")
   app.delete_messages(m.chat.id , m.id)
   app.send_message("me" , f" I Will Send [`{sending_text}`] at {t} Comment \n\n__In This Chat:__ [`{m.chat.id}`] ")
   chait = m.reply_to_message.chat.id
   mesig = m.reply_to_message
   while True:
      count = app.get_discussion_replies_count(chait, mesig.id)
      sleep(0.1)
      if int(count) >= (int(t) - 1):
        app.send_message(m.chat.id , sending_text, reply_to_message_id=(mesig.id if mesig else m.id))
        break

 elif text.startswith(".coment_text"):
   if m.reply_to_message.text:
     fileud = m.reply_to_message.text
     write("send_time_text.txt" , fileud)
     m.edit_text(f" The Message Of [ `.send_coment` ] is {fileud}")
   else:
     m.edit_text(f" Please Reply To A Text Message")
   



 elif text == ".ping":
  try:
    up_a = (strftime('%H:%M:%S', gmtime(uptime())))
    svmem = virtual_memory()
    app.edit_message_text(m.chat.id , m.id , f"""
    **وضعیت سلف**
    
 `֍ 𝐔𝐬𝐞𝐫 𝐍𝐚𝐦𝐞 ` ⤳ ( `{app.get_me().first_name}` )
 `֍ 𝐔𝐩𝐭𝐢𝐦𝐞` ⤳ (`{up_a}`)
 `֍ 𝐑𝐚𝐦 𝐔𝐬𝐚𝐠𝐞` ⤳ (`{get_size(svmem.used)}`)
 `֍ 𝐏𝐲𝐭𝐡𝐨𝐧 𝐕𝐞𝐫𝐬𝐢𝐨𝐧` ⤳ (`{python_version()}`)
 `֍ 𝐒𝐨𝐮𝐫𝐜𝐞 𝐕𝐞𝐫𝐬𝐢𝐨𝐧` ⤳ (`{Src_vrsion}`) 
 `֍ 𝐏𝐢𝐧𝐠` ⤳ 0.83 𝐦𝐬
 `֍ 𝐋𝐢𝐛𝐫𝐚𝐫𝐲` ⤳ (`𝐏𝐲𝐫𝐨𝐠𝐫𝐚𝐦`)""")
  except Exception as er:
   m.edit_text(er)

 elif text == ".cpu":
  try:
    cpufreq = cpu_freq()
    app.edit_message_text(m.chat.id , m.id , f"""
 `֍ 𝐏𝐡𝐲𝐬𝐢𝐜𝐚𝐥 𝐂𝐨𝐫𝐞𝐬` ⤳  (`{cpu_count(logical=False)}`)
 `֍ 𝐓𝐨𝐭𝐚𝐥 𝐂𝐨𝐫𝐞𝐬` ⤳  (`{cpu_count(logical=True)}`)
 `֍ 𝐌𝐚𝐱 𝐅𝐫𝐞𝐪𝐮𝐞𝐧𝐜𝐲` ⤳  (`{cpufreq.max:.2f}Mhz`)
 `֍ 𝐌𝐢𝐧 𝐅𝐫𝐞𝐪𝐮𝐞𝐧𝐜𝐲` ⤳  (`{cpufreq.min:.2f}Mhz`)
 `֍ 𝐂𝐮𝐭𝐭𝐞𝐧𝐭 𝐅𝐫𝐞𝐪𝐮𝐞𝐧𝐜𝐲` ⤳  (`{cpufreq.current:.2f}Mhz`)
 `֍ 𝐂𝐏𝐔 𝐔𝐬𝐚𝐠𝐞` ⤳  (`{cpu_percent()}%`)""")
  except Exception as er: 
   m.edit_text(er)

 elif text == ".memory":
  try:
    svmem = virtual_memory()
    app.edit_message_text(m.chat.id , m.id , f"""
 `֍ 𝐓𝐨𝐭𝐚𝐥` ⤳ (`{get_size(svmem.total)}`)
 `֍ 𝐀𝐯𝐚𝐢𝐥𝐚𝐛𝐥𝐞` ⤳ (`{get_size(svmem.available)}`)
 `֍ 𝐔𝐬𝐞𝐝` ⤳ (`{get_size(svmem.used)}`)
 `֍ 𝐏𝐞𝐫𝐜𝐞𝐧𝐭𝐚𝐠𝐞` ⤳ (`{svmem.percent}%`)""")
  except Exception as er:
   m.edit_text(er)

 elif text == ".system-inf":
  try:
    kirithokhmi = uname()
    app.edit_message_text(m.chat.id , m.id , f"""
 `֍ 𝐒𝐲𝐬𝐭𝐞𝐦` ⤳ (`{kirithokhmi.system}`)
 `֍ 𝐍𝐚𝐦𝐞` ⤳ (`{kirithokhmi.node}`)
 `֍ 𝐑𝐞𝐥𝐞𝐚𝐬𝐞` ⤳ (`{kirithokhmi.release}`)
 `֍ 𝐕𝐞𝐫𝐬𝐢𝐨𝐧` ⤳ (`{kirithokhmi.version}`)
 `֍ 𝐌𝐚𝐜𝐡𝐢𝐧𝐞` ⤳ (`{kirithokhmi.machine}`) `֍𝐏𝐫𝐨𝐜𝐞𝐬𝐬𝐨𝐫` ⤳ (`{kirithokhmi.processor}`)""") 
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".voice"):
  try:
   audio = gTTS(text=text.replace(".voice","")[1::] , lang='en')
   audio.save("voice.ogg")
   app.send_audio(m.chat.id , "voice.ogg", caption="֍𝐄𝐧𝐠𝐥𝐢𝐬𝐡 𝐋𝐚𝐧𝐠")
   os.remove(f"voice.ogg")
  
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")  

 elif text.startswith(".crush"):
  try:
    audio6 = gTTS(text=text.replace(".crush","")[1::] , lang='zh-CN')
    audio6.save("voice6.ogg")
    app.send_audio(m.chat.id , "voice6.ogg")
    app.delete_messages(m.chat.id , m.id)
    os.remove(f"voice6.ogg")
  except Exception as er:
    m.edit_text(f" **ERROR** :\n(`{er}`)")  

 elif text == ".know" or text == "know":
  try:
    url = f"https://one-api.ir/danestani/?token=x"
    response = requests.get(url)
    html_output = response.text
    mmm1=json.loads(html_output)
    image = mmm1["result"]
    mmm2=json.dumps(image)
    mmm3=json.loads(mmm2)
    Content=mmm3["Content"]
    msg=f"**DANESTANI**\n`{Content}`\n**DANESTANI**"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)

 elif text == ".quote" or text == "quote":
  try:
    url = f"https://one-api.ir/sokhan/?token=x&action=random"
    response = requests.get(url)
    html_output = response.text
    mm1=json.loads(html_output)
    image = mm1["result"]
    mm2=json.dumps(image)
    mm3=json.loads(mm2)
    quote=mm3["text"]
    author=mm3["author"]
    msg=f"**QUOTE**\n`{quote}`\n**Author**: `{author}`\n**QUOTE**"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)

 elif text.startswith(".gif "):
  try:
    text=text.replace('.gif ','')
    gif(text)
    app.send_animation(m.chat.id, "proxy_form.gif", f"**گیف شما آماده شد** \nگیف درخواستی : `{text}`", reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)



 elif text.startswith(".crypto "):
  try:
    text=text.replace('.crypto ','')
    url = f"https://apiv2.nobitex.ir/market/stats?srcCurrency={text}&dstCurrency=irt,usdt"
    text = f"{text}-irt"
    response = requests.get(url)
    html_output = response.text
    mm1=json.loads(html_output)
    image = mm1["stats"][text]
    buy  = image['bestBuy']
    sell = image['bestSell']
    sood = image['dayChange']
    msg=f"\n Name= **{text}** \n __خرید__ : **{buy}** ریال\nفروش : **{sell}** ریال\nتغییر قیمت : **{sood}** درصد\n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)

    
 elif text.startswith(".ip "):
  try:
    text = text.replace('.ip ', '')
    url = f"http://ip-api.com/json/{text}"
    response = requests.get(url)
    data = response.json()
    location = f"**Query**: {text}\n**Country**: {data['country']}\n**Country_Code**: {data['countryCode']}\n**Region**: {data['region']}\n**RegionName**: {data['regionName']}\n**zip**: {data['zip']}\n**timezone**: {data['timezone']}\n**isp**: {data['isp']}\n**org**: {data['org']}\n**as**: {data['as']}\n**IP**: {data['query']}\n**City**: {data['city']}\n**Latitude**: {data['lat']}\n**Longitude**: {data['lon']}"
    app.send_message(m.chat.id, location, reply_to_message_id=m.id)
  except Exception as e:
    app.send_message(m.chat.id, f"خطایی رخ داد. لطفا دوباره تلاش کنید.\n{e}", reply_to_message_id=m.id)
  


 elif text == ".cryptolist":
  try:
    msg="** CRYPTO LIST(لیست نام ارزها)\nnrls, btc, eth, ltc, usdt, xrp, bch, bnb, eos, xlm, etc, trx, pmn, doge, uni, dai, link, dot, aave, ada,shib, ftm, matic, axs, mana, sand, avax, mkr, gmt, usdc\nاز دستور .crypto name اطلاعات کامل هر ارز دیجیتال را دریافت کنید.**"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)


 elif text.startswith(".name "):
  try:
    text=text.replace('.name ','')
    url = f"https://one-api.ir/dictionary/?token=x&action=names&q={text}"
    response = requests.get(url)
    html_output = response.text
    ms=json.loads(html_output)
    image = ms["result"]
    img=image[0]
    mm=json.dumps(img)
    mm1=json.loads(mm)
    name=mm1["name"]
    pronun=mm1["pronun"]
    gender=mm1["gender"]
    means=mm1["means"]
    num=mm1["id"]
    msg=f"\n\n __Name__ = **{name}** \n __Pronun__ : **{pronun}** \n__Gender__ : **{gender}** \n__Means__= **{means}** \n ID : {num}\n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)

 elif text.startswith(".oqat "):
  try:
    text=text.replace('.oqat ','')
    url = f"https://api.codebazan.ir/owghat/?city={text}"
    response = requests.get(url)
    html_output = response.text
    ms=json.loads(html_output)
    image = ms["Result"]
    img=image[0]
    mm=json.dumps(img)
    mm1=json.loads(mm)
    shahr=mm1["shahr"]
    tarikh=mm1["tarikh"]
    azansobh=mm1["azansobh"]
    toloaftab=mm1["toloaftab"]
    azanzohr=mm1["azanzohr"]
    ghorubaftab=mm1["ghorubaftab"]
    azanmaghreb=mm1["azanmaghreb"]
    nimeshab=mm1["nimeshab"]
    msg=f"اوغات شرعي شهر {shahr} عبارت است از \nتاريخ امروز : {tarikh} \nاذان صبح : {azansobh} \nطلوع آفتاب : {toloaftab} \nاذان ظهر : {azanzohr} \nغروب آفتاب : {ghorubaftab} \n اذان مغرب : {azanmaghreb} \nنيمه شب شرعي : {nimeshab} \nاحتياط دودقيقه اي بهتر است رعايت شود"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)

 elif text.startswith(".p "):
  try:
    text=text.replace('.p ','')  
    url = f"http://api.codebazan.ir/ping/?url={text}"
    response = requests.get(url)
    html_output = response.text
    msg=f"\n __URL__ = **{text}** \n __Ping__ = **{html_output}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)

 elif text.startswith(".pass "):
  try:
    text=text.replace('.pass ','')  
    url = f'http://api.codebazan.ir/password/?length={text}'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n __PASSWORD IS READY__ = **{html_output}** \n __Length__ = **{text}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)

 elif text.startswith(".morset "):
  try:
    text=text.replace('.morset ','')  
    url = f'http://api.codebazan.ir/mourse/?lang=en&text={text}'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n Morset code = **{html_output}** \n YOUR TEXT = **{text}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)
    

 elif text.startswith(".unmorset "):
  try:
    text=text.replace('.unmorset ','')  
    url = f'http://api.codebazan.ir/mourse/?lang=en&mourse={text}'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n UNMorset code = **{html_output}** \n YOUR Morset= **{text}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)
    



 elif text == "امروز" or text == ".date":
  try:
    url = f"https://api.codebazan.ir/owghat/?city=تهران"
    response = requests.get(url)
    html_output = response.text
    ms=json.loads(html_output)
    image = ms["Result"]
    img=image[0]
    mm=json.dumps(img)
    mm1=json.loads(mm)
    tarikh=mm1["tarikh"]
    msg=f"تاريخ امروز : {tarikh}"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)
  except Exception as er:
    app.send_message(m.chat.id ,f"خطايي رخ داد لطفا دوباره تلاش کنيد \n {er}", reply_to_message_id=m.id)

 elif text == ("id"):
    dd="ايدي عددي شما : "+str(m.from_user.id)
    app.send_message(m.chat.id ,dd,reply_to_message_id=m.id)

 elif text == ".cook" or text=="پخت و پز":
    url = f'http://domain.ir/api/cook.php'
    response = requests.get(url)
    html_output = response.text
    app.send_message(m.chat.id ,html_output, reply_to_message_id=m.id)

 elif text == ".bio" or text=="bio":
    url = f'https://api.codebazan.ir/bio'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n **{html_output}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)

 elif text == ".memo" or text=="خاطره":
    url = f'http://api.codebazan.ir/jok/khatere'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n **{html_output}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)

 elif text == ".pnp" or text=="pnp":
    url = f'http://api.codebazan.ir/jok/pa-na-pa/'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n **{html_output}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)

 elif text == ".alaki" or text=="الکی":
    url = f'http://api.codebazan.ir/jok/alaki-masalan'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n **{html_output}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)



 elif text == ".dastan" or text=="داستان":
    url = f'http://api.codebazan.ir/dastan/'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n **{html_output}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)

 elif text == ".dlg" or text=="دیالوگ":
    url = f'http://api.codebazan.ir/dialog/'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n **{html_output}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)

 elif text == ".rname" or text=="اسم رندوم":
    url = f'https://api.codebazan.ir/name/?type=json'
    response = requests.get(url)
    html_output = response.text
    msg=f"\n __Your Random Name__ = **{html_output}** \n"
    app.send_message(m.chat.id ,msg, reply_to_message_id=m.id)


 elif text.startswith(".pic"):
  try:
    text=text.replace('.pic ','')
    wait = m.reply("Wait Please..")
    result = app.get_inline_bot_results("pic", text)
    if result.results:
        photo_result = result.results[0]
        gett = app.send_inline_bot_result("me", result.query_id, photo_result.id)
        image1 = app.get_messages("me", gett.updates[0].id)
        if image1.photo:
            file_path = app.download_media(image1.photo)
            wait.edit("**Downloaded**")
            app.delete_messages("me", gett.updates[0].id)
            m.reply_photo(file_path, caption=f"**{text}**")
            os.remove(file_path)
        else:
            wait.edit("No Photo found.")
            app.delete_messages("me", gett.updates[0].id)
    else:
        wait.edit("No photo found.")
    wait.delete()
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)") 


 elif text.startswith(".spam"):
  try:
   if x := (findall(".spam \d+",text)[0]):
     ui = findall("\d+",x)[0]
     sts = findall("\d+\s+.+",text)[0].replace(ui,"")
   for i in range(0,int(ui)):
    app.send_message(m.chat.id , sts)
  except Exception as er:
   m.edit_text(er)
 elif text.startswith("اسپمshs"):
  try:
   if x := (findall("اسپم \d+",text)[0]):
     ui = findall("\d+",x)[0]
     sts = findall("\d+\s+.+",text)[0].replace(ui,"")
   for i in range(0,int(ui)):
    app.send_message(m.chat.id , sts)
  except Exception as er:
   m.edit_text(er)
   
 elif text.startswith(".spm"):
  try:
   if x := (findall(".spm \d+",text)[0]):
     ui = findall("\d+",x)[0]
     sts = findall("\d+\s+.+",text)[0].replace(ui,"")
   for i in range(0,int(ui)):
    if m.reply_to_message:
     app.send_message(m.chat.id , sts, reply_to_message_id=m.id)
    else:
     m.edit_text("**Please Reply**")
  except Exception as er:
   m.edit_text(er)
 elif text.startswith("ادیت اسپم"):
  try:
   if x := (findall("ادیت اسپم \d+",text)[0]):
     ui = findall("\d+",x)[0]
     sts = findall("\d+\s+.+",text)[0].replace(ui,"")
   for i in range(0,int(ui)):
    if m.reply_to_message:
     app.send_message(m.chat.id , sts, reply_to_message_id=m.id)
    else:
     m.edit_text("**Please Reply**")
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".py"):
  try:
   code = (m.reply_to_message.text if m.reply_to_message else text.replace('.py' , '')[1::])
   app.edit_message_text(m.chat.id ,m.id ,f"__Wait__\n\n**Code** :\n`{code}`")
   rund_c = run_codi(lang="python3" , code=code)
   app.send_message(m.chat.id , rund_c , reply_to_message_id=m.id )
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".kotlin"):
  try:
   code = (m.reply_to_message.text if m.reply_to_message else text.replace('.kotlin' , '')[1::])
   app.edit_message_text(m.chat.id ,m.id ,f"__Wait__\n\n**Code** :\n`{code}`")
   rund_c = run_codi(lang="kotlin" , code=code)
   app.send_message(m.chat.id , rund_c , reply_to_message_id=m.id )
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".js"):
  try:
   code = (m.reply_to_message.text if m.reply_to_message else text.replace('.js' , '')[1::])
   app.edit_message_text(m.chat.id ,m.id ,f"__Wait__\n\n**Code** :\n`{code}`")
   rund_c = run_codi(lang="javascript" , code=code)
   app.send_message(m.chat.id , rund_c , reply_to_message_id=m.id )
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".php"):
  try:
   code = (m.reply_to_message.text if m.reply_to_message else text.replace('.php' , '')[1::])
   app.edit_message_text(m.chat.id ,m.id ,f"__Wait__\n\n**Code** :\n`{code}`")
   rund_c = run_codi(lang="php" , code=code)
   app.send_message(m.chat.id , rund_c , reply_to_message_id=m.id )
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".lua"):
  try:
   code = (m.reply_to_message.text if m.reply_to_message else text.replace('.lua' , '')[1::])
   app.edit_message_text(m.chat.id ,m.id ,f"__Wait__\n\n**Code** :\n`{code}`")
   rund_c = run_codi(lang="lua" , code=code)
   app.send_message(m.chat.id , rund_c , reply_to_message_id=m.id )
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".go"):
  try:
   code = (m.reply_to_message.text if m.reply_to_message else text.replace('.go' , '')[1::])
   app.edit_message_text(m.chat.id ,m.id ,f"__Wait__\n\n**Code** :\n`{code}`")
   rund_c = run_codi(lang="go" , code=code)
   app.send_message(m.chat.id , rund_c , reply_to_message_id=m.id )
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".java"):
  try:
   code = (m.reply_to_message.text if m.reply_to_message else text.replace('.java' , '')[1::])
   app.edit_message_text(m.chat.id ,m.id ,f"__Wait__\n\n**Code** :\n`{code}`")
   rund_c = run_codi(lang="java" , code=code)
   app.send_message(m.chat.id , rund_c , reply_to_message_id=m.id )
  except Exception as er:
   m.edit_text(er)



        
 elif m.text == ".carbon":
  try:
    code = (m.reply_to_message.text if m.reply_to_message else text.replace('.carbon' , '')[1::])
    app.edit_message_text(m.chat.id ,m.id ,f"__Making Screenshot from Your Code...__\n\n**Code** :\n`{code}`")
    params = {'code': code,"paddingVertical": "56px","paddingHorizontal": "57px","backgroundImage": None,"backgroundImageSelection": None,"backgroundMode": "color","backgroundColor": "rgba(0, 255, 160, 1)","dropShadow": True,"dropShadowOffsetY": "9px","dropShadowBlurRadius": "12px","theme": "Dracula","language": "auto","fontFamily": "Hack","fontSize": "18px","lineHeight": "250%","windowControls": True,"widthAdjustment": True,"lineNumbers": True,"firstLineNumber": 1,"exportSize": "2x","watermark": False,"squaredImage": False,"hiddenCharacters": True,"width": 680}
    snippet(params)
    app.send_photo(m.chat.id , f"i.png" , caption=f":)" , reply_to_message_id=m.id)
    os.remove(f"i.png")
  except Exception as er:
   m.edit_text(er)

 elif text.startswith(".exec"):
  try:
   m.edit_text(f"""**INPUT**\n`{text}`\n\n**OUTPUT**\nWait ...""")
   codeOut = StringIO()
   sys.stdout = codeOut
   exec(str(text.replace(".exec ","")))
   sys.stdout = sys.__stdout__
   results = codeOut.getvalue().strip()
   bic = True if results.strip() != '' else False
   if len(results) >= 3800:
     write("results.txt",str(results))
     m.edit_text(f"""**INPUT**\n`{text}`\n\n**OUTPUT**\n In File👇👹""")
     m.reply_document("results.txt")
     os.remove("results.txt")
   else:
     m.edit_text(f"""**INPUT**\n`{text}`\n\n**OUTPUT**\n`{results if bic == True else 'Successful'}`""")
   codeOut.close()
  except Exception as er:
   app.send_message(m.chat.id , f"❖ **ERROR** :\n(`{er}`)")

 elif text == ".ocr":
  try:
    if m.reply_to_message.photo:
      m.edit_text("لطفا کمی صبر کنید . . .")
      app.send_photo("@oneGooglebot",m.reply_to_message.photo.file_id,caption="")
      sleep(8)
      a = app.get_chat_history("@oneGooglebot", limit=1)
      a = next(a)
      text = a.text;text = text.replace("💭 OCR detected:","")
      m.edit_text("**OCR** __Detected Successfully :)__")
      m.reply(f"**OCR Result:**`{text}`",quote=True)
    else:
      m.edit_text("**Please Reply to a Photo**")
  except Exception as er:
   app.send_message(m.chat.id , f" **خطا** :\n(`{er}`)")

 elif text.startswith(".delete"):
   mmd = app.get_chat_member(m.chat.id, "me")
   rasi = dast_del(text=mmd)
   if rasi:
     try:
       reu = int(text.replace(".delete",""))
       if type(reu) == int:
         kalc = 0
         for m in app.get_chat_history(m.chat.id):
            if reu != kalc:
              m.delete(revoke=True)
              kalc += 1
            else:
              break
         m.reply(f"`{kalc}` **Messages Successfully Deleted !**", quote=False)
       else:
         m.reply(" Please Enter a Number")
     except Exception as er:
       app.send_message(m.chat.id , f"**ERROR** :\n(`{er}`)")
   else:
     m.reply("You Dont Have Delete message Permission")

 elif text.startswith(".file_info"):
  getcontext().prec = 3
  try:
   if m.reply_to_message.document: #فایل
     m.edit_text(f""" ֍Name ⤳ (`{m.reply_to_message.document.file_name}`)
֍Type ⤳ (`{m.reply_to_message.document.mime_type}`)
֍File Size ⤳ (`{Decimal(int(m.reply_to_message.document.file_size))/Decimal(1024)/Decimal(1024)}ᴍʙ`)
 ֍Date ⤳ (`{m.reply_to_message.document.date}`)
֍File iD ⤳ (`{m.reply_to_message.document.file_id}`)""")
   elif m.reply_to_message.photo: #عکس
     m.edit_text(f"""֍Size ⤳ (`{m.reply_to_message.photo.width}×{m.reply_to_message.photo.height}`)
 ֍File Size ⤳ (`{Decimal(int(m.reply_to_message.photo.file_size))/Decimal(1024)/Decimal(1024)}ᴍʙ`)
֍Date ⤳ (`{m.reply_to_message.photo.date}`)
֍ File iD ⤳ (`{m.reply_to_message.photo.file_id}`)""")
   elif m.reply_to_message.video: #ویدیو
     m.edit_text(f"""֍Type ⤳ (`{m.reply_to_message.video.mime_type}`)
֍Size ⤳ (`{m.reply_to_message.video.width}×{m.reply_to_message.video.height}`)
֍ Duration ⤳ (`{m.reply_to_message.video.duration}s`)
֍ File Size ⤳ (`{Decimal(int(m.reply_to_message.video.file_size))/Decimal(1024)/Decimal(1024)}ᴍʙ`)
֍ Date ⤳ (`{m.reply_to_message.video.date}`)
֍ Support Streaming ⤳ (`{m.reply_to_message.video.supports_streaming}`)
֍ File iD ⤳ (`{m.reply_to_message.video.file_id}`)""")
   elif m.reply_to_message.animation: #گیف
     m.edit_text(f"""֍Size ⤳ (`{m.reply_to_message.animation.width}×{m.reply_to_message.animation.height}`)
֍ Type ⤳ (`{m.reply_to_message.animation.mime_type}`)
֍ File Size ⤳ (`{Decimal(int(m.reply_to_message.animation.file_size))/Decimal(1024)/Decimal(1024)}ᴍʙ`)
֍ Duration ⤳ (`{m.reply_to_message.animation.duration}s`)
֍Date ⤳ (`{m.reply_to_message.animation.date}`)
֍ File iD ⤳ (`{m.reply_to_message.animation.file_id}`)""")
   elif m.reply_to_message.sticker: #استیکر
     m.edit_text(f"""֍Size ⤳ (`{m.reply_to_message.sticker.width}×{m.reply_to_message.sticker.height}`)
֍Name ⤳ (`{m.reply_to_message.sticker.file_name}`)
֍ Type ⤳ (`{m.reply_to_message.sticker.mime_type}`)
֍ File Size ⤳ (`{Decimal(int(m.reply_to_message.sticker.file_size))/Decimal(1024)/Decimal(1024)}ᴍʙ`)
֍ Emoji ⤳ (`{m.reply_to_message.sticker.emoji}`)
֍ Is Animated ⤳ (`{m.reply_to_message.sticker.is_animated}`)
֍ Is Video ⤳ (`{m.reply_to_message.sticker.is_video}`)
֍ Sticker Set ⤳ (`{"https://t.me/addstickers/"+m.reply_to_message.sticker.set_name if m.reply_to_message.sticker.set_name else "--"}`)
֍ Date ⤳ (`{m.reply_to_message.sticker.date}`)
֍ File iD ⤳ (`{m.reply_to_message.sticker.file_id}`)""")
   elif m.reply_to_message.voice: #ویس
     m.edit_text(f""" ֍Type ⤳ (`{m.reply_to_message.voice.mime_type}`)
֍ File Size ⤳ (`{Decimal(int(m.reply_to_message.voice.file_size))/Decimal(1024)/Decimal(1024)}ᴍʙ`)
֍ Duration ⤳ (`{m.reply_to_message.voice.duration}s`)
֍ Date ⤳ (`{m.reply_to_message.voice.date}`)
֍File iD ⤳ (`{m.reply_to_message.voice.file_id}`)""")
   elif m.reply_to_message.audio: #موزیک
     m.edit_text(f""" ֍Title ⤳ (`{m.reply_to_message.audio.title}`)
֍ Performer ⤳ (`{m.reply_to_message.audio.performer}`)
֍ Type ⤳ (`{m.reply_to_message.audio.mime_type}`)
֍File Name ⤳ (`{m.reply_to_message.audio.file_name}`)
֍ File Size ⤳ (`{Decimal(int(m.reply_to_message.audio.file_size))/Decimal(1024)/Decimal(1024)}ᴍʙ`)
֍ Duration ⤳ (`{m.reply_to_message.audio.duration}s`)
֍ Date ⤳ (`{m.reply_to_message.audio.date}`)
֍ File iD ⤳ (`{m.reply_to_message.audio.file_id}`)""")
   elif m.reply_to_message.text: #متن
     m.edit_text(f"**Please Reply To A Media/file**")
  except Exception as er:
   m.edit_text(er)

 elif text.startswith((".first_message","تنظیم کامنت اول")):
  try:
   if m.reply_to_message.animation: 
     write("firstcommentmsg.txt",f"animation:{m.reply_to_message.animation.file_id}")
     m.reply("**Gif** Successfully Saved")
   elif m.reply_to_message.sticker: #استیکر
     write("firstcommentmsg.txt",f"sticker:{m.reply_to_message.sticker.file_id}")
     m.reply("**Sticker** Successfully Saved")
   elif m.reply_to_message.text: #متن
     write("firstcommentmsg.txt",f"text:{m.reply_to_message.text}")
     m.reply("**Text** Successfully Saved")
   else:
     m.reply("Please Reply to **Gif** or **Sticker** or **Text**")
  except Exception as er:
   m.edit_text(er)

 elif text == ".status":
  getcontext().prec = 3
  try:
   start = time()
   pv = 0;group = 0;Channel = 0;ch_creator = 0;gp_creator = 0;Bot = 0
   for ii in app.get_dialogs():
      if ii.chat.type in ['ChatType.GROUP','ChatType.SUPERGROUP']:
         group.append(ii.chat.id)
         if ii.chat.is_creator == True:
            gp_creator+=1
      elif ii.chat.type == "ChatType.PRIVATE":
         pv+=1
      elif ii.chat.type == "ChatType.CHANNEL":
         Channel+=1
         if ii.chat.is_creator == True:
            ch_creator+=1
      elif ii.chat.type == "ChatType.BOT":
         Bot+=1
   blocked = app.invoke(GetBlocked(offset=0,limit=0))
   stickered = app.invoke(GetAllStickers(hash=0))
   end = time()
   m.reply_text(f"""**Private Chats:** `{pv}`\n  •• `Bots: {Bot}`\n**Groups:** `{group}`\n  •• `Creator: {gp_creator}`\n**Channels:** `{Channel}`\n  •• `Creator: {ch_creator}`\n**Blocked Users:** `{blocked.count}`\n**Total Stickers Pack Installed:** `{len(list(stickered.sets))}`\nits Took: {Decimal(end) - Decimal(start)}s""")
  except Exception as er:
   m.edit_text(f"❖ **ERROR** :\n(`{er}`)")



 elif text.startswith(".game"):
  try:
     games = ["Neon Blaster","Neon Blaster 2","Block Buster","Gravity Ninja","Hexonix","Geometry Run 3D","Disco Ball","Tube Runner","Little Plane","MotoFx 2","Space Traveler","Groovy Ski"]
     jdkh = choice(games)
     m.edit_text(f"**Game name:** `{jdkh}`")
     result = app.get_inline_bot_results("gamee", jdkh)
     app.send_inline_bot_result(m.chat.id, result.query_id, result.results[0].id)
  except Exception as er:
   m.edit_text(f"ارور :\n(`{er}`)")




   
 elif text.startswith(".inf"):
  if text.split()[1] == "@this":
    user = m.chat.id
  else:
    user = text.split()[1]
  user = app.get_chat(user)
  try:
   if user.photo:
     down = app.download_media(user.photo.big_file_id)
     app.send_photo(m.chat.id , down , f"""__Chat info__

**֍ Title** : `{user.title}`
 **֍ ID** : `{user.id}`
 **֍ Username** : `@{user.username if user.username else '--'}`
 **֍ Members** : `{user.members_count}`
 **֍ Dc ID** : `{user.dc_id}`
 **֍ Is Creator** : `{user.is_creator}`
 **֍ Is Verified** : `{user.is_verified}`
 **֍ Is Restricted** : `{user.is_restricted}`
 **֍ Is Scam** : `{user.is_scam}`
 **֍ Is Fake** : `{user.is_fake}`
 **֍ Sticker Set** : `{"https://t.me/addstickers/"+user.sticker_set_name if user.sticker_set_name else "--"}`
 **֍ Description** : `{user.description}`""", reply_to_message_id=m.id)
     os.remove(down)
   else:
     app.send_message(m.chat.id , f"""__Chat info__

**֍ Title** : `{user.title}`
 **֍ ID** : `{user.id}`
 **֍ Username** : `@{user.username if user.username else '--'}`
 **֍ Members** : `{user.members_count}`
 **֍ Dc ID** : `{user.dc_id}`
 **֍ Is Creator** : `{user.is_creator}`
 **֍ Is Verified** : `{user.is_verified}`
 **֍ Is Restricted** : `{user.is_restricted}`
 **֍ Is Scam** : `{user.is_scam}`
 **֍ Is Fake** : `{user.is_fake}`
 **֍ Sticker Set** : `{"https://t.me/addstickers/"+user.sticker_set_name if user.sticker_set_name else "--"}`
**֍ Description** : `{user.description}`""", reply_to_message_id=m.id)
  except Exception as er:
   m.edit_text(f"**خطا** :\n(`{er}`)")

 elif text.startswith(".id"):
  try:
   user_id_get = (m.reply_to_message.from_user.id if m.reply_to_message else app.get_users(text.split()[1]).id)
   user = app.invoke(functions.users.GetFullUser(id=app.resolve_peer(user_id_get)))
   count_photo = app.get_chat_photos_count(user_id_get)
   kiri = app.get_users(user_id_get)
   if kiri.photo:
     down = app.download_media(kiri.photo.big_file_id)
     app.send_photo(m.chat.id , down , f"""֍ `{user.users[0].first_name if user.users[0].first_name else "--"}` information__

 **֍ Name** : `{user.users[0].first_name if user.users[0].first_name else "--"}`
 **֍ LastName** : `{user.users[0].last_name if user.users[0].last_name else "--"}`
 **֍ Id** : `{user.users[0].id if user.users[0].id else "--"}`
 **֍ Username** : `@{user.users[0].username if user.users[0].username else "--"}`
 **֍ BIO** : `{user.full_user.about if user.full_user.about else "--"}`
 **֍ Profile Picture Count** : `{count_photo}`
 **֍ Contact** : `{user.users[0].contact}`
 **֍ Common Chats Count** : `{user.full_user.common_chats_count if user.full_user.common_chats_count else "0"}`
 **֍ Can pin message** : `{user.full_user.can_pin_message}`
 **֍ Scam** : `{user.users[0].scam}`
 **֍ Premium** : `{user.users[0].premium}`
 **֍ Bot** : `{user.users[0].bot}`
 **֍ Verified** : `{user.users[0].verified}`
 **֍ Deleted** : `{user.users[0].deleted}`
 **֍ restricted** : `{user.users[0].restricted}`
 **֍ support** : `{user.users[0].support}`
 **֍ Phone Calls Available** : `{user.full_user.phone_calls_available}`
 **֍ Phone Calls Private** : `{user.full_user.phone_calls_private}`
 **֍ Video Calls Available** : `{user.full_user.video_calls_available}`
 **֍ Access hash** : `{user.users[0].access_hash}`
 **֍ Blocked** : `{user.full_user.blocked}`
`{f" **֍Current ChatID**: {m.chat.id}" if m.chat.id != user.users[0].id else ""}`""" , reply_to_message_id=m.id)
   else:
     app.send_message(m.chat.id , f"""__User info__

 **֍ Name** : `{user.users[0].first_name if user.users[0].first_name else "--"}`
֍ **LastName** : `{user.users[0].last_name if user.users[0].last_name else "--"}`
 **֍ Id** : `{user.users[0].id if user.users[0].id else "--"}`
**֍ Username** : `@{user.users[0].username if user.users[0].username else "--"}`
 **֍ BIO** : `{user.full_user.about if user.full_user.about else "--"}`
 **֍ Profile Picture Count** : `{count_photo}`
 **֍ Contact** : `{user.users[0].contact}`
 **֍ Status** : `{user.users[0].status}`
 **֍ Common Chats Count** : `{user.full_user.common_chats_count if user.full_user.common_chats_count else "0"}`
 **֍ Can pin message** : `{user.full_user.can_pin_message}`
 **֍ Scam** : `{user.users[0].scam}`
 **֍ Premium** : `{user.users[0].premium}`
 **֍ Bot** : `{user.users[0].bot}`
 **֍ Verified** : `{user.users[0].verified}`
 **֍ Deleted** : `{user.users[0].deleted}`
 **֍ restricted** : `{user.users[0].restricted}`
 **֍ support** : `{user.users[0].support}`
 **֍ Phone Calls Available** : `{user.full_user.phone_calls_available}`
 **֍ Phone Calls Private** : `{user.full_user.phone_calls_private}`
 **֍ Video Calls Available** : `{user.full_user.video_calls_available}`
**֍ Access hash** : `{user.users[0].access_hash}`
 **֍ Blocked** : `{user.full_user.blocked}`
`{f" **Current ChatID**: {m.chat.id}" if m.chat.id != user.users[0].id else ""}`""" , reply_to_message_id=m.id)
   os.remove(down)
  except errors.exceptions.bad_request_400.UsernameNotOccupied:
   app.send_message(m.chat.id , f" User Not Valid ")
  except Exception as er:
   m.edit_text(f" **خطا** :\n(`{er}`)")
   

 elif text.startswith(".i"):
  try:
   user_id_get = (m.reply_to_message.from_user.id if m.reply_to_message else app.get_users(text.split()[1]).id)
   user = app.invoke(functions.users.GetFullUser(id=app.resolve_peer(user_id_get)))
   app.unblock_user("creationdatebot")
   response = app.send_message("creationdatebot" , f"/id {user_id_get}")
   sleep(3)
   spambot_msg = response.id + 1
   status = app.get_messages(chat_id="creationdatebot", message_ids=spambot_msg)
   app.send_message(m.chat.id , f"""
 **֍ID** : `{user.users[0].id if user.users[0].id else "--"}`
 **֍Creation Date** : `{status.text}`
""" , reply_to_message_id=m.id)
  except errors.exceptions.bad_request_400.UsernameNotOccupied:
   app.send_message(m.chat.id , f" User Not Valid ")


 elif text.startswith(".timename"):
  if text.split()[1] == "on":
   json_database.update({"timename":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐧𝐚𝐦𝐞 𝐢𝐬 **ON**")
  elif text.split()[1] == "off":
   json_database.update({"timename":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐧𝐚𝐦𝐞 𝐢𝐬 **OFF**")
  else:
   m.edit_text(f"[ `ᴇʀʀᴏʀ` ] ")
   
 elif text.startswith(".2timename"):
  if text.split()[1] == "on":
   json_database.update({"timename2":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲𝐓𝐢𝐦𝐞 𝐧𝐚𝐦𝐞 𝐢𝐬 2 **ON**")
  elif text.split()[1] == "off":
   json_database.update({"timename2":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f" ⌯⌲ 𝐓𝐢𝐦𝐞 𝐧𝐚𝐦𝐞 𝐢𝐬 2 **OFF**")
  else:
   m.edit_text(f" [ `ᴇʀʀᴏʀ` ] ")

 elif text.startswith(".timebio"):
  if text.split()[1] == "on":
   json_database.update({"timebio":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 **ON**")
  elif text.split()[1] == "off":
   json_database.update({"timebio":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 **OFF**")
  else:
   m.edit_text(f"[ `ᴇʀʀᴏʀ` ] ")

 elif text.startswith(".2timebio"):
  if text.split()[1] == "on":
   json_database.update({"timebio2":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 2 **ON**")
  elif text.split()[1] == "off":
   json_database.update({"timebio2":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 2 **OFF**")
  else:
   m.edit_text(f"[ `ᴇʀʀᴏʀ` ]")

 elif text.startswith(".3timebio"):
  if text.split()[1] == "on":
   json_database.update({"timebio3":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 3 **ON**")
  elif text.split()[1] == "off":
   json_database.update({"timebio3":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 3 **OFF**")
  else:
   m.edit_text(f"[ `ᴇʀʀᴏʀ` ] ")
   
 elif text.startswith(".4timebio"):
  if text.split()[1] == "on":
   json_database.update({"timebio4":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 4 **ON**")
  elif text.split()[1] == "off":
   json_database.update({"timebio4":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 4 **OFF**")
  else:
   m.edit_text(f" [ `ᴇʀʀᴏʀ` ]")

 elif text.startswith(".5timebio"):
  if text.split()[1] == "on":
   json_database.update({"timebio5":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 5 **ON**")
  elif text.split()[1] == "off":
   json_database.update({"timebio5":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 5 **OFF**")
  else:
   m.edit_text(f"[ `ᴇʀʀᴏʀ` ] ")
   
 elif text.startswith(".6timebio"):
  if text.split()[1] == "on":
   json_database.update({"timebio6":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 6 **ON**")
  elif text.split()[1] == "off":
   json_database.update({"timebio6":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐓𝐢𝐦𝐞 𝐛𝐢𝐨 𝐢𝐬 6 **OFF**")
  else:
   m.edit_text(f"[ `ᴇʀʀᴏʀ` ]")

 elif text.startswith(".limit_del"):
  b = int(text.split()[1])
  if type(b) == int:
     json_database.update({"limitDel":b})
     write("data.json", json.dumps(json_database))
     m.edit_text(f"Anti Del Member Limit Successfully Updated to {b} ")
  else:
     m.edit_text(f" Please Enter A Number ")

 elif text.startswith(".fontname"):
  if text.split()[1] == "on":
   json_database.update({"fontname":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐅𝐨𝐧𝐭𝐍𝐚𝐦𝐞 **ON**") 
  elif text.split()[1] == "off":
   json_database.update({"fontname":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"⌯⌲ 𝐅𝐨𝐧𝐭𝐍𝐚𝐦𝐞 **OFF**")
  else:
   m.edit_text(f"[ `ᴇʀʀᴏʀ` ]")

 elif text.startswith(".welcome"): 
  s = ""
  try:
   if text.split()[1] == "on":
     json_database.update({"welcome":"on"})
     write("data.json", json.dumps(json_database))
     m.edit_text(f"Welcome Mode is **ON**") 
   elif text.split()[1] == "off":
     json_database.update({"welcome":"off"})
     write("data.json", json.dumps(json_database))
     m.edit_text(f"Welcome Mode is **OFF**")
   elif text.split()[1] == None:
     m.edit_text(f"**Error**\n`.welcome` ⤳ (`ᴏɴ ᴏʀ ᴏғғ`)\n├⤳`add` (`-100 + **ᴄʜᴀᴛ-ɪᴅ`)\n├⤳`del` (`-100 + **ᴄʜᴀᴛ-ɪᴅ`)\n├⤳`clear`\n├⤳`list`")
  except Exception as er:
   m.edit_text(f" **ERROR** :\n(`{er}`)")
   

 elif text.startswith(".firstcom"):
  if text.split()[1] == "on":
   json_database.update({"firstcom":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"First Comment is **ON**") 
  elif text.split()[1] == "off":
   json_database.update({"firstcom":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f" First Comment is **OFF**")
  else:
   m.edit_text(f" [ `ᴇʀʀᴏʀ` ] ")
   

 elif text.startswith(".anti_fuck"):
  if text.split()[1] == "on":
   json_database.update({"anti_del":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"❖ Anti Delete Member Mode  is **ON**") 
  elif text.split()[1] == "off":
   json_database.update({"anti_del":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f"❖ Anti Delete Member Mode **OFF**")
  else:
   m.edit_text(f" ʀᴇsᴜʟᴛs [ `ᴇʀʀᴏʀ` ] ")   
   


 elif text.startswith(".answer"):
  if text.split()[1] == "on":
   json_database.update({"autoan":"on"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f" Answer is **ON**") 
  elif text.split()[1] == "off":
   json_database.update({"autoan":"off"})
   write("data.json", json.dumps(json_database))
   m.edit_text(f" Answer is **OFF**")
  else:
   m.edit_text(f" [ `ᴇʀʀᴏʀ` ] ")

 elif text.startswith("افزودن پاسخ"):
   an = text.replace("افزودن پاسخ" , "")[1::].split(":")[0]
   en = text.replace("افزودن پاسخ" , "")[1::].split(":")[1]
   answer.append(an)
   javab.append(en)
   m.edit_text(f"Successfully Added\n[{an} -> {en}]") 

 elif text.startswith(".addan"):
   an = text.replace(".addan" , "")[1::].split(":")[0]
   en = text.replace(".addan" , "")[1::].split(":")[1]
   answer.append(an)
   javab.append(en)
   m.edit_text(f"با موفقیت اضافه شد : \n[{an} -> {en}]") 
   
 elif text.startswith(".anclear"):
   if len(answer) >= 1:
    answer.clear()
    javab.clear()
    m.edit_text(f"لیست با موفقیت پاکسازی شد") 
   else:
    app.edit_message_text(m.chat.id , m.id , f"لیست خالی بود ")  
   
   
 elif text.startswith(".anlist"):
   s = ""
   op = 1
   if len(answer) >= 1:
    for i in range(0,int(len(answer))):
      s += f"{op}: {answer[i]} -> {javab[i]}\n"
      op += 1
    m.edit_text(f"**لیست پاسخ :**\n{s}") 
   else:
    app.edit_message_text(m.chat.id , m.id , f"Answer List is Empty ") 
 elif text.startswith(".delan"):
    to_delete = text.replace(".delan", "", 1).strip()
    if to_delete in answer:
        index = answer.index(to_delete)
        deleted_an = answer.pop(index)
        deleted_en = javab.pop(index)
        m.edit_text(f" حذف شد :\n[{deleted_an} -> {deleted_en}]")
    else:
        m.edit_text(f"تو لیست نیست\n{to_delete}")

   


 reloadl = ["`start Reloading`",
"░░░░░░░░░░░░░░",
"▒░░░░░░░░░░░░░",
"▒▒░░░░░░░░░░░░",
"▒▒▒░░░░░░░░░░░",
"▒▒▒▒░░░░░░░░░░",
"▒▒▒▒▒░░░░░░░░░",
"▒▒▒▒▒▒░░░░░░░░",
"▒▒▒▒▒▒▒░░░░░░░",
"▒▒▒▒▒▒▒▒░░░░░░",
"▒▒▒▒▒▒▒▒▒░░░░░",
"▒▒▒▒▒▒▒▒▒▒░░░░",
"▒▒▒▒▒▒▒▒▒▒▒░░░",
"▒▒▒▒▒▒▒▒▒▒▒▒░░",
"▒▒▒▒▒▒▒▒▒▒▒▒▒░",
"▒▒▒▒▒▒▒▒▒▒▒▒▒▒",
"▓▒▒▒▒▒▒▒▒▒▒▒▒▒",
"▓▓▒▒▒▒▒▒▒▒▒▒▒▒",
"▓▓▓▒▒▒▒▒▒▒▒▒▒▒",
"▓▓▓▓▒▒▒▒▒▒▒▒▒▒",
"▓▓▓▓▓▒▒▒▒▒▒▒▒▒",
"▓▓▓▓▓▓▒▒▒▒▒▒▒▒",
"▓▓▓▓▓▓▓▒▒▒▒▒▒▒",
"▓▓▓▓▓▓▓▓▒▒▒▒▒▒",
"▓▓▓▓▓▓▓▓▓▒▒▒▒▒",
"▓▓▓▓▓▓▓▓▓▓▒▒▒▒",
"▓▓▓▓▓▓▓▓▓▓▓▒▒▒",
"▓▓▓▓▓▓▓▓▓▓▓▓▒▒",
"▓▓▓▓▓▓▓▓▓▓▓▓▓▒",
"▓▓▓▓▓▓▓▓▓▓▓▓▓▓",
"Reloading.",
"Reloading..",
"Reloading...",
"Reloading.",
"Reloading..",
"Reloading...",
"Reloading.",
"Reloading..",
"Reloading...",
"`Reloaded! :)`",
]

 if text == "Reload":
  for i in reloadl:
   app.edit_message_text(m.chat.id,m.id,i)
   
 elif text.startswith(".tas"):
  if 0 < int(text.split()[1]) < 7:   
    app.delete_messages(m.chat.id , m.id)
    while True:
     msg = app.send_dice(m.chat.id, "🎲")
     if msg.dice.value != int(text.split()[1]):
       msg.delete()
     else:
       break
  else:
    m.edit_text(f"Please Send A Number Between 1 To 6")
    
 elif text.startswith(".dart"):
  app.delete_messages(m.chat.id , m.id)
  while True:
   msg = app.send_dice(m.chat.id, "🎯")
   if msg.dice.value != 6:
     msg.delete()
   else:
     break

 elif text.startswith(".bowling"):
  app.delete_messages(m.chat.id , m.id) 
  while True:
   msg = app.send_dice(m.chat.id, "🎳")
   if msg.dice.value != 6:
     msg.delete()
   else:
     break

 elif text.startswith(".basketball"):
  app.delete_messages(m.chat.id , m.id)
  while True:
   msg = app.send_dice(m.chat.id, "🏀")
   if msg.dice.value != 4:
     msg.delete()
   else:
     break

 elif text.startswith(".football"):
  if int(text.split()[1]) == 1 or int(text.split()[1]) == 4:   
    app.delete_messages(m.chat.id , m.id)
    while True:
     msg = app.send_dice(m.chat.id, "⚽")
     if msg.dice.value != int(text.split()[1]):
       msg.delete()
     else:
       break
  else:
    m.edit_text(f"Please Send A Number Between 1 To 4")
    
 elif ".help" == text or "help" == text or "راهنما" == text or "پنل" == text or "panel" == text or "Help" == text or "Panel" == text:
    m.delete()  
    bot_id = load_panel().get("bot_id", "SelfSazPL_bot")  
    bot_results = app.get_inline_bot_results(bot_id, "Helper")
    app.send_inline_bot_result(m.chat.id, bot_results.query_id, bot_results.results[0].id)
  
#1404(: