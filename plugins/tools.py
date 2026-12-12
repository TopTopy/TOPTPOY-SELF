"""
Small utilities: translate, text-to-speech, QR, calculator, randomness.
"""
from __future__ import annotations

import ast
import asyncio
import base64
import hashlib
import math
import operator
import os
import random
import re
import tempfile

from core.context import CommandError
from core.decorators import command
from core.utils import esc, fa_num, truncate

QUOTES = [
    "«هرچه پیش آید، خوش آید.»",
    "«صبر، کلید همه‌ی درهای بسته است.»",
    "«آنچه را می‌توانی امروز انجام ده، به فردا مسپار.»",
    "«زندگی مثل دوچرخه‌سواری است؛ برای حفظ تعادل باید حرکت کنی.»",
    "«بزرگ‌ترین ریسک، هیچ ریسکی نکردن است.»",
    "«آرام باش و ادامه بده.»",
    "«کسی که همه‌چیز را امتحان می‌کند، همه‌چیز را نمی‌بازد.»",
    "«به جای لعنت کردن تاریکی، یک شمع روشن کن.»",
]

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_FUNCS = {
    "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "log": math.log, "log10": math.log10, "abs": abs, "round": round,
    "floor": math.floor, "ceil": math.ceil, "exp": math.exp,
}
_CONSTS = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("فقط عدد مجاز است")
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Name) and node.id in _CONSTS:
        return _CONSTS[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        return _FUNCS[node.func.id](*[_eval_node(arg) for arg in node.args])
    raise ValueError("عبارت مجاز نیست")


def safe_eval(expression: str) -> float:
    expression = expression.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    expression = expression.replace("^", "**").replace("×", "*").replace("÷", "/")
    if len(expression) > 200:
        raise ValueError("عبارت خیلی طولانی است")
    tree = ast.parse(expression, mode="eval")
    return _eval_node(tree)


@command("محاسبه", "calc", "ماشین حساب", category="ابزار", description="محاسبه عبارت ریاضی")
async def calc_cmd(ctx) -> None:
    if not ctx.args_str:
        raise CommandError("مثال: <code>محاسبه 12*(3+4)</code>")
    try:
        result = safe_eval(ctx.args_str)
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"عبارت نامعتبر: {esc(exc)}") from exc
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    await ctx.reply(f"🧮 <code>{esc(ctx.args_str)}</code> = <b>{result}</b>")


@command("ترجمه", "translate", "tr", category="ابزار", description="ترجمه متن یا ریپلای")
async def translate_cmd(ctx) -> None:
    text = ctx.args_str
    target = None
    if text and len(text.split()) > 1 and re.fullmatch(r"[a-zA-Z]{2}", text.split()[0]):
        target = text.split()[0].lower()
        text = " ".join(text.split()[1:])
    if not text:
        reply = await ctx.reply_message()
        if reply is None or not reply.raw_text:
            raise CommandError("متن را بده یا روی پیام ریپلای کن.")
        text = reply.raw_text
    if target is None:
        target = "en" if re.search(r"[\u0600-\u06FF]", text) else "fa"

    try:
        from deep_translator import GoogleTranslator
    except ImportError as exc:  # pragma: no cover
        raise CommandError("کتابخانه ترجمه نصب نیست (deep-translator).") from exc

    try:
        translated = await asyncio.to_thread(
            GoogleTranslator(source="auto", target=target).translate, text[:4000]
        )
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"ترجمه ناموفق: {esc(exc)}") from exc

    await ctx.reply(
        f"🌐 <b>ترجمه ({esc(target)})</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"{esc(truncate(translated, 3500))}"
    )


@command("صدا", "tts", "گوینده", category="ابزار", description="تبدیل متن به ویس فارسی")
async def tts_cmd(ctx) -> None:
    text = ctx.args_str
    if not text:
        reply = await ctx.reply_message()
        text = reply.raw_text if reply is not None else ""
    if not text:
        raise CommandError("متنی برای خواندن بده.")
    try:
        from gtts import gTTS
    except ImportError as exc:  # pragma: no cover
        raise CommandError("gTTS نصب نیست.") from exc

    path = os.path.join(tempfile.gettempdir(), f"tts-{random.randint(1000, 9999)}.mp3")
    try:
        await asyncio.to_thread(lambda: gTTS(text=text[:600], lang="fa").save(path))
        await ctx.send_file(path, voice_note=True, caption="🔊")
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"ساخت صدا ناموفق: {esc(exc)}") from exc
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


