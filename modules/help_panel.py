# -*- coding: utf-8 -*-
"""پنل راهنمای اینلاین سلسله‌مراتبی (سبک TOP TOPY / selff).

کاربر:  راهنما  |  .راهنما
ربات مدیریت: InlineQuery با متن help / راهنما
کال‌بک: hlp|{owner}|{path}   مثلاً hlp|123|0  یا  hlp|123|2:1
"""
from __future__ import annotations

import logging
from telethon import events, Button
from telethon.tl.types import InputWebDocument

log = logging.getLogger("help_panel")

SEP = "\n────────────────\n"
P = ""  # دستورها بدون نقطه هم کار می‌کنند

TREE = [
    ("بازی", "", [
        ("میو", "automeow instant | schedule 30 | off\nمیو روشن | میو خاموش | میو زمان‌دار"),
        ("ماهی", "autofish sell|feed|fridge instant|schedule\nماهی فروش | ماهی پیشی | ماهی یخچال"),
        ("یخچال", "autofridge sell|feed instant|schedule\nیخچال روشن | یخچال خاموش"),
        ("نجات", "autocatch on|off\nنجات روشن | نجات خاموش"),
        ("خفاش", "autobat on|off\nautobat delay 2"),
        ("پیشی", "غذادادن به پیشی از پنل بازی یا دستور ماهی"),
    ]),
    ("هوش و دانلود", "", [
        ("هوش مصنوعی", "gpt متن\nmygpt متن\nbadgpt متن | mybadgpt متن\nپاک gpt\nنیاز: AI_API_KEY"),
        ("دانلود", "دانلود لینک | dl لینک\ngmedia لینک | gvideo لینک\ngmusic نام | searchmusic نام"),
        ("استوری", "استوری @user\nاستوری همه @user"),
    ]),
    ("ابزار", "", [
        ("پینگ و اطلاعات", "پینگ | ping\nاطلاعات | من | آیدی"),
        ("IP", "getip 8.8.8.8\nآیپی 1.1.1.1"),
        ("ارز و کریپتو", "نرخ | نرخ ارز USD\nکریپتو bitcoin\ncheckwallet آدرس"),
        ("ترب و تبدیل", "سرچ ترب نام کالا\nفینگیلیش متن\nکیبورد فارسی متن\nکیبورد انگلیسی متن\nununix 1700000000\ntounix 2025-01-01 12:30"),
        ("لیست چت", "mychats 20\nلیست چت"),
        ("ماشین حساب", "حساب 2+2*3\nپسورد 16"),
        ("تاریخ و ساعت", "ساعت | تاریخ\nتبدیل تاریخ 1404/1/1"),
        ("اخبار و آب‌وهوا", "آب‌وهوا تهران\nاخبار"),
    ]),
    ("متن و ظاهر", "", [
        ("امضا", "امضا روشن | خاموش\nامضا تنظیم متن"),
        ("هشتگ", "هشتگ روشن | خاموش\nهشتگ تنظیم #تگ1 #تگ2"),
        ("نقل قول", "نقل قول روشن | خاموش"),
        ("ترجمه", "ترجمه خودکار en\nترجمه خودکار fa\nترجمه خودکار خاموش\nترجمه fa (ریپلای)"),
        ("حالت متن", "حالت بولد | ایتالیک | اسپویلر | کد\nحالت خاموش\nبولد متن"),
        ("ساعت پروفایل", "ساعت نام روشن | خاموش\nساعت بیو روشن | خاموش\nفونت ساعت از پنل"),
        ("حالت مخفی", "حالت مخفی روشن | خاموش"),
    ]),
    ("بنر و کامنت", "", [
        ("بنر", "بنر روشن | خاموش\nبنر افزودن متن\nبنر چت\nبنر لیست | بنر حذف 1\nزمان بنر 20 40"),
        ("کامنت", "کامنت روشن | خاموش\nکامنت افزودن متن\nکامنت کانال\nکامنت لیست"),
        ("کامنت اول", "از پنل: کامنت اول"),
    ]),
    ("امنیت", "", [
        ("دشمن و دوست", "دشمن (ریپلای یا آیدی)\nدوست (ریپلای یا آیدی)\nلیست دشمن | حذف دشمن"),
        ("فحش خودکار", "فحش روشن | خاموش\nفحش افزودن متن\nفحش هر 3\ndata/fosh.txt"),
        ("قفل پیوی", "قفلپیوی روشن | خاموش\nسکوت پیوی روشن | خاموش"),
        ("آنتی‌لاگین", "آنتیلاگین روشن | خاموش"),
        ("فیلتر کلمات", "فیلتر روشن | خاموش\nفیلتر افزودن کلمه"),
        ("ضد حذف و ویرایش", "ضدحذف روشن | خاموش\nضدویرایش روشن | خاموش"),
        ("عضویت اجباری", "عضویت اجباری روشن | خاموش"),
        ("رصد و سکوت", "رصد (ریپلای)\nسکوت (ریپلای)"),
    ]),
    ("خودکار", "", [
        ("منشی", "منشی روشن | خاموش\nتنظیم منشی متن"),
        ("پاسخ خودکار", "افزودن پاسخ کلمه,جواب\nحذف پاسخ کلمه\nلیست پاسخ\nپاسخ خودکار روشن | خاموش"),
        ("خوش‌آمد", "خوشامد روشن | خاموش\nمتن خوشامد ..."),
        ("آنلاین", "آنلاین روشن | خاموش"),
        ("تکرار پیام", "سلف 10 متن\nسلف خاموش"),
        ("واکنش", "واکنش روشن | خاموش\nواکنش ایموجی"),
        ("تیک و تگ", "تیک روشن | خاموش\nتگ روشن | خاموش"),
        ("حذف خودکار", "حذف خودکار روشن | خاموش\nزمان حذف 30"),
        ("جوین", "جوین لینک\nخروج"),
    ]),
    ("بکاپ و سیستم", "", [
        ("بکاپ تنظیمات", "بکاپ تنظیمات\nبازیابی تنظیمات (ریپلای روی فایل)"),
        ("وضعیت", "وضعیت | status | پینگ"),
        ("پنل", "پنل\nراهنما"),
        ("بازنشانی", "از پنل: بازنشانی کامل"),
    ]),
]


