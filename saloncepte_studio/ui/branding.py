"""Logo rendering from the bundled SVG (header badge + window/app icon)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from ..resources import resource_path

_LOGO = str(resource_path("assets/logo.svg"))


def logo_pixmap(size: int, dpr: float = 2.0) -> QPixmap:
    """Crisp logo at the requested logical size (rendered at dpr for retina)."""
    px = max(1, int(size * dpr))
    pm = QPixmap(px, px)
    pm.fill(Qt.transparent)
    renderer = QSvgRenderer(_LOGO)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p)
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def app_icon() -> QIcon:
    icon = QIcon()
    for s in (16, 32, 64, 128, 256, 512):
        icon.addPixmap(logo_pixmap(s, dpr=1.0))
    return icon
