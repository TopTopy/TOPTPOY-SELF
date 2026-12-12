"""
Media toolbox: sticker <-> image, resize, round video notes, link downloader.
"""
from __future__ import annotations

import asyncio
import os
import random
import shutil
import tempfile
from typing import Optional

from telethon.tl.types import DocumentAttributeSticker, InputStickerSetEmpty

from core.context import CommandError
from core.decorators import command
from core.utils import esc, fa_num, format_bytes, truncate

MAX_DOWNLOAD = 200 * 1024 * 1024


def _tmp(suffix: str) -> str:
    return os.path.join(tempfile.gettempdir(), f"nexus-{random.randint(10_000, 99_999)}{suffix}")


async def _download_reply(ctx, suffixes: tuple[str, ...] = ()) -> str:
    reply = await ctx.reply_message()
    if reply is None or not reply.media:
        raise CommandError("روی یک فایل/عکس/استیکر ریپلای کن.")
    name = (reply.file.name if reply.file else "") or ""
    if suffixes and name and not name.lower().endswith(suffixes):
        # still try; Telegram usually gives us the real extension
        pass
    path = await reply.download_media(file=tempfile.gettempdir())
    if not path:
        raise CommandError("دانلود فایل ناموفق بود.")
    return path


@command("استیکر", "toimage", "استیکر به عکس", category="مدیا", description="تبدیل استیکر به عکس")
async def sticker_to_image(ctx) -> None:
    from PIL import Image

    path = await _download_reply(ctx)
    out = _tmp(".png")
    try:
        if path.lower().endswith(".tgs"):
            raise CommandError("استیکر متحرک (tgs) پشتیبانی نمی‌شود.")
        image = await asyncio.to_thread(Image.open, path)
        image = image.convert("RGBA")
        await asyncio.to_thread(image.save, out, "PNG")
        await ctx.send_file(out, caption="🖼 تبدیل شد.")
    finally:
        for item in (path, out):
            try:
                os.remove(item)
            except OSError:
                pass


@command("عکس استیکر", "tosticker", "استیکر کن", category="مدیا", description="تبدیل عکس به استیکر")
async def image_to_sticker(ctx) -> None:
    from PIL import Image

    path = await _download_reply(ctx)
    out = _tmp(".webp")
    try:
        def build() -> None:
            image = Image.open(path).convert("RGBA")
            image.thumbnail((512, 512), Image.LANCZOS)
            canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
            canvas.paste(image, ((512 - image.width) // 2, (512 - image.height) // 2), image)
            canvas.save(out, "WEBP", quality=90)

        await asyncio.to_thread(build)
        await ctx.client.send_file(
            ctx.chat_id,
            out,
            attributes=[DocumentAttributeSticker(alt="", stickerset=InputStickerSetEmpty())],
            mime_type="image/webp",
            force_document=False,
        )
    finally:
        for item in (path, out):
            try:
                os.remove(item)
            except OSError:
                pass


@command("تغییر سایز", "resize", category="مدیا", description="تغییر اندازه عکس: resize 512")
async def resize_cmd(ctx) -> None:
    from PIL import Image

    size = 512
    if ctx.args and ctx.args[0].isdigit():
        size = max(64, min(2048, int(ctx.args[0])))
    path = await _download_reply(ctx)
    out = _tmp(".jpg")
    try:
        def build() -> None:
            image = Image.open(path).convert("RGB")
            image.thumbnail((size, size), Image.LANCZOS)
            image.save(out, "JPEG", quality=92)

        await asyncio.to_thread(build)
        await ctx.send_file(out, caption=f"📐 {fa_num(size)}px")
    finally:
        for item in (path, out):
            try:
                os.remove(item)
            except OSError:
                pass


@command("ویدیو گرد", "round", "ویدیو نوت", category="مدیا", description="تبدیل ویدیو به ویدیو-نوت")
async def round_video(ctx) -> None:
    if not shutil.which("ffmpeg"):
        raise CommandError("ffmpeg روی سرور نصب نیست.")
    path = await _download_reply(ctx)
    out = _tmp(".mp4")
    try:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-i", path,
            "-vf", "crop='min(iw,ih)':'min(iw,ih)',scale=384:384",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
            "-c:a", "aac", "-b:a", "64k", "-t", "59", out,
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )
        await process.communicate()
        if process.returncode != 0 or not os.path.exists(out):
            raise CommandError("تبدیل ویدیو ناموفق بود.")
        await ctx.send_file(out, video_note=True)
    finally:
        for item in (path, out):
            try:
                os.remove(item)
            except OSError:
                pass


@command("دانلود", "dl", "download", category="مدیا", description="دانلود از یوتیوب/اینستاگرام/توییتر")
async def download_cmd(ctx) -> None:
    url = ctx.args_str.strip()
    if not url.startswith("http"):
        reply = await ctx.reply_message()
        if reply is not None and reply.raw_text:
            url = reply.raw_text.strip().split()[0]
    if not url.startswith("http"):
        raise CommandError("لینک را بده. مثال: <code>دانلود https://youtu.be/...</code>")

    try:
        import yt_dlp
    except ImportError as exc:  # pragma: no cover
        raise CommandError("yt-dlp نصب نیست.") from exc

    workdir = tempfile.mkdtemp(prefix="nexus-dl-")
    options = {
        "outtmpl": os.path.join(workdir, "%(title).60s.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "max_filesize": MAX_DOWNLOAD,
        "format": "best[filesize<200M]/best",
        "restrictfilenames": True,
    }

    status = await ctx.reply("⏳ در حال دانلود…")
    try:
        def run() -> Optional[str]:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=True)
                return ydl.prepare_filename(info) if info else None

        path = await asyncio.wait_for(asyncio.to_thread(run), timeout=240)
        if not path or not os.path.exists(path):
            raise CommandError("فایل دانلود نشد.")
        size = format_bytes(os.path.getsize(path))
        await ctx.send_file(path, caption=f"📥 {truncate(os.path.basename(path), 60)}\n💾 {size}")
        try:
            await status.delete()
        except Exception:  # noqa: BLE001
            pass
    except asyncio.TimeoutError as exc:
        raise CommandError("دانلود طول کشید و لغو شد (۴ دقیقه).") from exc
    except CommandError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"دانلود ناموفق: {esc(exc)}") from exc
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@command("ذخیره", "savemedia", "savefile", category="مدیا", description="ذخیره مدیا در Saved Messages")
async def save_media(ctx) -> None:
    reply = await ctx.reply_message()
    if reply is None or not reply.media:
        raise CommandError("روی مدیا ریپلای کن.")
    try:
        await reply.forward_to("me")
        await ctx.reply("💾 در Saved Messages ذخیره شد.")
        return
    except Exception:  # noqa: BLE001 - protected content
        pass
    path = await reply.download_media(file=tempfile.gettempdir())
    if not path:
        raise CommandError("ذخیره ناموفق بود.")
    try:
        await ctx.client.send_file("me", path, caption="💾")
        await ctx.reply("💾 دانلود و در Saved Messages ذخیره شد.")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
