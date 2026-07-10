"""Application bootstrap + last-resort crash guard.

The recorder, the ffmpeg subprocess and (especially) the global pynput input
listeners all run outside the Qt main loop, so an unexpected error there must
never take the whole app down. We install process-wide hooks that log the fault
and, when possible, show a non-blocking message — but keep the app alive.

This is a safety net, not a substitute for real fixes: known root causes are
fixed at the source (see engine/mac_input_fix.py for the pynput/macOS crash).
"""
from __future__ import annotations

import sys
import threading
import traceback
from datetime import datetime

from PySide6.QtCore import QtMsgType, qInstallMessageHandler
from PySide6.QtWidgets import QApplication

from .engine import mac_input_fix
from .resources import data_dir
from .storage import ensure_dirs
from .ui.branding import app_icon
from .ui.main_window import MainWindow
from .ui.theme import QSS


def _log_path():
    p = data_dir() / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p / "crash.log"


def _write_log(header: str, detail: str) -> None:
    try:
        with open(_log_path(), "a", encoding="utf-8") as fh:
            fh.write(f"\n===== {datetime.now().isoformat()} — {header} =====\n")
            fh.write(detail)
            fh.write("\n")
    except Exception:
        pass


def _report(header: str, detail: str) -> None:
    """Log the fault and surface it without killing the app."""
    _write_log(header, detail)
    sys.stderr.write(f"[{header}] {detail}\n")
    # Try a non-modal popup, but only if a Qt app + main thread are available.
    try:
        if (QApplication.instance() is not None
                and threading.current_thread() is threading.main_thread()):
            from PySide6.QtWidgets import QMessageBox
            box = QMessageBox()
            box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("Beklenmeyen hata (uygulama açık kalır)")
            box.setText("Bir işlem hata verdi ama uygulama çalışmaya devam ediyor.")
            box.setInformativeText(detail.strip().splitlines()[-1] if detail.strip() else header)
            box.setDetailedText(detail)
            box.setStandardButtons(QMessageBox.Ok)
            box.exec()
    except Exception:
        pass


def _install_excepthooks() -> None:
    def _hook(exc_type, exc, tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc, tb)
            return
        _report("Uncaught exception",
                "".join(traceback.format_exception(exc_type, exc, tb)))

    sys.excepthook = _hook

    def _thread_hook(args):
        if issubclass(args.exc_type, SystemExit):
            return
        _report(f"Uncaught thread exception ({args.thread.name})",
                "".join(traceback.format_exception(
                    args.exc_type, args.exc_value, args.exc_traceback)))

    threading.excepthook = _thread_hook

    def _qt_handler(mode, _context, message):
        if mode in (QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
            _write_log("Qt message", f"{mode}: {message}")
        # never re-raise; Qt fatal messages otherwise abort the process
    qInstallMessageHandler(_qt_handler)


def main() -> int:
    _install_excepthooks()
    mac_input_fix.apply()   # must run before any pynput listener starts
    ensure_dirs()
    app = QApplication(sys.argv)
    app.setApplicationName("SaloneCepte Studio")
    app.setApplicationDisplayName("SaloneCepte Studio")
    app.setWindowIcon(app_icon())
    app.setStyleSheet(QSS)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
