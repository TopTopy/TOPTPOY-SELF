# -*- coding: utf-8 -*-
"""دانلودر: لینک مستقیم، استوری تلگرام، یوتیوب (در صورت نصب yt-dlp)."""
from __future__ import annotations

import asyncio
import os
import re
import tempfile
from telethon import events
from telethon.tl.functions.stories import GetPeerStoriesRequest
from telethon.tl import types as tltypes

COMMANDS = (".دانلود", "دانلود", ".dl", "dl", ".استوری", "استوری", ".gmedia", "gmedia", ".gvideo", "gvideo", ".gmusic", "gmusic", ".searchmusic", "searchmusic", ".gfile", "gfile")

_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.I)
_YT_RE = re.compile(r"(youtube\.com|youtu\.be|instagram\.com)", re.I)


def is_downloader_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip()
    for p in COMMANDS:
        if t == p or t.startswith(p + " "):
            return True
        if p.startswith(".") and (t == p[1:] or t.startswith(p[1:] + " ")):
            return True
    return False


async def _download_direct(client, event, url: str):
    import aiohttp
    status = await event.respond("⬇️ در حال دانلود لینک مستقیم...")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=120)) as resp:
                if resp.status != 200:
                    await status.edit(f"❌ خطا: HTTP {resp.status}")
                    return
                ctype = resp.headers.get("Content-Type", "application/octet-stream")
                data = await resp.read()
                if len(data) > 50 * 1024 * 1024:
                    await status.edit("❌ فایل بزرگ‌تر از ۵۰ مگ است.")
                    return
                ext = ".bin"
                if "image" in ctype:
                    ext = ".jpg"
                elif "video" in ctype:
                    ext = ".mp4"
                elif "audio" in ctype:
                    ext = ".mp3"
                elif "gif" in ctype:
                    ext = ".gif"
                path = os.path.join(tempfile.gettempdir(), f"meowace_dl{ext}")
                with open(path, "wb") as f:
                    f.write(data)
                await client.send_file(event.chat_id, path, caption=f"⬇️ {url[:80]}")
                try:
                    os.remove(path)
                except OSError:
                    pass
                await status.delete()
    except Exception as e:
        await status.edit(f"❌ دانلود ناموفق: {type(e).__name__}: {e}")


async def _download_ytdlp(client, event, url: str):
    status = await event.respond("⬇️ دانلود با yt-dlp...")
    outtmpl = os.path.join(tempfile.gettempdir(), "meowace_yt_%(id)s.%(ext)s")
    cmd = [
        "yt-dlp",
        "-f", "best[filesize<45M]/best",
        "--no-playlist",
        "-o", outtmpl,
        url,
    ]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=180)
        if proc.returncode != 0:
            err = (stderr or b"").decode("utf-8", "ignore")[-300:]
            await status.edit(f"❌ yt-dlp خطا:\n`{err}`\n\nنصب: `pip install yt-dlp`")
            return
        # find downloaded file
        import glob
        files = sorted(glob.glob(os.path.join(tempfile.gettempdir(), "meowace_yt_*")), key=os.path.getmtime, reverse=True)
        if not files:
            await status.edit("❌ فایل خروجی پیدا نشد.")
            return
        path = files[0]
        await client.send_file(event.chat_id, path, caption=f"⬇️ {url[:80]}")
        try:
            os.remove(path)
        except OSError:
            pass
        await status.delete()
    except FileNotFoundError:
        await status.edit("❌ `yt-dlp` نصب نیست.\n`pip install yt-dlp`")
    except asyncio.TimeoutError:
        await status.edit("❌ زمان دانلود تمام شد.")
    except Exception as e:
        await status.edit(f"❌ {type(e).__name__}: {e}")


