"""Custom step-row widget: index · colored icon · title/summary · drag handle.

Used as a QListWidget item widget so the step list looks like a stack of cards
and supports drag-to-reorder. Selection is driven from the list (set_selected)
rather than QSS ::item:selected, since the row is a real widget on top of the
transparent item.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QVBoxLayout, QWidget

from . import step_row


class StepList(QListWidget):
    """QListWidget whose drop reliably signals a reorder.

    QListWidget's InternalMove doesn't always emit model().rowsMoved, so we hook
    dropEvent directly and fire `dropped` once the move has been applied."""
    dropped = Signal()

    def dropEvent(self, event):
        super().dropEvent(event)
        self.dropped.emit()


class StepCard(QWidget):
    def __init__(self, step, index: int, parent=None):
        super().__init__(parent)
        self.step = step          # bound model step (used for drag-reorder mapping)
        self.setObjectName("stepCard")
        self.setProperty("selected", False)

        root = QHBoxLayout(self)
        root.setContentsMargins(10, 9, 12, 9)
        root.setSpacing(11)

        self._bar = QLabel(); self._bar.setObjectName("stepBar")
        self._bar.setFixedWidth(4); self._bar.setMinimumHeight(30)
        root.addWidget(self._bar)

        self._num = QLabel(str(index)); self._num.setObjectName("stepNum")
        root.addWidget(self._num)

        self._icon = QLabel(step_row.icon(step)); self._icon.setObjectName("stepIcon")
        self._icon.setStyleSheet(f"color: {step_row.icon_color(step)}; background: transparent;")
        root.addWidget(self._icon)

        col = QVBoxLayout(); col.setContentsMargins(0, 0, 0, 0); col.setSpacing(1)
        self._title = QLabel(step_row.title(step)); self._title.setObjectName("stepTitle")
        self._summary = QLabel(step_row.summary(step)); self._summary.setObjectName("stepSummary")
        self._summary.setTextInteractionFlags(Qt.NoTextInteraction)
        col.addWidget(self._title); col.addWidget(self._summary)
        root.addLayout(col, 1)

        handle = QLabel("⠿"); handle.setObjectName("dragHandle")
        handle.setToolTip("Sürükleyerek sırala")
        root.addWidget(handle)

    def update_content(self, step, index: int) -> None:
        self.step = step
        self._num.setText(str(index))
        self._icon.setText(step_row.icon(step))
        self._icon.setStyleSheet(f"color: {step_row.icon_color(step)}; background: transparent;")
        self._title.setText(step_row.title(step))
        self._summary.setText(step_row.summary(step))

    def set_selected(self, on: bool) -> None:
        if self.property("selected") == on:
            return
        self.setProperty("selected", on)
        self.style().unpolish(self)
        self.style().polish(self)