@command("کیوآر", "qr", "qrcode", category="ابزار", description="ساخت QR از متن/لینک")
async def qr_cmd(ctx) -> None:
    text = ctx.args_str
    if not text:
        reply = await ctx.reply_message()
        text = reply.raw_text if reply is not None else ""
    if not text:
        raise CommandError("متن یا لینک را بده.")
    try:
        import qrcode
    except ImportError as exc:  # pragma: no cover
        raise CommandError("qrcode نصب نیست.") from exc

    path = os.path.join(tempfile.gettempdir(), f"qr-{random.randint(1000, 9999)}.png")
    try:
        image = await asyncio.to_thread(qrcode.make, text[:900])
        await asyncio.to_thread(image.save, path)
        await ctx.send_file(path, caption=f"🔗 {truncate(text, 60)}")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


@command("تاس", "dice", category="ابزار", description="پرتاب تاس")
async def dice_cmd(ctx) -> None:
    value = random.randint(1, 6)
    faces = {1: "⚀", 2: "⚁", 3: "⚂", 4: "⚃", 5: "⚄", 6: "⚅"}
    await ctx.reply(f"{faces[value]} تاس: <b>{fa_num(value)}</b>")


@command("شیر یا خط", "coin", "سکه", category="ابزار", description="شیر یا خط")
async def coin_cmd(ctx) -> None:
    await ctx.reply(random.choice(["🪙 شیر", "🪙 خط"]))


@command("رندوم", "random", category="ابزار", description="عدد تصادفی بین دو عدد")
async def random_cmd(ctx) -> None:
    low, high = 1, 100
    if len(ctx.args) >= 2 and ctx.args[0].lstrip("-").isdigit() and ctx.args[1].lstrip("-").isdigit():
        low, high = int(ctx.args[0]), int(ctx.args[1])
        if low > high:
            low, high = high, low
    await ctx.reply(f"🎲 <b>{fa_num(random.randint(low, high))}</b> <i>(بین {fa_num(low)} و {fa_num(high)})</i>")


@command("جمله", "quote", "فال", category="ابزار", description="یک جمله تصادفی")
async def quote_cmd(ctx) -> None:
    await ctx.reply(f"💬 {esc(random.choice(QUOTES))}")


@command("هش", "hash", category="ابزار", description="هش متن (md5/sha256)")
async def hash_cmd(ctx) -> None:
    text = ctx.args_str
    if not text:
        reply = await ctx.reply_message()
        text = reply.raw_text if reply is not None else ""
    if not text:
        raise CommandError("متن را بده.")
    md5 = hashlib.md5(text.encode()).hexdigest()
    sha = hashlib.sha256(text.encode()).hexdigest()
    await ctx.reply(
        "🔐 <b>هش</b>\n"
        f"MD5: <code>{md5}</code>\n"
        f"SHA256: <code>{sha}</code>"
    )


@command("بیس64", "b64", category="ابزار", description="Base64 encode/decode")
async def b64_cmd(ctx) -> None:
    if not ctx.args:
        raise CommandError("مثال: <code>بیس64 encode hello</code>")
    mode = ctx.args[0].lower()
    payload = " ".join(ctx.args[1:])
    if not payload:
        raise CommandError("متن را بده.")
    if mode in {"encode", "کد"}:
        result = base64.b64encode(payload.encode()).decode()
    else:
        try:
            result = base64.b64decode(payload).decode(errors="replace")
        except Exception as exc:  # noqa: BLE001
            raise CommandError(f"دیکد ناموفق: {esc(exc)}") from exc
    await ctx.reply(f"<code>{esc(result)}</code>")


# --------------------------------------------------------------------------- Morse
_MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.",
    "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
    "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
    " ": "/", ".": ".-.-.-", ",": "--..--", "?": "..--..", "!": "-.-.--",
}
_MORSE_REV = {v: k for k, v in _MORSE.items()}


@command("مورس", "morse", category="ابزار", description="تبدیل متن به مورس و برعکس")
async def morse_cmd(ctx) -> None:
    text = ctx.args_str
    if not text:
        reply = await ctx.reply_message()
        text = reply.raw_text if reply is not None else ""
    if not text:
        raise CommandError("متن را بده یا روی پیام ریپلای کن.")

    # detect if already morse
    if all(ch in ".-/ " for ch in text.strip()):
        parts = text.strip().split()
        decoded = "".join(_MORSE_REV.get(p, "?") for p in parts)
        await ctx.reply(f"📡 <b>از مورس:</b>\n<code>{esc(decoded)}</code>")
    else:
        encoded = " ".join(_MORSE.get(ch.upper(), ch) for ch in text)
        await ctx.reply(f"📡 <b>به مورس:</b>\n<code>{esc(encoded)}</code>")


