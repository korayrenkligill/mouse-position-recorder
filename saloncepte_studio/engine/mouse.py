"""Smooth cursor motion, clicks and scrolling via pynput.

pyautogui's ``duration`` moves in coarse, evenly-spaced hops. Here we drive the
cursor ourselves at a fixed frame rate with an easing curve so the motion looks
hand-animated: it accelerates out of rest and settles gently onto the target.
"""
from __future__ import annotations

import time

from pynput.mouse import Button, Controller

from . import easing as easing_mod
from ..models import Easing

_mouse = Controller()

_BUTTONS = {"left": Button.left, "right": Button.right, "middle": Button.middle}

# frames per second for the interpolated glide
_MOTION_FPS = 120


def position() -> tuple[int, int]:
    x, y = _mouse.position
    return int(x), int(y)


def move_to(x: int, y: int, duration: float = 0.8,
            easing: Easing = Easing.ease_in_out,
            should_stop=None) -> None:
    """Glide the cursor from its current spot to (x, y) over ``duration`` secs."""
    sx, sy = position()
    dx, dy = x - sx, y - sy
    if duration <= 0 or (dx == 0 and dy == 0):
        _mouse.position = (x, y)
        return

    curve = easing_mod.get(easing)
    frames = max(1, int(duration * _MOTION_FPS))
    start = time.perf_counter()
    for i in range(1, frames + 1):
        if should_stop and should_stop():
            return
        # advance by wall clock so playback stays honest even if a frame is late
        elapsed = time.perf_counter() - start
        t = min(1.0, elapsed / duration)
        e = curve(t)
        _mouse.position = (int(sx + dx * e), int(sy + dy * e))
        if t >= 1.0:
            break
        target_time = start + (i / frames) * duration
        sleep = target_time - time.perf_counter()
        if sleep > 0:
            time.sleep(sleep)
    _mouse.position = (x, y)


def click(button: str = "left", count: int = 1) -> None:
    btn = _BUTTONS.get(button, Button.left)
    for i in range(count):
        _mouse.click(btn, 1)
        if i < count - 1:
            time.sleep(0.09)   # gap short enough to register as a double-click


def scroll(dx: int, dy: int, steps: int = 10, should_stop=None) -> None:
    """Scroll in small increments so the page glides rather than jumps."""
    steps = max(1, steps)
    per_x = dx / steps
    per_y = dy / steps
    acc_x = acc_y = 0.0
    sent_x = sent_y = 0
    for _ in range(steps):
        if should_stop and should_stop():
            return
        acc_x += per_x
        acc_y += per_y
        step_x = int(acc_x) - sent_x
        step_y = int(acc_y) - sent_y
        if step_x or step_y:
            _mouse.scroll(step_x, step_y)
            sent_x += step_x
            sent_y += step_y
        time.sleep(0.03)
