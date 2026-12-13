"""ex3_fiat — مبدل ارز فیات (تومان) و قیمت ارزهای دیجیتال.

الگوی مرجع (SelfHelperBot):
    BTC : 58,709.74 USDT (-0.937%)
    ...
    US Dollar : 302,500
    Euro : 331,250
    azadi : 262,000,000
    emami : 270,000,000

نرخ فیات از API رایگان exchangerate.host (بدون کلید) گرفته میشود و اگر در دسترس
نبود، از نرخ تومانیِ ثابت (IRR) که در همین فایل ذخیره شده استفاده میشود تا
دستور هیچ‌وقت بی‌پاسخ نماند.
"""
import asyncio
import json
import urllib.request

from modules.selff.ex3_base import log

UA = {"User-Agent": "Mozilla/5.0"}

# نام نمایشی ارز (همان الگوی مرجع) → کد ISO
FIAT = {
    "US Dollar": "USD",
    "Euro": "EUR",
    "British Pound": "GBP",
    "Swiss Franc": "CHF",
    "Canadian Dollar": "CAD",
    "Australian Dollar": "AUD",
    "Swedish Krona": "SEK",
    "Norwegian Krone": "NOK",
    "Russian Ruble": "RUB",
    "Thai Baht": "THB",
    "Singapore Dollar": "SGD",
    "Hong Kong Dollar": "HKD",
    "Azerbaijani Manat": "AZN",
    "Armenian Dram": "AMD",
    "Danish Krone": "DKK",
    "UAE Dirham": "AED",
    "Japanese Yen": "JPY",
    "Turkish Lira": "TRY",
    "Chinese Yuan": "CNY",
    "KSA Riyal": "SAR",
    "Indian Rupee": "INR",
    "Ringgit": "MYR",
    "Afghan Afghani": "AFN",
    "Kuwaiti Dinar": "KWD",
    "Iraqi Dinar": "IQD",
    "Bahraini Dinar": "BHD",
    "Omani Rial": "OMR",
    "Qatari Riyal": "QAR",
}

# ارزهای خاص (غیر ISO) که در الگوی مرجع با همین نام میآیند
SPECIAL = {
    "azadi": 262_000_000,
    "emami": 270_000_000,
    "½azadi": 143_500_000,
    "¼azadi": 78_000_000,
    "gerami": 39_000_000,
    "gold18": 26_559_397,
}

# نرخ‌های پشتیبان (تومان به‌ازای ۱ واحد) — وقتی اینترنت/API در دسترس نبود
FALLBACK_IRR = {
    "USD": 302_500, "EUR": 331_250, "GBP": 396_250, "CHF": 361_800, "CAD": 211_900,
    "AUD": 201_550, "SEK": 29_450, "NOK": 30_850, "RUB": 3_680, "THB": 8_910,
    "SGD": 234_450, "HKD": 38_650, "AZN": 177_550, "AMD": 8_380, "DKK": 44_250,
    "AED": 82_350, "JPY": 18_950, "TRY": 5_960, "CNY": 45_400, "SAR": 80_600,
    "INR": 3_250, "MYR": 73_400, "AFN": 4_655, "KWD": 967_300, "IQD": 19_900,
    "BHD": 800_950, "OMR": 791_200, "QAR": 82_850,
}

# کوین‌های دیجیتال → شناسه CoinGecko (همان ۱۰ عدد الگوی مرجع)
CRYPTO = [
    ("BTC", "bitcoin"), ("TON", "the-open-network"), ("NOT", "notcoin"), ("DOGS", "dogs-2"),
    ("ETH", "ethereum"), ("BNB", "binancecoin"), ("ADA", "cardano"), ("TRX", "tron"),
    ("DOGE", "dogecoin"), ("XRP", "ripple"), ("DOT", "polkadot"), ("SHIB", "shiba-inu"),
    ("USDT", "tether"), ("MATIC", "matic-network"), ("HMSTR", "hamster-kombat"),
    ("MAJOR", "major"), ("SOL", "solana"),
]


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


