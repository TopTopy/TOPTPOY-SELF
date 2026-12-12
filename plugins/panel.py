"""
Control panel — every switch of the bot in one inline keyboard.

    پنل            → main menu
    روشن <قابلیت>  → force on
    خاموش <قابلیت> → force off
"""
from __future__ import annotations

from typing import Any

from telethon import events
from telethon.tl.custom import Button

from core.decorators import command, registry
from core.features import FEATURES, FEATURE_MAP, GROUPS
from core.utils import esc, fa_num, jalali_long, clock_str

CB = "nx"


def _status_icon(value: bool) -> str:
    return "🟢" if value else "⚪️"


def _find_feature(name: str) -> Any:
    name = (name or "").strip().lower()
    if name in FEATURE_MAP:
        return FEATURE_MAP[name]
    for feature in FEATURES:
        if name in {feature.label.lower(), feature.key.lower()}:
            return feature
    for feature in FEATURES:
        if name and (name in feature.label.lower() or name in feature.key.lower()):
            return feature
    return None


async def _main_view(bot: Any) -> tuple[str, list[list[Any]]]:
    db_size = await bot.db.db_size() if bot.db.connected else "قطع"
    on_count = sum(1 for f in FEATURES if bot.feature(f.key))
    me = bot.me
    text = (
        "⚙️ <b>NEXUS CONTROL PANEL</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"👤 اکانت: <b>{esc(getattr(me, 'first_name', '?'))}</b> "
        f"<code>{getattr(me, 'id', 0)}</code>\n"
        f"⏱ آپتایم: <code>{bot.uptime()}</code>\n"
        f"🔌 پلاگین: <b>{fa_num(len(bot.plugins))}</b> · "
        f"دستور: <b>{fa_num(len(registry.commands))}</b>\n"
        f"🗄 دیتابیس: <b>{db_size}</b>\n"
        f"🎚 قابلیت فعال: <b>{fa_num(on_count)}</b> از {fa_num(len(FEATURES))}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"🕒 {clock_str()} · {jalali_long()}"
    )
    rows = [
        [Button.inline(f"{GROUPS['profile']} 👤", f"{CB}:g:profile".encode()),
         Button.inline(f"{GROUPS['privacy']} 🔐", f"{CB}:g:privacy".encode())],
        [Button.inline(f"{GROUPS['presence']} 🟢", f"{CB}:g:presence".encode()),
         Button.inline(f"{GROUPS['automation']} ⚙️", f"{CB}:g:automation".encode())],
        [Button.inline(f"{GROUPS.get('meow', 'بازی میویی')} 🐱", f"{CB}:g:meow".encode()),
         Button.inline(f"{GROUPS.get('format', 'قالب‌بندی')} ✨", f"{CB}:g:format".encode())],
        [Button.inline("📊 آمار", f"{CB}:stats".encode()),
         Button.inline("📋 راهنما", f"{CB}:help".encode())],
        [Button.inline("🔄 بروزرسانی", f"{CB}:m".encode()),
         Button.inline("✖️ بستن", f"{CB}:close".encode())],
    ]
    return text, rows


async def _group_view(bot: Any, group: str) -> tuple[str, list[list[Any]]]:
    features = [f for f in FEATURES if f.group == group]
    lines = [f"⚙️ <b>{GROUPS.get(group, group)}</b>", "━━━━━━━━━━━━━━━━━━"]
    for feature in features:
        state = bot.feature(feature.key)
        lines.append(f"{_status_icon(state)} <b>{feature.label}</b> — <i>{feature.hint}</i>")
    lines.append("━━━━━━━━━━━━━━━━━━\nروی هر دکمه بزن تا روشن/خاموش شود.")

    rows = []
    for feature in features:
        state = bot.feature(feature.key)
        rows.append([Button.inline(f"{'🟢' if state else '⚪️'} {feature.label}", f"{CB}:t:{feature.key}".encode())])
    rows.append([Button.inline("🔙 بازگشت", f"{CB}:m".encode())])
    return "\n".join(lines), rows


async def _stats_view(bot: Any) -> tuple[str, list[list[Any]]]:
    commands = await bot.db.counter("commands")
    messages = await bot.db.counter("messages")
    deleted = await bot.db.table_size("nx_deleted")
    edited = await bot.db.table_size("nx_edited")
    top = await bot.db.top_commands(5)
    top_text = "\n".join(
        f"  {i}. <code>{esc(row['name'])}</code> — {fa_num(row['uses'])}"
        for i, row in enumerate(top, 1)
    ) or "  —"
    text = (
        "📊 <b>آمار زنده</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"⏱ آپتایم: <code>{bot.uptime()}</code>\n"
        f"💬 پیام پردازش‌شده: <b>{fa_num(messages)}</b>\n"
        f"⌨️ دستور اجراشده: <b>{fa_num(commands)}</b>\n"
        f"🗑 آرشیو حذف‌شده: <b>{fa_num(deleted)}</b>\n"
        f"✏️ آرشیو ویرایش: <b>{fa_num(edited)}</b>\n"
        f"🗄 حجم دیتابیس: <b>{await bot.db.db_size()}</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"🏆 پرکاربردترین‌ها:\n{top_text}"
    )
    return text, [[Button.inline("🔙 بازگشت", f"{CB}:m".encode())]]


