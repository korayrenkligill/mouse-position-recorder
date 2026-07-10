"""Dark (OLED-friendly) theme — slate surfaces + a muted "run" green accent.

Design system (ui-ux-pro-max → developer automation tool, dark): deep slate
background, layered surfaces, one green accent reserved for the primary run
action, Inter type, generous 8px spacing rhythm, clear hover/selected/disabled
states, visible focus. Soft/muted per house style — no high-saturation fills,
no hard boxed-in-box borders.
"""

# ---- semantic tokens ----
BG        = "#0e1320"   # window
PANEL     = "#151b28"   # primary surface (columns)
PANEL_2   = "#1d2434"   # raised surface (rows, inputs bg)
HOVER     = "#252e42"   # hover fill
STROKE    = "#2a3346"   # hairline separators / input borders
TEXT      = "#f3f6fb"   # primary text
TEXT_2    = "#c2cad9"   # secondary text
MUTED     = "#7b8698"   # tertiary / captions
ACCENT    = "#54c48d"   # muted run-green (primary action)
ACCENT_DK = "#43a577"
ACCENT_INK = "#04150d"  # text on accent
DANGER    = "#e07b76"   # soft red
FOCUS     = "#54c48d"

# section badge tints (soft, low-saturation)
BADGE_GREEN  = "#1f3b30"
BADGE_INDIGO = "#2a3357"
BADGE_AMBER  = "#443a24"

# per-category icon color — clean, well-separated hues (no background chip)
CAT_MOVE   = "#5b9dff"   # blue
CAT_CLICK  = "#4fd08a"   # green
CAT_TEXT   = "#b98cff"   # purple
CAT_KEY    = "#efb45f"   # amber
CAT_SCROLL = "#ef8fb0"   # rose
CAT_WAIT   = "#9aa3b4"   # slate

FONT = "Inter, -apple-system, 'SF Pro Text', 'Segoe UI', sans-serif"

