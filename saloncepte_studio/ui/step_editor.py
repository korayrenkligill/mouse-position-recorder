"""Right-hand inspector: edits the fields of the currently selected step.

Rather than a modal dialog, the inspector lives inline in a side panel (house
rule: no popups). It rebuilds its form for whatever step type is selected and
writes edits straight back onto the step model, emitting `changed` so the list
and disk stay in sync.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QSpinBox, QTextEdit, QVBoxLayout, QWidget,
)

from ..models import (
    ClickStep, Easing, KeyStep, MoveStep, ScrollStep, StepType, TextStep,
    WaitStep,
)

_EASING_LABELS = {
    Easing.ease_in_out: "Yumuşak (giriş-çıkış)",
    Easing.ease_out: "Hızlı başla, yavaş dur",
    Easing.ease_in: "Yavaş başla, hızlı dur",
    Easing.linear: "Sabit hız",
}


class StepInspector(QWidget):
    changed = Signal()
    pick_requested = Signal(object)   # emits the step needing a coordinate

    def __init__(self, parent=None):
        super().__init__(parent)
        self._step = None
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 0, 0, 0)
        self._root.setSpacing(12)
        self._placeholder = QLabel("Düzenlemek için bir adım seçin.")
        self._placeholder.setObjectName("muted")
        self._placeholder.setAlignment(Qt.AlignCenter)
        self._root.addWidget(self._placeholder)
        self._form_host: QWidget | None = None

    # -- public -----------------------------------------------------------------
    def set_step(self, step) -> None:
        self._step = step
        self._rebuild()

    def clear(self) -> None:
        self._step = None
        self._rebuild()

    # -- internals --------------------------------------------------------------
    def _rebuild(self) -> None:
        if self._form_host is not None:
            self._form_host.deleteLater()
            self._form_host = None
        self._placeholder.setVisible(self._step is None)
        if self._step is None:
            return

        host = QWidget()
        form = QFormLayout(host)
        form.setSpacing(9)
        form.setContentsMargins(0, 0, 0, 0)
        form.setLabelAlignment(Qt.AlignLeft)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        # stack each label ABOVE its field — fits a narrow panel, no horizontal
        # scroll, and reads cleaner (label-per-input, modern form style)
        form.setRowWrapPolicy(QFormLayout.WrapAllRows)

        title = QLabel(_TYPE_TITLES[self._step.type])
        title.setObjectName("h2")
        form.addRow(title)

        # a friendly note field on every step
        note = QLineEdit(self._step.label)
        note.setPlaceholderText("Not (opsiyonel)")
        note.textChanged.connect(lambda v: self._set("label", v))
        form.addRow("Not", note)

        builder = _BUILDERS[self._step.type]
        builder(self, form)

        # QFormLayout buddy-labels don't reliably pick up the global text color;
        # tag them so the stylesheet can give them readable contrast.
        for r in range(form.rowCount()):
            item = form.itemAt(r, QFormLayout.LabelRole)
            lbl = item.widget() if item else None
            if lbl is not None and not lbl.objectName():
                lbl.setObjectName("fieldLabel")

        self._form_host = host
        self._root.addWidget(host)

    def _set(self, attr: str, value) -> None:
        if self._step is not None:
            setattr(self._step, attr, value)
            self.changed.emit()

    # -- reusable field factories ----------------------------------------------
    def _spin(self, attr, minimum, maximum, step=1):
        w = QSpinBox()
        w.setRange(minimum, maximum)
        w.setSingleStep(step)
        w.setValue(int(getattr(self._step, attr)))
        w.valueChanged.connect(lambda v: self._set(attr, v))
        return w

    def _dspin(self, attr, minimum, maximum, step=0.1, suffix=""):
        w = QDoubleSpinBox()
        w.setRange(minimum, maximum)
        w.setSingleStep(step)
        w.setDecimals(2)
        if suffix:
            w.setSuffix(suffix)
        w.setValue(float(getattr(self._step, attr)))
        w.valueChanged.connect(lambda v: self._set(attr, v))
        return w

    def _easing(self, attr):
        w = QComboBox()
        for e, label in _EASING_LABELS.items():
            w.addItem(label, e.value)
        cur = getattr(self._step, attr)
        cur_val = cur.value if isinstance(cur, Easing) else cur
        idx = w.findData(cur_val)
        w.setCurrentIndex(max(0, idx))
        w.currentIndexChanged.connect(
            lambda: self._set(attr, Easing(w.currentData()))
        )
        return w

    def _coord_row(self, allow_none=False):
        """X / Y fields on one line + a full-width 'pick by clicking' button below."""
        row = QWidget()
        outer = QVBoxLayout(row)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(8)

        top = QHBoxLayout(); top.setContentsMargins(0, 0, 0, 0); top.setSpacing(8)
        xval = getattr(self._step, "x")
        yval = getattr(self._step, "y")
        x = QSpinBox(); x.setRange(-20000, 40000); x.setValue(int(xval or 0))
        y = QSpinBox(); y.setRange(-20000, 40000); y.setValue(int(yval or 0))
        x.valueChanged.connect(lambda v: self._set("x", v))
        y.valueChanged.connect(lambda v: self._set("y", v))
        self._coord_x, self._coord_y = x, y
        lx = QLabel("X"); lx.setObjectName("caption")
        ly = QLabel("Y"); ly.setObjectName("caption")
        top.addWidget(lx); top.addWidget(x, 1)
        top.addWidget(ly); top.addWidget(y, 1)
        outer.addLayout(top)

        pick = QPushButton("◎  Tıklayarak konumu yakala")
        pick.setObjectName("accent")
        pick.setToolTip("Chrome'da hedefe tıkla — koordinat buraya işlenir")
        pick.clicked.connect(lambda: self.pick_requested.emit(self._step))
        outer.addWidget(pick)
        return row

    def apply_picked(self, x: int, y: int) -> None:
        """Called when the global hotkey captured a coordinate for this step."""
        if self._step is None or not hasattr(self._step, "x"):
            return
        self._step.x = x
        self._step.y = y
        if hasattr(self, "_coord_x"):
            self._coord_x.setValue(x)
            self._coord_y.setValue(y)
        self.changed.emit()


# ---- per-type form builders ---------------------------------------------------

_TYPE_TITLES = {
    StepType.move: "Mouse Hareketi",
    StepType.click: "Tıklama",
    StepType.text: "Metin Yaz",
    StepType.key: "Tuş / Kısayol",
    StepType.scroll: "Kaydırma",
    StepType.wait: "Bekle",
}


def _auto_speed_rows(insp: StepInspector, form: QFormLayout):
    """Auto-speed checkbox + a manual duration field enabled only when off."""
    dur = insp._dspin("duration", 0.05, 600, 0.05)
    chk = QCheckBox("Otomatik (mesafeye göre hız)")
    chk.setChecked(bool(getattr(insp._step, "auto_speed", True)))

    def apply(state):
        on = chk.isChecked()
        insp._set("auto_speed", on)
        dur.setEnabled(not on)
    chk.toggled.connect(apply)
    dur.setEnabled(not chk.isChecked())
    form.addRow("Hız", chk)
    form.addRow("Manuel süre (sn)", dur)


def _build_move(insp: StepInspector, form: QFormLayout):
    form.addRow("Hedef", insp._coord_row())
    _auto_speed_rows(insp, form)
    form.addRow("Yumuşatma", insp._easing("easing"))


def _build_click(insp: StepInspector, form: QFormLayout):
    form.addRow("Hedef", insp._coord_row(allow_none=True))
    btn = QComboBox()
    for val, label in [("left", "Sol"), ("right", "Sağ"), ("middle", "Orta")]:
        btn.addItem(label, val)
    btn.setCurrentIndex(max(0, btn.findData(insp._step.button)))
    btn.currentIndexChanged.connect(lambda: insp._set("button", btn.currentData()))
    form.addRow("Buton", btn)
    form.addRow("Adet", insp._spin("count", 1, 20))
    _auto_speed_rows(insp, form)
    form.addRow("Yumuşatma", insp._easing("easing"))


def _build_text(insp: StepInspector, form: QFormLayout):
    edit = QTextEdit()
    edit.setPlaceholderText("Yazılacak metin…")
    edit.setPlainText(insp._step.text)
    edit.setFixedHeight(90)
    edit.textChanged.connect(lambda: insp._set("text", edit.toPlainText()))
    form.addRow("Metin", edit)
    form.addRow("Hız (kar/sn)", insp._dspin("cps", 1, 500, 1))


def _build_key(insp: StepInspector, form: QFormLayout):
    edit = QLineEdit(insp._step.keys)
    edit.setPlaceholderText("enter · tab · cmd+t · cmd+shift+r")
    edit.textChanged.connect(lambda v: insp._set("keys", v))
    form.addRow("Tuşlar", edit)
    hint = QLabel("Birden fazla tuşu + ile birleştir. Örn: cmd+l")
    hint.setObjectName("muted")
    form.addRow("", hint)


def _build_scroll(insp: StepInspector, form: QFormLayout):
    form.addRow("Yatay (dx)", insp._spin("dx", -100000, 100000, 10))
    form.addRow("Dikey (dy)", insp._spin("dy", -100000, 100000, 10))
    form.addRow("Yumuşaklık", insp._spin("steps", 1, 2000))
    hint = QLabel("Dikey negatif = aşağı kaydır.")
    hint.setObjectName("muted")
    form.addRow("", hint)


def _build_wait(insp: StepInspector, form: QFormLayout):
    form.addRow("Saniye", insp._dspin("seconds", 0.1, 3600, 0.1))


_BUILDERS = {
    StepType.move: _build_move,
    StepType.click: _build_click,
    StepType.text: _build_text,
    StepType.key: _build_key,
    StepType.scroll: _build_scroll,
    StepType.wait: _build_wait,
}
