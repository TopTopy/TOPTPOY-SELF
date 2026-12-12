"""Command registry + decorators used by every plugin."""
from __future__ import annotations

import inspect
from dataclasses import dataclass
from typing import Awaitable, Callable, Optional

Handler = Callable[..., Awaitable[None]]


@dataclass
class Command:
    name: str                       # canonical name (first alias)
    aliases: list[str]              # every trigger, including Persian phrases
    func: Handler
    category: str = "general"
    description: str = ""
    usage: str = ""
    owner_only: bool = True
    admin_only: bool = False
    cooldown: float = 0.0
    hidden: bool = False
    module: str = ""

    @property
    def triggers(self) -> list[str]:
        return self.aliases


class Registry:
    """Global command table, filled at import time by the decorators."""

    def __init__(self) -> None:
        self.commands: list[Command] = []
        self.by_trigger: dict[str, Command] = {}

    def add(self, cmd: Command) -> None:
        self.commands.append(cmd)
        for alias in cmd.aliases:
            key = alias.lower().strip()
            if key in self.by_trigger:
                # First registration wins; keeps plugin import order predictable.
                continue
            self.by_trigger[key] = cmd

    def lookup(self, trigger: str) -> Optional[Command]:
        return self.by_trigger.get(trigger.lower().strip())

    def categories(self) -> dict[str, list[Command]]:
        out: dict[str, list[Command]] = {}
        for cmd in self.commands:
            out.setdefault(cmd.category, []).append(cmd)
        return out

    def reset(self) -> None:
        self.commands.clear()
        self.by_trigger.clear()


registry = Registry()


def command(
    *names: str,
    category: str = "general",
    description: str = "",
    usage: str = "",
    owner_only: bool = True,
    admin_only: bool = False,
    cooldown: float = 0.0,
    hidden: bool = False,
) -> Callable[[Handler], Handler]:
    """Register an async function as one or more triggers.

    >>> @command("ping", "پینگ", category="core", description="تست سرعت")
    ... async def ping(ctx): ...
    """
    if not names:
        raise ValueError("a command needs at least one name")

    def wrapper(func: Handler) -> Handler:
        cmd = Command(
            name=names[0],
            aliases=list(names),
            func=func,
            category=category,
            description=description or (inspect.getdoc(func) or "").strip().split("\n")[0],
            usage=usage,
            owner_only=owner_only,
            admin_only=admin_only,
            cooldown=cooldown,
            hidden=hidden,
            module=func.__module__,
        )
        registry.add(cmd)
        func.__command__ = cmd  # type: ignore[attr-defined]
        return func

    return wrapper
