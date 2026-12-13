"""Chat binding for inline panels; no Telegram connection is required.

Telegram inline callbacks do not reliably expose the destination peer. Carry
that peer from the owner's inline query through every navigation/edit callback.
"""
from copy import copy


def chat_id(value):
    """Return a non-zero Telegram peer ID, or None for an unknown peer."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("Invalid chat ID")
    text = str(value)
    if not text.lstrip("-").isascii() or not text.lstrip("-").isdigit():
        raise ValueError("Invalid chat ID")
    cid = int(text)
    if cid == 0 or abs(cid) >= 2 ** 63:
        raise ValueError("Invalid chat ID")
    return cid


def split_query(text):
    """Extract an optional trailing 'chat <id>' from an inline query."""
    parts = (text or "").strip().lower().split()
    cid = None
    if len(parts) >= 2 and parts[-2] == "chat":
        cid = chat_id(parts[-1])
        parts = parts[:-2]
    return parts, cid


def split_callback(data):
    """Remove the optional chat suffix before dispatching a callback."""
    text = data.decode("utf-8") if isinstance(data, bytes) else str(data)
    raw, separator, value = text.rpartition(":cid:")
    return (raw, chat_id(value)) if separator else (text, None)


def callback_data(button):
    """Read old Telethon .data and newer KeyboardInlineButton .type.data."""
    target = getattr(button, "button", button)
    return getattr(target, "data", getattr(getattr(target, "type", None), "data", None))


def _with_callback_data(button, payload):
    button = copy(button)
    if hasattr(button, "button"):
        button.button = copy(button.button)
        target = button.button
    else:
        target = button
    if hasattr(target, "data"):
        target.data = payload
    else:
        target.type = copy(target.type)
        target.type.data = payload
    return button


def bind_buttons(rows, cid):
    """Copy and bind every callback, including pagers and Back buttons."""
    cid = chat_id(cid)
    if cid is None or rows is None:
        return rows
    result = []
    for row in rows:
        bound_row = []
        for button in row:
            payload = callback_data(button)
            if payload is not None:
                raw, _ = split_callback(payload)
                payload = f"{raw}:cid:{cid}".encode("utf-8")
                if len(payload) > 64:
                    raise ValueError("Panel callback exceeds Telegram's 64-byte limit")
                button = _with_callback_data(button, payload)
            bound_row.append(button)
        result.append(bound_row)
    return result


def toggle_chat(store, key, cid):
    """Toggle one peer, retaining other peers and repairing legacy list data."""
    cid = chat_id(cid)
    if cid is None:
        raise ValueError("This panel has no bound chat")
    current = store.get(key)
    peers = []
    for value in current if isinstance(current, list) else []:
        try:
            peer = chat_id(value)
        except ValueError:
            continue
        if peer is not None and peer not in peers:
            peers.append(peer)
    enabled = cid not in peers
    if enabled:
        peers.append(cid)
    else:
        peers.remove(cid)
    store[key] = peers
    store.save()
    return enabled
