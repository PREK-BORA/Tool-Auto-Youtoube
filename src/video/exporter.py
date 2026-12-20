"""Secure end-to-end multi-scene video exporter with SQLite Render Job locking,
Playwright network isolation, FFmpeg safety, MP4 playback verification, and audit logging.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from src.core.audit import record_audit_event
from src.core.config import load_config
from src.core.database import connect_db, verify_connection_integrity
from src.core.security import (
    SecurityViolationError,
    install_playwright_network_guard,
    run_ffmpeg_safe,
    safe_resolve_under,
    validate_asset_license,
    validate_ffmpeg_args,
    validate_ffmpeg_path_arg,
)
from src.video.audio_mixer import prepare_validated_audio_track
from src.video.scene_engine import build_storyboard_from_timeline
from src.video.scene_renderer import render_multiscene_stage_html
from src.video.timeline import TimelinePlan, load_timeline_from_manifest


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def acquire_render_job_lock(
    conn,
    *,
    project_id: int,
    job_type: str,
    resolution: str,
    fps: int,
    total_frames: int,
    output_path: Path,
) -> int:
    """Atomically create a 'running' render_jobs row respecting idx_render_jobs_single_running.

    Never unlocks any existing active render process (fails closed on conflict).
    """
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    pid = os.getpid()
    conn.execute("BEGIN IMMEDIATE;")
    try:
        cur = conn.execute(
            """
            INSERT INTO render_jobs (
                project_id, job_type, resolution, fps, total_frames,
                output_path, status, worker_pid, heartbeat_at, started_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'running', ?, ?, ?);
            """,
            (
                project_id,
                job_type,
                resolution,
                fps,
                total_frames,
                str(output_path),
                pid,
                now_iso,
                now_iso,
            ),
        )
        job_id = int(cur.lastrowid)
        record_audit_event(
            conn,
            module="video_exporter",
            action="render_job_started",
            level="INFO",
            project_id=project_id,
            details={
                "job_id": job_id,
                "job_type": job_type,
                "resolution": resolution,
                "fps": fps,
                "total_frames": total_frames,
                "worker_pid": pid,
            },
        )
        conn.execute("COMMIT;")
        return job_id
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise


def update_render_heartbeat(conn, job_id: int) -> None:
    """Update heartbeat_at for our own running job."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("BEGIN IMMEDIATE;")
    try:
        conn.execute(
            "UPDATE render_jobs SET heartbeat_at = ? WHERE id = ? AND status = 'running' AND worker_pid = ?;",
            (now_iso, job_id, os.getpid()),
        )
        conn.execute("COMMIT;")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise


def complete_render_job(
    conn,
    *,
    job_id: int,
    project_id: int,
    output_path: Path,
    render_duration_sec: float,
    file_sha256: str,
    file_size_bytes: int,
) -> None:
    """Mark our render job completed, register video_final_mp4 in media_assets, and audit log."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    lic = validate_asset_license("original_bbk_studio")
    conn.execute("BEGIN IMMEDIATE;")
    try:
        conn.execute(
            """
            UPDATE render_jobs
            SET status = 'completed',
                render_duration_sec = ?,
                heartbeat_at = ?,
                finished_at = ?
            WHERE id = ? AND status = 'running' AND worker_pid = ?;
            """,
            (round(render_duration_sec, 2), now_iso, now_iso, job_id, os.getpid()),
        )
        conn.execute(
            """
            INSERT INTO media_assets (
                project_id, scene_id, asset_type, file_path,
                file_size_bytes, sha256, license_info
            ) VALUES (?, NULL, 'video_final_mp4', ?, ?, ?, ?);
            """,
            (project_id, str(output_path), file_size_bytes, file_sha256, lic),
        )
        conn.execute(
            "UPDATE projects SET status = 'final_review', updated_at = ? WHERE id = ?;",
            (now_iso, project_id),
        )
        record_audit_event(
            conn,
            module="video_exporter",
            action="render_job_completed",
            level="INFO",
            project_id=project_id,
            details={
                "job_id": job_id,
                "output_filename": output_path.name,
                "size_bytes": file_size_bytes,
                "sha256": file_sha256,
                "render_duration_sec": round(render_duration_sec, 2),
                "youtube_uploaded": False,
            },
        )
        conn.execute("COMMIT;")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise


def fail_render_job(conn, *, job_id: int, project_id: int, error_msg: str) -> None:
    """Mark ONLY our own running render job failed and log an audit event."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("BEGIN IMMEDIATE;")
    try:
        conn.execute(
            """
            UPDATE render_jobs
            SET status = 'failed',
                error_message = ?,
                finished_at = ?
            WHERE id = ? AND status = 'running' AND worker_pid = ?;
            """,
            (error_msg[:500], now_iso, job_id, os.getpid()),
        )
        record_audit_event(
            conn,
            module="video_exporter",
            action="render_job_failed",
            level="ERROR",
            project_id=project_id,
            details={"job_id": job_id, "error": error_msg[:300]},
        )
        conn.execute("COMMIT;")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise


