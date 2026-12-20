"""Deterministic, validated transition timing helpers for BBK Studio scenes."""

from __future__ import annotations

from dataclasses import dataclass

from src.core.security import SecurityViolationError, validate_numeric_bound

ALLOWED_TRANSITIONS = frozenset({"none", "smooth_fade", "slide_left", "zoom_crossfade"})


@dataclass(frozen=True)
class TransitionSpec:
    kind: str = "smooth_fade"
    duration_sec: float = 0.55

    def __post_init__(self) -> None:
        if self.kind not in ALLOWED_TRANSITIONS:
            raise SecurityViolationError(
                f"Unsupported transition {self.kind!r}; allowed={sorted(ALLOWED_TRANSITIONS)}"
            )
        if self.kind == "none":
            validate_numeric_bound(self.duration_sec, min_val=0.0, max_val=0.0, name="transition_duration")
        else:
            validate_numeric_bound(self.duration_sec, min_val=0.15, max_val=1.5, name="transition_duration")


def ease_in_out_cubic(x: float) -> float:
    """Smooth cubic S-curve clamped to [0.0, 1.0]."""
    x = max(0.0, min(1.0, float(x)))
    if x < 0.5:
        return 4.0 * x * x * x
    return 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0


def compute_scene_visibility(
    t: float,
    start: float,
    end: float,
    *,
    fade_in_sec: float = 0.45,
    fade_out_sec: float = 0.45,
    is_first: bool = False,
    is_last: bool = False,
) -> float:
    """Compute deterministic opacity [0.0, 1.0] for a scene at time t."""
    if t < start or t > end:
        return 0.0
    if not is_first and fade_in_sec > 0.0 and (t - start) < fade_in_sec:
        return ease_in_out_cubic((t - start) / fade_in_sec)
    if not is_last and fade_out_sec > 0.0 and (end - t) < fade_out_sec:
        return ease_in_out_cubic((end - t) / fade_out_sec)
    return 1.0
