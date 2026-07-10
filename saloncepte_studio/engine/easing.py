"""Tween functions mapping a normalized time t in [0,1] to an eased value."""
from __future__ import annotations

from ..models import Easing


def linear(t: float) -> float:
    return t


def ease_in_out(t: float) -> float:
    # cubic in-out — the filmic, smooth default
    if t < 0.5:
        return 4 * t * t * t
    f = (2 * t) - 2
    return 0.5 * f * f * f + 1


def ease_out(t: float) -> float:
    f = t - 1
    return f * f * f + 1


def ease_in(t: float) -> float:
    return t * t * t


_FUNCS = {
    Easing.linear: linear,
    Easing.ease_in_out: ease_in_out,
    Easing.ease_out: ease_out,
    Easing.ease_in: ease_in,
}


def get(easing: Easing):
    return _FUNCS.get(easing, ease_in_out)
