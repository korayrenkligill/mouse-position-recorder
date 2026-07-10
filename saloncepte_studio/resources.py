"""Resource + data paths that work both from source and inside a bundled .app."""
from __future__ import annotations

import os
import platform
import sys
from pathlib import Path

APP_NAME = "SaloneCepte Studio"


def resource_path(relative: str) -> Path:
    """Path to a bundled asset (assets/…) — handles PyInstaller's _MEIPASS."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / relative
    # from source: project root is two levels up from this file
    return Path(__file__).resolve().parent.parent / relative


def data_dir() -> Path:
    """Per-user writable dir for scenes/settings/recordings — survives app updates.

    macOS:   ~/Library/Application Support/SaloneCepte Studio
    Windows: %APPDATA%/SaloneCepte Studio
    Linux:   $XDG_DATA_HOME (or ~/.local/share)/SaloneCepte Studio
    """
    system = platform.system()
    if system == "Darwin":
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    elif system == "Windows":
        base = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
    else:
        xdg = os.environ.get("XDG_DATA_HOME")
        base = (Path(xdg) if xdg else Path.home() / ".local" / "share") / APP_NAME
    return base


def default_recordings_dir() -> Path:
    if platform.system() == "Darwin":
        return Path.home() / "Movies" / APP_NAME
    return data_dir() / "recordings"
