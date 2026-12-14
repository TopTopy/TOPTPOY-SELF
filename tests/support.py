"""ابزار تست: نصب یک stub سبک برای Telethon (کتابخانه در محیط تست نصب نیست).

stub فقط نام‌ها و کلاس‌های خطا را تامین می‌کند که کد پروژه هنگام import لازم دارد.
رفتار واقعی MTProto تست نمی‌شود؛ تست‌های پروژه با mock و خطاهای شبیه‌سازی‌شده اجرا می‌شوند.
"""
import os
import sys
import types
from unittest import mock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class RPCError(Exception):
    pass


class FloodWaitError(RPCError):
    def __init__(self, seconds=1):
        super().__init__(f"A wait of {seconds} seconds is required")
        self.seconds = seconds


class SlowModeWaitError(RPCError):
    def __init__(self, seconds=1):
        super().__init__(f"Slowmode wait {seconds}")
        self.seconds = seconds


class _Err(RPCError):
    pass


_ERROR_NAMES = [
    "MessageNotModifiedError", "MessageIdInvalidError", "SessionPasswordNeededError",
    "PhoneCodeInvalidError", "PhoneCodeExpiredError", "PhoneNumberInvalidError",
    "PasswordHashInvalidError", "MessageAuthorRequiredError", "UserBannedInChannelError",
]


class _ErrorsModule(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        cls = type(name, (_Err,), {})
        setattr(self, name, cls)
        return cls


class _AutoModule(types.ModuleType):
    """هر نامی که خواسته شود را به‌صورت MagicMock می‌سازد (برای کلاس‌های غیرمهم)."""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        val = mock.MagicMock(name=f"{self.__name__}.{name}")
        setattr(self, name, val)
        return val


class _Button:
    @staticmethod
    def inline(text, data=b""):
        return ("inline", text, data)

    @staticmethod
    def text(text, **_):
        return ("text", text)

    @staticmethod
    def request_phone(text, **_):
        return ("phone", text)

    @staticmethod
    def clear():
        return ("clear",)


def install() -> None:
    if getattr(sys, "_meowace_telethon_stub", False):
        return
    root = _AutoModule("telethon")
    root.__path__ = []
    errors = _ErrorsModule("telethon.errors")
    errors.RPCError = RPCError
    errors.FloodWaitError = FloodWaitError
    errors.SlowModeWaitError = SlowModeWaitError
    for name in _ERROR_NAMES:
        setattr(errors, name, type(name, (RPCError,), {}))
    root.errors = errors
    root.Button = _Button
    root.events = _AutoModule("telethon.events")
    root.TelegramClient = mock.MagicMock(name="TelegramClient")
    root.types = _AutoModule("telethon.types")
    root.functions = _AutoModule("telethon.functions")
    tl = _AutoModule("telethon.tl")
    tl.types = _AutoModule("telethon.tl.types")
    tl.functions = _AutoModule("telethon.tl.functions")
    tl.functions.channels = _AutoModule("telethon.tl.functions.channels")
    network = _AutoModule("telethon.network")
    network.connection = _AutoModule("telethon.network.connection")
    mods = {
        "telethon": root,
        "telethon.errors": errors,
        "telethon.events": root.events,
        "telethon.tl": tl,
        "telethon.tl.types": tl.types,
        "telethon.tl.functions": tl.functions,
        "telethon.tl.functions.channels": tl.functions.channels,
        "telethon.network": network,
        "telethon.network.connection": network.connection,
    }
    for name in ("telethon.sessions", "telethon.tl.functions.messages", "telethon.tl.functions.stories",
                 "telethon.tl.functions.account", "telethon.tl.functions.photos",
                 "telethon.tl.functions.users", "telethon.tl.functions.contacts",
                 "telethon.tl.functions.auth"):
        mods[name] = _AutoModule(name)
        parent, child = name.rsplit(".", 1)
        setattr(mods[parent], child, mods[name])
    sys.modules.update(mods)
    sys.path.insert(0, PROJECT_ROOT)
    sys._meowace_telethon_stub = True


install()
