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
    ("بازی میو", "", [
        ("میو", "AutoMeow\n» automeow instant | schedule [1-90] | off\n» میو روشن | میو خاموش | میو زمان‌دار"),
        ("ماهی", "AutoFish\n» autofish sell|feed|fridge instant|schedule\n» ماهی فروش | ماهی پیشی | ماهی یخچال"),
        ("یخچال", "AutoFridge\n» autofridge sell|feed instant|schedule\n» یخچال روشن | یخچال خاموش"),
        ("نجات", "AutoCatch\n» autocatch on|off\n» نجات روشن | نجات خاموش"),
        ("خفاش", "AutoBat\n» autobat on|off\n» /autobat delay 2"),
    ]),
    ("هوش و دانلود", "", [
        ("هوش مصنوعی", "GPT\n» gpt متن — تک‌پاسخ\n» mygpt متن — گفتگوی پیوسته\n» badgpt / mybadgpt — لحن تند\n» پاک gpt\nنیاز: AI_API_KEY در ENV"),
        ("دانلود", "» دانلود لینک | dl لینک\n» gmedia لینک | gvideo لینک\n» gmusic نام یا لینک | searchmusic نام\n» استوری @user"),
    ]),
    ("ابزار اطلاعات", "", [
        ("IP و شبکه", "getip 8.8.8.8\n» آیپی ..."),
        ("ارز و کریپتو", "نرخ | نرخ ارز USD\n» کریپتو bitcoin\n» checkwallet آدرس"),
        ("ترب و تبدیل", "سرچ ترب نام کالا\n» فینگیلیش متن\n» ununix 1700000000\n» tounix 2025-01-01 12:30"),
        ("لیست چت", "mychats [تعداد]\n» لیست چت"),
    ]),
    ("متن و ظاهر", "", [
        ("امضا", "امضا روشن | خاموش\nامضا تنظیم متن امضا"),
        ("هشتگ", "هشتگ روشن | خاموش\nهشتگ تنظیم #تگ1 #تگ2"),
        ("نقل قول", "نقل قول روشن | خاموش\n(روی ریپلای‌های خروجی)"),
        ("ترجمه", "ترجمه خودکار en\nترجمه خودکار fa\nترجمه خودکار خاموش"),
        ("حالت متن", "حالت بولد | ایتالیک | ...\nحالت خاموش\nبولد متن"),
    ]),
    ("بنر و کامنت", "", [
        ("بنر", "بنر روشن | خاموش\nبنر افزودن متن\nبنر چت — افزودن همین چت\nبنر لیست | بنر حذف 1\nزمان بنر 20 40"),
        ("کامنت", "کامنت روشن | خاموش\nکامنت افزودن متن\nکامنت کانال — ثبت همین کانال\nکامنت لیست"),
    ]),
    ("امنیت و دشمن", "", [
        ("دشمن و دوست", "از پنل extras:\n» دشمن / دوست (ریپلای یا آیدی)\n» فحش روشن | خاموش | افزودن | هر 3\nفایل اختیاری: data/fosh.txt"),
        ("قفل پیوی", "قفلپیوی روشن | خاموش"),
        ("آنتی‌لاگین", "آنتیلاگین روشن | خاموش"),
        ("فیلتر کلمات", "فیلتر ..."),
        ("ضد حذف / ویرایش", "ضدحذف | ضدویرایش"),
    ]),
    ("خودکار و پیوی", "", [
        ("منشی", "منشی روشن | خاموش\nتنظیم متن منشی از پنل"),
        ("پاسخ خودکار", "پاسخ ..."),
        ("خوش‌آمد", "خوشامد — افزودن گروه از پنل"),
        ("آنلاین", "آنلاین روشن | خاموش"),
        ("تکرار پیام", "سلف 10 متن\nسلف خاموش"),
    ]),
    ("بکاپ و وضعیت", "", [
        ("بکاپ تنظیمات", "بکاپ تنظیمات\nبازیابی تنظیمات (ریپلای روی zip)"),
        ("وضعیت", "status | وضعیت | help"),
        ("پنل", "پنل — پنل مدیریت سلف\n.پنل 1..4 در تک‌سشن متنی"),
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


def build_view(path: str = "0"):
    """Return (text, list[list[Button]]). path like '0' | '2' | '2:1'"""
    parts = _path_parts(path)
    if not parts:
        rows = []
        pair = []
        for i, (name, ic, _) in enumerate(TREE):
            pair.append(Button.inline((f"{ic} {name}".strip() if ic else name), f"hlp:{i}".encode()))
            if len(pair) == 2:
                rows.append(pair); pair = []
        if pair:
            rows.append(pair)
        rows.append([Button.inline("• بستن •", b"hlp:x")])
        return home_text(), rows

    si = parts[0]
    if si < 0 or si >= len(TREE):
        return home_text(), [[Button.inline("• بازگشت •", b"hlp:0")]]

    if len(parts) == 1:
        items = TREE[si][2]
        rows, pair = [], []
        for i, (n, _) in enumerate(items):
            pair.append(Button.inline(n, f"hlp:{si}:{i}".encode()))
            if len(pair) == 2:
                rows.append(pair); pair = []
        if pair:
            rows.append(pair)
        rows.append([
            Button.inline("• بازگشت •", b"hlp:0"),
            Button.inline("• بستن •", b"hlp:x"),
        ])
        return section_text(si), rows

    ii = parts[1]
    items = TREE[si][2]
    if ii < 0 or ii >= len(items):
        return section_text(si), [[Button.inline("• بازگشت •", f"hlp:{si}".encode())]]
    return item_text(si, ii), [[
        Button.inline("• بازگشت •", f"hlp:{si}".encode()),
        Button.inline("• بستن •", b"hlp:x"),
    ]]



def _kb_for(owner: int, path: str):
    text, raw_rows = build_view(path)
    kb = []
    for row in raw_rows:
        kb_row = []
        for b in row:
            d = (b.data or b"").decode(errors="ignore")
            if d in ("hlp:x", "x") or d.endswith(":x") or d == "hlp:x":
                cb = f"hlp|{owner}|x"
            else:
                # original builder uses hlp:PATH
                pth = d[4:] if d.startswith("hlp:") else d
                if not pth:
                    pth = "0"
                cb = f"hlp|{owner}|{pth}"
            kb_row.append(Button.inline(b.text, cb.encode()))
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
            text, kb = _kb_for(owner, "0")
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
            view_path = "0" if path in ("", "0") else path
            text, kb = _kb_for(owner, view_path)
            await ev.edit(text, buttons=kb, link_preview=False)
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
    text, _ = build_view("0")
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
