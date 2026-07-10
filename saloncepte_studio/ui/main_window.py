"""Main window — three columns: Scenes · Steps · Inspector, plus the run bar."""
from __future__ import annotations

from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox,
    QPushButton, QScrollArea, QSpinBox, QDoubleSpinBox, QVBoxLayout, QWidget,
    QProgressBar, QWidgetAction,
)

from .. import permissions, storage
from ..models import Scene, Settings, StepType, make_step
from ..engine.player import PlayerThread
from ..engine import recorder
from . import branding, step_row
from .capture import LightCaptureController, GlobalShortcuts, SHORTCUT_DEFS, MOD_LABEL
from .step_card import StepCard, StepList
from .step_editor import StepInspector

# type → display shortcut, e.g. StepType.click → "⌃⌥⌘C"
_STEP_SHORTCUT = {t: f"{MOD_LABEL}{letter}" for t, letter, _vk in SHORTCUT_DEFS}
_STEP_SHORT = {
    StepType.click: "Tıkla", StepType.move: "Mouse", StepType.text: "Metin",
    StepType.key: "Tuş", StepType.scroll: "Scroll", StepType.wait: "Bekle",
}

_ADD_MENU = [
    (StepType.move, "➜  Mouse Hareketi"),
    (StepType.click, "◉  Tıklama"),
    (StepType.text, "⌨  Metin Yaz"),
    (StepType.key, "⎋  Tuş / Kısayol"),
    (StepType.scroll, "↕  Kaydırma"),
    (StepType.wait, "⏸  Bekle"),
]


def _panel(name="panel") -> QWidget:
    w = QWidget()
    w.setObjectName(name)
    return w


