# CHANGELOG — កំណត់ត្រាការផ្លាស់ប្តូរគម្រោង

## [0.2.0-substep-b-db-init] - 2026-12-20
### Production Database Initialized (Owner Approved)
* បង្កើត `D:\BBK-Studio-Data\database\bbk_studio.db` តាម `python -m src.core.database --apply` (13 Tables, 11 Triggers, 14 Indexes, WAL Mode, `integrity_check = ok`)
* ចុះបញ្ជី `BBK Studio Official` branding + គម្រោងគំរូ `sample_01_what_is_ai` (4 scenes, 8 verified media_assets, 1 audit log)
* ផ្ទៀងផ្ទាត់ SQLite Online Backup API ពិតប្រាកដលើ Drive `D:\` ទៅ `bbk_studio_backup_20261220_054818_879614.db` + `.db.sha256`

## [0.1.2-security-batch2] - 2026-12-20
### Added (Security Batch 2 — HIGH Security Controls)
* បង្កើត `src/core/security.py`៖ `safe_resolve_under` (Path Traversal Guard), `redact_secrets` & `redact_mapping`, `assert_not_voice_private_path` & `validate_outbound_text_payload`, `run_ffmpeg_safe` (strict `shell=False`, protocol/flag/non-FFmpeg binary blocking, timeout), `sanitize_html_text`, `sanitize_svg_fragment` (XXE/XSS/SSRF allowlist), `sanitize_prompt_input`, `build_stage_csp_meta`, `is_allowed_playwright_url` & `install_playwright_network_guard`, និង `validate_asset_license`
* បង្កើត `src/core/audit.py`៖ `record_audit_event` & `query_audit_logs` (Append-only, Secret-redacted, Parameterized SQL)
* បង្កើត `tests/test_security_batch2.py` (8 Isolated Security Test Suites; សរុបទាំង Batch 1+2 = 21/21 PASSED)

## [0.1.1-security-batch1] - 2026-12-19
### Security Hardening (Batch 1: F2, F4, F8, F15, F16, F18, F19)
* **F2:** បន្ថែម `validate_db_path()` ក្នុង `src/core/database.py` (Fail-closed លើ Path Traversal & ក្រៅ `<BBK_DATA_ROOT>\database\`)
* **F4 & Req #6:** ពង្រឹង `trg_youtube_uploads_security_update` រារាំងការផ្តាច់ `approval_id`, បន្ថែម `trg_youtube_uploads_protect_approved_delete`, និងបន្ថែម `trg_audit_logs_validate_project_insert` ដើម្បីឱ្យ Draft Project Cascade ស្អាត ខណៈ `audit_logs` រក្សាភាព Immutable ១០០%
* **F8:** ដាក់ `field(repr=False)` លើ `BBKConfig.env_overrides` និងបន្ថែម `validate_loopback_url()` សម្រាប់ `OLLAMA_BASE_URL`
* **F15:** ពង្រីក `audit_logs.details_json` Secret Check (រារាំង `AIza`, `sk-`, `ghp_`, `bearer `, `api_key`, `password`, `private_key` ដោយមិនប៉ះពាល់ `authorization_status`)
* **F16:** បន្ថែម `verify_connection_integrity()` (`PRAGMA integrity_check`), Microsecond Collision-safe Backup Filename, និង SHA-256 sidecar
* **F18 & Req #1–#2:** បន្ថែម `idempotency_key`, ស្ថានភាព `'uncertain_needs_verification'`, `idx_youtube_uploads_one_active_per_project`, `idx_render_jobs_single_running`, និង `recover_stale_render_job()` ដែលមិនដោះសោ Worker PID ដែលនៅរស់ឡើយ
* **F19:** ដក Hardcoded Windows Username Path (`code_root`) ចេញពី `config/settings.json`

## [0.1.0-foundation] - 2026-12-19
### Added (Upgrade 1 — Substep A)
* បង្កើត Backup ឯកសារដើមទៅ `D:\BBK-Studio-Data\backups\backup_2026-12-19_pre_upgrade1\`
* ចាប់ផ្តើម Git Repository ក្នុងម៉ាស៊ីនផ្ទាល់ (`git init`) ដោយមិនប៉ះពាល់ឯកសារចាស់
* បង្កើត `.gitignore`, `.env.example`, `requirements.txt`
* បង្កើត `config/settings.json` និង `config/brand_identity.json`
* បង្កើត `src/core/config.py`, `src/core/database.py`, និង `src/core/migrations/001_initial_schema.sql` (មិនទាន់បង្កើត DB ពិតទេ — រង់ចាំការអនុម័ត Substep B)
* បង្កើត Unit Tests សុវត្ថិភាព (`tests/test_upgrade1_foundation.py`) និងឯកសារ Documentation ទាំង ១០ ជាភាសាខ្មែរ។

## [0.0.1-prototype] - 2026-12-19
### Added
* បង្កើតគំរូ `sample_video_01/` (សំឡេងខ្មែរ 4 ឈុត + `.srt` + វីដេអូតេស្ត Stickman 5 វិនាទី 1080p 30fps)។
