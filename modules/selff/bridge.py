# -*- coding: utf-8 -*-
"""Bridge: run selff extras modules on TOPTPOY-SELF Telethon clients.

Provides a compatibility object with cmd/store/say/norm matching selfbot.py so
extras_full / extras2 / extras3 / ex3_* can register commands and run.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from pathlib import Path
from types import SimpleNamespace  # kept for compatibility

class BridgeNS:
    """Module-like object for selff setup(m). Missing attrs become async stubs."""
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

    def __getattr__(self, name):
        # Avoid infinite recursion for dunder
        if name.startswith('__'):
            raise AttributeError(name)
        async def _stub(event, arg=''):
            try:
                await say(event, f'دستور {name} در این نسخه کامل پیاده نشده.')
            except Exception:
                pass
        # cache so cmd() binds the same function
        setattr(self, name, _stub)
        return _stub


log = logging.getLogger("selff.bridge")

DATA = Path(os.getenv("DATA_DIR", "data"))
DATA.mkdir(parents=True, exist_ok=True)
PREFIX = os.getenv("PREFIX", "")  # empty = no leading dot required by registry keys

# uid -> bridge module-like namespace
_BRIDGES: dict = {}
# uid -> COMMANDS dict
_COMMANDS: dict = {}


def norm(s: str) -> str:
    if s is None:
        return ""
    s = str(s).replace("\u200c", "").strip()
    # strip leading . or / for matching
    while s and s[0] in "./!":
        s = s[1:]
    return s


class Store:
    def __init__(self, uid: int):
        self.uid = uid
        self.path = DATA / f"selff_store_{uid}.json"
        self.d = {}
        self._load()

    def _load(self):
        try:
            if self.path.is_file():
                self.d = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(self.d, dict):
                    self.d = {}
        except Exception:
            self.d = {}

    def save(self):
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.d, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)
        except Exception as e:
            log.warning("store save failed: %s", e)

    def get(self, key, default=None):
        return self.d.get(key, default)

    def __getitem__(self, key):
        if key not in self.d:
            # auto-seed common types so handlers don't KeyError
            if key.endswith("_on") or key.endswith("_enabled") or key in (
                "comment_on", "banner_on", "sig_on", "tags_on", "quote_on",
                "pvlock", "antispam", "anti_spam", "secretary", "autoreply",
                "savedelete", "saveedit", "savemedia", "rand_on", "bale_auto",
                "curse_enabled", "self_on", "self_public", "welcome_on",
            ):
                self.d[key] = False
            elif key in (
                "blacklist", "whitelist", "muted", "special", "banners",
                "banner_chats", "comments", "comment_channels", "welcome_chats",
                "approve_chats", "rand_channels", "self_off_chats", "pv_ok",
                "filter_words", "enemies", "friends",
            ):
                self.d[key] = []
            elif key in ("wallets", "activity", "reactions", "locks", "replies"):
                self.d[key] = {}
            elif key in ("banner_range", "sched_range"):
                self.d[key] = [20, 40] if key == "banner_range" else []
            else:
                self.d[key] = None
        return self.d[key]

    def __setitem__(self, key, value):
        self.d[key] = value

    def __contains__(self, key):
        return key in self.d

    def ensure_defaults(self, defaults):
        if not isinstance(defaults, dict):
            return
        stack = [(self.d, defaults)]
        while stack:
            target, template = stack.pop()
            for k, v in template.items():
                if k not in target:
                    if isinstance(v, dict):
                        target[k] = json.loads(json.dumps(v))
                    elif isinstance(v, list):
                        target[k] = list(v)
                    else:
                        target[k] = v
                elif isinstance(v, dict) and isinstance(target.get(k), dict):
                    stack.append((target[k], v))


async def say(event, text: str, style: str = "plain"):
    text = (text or "")[:4000]
    try:
        await event.edit(text)
    except Exception:
        try:
            await event.respond(text)
        except Exception as e:
            log.debug("say failed: %s", e)


async def text_arg(event, arg: str) -> str:
    if arg:
        return arg
    try:
        r = await event.get_reply_message()
        return (r.raw_text or "") if r else ""
    except Exception:
        return ""


def is_active(chat_id=None) -> bool:
    return True


def _make_cmd(commands: dict):
    def cmd(*aliases, args=False):
        def deco(f):
            for a in aliases:
                commands[norm(a).lower()] = (f, args)
            return f
        return deco
    return cmd


def build_bridge(client, uid: int):
    """Create / return a module-like object for setup(m)."""
    if uid in _BRIDGES:
        br = _BRIDGES[uid]
        br.client = client
        return br

    commands: dict = {}
    store = Store(uid)
    # seed common defaults used across modules
    store.ensure_defaults({
        "self_on": True,
        "self_public": True,
        "curse_enabled": False,
        "curse_rate": 1,
        "curse_consecutive": 1,
        "curse_reply": True,
        "curse_delete": True,
        "blacklist": [],
        "whitelist": [],
        "special": [],
        "muted": [],
        "pv_ok": [],
        "reactions": {},
        "locks": {},
        "replies": {},
        "banners": [],
        "banner_chats": [],
        "banner_range": [20, 40],
        "banner_next": 0,
        "comments": [],
        "comment_channels": [],
        "comment_on": False,
        "banner_on": False,
        "welcome_chats": [],
        "approve_chats": [],
        "wallets": {},
        "activity": {},
        "sig_on": False, "sig_text": "",
        "tags_on": False, "tags_text": "",
        "quote_on": False, "tr_out": "", "tr_in": "",
        "secretary": False, "sec_text": "",
        "autoreply": False, "auto_text": "",
        "pvlock": False, "antispam": False, "anti_spam": False,
        "savedelete": False, "saveedit": False, "savemedia": False,
        "welcome_on": True, "welcome_text": "خوش اومدی {name}",
        "bday_text": "تولدت مبارک {name}", "bday_last": "",
        "enemy": {"all": [], "pv": [], "group": [], "here": {}},
        "friend": {"all": [], "pv": [], "group": [], "here": {}},
    })
    store.save()

    ns = BridgeNS(
        client=client,
        store=store,
        COMMANDS=commands,
        cmd=_make_cmd(commands),
        say=say,
        norm=norm,
        text_arg=text_arg,
        is_active=is_active,
        PREFIX=PREFIX,
        DATA=DATA,
        HELP={},
        TZ=None,
        log=log,
        VERSION="selff-bridge",
    )
    # some modules access m.ME or similar
    ns.ME = None
    ns.STATS = {"start": time.time(), "commands": 0}
    try:
        from multisession import PANEL_BOT_USERNAME as _PBU
    except Exception:
        _PBU = None
    ns.BOT_USERNAME = (_PBU or os.getenv("BOT_USERNAME") or os.getenv("PANEL_BOT_USERNAME") or "").lstrip("@")
    ns.out_filters = []
    ns.VERSION = "selff-bridge"

    def _is_command_text(text: str) -> bool:
        t = norm(text).lower()
        if not t:
            return False
        for a in list(commands.keys()):
            if t == a or t.startswith(a + " "):
                return True
        return False

    async def render(event, text: str = "", **kwargs):
        return await say(event, text or "")

    async def c_macro_add(event, arg=""):
        await say(event, "این دستور در این نسخه در دسترس نیست.")

    ns._is_command_text = _is_command_text
    ns.render = render
    ns.c_macro_add = c_macro_add

    async def c_macro_del(event, arg=""):
        await say(event, "این دستور در این نسخه در دسترس نیست.")
    ns.c_macro_del = c_macro_del

    # generic stub for any other missing c_* handlers extras2 may bind
    def __getattr_stub(name):
        async def _stub(event, arg=""):
            await say(event, f"دستور {name} در این نسخه کامل پیاده نشده.")
        return _stub
    # attach common macro stubs
    for _name in ("c_macro_list", "c_macro_run", "c_macro_clear"):
        if not hasattr(ns, _name):
            setattr(ns, _name, __getattr_stub(_name))

    _BRIDGES[uid] = ns
    _COMMANDS[uid] = commands
    return ns


def _load_modules(m):
    """Import and call setup on available selff packs."""
    import importlib
    import sys

    # ensure package path
    pkg_root = str(Path(__file__).resolve().parent.parent.parent)
    if pkg_root not in sys.path:
        sys.path.insert(0, pkg_root)

    loaded = []
    # extras_full is extras.py renamed
    candidates = [
        ("modules.selff.extras_full", "setup"),
        ("modules.selff.extras2", "setup"),
        ("modules.selff.extras3", "setup"),
        ("modules.selff.extras_self", "setup"),
    ]
    # ex3 modules often use setup(m) or Base(m).setup()
    for name in (
        "ex3_enemy", "ex3_pv", "ex3_manage", "ex3_profile",
        "ex3_react", "ex3_fiat", "ex3_tools",
    ):
        candidates.append((f"modules.selff.{name}", "setup"))

    for mod_name, fn_name in candidates:
        try:
            mod = importlib.import_module(mod_name)
            fn = getattr(mod, fn_name, None)
            if callable(fn):
                fn(m)
                loaded.append(mod_name)
                continue
            # some files expose a class
            for attr in ("Enemy", "PV", "Manage", "Profile", "React", "Fiat", "Tools"):
                cls = getattr(mod, attr, None)
                if cls is None:
                    continue
                try:
                    inst = cls(m)
                    if hasattr(inst, "setup"):
                        inst.setup()
                    elif hasattr(inst, "register"):
                        inst.register()
                    loaded.append(f"{mod_name}.{attr}")
                except Exception as e:
                    log.warning("init %s.%s failed: %s", mod_name, attr, e)
        except Exception as e:
            log.warning("load %s failed: %s", mod_name, e)
    log.info("selff modules loaded for uid=%s: %s (%d cmds)", getattr(m.store, "uid", "?"), loaded, len(m.COMMANDS))
    return loaded


def attach_selff(client, uid: int):
    """Register selff command dispatcher on this client."""
    from telethon import events

    m = build_bridge(client, uid)
    try:
        _load_modules(m)
    except Exception as e:
        log.exception("selff load error: %s", e)

    try:
        from modules.selff.core_bind import attach_core
        attach_core(client, uid, m.store, m.COMMANDS)
    except Exception as e:
        log.exception("selff core attach failed: %s", e)

    commands = m.COMMANDS
    # sort aliases longest-first for matching
    aliases = sorted(commands.keys(), key=len, reverse=True)

    @client.on(events.NewMessage(outgoing=True))
    async def _selff_dispatch(ev):
        try:
            from modules.selff.core_bind import use as _use_core
            _core_tok = _use_core(int(uid))
        except Exception:
            _core_tok = None
        try:
            await _selff_dispatch_body(ev)
        finally:
            if _core_tok is not None:
                try:
                    from modules.selff import core_bind as _cb
                    _cb._uid.reset(_core_tok)
                except Exception:
                    pass

    async def _selff_dispatch_body(ev):
        raw = (ev.raw_text or "").strip()
        if not raw:
            return
        # ignore pure english slash game cmds already handled
        low = norm(raw).lower()
        if not low:
            return
        matched = None
        arg = ""
        for a in aliases:
            if low == a:
                matched = a
                arg = ""
                break
            if low.startswith(a + " "):
                matched = a
                arg = raw[len(a) + 1:].strip() if len(raw) > len(a) else low[len(a) + 1:].strip()
                # better: strip by norm length from normalized
                arg = low[len(a):].strip()
                # recover original arg text after first token(s)
                # use raw without leading ./
                raw2 = raw.lstrip("./!")
                # find alias in start of raw2 ignoring case/ZWNJ
                matched = a
                # arg = everything after the matched command words
                parts_cmd = a.split()
                parts_raw = norm(raw2).split()
                if parts_raw[: len(parts_cmd)] == parts_cmd:
                    arg = " ".join(parts_raw[len(parts_cmd) :])
                break
        if not matched:
            return
        func, takes_args = commands[matched]
        try:
            if takes_args:
                await func(ev, arg)
            else:
                await func(ev, arg if arg is not None else "")
            m.STATS["commands"] = m.STATS.get("commands", 0) + 1
        except TypeError:
            # some handlers only accept event
            try:
                await func(ev)
            except Exception as e:
                log.warning("selff cmd %s error: %s", matched, e)
                try:
                    await say(ev, f"❌ {type(e).__name__}: {e}")
                except Exception:
                    pass
        except Exception as e:
            log.warning("selff cmd %s error: %s", matched, e)
            try:
                await say(ev, f"❌ {type(e).__name__}: {e}")
            except Exception:
                pass

    print(f"[+] selff bridge attached uid={uid} cmds={len(commands)}")
    return m


def is_selff_command(text: str, uid: int | None = None) -> bool:
    t = norm(text).lower()
    if not t:
        return False
    if uid is not None and uid in _COMMANDS:
        cmds = _COMMANDS[uid]
        for a in cmds:
            if t == a or t.startswith(a + " "):
                return True
        return False
    # any bridge
    for cmds in _COMMANDS.values():
        for a in cmds:
            if t == a or t.startswith(a + " "):
                return True
    return False
