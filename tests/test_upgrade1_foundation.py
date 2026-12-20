"""Comprehensive Upgrade 1 + Security Batch 1 tests (100% :memory: SQLite).

Covers Findings F2, F4, F8, F15, F16, F18, F19 and all mandatory safety requirements.
Does NOT create or modify D:\\BBK-Studio-Data\\database\\bbk_studio.db or any disk DB.
"""

from __future__ import annotations

import sqlite3
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.config import BBKConfig, load_config, validate_loopback_url
from src.core.database import (
    apply_sql_migration_atomically,
    backup_connection,
    connect_db,
    list_indexes,
    list_tables,
    list_triggers,
    recover_stale_render_job,
    run_migrations,
    validate_db_path,
    verify_connection_integrity,
)


def _setup_memory_db() -> sqlite3.Connection:
    conn = connect_db(":memory:")
    run_migrations(conn)
    return conn


def _create_account(
    conn: sqlite3.Connection,
    label: str,
    name: str,
    status: str = "authorized",
    consent: int = 1,
) -> int:
    conn.execute(
        """
        INSERT INTO youtube_accounts (
            account_label, channel_name, authorization_status,
            token_storage_mode, token_reference_key, explicit_user_consent
        ) VALUES (?, ?, ?, 'dpapi_file_ref', ?, ?);
        """,
        (label, name, status, f"dpapi:{label}_v1", consent),
    )
    return conn.execute(
        "SELECT id FROM youtube_accounts WHERE account_label = ?;", (label,)
    ).fetchone()["id"]


def _create_project(
    conn: sqlite3.Connection,
    slug: str,
    account_id: int | None = None,
    branding_id: int | None = None,
) -> int:
    conn.execute(
        """
        INSERT INTO projects (slug, title_kh, youtube_account_id, branding_id, data_dir)
        VALUES (?, 'តើ AI គឺជាអ្វី?', ?, ?, ?);
        """,
        (slug, account_id, branding_id, f"D:\\BBK-Studio-Data\\projects\\{slug}"),
    )
    return conn.execute(
        "SELECT id FROM projects WHERE slug = ?;", (slug,)
    ).fetchone()["id"]