# --------------------------------------------------------------------------- Calendar (Jalali)
@command("تقویم", "calendar", "تاریخ", category="ابزار", description="تاریخ امروز (شمسی و میلادی)")
async def calendar_cmd(ctx) -> None:
    from core.utils import now, jalali_long, jalali_date, weekday_fa, clock_str, moon_or_sun
    dt = now(ctx.bot.config.timezone)
    await ctx.reply(
        f"📅 <b>تقویم</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📆 شمسی: <b>{jalali_long(dt)}</b>\n"
        f"🔢 عددی: <code>{jalali_date(dt)}</code>\n"
        f"🌍 میلادی: <code>{dt.strftime('%Y-%m-%d')}</code>\n"
        f"📌 روز: <b>{weekday_fa(dt)}</b>\n"
        f"🕒 ساعت: <code>{clock_str(dt)}</code> {moon_or_sun(dt)}\n"
        f"🌐 منطقه: <code>{esc(ctx.bot.config.timezone)}</code>"
    )


# --------------------------------------------------------------------------- Wikipedia
@command("ویکی", "wiki", "ویکیپدیا", category="ابزار", description="خلاصه ویکی‌پدیا")
async def wiki_cmd(ctx) -> None:
    query = ctx.args_str
    if not query:
        raise CommandError("موضوع را بنویس. مثال: <code>.ویکی تهران</code>")
    try:
        import urllib.parse
        import urllib.request
        import json

        lang = "fa" if re.search(r"[\u0600-\u06FF]", query) else "en"
        title = urllib.parse.quote(query)
        url = (
            f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{title}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "MeowNexus/4.3"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode())
        extract = data.get("extract") or "خلاصه‌ای یافت نشد."
        page_url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
        title_out = data.get("title") or query
        text = (
            f"📖 <b>{esc(title_out)}</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{esc(truncate(extract, 1200))}"
        )
        if page_url:
            text += f"\n\n🔗 <a href=\"{esc(page_url)}\">مشاهده در ویکی‌پدیا</a>"
        await ctx.reply(text)
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"ویکی‌پدیا در دسترس نیست: {esc(exc)}") from exc


# --------------------------------------------------------------------------- Simple search (DuckDuckGo Instant Answer)
@command("گوگل", "search", "جستجو", category="ابزار", description="جستجوی سریع (DuckDuckGo)")
async def search_cmd(ctx) -> None:
    query = ctx.args_str
    if not query:
        raise CommandError("عبارت جستجو را بنویس.")
    try:
        import urllib.parse
        import urllib.request
        import json

        q = urllib.parse.quote(query)
        url = f"https://api.duckduckgo.com/?q={q}&format=json&no_html=1&skip_disambig=1"
        req = urllib.request.Request(url, headers={"User-Agent": "MeowNexus/4.3"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode())

        abstract = data.get("AbstractText") or ""
        heading = data.get("Heading") or query
        source = data.get("AbstractURL") or ""
        related = data.get("RelatedTopics") or []

        lines = [f"🔎 <b>{esc(heading)}</b>", "━━━━━━━━━━━━━━━━━━"]
        if abstract:
            lines.append(esc(truncate(abstract, 800)))
        else:
            # fallback to first related topics
            count = 0
            for item in related:
                if isinstance(item, dict) and item.get("Text"):
                    lines.append(f"• {esc(truncate(item['Text'], 180))}")
                    count += 1
                    if count >= 5:
                        break
            if count == 0:
                lines.append("نتیجه‌ای پیدا نشد. سعی کن عبارت دقیق‌تری بزنی.")
        if source:
            lines.append(f"\n🔗 <a href=\"{esc(source)}\">منبع</a>")
        await ctx.reply("\n".join(lines))
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"جستجو ناموفق: {esc(exc)}") from exc


# --------------------------------------------------------------------------- To letters (number → Persian words) simple helper
_ONES = ["", "یک", "دو", "سه", "چهار", "پنج", "شش", "هفت", "هشت", "نه"]
_TENS = ["", "ده", "بیست", "سی", "چهل", "پنجاه", "شصت", "هفتاد", "هشتاد", "نود"]
_TEENS = ["ده", "یازده", "دوازده", "سیزده", "چهارده", "پانزده", "شانزده", "هفده", "هجده", "نوزده"]
_HUNDREDS = ["", "صد", "دویست", "سیصد", "چهارصد", "پانصد", "ششصد", "هفتصد", "هشتصد", "نهصد"]


