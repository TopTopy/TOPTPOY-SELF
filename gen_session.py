# این فایل رو فقط روی کامپیوتر خودت اجرا کن (نه روی Railway) تا SESSION_STRING بگیری
# pip install pyrogram tgcrypto  &&  python gen_session.py
from pyrogram import Client
API_ID = 2040
API_HASH = "b18441a1ff607e10a989891a5462e627"
with Client("gen", api_id=API_ID, api_hash=API_HASH, in_memory=True) as app:
    print("\nSESSION_STRING:\n")
    print(app.export_session_string())
