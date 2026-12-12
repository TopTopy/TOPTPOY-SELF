#!/usr/bin/env python3
"""ورود تعاملی برای حالت تک‌سشن. توسط install.sh (گزینه‌ی Single-Session) صدا زده می‌شود.

کد، رمز 2FA و شماره فقط در ترمینال خودِ کاربر وارد می‌شوند و در لاگ چاپ نمی‌شوند.
"""
import asyncio
import json
import sys

from telethon import TelegramClient

from modules.proxy import get_proxy_kwargs

SESSION_NAME = "selfsaznullbot_self"


async def main() -> int:
    try:
        with open("config.json", "r", encoding="utf-8") as f:
            conf = json.load(f)
    except Exception as exc:
        print(f"[!] config.json قابل خواندن نیست: {exc}")
        return 1

    api_id = conf.get("api_id")
    api_hash = conf.get("api_hash")
    if not api_id or not api_hash:
        print("[!] api_id و api_hash در config.json تنظیم نشده‌اند.")
        return 1

    client = TelegramClient(SESSION_NAME, api_id, api_hash, **get_proxy_kwargs(conf))
    try:
        await client.start()
        me = await client.get_me()
        print(f"[+] با موفقیت وارد شدید: {me.first_name} (ID: {me.id})")
        return 0
    finally:
        await client.disconnect()


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        sys.exit(1)