QSS = f"""
* {{ font-family: {FONT}; font-size: 13px; color: {TEXT}; outline: none; }}
QMainWindow, QWidget#root {{ background: {BG}; }}

/* ---- surfaces ---- */
QWidget#panel  {{ background: {PANEL};   border-radius: 20px; }}
QWidget#panel2 {{ background: {PANEL_2}; border-radius: 14px; }}
QWidget#header {{ background: transparent; }}

/* ---- type ---- */
QLabel#appTitle {{ font-size: 17px; font-weight: 700; letter-spacing: 0.2px; }}
QLabel#h1 {{ font-size: 16px; font-weight: 700; }}
QLabel#h2 {{ font-size: 13px; font-weight: 600; color: {TEXT_2}; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#caption {{ color: {MUTED}; font-size: 11px; }}
QLabel#fieldLabel {{ color: {TEXT_2}; font-size: 12px; font-weight: 600; }}

/* section icon badge */
QLabel#badgeGreen, QLabel#badgeIndigo, QLabel#badgeAmber {{
    border-radius: 10px; min-width: 32px; max-width: 32px;
    min-height: 32px; max-height: 32px; font-size: 15px;
    qproperty-alignment: AlignCenter;
}}
QLabel#badgeGreen  {{ background: {BADGE_GREEN};  color: {ACCENT}; }}
QLabel#badgeIndigo {{ background: {BADGE_INDIGO}; color: #9db0ff; }}
QLabel#badgeAmber  {{ background: {BADGE_AMBER};  color: #e6b877; }}

/* keyboard-shortcut chip */
QLabel#kbd {{
    background: {PANEL_2}; color: {TEXT_2};
    border: 1px solid {STROKE}; border-radius: 7px;
    padding: 2px 7px; font-size: 11px; font-weight: 600;
}}
QLabel#chip {{
    background: {PANEL_2}; color: {MUTED};
    border-radius: 999px; padding: 3px 11px; font-size: 11px;
}}

/* ---- buttons ---- */
QPushButton {{
    background: {PANEL_2}; border: none; border-radius: 12px;
    padding: 9px 15px; color: {TEXT_2}; font-weight: 500;
}}
QPushButton:hover {{ background: {HOVER}; color: {TEXT}; }}
QPushButton:pressed {{ background: {PANEL}; }}
QPushButton:disabled {{ color: {MUTED}; background: {PANEL}; }}
QPushButton#accent {{
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 {ACCENT}, stop:1 {ACCENT_DK});
    color: {ACCENT_INK}; font-weight: 700;
}}
QPushButton#accent:hover {{ background: {ACCENT}; }}
QPushButton#accent:disabled {{ background: {PANEL_2}; color: {MUTED}; }}
QPushButton#ghost {{ background: transparent; color: {MUTED}; }}
QPushButton#ghost:hover {{ background: {PANEL_2}; color: {TEXT}; }}
QPushButton#danger {{ background: transparent; color: {DANGER}; font-weight: 600; }}
QPushButton#danger:hover {{ background: {PANEL_2}; }}
QPushButton#iconbtn {{ background: {PANEL_2}; border-radius: 10px; padding: 7px 11px;
    color: {TEXT_2}; font-size: 14px; }}
QPushButton#iconbtn:hover {{ background: {HOVER}; color: {TEXT}; }}

/* ---- inputs ---- */
QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {BG}; border: 1px solid {STROKE}; border-radius: 12px;
    padding: 9px 12px; selection-background-color: {ACCENT}; selection-color: {ACCENT_INK};
}}
QLineEdit:hover, QTextEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover {{
    border: 1px solid {MUTED}; }}
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1px solid {FOCUS}; }}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background: {PANEL}; border: 1px solid {STROKE}; border-radius: 12px; padding: 5px;
    selection-background-color: {ACCENT}; selection-color: {ACCENT_INK}; }}

/* ---- scene list ---- */
QListWidget {{ background: transparent; border: none; }}
QListWidget#scenes::item {{
    background: {PANEL_2}; border-radius: 13px; padding: 12px 13px;
    margin-bottom: 8px; color: {TEXT_2}; }}
QListWidget#scenes::item:hover {{ background: {HOVER}; color: {TEXT}; }}
QListWidget#scenes::item:selected {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ACCENT}, stop:1 {ACCENT_DK});
    color: {ACCENT_INK}; }}

/* ---- step list (custom row widgets; item itself is transparent) ---- */
QListWidget#steps {{ background: transparent; border: none; }}
QListWidget#steps::item {{ background: transparent; margin: 0 0 8px 0; border-radius: 14px; }}
QListWidget#steps::item:selected {{ background: transparent; }}

/* step row card (custom widget) */
QWidget#stepCard {{ background: {PANEL_2}; border-radius: 14px; }}
QWidget#stepCard[selected="true"] {{ background: {HOVER}; }}
QWidget#stepCard[selected="true"] QLabel#stepBar {{ background: {ACCENT}; }}
QLabel#stepBar {{ background: transparent; border-radius: 2px; min-width: 4px; max-width: 4px; }}
QLabel#stepNum {{ color: {MUTED}; font-size: 12px; font-weight: 700; min-width: 20px;
    qproperty-alignment: 'AlignRight | AlignVCenter'; }}
QLabel#stepIcon {{ min-width: 26px; max-width: 26px; font-size: 17px;
    background: transparent; qproperty-alignment: AlignCenter; }}
QLabel#stepTitle {{ font-size: 13px; font-weight: 600; color: {TEXT}; }}
QLabel#stepSummary {{ font-size: 11px; color: {MUTED}; }}
QLabel#dragHandle {{ color: {MUTED}; font-size: 15px; }}

/* ---- misc ---- */
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px; }}
QScrollBar::handle:vertical {{ background: {STROKE}; border-radius: 5px; min-height: 34px; }}
QScrollBar::handle:vertical:hover {{ background: {MUTED}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QLabel#log {{ background: {BG}; border-radius: 12px; padding: 12px 14px; color: {TEXT_2};
    font-family: 'SF Mono', Menlo, monospace; font-size: 12px; }}
QProgressBar {{ background: {PANEL_2}; border: none; border-radius: 5px; height: 6px; }}
QProgressBar::chunk {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ACCENT}, stop:1 {ACCENT_DK});
    border-radius: 5px; }}
QCheckBox {{ spacing: 9px; color: {TEXT_2}; }}
QCheckBox::indicator {{ width: 20px; height: 20px; border-radius: 7px;
    border: 1px solid {STROKE}; background: {BG}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border: 1px solid {ACCENT}; }}
QMenu {{ background: {PANEL}; border: 1px solid {STROKE}; border-radius: 12px; padding: 6px; }}
QMenu::item {{ padding: 8px 14px; border-radius: 8px; color: {TEXT_2}; }}
QMenu::item:selected {{ background: {HOVER}; color: {TEXT}; }}
/* custom add-step menu rows */
QPushButton#menuRow {{ background: transparent; border: none; border-radius: 8px;
    padding: 7px 10px; text-align: left; color: {TEXT_2}; font-weight: 500; }}
QPushButton#menuRow:hover {{ background: {HOVER}; color: {TEXT}; }}
QLabel#menuIcon {{ background: transparent; font-size: 15px; min-width: 20px;
    qproperty-alignment: AlignCenter; }}
QLabel#menuKbd {{ background: {PANEL_2}; color: {MUTED}; border: 1px solid {STROKE};
    border-radius: 6px; padding: 1px 6px; font-size: 10px; font-weight: 600; }}
QToolTip {{ background: {PANEL}; color: {TEXT}; border: 1px solid {STROKE};
    border-radius: 8px; padding: 6px 9px; }}
"""