async def _run(fn, *a, **kw):
    """اجرای تابع مسدودکننده در thread جدا (تا حلقهٔ رویداد تلگرام نبندد)."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: fn(*a, **kw))


async def _crypto_data():
    """قیمت ارزهای دیجیتال → list of (symbol, usd, pct24h)."""
    ids = ",".join(c for _, c in CRYPTO)
    try:
        url = (f"https://api.coingecko.com/api/v3/simple/price?ids={ids}"
               f"&vs_currencies=usd&include_24hr_change=true")
        data = await _run(_get, url)
    except Exception:
        log.debug("crypto price fetch failed", exc_info=True)
        return []
    out = []
    for sym, cid in CRYPTO:
        v = data.get(cid) or {}
        usd = v.get("usd")
        pct = v.get("usd_24h_change")
        if usd is None:
            continue
        out.append((sym, float(usd), float(pct) if pct is not None else None))
    return out


async def _fiat_rates(store):
    """نرخ تومانی ارزهای فیات → dict (با کش در store)."""
    cached = store.get("fiat_rates")
    if isinstance(cached, dict) and cached:
        return cached
    try:
        # نرخ USD→IRR در واحد تومان (exchangerate.host پایه را IRR میدهد)
        data = await _run(_get, "https://api.exchangerate.host/latest?base=USD&symbols=IRR")
        irt = (data.get("rates") or {}).get("IRR")
        if irt and irt > 0:
            usd_irt = float(irt) / 10.0        # هر دلار چند تومان
            rates = {code: usd_irt * FALLBACK_IRR[code] / FALLBACK_IRR["USD"]
                     for code in FALLBACK_IRR}
            try:
                store["fiat_rates"] = rates
                store.save()
            except Exception:
                pass
            return rates
    except Exception:
        log.debug("fiat rates fetch failed", exc_info=True)
    return dict(FALLBACK_IRR)


async def price_lines(store):
    """خروجی کامل قیمت‌ها (الگوی مرجع): دیجیتال + فیات + ارزهای خاص."""
    crypto = await _crypto_data()
    rates = await _fiat_rates(store)
    lines = []
    for sym, usd, pct in crypto:
        txt = f"{sym} : {usd:,.2f} USDT"
        if pct is not None:
            txt += f" ({pct:+.3f}%)"
        lines.append(txt)
    if lines:
        lines.append("")
    for name, code in FIAT.items():
        val = rates.get(code)
        if val:
            lines.append(f"{name} : {val:,.0f}")
    for name, val in SPECIAL.items():
        lines.append(f"{name} : {val:,}")
    return lines


def install(B):
    m, store, say, cmd = B.m, B.store, B.say, B.cmd

    @cmd("نرخ ارزها", "قیمت ارز", "فیات", args=True)
    async def c_fiat(event, arg):
        """لیست کامل نرخ ارزها (الگوی مرجع) یا نرخ یک ارز مشخص."""
        q = B.norm(arg or "").strip().lower()
        rates = await _fiat_rates(store)
        if q:
            # «دلار» → USD، «یورو» → EUR، «پوند» → GBP، «ین» → JPY ...
            alias = {"دلار": "USD", "یورو": "EUR", "پوند": "GBP", "ین": "JPY",
                     "فرانک": "CHF", "لیر": "TRY", "روبل": "RUB", "یوان": "CNY",
                     "لیره": "TRY", "دیرهم": "AED", "ریال": "OMR", "ینی": "JPY",
                     "بات": "THB", "وون": "KRW", "روپیه": "INR", "دلار کانادا": "CAD"}
            code = alias.get(q, q.upper())
            for name, c in FIAT.items():
                if code == c or code == name.lower() or code == name.split()[-1].lower():
                    val = rates.get(c)
                    if val:
                        return await say(event, f"💱 {name} : {val:,.0f}")
            if q in SPECIAL:
                return await say(event, f"💱 {q} : {SPECIAL[q]:,}")
            return await say(event, f"❌ ارز «{arg.strip()}» شناخته نشد. مثال: .نرخ ارز دلار")

        lines = []
        for name, code in FIAT.items():
            val = rates.get(code)
            if val:
                lines.append(f"{name} : {val:,.0f}")
        for name, val in SPECIAL.items():
            lines.append(f"{name} : {val:,}")
        await say(event, "💱 نرخ ارزها (تومان):\n" + "\n".join(lines))

    @cmd("قیمت کریپتو", "قیمت دیجیتال", args=True)
    async def c_crypto_list(event, arg):
        """قیمت ارزهای دیجیتال — با درصد تغییر ۲۴ ساعته (الگوی مرجع)."""
        q = B.norm(arg or "").strip().lower()
        data = await _crypto_data()
        if not data:
            return await say(event, "❌ دریافت قیمت ارزها ممکن نشد. کمی بعد دوباره تلاش کن.")
        if q:
            syms = [x for x in q.replace(",", " ").split() if x]
            picked = [d for d in data if d[0].lower() in syms] or \
                     [d for d in data if any(s in d[0].lower() for s in syms)]
            if not picked:
                return await say(event, f"❌ «{arg.strip()}» پیدا نشد. مثال: .قیمت btc eth")
            data = picked
        lines = []
        for sym, usd, pct in data:
            txt = f"{sym} : {usd:,.2f} USDT"
            if pct is not None:
                txt += f" ({pct:+.3f}%)"
            lines.append(txt)
        await say(event, "💰 قیمت ارزهای دیجیتال:\n" + "\n".join(lines))

    @cmd("همه قیمت", "قیمت همه", args=True)
    async def c_all_prices(event, arg):
        """خروجی کامل: قیمت دیجیتال + نرخ فیات (مانند الگوی مرجع)."""
        lines = await price_lines(store)
        await say(event, "💱 قیمت ارزها:\n" + "\n".join(lines))

    return {"handlers": [], "loops": []}
