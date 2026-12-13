"""TOPY SELF — extras3 (v5.6): قابلیت‌ها بر پایهٔ راهنمای کامل سلف SELF2017m.

از selfbot.py با extras3.setup(module) فراخوانی می‌شود.
"""
import asyncio
import json
import logging

from modules.selff.ex3_base import Base
from modules.selff import ex3_manage, ex3_profile, ex3_pv, ex3_enemy, ex3_tools, ex3_fiat, ex3_react

log = logging.getLogger("topy.extras3")

def _enemy():
    """Fresh enemy/friend list shape.

    Fixed: one shared ``_ENEMY`` dict used to back BOTH ``enemy`` and ``friend``
    defaults, so mutating one silently mutated the other.
    """
    return {"all": [], "pv": [], "group": [], "here": {}}
NEW3 = {
    "realms": {}, "save_chats": [], "save_pv": False, "save_profile": False,
    "tick_timed": {}, "tag_timed": {}, "hash_chats": [], "hash_global": False, "sig_chats": [],
    "trmode_chats": [], "tr_lang": "en", "react_chats": [], "react_emoji": "👍",
    "main_channel": None, "footer_text": "", "footer_on": False,
    "typing_users": [], "typing_users_global": [], "bot_mode": False, "api_token": "",
    "watch_cfg": {}, "read_save": False, "timers": {}, "prefix_custom": "", "prefix_off": False, "show_errors": True,
    "read_reaction_chats": [],  # خواندن واکنش (این چت) — در کنار حالت همگانی read_reaction
    "qr": {}, "qr_delay": 0, "no_reply": False,
    "auto_msgs": [], "auto_msgs_all": [], "auto_msg_users": [], "auto_msg_all": False, "auto_msg_cool": 5,
    "sec_cool_min": 360, "sec_smart": False, "sec_smart_text": "", "sec_off": False, "sec_off_min": 5,
    "pv_autoblock": False, "silent_chats": [], "pv_filter": [], "backup_channel": None, "bday_texts": [],
    "prot_soft": False, "prot_soft_min": 5, "prot_early": False, "prot_early_text": "",
    "fj_warn_min": 2, "fj_soft": False, "fj_soft_min": 5, "fj_save": False,
    "status_list": [], "status_on": False, "status_clock": False, "music_rand": False,
    "gtitles": [], "gtitle_chats": [],
    "enemy": _enemy(), "friend": _enemy(), "enemy_on": False, "insults": [], "insults_friend": [],
    "enemy_gap_on": False, "enemy_gap": 20, "enemy_pause": [0, 0], "enemy_del": False,
    "enemy_sig": "", "friend_sig": "", "love_texts": [], "alarms": [], "about_chats": [], "about_text": "",
    # ── افزوده‌شده: پنل ری‌اکشن (الگوی مرجع) و مبدل ارز ──────────────────
    "reactions": {},          # واکنش اختصاصی هر کاربر: {"<uid>": "👍"}
    "react_on": True,         # روشن/خاموش کردن واکنش روی پیام (دستور .واکنش)
    "reaction_all": "",       # واکنش همگانی (یک ایموجی برای همه)
    "react_hasti": "", "react_golve": "", "react_khodkar": "", "react_payam": "",
    "react_chashm": "", "react_mikhak": "", "react_parcham": "", "react_ghalb": "",
    "react_hayvan": "", "react_gav": "", "react_talaei": "", "react_sefid": "",
    "react_sefid_qermez": "", "react_shokr": "", "react_dast": "", "react_nooshidani": "",
    "react_adad": "", "react_tayping": "", "react_font_en": "", "react_font_fa": "",
    "fiat_rates": {},         # نرخ تومانی ارزهای فیات (کش)
}


def setup(m):
    store = m.store
    store.ensure_defaults(NEW3)
    store.save()
    m.out_filters = []
    B = Base(m)
    handlers, loops = [], []
    for mod in (ex3_manage, ex3_profile, ex3_pv, ex3_enemy, ex3_tools, ex3_fiat, ex3_react):
        try:
            res = mod.install(B) or {}
            handlers += res.get("handlers", [])
            loops += res.get("loops", [])
        except Exception:
            log.exception("extras3: %s failed to install", mod.__name__)
    c = m.client
    for fn, ev in handlers:
        c.add_event_handler(fn, ev)
    for lp in loops:
        asyncio.create_task(lp())
    from modules.selff import helpmenu
    helpmenu.install(m, B)
    log.info("extras3 ready: %d handlers, %d loops", len(handlers), len(loops))