def verify_exported_mp4(
    mp4_path: Path,
    *,
    allowed_export_dir: Path,
    plan: TimelinePlan,
    verify_frames_dir: Path,
) -> dict[str, Any]:
    """Run full FFmpeg decode playback validation and extract 1 verification frame per scene."""
    safe_mp4 = validate_ffmpeg_path_arg(
        mp4_path, allowed_base_dir=allowed_export_dir, allowed_extensions={".mp4"}
    )
    if not safe_mp4.exists() or safe_mp4.stat().st_size == 0:
        raise RuntimeError(f"Exported MP4 missing or empty: {safe_mp4}")

    probe = run_ffmpeg_safe(
        ["-hide_banner", "-v", "info", "-i", str(safe_mp4), "-f", "null", "-"],
        timeout_sec=180.0,
    )
    if probe.returncode != 0:
        raise RuntimeError(f"MP4 full decode playback check FAILED:\n{probe.stderr}")

    stderr = probe.stderr
    dur_m = re.search(r"Duration:\s*(\d+:\d+:\d+(?:\.\d+)?)", stderr)
    vid_m = re.search(r"Video:\s*([^\n]+)", stderr)
    aud_m = re.search(r"Audio:\s*([^\n]+)", stderr)
    vid_line = vid_m.group(1).strip() if vid_m else ""
    aud_line = aud_m.group(1).strip() if aud_m else ""

    if "h264" not in vid_line.lower():
        raise RuntimeError(f"Expected H.264 codec, got: {vid_line}")
    if "1920x1080" not in vid_line:
        raise RuntimeError(f"Expected 1920x1080 resolution, got: {vid_line}")
    if "30 fps" not in vid_line:
        raise RuntimeError(f"Expected 30 fps, got: {vid_line}")
    if "aac" not in aud_line.lower():
        raise RuntimeError(f"Expected AAC audio stream, got: {aud_line}")

    verify_frames_dir.mkdir(parents=True, exist_ok=True)
    extracted_frames: list[dict[str, Any]] = []
    for sc in plan.scenes:
        # Sample near middle of each scene so animations & subtitles are clearly visible
        sample_ts = round(sc.start_sec + min(4.5, (sc.end_sec - sc.start_sec) * 0.45), 2)
        out_png = safe_resolve_under(
            verify_frames_dir, f"scene_{sc.scene_id:02d}_{sc.scene_key}.png", allowed_extensions={".png"}
        )
        res = run_ffmpeg_safe(
            [
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                f"{sample_ts:.2f}",
                "-i",
                str(safe_mp4),
                "-frames:v",
                "1",
                str(out_png),
            ],
            timeout_sec=30.0,
        )
        if res.returncode != 0 or not out_png.exists():
            raise RuntimeError(f"Failed extracting frame for scene {sc.scene_id}: {res.stderr}")
        extracted_frames.append(
            {
                "scene_id": sc.scene_id,
                "scene_key": sc.scene_key,
                "timestamp_sec": sample_ts,
                "path": str(out_png),
                "size_bytes": out_png.stat().st_size,
                "sha256": sha256_file(out_png)[:16],
            }
        )

    unique_hashes = len({f["sha256"] for f in extracted_frames})
    if unique_hashes < len(plan.scenes):
        raise RuntimeError(f"Expected {len(plan.scenes)} distinct scene frames, got {unique_hashes}")

    return {
        "duration": dur_m.group(1) if dur_m else "unknown",
        "video_stream": vid_line,
        "audio_stream": aud_line,
        "decode_playback_test": "PASSED",
        "size_bytes": safe_mp4.stat().st_size,
        "sha256": sha256_file(safe_mp4),
        "scene_frames": extracted_frames,
    }


