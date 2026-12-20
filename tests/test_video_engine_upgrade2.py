"""Isolated Upgrade 2 Multi-Scene Video Engine tests (:memory: SQLite & temp dirs only).

Tests scene validation, timeline validation, transitions, subtitle rendering,
audio mixer security, stage HTML CSP, render job locking, audit redaction, and DB integrity.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.audit import query_audit_logs
from src.core.config import load_config
from src.core.database import connect_db, run_migrations, verify_connection_integrity
from src.core.security import SecurityViolationError
from src.video.audio_mixer import prepare_validated_audio_track
from src.video.exporter import acquire_render_job_lock, complete_render_job, fail_render_job
from src.video.scene_engine import (
    ValidatedSceneSpec,
    build_storyboard_from_timeline,
    validate_scene_spec,
)
from src.video.scene_renderer import render_multiscene_stage_html
from src.video.subtitle_renderer import get_active_subtitle, sanitize_subtitles
from src.video.timeline import (
    SceneWindow,
    SubtitleCue,
    TimelinePlan,
    load_timeline_from_manifest,
    validate_timeline_plan,
)
from src.video.transitions import TransitionSpec, compute_scene_visibility


def _build_temp_manifest(root: Path) -> tuple[Path, Path]:
    audio_dir = root / "projects" / "p1" / "audio"
    sub_dir = root / "projects" / "p1" / "subtitles"
    audio_dir.mkdir(parents=True)
    sub_dir.mkdir(parents=True)
    audio_file = audio_dir / "narration_kh_full.mp3"
    audio_file.write_bytes(b"ID3fake-mp3-for-unit-test")

    manifest = {
        "project_id": "sample_01_what_is_ai",
        "combined_audio_path": str(audio_file),
        "combined_duration_seconds": 43.96,
        "scenes": [
            {"id": 1, "key": "intro", "title_en": "Intro", "title_kh": "ការណែនាំ", "timeline_start": 0.0, "narration": "សួស្តី"},
            {"id": 2, "key": "explanation", "title_en": "Explanation", "title_kh": "និយមន័យ", "timeline_start": 11.01, "narration": "AI"},
            {"id": 3, "key": "examples", "title_en": "Examples", "title_kh": "ឧទាហរណ៍", "timeline_start": 22.24, "narration": "ឧទាហរណ៍"},
            {"id": 4, "key": "conclusion", "title_en": "Conclusion", "title_kh": "សន្និដ្ឋាន", "timeline_start": 33.47, "narration": "សន្និដ្ឋាន"},
        ],
        "subtitles": [
            {"start": 0.138, "end": 4.1, "text": "សួស្តីអ្នកទាំងអស់គ្នា ស្វាគមន៍មកកាន់ BBK Studio។"},
            {"start": 4.175, "end": 8.338, "text": "តើអ្នកធ្លាប់ឆ្ងល់ទេថា AI ឬបញ្ញាសិប្បនិម្មិត ដែលគេនិយាយរាល់ថ្ងៃនោះ"},
            {"start": 8.425, "end": 10.41, "text": "តាមពិតគឺជាអ្វី"},
        ],
    }
    mpath = sub_dir / "timing_manifest.json"
    mpath.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return mpath, audio_file


class TestUpgrade2VideoEngine(unittest.TestCase):
    def test_transitions_validation_and_visibility(self) -> None:
        tr = TransitionSpec("slide_left", 0.55)
        self.assertEqual(tr.kind, "slide_left")
        self.assertEqual(compute_scene_visibility(5.0, 0.0, 10.0, is_first=True), 1.0)
        self.assertEqual(compute_scene_visibility(-1.0, 0.0, 10.0), 0.0)
        mid_fade = compute_scene_visibility(10.225, 10.0, 20.0, fade_in_sec=0.45)
        self.assertGreater(mid_fade, 0.4)
        self.assertLess(mid_fade, 0.6)

        with self.assertRaises(SecurityViolationError):
            TransitionSpec("evil_exec", 0.5)
        with self.assertRaises(SecurityViolationError):
            TransitionSpec("smooth_fade", 99.0)

    def test_timeline_loading_validation_and_path_traversal_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mpath, _ = _build_temp_manifest(root)
            plan = load_timeline_from_manifest(mpath, allowed_data_root=root, outro_hold_sec=2.04)
            self.assertEqual(plan.width, 1920)
            self.assertEqual(plan.height, 1080)
            self.assertEqual(plan.fps, 30)
            self.assertEqual(len(plan.scenes), 4)
            self.assertAlmostEqual(plan.total_duration_sec, 46.0, places=2)
            self.assertEqual(plan.total_frames, 1380)

            # Path traversal in manifest combined_audio_path MUST fail closed
            bad_manifest = json.loads(mpath.read_text(encoding="utf-8"))
            bad_manifest["combined_audio_path"] = str(root / ".." / "outside.mp3")
            bad_path = mpath.parent / "bad_manifest.json"
            bad_path.write_text(json.dumps(bad_manifest), encoding="utf-8")
            with self.assertRaises(SecurityViolationError):
                load_timeline_from_manifest(bad_path, allowed_data_root=root)

            # Overlapping scene windows MUST fail closed
            overlap_plan = TimelinePlan(
                project_id="bad",
                width=1920,
                height=1080,
                fps=30,
                total_duration_sec=20.0,
                total_frames=600,
                audio_path=plan.audio_path,
                scenes=(
                    SceneWindow(1, "intro", "intro", "1", "1", "a", 0.0, 12.0, TransitionSpec("none", 0.0)),
                    SceneWindow(2, "explanation", "digital_brain", "2", "2", "b", 10.0, 20.0, TransitionSpec("smooth_fade", 0.5)),
                ),
                subtitles=plan.subtitles,
            )
            with self.assertRaises(SecurityViolationError):
                validate_timeline_plan(overlap_plan)

    def test_scene_validation_and_stage_html_csp_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mpath, _ = _build_temp_manifest(root)
            plan = load_timeline_from_manifest(mpath, allowed_data_root=root, outro_hold_sec=2.04)
            specs = build_storyboard_from_timeline(plan)
            self.assertEqual([s.scene_type for s in specs], ["intro", "digital_brain", "examples", "conclusion"])

            cfg = load_config()
            html = render_multiscene_stage_html(plan, specs, cfg.brand)
            self.assertIn("Content-Security-Policy", html)
            self.assertIn("default-src 'none'", html)
            self.assertIn("connect-src 'none'", html)
            self.assertIn("Noto Sans Khmer", html)
            for sid in ("scene-1", "scene-2", "scene-3", "scene-4"):
                self.assertIn(f'id="{sid}"', html)
            # No external HTTP/HTTPS URLs embedded anywhere in generated stage HTML (excluding W3C SVG xmlns URI)
            stripped_ns = html.replace('xmlns="http://www.w3.org/2000/svg"', "")
            self.assertNotIn("https://", stripped_ns)
            self.assertNotIn("http://", stripped_ns)

            # Invalid scene type fails closed
            with self.assertRaises(SecurityViolationError):
                validate_scene_spec(
                    ValidatedSceneSpec(
                        scene_id=1,
                        scene_key="x",
                        scene_type="arbitrary_script",
                        badge_label_kh="1",
                        headline_kh="Hi",
                        subtitle_line_kh="",
                        pill_en="X",
                        start_sec=0.0,
                        end_sec=5.0,
                        transition_kind="none",
                        transition_duration_sec=0.0,
                    )
                )

    def test_subtitles_sanitization_and_sync_lookup(self) -> None:
        cues = (
            SubtitleCue(0.138, 4.100, "សួស្តីអ្នកទាំងអស់គ្នា ស្វាគមន៍មកកាន់ BBK Studio។"),
            SubtitleCue(4.175, 8.338, "តើអ្នកធ្លាប់ឆ្ងល់ទេថា AI ឬបញ្ញាសិប្បនិម្មិត"),
            SubtitleCue(8.425, 10.410, "តាមពិតគឺជាអ្វី"),
        )
        sanitized = sanitize_subtitles(cues)
        self.assertEqual(sanitized[2]["text"], "តាមពិតគឺជាអ្វី?")
        active = get_active_subtitle(cues, 2.0)
        self.assertIsNotNone(active)
        assert active is not None
        self.assertIn("BBK Studio", active.text)
        self.assertIsNone(get_active_subtitle(cues, 4.15))

    def test_audio_mixer_enforces_path_privacy_and_license(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, audio_file = _build_temp_manifest(root)
            voice_dir = root / "voice_recordings"
            voice_dir.mkdir()
            private_wav = voice_dir / "owner.wav"
            private_wav.write_bytes(b"RIFF")

            music_dir = root / "music_licensed"
            music_dir.mkdir()
            bgm_mp3 = music_dir / "soft.mp3"
            bgm_mp3.write_bytes(b"ID3")

            track = prepare_validated_audio_track(
                audio_file, allowed_data_root=root, target_duration_sec=46.0
            )
            self.assertIn("apad=whole_dur=46.000", " ".join(track["ffmpeg_filter_args"]))

            # Private voice_recordings path MUST be blocked
            with self.assertRaises(SecurityViolationError):
                prepare_validated_audio_track(
                    private_wav, allowed_data_root=root, target_duration_sec=46.0
                )

            # Unlicensed background music MUST be blocked
            with self.assertRaises(SecurityViolationError):
                prepare_validated_audio_track(
                    audio_file,
                    allowed_data_root=root,
                    target_duration_sec=46.0,
                    music_path=bgm_mp3,
                    music_license="copyrighted_song",
                )

            # Licensed background music allowed with safe volume bounds
            mixed = prepare_validated_audio_track(
                audio_file,
                allowed_data_root=root,
                target_duration_sec=46.0,
                music_path=bgm_mp3,
                music_license="youtube_audio_library",
                music_volume_db=-24.0,
            )
            self.assertEqual(mixed["map_audio"], "[aout]")

    def test_render_job_locking_completion_audit_and_db_integrity_in_memory(self) -> None:
        conn = connect_db(":memory:")
        try:
            run_migrations(conn)
            conn.execute(
                """
                INSERT INTO projects (slug, title_kh, data_dir)
                VALUES ('sample_01_what_is_ai', 'តើ AI គឺជាអ្វី?', 'D:\\BBK-Studio-Data\\projects\\sample_01_what_is_ai');
                """
            )
            proj_id = conn.execute("SELECT id FROM projects;").fetchone()["id"]
            out_path = Path(r"D:\BBK-Studio-Data\Video_Exports\BBK_Studio_Sample_01_What_Is_AI_1080p.mp4")

            job1 = acquire_render_job_lock(
                conn,
                project_id=proj_id,
                job_type="full_video",
                resolution="1920x1080",
                fps=30,
                total_frames=1380,
                output_path=out_path,
            )

            # Concurrent render lock MUST FAIL CLOSED via idx_render_jobs_single_running!
            with self.assertRaises(sqlite3.IntegrityError):
                acquire_render_job_lock(
                    conn,
                    project_id=proj_id,
                    job_type="test_5s",
                    resolution="1920x1080",
                    fps=30,
                    total_frames=150,
                    output_path=out_path,
                )

            # Complete job1 cleanly
            complete_render_job(
                conn,
                job_id=job1,
                project_id=proj_id,
                output_path=out_path,
                render_duration_sec=120.5,
                file_sha256="a" * 64,
                file_size_bytes=5_000_000,
            )

            self.assertEqual(
                conn.execute("SELECT status FROM render_jobs WHERE id=?;", (job1,)).fetchone()["status"],
                "completed",
            )
            self.assertEqual(
                conn.execute("SELECT status FROM projects WHERE id=?;", (proj_id,)).fetchone()["status"],
                "final_review",
            )
            asset = conn.execute(
                "SELECT asset_type, license_info FROM media_assets WHERE project_id=?;",
                (proj_id,),
            ).fetchone()
            self.assertEqual(asset["asset_type"], "video_final_mp4")
            self.assertEqual(asset["license_info"], "original_bbk_studio")

            # Audit log recorded cleanly without secrets
            audits = query_audit_logs(conn, project_id=proj_id, module="video_exporter")
            self.assertEqual(len(audits), 2)

            # Fail job path redacts any secret accidentally inside an exception message
            job2 = acquire_render_job_lock(
                conn,
                project_id=proj_id,
                job_type="test_5s",
                resolution="1920x1080",
                fps=30,
                total_frames=150,
                output_path=out_path,
            )
            fail_render_job(
                conn,
                job_id=job2,
                project_id=proj_id,
                error_msg="Simulated error with ya29.secret_token_leaked",
            )
            err_audit = query_audit_logs(conn, project_id=proj_id, level="ERROR")
            self.assertEqual(len(err_audit), 1)
            self.assertNotIn("ya29.", err_audit[0]["details_json"])
            self.assertEqual(verify_connection_integrity(conn), "ok")
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