async def _download_story(client, event, username: str | None):
    status = await event.respond("📲 در حال گرفتن استوری...")
    try:
        if not username:
            if event.is_reply:
                r = await event.get_reply_message()
                sender = await r.get_sender()
                if sender:
                    username = getattr(sender, "username", None) or str(sender.id)
            if not username:
                await status.edit("⚠️ یوزرنیم بده یا روی پیام طرف ریپلای کن.\n`.استوری @user`")
                return
        entity = await client.get_entity(username.lstrip("@") if isinstance(username, str) else username)
        # Telethon stories API varies by version; try peer stories
        try:
            from telethon.tl.functions.stories import GetPeerStoriesRequest
            result = await client(GetPeerStoriesRequest(peer=entity))
            stories = []
            peer_stories = getattr(result, "stories", None)
            if peer_stories:
                stories = list(getattr(peer_stories, "stories", []) or [])
        except Exception:
            # fallback older API shape
            stories = []
            try:
                full = await client.get_entity(entity)
                await status.edit("⚠️ دریافت استوری با این نسخه Telethon پشتیبانی نشد یا استوری عمومی نیست.")
                return
            except Exception as e:
                await status.edit(f"❌ {type(e).__name__}: {e}")
                return

        if not stories:
            await status.edit("ℹ️ استوری فعالی پیدا نشد.")
            return

        count = 0
        for st in stories[:10]:
            try:
                media = getattr(st, "media", None)
                if not media:
                    continue
                path = await client.download_media(st, file=os.path.join(tempfile.gettempdir(), f"story_{st.id}"))
                if path:
                    await client.send_file(event.chat_id, path, caption=f"📲 استوری {getattr(entity, 'username', entity.id)}")
                    try:
                        os.remove(path)
                    except OSError:
                        pass
                    count += 1
            except Exception:
                pass
        await status.edit(f"✅ {count} استوری ارسال شد." if count else "ℹ️ قابل دانلود نبود.")
    except Exception as e:
        await status.edit(f"❌ استوری: {type(e).__name__}: {e}")


async def handle_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    if not t.startswith("."):
        t = "." + t
    parts = t.split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""


    if cmd in (".gmusic", ".searchmusic"):
        q = arg
        if not q and event.is_reply:
            r = await event.get_reply_message()
            q = (r.raw_text or "").strip() if r else ""
        if not q:
            await event.respond("❌ نام آهنگ یا لینک. مثال: gmusic shape of you")
            return
        url = _URL_RE.search(q).group(0) if _URL_RE.search(q) else f"ytsearch1:{q}"
        status = await event.respond("🎵 دانلود موزیک...")
        outtmpl = os.path.join(tempfile.gettempdir(), "meowace_music_%(id)s.%(ext)s")
        try:
            proc = await asyncio.create_subprocess_exec(
                "yt-dlp", "-x", "--audio-format", "mp3", "--no-playlist", "-o", outtmpl, url,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            _, err = await proc.communicate()
            if proc.returncode != 0:
                await status.edit(f"❌ yt-dlp: `{(err or b'').decode()[:400]}`"); return
            import glob
            files = sorted(glob.glob(os.path.join(tempfile.gettempdir(), "meowace_music_*")), key=os.path.getmtime, reverse=True)
            if not files:
                await status.edit("❌ فایل ساخته نشد"); return
            await client.send_file(event.chat_id, files[0], caption=f"🎵 {q[:80]}")
            try: os.remove(files[0])
            except OSError: pass
            await status.delete()
        except FileNotFoundError:
            await status.edit("❌ yt-dlp نصب نیست")
        except Exception as e:
            await status.edit(f"❌ {e}")
        return

    if cmd in (".استوری",):
        await _download_story(client, event, arg or None)
        return

    # .دانلود / .dl
    url = arg
    if not url and event.is_reply:
        r = await event.get_reply_message()
        if r:
            url = (r.raw_text or "")
            m = _URL_RE.search(url)
            url = m.group(0) if m else ""
            # if reply has media, just re-download and send to saved
            if not url and r.media:
                status = await event.respond("⬇️ ذخیره مدیا...")
                path = await client.download_media(r, file=os.path.join(tempfile.gettempdir(), "meowace_media"))
                if path:
                    await client.send_file("me", path, caption="⬇️ مدیا ذخیره‌شده")
                    try:
                        os.remove(path)
                    except OSError:
                        pass
                    await status.edit("✅ در Saved Messages ذخیره شد.")
                else:
                    await status.edit("❌ دانلود مدیا ناموفق.")
                return

    if not url:
        await event.respond(
            "⬇️ **دانلودر**\n"
            "`.دانلود https://...` — لینک مستقیم یا یوتیوب/اینستا\n"
            "`.دانلود` (ریپلای روی پیام دارای لینک/مدیا)\n"
            "`.استوری @username` — استوری‌های عمومی"
        )
        return

    m = _URL_RE.search(url)
    if not m:
        await event.respond("⚠️ لینک معتبر پیدا نشد.")
        return
    url = m.group(0)

    if _YT_RE.search(url):
        await _download_ytdlp(client, event, url)
    else:
        # try direct; if fails user can install yt-dlp for more sites
        try:
            await _download_direct(client, event, url)
        except Exception:
            await _download_ytdlp(client, event, url)
