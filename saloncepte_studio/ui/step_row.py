"""Human-readable presentation for a step: icon, title, summary, accent color."""
from __future__ import annotations

from ..models import StepType
from . import theme

_ICONS = {
    StepType.move: "➜",    # glide the cursor
    StepType.click: "◉",   # target
    StepType.text: "T",    # type text
    StepType.key: "⌨",     # keystroke / hotkey
    StepType.scroll: "⇅",  # scroll
    StepType.wait: "⏱",    # pause
}

_COLORS = {
    StepType.move: theme.CAT_MOVE,
    StepType.click: theme.CAT_CLICK,
    StepType.text: theme.CAT_TEXT,
    StepType.key: theme.CAT_KEY,
    StepType.scroll: theme.CAT_SCROLL,
    StepType.wait: theme.CAT_WAIT,
}

_TITLES = {
    StepType.move: "Mouse Hareketi",
    StepType.click: "Tıklama",
    StepType.text: "Metin",
    StepType.key: "Tuş / Kısayol",
    StepType.scroll: "Kaydırma",
    StepType.wait: "Bekle",
}


def icon(step) -> str:
    return _ICONS.get(step.type, "•")


def icon_color(step) -> str:
    return _COLORS.get(step.type, theme.MUTED)


def title(step) -> str:
    return step.label or _TITLES.get(step.type, "Adım")


def summary(step) -> str:
    t = step.type
    if t == StepType.move:
        speed = "oto hız" if getattr(step, "auto_speed", False) else f"{step.duration:g}s"
        return f"({step.x}, {step.y})  ·  {speed}"
    if t == StepType.click:
        where = f"({step.x}, {step.y})" if step.x is not None else "bulunduğu yer"
        extra = "çift " if step.count == 2 else ""
        speed = "oto" if getattr(step, "auto_speed", False) else f"{step.duration:g}s"
        return f"{extra}{step.button} @ {where}  ·  {speed}"
    if t == StepType.text:
        txt = step.text.replace("\n", " ")
        return f"“{txt[:38]}{'…' if len(txt) > 38 else ''}”"
    if t == StepType.key:
        return step.keys
    if t == StepType.scroll:
        return f"dx {step.dx} · dy {step.dy}"
    if t == StepType.wait:
        return f"{step.seconds:g} saniye"
    return ""
