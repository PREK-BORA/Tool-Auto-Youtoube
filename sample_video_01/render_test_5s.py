"""Render and verify the 5-second 1080p 30fps Stickman + Motion Graphics test MP4."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
STAGE_HTML = SCRIPT_DIR / "test_5s_stage.html"
VERIFY_DIR = SCRIPT_DIR / "verify_frames"
AUDIO_SRC = Path(r"D:\BBK-Studio-Data\projects\sample_01_what_is_ai\audio\scene_01_intro.mp3")
OUTPUT_MP4 = Path(r"D:\BBK-Studio-Data\Video_Exports\BBK_Studio_Sample_01_Test_5s_1080p.mp4")

WIDTH = 1920
HEIGHT = 1080
FPS = 30
DURATION_SECONDS = 5.0
TOTAL_FRAMES = int(FPS * DURATION_SECONDS)
FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()


def render_video() -> None:
    OUTPUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    if not AUDIO_SRC.exists():
        raise FileNotFoundError(f"Expected Scene 1 audio at {AUDIO_SRC}")

    # Build FFmpeg command: receive 1920x1080 PNG frames via stdin + mux first 5s of Khmer voice
    ffmpeg_cmd = [
        FFMPEG_EXE,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "image2pipe",
        "-vcodec",
        "png",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-t",
        f"{DURATION_SECONDS:.3f}",
        "-i",
        str(AUDIO_SRC),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-af",
        "afade=t=out:st=4.60:d=0.40",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-r",
        str(FPS),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(OUTPUT_MP4),
    ]

    print(f"Rendering {TOTAL_FRAMES} frames ({DURATION_SECONDS}s @ {FPS}fps, {WIDTH}x{HEIGHT})...")
    t0 = time.perf_counter()

    ffmpeg_proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert ffmpeg_proc.stdin is not None

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
        page.goto(STAGE_HTML.as_uri(), wait_until="load")
        page.evaluate("() => document.fonts.ready")

        loaded_fonts = page.evaluate(
            """() => Array.from(document.fonts)
                .filter(f => f.status === 'loaded')
                .map(f => `${f.family} (${f.weight})`)"""
        )
        print("Loaded fonts in Edge:", sorted(set(loaded_fonts)))

        for frame_idx in range(TOTAL_FRAMES):
            t_sec = frame_idx / FPS
            page.evaluate("(t) => window.renderFrame(t)", t_sec)
            png_bytes = page.screenshot(type="png")
            ffmpeg_proc.stdin.write(png_bytes)

            if (frame_idx + 1) % 30 == 0:
                elapsed = time.perf_counter() - t0
                print(f"  Frame {frame_idx + 1}/{TOTAL_FRAMES} ({t_sec:.2f}s) - elapsed {elapsed:.1f}s")

        browser.close()

    ffmpeg_proc.stdin.close()
    stderr_bytes = ffmpeg_proc.stderr.read() if ffmpeg_proc.stderr else b""
    ret = ffmpeg_proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg exited with code {ret}:\n{stderr_bytes.decode('utf-8', errors='replace')}")

    elapsed = time.perf_counter() - t0
    print(f"Render complete in {elapsed:.1f}s -> {OUTPUT_MP4} ({OUTPUT_MP4.stat().st_size:,} bytes)")


def verify_mp4() -> None:
    """Verify MP4 metadata, stream playability, and extract 3 frames to prove real motion."""
    print("=" * 72)
    print("VERIFYING RENDERED MP4...")

    # 1. Inspect stream info and decode-test entire MP4 (proves zero corruption / playable)
    probe = subprocess.run(
        [FFMPEG_EXE, "-hide_banner", "-v", "info", "-i", str(OUTPUT_MP4), "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if probe.returncode != 0:
        raise RuntimeError(f"MP4 decode verification FAILED:\n{probe.stderr}")

    stderr = probe.stderr
    dur_m = re.search(r"Duration:\s*(\d+:\d+:\d+(?:\.\d+)?)", stderr)
    vid_m = re.search(r"Video:\s*([^\n]+)", stderr)
    aud_m = re.search(r"Audio:\s*([^\n]+)", stderr)
    print("  Duration:", dur_m.group(1) if dur_m else "unknown")
    print("  Video Stream:", vid_m.group(1).strip() if vid_m else "unknown")
    print("  Audio Stream:", aud_m.group(1).strip() if aud_m else "unknown")
    print("  Decode test: PASSED (exit code 0)")

    # 2. Extract 3 verification frames from the actual MP4 at 0.5s, 2.5s, 4.5s
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    timestamps = [("0.50", "frame_01_0p5s.png"), ("2.50", "frame_02_2p5s.png"), ("4.50", "frame_03_4p5s.png")]
    hashes: list[tuple[str, str, int]] = []

    for ts, fname in timestamps:
        out_png = VERIFY_DIR / fname
        res = subprocess.run(
            [
                FFMPEG_EXE,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                ts,
                "-i",
                str(OUTPUT_MP4),
                "-frames:v",
                "1",
                str(out_png),
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0 or not out_png.exists():
            raise RuntimeError(f"Failed to extract verification frame at {ts}s: {res.stderr}")
        raw = out_png.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()[:16]
        hashes.append((fname, sha, len(raw)))
        print(f"  Extracted {out_png} | size={len(raw):,} bytes | sha256={sha}")

    unique_hashes = len({h[1] for h in hashes})
    if unique_hashes < 3:
        raise RuntimeError(f"Motion check FAILED: expected 3 distinct frames, got {unique_hashes}")
    print(f"  Motion check: PASSED ({unique_hashes}/3 extracted frames are distinct!)")
    print("=" * 72)


if __name__ == "__main__":
    render_video()
    verify_mp4()