def _path_parts(path: str):
    path = (path or "0").strip()
    if not path or path == "0":
        return []
    out = []
    for p in path.split(":"):
        if p == "":
            continue
        out.append(int(p))
    return out


def home_text() -> str:
    return (
        "**راهنمای SelfSazNuLlBot**\n\n"
        "یک بخش را انتخاب کن. همهٔ دستورها **بدون نقطه** هم کار می‌کنند.\n"
        "مثال: `gpt سلام` · `بنر روشن` · `پنل`"
    )


def section_text(si: int) -> str:
    name, ic, items = TREE[si]
    title = f"{ic} {name}".strip() if ic else name
    lines = [f"**راهنمای {title}**", "", "یک مورد را انتخاب کن:"]
    for i, (n, _) in enumerate(items, 1):
        lines.append(f"{i}. {n}")
    return "\n".join(lines)


def item_text(si: int, ii: int) -> str:
    name, ic, items = TREE[si]
    title, body = items[ii]
    head = f"{ic} {name}".strip() if ic else name
    return f"**{head} › {title}**\n\n{body}"


def build_view(path: str = "h"):
    """Return (text, rows of (label, path_key)).
    h = home, sN = section, iN:M = item, x = close.
    Section 0 must not use path '0' (that used to rebuild home).
    """
    path = (path or "h").strip()
    if path in ("", "h", "0"):
        rows, pair = [], []
        for i, (name, ic, _) in enumerate(TREE):
            label = f"{ic} {name}".strip() if ic else name
            pair.append((label, f"s{i}"))
            if len(pair) == 2:
                rows.append(pair)
                pair = []
        if pair:
            rows.append(pair)
        rows.append([("بستن", "x")])
        return home_text(), rows

    if path.startswith("s") and ":" not in path:
        try:
            si = int(path[1:])
        except ValueError:
            si = -1
        if si < 0 or si >= len(TREE):
            return home_text(), [[("بازگشت", "h")]]
        items = TREE[si][2]
        rows, pair = [], []
        for i, (n, _) in enumerate(items):
            pair.append((n[:28], f"i{si}:{i}"))
            if len(pair) == 2:
                rows.append(pair)
                pair = []
        if pair:
            rows.append(pair)
        rows.append([("بازگشت", "h"), ("بستن", "x")])
        return section_text(si), rows

    if path.startswith("i") and ":" in path:
        try:
            left, right = path[1:].split(":", 1)
            si, ii = int(left), int(right)
        except ValueError:
            return home_text(), [[("بازگشت", "h")]]
        items = TREE[si][2] if 0 <= si < len(TREE) else []
        if ii < 0 or ii >= len(items):
            return section_text(si) if 0 <= si < len(TREE) else home_text(), [[("بازگشت", f"s{si}" if 0 <= si < len(TREE) else "h")]]
        return item_text(si, ii), [[("بازگشت", f"s{si}"), ("بستن", "x")]]

    return home_text(), [[("بازگشت", "h")]]


def _kb_for(owner: int, path: str):
    text, raw_rows = build_view(path)
    kb = []
    for row in raw_rows:
        kb_row = []
        for label, pth in row:
            cb = f"hlp|{owner}|{pth}"
            kb_row.append(Button.inline(label, cb.encode()))
        kb.append(kb_row)
    return text, kb


