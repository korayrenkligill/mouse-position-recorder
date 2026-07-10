"""macOS-only fix for a hard crash in pynput's global keyboard listener.

Symptom (from the crash reports): the app dies with ``EXC_BREAKPOINT``
(``dispatch_assert_queue_fail``) while typing / using the keyboard. The native
stack is always the same:

    +[NSEvent eventWithCGEvent:]  ->  HIToolbox TSM (input-source / caps-lock)
                                  ->  dispatch_assert_queue_fail  ->  SIGTRAP

Root cause: pynput runs its CGEventTap on a **background thread**. For
``NSSystemDefined`` events (media keys) its darwin keyboard backend calls
``NSEvent.eventWithCGEvent_(event)`` (keyboard/_darwin.py, the
``elif event_type == NSSystemDefined`` branch). On modern macOS that call runs
Text Services Manager code that *asserts it is on the main dispatch queue*.
Off the main thread the assertion trips and the whole process is killed.

We never use media keys — our global shortcuts are plain ``⌃⌥⌘`` + letter chords
(ordinary key + modifier events). So we simply remove the ``NSSystemDefined`` bit
from the keyboard listener's event mask. The tap then never receives those
events, the ``eventWithCGEvent_`` branch is never reached, and the crash is gone.
Key-down / key-up / flags-changed (everything our chords need) are untouched.

``_EVENTS`` is read once, when the CGEventTap is created
(pynput/_util/darwin.py), so overriding the class attribute before the listener
starts is enough and does not depend on pynput internals beyond this attribute.
"""
from __future__ import annotations

import platform

_applied = False


def apply() -> None:
    """Idempotently harden pynput's macOS keyboard listener. No-op elsewhere."""
    global _applied
    if _applied or platform.system() != "Darwin":
        _applied = True
        return
    try:
        from pynput.keyboard import _darwin as kd  # type: ignore

        system_defined = kd.CGEventMaskBit(kd.NSSystemDefined)
        if kd.Listener._EVENTS & system_defined:
            kd.Listener._EVENTS = kd.Listener._EVENTS & ~system_defined
    except Exception:
        # If pynput's internals change, fail open (no crash) rather than raising
        # at startup — the global exception guard still protects the app.
        pass
    _applied = True
