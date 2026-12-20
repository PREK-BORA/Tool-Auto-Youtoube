"""Validated multi-scene storyboard engine for BBK Studio."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.core.security import SecurityViolationError, sanitize_html_text
from src.video.timeline import SceneWindow, TimelinePlan

ALLOWED_SCENE_TYPES = frozenset({"intro", "digital_brain", "examples", "conclusion"})


@dataclass(frozen=True)
class ValidatedSceneSpec:
    scene_id: int
    scene_key: str
    scene_type: str
    badge_label_kh: str
    headline_kh: str
    subtitle_line_kh: str
    pill_en: str
    start_sec: float
    end_sec: float
    transition_kind: str
    transition_duration_sec: float
    items: tuple[dict[str, str], ...] = ()


def validate_scene_spec(spec: ValidatedSceneSpec) -> ValidatedSceneSpec:
    """Validate scene specification strictly (fail closed on bad types, timing, or markup)."""
    if spec.scene_id < 1:
        raise SecurityViolationError(f"scene_id must be >= 1 (got {spec.scene_id})")
    if spec.scene_type not in ALLOWED_SCENE_TYPES:
        raise SecurityViolationError(
            f"Unsupported scene_type {spec.scene_type!r}; allowed={sorted(ALLOWED_SCENE_TYPES)}"
        )
    if spec.start_sec < 0.0 or spec.end_sec <= spec.start_sec:
        raise SecurityViolationError(
            f"Invalid scene timing [{spec.start_sec}, {spec.end_sec}] for scene {spec.scene_id}"
        )
    if not spec.headline_kh.strip():
        raise SecurityViolationError(f"Scene {spec.scene_id} headline_kh must not be empty")
    return spec


def _spec_for_window(win: SceneWindow, total_scenes: int) -> ValidatedSceneSpec:
    kh_digits = str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩")
    badge = f"ឈុត {str(win.scene_id).translate(kh_digits)}/{str(total_scenes).translate(kh_digits)}"

    if win.scene_type == "intro":
        spec = ValidatedSceneSpec(
            scene_id=win.scene_id,
            scene_key=win.scene_key,
            scene_type="intro",
            badge_label_kh=badge,
            headline_kh="តើ AI គឺជាអ្វី?",
            subtitle_line_kh="បញ្ញាសិប្បនិម្មិត • ចំណេះដឹងបច្ចេកវិទ្យាសម្រាប់សិស្ស-និស្សិត",
            pill_en="BBK STUDIO • ARTIFICIAL INTELLIGENCE",
            start_sec=win.start_sec,
            end_sec=win.end_sec,
            transition_kind=win.transition.kind,
            transition_duration_sec=win.transition.duration_sec,
        )
    elif win.scene_type == "digital_brain":
        spec = ValidatedSceneSpec(
            scene_id=win.scene_id,
            scene_key=win.scene_key,
            scene_type="digital_brain",
            badge_label_kh=badge,
            headline_kh="បញ្ញាសិប្បនិម្មិត (AI)",
            subtitle_line_kh="កុំព្យូទ័រដែលអាចរៀនសូត្រ វិភាគទិន្នន័យ និងដោះស្រាយបញ្ហា",
            pill_en="ARTIFICIAL INTELLIGENCE",
            start_sec=win.start_sec,
            end_sec=win.end_sec,
            transition_kind=win.transition.kind,
            transition_duration_sec=win.transition.duration_sec,
            items=(
                {"label_kh": "រៀនសូត្រ", "label_en": "Learn"},
                {"label_kh": "វិភាគទិន្នន័យ", "label_en": "Analyze"},
                {"label_kh": "ដោះស្រាយបញ្ហា", "label_en": "Solve"},
            ),
        )
    elif win.scene_type == "examples":
        spec = ValidatedSceneSpec(
            scene_id=win.scene_id,
            scene_key=win.scene_key,
            scene_type="examples",
            badge_label_kh=badge,
            headline_kh="AI ក្នុងជីវិតប្រចាំថ្ងៃ",
            subtitle_line_kh="ឧទាហរណ៍ការប្រើប្រាស់បច្ចេកវិទ្យា AI ជួយការងារ និងការសិក្សា",
            pill_en="REAL-LIFE EXAMPLES",
            start_sec=win.start_sec,
            end_sec=win.end_sec,
            transition_kind=win.transition.kind,
            transition_duration_sec=win.transition.duration_sec,
            items=(
                {"key": "writing", "title_kh": "សរសេរអត្ថបទ", "sub_kh": "ជួយរៀបចំ និងកែសម្រួលអត្ថបទ"},
                {"key": "smartphone", "title_kh": "ស្មាតហ្វូន និងបកប្រែ", "sub_kh": "បកប្រែភាសា EN ⇄ KH រហ័ស"},
                {"key": "education", "title_kh": "ការសិក្សា និងស្រាវជ្រាវ", "sub_kh": "ជួយសិស្សរៀនជំនាញថ្មីៗ"},
                {"key": "healthcare", "title_kh": "សុខាភិបាល និងបច្ចេកវិទ្យា", "sub_kh": "បច្ចេកវិទ្យាឆ្លាតវៃជួយមនុស្ស"},
            ),
        )
    elif win.scene_type == "conclusion":
        spec = ValidatedSceneSpec(
            scene_id=win.scene_id,
            scene_key=win.scene_key,
            scene_type="conclusion",
            badge_label_kh=badge,
            headline_kh="ជំនួយការដ៏ឆ្លាតវៃសម្រាប់ការសិក្សា",
            subtitle_line_kh="AI ជួយបង្កើនសមត្ថភាពមនុស្ស មិនមែនមកជំនួសមនុស្សឡើយ",
            pill_en="CONCLUSION • BBK STUDIO",
            start_sec=win.start_sec,
            end_sec=win.end_sec,
            transition_kind=win.transition.kind,
            transition_duration_sec=win.transition.duration_sec,
        )
    else:
        raise SecurityViolationError(f"Unsupported scene_type: {win.scene_type!r}")

    return validate_scene_spec(spec)


def build_storyboard_from_timeline(plan: TimelinePlan) -> tuple[ValidatedSceneSpec, ...]:
    """Build and validate the complete 4-scene storyboard from a TimelinePlan."""
    total = len(plan.scenes)
    specs = tuple(_spec_for_window(win, total) for win in plan.scenes)
    return specs


def serialize_storyboard_for_js(specs: tuple[ValidatedSceneSpec, ...]) -> list[dict[str, Any]]:
    """Serialize validated scenes cleanly for deterministic JS stage rendering."""
    out: list[dict[str, Any]] = []
    for sp in specs:
        out.append(
            {
                "id": sp.scene_id,
                "key": sp.scene_key,
                "type": sp.scene_type,
                "badge": sp.badge_label_kh,
                "headline": sanitize_html_text(sp.headline_kh),
                "start": sp.start_sec,
                "end": sp.end_sec,
                "transition": sp.transition_kind,
                "transitionDuration": sp.transition_duration_sec,
            }
        )
    return out
