"""
اگه SESSION_STRING نداشتیم، یه صفحه‌ی وب لاگین بالا میاره (شماره ← کد ← رمز دو مرحله‌ای)،
سشن رو توی Postgres ذخیره می‌کنه و بعد سرور وب رو می‌بنده.
"""
import os
import html
import secrets
import asyncio
import threading

from aiohttp import web
from pyrogram import Client
from pyrogram.errors import SessionPasswordNeeded

import pgsync
from config import API_ID, API_HASH

PAGE = """<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>لاگین سلف</title>
<style>body{{font-family:sans-serif;max-width:380px;margin:60px auto;padding:0 16px}}
input,button{{width:100%;padding:10px;margin:6px 0;font-size:16px;box-sizing:border-box}}
.m{{color:#b00020}}</style>
<h2>لاگین سلف</h2><p class="m">{msg}</p>{body}</html>"""


def _form(stage, setup, fields):
    inputs = "".join(f'<input name="{n}" placeholder="{p}" autocomplete="off" {t}>' for n, p, t in fields)
    return (f'<form method="post" action="/{stage}">'
            f'<input type="hidden" name="setup" value="{html.escape(setup)}">'
            f'{inputs}<button>ادامه</button></form>')


def _serve(result, setup_pw):
    st = {"client": None, "phone": None, "hash": None}
    async def runner_main():
        done = asyncio.Event()

        def page(body, msg=""):
            return web.Response(text=PAGE.format(msg=html.escape(msg), body=body),
                                content_type="text/html")

        async def index(request):
            return page(_form("phone", "", [
                ("setup", "رمز راه‌اندازی (توی لاگ Railway)", 'type="password"'),
                ("phone", "شماره با کد کشور، مثلا +98912...", ""),
            ]).replace('<input type="hidden" name="setup" value="">', ""))

        async def check(request):
            data = await request.post()
            if not secrets.compare_digest(data.get("setup", ""), setup_pw):
                return data, page("", "رمز راه‌اندازی اشتباهه")
            return data, None

        async def phone(request):
            data, err = await check(request)
            if err:
                return err
            setup = data["setup"]
            try:
                if st["client"]:
                    try:
                        await st["client"].disconnect()
                    except Exception:
                        pass
                st["client"] = Client("login", api_id=API_ID, api_hash=API_HASH, in_memory=True)
                await st["client"].connect()
                st["phone"] = data["phone"].strip()
                sent = await st["client"].send_code(st["phone"])
                st["hash"] = sent.phone_code_hash
            except Exception as e:
                return page(_form("phone", setup, [("phone", "شماره", "")]), f"خطا: {e}")
            return page(_form("code", setup, [("code", "کد تلگرام", "")]),
                        "کد به تلگرامت اومد (داخل اپ، نه SMS)")

        async def code(request):
            data, err = await check(request)
            if err:
                return err
            setup = data["setup"]
            try:
                await st["client"].sign_in(st["phone"], st["hash"], data["code"].strip().replace(" ", ""))
            except SessionPasswordNeeded:
                return page(_form("password", setup, [("password", "رمز دو مرحله‌ای", 'type="password"')]))
            except Exception as e:
                return page(_form("code", setup, [("code", "کد تلگرام", "")]), f"خطا: {e}")
            return await finish()

        async def password(request):
            data, err = await check(request)
            if err:
                return err
            try:
                await st["client"].check_password(data["password"])
            except Exception as e:
                return page(_form("password", data["setup"],
                                  [("password", "رمز دو مرحله‌ای", 'type="password"')]), f"خطا: {e}")
            return await finish()

        async def finish():
            s = await st["client"].export_session_string()
            await st["client"].disconnect()
            pgsync.save_session(s)
            result["session"] = s
            done.set()
            return page("<p>✅ لاگین شد و سشن ذخیره شد. بات داره بالا میاد، این صفحه بسته می‌شه.</p>")

        app = web.Application()
        app.add_routes([web.get("/", index), web.post("/phone", phone),
                        web.post("/code", code), web.post("/password", password)])
        runner = web.AppRunner(app)
        await runner.setup()
        port = int(os.environ.get("PORT", 8080))
        await web.TCPSite(runner, "0.0.0.0", port).start()
        print(f"[login] صفحه‌ی لاگین روی پورت {port} بالاست")
        await done.wait()
        await asyncio.sleep(3)
        await runner.cleanup()

    asyncio.run(runner_main())


def ensure_session():
    s = os.environ.get("SESSION_STRING")
    if s:
        return s
    if not pgsync.DATABASE_URL:
        return None  # حالت لوکال با فایل .session
    if os.environ.get("RESET_SESSION") == "1":
        pgsync.clear_session()
    s = pgsync.get_session()
    if s:
        print("[login] سشن از دیتابیس خونده شد")
        return s
    setup_pw = os.environ.get("SETUP_PASSWORD") or secrets.token_urlsafe(8)
    print(f"[login] سشنی نیست. دامنه‌ی سرویس رو باز کن. رمز راه‌اندازی: {setup_pw}", flush=True)
    result = {}
    t = threading.Thread(target=_serve, args=(result, setup_pw))
    t.start()
    t.join()
    return result.get("session")
