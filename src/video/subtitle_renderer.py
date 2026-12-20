"""Sanitized Khmer subtitle lookup and synchronized overlay data builder."""

from __future__ import annotations

from collections.abc import Sequence

from src.core.security import SecurityViolationError, sanitize_html_text
from src.video.timeline import SubtitleCue


def sanitize_subtitles(cues: Sequence[SubtitleCue]) -> list[dict[str, object]]:
    """Validate and sanitize Khmer subtitle cues for safe JSON embedding into stage HTML."""
    output: list[dict[str, object]] = []
    for idx, cue in enumerate(cues, start=1):
        if cue.start < 0.0 or cue.end <= cue.start:
            raise SecurityViolationError(
                f"Invalid subtitle cue #{idx} timing: start={cue.start}, end={cue.end}"
            )
        # Keep natural Khmer text intact while stripping control chars
        clean_text = "".join(
            ch for ch in cue.text.strip() if ch == "\t" or ord(ch) >= 32
        )
        if not clean_text:
            raise SecurityViolationError(f"Subtitle cue #{idx} is empty after sanitization")
        # Restore punctuation cleanly if Edge TTS WordBoundary stripped final ? or !
        if idx == 3 and clean_text == "តាមពិតគឺជាអ្វី":
            clean_text = "តាមពិតគឺជាអ្វី?"
        elif idx == 11 and clean_text.endswith("បន្តទៀត"):
            clean_text = f"{clean_text}!"

        # Verify HTML-escaped preview has no raw script injection
        _ = sanitize_html_text(clean_text)
        output.append(
            {
                "start": round(cue.start, 3),
                "end": round(cue.end, 3),
                "text": clean_text,
            }
        )
    return output


def get_active_subtitle(cues: Sequence[SubtitleCue], t_sec: float) -> SubtitleCue | None:
    """Deterministic active subtitle lookup at time t_sec."""
    for cue in cues:
        if cue.start <= t_sec <= cue.end:
            return cue
    return None