def _three_digits(n: int) -> str:
    if n == 0:
        return ""
    h, rem = divmod(n, 100)
    t, o = divmod(rem, 10)
    parts = []
    if h:
        parts.append(_HUNDREDS[h])
    if t == 1:
        parts.append(_TEENS[o])
    else:
        if t:
            parts.append(_TENS[t])
        if o:
            parts.append(_ONES[o])
    return " و ".join(parts)


@command("به حروف", "to words", "حروف", category="ابزار", description="عدد را به حروف فارسی بنویس")
async def to_words_cmd(ctx) -> None:
    raw = (ctx.args_str or "").strip().translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    if not raw or not raw.lstrip("-").isdigit():
        raise CommandError("یک عدد بنویس. مثال: <code>.به حروف 1234</code>")
    n = int(raw)
    if abs(n) > 999_999_999_999:
        raise CommandError("عدد خیلی بزرگ است.")
    if n == 0:
        await ctx.reply("0️⃣ <b>صفر</b>")
        return
    sign = "منفی " if n < 0 else ""
    n = abs(n)
    scales = [("", 1), ("هزار", 1000), ("میلیون", 1_000_000), ("میلیارد", 1_000_000_000)]
    parts = []
    for name, scale in reversed(scales):
        chunk = n // scale
        if chunk:
            parts.append(f"{_three_digits(chunk)} {name}".strip())
            n %= scale
    await ctx.reply(f"🔢 <b>{sign}{' و '.join(parts)}</b>")


# --------------------------------------------------------------------------- HTTP helper
async def _http_json(url: str, timeout: int = 10) -> dict:
    import urllib.request
    import json

    req = urllib.request.Request(url, headers={"User-Agent": "MeowNexus/4.3"})
    def _fetch():
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    return await asyncio.to_thread(_fetch)


# --------------------------------------------------------------------------- Weather (wttr.in)
@command("هوا", "weather", "آب و هوا", category="ابزار", description="وضعیت آب‌وهوا")
async def weather_cmd(ctx) -> None:
    city = (ctx.args_str or "Tehran").strip()
    try:
        import urllib.parse
        q = urllib.parse.quote(city)
        data = await _http_json(f"https://wttr.in/{q}?format=j1")
        cur = data["current_condition"][0]
        area = data.get("nearest_area", [{}])[0]
        name = area.get("areaName", [{}])[0].get("value", city)
        country = area.get("country", [{}])[0].get("value", "")
        temp = cur.get("temp_C", "?")
        feels = cur.get("FeelsLikeC", "?")
        hum = cur.get("humidity", "?")
        wind = cur.get("windspeedKmph", "?")
        desc = (cur.get("lang_fa") or cur.get("weatherDesc") or [{}])[0].get("value", "")
        forecast = data.get("weather", [])[:3]
        lines = [
            f"🌤 <b>آب‌وهوا — {esc(name)}</b> {esc(country)}",
            "━━━━━━━━━━━━━━━━━━",
            f"🌡 دما: <b>{temp}°C</b> (احساس {feels}°C)",
            f"💧 رطوبت: {hum}% · 💨 باد: {wind} km/h",
            f"📝 {esc(desc)}",
            "",
            "📅 پیش‌بینی:",
        ]
        for day in forecast:
            lines.append(
                f"• {day.get('date')}: "
                f"↓{day.get('mintempC')}° ↑{day.get('maxtempC')}°"
            )
        await ctx.reply("\n".join(lines))
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"آب‌وهوا در دسترس نیست: {esc(exc)}") from exc


# --------------------------------------------------------------------------- Prices (Nobitex / TGJU-style free endpoints)
@command("قیمت", "price", category="ابزار", description="قیمت دلار و طلا")
async def price_cmd(ctx) -> None:
    lines = ["💰 <b>قیمت‌ها</b>", "━━━━━━━━━━━━━━━━━━"]
    try:
        data = await _http_json(
            "https://api.nobitex.ir/market/stats?srcCurrency=usdt&dstCurrency=rls"
        )
        stats = data.get("stats", {}).get("usdt-rls", {})
        latest = stats.get("latest")
        if latest:
            toman = int(float(latest)) // 10
            lines.append(f"💵 تتر/دلار تقریبی: <b>{fa_num(toman):,}</b> تومان".replace(",", "٬"))
    except Exception:
        lines.append("💵 دلار: نامشخص")
    try:
        # secondary free endpoint for gold (may fail)
        data2 = await _http_json("https://api.tgju.org/v1/market/indicator/summary-table-data/geram18")
        rows = data2.get("data") or []
        if rows and isinstance(rows[0], (list, dict)):
            price = rows[0][0] if isinstance(rows[0], list) else rows[0].get("p")
            if price:
                lines.append(f"🥇 طلا ۱۸: <b>{esc(str(price))}</b>")
    except Exception:
        lines.append("🥇 طلا: موقتاً در دسترس نیست")
    lines.append("\n<i>اعداد تقریبی‌اند و ممکن است چند دقیقه تأخیر داشته باشند.</i>")
    await ctx.reply("\n".join(lines))


