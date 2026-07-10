#!/usr/bin/env python3
"""Input diagnostic — run this FIRST to verify global shortcuts can work.

Why: global keyboard/mouse capture on macOS needs the "Input Monitoring"
permission (separate from Accessibility and Screen Recording). If this script
prints nothing when you press keys, that permission is missing — no amount of
shortcut tuning will help until it's granted.

Run:
    .venv/bin/python tools/diagnose_input.py

Then:
  1) Press some normal keys → you should see KEY lines with vk numbers.
     If NOTHING prints → grant Input Monitoring to your terminal/Python:
     System Settings → Privacy & Security → Input Monitoring → add & enable,
     then restart the terminal.
  2) Press each app shortcut and note the vk printed:
        ⌃⌥⌘C   ⌃⌥⌘M   ⌃⌥⌘W   ⌃⌥⌘T   ⌃⌥⌘K   ⌃⌥⌘S
     Send me those vk numbers so the keycode map matches YOUR keyboard.
  3) Left-click anywhere → you should see CLICK lines (confirms mouse capture).

Press Esc to quit.
"""
from pynput import keyboard, mouse

_mouse = mouse.Controller()
mods = set()
_MOD = {
    keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r,
    keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r,
    keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r,
}


def on_press(key):
    if key in _MOD:
        mods.add(str(key)); return
    vk = getattr(key, "vk", None)
    ch = getattr(key, "char", None)
    held = "+".join(sorted(m.replace("Key.", "") for m in mods)) or "-"
    x, y = _mouse.position
    print(f"KEY  vk={vk}  char={ch!r}  mods={held}  mouse=({int(x)},{int(y)})")
    if key == keyboard.Key.esc:
        return False


def on_release(key):
    mods.discard(str(key))


def on_click(x, y, button, pressed):
    if pressed:
        print(f"CLICK ({int(x)},{int(y)})  {button}")


print(__doc__)
print("Listening… press keys / click. Esc to quit.\n")
ml = mouse.Listener(on_click=on_click); ml.daemon = True; ml.start()
with keyboard.Listener(on_press=on_press, on_release=on_release) as kl:
    kl.join()
