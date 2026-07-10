"""Typing and hotkey presses via pynput."""
from __future__ import annotations

import time

from pynput.keyboard import Controller, Key

_kb = Controller()

# names that map to a special Key; anything else is treated as a literal char
_SPECIAL = {
    "enter": Key.enter, "return": Key.enter,
    "tab": Key.tab, "esc": Key.esc, "escape": Key.esc,
    "space": Key.space, "backspace": Key.backspace, "delete": Key.delete,
    "up": Key.up, "down": Key.down, "left": Key.left, "right": Key.right,
    "home": Key.home, "end": Key.end,
    "pageup": Key.page_up, "pagedown": Key.page_down,
    "cmd": Key.cmd, "command": Key.cmd, "meta": Key.cmd, "win": Key.cmd,
    "ctrl": Key.ctrl, "control": Key.ctrl,
    "alt": Key.alt, "option": Key.alt,
    "shift": Key.shift,
}


def type_text(text: str, cps: float = 18.0, should_stop=None) -> None:
    """Type ``text`` one character at a time at ``cps`` characters/second."""
    delay = 1.0 / cps if cps > 0 else 0.0
    for ch in text:
        if should_stop and should_stop():
            return
        _kb.type(ch)
        if delay:
            time.sleep(delay)


def _resolve(token: str):
    token = token.strip().lower()
    if token in _SPECIAL:
        return _SPECIAL[token]
    return token   # single literal character


def press_keys(combo: str) -> None:
    """Press a combo like 'enter', 'cmd+t', 'cmd+shift+r'."""
    tokens = [t for t in combo.split("+") if t.strip()]
    if not tokens:
        return
    *modifiers, final = tokens
    mod_keys = [_resolve(m) for m in modifiers]
    final_key = _resolve(final)

    for m in mod_keys:
        _kb.press(m)
    try:
        _kb.press(final_key)
        _kb.release(final_key)
    finally:
        for m in reversed(mod_keys):
            _kb.release(m)