class TestUpgrade1SecurityBatch1(unittest.TestCase):
    # --- F8 & F19: Config, Secrets Redaction in repr(), Loopback URL, No Hardcoded Username ---
    def test_f8_config_repr_hides_env_secrets_and_ollama_loopback_only(self) -> None:
        cfg = load_config()
        secret_cfg = BBKConfig(
            project_root=cfg.project_root,
            settings=cfg.settings,
            brand=cfg.brand,
            env_overrides={"SUPER_SECRET_KEY": "TOP_SECRET_VALUE_999"},
        )
        self.assertNotIn("TOP_SECRET_VALUE_999", repr(secret_cfg))
        self.assertNotIn("SUPER_SECRET_KEY", repr(secret_cfg))

        # Loopback URLs allowed
        self.assertEqual(validate_loopback_url("http://127.0.0.1:11434/"), "http://127.0.0.1:11434")
        self.assertEqual(validate_loopback_url("http://localhost:11434"), "http://localhost:11434")
        self.assertEqual(validate_loopback_url("http://[::1]:11434"), "http://[::1]:11434")
        self.assertEqual(cfg.ollama_base_url, "http://127.0.0.1:11434")

        # Remote hosts, bad schemes, and embedded credentials MUST fail closed
        for bad_url in (
            "http://evil.example.com:11434",
            "https://192.168.1.50:11434",
            "file:///C:/Windows/System32",
            "http://user:pass@127.0.0.1:11434",
        ):
            with self.assertRaises(ValueError):
                validate_loopback_url(bad_url)

    def test_f19_settings_has_no_hardcoded_username_path_and_preserves_sample(self) -> None:
        raw_settings = (PROJECT_ROOT / "config" / "settings.json").read_text(encoding="utf-8")
        self.assertNotIn("C:\\Users\\", raw_settings)
        self.assertNotIn("code_root", raw_settings)

        cfg = load_config()
        self.assertTrue(cfg.project_root.exists())
        self.assertEqual(cfg.settings["human_approval"]["youtube_default_privacy"], "private")
        self.assertFalse(cfg.settings["human_approval"]["allow_auto_publish"])

        gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
        for protected in (".env", "secrets/", ".venv/", "*.db", "*.mp4"):
            self.assertIn(protected, gitignore)

        sample_dir = PROJECT_ROOT / "sample_video_01"
        for rel in (
            "script_kh.json",
            "generate_audio.py",
            "test_5s_stage.html",
            "render_test_5s.py",
            "verify_frames/frame_01_0p5s.png",
            "verify_frames/frame_02_2p5s.png",
            "verify_frames/frame_03_4p5s.png",
        ):
            self.assertTrue((sample_dir / rel).exists(), f"Missing preserved file: {rel}")

    # --- F2: Database Path Allowlist ---
    def test_f2_db_cli_path_allowlist_blocks_traversal_and_non_db(self) -> None:
        allowed_dir = Path(r"D:\BBK-Studio-Data\database")

        good = validate_db_path(r"D:\BBK-Studio-Data\database\bbk_studio.db", allowed_dir)
        self.assertEqual(good, Path(r"D:\BBK-Studio-Data\database\bbk_studio.db").resolve(strict=False))

        for bad_path in (
            r"D:\BBK-Studio-Data\database\..\evil.db",
            r"C:\Windows\Temp\evil.db",
            r"D:\BBK-Studio-Data\Video_Exports\bbk.db",
            r"D:\BBK-Studio-Data\database\bbk_studio.txt",
            ":memory:",
            "",
        ):
            with self.assertRaises(ValueError):
                validate_db_path(bad_path, allowed_dir)

    # --- Schema Structure, Atomicity & Idempotency ---
    def test_schema_13_tables_11_triggers_14_indexes_and_idempotency(self) -> None:
        conn = connect_db(":memory:")
        try:
            self.assertEqual(conn.execute("PRAGMA foreign_keys;").fetchone()[0], 1)
            self.assertEqual(run_migrations(conn), ["001_initial_schema.sql"])
            self.assertEqual(run_migrations(conn), [])

            self.assertEqual(len(list_tables(conn)), 13)
            self.assertEqual(len(list_triggers(conn)), 11)
            self.assertEqual(len(list_indexes(conn)), 14)
        finally:
            conn.close()

    def test_migration_transaction_atomicity_rolls_back_on_error(self) -> None:
        conn = _setup_memory_db()
        try:
            broken_sql = """
            CREATE TABLE temp_should_rollback (id INTEGER PRIMARY KEY);
            INSERT INTO non_existent_table_xyz VALUES (1);
            """
            with self.assertRaises(sqlite3.OperationalError):
                apply_sql_migration_atomically(conn, "002", "002_broken.sql", broken_sql)

            self.assertNotIn("temp_should_rollback", list_tables(conn))
            row = conn.execute(
                "SELECT version FROM schema_migrations WHERE version = '002';"
            ).fetchone()
            self.assertIsNone(row)
        finally:
            conn.close()

    # --- F16: Backup Integrity Verification (:memory:) ---
    def test_f16_wal_safe_sqlite_backup_and_integrity_check_in_memory(self) -> None:
        src = _setup_memory_db()
        dst = connect_db(":memory:")
        try:
            acct_id = _create_account(src, "bbk_main", "BBK Studio")
            _create_project(src, "sample_01_what_is_ai", account_id=acct_id)

            status = backup_connection(src, dst, verify_integrity=True)
            self.assertEqual(status, "ok")
            self.assertEqual(verify_connection_integrity(dst), "ok")
            self.assertEqual(list_tables(dst), list_tables(src))
            self.assertEqual(list_triggers(dst), list_triggers(src))
            self.assertEqual(list_indexes(dst), list_indexes(src))
            copied = dst.execute(
                "SELECT slug FROM projects WHERE slug='sample_01_what_is_ai';"
            ).fetchone()
            self.assertIsNotNone(copied)
        finally:
            dst.close()
            src.close()

    # --- Plaintext Token Blocking ---
    def test_plaintext_oauth_token_blocked_in_youtube_accounts(self) -> None:
        conn = _setup_memory_db()
        try:
            for bad_token in (
                "ya29.a0AfH6SMB_real_looking_token",
                "1//0gRefreshTokenExample",
                '{"access_token":"abc"}',
                "client_secret_xyz",
            ):
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute(
                        """
                        INSERT INTO youtube_accounts (account_label, channel_name, token_reference_key)
                        VALUES ('bad', 'Bad', ?);
                        """,
                        (bad_token,),
                    )
        finally:
            conn.close()

    # --- F4 & Mandatory Req #6: Approval Lock + Cannot Detach/Delete + Project Cascade ---
    def test_f4_cannot_detach_or_delete_approved_upload_and_cascade_protection(self) -> None:
        conn = _setup_memory_db()
        try:
            acct = _create_account(conn, "bbk_main", "BBK Studio")
            proj_pub = _create_project(conn, "proj_pub", account_id=acct)
            proj_draft = _create_project(conn, "proj_draft", account_id=acct)

            # Populate published project with approval + upload + audit log
            conn.execute(
                "INSERT INTO approvals (project_id, stage, decision, decided_at) VALUES (?, 'youtube_publish', 'approved', datetime('now'));",
                (proj_pub,),
            )
            app_pub = conn.execute("SELECT id FROM approvals WHERE project_id=?;", (proj_pub,)).fetchone()["id"]

            conn.execute(
                """
                INSERT INTO youtube_uploads (
                    project_id, youtube_account_id, approval_id, idempotency_key,
                    privacy_status, upload_status
                ) VALUES (?, ?, ?, 'idem-pub-001', 'public', 'published');
                """,
                (proj_pub, acct, app_pub),
            )
            up_pub = conn.execute("SELECT id FROM youtube_uploads WHERE project_id=?;", (proj_pub,)).fetchone()["id"]

            # F4: Attempting to detach approval_id by reverting to private MUST FAIL!
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    UPDATE youtube_uploads
                    SET approval_id = NULL, privacy_status = 'private', upload_status = 'uploaded_private'
                    WHERE id = ?;
                    """,
                    (up_pub,),
                )

            # F4: Attempting to delete the approved youtube_uploads row directly MUST FAIL!
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM youtube_uploads WHERE id = ?;", (up_pub,))

            # Mandatory Req #6 (Case B): Hard-deleting a project that has an approved upload MUST FAIL!
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM projects WHERE id = ?;", (proj_pub,))

            # Referenced approval remains locked against modification & deletion
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE approvals SET decision='rejected' WHERE id=?;", (app_pub,))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM approvals WHERE id=?;", (app_pub,))

            # Archiving the published project succeeds cleanly
            conn.execute("UPDATE projects SET status='archived' WHERE id=?;", (proj_pub,))
            self.assertEqual(
                conn.execute("SELECT status FROM projects WHERE id=?;", (proj_pub,)).fetchone()["status"],
                "archived",
            )

            # Mandatory Req #6 (Case A): Deleting a DRAFT project (no approved uploads) cascades cleanly
            # while preserving audit_logs immutably with its original historical project_id!
            conn.execute(
                "INSERT INTO scenes (project_id, scene_number, scene_key, narration_kh) VALUES (?, 1, 'intro', 'សួស្តី');",
                (proj_draft,),
            )
            conn.execute(
                "INSERT INTO approvals (project_id, stage, decision) VALUES (?, 'script', 'pending');",
                (proj_draft,),
            )
            conn.execute(
                "INSERT INTO audit_logs (project_id, module, action, details_json) VALUES (?, 'core', 'draft_created', '{\"ok\":true}');",
                (proj_draft,),
            )
            conn.execute("DELETE FROM projects WHERE id = ?;", (proj_draft,))

            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM scenes WHERE project_id=?;", (proj_draft,)).fetchone()[0],
                0,
            )
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM approvals WHERE project_id=?;", (proj_draft,)).fetchone()[0],
                0,
            )
            preserved_log = conn.execute(
                "SELECT project_id, action FROM audit_logs WHERE action='draft_created';"
            ).fetchone()
            self.assertIsNotNone(preserved_log)
            self.assertEqual(preserved_log["project_id"], proj_draft)

            # Audit log INSERT with nonexistent project_id MUST still be rejected
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO audit_logs (project_id, module, action, details_json) VALUES (999999, 'core', 'bogus', '{}');"
                )
        finally:
            conn.close()

    # --- F15: Expanded Audit Log Secret Blocking (with No False Positive on authorization_status) ---
    def test_f15_audit_logs_blocks_expanded_secrets_and_allows_revoked_status(self) -> None:
        conn = _setup_memory_db()
        try:
            for bad_json in (
                '{"access_token":"xyz"}',
                '{"refresh_token":"1//abc"}',
                '{"token":"ya29.12345"}',
                '{"google_key":"AIzaSyDummyKey12345"}',
                '{"openai":"sk-proj-12345"}',
                '{"github":"ghp_1234567890"}',
                '{"header":"Bearer mysecret"}',
                '{"api_key":"123"}',
                '{"password":"secret"}',
                '{"private_key":"abc"}',
                '{"pem":"-----BEGIN PRIVATE KEY-----"}',
            ):
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute(
                        "INSERT INTO audit_logs (module, action, details_json) VALUES ('auth', 'x', ?);",
                        (bad_json,),
                    )

            # Legitimate security event mentioning authorization_status MUST succeed!
            conn.execute(
                """
                INSERT INTO audit_logs (module, action, details_json)
                VALUES ('youtube_accounts', 'consent_revoked', '{"authorization_status":"revoked","explicit_user_consent":0}');
                """
            )
            log_id = conn.execute("SELECT id FROM audit_logs;").fetchone()["id"]
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE audit_logs SET action='hack' WHERE id=?;", (log_id,))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM audit_logs WHERE id=?;", (log_id,))
        finally:
            conn.close()

    # --- F18 & Mandatory Req #1: Duplicate Uploads & Uncertain Upload Reconciliation ---
    def test_f18_duplicate_active_upload_and_uncertain_upload_blocks_retry(self) -> None:
        conn = _setup_memory_db()
        try:
            acct = _create_account(conn, "bbk_main", "BBK Studio")
            proj = _create_project(conn, "proj_dup", account_id=acct)

            # Start upload #1
            conn.execute(
                """
                INSERT INTO youtube_uploads (
                    project_id, youtube_account_id, idempotency_key, upload_status
                ) VALUES (?, ?, 'idem-001', 'uploading');
                """,
                (proj, acct),
            )
            up1 = conn.execute("SELECT id FROM youtube_uploads;").fetchone()["id"]

            # Duplicate active upload for same (project, account) MUST FAIL!
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    INSERT INTO youtube_uploads (
                        project_id, youtube_account_id, idempotency_key, upload_status
                    ) VALUES (?, ?, 'idem-002', 'ready_private');
                    """,
                    (proj, acct),
                )

            # Network drops mid-upload -> mark as 'uncertain_needs_verification'
            conn.execute(
                "UPDATE youtube_uploads SET upload_status='uncertain_needs_verification' WHERE id=?;",
                (up1,),
            )

            # Mandatory Req #1: Retrying BEFORE verifying actual YouTube state MUST STILL FAIL!
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    INSERT INTO youtube_uploads (
                        project_id, youtube_account_id, idempotency_key, upload_status
                    ) VALUES (?, ?, 'idem-003', 'ready_private');
                    """,
                    (proj, acct),
                )

            # After verifying YouTube has NO video -> transition upload #1 to 'failed'
            conn.execute("UPDATE youtube_uploads SET upload_status='failed' WHERE id=?;", (up1,))

            # Reusing old idempotency_key MUST STILL FAIL!
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    INSERT INTO youtube_uploads (
                        project_id, youtube_account_id, idempotency_key, upload_status
                    ) VALUES (?, ?, 'idem-001', 'ready_private');
                    """,
                    (proj, acct),
                )

            # Clean retry with a fresh idempotency_key now succeeds!
            conn.execute(
                """
                INSERT INTO youtube_uploads (
                    project_id, youtube_account_id, idempotency_key, upload_status
                ) VALUES (?, ?, 'idem-004', 'ready_private');
                """,
                (proj, acct),
            )
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM youtube_uploads WHERE project_id=?;", (proj,)).fetchone()[0],
                2,
            )
        finally:
            conn.close()

    # --- F18 & Mandatory Req #2: Single Running Render Lock & Safe Stale-Job Recovery ---
    def test_f18_single_running_render_lock_and_safe_stale_job_recovery(self) -> None:
        conn = _setup_memory_db()
        try:
            proj = _create_project(conn, "proj_render")
            now = datetime(2026, 12, 19, 16, 0, 0, tzinfo=timezone.utc)
            old_hb = (now - timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S")
            fresh_hb = (now - timedelta(seconds=30)).strftime("%Y-%m-%d %H:%M:%S")

            # Insert running render job #1
            conn.execute(
                """
                INSERT INTO render_jobs (project_id, job_type, status, worker_pid, heartbeat_at, started_at)
                VALUES (?, 'full_video', 'running', 4242, ?, ?);
                """,
                (proj, old_hb, old_hb),
            )
            job1 = conn.execute("SELECT id FROM render_jobs;").fetchone()["id"]

            # Second simultaneous 'running' render job MUST FAIL!
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    INSERT INTO render_jobs (project_id, job_type, status, worker_pid, heartbeat_at)
                    VALUES (?, 'test_5s', 'running', 5555, ?);
                    """,
                    (proj, fresh_hb),
                )

            # Mandatory Req #2A: Active PID alive -> MUST REFUSE to unlock even if heartbeat looks old!
            res_alive = recover_stale_render_job(
                conn, job1, is_pid_alive=lambda pid: pid == 4242, stale_after_seconds=300, now_utc=now
            )
            self.assertFalse(res_alive["recovered"])
            self.assertEqual(res_alive["reason"], "worker_pid_alive")
            self.assertEqual(
                conn.execute("SELECT status FROM render_jobs WHERE id=?;", (job1,)).fetchone()["status"],
                "running",
            )

            # Mandatory Req #2B: Fresh heartbeat -> MUST REFUSE to unlock even if PID check returns False!
            conn.execute("UPDATE render_jobs SET heartbeat_at=? WHERE id=?;", (fresh_hb, job1))
            res_fresh = recover_stale_render_job(
                conn, job1, is_pid_alive=lambda _pid: False, stale_after_seconds=300, now_utc=now
            )
            self.assertFalse(res_fresh["recovered"])
            self.assertEqual(res_fresh["reason"], "heartbeat_not_stale")

            # Mandatory Req #2C: Worker PID verified DEAD AND heartbeat stale -> safely recovers + writes audit log!
            conn.execute("UPDATE render_jobs SET heartbeat_at=? WHERE id=?;", (old_hb, job1))
            res_dead = recover_stale_render_job(
                conn, job1, is_pid_alive=lambda _pid: False, stale_after_seconds=300, now_utc=now
            )
            self.assertTrue(res_dead["recovered"])
            self.assertEqual(
                conn.execute("SELECT status FROM render_jobs WHERE id=?;", (job1,)).fetchone()["status"],
                "failed",
            )
            audit = conn.execute(
                "SELECT action FROM audit_logs WHERE action='stale_job_recovered';"
            ).fetchone()
            self.assertIsNotNone(audit)

            # Now a new render job can start cleanly!
            conn.execute(
                """
                INSERT INTO render_jobs (project_id, job_type, status, worker_pid, heartbeat_at)
                VALUES (?, 'full_video', 'running', 7777, ?);
                """,
                (proj, fresh_hb),
            )
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM render_jobs WHERE status='running';").fetchone()[0],
                1,
            )
        finally:
            conn.close()

    # --- Existing Security Checks Regression Suite ---
    def test_mismatched_project_approval_account_consent_and_update_bypass_still_blocked(self) -> None:
        conn = _setup_memory_db()
        try:
            acct_a = _create_account(conn, "bbk_a", "BBK A")
            acct_b = _create_account(conn, "bbk_b", "BBK B")
            acct_nc = _create_account(conn, "no_c", "No Consent", status="authorized", consent=0)
            acct_rv = _create_account(conn, "rev", "Revoked", status="revoked", consent=1)

            proj_a = _create_project(conn, "proj_a", account_id=acct_a)
            proj_b = _create_project(conn, "proj_b", account_id=acct_a)
            proj_nc = _create_project(conn, "proj_nc", account_id=acct_nc)
            proj_rv = _create_project(conn, "proj_rv", account_id=acct_rv)

            conn.execute(
                "INSERT INTO approvals (project_id, stage, decision, decided_at) VALUES (?, 'youtube_publish', 'approved', datetime('now'));",
                (proj_a,),
            )
            app_a = conn.execute("SELECT id FROM approvals WHERE project_id=?;", (proj_a,)).fetchone()["id"]

            # Mismatched project approval blocked
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO youtube_uploads (project_id, youtube_account_id, approval_id, privacy_status, upload_status) VALUES (?, ?, ?, 'public', 'published');",
                    (proj_b, acct_a, app_a),
                )

            # Mismatched account blocked
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO youtube_uploads (project_id, youtube_account_id, upload_status) VALUES (?, ?, 'ready_private');",
                    (proj_a, acct_b),
                )

            # Missing consent & revoked account blocked
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO youtube_uploads (project_id, youtube_account_id, upload_status) VALUES (?, ?, 'ready_private');",
                    (proj_nc, acct_nc),
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO youtube_uploads (project_id, youtube_account_id, upload_status) VALUES (?, ?, 'ready_private');",
                    (proj_rv, acct_rv),
                )

            # UPDATE bypasses blocked
            conn.execute(
                "INSERT INTO youtube_uploads (project_id, youtube_account_id, upload_status) VALUES (?, ?, 'uploaded_private');",
                (proj_b, acct_a),
            )
            up_b = conn.execute("SELECT id FROM youtube_uploads WHERE project_id=?;", (proj_b,)).fetchone()["id"]
            for sql in (
                "UPDATE youtube_uploads SET privacy_status='public' WHERE id=?;",
                "UPDATE youtube_uploads SET privacy_status='unlisted' WHERE id=?;",
                "UPDATE youtube_uploads SET upload_status='scheduled' WHERE id=?;",
                "UPDATE youtube_uploads SET upload_status='published' WHERE id=?;",
            ):
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute(sql, (up_b,))
        finally:
            conn.close()

    def test_branding_compatibility_and_revocation_allowed_with_scheduled_upload(self) -> None:
        conn = _setup_memory_db()
        try:
            acct_a = _create_account(conn, "bbk_a", "BBK A")
            acct_b = _create_account(conn, "bbk_b", "BBK B")

            conn.execute("INSERT INTO channel_branding (brand_name) VALUES ('Shared BBK');")
            shared_b = conn.execute("SELECT id FROM channel_branding WHERE brand_name='Shared BBK';").fetchone()["id"]
            conn.execute(
                "INSERT INTO channel_branding (youtube_account_id, brand_name) VALUES (?, 'Only B');",
                (acct_b,),
            )
            only_b = conn.execute("SELECT id FROM channel_branding WHERE brand_name='Only B';").fetchone()["id"]

            proj_a = _create_project(conn, "proj_a", account_id=acct_a, branding_id=shared_b)
            with self.assertRaises(sqlite3.IntegrityError):
                _create_project(conn, "proj_bad", account_id=acct_a, branding_id=only_b)

            # Scheduled upload + user revocation MUST always be allowed
            conn.execute(
                "INSERT INTO approvals (project_id, stage, decision, decided_at) VALUES (?, 'youtube_publish', 'approved', datetime('now'));",
                (proj_a,),
            )
            app_a = conn.execute("SELECT id FROM approvals;").fetchone()["id"]
            conn.execute(
                "INSERT INTO youtube_uploads (project_id, youtube_account_id, approval_id, privacy_status, upload_status) VALUES (?, ?, ?, 'private', 'scheduled');",
                (proj_a, acct_a, app_a),
            )
            up_a = conn.execute("SELECT id FROM youtube_uploads;").fetchone()["id"]

            conn.execute(
                "UPDATE youtube_accounts SET authorization_status='revoked', explicit_user_consent=0, token_reference_key='' WHERE id=?;",
                (acct_a,),
            )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "UPDATE youtube_uploads SET privacy_status='public', upload_status='published' WHERE id=?;",
                    (up_a,),
                )
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