def export_sample_01_full_video(
    *,
    output_filename: str = "BBK_Studio_Sample_01_What_Is_AI_1080p.mp4",
    verify_frames_dir: Path | None = None,
) -> dict[str, Any]:
    """Render and verify Sample Video 01 end-to-end with full HIGH-security controls."""
    cfg = load_config()
    data_root = cfg.data_root
    exports_dir = cfg.video_exports_dir
    project_slug = "sample_01_what_is_ai"
    project_dir = safe_resolve_under(cfg.projects_dir, project_slug)
    manifest_path = safe_resolve_under(project_dir, r"subtitles\timing_manifest.json", allowed_extensions={".json"})

    # Never overwrite an existing export!
    final_mp4 = safe_resolve_under(exports_dir, output_filename, allowed_extensions={".mp4"})
    if final_mp4.exists():
        raise SecurityViolationError(
            f"Refusing to overwrite existing export file: {final_mp4}"
        )

    plan = load_timeline_from_manifest(
        manifest_path,
        allowed_data_root=data_root,
        fps=int(cfg.settings["video"]["fps"]),
        width=int(cfg.settings["video"]["width"]),
        height=int(cfg.settings["video"]["height"]),
        outro_hold_sec=2.04,
    )
    specs = build_storyboard_from_timeline(plan)
    audio_track = prepare_validated_audio_track(
        plan.audio_path,
        allowed_data_root=data_root,
        target_duration_sec=plan.total_duration_sec,
    )
    stage_html_content = render_multiscene_stage_html(plan, specs, cfg.brand)

    # Dedicated safe temporary render directory inside the project folder
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    temp_render_dir = safe_resolve_under(project_dir, f"render_tmp_{ts_tag}")
    temp_render_dir.mkdir(parents=True, exist_ok=False)
    stage_html_path = safe_resolve_under(temp_render_dir, "stage.html", allowed_extensions={".html"})
    temp_mp4_path = safe_resolve_under(temp_render_dir, "temp_output.mp4", allowed_extensions={".mp4"})
    ffmpeg_err_log = safe_resolve_under(temp_render_dir, "ffmpeg_stderr.log", allowed_extensions={".log"})
    stage_html_path.write_text(stage_html_content, encoding="utf-8")

    # Connect to production SQLite DB and acquire exclusive running render job lock
    conn = connect_db(cfg.database_path)
    job_id: int | None = None
    project_db_id: int | None = None
    blocked_urls: list[str] = []
    t0 = time.perf_counter()

    try:
        proj_row = conn.execute(
            "SELECT id FROM projects WHERE slug = ?;", (project_slug,)
        ).fetchone()
        if proj_row is None:
            raise RuntimeError(f"Project {project_slug!r} is not registered in {cfg.database_path}")
        project_db_id = int(proj_row["id"])

        job_id = acquire_render_job_lock(
            conn,
            project_id=project_db_id,
            job_type="full_video",
            resolution=f"{plan.width}x{plan.height}",
            fps=plan.fps,
            total_frames=plan.total_frames,
            output_path=final_mp4,
        )

        # Validate FFmpeg binary & arguments (strictly shell=False!)
        ffmpeg_exe = Path(imageio_ffmpeg.get_ffmpeg_exe()).resolve(strict=True)
        if not ffmpeg_exe.name.lower().startswith("ffmpeg"):
            raise SecurityViolationError(f"Refusing non-FFmpeg binary: {ffmpeg_exe.name}")

        ffmpeg_args = validate_ffmpeg_args(
            [
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "-framerate",
                str(plan.fps),
                "-i",
                "-",
                *audio_track["ffmpeg_input_args"],
                "-map",
                "0:v:0",
                "-map",
                str(audio_track["map_audio"]),
                *audio_track["ffmpeg_filter_args"],
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-preset",
                "medium",
                "-crf",
                str(int(cfg.settings["video"]["crf"])),
                "-r",
                str(plan.fps),
                "-t",
                f"{plan.total_duration_sec:.3f}",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(temp_mp4_path),
            ]
        )

        print(
            f"Rendering {plan.total_frames} frames ({plan.total_duration_sec:.2f}s @ {plan.fps}fps, "
            f"{plan.width}x{plan.height}) for job_id={job_id}..."
        )

        with ffmpeg_err_log.open("wb") as err_fp:
            ffmpeg_proc = subprocess.Popen(
                [str(ffmpeg_exe), *ffmpeg_args],
                shell=False,
                stdin=subprocess.PIPE,
                stderr=err_fp,
            )
            assert ffmpeg_proc.stdin is not None

            allowed_browser_dirs = [temp_render_dir, Path(r"C:\Windows\Fonts")]
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    channel=str(cfg.settings["video"]["browser_channel"]),
                    headless=True,
                )
                page = browser.new_page(
                    viewport={"width": plan.width, "height": plan.height},
                    device_scale_factor=1,
                )
                install_playwright_network_guard(
                    page,
                    allowed_browser_dirs,
                    on_blocked=blocked_urls.append,
                )
                page.goto(stage_html_path.as_uri(), wait_until="load")
                page.evaluate("() => document.fonts.ready")

                loaded_fonts = page.evaluate(
                    """() => Array.from(document.fonts)
                        .filter(f => f.status === 'loaded')
                        .map(f => `${f.family} (${f.weight})`)"""
                )
                print("Loaded fonts in Edge:", sorted(set(loaded_fonts)))

                for frame_idx in range(plan.total_frames):
                    t_sec = frame_idx / plan.fps
                    page.evaluate("(t) => window.renderFrame(t)", t_sec)
                    png_bytes = page.screenshot(type="png")
                    ffmpeg_proc.stdin.write(png_bytes)

                    if (frame_idx + 1) % 90 == 0 or frame_idx + 1 == plan.total_frames:
                        update_render_heartbeat(conn, job_id)
                        elapsed = time.perf_counter() - t0
                        print(
                            f"  Frame {frame_idx + 1}/{plan.total_frames} ({t_sec:.2f}s) "
                            f"- elapsed {elapsed:.1f}s"
                        )

                browser.close()

            ffmpeg_proc.stdin.close()
            try:
                ret = ffmpeg_proc.wait(timeout=180)
            except subprocess.TimeoutExpired as exc:
                ffmpeg_proc.kill()
                raise SecurityViolationError("FFmpeg mux/finalize timed out after 180s") from exc

        if ret != 0:
            err_txt = ffmpeg_err_log.read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(f"FFmpeg failed with exit code {ret}:\n{err_txt}")

        # Move verified temp MP4 atomically into Video_Exports (no overwrite)
        exports_dir.mkdir(parents=True, exist_ok=True)
        if final_mp4.exists():
            raise SecurityViolationError(f"Refusing to overwrite existing export: {final_mp4}")
        shutil.move(str(temp_mp4_path), str(final_mp4))

        frames_out = verify_frames_dir or (cfg.project_root / "tests" / "render_verify_frames")
        verification = verify_exported_mp4(
            final_mp4,
            allowed_export_dir=exports_dir,
            plan=plan,
            verify_frames_dir=frames_out,
        )

        render_elapsed = time.perf_counter() - t0
        complete_render_job(
            conn,
            job_id=job_id,
            project_id=project_db_id,
            output_path=final_mp4,
            render_duration_sec=render_elapsed,
            file_sha256=verification["sha256"],
            file_size_bytes=verification["size_bytes"],
        )
        db_integrity = verify_connection_integrity(conn)
        conn.execute("PRAGMA wal_checkpoint(PASSIVE);")

        result = {
            "output_path": str(final_mp4),
            "render_duration_sec": round(render_elapsed, 2),
            "total_frames": plan.total_frames,
            "timeline_duration_sec": plan.total_duration_sec,
            "loaded_fonts": sorted(set(loaded_fonts)),
            "blocked_external_requests": blocked_urls,
            "job_id": job_id,
            "db_integrity": db_integrity,
            "verification": verification,
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return result
    except Exception as exc:
        if job_id is not None and project_db_id is not None:
            fail_render_job(conn, job_id=job_id, project_id=project_db_id, error_msg=str(exc))
        raise
    finally:
        conn.close()
        shutil.rmtree(temp_render_dir, ignore_errors=True)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    export_sample_01_full_video()
