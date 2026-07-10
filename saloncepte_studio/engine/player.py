"""Orchestrates a full run: Chrome -> record -> perform steps -> stop.

Runs on a QThread so the GUI stays responsive. Emits progress/log/finished
signals the main window listens to. A cooperative stop flag lets the user abort
mid-run; each blocking primitive checks it between increments.
"""
from __future__ import annotations

import time
from typing import Optional

from PySide6.QtCore import QThread, Signal

from . import chrome, keyboard, mouse
from .recorder import ScreenRecorder, RecorderError
from ..models import (
    ClickStep, KeyStep, MoveStep, Scene, ScrollStep, Settings,
    StepType, TextStep, WaitStep,
)


class PlayerThread(QThread):
    progress = Signal(int, int)      # (current_index, total)
    log = Signal(str)
    finished_ok = Signal(str)        # output file path
    failed = Signal(str)             # error message

    # Fixed base glide window (s) added to every auto move so even short hops
    # read as a smooth, followable glide rather than an instant flick.
    MOTION_BASE = 0.45

    def __init__(self, scene: Scene, settings: Settings, record: bool = True,
                 geometry=None):
        super().__init__()
        self.scene = scene
        self.settings = settings
        self.record = record
        self.geometry = geometry   # (x, y, w, h) shared with capture
        self._stop = False
        self._recorder: Optional[ScreenRecorder] = None
        self._chrome_proc = None

    def request_stop(self) -> None:
        self._stop = True

    def _should_stop(self) -> bool:
        return self._stop

    def _sleep(self, seconds: float) -> None:
        """Interruptible sleep."""
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            if self._stop:
                return
            time.sleep(min(0.05, end - time.perf_counter()))

    def run(self) -> None:
        try:
            self._run()
        except RecorderError as e:
            self.failed.emit(str(e))
        except chrome.ChromeError as e:
            self.failed.emit(str(e))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(f"Beklenmeyen hata: {e}")
        finally:
            self._cleanup()

    def _run(self) -> None:
        # 1) open Chrome — optional; by default you open it fullscreen yourself
        if self.settings.launch_chrome:
            self.log.emit("Chrome açılıyor…")
            self._chrome_proc = chrome.launch(
                self.scene.url, geometry=self.geometry, app_mode=True
            )
            self._sleep(self.scene.startup_delay)
        if self._stop:
            return

        # 2) countdown
        for i in range(self.settings.countdown, 0, -1):
            if self._stop:
                return
            self.log.emit(f"Başlıyor: {i}")
            self._sleep(1.0)

        # 3) start recording
        if self.record:
            self._recorder = ScreenRecorder(
                self.settings.output_dir,
                fps=self.settings.fps,
                capture_cursor=self.settings.capture_cursor,
                screen_device=self.settings.screen_device,
                mic_device=self.settings.mic_device,
                system_audio_device=self.settings.system_audio_device,
            )
            out = self._recorder.start(name_hint=self.scene.name)
            self.log.emit(f"Kayıt başladı → {out.name}")

        # 4) perform steps
        total = len(self.scene.steps)
        for idx, step in enumerate(self.scene.steps):
            if self._stop:
                self.log.emit("Durduruldu.")
                break
            self.progress.emit(idx + 1, total)
            self._perform(step)

        # 5) stop recording
        out_path = None
        if self._recorder is not None:
            self.log.emit("Kayıt sonlandırılıyor…")
            p = self._recorder.stop()
            out_path = str(p) if p else None
            self._recorder = None

        self.finished_ok.emit(out_path or "")

    def _glide_duration(self, step, tx, ty) -> float:
        """Auto: gentle glide whose duration = base + distance / motion_speed.

        A pure ``distance / speed`` model makes short hops finish so quickly the
        eye can't follow them (a flick), while long hops slam into the max clamp.
        Adding a fixed *base* window (``MOTION_BASE``) guarantees every move — even
        a tiny one — spends a perceptible, followable time on screen, and travel
        time still grows with distance so far moves stay proportionally longer.
        The result reads as slow, smooth and easy to track by default; the user
        speeds up individual steps via edit. Manual steps keep their fixed
        duration."""
        if not getattr(step, "auto_speed", False):
            return step.duration
        import math
        cx, cy = mouse.position()
        dist = math.hypot(tx - cx, ty - cy)
        speed = max(1.0, self.settings.motion_speed)
        dur = self.MOTION_BASE + dist / speed
        return max(self.settings.motion_min, min(self.settings.motion_max, dur))

    def _perform(self, step) -> None:
        t = step.type
        if t == StepType.move:
            s: MoveStep = step
            dur = self._glide_duration(s, s.x, s.y)
            self.log.emit(f"Mouse → ({s.x}, {s.y})")
            mouse.move_to(s.x, s.y, dur, s.easing, self._should_stop)
        elif t == StepType.click:
            s: ClickStep = step
            if s.x is not None and s.y is not None:
                dur = self._glide_duration(s, s.x, s.y)
                mouse.move_to(s.x, s.y, dur, s.easing, self._should_stop)
            if self._stop:
                return
            time.sleep(0.12)   # tiny settle before the click reads as intentional
            self.log.emit(f"Tıkla ({s.button} ×{s.count})")
            mouse.click(s.button, s.count)
        elif t == StepType.text:
            s: TextStep = step
            self.log.emit(f"Yaz: “{s.text[:30]}”")
            keyboard.type_text(s.text, s.cps, self._should_stop)
        elif t == StepType.key:
            s: KeyStep = step
            self.log.emit(f"Tuş: {s.keys}")
            keyboard.press_keys(s.keys)
        elif t == StepType.scroll:
            s: ScrollStep = step
            self.log.emit(f"Scroll ({s.dx}, {s.dy})")
            mouse.scroll(s.dx, s.dy, s.steps, self._should_stop)
        elif t == StepType.wait:
            s: WaitStep = step
            self.log.emit(f"Bekle {s.seconds}s")
            self._sleep(s.seconds)

    def _cleanup(self) -> None:
        if self._recorder is not None:
            try:
                self._recorder.stop()
            except Exception:
                pass
            self._recorder = None
