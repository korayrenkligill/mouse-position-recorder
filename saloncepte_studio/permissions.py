"""macOS permission helpers.

The app needs two TCC permissions on macOS:
  * Accessibility     — to move the mouse / send keystrokes (pynput)
  * Screen Recording  — for ffmpeg avfoundation capture

We can reliably *detect* Accessibility via the ApplicationServices API. Screen
Recording has no clean public check, so we surface guidance and let ffmpeg's own
error reporting confirm it. On non-macOS platforms everything returns True.
"""
from __future__ import annotations

import platform
import subprocess

IS_MAC = platform.system() == "Darwin"


def accessibility_trusted() -> bool:
    if not IS_MAC:
        return True
    try:
        from ApplicationServices import AXIsProcessTrusted  # type: ignore
        return bool(AXIsProcessTrusted())
    except Exception:
        # pyobjc not installed — assume True and rely on runtime behavior
        return True


def open_privacy_pane(anchor: str) -> None:
    """Open System Settings to a specific Privacy pane.

    anchor: 'Privacy_Accessibility' or 'Privacy_ScreenCapture'
    """
    if not IS_MAC:
        return
    url = f"x-apple.systempreferences:com.apple.preference.security?{anchor}"
    subprocess.Popen(["open", url])