def _repolish(widget, object_name: str) -> None:
    """Swap a widget's objectName and force Qt to re-apply the stylesheet."""
    widget.setObjectName(object_name)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def _section_header(icon: str, text: str, badge: str = "badgeGreen",
                    subtitle: str = "") -> QWidget:
    """Colored icon badge + title (+ optional subtitle) — house section style."""
    wrap = QWidget()
    h = QHBoxLayout(wrap)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(11)
    b = QLabel(icon)
    b.setObjectName(badge)
    h.addWidget(b)
    col = QVBoxLayout()
    col.setContentsMargins(0, 0, 0, 0)
    col.setSpacing(1)
    title = QLabel(text)
    title.setObjectName("h1")
    col.addWidget(title)
    if subtitle:
        sub = QLabel(subtitle)
        sub.setObjectName("muted")
        col.addWidget(sub)
    h.addLayout(col)
    h.addStretch(1)
    return wrap


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("root")
        self.setWindowTitle("SaloneCepte Studio")
        self.resize(1180, 760)

        self.settings: Settings = storage.load_settings()
        self.scenes: list[Scene] = storage.load_scenes()
        self.current: Scene | None = None
        self._player: PlayerThread | None = None
        self._capture: LightCaptureController | None = None
        self._pick_target = None   # step being retargeted in single-pick mode

        # always-on global shortcuts (⌃⌥⌘ + letter → add a step at mouse pos)
        self._shortcuts = GlobalShortcuts(self)
        self._shortcuts.triggered.connect(self._on_add_step_requested)
        self._shortcuts.start()

        self._build()

        if not self.scenes:
            self._new_scene()
        else:
            self._select_scene(0)

    # ================= layout ==================================================
    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 16)
        outer.setSpacing(12)
        outer.addWidget(self._build_header())
        cols = QHBoxLayout(); cols.setSpacing(14)
        cols.addWidget(self._build_sidebar(), 0)
        cols.addWidget(self._build_center(), 1)
        cols.addWidget(self._build_inspector(), 0)
        outer.addLayout(cols, 1)

    def _build_header(self) -> QWidget:
        wrap = QWidget(); wrap.setObjectName("header")
        h = QHBoxLayout(wrap); h.setContentsMargins(6, 0, 6, 0); h.setSpacing(11)
        badge = QLabel()
        badge.setPixmap(branding.logo_pixmap(34))
        badge.setFixedSize(34, 34)
        h.addWidget(badge)
        col = QVBoxLayout(); col.setContentsMargins(0, 0, 0, 0); col.setSpacing(0)
        t = QLabel("SaloneCepte Studio"); t.setObjectName("appTitle")
        s = QLabel("Ekran kaydı koreografisi — tıkla, sırala, kaydet")
        s.setObjectName("caption")
        col.addWidget(t); col.addWidget(s)
        h.addLayout(col); h.addStretch(1)
        return wrap

    def _build_sidebar(self) -> QWidget:
        panel = _panel()
        panel.setFixedWidth(250)
        v = QVBoxLayout(panel)
        v.setContentsMargins(16, 16, 16, 16)
        v.setSpacing(12)

        v.addWidget(_section_header("✦", "Sahneler", "badgeGreen"))

        self.scene_list = QListWidget()
        self.scene_list.setObjectName("scenes")
        self.scene_list.currentRowChanged.connect(self._on_scene_row)
        v.addWidget(self.scene_list, 1)

        add = QPushButton("+  Yeni Sahne")
        add.setObjectName("accent")
        add.clicked.connect(self._new_scene)
        v.addWidget(add)

        row = QHBoxLayout()
        dup = QPushButton("Kopyala"); dup.setObjectName("ghost")
        dup.clicked.connect(self._duplicate_scene)
        dele = QPushButton("Sil"); dele.setObjectName("danger")
        dele.clicked.connect(self._delete_scene)
        row.addWidget(dup); row.addWidget(dele)
        v.addLayout(row)

        io = QHBoxLayout()
        exp = QPushButton("⤓  Dışa Aktar"); exp.setObjectName("ghost")
        exp.setToolTip("Seçili sahneyi .json olarak dışa aktar")
        exp.clicked.connect(self._export_scene)
        imp = QPushButton("⤒  İçe Aktar"); imp.setObjectName("ghost")
        imp.setToolTip("Bir .json sahne dosyasını kütüphaneye ekle")
        imp.clicked.connect(self._import_scene)
        io.addWidget(exp); io.addWidget(imp)
        v.addLayout(io)

        self._refresh_scene_list()
        return panel

    def _build_center(self) -> QWidget:
        panel = _panel()
        v = QVBoxLayout(panel)
        v.setContentsMargins(18, 18, 18, 18)
        v.setSpacing(14)

        v.addWidget(_section_header(
            "◎", "Koreografi", "badgeTeal",
            subtitle="Sahne adı · açılacak adres · açılış gecikmesi",
        ))

        # scene meta
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Sahne adı")
        self.name_edit.textChanged.connect(self._on_name)
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://…")
        self.url_edit.textChanged.connect(self._on_url)
        self.delay_spin = QDoubleSpinBox()
        self.delay_spin.setRange(0, 30); self.delay_spin.setSuffix(" sn")
        self.delay_spin.setToolTip("Chrome açıldıktan sonra başlamadan önce bekleme")
        self.delay_spin.valueChanged.connect(self._on_delay)

        meta = QHBoxLayout(); meta.setSpacing(10)
        meta.addWidget(self.name_edit, 2)
        meta.addWidget(self.url_edit, 3)
        meta.addWidget(self.delay_spin, 0)
        v.addLayout(meta)

        # steps header + add
        sh = QHBoxLayout()
        lbl = QLabel("Adımlar"); lbl.setObjectName("h2")
        sh.addWidget(lbl)
        self.step_count_lbl = QLabel(""); self.step_count_lbl.setObjectName("chip")
        sh.addWidget(self.step_count_lbl)
        sh.addStretch(1)
        self.capture_btn = QPushButton("◎  Yakalama Modu")
        self.capture_btn.setObjectName("ghost")
        self.capture_btn.setToolTip("Bir adım seç, hedefe tıkla → konumu ayarlanır (karartma yok)")
        self.capture_btn.clicked.connect(self._toggle_capture)
        sh.addWidget(self.capture_btn)
        add_btn = QPushButton("+  Adım Ekle  ▾"); add_btn.setObjectName("accent")
        add_btn.clicked.connect(self._show_add_menu)
        self._add_btn = add_btn
        sh.addWidget(add_btn)
        v.addLayout(sh)

        # always-visible shortcut legend (work anywhere, even in Chrome)
        legend = QHBoxLayout(); legend.setSpacing(6)
        hint = QLabel(f"Her yerde  {MOD_LABEL} +"); hint.setObjectName("caption")
        legend.addWidget(hint)
        for st_type, letter, _vk in SHORTCUT_DEFS:
            chip = QLabel(f"{letter} {_STEP_SHORT.get(st_type, '')}")
            chip.setObjectName("kbd")
            chip.setToolTip(f"{MOD_LABEL}{letter} → {_STEP_SHORT.get(st_type,'')} adımı ekle")
            legend.addWidget(chip)
        legend.addStretch(1)
        v.addLayout(legend)

        # step list — custom card widgets, drag-to-reorder
        self.step_list = StepList()
        self.step_list.setObjectName("steps")
        self.step_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.step_list.setDefaultDropAction(Qt.MoveAction)
        self.step_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.step_list.setSpacing(0)
        self.step_list.currentRowChanged.connect(self._on_step_row)
        self.step_list.dropped.connect(self._on_rows_moved)
        self.step_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.step_list.customContextMenuRequested.connect(self._step_context)
        v.addWidget(self.step_list, 1)

        # secondary controls (keyboard-accessible reorder + delete)
        sr = QHBoxLayout()
        hintr = QLabel("Sürükleyerek sırala"); hintr.setObjectName("caption")
        sr.addWidget(hintr); sr.addStretch(1)
        up = QPushButton("↑"); up.setObjectName("iconbtn"); up.setToolTip("Yukarı taşı")
        up.clicked.connect(lambda: self._move_step(-1))
        down = QPushButton("↓"); down.setObjectName("iconbtn"); down.setToolTip("Aşağı taşı")
        down.clicked.connect(lambda: self._move_step(1))
        rm = QPushButton("Sil"); rm.setObjectName("danger"); rm.clicked.connect(self._delete_step)
        sr.addWidget(up); sr.addWidget(down); sr.addWidget(rm)
        v.addLayout(sr)

        return panel

    def _build_inspector(self) -> QWidget:
        panel = _panel()
        panel.setFixedWidth(340)
        v = QVBoxLayout(panel)
        v.setContentsMargins(18, 18, 18, 18)
        v.setSpacing(14)

        v.addWidget(_section_header("⚙", "Adım Ayarları", "badgeIndigo"))

        self.inspector = StepInspector()
        self.inspector.setStyleSheet("background: transparent;")
        self.inspector.changed.connect(self._on_step_edited)
        self.inspector.pick_requested.connect(self._begin_pick)
        area = QScrollArea(); area.setWidgetResizable(True); area.setWidget(self.inspector)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.setStyleSheet("background: transparent;")
        area.viewport().setStyleSheet("background: transparent;")
        v.addWidget(area, 1)

        v.addWidget(self._divider())

        # ---- run controls ----
        self.progress = QProgressBar(); self.progress.setTextVisible(False)
        self.progress.setRange(0, 1); self.progress.setValue(0)
        v.addWidget(self.progress)

        self.log_label = QLabel("Hazır."); self.log_label.setObjectName("log")
        self.log_label.setWordWrap(True)
        self.log_label.setMinimumHeight(56)
        self.log_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        v.addWidget(self.log_label)

        btn_row = QHBoxLayout()
        self.play_btn = QPushButton("▶  Önizle"); self.play_btn.setObjectName("ghost")
        self.play_btn.clicked.connect(lambda: self._play(record=False))
        self.rec_btn = QPushButton("●  Kaydet"); self.rec_btn.setObjectName("accent")
        self.rec_btn.clicked.connect(lambda: self._play(record=True))
        btn_row.addWidget(self.play_btn); btn_row.addWidget(self.rec_btn)
        v.addLayout(btn_row)

        self.stop_btn = QPushButton("■  Durdur"); self.stop_btn.setObjectName("danger")
        self.stop_btn.clicked.connect(self._stop); self.stop_btn.setEnabled(False)
        v.addWidget(self.stop_btn)

        settings_btn = QPushButton("⚙  Ayarlar & Çıktı Klasörü"); settings_btn.setObjectName("ghost")
        settings_btn.clicked.connect(self._open_settings)
        v.addWidget(settings_btn)

        return panel

    def _divider(self) -> QFrame:
        line = QFrame(); line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color:#2b303c; background:#2b303c; max-height:1px;")
        return line

    # ================= scene ops ==============================================
    def _refresh_scene_list(self):
        self.scene_list.blockSignals(True)
        self.scene_list.clear()
        for sc in self.scenes:
            item = QListWidgetItem(f"{sc.name}\n{len(sc.steps)} adım")
            self.scene_list.addItem(item)
        self.scene_list.blockSignals(False)

    def _select_scene(self, row: int):
        if 0 <= row < len(self.scenes):
            self.scene_list.setCurrentRow(row)

    def _on_scene_row(self, row: int):
        if row < 0 or row >= len(self.scenes):
            return
        self.current = self.scenes[row]
        self.name_edit.setText(self.current.name)
        self.url_edit.setText(self.current.url)
        self.delay_spin.setValue(self.current.startup_delay)
        self._refresh_step_list()
        self.inspector.clear()

    def _new_scene(self):
        sc = Scene()
        self.scenes.append(sc)
        storage.save_scene(sc)
        self._refresh_scene_list()
        self._select_scene(len(self.scenes) - 1)

    def _duplicate_scene(self):
        if not self.current:
            return
        data = self.current.to_json()
        data.pop("id", None)
        clone = Scene.from_json(data)
        clone.name = self.current.name + " kopya"
        self.scenes.append(clone)
        storage.save_scene(clone)
        self._refresh_scene_list()
        self._select_scene(len(self.scenes) - 1)

    def _export_scene(self):
        if not self.current:
            return
        safe = "".join(c for c in self.current.name if c.isalnum() or c in "-_ ").strip() or "sahne"
        path, _ = QFileDialog.getSaveFileName(
            self, "Sahneyi dışa aktar", f"{safe}.json", "Sahne (*.json)")
        if not path:
            return
        try:
            storage.export_scene(self.current, path)
            self._log(f"Dışa aktarıldı: {Path(path).name}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "Dışa aktarma", str(e))

    def _import_scene(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Sahne içe aktar", "", "Sahne (*.json)")
        if not path:
            return
        try:
            imported = storage.import_file(path)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "İçe aktarma", f"Okunamadı: {e}")
            return
        if not imported:
            return
        self.scenes.extend(imported)
        self._refresh_scene_list()
        self._select_scene(len(self.scenes) - 1)
        self._log(f"{len(imported)} sahne içe aktarıldı.")

    def _delete_scene(self):
        if not self.current:
            return
        if QMessageBox.question(self, "Sahneyi sil",
                                f"“{self.current.name}” silinsin mi?") != QMessageBox.Yes:
            return
        storage.delete_scene(self.current)
        try:
            row = self.scenes.index(self.current)
        except ValueError:
            row = self.scene_list.currentRow()
        if 0 <= row < len(self.scenes):
            self.scenes.pop(row)
        self._refresh_scene_list()
        if self.scenes:
            self._select_scene(min(row, len(self.scenes) - 1))
        else:
            self._new_scene()

    def _on_name(self, v):
        if self.current:
            self.current.name = v
            self._save_current()
            item = self.scene_list.currentItem()
            if item:
                item.setText(f"{v}\n{len(self.current.steps)} adım")

    def _on_url(self, v):
        if self.current:
            self.current.url = v; self._save_current()

    def _on_delay(self, v):
        if self.current:
            self.current.startup_delay = v; self._save_current()

    def _save_current(self):
        if self.current:
            storage.save_scene(self.current)

    # ================= step ops ===============================================
    def _card(self, row: int) -> StepCard | None:
        item = self.step_list.item(row)
        return self.step_list.itemWidget(item) if item else None

    def _refresh_step_list(self, keep_row: int | None = None):
        self.step_list.blockSignals(True)
        self.step_list.clear()
        for i, st in enumerate(self.current.steps if self.current else [], start=1):
            item = QListWidgetItem()
            item.setData(Qt.UserRole, st.id)   # survives InternalMove; widget doesn't
            card = StepCard(st, i)
            item.setSizeHint(QSize(0, card.sizeHint().height()))
            self.step_list.addItem(item)
            self.step_list.setItemWidget(item, card)
        self.step_list.blockSignals(False)
        self._sync_scene_count()
        if keep_row is not None and 0 <= keep_row < self.step_list.count():
            self.step_list.setCurrentRow(keep_row)
        self._sync_selection()

    def _sync_selection(self):
        cur = self.step_list.currentRow()
        for r in range(self.step_list.count()):
            c = self._card(r)
            if c:
                c.set_selected(r == cur)

    def _show_add_menu(self):
        menu = QMenu(self)
        for st_type, letter, _vk in SHORTCUT_DEFS:
            menu.addAction(self._menu_row_action(menu, st_type,
                                                 _STEP_SHORTCUT.get(st_type, "")))
        menu.exec(self._add_btn.mapToGlobal(self._add_btn.rect().bottomLeft()))

    def _menu_row_action(self, menu, st_type, shortcut):
        """A QWidgetAction row: colored icon · label · small shortcut chip."""
        row = QPushButton(); row.setObjectName("menuRow")
        row.setCursor(Qt.PointingHandCursor)
        row.setMinimumWidth(230)
        h = QHBoxLayout(row); h.setContentsMargins(4, 2, 6, 2); h.setSpacing(10)
        icon = QLabel(step_row._ICONS[st_type]); icon.setObjectName("menuIcon")
        icon.setStyleSheet(f"color: {step_row._COLORS[st_type]}; background: transparent;")
        name = QLabel(step_row._TITLES[st_type])
        kbd = QLabel(shortcut); kbd.setObjectName("menuKbd")
        h.addWidget(icon); h.addWidget(name); h.addStretch(1); h.addWidget(kbd)
        row.clicked.connect(lambda: (self._add_step(st_type), menu.close()))
        act = QWidgetAction(menu); act.setDefaultWidget(row)
        return act

    def _add_step(self, st_type: StepType):
        if not self.current:
            return
        step = make_step(st_type)
        self.current.steps.append(step)
        self._save_current()
        self._refresh_step_list(keep_row=len(self.current.steps) - 1)

    def _on_step_row(self, row: int):
        if self.current and 0 <= row < len(self.current.steps):
            self.inspector.set_step(self.current.steps[row])
        else:
            self.inspector.clear()
        self._sync_selection()

    def _update_step_row(self, row: int) -> None:
        """Refresh ONE card in place — never rebuild the list (keeps input focus)."""
        if self.current and 0 <= row < self.step_list.count():
            card = self._card(row)
            if card:
                card.update_content(self.current.steps[row], row + 1)

    def _on_rows_moved(self, *args):
        """Drag-reorder finished → rebuild model order from the item id order.

        Item widgets don't survive an InternalMove, but item data (the step id in
        UserRole) does — so we reorder the model by reading those ids, then
        rebuild the cards fresh."""
        if not self.current:
            return
        by_id = {s.id: s for s in self.current.steps}
        new_order = []
        for r in range(self.step_list.count()):
            sid = self.step_list.item(r).data(Qt.UserRole)
            if sid in by_id:
                new_order.append(by_id[sid])
        if len(new_order) == len(self.current.steps):
            self.current.steps = new_order
            self._save_current()
            self._refresh_step_list(keep_row=self.step_list.currentRow())

    def _on_step_edited(self):
        self._save_current()
        self._update_step_row(self.step_list.currentRow())

    def _delete_step(self):
        row = self.step_list.currentRow()
        if self.current and 0 <= row < len(self.current.steps):
            self.current.steps.pop(row)
            self._save_current()
            self._refresh_step_list(keep_row=min(row, len(self.current.steps) - 1))
            self._sync_scene_count()
            self.inspector.clear()

    def _move_step(self, delta: int):
        row = self.step_list.currentRow()
        if not self.current:
            return
        new = row + delta
        if 0 <= row < len(self.current.steps) and 0 <= new < len(self.current.steps):
            steps = self.current.steps
            steps[row], steps[new] = steps[new], steps[row]
            self._save_current()
            self._refresh_step_list(keep_row=new)

    def _step_context(self, pos):
        row = self.step_list.indexAt(pos).row()
        if row < 0:
            return
        self.step_list.setCurrentRow(row)
        menu = QMenu(self)
        menu.addAction("Sil", self._delete_step)
        menu.addAction("Yukarı taşı", lambda: self._move_step(-1))
        menu.addAction("Aşağı taşı", lambda: self._move_step(1))
        menu.exec(self.step_list.mapToGlobal(pos))

    def _sync_scene_count(self):
        n = len(self.current.steps) if self.current else 0
        self.step_count_lbl.setText(f"{n} adım")
        item = self.scene_list.currentItem()
        if item and self.current:
            item.setText(f"{self.current.name}\n{n} adım")

    # ================= capture mode (lightweight, no overlay) =================
    def _app_rect(self):
        """Global rect of this window — clicks inside it are ignored on capture."""
        g = self.frameGeometry()
        return (g.x(), g.y(), g.width(), g.height())

    def _toggle_capture(self):
        if self._capture is not None:      # already running → stop
            self._capture.finish()
            return
        self._start_capture()

    def _start_capture(self, single_step=None):
        if not self.current:
            return
        if self._capture is not None:
            return
        self._pick_target = single_step   # None → retarget whatever is selected
        self._capture = LightCaptureController(
            self._app_rect, single=single_step is not None, parent=self
        )
        self._capture.point.connect(self._on_capture_point)
        self._capture.feedback.connect(self._log)
        self._capture.finished.connect(self._on_capture_finished)
        self._capture.start()
        if single_step is None:
            self.capture_btn.setText("■  Yakalamayı Bitir")
            _repolish(self.capture_btn, "danger")

    def _begin_pick(self, step):
        """Inspector 'Yakala' → single-shot: next click sets THIS step's coord."""
        if self._capture is None:
            self._start_capture(single_step=step)

    def _on_capture_point(self, x: int, y: int):
        """Apply a captured click to the target step's coordinate (no new step)."""
        step = self._pick_target
        if step is None:                       # continuous mode → currently selected
            row = self.step_list.currentRow()
            if not (self.current and 0 <= row < len(self.current.steps)):
                self._log("Önce konumunu değiştireceğin bir adım seç.")
                return
            step = self.current.steps[row]
        if not hasattr(step, "x"):
            self._log("Seçili adımın konumu yok (mouse/tıklama adımı seç).")
            return
        step.x = x
        step.y = y
        # if the inspector is showing this step, refresh its X/Y fields
        if getattr(self.inspector, "_step", None) is step:
            self.inspector.apply_picked(x, y)
        self._save_current()
        self._update_step_row(self.step_list.currentRow())
        if self._capture is not None:
            self._capture.note_applied()
        self._log(f"Adım konumu ayarlandı: ({x}, {y})")

    def _on_add_step_requested(self, type_value: str, mx: int, my: int):
        """A ⌘⌃ chord fired on the Chrome screen → append a step of that type."""
        if not self.current:
            return
        st_type = StepType(type_value)
        step = make_step(st_type)
        if st_type == StepType.click:
            step.x, step.y = mx, my
        elif st_type == StepType.move:
            step.x, step.y = mx, my
        self.current.steps.append(step)
        self._save_current()
        self._refresh_step_list(keep_row=len(self.current.steps) - 1)
        self._sync_scene_count()
        self._log(f"＋ {step_row.title(step)} eklendi"
                  + (f"  ({mx}, {my})" if hasattr(step, "x") else ""))

    def _on_capture_finished(self, count: int):
        self._capture = None
        self._pick_target = None
        self.capture_btn.setText("◎  Yakalama Modu")
        _repolish(self.capture_btn, "ghost")
        if count:
            self._log(f"Yakalama bitti — {count} konum ayarlandı.")

    # ================= playback ===============================================
    def _play(self, record: bool):
        if not self.current or not self.current.steps:
            self._log("Önce adım ekleyin.")
            return
        if self._player and self._player.isRunning():
            return
        if record and permissions.IS_MAC and not permissions.accessibility_trusted():
            self._permission_hint()
            return
        if self._capture is not None:
            self._capture.finish()
        self.progress.setRange(0, len(self.current.steps))
        self.progress.setValue(0)
        self._set_running(True)

        # geometry only matters if the app is asked to launch Chrome itself
        geo = None
        if self.settings.launch_chrome:
            g = self.screen().availableGeometry()
            geo = (g.x(), g.y(), g.width(), g.height())
        self._player = PlayerThread(
            self.current, self.settings, record=record, geometry=geo,
        )
        self._player.log.connect(self._log)
        self._player.progress.connect(self._on_progress)
        self._player.finished_ok.connect(self._on_finished)
        self._player.failed.connect(self._on_failed)
        self._player.start()

    def _stop(self):
        if self._player and self._player.isRunning():
            self._player.request_stop()
            self._log("Durduruluyor…")

    def _on_progress(self, cur, total):
        self.progress.setValue(cur)

    def _on_finished(self, path):
        self._set_running(False)
        self.progress.setValue(self.progress.maximum())
        if path:
            self._log(f"✓ Kayıt tamam:\n{Path(path).name}")
        else:
            self._log("✓ Önizleme tamam.")

    def _on_failed(self, msg):
        self._set_running(False)
        self._log(f"✗ {msg}")
        QMessageBox.warning(self, "Hata", msg)

    def _set_running(self, running: bool):
        self.play_btn.setEnabled(not running)
        self.rec_btn.setEnabled(not running)
        self.stop_btn.setEnabled(running)

    def _permission_hint(self):
        box = QMessageBox(self)
        box.setWindowTitle("İzin gerekli")
        box.setText("Mouse ve klavye kontrolü için Erişilebilirlik izni gerekiyor.")
        box.setInformativeText("Sistem Ayarları > Gizlilik ve Güvenlik > Erişilebilirlik'ten "
                               "bu uygulamayı (Terminal/Python) etkinleştirin.\n\n"
                               "Global kısayollar (⌃⌥⌘…) için ayrıca "
                               "Gizlilik > Giriş İzleme (Input Monitoring) izni gerekir.")
        openb = box.addButton("Ayarları Aç", QMessageBox.AcceptRole)
        box.addButton("Kapat", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() == openb:
            permissions.open_privacy_pane("Privacy_Accessibility")

    # ================= settings ===============================================
    def _open_settings(self):
        SettingsPanel(self).exec_inline()

    def _log(self, msg: str):
        self.log_label.setText(msg)

    def closeEvent(self, e):
        self._shortcuts.stop()
        if self._capture is not None:
            self._capture.finish()
        if self._player and self._player.isRunning():
            self._player.request_stop()
            self._player.wait(3000)
        super().closeEvent(e)


# lightweight inline settings (no modal popup — uses a side sheet dialog)
from PySide6.QtWidgets import QDialog  # noqa: E402


class SettingsPanel(QDialog):
    def __init__(self, parent: MainWindow):
        super().__init__(parent)
        self.mw = parent
        self.setWindowTitle("Ayarlar")
        self.setObjectName("root")
        self.setMinimumWidth(420)
        s = parent.settings

        v = QVBoxLayout(self)
        v.setContentsMargins(20, 20, 20, 20); v.setSpacing(14)
        title = QLabel("Ayarlar"); title.setObjectName("h1"); v.addWidget(title)

        # output dir
        v.addWidget(self._label("Çıktı klasörü (kayıtlar buraya)"))
        row = QHBoxLayout()
        self.dir_edit = QLineEdit(s.output_dir); row.addWidget(self.dir_edit, 1)
        browse = QPushButton("Seç"); browse.setObjectName("accent")
        browse.clicked.connect(self._browse); row.addWidget(browse)
        v.addLayout(row)

        # fps
        v.addWidget(self._label("Kare hızı (FPS)"))
        self.fps = QSpinBox(); self.fps.setRange(10, 60); self.fps.setValue(s.fps)
        v.addWidget(self.fps)

        # countdown
        v.addWidget(self._label("Geri sayım (sn)"))
        self.count = QSpinBox(); self.count.setRange(0, 10); self.count.setValue(s.countdown)
        v.addWidget(self.count)

        # motion speed (auto glide duration = distance / speed)
        v.addWidget(self._label("Mouse hızı (px/sn) — otomatik süre bunu kullanır"))
        self.speed = QSpinBox(); self.speed.setRange(200, 8000); self.speed.setSingleStep(100)
        self.speed.setValue(int(s.motion_speed)); v.addWidget(self.speed)

        # recording screen (which display ffmpeg captures)
        v.addWidget(self._label("Kayıt ekranı (hangi monitör kaydedilecek)"))
        drow = QHBoxLayout()
        self.screen_combo = QComboBox(); self.screen_combo.setEditable(True)
        self._fill_combo(self.screen_combo, [], s.screen_device or "Capture screen 0")
        drow.addWidget(self.screen_combo, 1)
        listb = QPushButton("Cihazları Tara"); listb.setObjectName("ghost")
        listb.setToolTip("Bağlı ekranları ve ses cihazlarını ffmpeg ile listele")
        listb.clicked.connect(self._scan_devices); drow.addWidget(listb)
        v.addLayout(drow)
        self.screen_hint = QLabel("Birden fazla monitör varsa “Cihazları Tara”ya bas ve "
                                  "kaydetmek istediğin “Capture screen N”i seç.")
        self.screen_hint.setObjectName("muted"); self.screen_hint.setWordWrap(True)
        v.addWidget(self.screen_hint)

        self.cursor = QCheckBox("Kayıtta imleci göster")
        self.cursor.setChecked(s.capture_cursor); v.addWidget(self.cursor)

        # --- audio (both off by default; nothing is captured unless toggled) ---
        v.addWidget(self._divider_line())
        v.addWidget(self._label("Ses (varsayılan kapalı — otomatik ses alınmaz)"))

        self.mic_check = QCheckBox("Mikrofon sesini kaydet")
        self.mic_check.setChecked(bool(s.mic_device))
        v.addWidget(self.mic_check)
        self.mic_combo = QComboBox(); self.mic_combo.setEditable(True)
        self._fill_combo(self.mic_combo, [], s.mic_device)
        self.mic_combo.setEnabled(bool(s.mic_device))
        self.mic_check.toggled.connect(self.mic_combo.setEnabled)
        v.addWidget(self.mic_combo)

        self.sys_check = QCheckBox("Ekran / sistem sesini kaydet")
        self.sys_check.setChecked(bool(s.system_audio_device))
        v.addWidget(self.sys_check)
        self.sys_combo = QComboBox(); self.sys_combo.setEditable(True)
        self._fill_combo(self.sys_combo, [], s.system_audio_device)
        self.sys_combo.setEnabled(bool(s.system_audio_device))
        self.sys_check.toggled.connect(self.sys_combo.setEnabled)
        v.addWidget(self.sys_combo)
        self.audio_hint = QLabel(
            "macOS sistem sesini yakalamak için sanal bir ses aygıtı (ör. BlackHole) "
            "kurulu olmalıdır; “Cihazları Tara” listesinde çıkarsa onu seç. "
            "Mikrofon için bir mikrofon aygıtı seç.")
        self.audio_hint.setObjectName("muted"); self.audio_hint.setWordWrap(True)
        v.addWidget(self.audio_hint)

        self.launch = QCheckBox("Chrome'u uygulama açsın (kapalı: pencereyi kendim açarım)")
        self.launch.setChecked(s.launch_chrome); v.addWidget(self.launch)

        v.addStretch(1)
        row2 = QHBoxLayout()
        cancel = QPushButton("Vazgeç"); cancel.setObjectName("ghost"); cancel.clicked.connect(self.reject)
        save = QPushButton("Kaydet"); save.setObjectName("accent"); save.clicked.connect(self._save)
        row2.addStretch(1); row2.addWidget(cancel); row2.addWidget(save)
        v.addLayout(row2)

    def _label(self, t):
        l = QLabel(t); l.setObjectName("muted"); return l

    def _divider_line(self) -> QFrame:
        line = QFrame(); line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color:#2b303c; background:#2b303c; max-height:1px;")
        return line

    def _fill_combo(self, combo: QComboBox, labels: list[str], current: str) -> None:
        """Populate an editable combo with device labels, preserving ``current``."""
        combo.blockSignals(True)
        combo.clear()
        seen = []
        for label in labels:
            if label and label not in seen:
                combo.addItem(label); seen.append(label)
        if current and current not in seen:
            combo.insertItem(0, current)
        combo.setCurrentText(current or "")
        combo.blockSignals(False)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Çıktı klasörü seç", self.dir_edit.text())
        if d:
            self.dir_edit.setText(d)

    def _scan_devices(self):
        """List screens + audio devices via ffmpeg and fill all three combos."""
        self.screen_hint.setText("Cihazlar taranıyor…")
        self.screen_hint.repaint()
        try:
            screens = recorder.list_screens()
            audios = recorder.list_audio_devices()
        except Exception as e:  # noqa: BLE001
            self.screen_hint.setText(f"Cihazlar taranamadı: {e}")
            return
        if not screens and not audios:
            self.screen_hint.setText("Cihaz bulunamadı (ffmpeg / ekran-ses izni gerekebilir).")
            return
        self._fill_combo(self.screen_combo, [label for _i, label in screens],
                         self.screen_combo.currentText().strip())
        audio_labels = [label for _i, label in audios]
        self._fill_combo(self.mic_combo, audio_labels, self.mic_combo.currentText().strip())
        self._fill_combo(self.sys_combo, audio_labels, self.sys_combo.currentText().strip())
        s_txt = "  ·  ".join(label for _i, label in screens) or "—"
        a_txt = "  ·  ".join(audio_labels) or "yok"
        self.screen_hint.setText(f"Ekranlar: {s_txt}")
        self.audio_hint.setText(f"Ses aygıtları: {a_txt}  ·  Sistem sesi için BlackHole gibi "
                                "sanal bir aygıt gerekir.")

    def _save(self):
        s = self.mw.settings
        s.output_dir = self.dir_edit.text().strip() or s.output_dir
        s.fps = self.fps.value()
        s.countdown = self.count.value()
        s.capture_cursor = self.cursor.isChecked()
        s.launch_chrome = self.launch.isChecked()
        s.screen_device = self.screen_combo.currentText().strip() or "Capture screen 0"
        s.mic_device = self.mic_combo.currentText().strip() if self.mic_check.isChecked() else ""
        s.system_audio_device = (self.sys_combo.currentText().strip()
                                 if self.sys_check.isChecked() else "")
        s.motion_speed = float(self.speed.value())
        storage.save_settings(s)
        self.mw._log("Ayarlar kaydedildi.")
        self.accept()

    def exec_inline(self):
        return self.exec()
