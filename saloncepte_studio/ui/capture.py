"""Global input: always-on step shortcuts + lightweight click capture.

Two independent pieces, both driven by passive pynput listeners (no overlay, no
dimming, no extra window):

  GlobalShortcuts — runs the whole time the app is open. Pressing a ⌃⌥⌘ chord
    anywhere (even while Chrome is focused) appends a step for the mouse's current
    position. ⌃⌥⌘ is used because nothing in macOS or Chrome binds it, so the
    passive listener never double-triggers another app. Keys are matched by
    physical keycode (vk), not character, so Option's diacritics can't break it.

  LightCaptureController — while capture mode is on, each off-app click retargets
    the currently selected step's coordinate (no new step, no overlay).

Both need macOS **Input Monitoring** permission (separate from Accessibility).
If pressing a chord does nothing, that permission is the usual cause — see
tools/diagnose_input.py.
"""
from __future__ import annotations

from typing import Callable, Optional

from pynput import keyboard, mouse
from PySide6.QtCore import QObject, Signal

from ..engine import mac_input_fix
from ..models import StepType

# Ensure the macOS keyboard-listener crash fix is in place before any listener
# is created (safe/no-op if app.py already applied it, or on other platforms).
mac_input_fix.apply()

# (StepType, display letter, macOS ANSI virtual keycode)
SHORTCUT_DEFS = [
    (StepType.click,  "C", 8),
    (StepType.move,   "M", 46),
    (StepType.wait,   "W", 13),
    (StepType.text,   "T", 17),
    (StepType.key,    "K", 40),
    (StepType.scroll, "S", 1),
]
MOD_LABEL = "⌃⌥⌘"   # Control + Option + Command
_VK_TO_TYPE = {vk: t for t, _l, vk in SHORTCUT_DEFS}
_CHAR_TO_TYPE = {l.lower(): t for t, l, _vk in SHORTCUT_DEFS}

_CMD = {keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r}
_CTRL = {keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r}
_ALT = {keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r, keyboard.Key.alt_gr}
_mouse_ctl = mouse.Controller()


def _keychar(key) -> Optional[str]:
    """Fallback letter for a key press (Ctrl control-code normalized)."""
    ch = getattr(key, "char", None)
    if not ch:
        return None
    if len(ch) == 1 and ord(ch) < 27:
        return chr(ord(ch) + 96)
    return ch.lower()


class GlobalShortcuts(QObject):
    """Persistent ⌃⌥⌘ chord listener → emits (StepType.value, mouse_x, mouse_y)."""
    _fired = Signal(str, int, int)
    triggered = Signal(str, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._listener: Optional[keyboard.Listener] = None
        self._mods: set = set()
        self._fired.connect(lambda v, x, y: self.triggered.emit(v, x, y))

    def start(self) -> None:
        if self._listener is not None:
            return
        self._listener = keyboard.Listener(on_press=self._on_press,
                                           on_release=self._on_release)
        self._listener.daemon = True
        self._listener.start()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
        self._mods.clear()

    def _on_press(self, key) -> None:
        try:
            self._handle_press(key)
        except Exception:
            # Never let an error escape onto the pynput listener thread — an
            # unhandled exception there stops the listener (or worse). Swallow;
            # the app's global hook still logs anything important.
            pass

    def _handle_press(self, key) -> None:
        if key in _CMD:
            self._mods.add("cmd"); return
        if key in _CTRL:
            self._mods.add("ctrl"); return
        if key in _ALT:
            self._mods.add("alt"); return
        if {"cmd", "ctrl", "alt"} <= self._mods:
            vk = getattr(key, "vk", None)
            t = _VK_TO_TYPE.get(vk)
            if t is None:
                t = _CHAR_TO_TYPE.get(_keychar(key))
            if t is not None:
                mx, my = _mouse_ctl.position
                self._fired.emit(t.value, int(mx), int(my))
                # macOS sometimes drops keyup while Cmd is held → reset so the
                # modifier set can't get stuck "pressed" after a chord fires.
                self._mods.clear()

    def _on_release(self, key) -> None:
        try:
            if key in _CMD:
                self._mods.discard("cmd")
            elif key in _CTRL:
                self._mods.discard("ctrl")
            elif key in _ALT:
                self._mods.discard("alt")
        except Exception:
            pass


class LightCaptureController(QObject):
    """Off-app clicks retarget the selected step's coordinate (no new step)."""
    _clicked = Signal(int, int)

    point = Signal(int, int)   # an off-app click landed at (x, y)
    feedback = Signal(str)     # human message for the app log
    finished = Signal(int)     # session ended; N points applied

    def __init__(self, app_rect: Callable[[], "tuple[int,int,int,int]"],
                 single: bool = False, parent=None):
        super().__init__(parent)
        self.app_rect = app_rect
        self._single = single
        self._count = 0
        self._listener: Optional[mouse.Listener] = None
        self._clicked.connect(self._handle)

    def start(self) -> None:
        if self._listener is not None:
            return
        self._listener = mouse.Listener(on_click=self._on_click)
        self._listener.daemon = True
        self._listener.start()
        self.feedback.emit(
            "Hedefe tıkla — seçili adımın konumu ayarlanacak." if self._single
            else "Yakalama açık: bir adım seç, sonra Chrome'da hedefe tıkla.")

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None

    def finish(self) -> None:
        self.stop()
        self.finished.emit(self._count)

    @property
    def active(self) -> bool:
        return self._listener is not None

    def note_applied(self) -> None:
        self._count += 1

    def _on_click(self, x, y, button, pressed) -> None:
        try:
            if not pressed or button != mouse.Button.left:
                return
            if self._inside_app(x, y):
                return
            self._clicked.emit(int(x), int(y))
        except Exception:
            pass

    def _inside_app(self, x, y) -> bool:
        try:
            ax, ay, aw, ah = self.app_rect()
        except Exception:
            return False
        return ax <= x <= ax + aw and ay <= y <= ay + ah

    def _handle(self, x: int, y: int) -> None:
        self.point.emit(x, y)
        if self._single:
            self.finish()
