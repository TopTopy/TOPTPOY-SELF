"""
Run this ONCE on your own machine (not on Railway) to log in and get a
Telethon session string. Paste the output into the SESSION_STRING
environment variable on Railway.

Usage:
    pip install telethon
    python generate_session.py
"""
from telethon import TelegramClient
from telethon.sessions import StringSession

api_id = int(input("API_ID: ").strip())
api_hash = input("API_HASH: ").strip()

with TelegramClient(StringSession(), api_id, api_hash) as client:
    print("\nYour session string (copy everything below into SESSION_STRING):\n")
    print(client.session.save())
