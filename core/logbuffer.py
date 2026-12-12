"""In-memory log ring buffer so `لاگ` can show what just happened."""
from __future__ import annotations

import logging
from collections import deque

_BUFFER: deque[str] = deque(maxlen=400)


class RingBufferHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        try:
            _BUFFER.append(self.format(record))
        except Exception:  # noqa: BLE001
            pass


def install(level: int = logging.INFO) -> RingBufferHandler:
    handler = RingBufferHandler()
    handler.setLevel(level)
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%H:%M:%S")
    )
    logging.getLogger().addHandler(handler)
    return handler


def tail(count: int = 60) -> list[str]:
    items = list(_BUFFER)
    return items[-count:]


def clear() -> None:
    _BUFFER.clear()
