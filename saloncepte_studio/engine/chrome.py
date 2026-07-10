"""Launch Google Chrome in a clean, fixed-geometry window, cross-platform.

Why app-mode + fixed geometry instead of native fullscreen:
On macOS, `--start-fullscreen` moves Chrome into its own *Space*. An overlay
window (our capture HUD) can't render over a separate Space, and each fullscreen
session positions the window differently — so absolute coordinates captured once
won't line up on playback. `--app=<url>` gives a chrome-less window (no tabs, no
omnibox — the clean look we want) that stays a normal window on the current
Space. We pin its position/size so capture and playback share identical geometry
*by construction*, and we use a dedicated profile dir so it opens a fresh,
geometry-respecting window without touching the user's main Chrome session.
"""
from __future__ import annotations

import platform
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent.parent
PROFILE_DIR = ROOT / ".chrome-profile"

_MAC_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]
_WIN_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]
_LINUX_NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]


class ChromeError(RuntimeError):
    pass


def find_chrome() -> Optional[str]:
    system = platform.system()
    if system == "Darwin":
        for c in _MAC_CANDIDATES:
            if Path(c).exists():
                return c
    elif system == "Windows":
        for c in _WIN_CANDIDATES:
            if Path(c).exists():
                return c
    else:
        for name in _LINUX_NAMES:
            found = shutil.which(name)
            if found:
                return found
    return None


def launch(url: str, geometry: Optional[Tuple[int, int, int, int]] = None,
           app_mode: bool = True):
    """Start Chrome at ``url``. ``geometry`` is (x, y, w, h) in screen points.

    Returns the Popen handle so the window can be closed later.
    """
    exe = find_chrome()
    if not exe:
        raise ChromeError("Google Chrome bulunamadı.")

    PROFILE_DIR.mkdir(exist_ok=True)
    args = [
        exe,
        f"--user-data-dir={PROFILE_DIR}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-infobars",
        "--disable-session-crashed-bubble",
        "--disable-features=Translate",
    ]
    if geometry is not None:
        x, y, w, h = geometry
        args += [f"--window-position={x},{y}", f"--window-size={w},{h}"]

    if app_mode:
        args.append(f"--app={url}")
    else:
        args += ["--new-window", url]

    return subprocess.Popen(args)
