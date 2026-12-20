"""Generate Khmer narration audio segments, combined narration, and real-timed SRT subtitles."""

from __future__ import annotations

import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

import edge_tts
import imageio_ffmpeg

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
SCRIPT_JSON = SCRIPT_DIR / "script_kh.json"
FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()


def measure_audio_duration(audio_path: Path) -> float:
    """Measure exact audio duration in seconds using FFmpeg null decode."""
    proc = subprocess.run(
        [FFMPEG_EXE, "-hide_banner", "-i", str(audio_path), "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    stderr = proc.stderr

    # Prefer final decoded time=HH:MM:SS.xx from progress output (sample-accurate)
    time_matches = re.findall(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if time_matches:
        h, m, s = time_matches[-1]
        return int(h) * 3600 + int(m) * 60 + float(s)

    # Fallback to header Duration: HH:MM:SS.xx
    dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if dur_match:
        h, m, s = dur_match.groups()
        return int(h) * 3600 + int(m) * 60 + float(s)

    raise RuntimeError(f"Could not measure duration for {audio_path}:\n{stderr}")


async def synthesize_scene(
    text: str,
    voice: str,
    rate: str,
    output_path: Path,
    max_retries: int = 3,
) -> tuple[list[dict], str]:
    """Synthesize a single scene with Edge TTS, retrying transient WebSocket drops."""
    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        try:
            for boundary_mode in ("WordBoundary", "SentenceBoundary"):
                communicate = edge_tts.Communicate(
                    text=text,
                    voice=voice,
                    rate=rate,
                    boundary=boundary_mode,
                )
                boundaries: list[dict] = []
                audio_chunks: list[bytes] = []

                async for chunk in communicate.stream():
                    chunk_type = chunk.get("type")
                    if chunk_type == "audio":
                        audio_chunks.append(chunk["data"])
                    elif chunk_type in ("WordBoundary", "SentenceBoundary"):
                        offset_sec = chunk["offset"] / 10_000_000.0
                        duration_sec = chunk["duration"] / 10_000_000.0
                        boundaries.append(
                            {
                                "type": chunk_type,
                                "start": offset_sec,
                                "end": offset_sec + duration_sec,
                                "duration": duration_sec,
                                "text": chunk["text"],
                            }
                        )

                if audio_chunks and boundaries:
                    output_path.write_bytes(b"".join(audio_chunks))
                    return boundaries, boundary_mode

                if audio_chunks and boundary_mode == "SentenceBoundary":
                    output_path.write_bytes(b"".join(audio_chunks))
                    return boundaries, "none"

            raise RuntimeError(f"Edge TTS returned no audio for: {output_path.name}")
        except Exception as exc:
            last_error = exc
            if attempt < max_retries:
                wait_s = attempt * 2.5
                print(
                    f"  Retry {attempt}/{max_retries - 1} after temporary error "
                    f"({type(exc).__name__}), waiting {wait_s:.1f}s..."
                )
                await asyncio.sleep(wait_s)

    raise RuntimeError(
        f"Failed to synthesize {output_path.name} after {max_retries} attempts: {last_error}"
    ) from last_error


def build_scene_cues(
    scene_text: str,
    scene_start: float,
    scene_duration: float,
    boundaries: list[dict],
    boundary_mode: str,
) -> list[dict]:
    """Build readable subtitle cues from real Edge TTS boundary timings."""
    cues: list[dict] = []

    if boundary_mode == "WordBoundary" and boundaries:
        # Group word boundaries into readable Khmer subtitle chunks (~3.5-5.0s or ~48 chars)
        # Preserve original spacing/punctuation from the approved script where possible.
        current_tokens: list[dict] = []
        max_chars = 52
        max_cue_duration = 4.8

        def flush_tokens(tokens: list[dict]) -> None:
            if not tokens:
                return
            start_t = scene_start + tokens[0]["start"]
            end_t = scene_start + min(tokens[-1]["end"], scene_duration)
            if end_t <= start_t:
                end_t = start_t + 0.4
            cue_text = " ".join(t["text"].strip() for t in tokens if t["text"].strip())
            # Clean extra spaces before Khmer/English punctuation
            cue_text = re.sub(r"\s+([!?។,.:;])", r"\1", cue_text)
            cues.append(
                {
                    "start": round(start_t, 3),
                    "end": round(end_t, 3),
                    "text": cue_text,
                }
            )

        for token in boundaries:
            current_tokens.append(token)
            combined = " ".join(t["text"].strip() for t in current_tokens)
            span = token["end"] - current_tokens[0]["start"]
            ends_sentence = bool(re.search(r"[!?។]$", token["text"].strip()))
            if ends_sentence or len(combined) >= max_chars or span >= max_cue_duration:
                flush_tokens(current_tokens)
                current_tokens = []

        flush_tokens(current_tokens)
        if cues:
            # Ensure last cue cleanly ends at actual scene audio end if close
            cues[-1]["end"] = round(max(cues[-1]["end"], scene_start + scene_duration), 3)
            return cues

    if boundary_mode == "SentenceBoundary" and boundaries:
        for b in boundaries:
            start_t = scene_start + b["start"]
            end_t = scene_start + min(b["end"], scene_duration)
            if end_t <= start_t:
                end_t = scene_start + scene_duration
            cues.append(
                {
                    "start": round(start_t, 3),
                    "end": round(end_t, 3),
                    "text": b["text"].strip(),
                }
            )
        if cues:
            return cues

    # Final fallback: single cue spanning exact measured scene audio duration
    cues.append(
        {
            "start": round(scene_start, 3),
            "end": round(scene_start + scene_duration, 3),
            "text": scene_text.strip(),
        }
    )
    return cues


def combine_audio_files(
    scene_paths: list[Path],
    pause_seconds: float,
    output_path: Path,
) -> None:
    """Combine scene MP3 files with clean silence gaps into a single MP3 via FFmpeg."""
    cmd = [FFMPEG_EXE, "-y", "-hide_banner", "-loglevel", "error"]
    for p in scene_paths:
        cmd.extend(["-i", str(p)])

    filter_parts: list[str] = []
    concat_inputs: list[str] = []

    for idx in range(len(scene_paths)):
        # Normalize each stream to consistent sample rate & mono/stereo for clean concat
        filter_parts.append(
            f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{idx}]"
        )
        concat_inputs.append(f"[a{idx}]")
        if idx < len(scene_paths) - 1 and pause_seconds > 0:
            filter_parts.append(
                f"anullsrc=r=48000:cl=stereo:d={pause_seconds:.3f}[sil{idx}]"
            )
            concat_inputs.append(f"[sil{idx}]")

    n_segments = len(concat_inputs)
    filter_parts.append(f"{''.join(concat_inputs)}concat=n={n_segments}:v=0:a=1[outa]")
    filter_complex = ";".join(filter_parts)

    cmd.extend(
        [
            "-filter_complex",
            filter_complex,
            "-map",
            "[outa]",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            str(output_path),
        ]
    )

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg audio combine failed:\n{proc.stderr}")


def format_srt_time(seconds: float) -> str:
    """Convert seconds to SRT timestamp format HH:MM:SS,mmm."""
    total_ms = max(0, int(round(seconds * 1000)))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues: list[dict], srt_path: Path) -> None:
    """Write UTF-8 SRT file from timed cues."""
    lines: list[str] = []
    for idx, cue in enumerate(cues, start=1):
        start_str = format_srt_time(cue["start"])
        end_str = format_srt_time(cue["end"])
        lines.append(f"{idx}\n{start_str} --> {end_str}\n{cue['text']}\n")
    srt_path.write_text("\n".join(lines), encoding="utf-8")


async def main() -> None:
    config = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    voice = config["voice"]
    rate = config.get("rate", "+0%")
    pause_seconds = float(config.get("scene_pause_seconds", 0.6))

    audio_dir = Path(config["output_dirs"]["audio"])
    subtitles_dir = Path(config["output_dirs"]["subtitles"])
    audio_dir.mkdir(parents=True, exist_ok=True)
    subtitles_dir.mkdir(parents=True, exist_ok=True)

    print(f"Voice: {voice} | Rate: {rate} | Pause between scenes: {pause_seconds}s")
    print("=" * 72)

    scene_records: list[dict] = []
    scene_paths: list[Path] = []
    all_cues: list[dict] = []
    cursor = 0.0

    for idx, scene in enumerate(config["scenes"]):
        out_mp3 = audio_dir / scene["audio_filename"]
        print(f"Generating Scene {scene['id']} ({scene['key']}) -> {out_mp3.name} ...")
        boundaries, boundary_mode = await synthesize_scene(
            text=scene["narration"],
            voice=voice,
            rate=rate,
            output_path=out_mp3,
        )
        duration = measure_audio_duration(out_mp3)
        scene_start = cursor
        scene_end = scene_start + duration

        cues = build_scene_cues(
            scene_text=scene["narration"],
            scene_start=scene_start,
            scene_duration=duration,
            boundaries=boundaries,
            boundary_mode=boundary_mode,
        )
        all_cues.extend(cues)

        scene_records.append(
            {
                "id": scene["id"],
                "key": scene["key"],
                "title_en": scene["title_en"],
                "title_kh": scene["title_kh"],
                "audio_path": str(out_mp3),
                "size_bytes": out_mp3.stat().st_size,
                "duration_seconds": round(duration, 3),
                "timeline_start": round(scene_start, 3),
                "timeline_end": round(scene_end, 3),
                "boundary_mode": boundary_mode,
                "boundary_count": len(boundaries),
                "narration": scene["narration"],
                "cues": cues,
            }
        )
        scene_paths.append(out_mp3)
        print(
            f"  OK | duration={duration:.3f}s | timeline={scene_start:.3f}s..{scene_end:.3f}s "
            f"| boundary={boundary_mode} ({len(boundaries)} events) | size={out_mp3.stat().st_size:,} bytes"
        )

        cursor = scene_end
        if idx < len(config["scenes"]) - 1:
            cursor += pause_seconds
            await asyncio.sleep(2.0)

    combined_mp3 = audio_dir / "narration_kh_full.mp3"
    print("-" * 72)
    print(f"Combining {len(scene_paths)} audio files -> {combined_mp3} ...")
    combine_audio_files(scene_paths, pause_seconds, combined_mp3)
    combined_duration = measure_audio_duration(combined_mp3)
    print(
        f"  OK | combined_duration={combined_duration:.3f}s | size={combined_mp3.stat().st_size:,} bytes"
    )

    srt_path = subtitles_dir / "sample_01_kh.srt"
    write_srt(all_cues, srt_path)
    print(f"Wrote SRT: {srt_path} ({len(all_cues)} cues)")

    manifest_path = subtitles_dir / "timing_manifest.json"
    manifest = {
        "project_id": config["project_id"],
        "voice": voice,
        "rate": rate,
        "scene_pause_seconds": pause_seconds,
        "combined_audio_path": str(combined_mp3),
        "combined_audio_size_bytes": combined_mp3.stat().st_size,
        "combined_duration_seconds": round(combined_duration, 3),
        "srt_path": str(srt_path),
        "scenes": scene_records,
        "subtitles": all_cues,
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote Timing Manifest: {manifest_path}")
    print("=" * 72)
    print("SRT PREVIEW:")
    print(srt_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    asyncio.run(main())