def register_help_panel(bot, get_client=None, can_access=None):
    """Register InlineQuery + CallbackQuery on management bot."""

    @bot.on(events.InlineQuery)
    async def _help_inline(ev):
        try:
            q = (ev.text or "").strip().lower()
            # Only claim help-related queries; empty query is handled by userpanel for main panel
            if q not in ("help", "راهنما", "helpmenu", "hm", "guide"):
                return
            owner = ev.sender_id
            if can_access and not can_access(owner):
                await ev.answer([], cache_time=0, private=True,
                               switch_pm="🔐 اول وارد حساب شو", switch_pm_param="start")
                return
            text, kb = _kb_for(owner, "h")
            result = await ev.builder.article(
                title="راهنمای سلف",
                description="منوی راهنمای اینلاین SelfSazNuLlBot",
                text=text,
                buttons=kb,
                link_preview=False,
            )
            await ev.answer([result], cache_time=0, private=True)
        except Exception as e:
            log.warning("help inline: %s", e)

    @bot.on(events.CallbackQuery(pattern=rb"^hlp\|"))
    async def _help_cb(ev):
        try:
            data = ev.data.decode()
            parts = data.split("|", 2)
            if len(parts) < 3:
                return await ev.answer()
            _, owner_s, path = parts
            owner = int(owner_s)
            if ev.sender_id != owner:
                return await ev.answer("❌ این پنل مال شما نیست.", alert=True)
            if path == "x":
                try:
                    await ev.edit("راهنما بسته شد.", buttons=None)
                except Exception:
                    pass
                return await ev.answer()
            view_path = "h" if path in ("", "0", "h") else path
            text, kb = _kb_for(owner, view_path)
            try:
                await ev.edit(text, buttons=kb, link_preview=False)
            except Exception as edit_err:
                if "not modified" in str(edit_err).lower():
                    return await ev.answer()
                raise
            await ev.answer()
        except Exception as e:
            log.warning("help cb: %s", e)
            try:
                await ev.answer("خطا در راهنما", alert=True)
            except Exception:
                pass

    print("[+] Help panel (inline) registered on management bot")


async def open_help_via_inline(client, event, bot_username: str | None):
    """Try open inline help; fallback to text home."""
    if bot_username:
        try:
            uname = bot_username.lstrip("@")
            results = await client.inline_query(uname, "help")
            if results:
                await results[0].click(event.chat_id, reply_to=getattr(event, "reply_to_msg_id", None))
                try:
                    await event.delete()
                except Exception:
                    pass
                return True
        except Exception as e:
            log.info("inline help fallback: %s", e)
    text, _ = build_view("h")
    lines = [text, "", "بخش‌ها:"]
    for i, (name, ic, _) in enumerate(TREE, 1):
        label = f"{ic} {name}".strip() if ic else name
        lines.append(f"{i}. {label}")
    if bot_username:
        lines.append(f"\nبرای منوی دکمه‌ای: در همین چت بنویس  `@{bot_username} help`  و نتیجه را انتخاب کن.")
        lines.append("اگر کار نکرد: BotFather → ربات مدیریت → /setinline (یک placeholder مثل help بگذار).")
    else:
        lines.append("\nیوزرنیم ربات مدیریت پیدا نشد؛ بعد از بالا آمدن ربات دوباره راهنما را بزن.")
    lines.append("جزئیات متنی: `راهنما نام‌بخش`")
    try:
        await event.edit("\n".join(lines))
    except Exception:
        await event.respond("\n".join(lines))
    return False


def is_help_command(text: str) -> bool:
    t = (text or "").replace("\u200c", "").strip().lower()
    if t.startswith("."):
        t = t[1:]
    return t == "راهنما" or t == "help" or t.startswith("راهنما ") or t.startswith("help ")


async def handle_help_command(event, client, uid: int, text: str):
    t = (text or "").replace("\u200c", "").strip()
    if t.startswith("."):
        t = t[1:]
    arg = t.split(None, 1)[1].strip() if " " in t else ""
    bot_username = getattr(client, "help_bot_username", None)
    if not bot_username:
        try:
            from multisession import PANEL_BOT_USERNAME
            bot_username = PANEL_BOT_USERNAME
        except Exception:
            bot_username = None
    if not bot_username:
        import os as _os
        bot_username = _os.environ.get("BOT_USERNAME") or _os.environ.get("PANEL_BOT_USERNAME") or ""
    if bot_username:
        bot_username = str(bot_username).lstrip("@")

    if not arg or arg in ("دکمه", "inline", "اینلاین"):
        await open_help_via_inline(client, event, bot_username)
        return

    # textual deep-link by section/item name
    q = arg.strip()
    for si, (name, ic, items) in enumerate(TREE):
        if q == name or q == ic or q in name:
            await event.respond(section_text(si))
            return
        for ii, (title, body) in enumerate(items):
            if q == title or q in title:
                await event.respond(item_text(si, ii))
                return
    await open_help_via_inline(client, event, bot_username)
