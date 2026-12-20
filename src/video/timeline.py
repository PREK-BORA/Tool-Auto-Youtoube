"""Validated video timeline builder synchronized with real audio timing manifests."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.core.security import (
    SecurityViolationError,
    safe_resolve_under,
    validate_numeric_bound,
)
from src.video.transitions import TransitionSpec


@dataclass(frozen=True)
class SubtitleCue:
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class SceneWindow:
    scene_id: int
    scene_key: str
    scene_type: str
    title_kh: str
    title_en: str
    narration_kh: str
    start_sec: float
    end_sec: float
    transition: TransitionSpec


@dataclass(frozen=True)
class TimelinePlan:
    project_id: str
    width: int
    height: int
    fps: int
    total_duration_sec: float
    total_frames: int
    audio_path: Path
    scenes: tuple[SceneWindow, ...]
    subtitles: tuple[SubtitleCue, ...]


_SCENE_TYPE_BY_KEY = {
    "intro": "intro",
    "explanation": "digital_brain",
    "digital_brain": "digital_brain",
    "examples": "examples",
    "conclusion": "conclusion",
}

_TRANSITION_BY_INDEX = (
    TransitionSpec("none", 0.0),
    TransitionSpec("slide_left", 0.55),
    TransitionSpec("zoom_crossfade", 0.55),
    TransitionSpec("smooth_fade", 0.55),
)


def validate_timeline_plan(plan: TimelinePlan) -> TimelinePlan:
    """Validate resolution, FPS, monotonic non-overlapping scenes, and subtitle bounds."""
    if plan.width != 1920 or plan.height != 1080:
        raise SecurityViolationError(f"Expected 1920x1080 resolution, got {plan.width}x{plan.height}")
    validate_numeric_bound(plan.fps, min_val=24, max_val=60, name="fps")
    validate_numeric_bound(plan.total_duration_sec, min_val=1.0, max_val=3600.0, name="total_duration_sec")
    if plan.total_frames < 1:
        raise SecurityViolationError("total_frames must be positive")
    if not plan.scenes:
        raise SecurityViolationError("Timeline must contain at least one scene")

    prev_end = 0.0
    for idx, sc in enumerate(plan.scenes):
        if sc.start_sec < 0.0 or sc.end_sec <= sc.start_sec:
            raise SecurityViolationError(
                f"Invalid scene window for scene {sc.scene_id}: [{sc.start_sec}, {sc.end_sec}]"
            )
        if idx > 0 and sc.start_sec < prev_end - 1e-6:
            raise SecurityViolationError(
                f"Overlapping scenes detected at scene {sc.scene_id}: start {sc.start_sec} < prev_end {prev_end}"
            )
        if sc.end_sec > plan.total_duration_sec + 1e-3:
            raise SecurityViolationError(
                f"Scene {sc.scene_id} end ({sc.end_sec}s) exceeds total_duration_sec ({plan.total_duration_sec}s)"
            )
        prev_end = sc.end_sec

    for idx, cue in enumerate(plan.subtitles):
        if cue.start < 0.0 or cue.end <= cue.start:
            raise SecurityViolationError(f"Invalid subtitle cue #{idx + 1}: [{cue.start}, {cue.end}]")
        if cue.end > plan.total_duration_sec + 0.05:
            raise SecurityViolationError(
                f"Subtitle cue #{idx + 1} end ({cue.end}s) exceeds total duration ({plan.total_duration_sec}s)"
            )
        if not cue.text.strip():
            raise SecurityViolationError(f"Subtitle cue #{idx + 1} text must not be empty")

    return plan


def load_timeline_from_manifest(
    manifest_path: Path,
    *,
    allowed_data_root: Path,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
    outro_hold_sec: float = 2.0,
) -> TimelinePlan:
    """Load and validate a full TimelinePlan from a project's timing_manifest.json."""
    safe_manifest = safe_resolve_under(
        allowed_data_root, manifest_path, allowed_extensions={".json"}
    )
    if not safe_manifest.exists():
        raise FileNotFoundError(f"Timing manifest not found: {safe_manifest}")

    validate_numeric_bound(outro_hold_sec, min_val=0.0, max_val=10.0, name="outro_hold_sec")
    raw: dict[str, Any] = json.loads(safe_manifest.read_text(encoding="utf-8"))

    audio_path = safe_resolve_under(
        allowed_data_root,
        raw["combined_audio_path"],
        allowed_extensions={".mp3", ".wav"},
    )
    if not audio_path.exists():
        raise FileNotFoundError(f"Combined audio missing: {audio_path}")

    audio_dur = float(raw["combined_duration_seconds"])
    total_duration = round(audio_dur + outro_hold_sec, 3)
    total_frames = int(math.ceil(total_duration * fps))

    raw_scenes = raw.get("scenes", [])
    if not raw_scenes:
        raise SecurityViolationError("Manifest contains no scenes")

    scenes: list[SceneWindow] = []
    for idx, sc in enumerate(raw_scenes):
        start_s = float(sc["timeline_start"])
        if idx < len(raw_scenes) - 1:
            end_s = float(raw_scenes[idx + 1]["timeline_start"])
        else:
            end_s = total_duration

        key = str(sc["key"]).strip().lower()
        scene_type = _SCENE_TYPE_BY_KEY.get(key, "explainer")
        transition = _TRANSITION_BY_INDEX[min(idx, len(_TRANSITION_BY_INDEX) - 1)]

        scenes.append(
            SceneWindow(
                scene_id=int(sc["id"]),
                scene_key=key,
                scene_type=scene_type,
                title_kh=str(sc["title_kh"]),
                title_en=str(sc.get("title_en", "")),
                narration_kh=str(sc["narration"]),
                start_sec=round(start_s, 3),
                end_sec=round(end_s, 3),
                transition=transition,
            )
        )

    subtitles: list[SubtitleCue] = []
    for raw_cue in raw.get("subtitles", []):
        subtitles.append(
            SubtitleCue(
                start=round(float(raw_cue["start"]), 3),
                end=round(float(raw_cue["end"]), 3),
                text=str(raw_cue["text"]).strip(),
            )
        )

    plan = TimelinePlan(
        project_id=str(raw["project_id"]),
        width=width,
        height=height,
        fps=fps,
        total_duration_sec=total_duration,
        total_frames=total_frames,
        audio_path=audio_path,
        scenes=tuple(scenes),
        subtitles=tuple(subtitles),
    )
    return validate_timeline_plan(plan)
