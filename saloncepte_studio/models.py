"""Data models for scenes, steps and app settings.

A *Scene* is an ordered list of *Steps*. Each step is one atomic action the
player performs (move the cursor, click, type, wait, ...). Everything is stored
as JSON so scenes are portable and easy to version.
"""
from __future__ import annotations

import uuid
from enum import Enum
from typing import List, Literal, Optional, Union

from pydantic import BaseModel, Field


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


class Easing(str, Enum):
    """Tween curves for cursor motion — see engine/easing.py."""
    linear = "linear"
    ease_in_out = "ease_in_out"      # smooth accelerate + decelerate (default, filmic)
    ease_out = "ease_out"            # quick start, gentle stop
    ease_in = "ease_in"              # gentle start, quick stop


class StepType(str, Enum):
    move = "move"        # glide the cursor to (x, y)
    click = "click"      # click at (x, y) — optionally moving there first
    text = "text"        # type a string, character by character
    key = "key"          # press a key / hotkey combo (e.g. "enter", "cmd+t")
    scroll = "scroll"    # scroll wheel by (dx, dy)
    wait = "wait"        # pause for N seconds


# ---- Individual step payloads -------------------------------------------------

class BaseStep(BaseModel):
    id: str = Field(default_factory=_new_id)
    type: StepType
    label: str = ""          # optional human note shown in the editor


class MoveStep(BaseStep):
    type: Literal[StepType.move] = StepType.move
    x: int = 0
    y: int = 0
    auto_speed: bool = True  # duration computed from distance / motion_speed
    duration: float = 0.8    # used only when auto_speed is False (manual)
    easing: Easing = Easing.ease_in_out


class ClickStep(BaseStep):
    type: Literal[StepType.click] = StepType.click
    x: Optional[int] = None  # if set, glide here first; else click where we are
    y: Optional[int] = None
    button: Literal["left", "right", "middle"] = "left"
    count: int = 1           # 1 = single, 2 = double click
    auto_speed: bool = True  # glide duration from distance / motion_speed
    duration: float = 0.6    # used only when auto_speed is False (manual)
    easing: Easing = Easing.ease_in_out


class TextStep(BaseStep):
    type: Literal[StepType.text] = StepType.text
    text: str = ""
    cps: float = 18.0        # characters per second (typing speed)


class KeyStep(BaseStep):
    type: Literal[StepType.key] = StepType.key
    keys: str = "enter"      # e.g. "enter", "tab", "cmd+t", "cmd+shift+r"


class ScrollStep(BaseStep):
    type: Literal[StepType.scroll] = StepType.scroll
    dx: int = 0
    dy: int = -3             # negative = scroll down (natural wheel)
    steps: int = 10          # split into N small increments for smoothness


class WaitStep(BaseStep):
    type: Literal[StepType.wait] = StepType.wait
    seconds: float = 1.0


Step = Union[MoveStep, ClickStep, TextStep, KeyStep, ScrollStep, WaitStep]

_STEP_CLASSES = {
    StepType.move: MoveStep,
    StepType.click: ClickStep,
    StepType.text: TextStep,
    StepType.key: KeyStep,
    StepType.scroll: ScrollStep,
    StepType.wait: WaitStep,
}


def make_step(step_type: StepType, **kwargs) -> Step:
    """Factory used by the UI when adding a new step."""
    return _STEP_CLASSES[step_type](**kwargs)


def parse_step(data: dict) -> Step:
    """Rebuild the right step subclass from a plain dict (JSON load)."""
    return _STEP_CLASSES[StepType(data["type"])](**data)


# ---- Scene --------------------------------------------------------------------

class Scene(BaseModel):
    id: str = Field(default_factory=_new_id)
    name: str = "Yeni Sahne"
    url: str = "https://www.google.com"   # opened in Chrome before playback
    startup_delay: float = 2.0            # wait after Chrome opens before acting
    steps: List[Step] = Field(default_factory=list)

    def to_json(self) -> dict:
        d = self.model_dump(mode="json")
        return d

    @classmethod
    def from_json(cls, data: dict) -> "Scene":
        steps = [parse_step(s) for s in data.get("steps", [])]
        return cls(
            id=data.get("id", _new_id()),
            name=data.get("name", "Yeni Sahne"),
            url=data.get("url", "https://www.google.com"),
            startup_delay=data.get("startup_delay", 2.0),
            steps=steps,
        )


class Settings(BaseModel):
    output_dir: str = ""      # where recordings are saved
    fps: int = 30
    capture_cursor: bool = True
    countdown: int = 3            # seconds before playback starts
    launch_chrome: bool = False  # off: you open Chrome fullscreen yourself
    screen_device: str = "Capture screen 0"  # avfoundation screen to record (macOS)
    # --- audio (both OFF by default: no mic / system sound is ever captured
    #     automatically). Each holds the avfoundation audio device label to use;
    #     empty string means that source is disabled. ---
    mic_device: str = ""          # microphone input device (empty = off)
    system_audio_device: str = ""  # system/screen sound device, e.g. "BlackHole" (empty = off)
    motion_speed: float = 900.0   # px/sec — travel speed added on top of the base glide
    motion_min: float = 0.15      # clamp: shortest auto glide (s)
    motion_max: float = 6.0       # clamp: longest auto glide (s)