def _help_pages() -> list[tuple[str, str]]:
    pages: list[tuple[str, str]] = []
    for category, commands in sorted(registry.categories().items()):
        visible = [c for c in commands if not c.hidden]
        if not visible:
            continue
        body = "\n".join(
            f"  • <code>{esc(' / '.join(c.aliases[:3]))}</code> — {esc(c.description)}"
            for c in sorted(visible, key=lambda c: c.name)
        )
        pages.append((category, f"📋 <b>{esc(category)}</b> — {fa_num(len(visible))} دستور\n"
                                f"━━━━━━━━━━━━━━━━━━\n{body}"))
    return pages


def _help_page(index: int = 0) -> tuple[str, list[list[Any]]]:
    pages = _help_pages()
    if not pages:
        return "📭 دستوری ثبت نشده.", [[Button.inline("🔙 بازگشت", f"{CB}:m".encode())]]
    idx = max(0, min(index, len(pages) - 1))
    _, body = pages[idx]
    text = f"{body}\n\n<i>صفحه {fa_num(idx + 1)} از {fa_num(len(pages))}</i>"
    rows = [[
        Button.inline("◀️ قبلی", f"{CB}:h:{max(0, idx - 1)}".encode()),
        Button.inline("بعدی ▶️", f"{CB}:h:{min(len(pages) - 1, idx + 1)}".encode()),
    ], [Button.inline("🔙 بازگشت", f"{CB}:m".encode())]]
    return text, rows


async def _help_view(bot: Any) -> tuple[str, list[list[Any]]]:
    return _help_page(0)


@command("پنل", "panel", "منو", "settings", "تنظیمات", category="هسته", description="پنل کنترل کامل ربات")
async def panel_cmd(ctx: Any) -> None:
    # Prefer bot-side inline panel when BOT_TOKEN panel bot is online (TOP TOPY style)
    try:
        from core.panel_bot import open_panel_inline
        if await open_panel_inline(ctx.bot, ctx):
            try:
                await ctx.delete()
            except Exception:  # noqa: BLE001
                pass
            return
    except Exception:  # noqa: BLE001
        pass
    text, buttons = await _main_view(ctx.bot)
    await ctx.reply(text, buttons=buttons)


@command("راهنما", "help", "دستورات", category="هسته", description="لیست کامل دستورات با دسته‌بندی")
async def help_cmd(ctx: Any) -> None:
    text, buttons = await _help_view(ctx.bot)
    await ctx.reply(text, buttons=buttons)


@command("روشن", "on", category="هسته", description="روشن کردن یک قابلیت")
async def enable_cmd(ctx: Any) -> None:
    feature = _find_feature(ctx.args_str)
    if feature is None:
        await ctx.reply("❓ قابلیت پیدا نشد. اسمش را از <code>پنل</code> بردار.")
        return
    await ctx.bot.set_feature(feature.key, True)
    await ctx.reply(f"🟢 <b>{feature.label}</b> روشن شد.")


@command("خاموش", "off", category="هسته", description="خاموش کردن یک قابلیت")
async def disable_cmd(ctx: Any) -> None:
    feature = _find_feature(ctx.args_str)
    if feature is None:
        await ctx.reply("❓ قابلیت پیدا نشد. اسمش را از <code>پنل</code> بردار.")
        return
    await ctx.bot.set_feature(feature.key, False)
    await ctx.reply(f"⚪️ <b>{feature.label}</b> خاموش شد.")


def setup(bot: Any) -> None:
    @bot.client.on(events.CallbackQuery(pattern=rf"^{CB}:".encode()))
    async def on_callback(event: Any) -> None:
        if event.sender_id != bot.owner_id:
            await event.answer("فقط مالک ربات.", alert=True)
            return

        data = event.data.decode()
        parts = data.split(":")
        action = parts[1] if len(parts) > 1 else "m"

        if action == "close":
            await event.answer("بسته شد")
            try:
                await event.delete()
            except Exception:  # noqa: BLE001
                pass
            return

        await event.answer()
        if action == "g" and len(parts) > 2:
            text, buttons = await _group_view(bot, parts[2])
        elif action == "t" and len(parts) > 2:
            key = parts[2]
            await bot.toggle_feature(key)
            feature = FEATURE_MAP.get(key)
            text, buttons = await _group_view(bot, feature.group if feature else "profile")
        elif action == "stats":
            text, buttons = await _stats_view(bot)
        elif action == "help":
            text, buttons = await _help_view(bot)
        elif action == "h":
            text, buttons = _help_page(int(parts[2]) if len(parts) > 2 else 0)
        else:
            text, buttons = await _main_view(bot)

        try:
            await event.edit(text, buttons=buttons, parse_mode="html", link_preview=False)
        except Exception:  # noqa: BLE001 - message not modified is fine
            pass
