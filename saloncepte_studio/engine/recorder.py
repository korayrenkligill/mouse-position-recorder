"""Screen recording via ffmpeg — cross-platform backend selection.

macOS   -> avfoundation
Windows -> gdigrab
Linux   -> x11grab

We spawn ffmpeg as a subprocess and stop it by sending 'q' to its stdin so the
output file is finalized cleanly (a hard kill can corrupt the MP4 moov atom).
"""
from __future__ import annotations

import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional


class RecorderError(RuntimeError):
    pass


def ffmpeg_bin() -> Optional[str]:
    """Resolve ffmpeg. A double-clicked .app has a minimal PATH that usually
    lacks Homebrew, so also probe the common absolute locations."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    for cand in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"):
        if Path(cand).exists():
            return cand
    return None


def ffmpeg_available() -> bool:
    return ffmpeg_bin() is not None


def _list_avfoundation() -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Return (video_devices, audio_devices) from avfoundation on macOS.

    Parses ``ffmpeg -f avfoundation -list_devices true -i ""`` output, which is
    split into a "video devices" section and an "audio devices" section, each
    with lines like ``[AVFoundation ...] [3] Capture screen 0``.
    """
    if platform.system() != "Darwin" or not ffmpeg_available():
        return [], []
    try:
        proc = subprocess.run(
            [ffmpeg_bin() or "ffmpeg", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
            capture_output=True, text=True, timeout=15,
        )
    except Exception:
        return [], []
    video: list[tuple[int, str]] = []
    audio: list[tuple[int, str]] = []
    bucket: list[tuple[int, str]] | None = None
    for line in (proc.stderr or "").splitlines():
        low = line.lower()
        if "video devices" in low:
            bucket = video
            continue
        if "audio devices" in low:
            bucket = audio
            continue
        if bucket is None or "] [" not in line:
            continue
        try:
            idx = int(line.split("] [")[1].split("]")[0])
            label = line.split("] ", 2)[-1].strip()
            bucket.append((idx, label))
        except (IndexError, ValueError):
            continue
    return video, audio


def list_screens() -> list[tuple[int, str]]:
    """Enumerate avfoundation *screen*-capture devices on macOS (index, label)."""
    video, _audio = _list_avfoundation()
    return [(i, label) for i, label in video if "capture screen" in label.lower()]


def list_audio_devices() -> list[tuple[int, str]]:
    """Enumerate avfoundation audio input devices on macOS (index, label)."""
    _video, audio = _list_avfoundation()
    return audio


class ScreenRecorder:
    def __init__(self, output_dir: str, fps: int = 30, capture_cursor: bool = True,
                 screen_device: str = "Capture screen 0",
                 mic_device: str = "", system_audio_device: str = ""):
        self.output_dir = Path(output_dir)
        self.fps = fps
        self.capture_cursor = capture_cursor
        # avfoundation video device: a name ("Capture screen 0") or numeric index
        self.screen_device = screen_device or "Capture screen 0"
        # audio sources (avfoundation device labels/indices); "" => that source off
        self.mic_device = (mic_device or "").strip()
        self.system_audio_device = (system_audio_device or "").strip()
        self._proc: Optional[subprocess.Popen] = None
        self.output_path: Optional[Path] = None

    def _audio_sources(self) -> list[str]:
        """Enabled audio device labels, in order (mic first, then system)."""
        return [d for d in (self.mic_device, self.system_audio_device) if d]

    def _build_cmd(self, out: Path) -> list[str]:
        system = platform.system()
        common_tail = [
            "-pix_fmt", "yuv420p",
            "-preset", "ultrafast",
            "-crf", "18",
            "-y", str(out),
        ]
        if system == "Darwin":
            cursor = "1" if self.capture_cursor else "0"
            audio = self._audio_sources()
            ff = ffmpeg_bin() or "ffmpeg"
            if not audio:
                # video only (default) — no mic, no system sound captured
                return [
                    ff, "-f", "avfoundation",
                    "-capture_cursor", cursor,
                    "-framerate", str(self.fps),
                    "-i", f"{self.screen_device}:none",
                    *common_tail,
                ]
            if len(audio) == 1:
                # screen + one audio device in a single avfoundation input
                return [
                    ff, "-f", "avfoundation",
                    "-capture_cursor", cursor,
                    "-framerate", str(self.fps),
                    "-i", f"{self.screen_device}:{audio[0]}",
                    "-c:a", "aac", "-b:a", "192k",
                    *common_tail,
                ]
            # two audio devices (mic + system): screen+mic as input 0, system as
            # input 1, then amix the two audio streams into one track.
            return [
                ff,
                "-f", "avfoundation", "-capture_cursor", cursor,
                "-framerate", str(self.fps), "-i", f"{self.screen_device}:{audio[0]}",
                "-f", "avfoundation", "-i", f":{audio[1]}",
                "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=longest[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:a", "aac", "-b:a", "192k",
                *common_tail,
            ]
        if system == "Windows":
            cursor = "1" if self.capture_cursor else "0"
            return [
                ffmpeg_bin() or "ffmpeg", "-f", "gdigrab",
                "-draw_mouse", cursor,
                "-framerate", str(self.fps),
                "-i", "desktop",
                *common_tail,
            ]
        # Linux / X11
        display = ":0.0"
        cursor = "1" if self.capture_cursor else "0"
        return [
            ffmpeg_bin() or "ffmpeg", "-f", "x11grab",
            "-draw_mouse", cursor,
            "-framerate", str(self.fps),
            "-i", display,
            *common_tail,
        ]

    def start(self, name_hint: str = "kayit") -> Path:
        if not ffmpeg_available():
            raise RecorderError("ffmpeg bulunamadı. `brew install ffmpeg` ile kurun.")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        safe = "".join(c for c in name_hint if c.isalnum() or c in "-_ ").strip() or "kayit"
        out = self.output_dir / f"{safe}-{stamp}.mp4"
        cmd = self._build_cmd(out)
        self._proc = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        self.output_path = out
        # give ffmpeg a moment to open the device / fail fast on permission issues
        time.sleep(1.2)
        if self._proc.poll() is not None:
            err = b""
            if self._proc.stderr:
                err = self._proc.stderr.read() or b""
            raise RecorderError(
                "ffmpeg kayıt başlatılamadı (ekran kaydı izni gerekebilir).\n"
                + err.decode(errors="ignore")[-800:]
            )
        return out

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def stop(self) -> Optional[Path]:
        if self._proc is None:
            return None
        try:
            if self._proc.poll() is None and self._proc.stdin:
                self._proc.stdin.write(b"q")
                self._proc.stdin.flush()
            self._proc.wait(timeout=8)
        except Exception:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=4)
            except Exception:
                self._proc.kill()
        finally:
            self._proc = None
        return self.output_path
