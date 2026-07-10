#!/usr/bin/env python3
"""Render assets/logo.svg into a macOS .icns via an .iconset + iconutil."""
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "assets" / "logo.svg"
ICONSET = ROOT / "build" / "icon.iconset"
ICNS = ROOT / "assets" / "icon.icns"


def render(size: int, out: Path):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    r = QSvgRenderer(str(LOGO))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    r.render(p)
    p.end()
    pm.save(str(out), "PNG")


def main():
    QGuiApplication(sys.argv)
    ICONSET.mkdir(parents=True, exist_ok=True)
    specs = [
        (16, "icon_16x16.png"), (32, "icon_16x16@2x.png"),
        (32, "icon_32x32.png"), (64, "icon_32x32@2x.png"),
        (128, "icon_128x128.png"), (256, "icon_128x128@2x.png"),
        (256, "icon_256x256.png"), (512, "icon_256x256@2x.png"),
        (512, "icon_512x512.png"), (1024, "icon_512x512@2x.png"),
    ]
    for size, name in specs:
        render(size, ICONSET / name)
    subprocess.run(["iconutil", "-c", "icns", str(ICONSET), "-o", str(ICNS)], check=True)
    print("wrote", ICNS)


if __name__ == "__main__":
    main()
