"""Secure audio validation and FFmpeg filter graph builder for BBK Studio."""

from __future__ import annotations

import re
from pathlib import Path

from src.core.security import (
    SecurityViolationError,
    assert_not_voice_private_path,
    run_ffmpeg_safe,
    validate_asset_license,
    validate_ffmpeg_path_arg,
    validate_numeric_bound,
)


def prepare_validated_audio_track(
    narration_path: Path,
    *,
    allowed_data_root: Path,
    target_duration_sec: float,
    music_path: Path | None = None,
    music_license: str | None = None,
    music_volume_db: float = -24.0,
) -> dict[str, object]:
    """Validate audio inputs and return safe FFmpeg audio arguments (no shell execution)."""
    safe_narration = validate_ffmpeg_path_arg(
        narration_path,
        allowed_base_dir=allowed_data_root,
        allowed_extensions={".mp3", ".wav"},
    )
    assert_not_voice_private_path(safe_narration, data_root=allowed_data_root)
    if not safe_narration.exists():
        raise FileNotFoundError(f"Narration audio not found: {safe_narration}")

    dur = validate_numeric_bound(
        target_duration_sec, min_val=1.0, max_val=3600.0, name="target_duration_sec"
    )

    # Pad narration cleanly with trailing silence to match exact video outro duration
    if music_path is None:
        return {
            "narration_path": safe_narration,
            "music_path": None,
            "ffmpeg_input_args": ["-i", str(safe_narration)],
            "ffmpeg_filter_args": [
                "-af",
                f"aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={dur:.3f}",
            ],
            "map_audio": "1:a:0",
        }

    if not music_license:
        raise SecurityViolationError("Background music requires an explicit verified license")
    validate_asset_license(music_license)
    safe_music = validate_ffmpeg_path_arg(
        music_path,
        allowed_base_dir=allowed_data_root,
        allowed_extensions={".mp3", ".wav"},
    )
    assert_not_voice_private_path(safe_music, data_root=allowed_data_root)
    if not safe_music.exists():
        raise FileNotFoundError(f"Licensed background music not found: {safe_music}")

    vol_db = validate_numeric_bound(
        music_volume_db, min_val=-40.0, max_val=-10.0, name="music_volume_db"
    )
    filter_complex = (
        f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={dur:.3f}[narr];"
        f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol_db:.1f}dB,atrim=0:{dur:.3f}[bgm];"
        "[narr][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]"
    )
    return {
        "narration_path": safe_narration,
        "music_path": safe_music,
        "ffmpeg_input_args": ["-i", str(safe_narration), "-stream_loop", "-1", "-i", str(safe_music)],
        "ffmpeg_filter_args": ["-filter_complex", filter_complex],
        "map_audio": "[aout]",
    }


def measure_audio_duration_safe(audio_path: Path, *, allowed_base_dir: Path) -> float:
    """Measure exact audio duration in seconds via run_ffmpeg_safe."""
    safe_audio = validate_ffmpeg_path_arg(
        audio_path,
        allowed_base_dir=allowed_base_dir,
        allowed_extensions={".mp3", ".wav", ".mp4"},
    )
    proc = run_ffmpeg_safe(
        ["-hide_banner", "-i", str(safe_audio), "-f", "null", "-"],
        timeout_sec=60.0,
    )
    stderr = proc.stderr
    time_matches = re.findall(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if time_matches:
        h, m, s = time_matches[-1]
        return int(h) * 3600 + int(m) * 60 + float(s)
    dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if dur_match:
        h, m, s = dur_match.groups()
        return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"Could not measure audio duration for {safe_audio}")
