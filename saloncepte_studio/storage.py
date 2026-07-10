"""Persistence: scenes + settings in a per-user data dir, plus export/import.

Scenes live as one JSON file each under ``<data_dir>/scenes/``; settings in
``<data_dir>/settings.json``. Using the OS data dir (not the app folder) means
data survives when the app is rebuilt/moved and works inside a bundled .app.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import List

from .models import Scene, Settings
from .resources import data_dir, default_recordings_dir

ROOT = data_dir()
SCENES_DIR = ROOT / "scenes"
SETTINGS_FILE = ROOT / "settings.json"
DEFAULT_OUTPUT = default_recordings_dir()


def ensure_dirs() -> None:
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUTPUT.mkdir(parents=True, exist_ok=True)


# ---- Settings -----------------------------------------------------------------

def load_settings() -> Settings:
    ensure_dirs()
    if SETTINGS_FILE.exists():
        try:
            s = Settings(**json.loads(SETTINGS_FILE.read_text("utf-8")))
        except Exception:
            s = Settings()
    else:
        s = Settings()
    if not s.output_dir:
        s.output_dir = str(DEFAULT_OUTPUT)
    return s


def save_settings(settings: Settings) -> None:
    ensure_dirs()
    SETTINGS_FILE.write_text(
        json.dumps(settings.model_dump(mode="json"), indent=2, ensure_ascii=False), "utf-8")


# ---- Scenes -------------------------------------------------------------------

def _scene_path(scene: Scene) -> Path:
    return SCENES_DIR / f"{scene.id}.json"


def load_scenes() -> List[Scene]:
    ensure_dirs()
    scenes: List[Scene] = []
    for path in sorted(SCENES_DIR.glob("*.json")):
        try:
            scenes.append(Scene.from_json(json.loads(path.read_text("utf-8"))))
        except Exception:
            continue
    return scenes


def save_scene(scene: Scene) -> None:
    ensure_dirs()
    _scene_path(scene).write_text(
        json.dumps(scene.to_json(), indent=2, ensure_ascii=False), "utf-8")


def delete_scene(scene: Scene) -> None:
    p = _scene_path(scene)
    if p.exists():
        p.unlink()


# ---- Export / Import ----------------------------------------------------------

def export_scene(scene: Scene, path: str) -> None:
    """Write a single scene to a chosen .json file (portable, shareable)."""
    Path(path).write_text(
        json.dumps(scene.to_json(), indent=2, ensure_ascii=False), "utf-8")


def export_scenes(scenes: List[Scene], path: str) -> None:
    """Write a whole library to one .json file."""
    payload = {"saloncepte_studio": 1, "scenes": [s.to_json() for s in scenes]}
    Path(path).write_text(json.dumps(payload, indent=2, ensure_ascii=False), "utf-8")


def import_file(path: str) -> List[Scene]:
    """Load scene(s) from a .json file (single scene or a library bundle).

    Imported scenes always get a fresh id so they never overwrite existing ones,
    and are persisted into the library immediately."""
    data = json.loads(Path(path).read_text("utf-8"))
    raw_scenes = data["scenes"] if isinstance(data, dict) and "scenes" in data else [data]
    imported: List[Scene] = []
    for raw in raw_scenes:
        scene = Scene.from_json(raw)
        scene.id = uuid.uuid4().hex[:8]   # avoid clobbering an existing scene
        save_scene(scene)
        imported.append(scene)
    return imported
