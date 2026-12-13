"""ex3_tools — جست‌وجو، دانلود، استوری (هم‌نام‌های راهنمای SELF2017m)."""
import io
import re
import urllib.request

from telethon import types

from modules.selff.ex3_base import log


def install(B):
    m, store, say, cmd = B.m, B.store, B.say, B.cmd
    C = lambda: B.C  # noqa: E731

    def link_of(msg):
        ch = getattr(msg, "chat", None)
        if getattr(ch, "username", None):
            return f"https://t.me/{ch.username}/{msg.id}"
        cid = str(getattr(msg, "chat_id", "") or "")
        return f"https://t.me/c/{cid.replace('-100', '')}/{msg.id}" if cid.startswith("-100") else f"(پیام {msg.id})"

    FILTERS = {
        "اهنگ": types.InputMessagesFilterMusic, "آهنگ": types.InputMessagesFilterMusic,
        "فیلم": types.InputMessagesFilterVideo, "ویدئو": types.InputMessagesFilterVideo,
        "ویدیو": types.InputMessagesFilterVideo,
        "ویدئو نوت": types.InputMessagesFilterRoundVideo, "فایل": types.InputMessagesFilterDocument,
        "عکس": types.InputMessagesFilterPhotos, "مخاطب": types.InputMessagesFilterContacts,
        "": None,
    }

    def _mk_global(kind, flt):
        async def h(event, arg):
            q = arg.strip()
            msgs = [x async for x in C().iter_messages(None, search=q, filter=flt, limit=10)] if flt else \
                [x async for x in C().iter_messages(None, search=q, limit=10)] if q else []
            if not q and not flt:
                return await say(event, f"❌ کلمه را جلوی دستور بنویس.")
            lines = [f"{i}. {(x.raw_text or '[مدیا]')[:40]}\n   {link_of(x)}" for i, x in enumerate(msgs, 1)]
            await say(event, f"🔎 نتایج ({kind or 'همه'}):\n" + ("\n".join(lines) or "چیزی پیدا نشد."))
        return h

    for k, f in FILTERS.items():
        cmd(f"جست و جو همگانی {k}".strip(), args=True)(_mk_global(k, f))

    @cmd("جست و جو", args=True)
    async def c_count(event, arg):
        q = arg.strip()
        if not q:
            return await say(event, f"❌ مثال: {B.PREFIX}جست و جو سلام  (با ریپلای روی کاربر: تعداد دفعاتی که او گفته)")
        r = await event.get_reply_message()
        res = await C().get_messages(event.chat_id, search=q, from_user=r.sender_id if r else None, limit=1)
        await say(event, f"🔢 «{q}» {res.total} بار " + ("توسط این کاربر " if r else "") + "تکرار شده است.")

    async def _inline(bot, event, arg, label):
        q = arg.strip()
        if not q:
            return await say(event, f"❌ عبارت را جلوی دستور بنویس ({label}).")
        res = await C().inline_query(bot, q)
        if not res:
            return await say(event, "❌ نتیجه‌ای نیامد (ربات را یک‌بار استارت کن).")
        await res[0].click(event.chat_id, reply_to=event.reply_to_msg_id)
        await event.delete()

    cmd("جست و جو موسیقی", args=True)(lambda e, a: _inline("melobot", e, a, "موسیقی"))
    cmd("جست و جو فیلم", args=True)(lambda e, a: _inline("imdb", e, a, "فیلم"))
    cmd("جست و جو تصویر", args=True)(lambda e, a: _inline("bing", e, a, "تصویر"))
    cmd("پرشین میم", args=True)(lambda e, a: _inline("Persian_Meme_Bot", e, a, "میم"))
    B.alias(["سلف گوگل"], "گوگل", args=True)
    B.alias(["ویکی"], "ویکیپدیا", args=True)

    # ═════════════ دانلود ═════════════
    B.alias(["دریافت اهنگ", "دریافت آهنگ"], "gmusic", args=True)
    B.alias(["دریافت ویدئو", "دریافت ویدیو"], "gvideo", args=True)
    B.alias(["دریافت فایل"], "gfile", args=True)

    @cmd("دریافت لیست", args=True)
    async def c_yt_list(event, arg):
        q = arg.strip()
        if not q:
            return await say(event, f"❌ مثال: {B.PREFIX}دریافت لیست MiaPlays")

        def work():
            import yt_dlp
            with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": True, "skip_download": True}) as y:
                return y.extract_info(f"ytsearch10:{q}", download=False).get("entries", [])
        try:
            items = await B.run(work)
        except Exception as e:
            return await say(event, f"❌ {type(e).__name__} (pip install yt-dlp)")
        lines = [f"{i}. {it.get('title', '')[:60]}\n   https://youtu.be/{it.get('id')}" for i, it in enumerate(items, 1)]
        await say(event, "📺 نتایج:\n" + "\n".join(lines) + f"\n\nدانلود: {B.PREFIX}دریافت ویدئو لینک")

    @cmd("دریافت گیت", args=True)
    async def c_git(event, arg):
        r = await event.get_reply_message()
        link = (arg.strip() or (r.raw_text.strip() if r else "")).split()[0] if (arg.strip() or r) else ""
        mt = re.match(r"https?://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/.*)?$", link)
        if not mt:
            return await say(event, f"❌ مثال: {B.PREFIX}دریافت گیت https://github.com/user/repo")
        url = f"https://github.com/{mt.group(1)}/{mt.group(2)}/archive/HEAD.zip"

        def get():
            req = urllib.request.Request(url, headers={"User-Agent": "TopySelf"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read(60 * 1024 * 1024 + 1)
            if len(data) > 60 * 1024 * 1024:
                raise ValueError("حجم بیش از ۶۰ مگابایت")
            return data
        await say(event, "⏳ در حال دریافت…")
        try:
            data = await B.run(get)
        except Exception as e:
            return await say(event, f"❌ {e}")
        bio = io.BytesIO(data)
        bio.name = f"{mt.group(2)}.zip"
        await C().send_file(event.chat_id, bio, caption=f"📦 {mt.group(1)}/{mt.group(2)}", reply_to=event.reply_to_msg_id)
        await event.delete()

    # ═════════════ استوری ═════════════
    B.alias(["دریافت استوری ها"], "استوری", args=True)
    B.alias(["دریافت استوری های پین"], "استوری پین", args=True)
    B.alias(["استوری جدید"], "استوری ارسال", args=True)

    @cmd("دریافت همه استوری ها")
    async def c_all_stories(event, arg):
        from telethon import functions
        if not hasattr(functions, "stories"):
            return await say(event, "❌ Telethon قدیمی است؛ pip install -U telethon")
        res = await C()(functions.stories.GetAllStoriesRequest(next=False, hidden=False))
        n = skipped = 0
        for ps in res.peer_stories:
            for st in ps.stories:
                media = getattr(st, "media", None)
                if media is None:
                    continue
                if getattr(st, "noforwards", False):
                    skipped += 1                      # محتوای محافظت‌شده دانلود نمی‌شود
                    continue
                try:
                    data = await C().download_media(media, file=bytes)
                    bio = io.BytesIO(data)
                    bio.name = "story.mp4" if getattr(media, "document", None) else "story.jpg"
                    await C().send_file(event.chat_id, bio, caption=(getattr(st, "caption", "") or "")[:200],
                                        parse_mode=None)
                    n += 1
                except Exception:
                    log.debug("story dl failed", exc_info=True)
                if n >= 30:
                    break
        await say(event, f"✅ {n} استوری ارسال شد." + (f"\n🔒 {skipped} مورد محافظت‌شده بود و دانلود نشد." if skipped else ""))

    return {"handlers": [], "loops": []}