# --------------------------------------------------------------------------- Jokes (safe offline set + optional remote)
_JOKES = [
    "می‌گن برنامه‌نویس‌ها شب‌ها نمی‌خوابن… نه، دیباگ می‌کنن 😄",
    "به ربات گفتم جوک بگو، گفت: ۴۰۴ Joke Not Found",
    "تلگرام اومد گفت پینگت بالاست؛ گفتم عشقم بالاست ❤️",
    "کد نوشتم، کار کرد… ترسیدم دوباره دست نزنم.",
    "گفتم سلف‌بات بسازم، سلف‌بات گفت اول خودتو بساز 🤖",
    "دشمن اومد پیام داد؛ من میوتش کردم. پایان داستان.",
    "ساعت بیو روشن کردم؛ همه فکر کردن تایم‌زونم زندگیمه.",
]


@command("جوک", "joke", category="ابزار", description="یک جوک کوتاه")
async def joke_cmd(ctx) -> None:
    await ctx.reply(f"😂 {esc(random.choice(_JOKES))}")


# --------------------------------------------------------------------------- Domain / IP
@command("دامنه", "domain", "آیپی", category="ابزار", description="آیپی دامنه یا اطلاعات host")
async def domain_cmd(ctx) -> None:
    host = (ctx.args_str or "").strip().split()[0] if ctx.args_str else ""
    if not host:
        raise CommandError("دامنه یا آیپی بده. مثال: <code>.دامنه google.com</code>")
    host = host.replace("https://", "").replace("http://", "").split("/")[0]
    import socket
    try:
        infos = await asyncio.to_thread(socket.getaddrinfo, host, None)
        ips = sorted({item[4][0] for item in infos})
        lines = [f"🌐 <b>{esc(host)}</b>", "━━━━━━━━━━━━━━━━━━"]
        for ip in ips[:8]:
            lines.append(f"• <code>{esc(ip)}</code>")
        await ctx.reply("\n".join(lines) if ips else "آیپی پیدا نشد.")
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"خطا: {esc(exc)}") from exc


# --------------------------------------------------------------------------- Adhan (Aladhan API)
@command("اذان", "adhan", "اوقات شرعی", category="ابزار", description="اوقات شرعی شهر")
async def adhan_cmd(ctx) -> None:
    city = (ctx.args_str or "Tehran").strip()
    country = "Iran"
    # allow "شهر کشور"
    parts = city.split()
    if len(parts) >= 2 and parts[-1].isalpha() and len(parts[-1]) > 2:
        # heuristic: last token country if Latin
        if re.fullmatch(r"[A-Za-z]+", parts[-1]):
            country = parts[-1]
            city = " ".join(parts[:-1])
    try:
        import urllib.parse
        c = urllib.parse.quote(city)
        co = urllib.parse.quote(country)
        url = (
            f"https://api.aladhan.com/v1/timingsByCity?city={c}&country={co}&method=7"
        )
        data = await _http_json(url)
        t = data["data"]["timings"]
        date = data["data"]["date"]["readable"]
        await ctx.reply(
            f"🕌 <b>اوقات شرعی — {esc(city)}</b>\n"
            f"📅 {esc(date)}\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"🌤 سحر: <code>{t.get('Imsak')}</code>\n"
            f"🌅 اذان صبح: <code>{t.get('Fajr')}</code>\n"
            f"☀️ طلوع: <code>{t.get('Sunrise')}</code>\n"
            f"🕰 ظهر: <code>{t.get('Dhuhr')}</code>\n"
            f"🌥 عصر: <code>{t.get('Asr')}</code>\n"
            f"🌇 مغرب: <code>{t.get('Maghrib')}</code>\n"
            f"🌙 عشا: <code>{t.get('Isha')}</code>"
        )
    except Exception as exc:  # noqa: BLE001
        raise CommandError(f"اوقات شرعی در دسترس نیست: {esc(exc)}") from exc
