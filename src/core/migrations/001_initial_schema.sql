-- ============================================================================
-- BBK Studio AI Video Production System
-- Migration 001: Initial SQLite Schema (Security-Hardened — 13 Tables)
-- Target path (ONLY after user approval): D:\BBK-Studio-Data\database\bbk_studio.db
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. schema_migrations: Tracks applied SQL migration files cleanly
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS schema_migrations (
    version      TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    applied_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ----------------------------------------------------------------------------
-- 2. youtube_accounts: Explicitly authorized YouTube channels (NO plaintext tokens!)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS youtube_accounts (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    account_label         TEXT NOT NULL UNIQUE,
    channel_id            TEXT UNIQUE,
    channel_name          TEXT NOT NULL,
    channel_handle        TEXT NOT NULL DEFAULT '',
    authorization_status  TEXT NOT NULL DEFAULT 'not_authorized'
                          CHECK (authorization_status IN (
                              'not_authorized', 'authorized', 'revoked', 'expired'
                          )),
    oauth_scope_summary   TEXT NOT NULL DEFAULT '',
    token_storage_mode    TEXT NOT NULL DEFAULT 'dpapi_file_ref'
                          CHECK (token_storage_mode IN (
                              'dpapi_file_ref', 'keyring_ref', 'encrypted_vault_ref'
                          )),
    token_reference_key   TEXT NOT NULL DEFAULT ''
                          CHECK (
                              instr(lower(token_reference_key), 'ya29.') = 0
                              AND instr(lower(token_reference_key), '1//') = 0
                              AND instr(lower(token_reference_key), 'access_token') = 0
                              AND instr(lower(token_reference_key), 'refresh_token') = 0
                              AND instr(lower(token_reference_key), 'client_secret') = 0
                          ),
    explicit_user_consent INTEGER NOT NULL DEFAULT 0
                          CHECK (explicit_user_consent IN (0, 1)),
    consent_recorded_at   TEXT,
    is_default            INTEGER NOT NULL DEFAULT 0
                          CHECK (is_default IN (0, 1)),
    created_at            TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at            TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ----------------------------------------------------------------------------
-- 3. channel_branding: Reusable channel identity, visual style & subtitle rules
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS channel_branding (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    youtube_account_id      INTEGER UNIQUE,
    brand_name              TEXT NOT NULL UNIQUE,
    logo_path               TEXT NOT NULL DEFAULT '',
    watermark_path          TEXT NOT NULL DEFAULT '',
    watermark_position      TEXT NOT NULL DEFAULT 'bottom_right'
                            CHECK (watermark_position IN (
                                'top_left', 'top_right', 'bottom_left', 'bottom_right', 'none'
                            )),
    colors_json             TEXT NOT NULL DEFAULT '{}',
    fonts_json              TEXT NOT NULL DEFAULT '{}',
    intro_template_path     TEXT NOT NULL DEFAULT '',
    outro_template_path     TEXT NOT NULL DEFAULT '',
    thumbnail_template_path TEXT NOT NULL DEFAULT '',
    subtitle_style_json     TEXT NOT NULL DEFAULT '{}',
    is_active               INTEGER NOT NULL DEFAULT 1
                            CHECK (is_active IN (0, 1)),
    created_at              TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at              TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (youtube_account_id) REFERENCES youtube_accounts(id) ON DELETE SET NULL
);

-- ----------------------------------------------------------------------------
-- 4. projects: Master video projects (linked to YouTube account & branding)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS projects (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    slug                TEXT NOT NULL UNIQUE,
    title_kh            TEXT NOT NULL,
    title_en            TEXT NOT NULL DEFAULT '',
    category            TEXT NOT NULL DEFAULT 'IT & AI',
    target_duration_sec INTEGER NOT NULL DEFAULT 720
                        CHECK (target_duration_sec > 0),
    status              TEXT NOT NULL DEFAULT 'draft'
                        CHECK (status IN (
                            'draft', 'researching', 'script_review',
                            'producing_assets', 'rendering', 'final_review',
                            'approved_for_upload', 'uploaded_private',
                            'scheduled', 'published', 'archived'
                        )),
    voice_engine        TEXT NOT NULL DEFAULT 'edge_tts'
                        CHECK (voice_engine IN ('edge_tts', 'local_recording', 'voxpocket')),
    youtube_account_id  INTEGER,
    branding_id         INTEGER,
    data_dir            TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at          TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (youtube_account_id) REFERENCES youtube_accounts(id) ON DELETE SET NULL,
    FOREIGN KEY (branding_id)        REFERENCES channel_branding(id) ON DELETE SET NULL
);

-- ----------------------------------------------------------------------------
-- 5. research_notes: Module A topic research and verified sources
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS research_notes (
    id                       INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id               INTEGER NOT NULL,
    topic_summary_kh         TEXT NOT NULL,
    target_audience_kh       TEXT NOT NULL DEFAULT '',
    learning_objectives_json TEXT NOT NULL DEFAULT '[]',
    sources_json             TEXT NOT NULL DEFAULT '[]',
    recommended_duration_sec INTEGER NOT NULL DEFAULT 720,
    created_at               TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 6. scripts: Module B versioned Khmer narration scripts
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scripts (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id             INTEGER NOT NULL,
    version                INTEGER NOT NULL DEFAULT 1,
    full_text_kh           TEXT NOT NULL,
    word_count             INTEGER NOT NULL DEFAULT 0,
    estimated_duration_sec REAL NOT NULL DEFAULT 0.0,
    vocabulary_json        TEXT NOT NULL DEFAULT '[]',
    model_used             TEXT NOT NULL DEFAULT 'manual',
    status                 TEXT NOT NULL DEFAULT 'draft'
                           CHECK (status IN ('draft', 'in_review', 'approved', 'superseded')),
    created_at             TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (project_id, version),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 7. scenes: Module B & D scene-by-scene visual plan & measured audio timing
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scenes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id          INTEGER NOT NULL,
    script_id           INTEGER,
    scene_number        INTEGER NOT NULL,
    scene_key           TEXT NOT NULL,
    scene_type          TEXT NOT NULL DEFAULT 'explainer',
    title_kh            TEXT NOT NULL DEFAULT '',
    narration_kh        TEXT NOT NULL,
    visual_spec_json    TEXT NOT NULL DEFAULT '{}',
    transition_type     TEXT NOT NULL DEFAULT 'smooth_fade',
    audio_path          TEXT NOT NULL DEFAULT '',
    audio_duration_sec  REAL NOT NULL DEFAULT 0.0,
    timeline_start_sec  REAL NOT NULL DEFAULT 0.0,
    timeline_end_sec    REAL NOT NULL DEFAULT 0.0,
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (project_id, scene_number),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (script_id)  REFERENCES scripts(id)  ON DELETE SET NULL
);

-- ----------------------------------------------------------------------------
-- 8. media_assets: Tracks audio, subtitles, SVG/PNG visuals, thumbnails, MP4s
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS media_assets (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id       INTEGER NOT NULL,
    scene_id         INTEGER,
    asset_type       TEXT NOT NULL
                     CHECK (asset_type IN (
                         'voice_segment', 'voice_combined', 'voice_reference',
                         'music_licensed', 'subtitle_srt', 'subtitle_ass',
                         'timing_manifest', 'visual_svg', 'visual_png',
                         'thumbnail_png', 'video_test_mp4', 'video_final_mp4'
                     )),
    file_path        TEXT NOT NULL,
    file_size_bytes  INTEGER NOT NULL DEFAULT 0,
    sha256           TEXT NOT NULL DEFAULT '',
    license_info     TEXT NOT NULL DEFAULT 'original_bbk_studio',
    created_at       TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (scene_id)   REFERENCES scenes(id)   ON DELETE SET NULL
);

-- ----------------------------------------------------------------------------
-- 9. approvals: Human-in-the-loop quality control and publishing gates
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS approvals (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      INTEGER NOT NULL,
    stage           TEXT NOT NULL
                    CHECK (stage IN (
                        'topic', 'script', 'voice', 'visuals',
                        'final_video', 'youtube_publish'
                    )),
    decision        TEXT NOT NULL DEFAULT 'pending'
                    CHECK (decision IN ('pending', 'approved', 'rejected', 'revision_requested')),
    reviewer_notes  TEXT NOT NULL DEFAULT '',
    decided_at      TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 10. render_jobs: FFmpeg & Edge render execution logs and performance metrics
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS render_jobs (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id           INTEGER NOT NULL,
    job_type             TEXT NOT NULL DEFAULT 'full_video'
                         CHECK (job_type IN ('test_5s', 'scene_clip', 'full_video', 'thumbnail')),
    resolution           TEXT NOT NULL DEFAULT '1920x1080',
    fps                  INTEGER NOT NULL DEFAULT 30,
    total_frames         INTEGER NOT NULL DEFAULT 0,
    output_path          TEXT NOT NULL DEFAULT '',
    status               TEXT NOT NULL DEFAULT 'queued'
                         CHECK (status IN ('queued', 'running', 'completed', 'failed')),
    worker_pid           INTEGER,
    heartbeat_at         TEXT,
    render_duration_sec  REAL NOT NULL DEFAULT 0.0,
    error_message        TEXT NOT NULL DEFAULT '',
    started_at           TEXT,
    finished_at          TEXT,
    created_at           TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 11. youtube_uploads: SEO metadata & upload state (PRIVATE by default!)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS youtube_uploads (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id           INTEGER NOT NULL,
    youtube_account_id   INTEGER,
    approval_id          INTEGER,
    idempotency_key      TEXT UNIQUE,
    youtube_video_id     TEXT NOT NULL DEFAULT '',
    title_kh             TEXT NOT NULL DEFAULT '',
    description_kh       TEXT NOT NULL DEFAULT '',
    tags_json            TEXT NOT NULL DEFAULT '[]',
    chapters_json        TEXT NOT NULL DEFAULT '[]',
    pinned_comment_kh    TEXT NOT NULL DEFAULT '',
    thumbnail_path       TEXT NOT NULL DEFAULT '',
    privacy_status       TEXT NOT NULL DEFAULT 'private'
                         CHECK (privacy_status IN ('private', 'unlisted', 'public')),
    scheduled_publish_at TEXT,
    upload_status        TEXT NOT NULL DEFAULT 'not_uploaded'
                         CHECK (upload_status IN (
                             'not_uploaded', 'ready_private', 'uploading',
                             'uncertain_needs_verification', 'uploaded_private',
                             'scheduled', 'published', 'failed'
                         )),
    video_url            TEXT NOT NULL DEFAULT '',
    created_at           TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at           TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (
        upload_status IN ('not_uploaded', 'failed')
        OR youtube_account_id IS NOT NULL
    ),
    FOREIGN KEY (project_id)         REFERENCES projects(id)         ON DELETE CASCADE,
    FOREIGN KEY (youtube_account_id) REFERENCES youtube_accounts(id) ON DELETE RESTRICT,
    FOREIGN KEY (approval_id)        REFERENCES approvals(id)        ON DELETE RESTRICT
);

-- ----------------------------------------------------------------------------
-- 12. analytics_snapshots: Real YouTube Analytics snapshots & Khmer reports
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analytics_snapshots (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id            INTEGER NOT NULL,
    youtube_account_id    INTEGER,
    youtube_video_id      TEXT NOT NULL,
    snapshot_date         TEXT NOT NULL,
    views                 INTEGER NOT NULL DEFAULT 0,
    watch_time_minutes    REAL NOT NULL DEFAULT 0.0,
    avg_view_duration_sec REAL NOT NULL DEFAULT 0.0,
    impressions           INTEGER NOT NULL DEFAULT 0,
    ctr_percent           REAL NOT NULL DEFAULT 0.0,
    subscribers_gained    INTEGER NOT NULL DEFAULT 0,
    report_kh             TEXT NOT NULL DEFAULT '',
    created_at            TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (youtube_video_id, snapshot_date),
    FOREIGN KEY (project_id)         REFERENCES projects(id)         ON DELETE CASCADE,
    FOREIGN KEY (youtube_account_id) REFERENCES youtube_accounts(id) ON DELETE SET NULL
);

-- ----------------------------------------------------------------------------
-- 13. audit_logs: Append-only operational audit trail (blocks secrets/tokens!)
-- Historical project_id is validated on INSERT (trigger) and preserved immutably
-- even if an unapproved draft project is later deleted.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_logs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id   INTEGER,
    module       TEXT NOT NULL,
    action       TEXT NOT NULL,
    level        TEXT NOT NULL DEFAULT 'INFO'
                 CHECK (level IN ('DEBUG', 'INFO', 'WARNING', 'ERROR')),
    details_json TEXT NOT NULL DEFAULT '{}'
                 CHECK (
                     instr(lower(details_json), 'ya29.') = 0
                     AND instr(lower(details_json), '1//') = 0
                     AND instr(lower(details_json), 'access_token') = 0
                     AND instr(lower(details_json), 'refresh_token') = 0
                     AND instr(lower(details_json), 'client_secret') = 0
                     AND instr(lower(details_json), 'api_key') = 0
                     AND instr(lower(details_json), 'apikey') = 0
                     AND instr(lower(details_json), 'bearer ') = 0
                     AND instr(lower(details_json), 'password') = 0
                     AND instr(lower(details_json), 'passwd') = 0
                     AND instr(lower(details_json), 'private_key') = 0
                     AND instr(lower(details_json), 'secret_key') = 0
                     AND instr(lower(details_json), 'sk-') = 0
                     AND instr(lower(details_json), 'ghp_') = 0
                     AND instr(lower(details_json), '-----begin') = 0
                     AND instr(details_json, 'AIza') = 0
                 ),
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================================
-- SECURITY, BRANDING COMPATIBILITY & HUMAN-APPROVAL TRIGGERS (11 TRIGGERS)
-- ============================================================================

-- Trigger 1: Enforce youtube_uploads security on INSERT
-- Checks:
--   (a) If youtube_account_id is set or upload is active, it MUST match projects.youtube_account_id
--   (b) Any active upload/publish MUST use an authorized YouTube account with explicit_user_consent = 1
--   (c) Any non-private privacy ('public','unlisted') OR publish/schedule status ('scheduled','published')
--       MUST reference an approval belonging to the SAME project with stage='youtube_publish' AND decision='approved'
CREATE TRIGGER IF NOT EXISTS trg_youtube_uploads_security_insert
BEFORE INSERT ON youtube_uploads
BEGIN
    SELECT CASE
        WHEN NEW.youtube_account_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM projects
            WHERE id = NEW.project_id
              AND youtube_account_id IS NOT NULL
              AND youtube_account_id = NEW.youtube_account_id
        ) THEN
            RAISE(ABORT, 'Upload blocked: youtube_account_id must match the project selected YouTube account')
        WHEN (
            NEW.upload_status NOT IN ('not_uploaded', 'failed')
            OR NEW.privacy_status IN ('public', 'unlisted')
        ) AND (
            NEW.youtube_account_id IS NULL
            OR NOT EXISTS (
                SELECT 1 FROM youtube_accounts
                WHERE id = NEW.youtube_account_id
                  AND authorization_status = 'authorized'
                  AND explicit_user_consent = 1
            )
        ) THEN
            RAISE(ABORT, 'Upload blocked: requires an explicitly consented and authorized YouTube account')
        WHEN (
            NEW.privacy_status IN ('public', 'unlisted')
            OR NEW.upload_status IN ('scheduled', 'published')
        ) AND (
            NEW.approval_id IS NULL
            OR NOT EXISTS (
                SELECT 1 FROM approvals
                WHERE id = NEW.approval_id
                  AND project_id = NEW.project_id
                  AND stage = 'youtube_publish'
                  AND decision = 'approved'
            )
        ) THEN
            RAISE(ABORT, 'Publish blocked: requires an approved youtube_publish approval belonging to the same project')
    END;
END;

-- Trigger 2: Enforce identical youtube_uploads security on UPDATE (prevents any UPDATE or detach bypass!)
CREATE TRIGGER IF NOT EXISTS trg_youtube_uploads_security_update
BEFORE UPDATE ON youtube_uploads
BEGIN
    SELECT CASE
        WHEN OLD.approval_id IS NOT NULL
             AND (NEW.approval_id IS NULL OR NEW.approval_id != OLD.approval_id) THEN
            RAISE(ABORT, 'Upload update blocked: cannot detach or replace an existing approval_id')
        WHEN NEW.youtube_account_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM projects
            WHERE id = NEW.project_id
              AND youtube_account_id IS NOT NULL
              AND youtube_account_id = NEW.youtube_account_id
        ) THEN
            RAISE(ABORT, 'Upload blocked: youtube_account_id must match the project selected YouTube account')
        WHEN (
            NEW.upload_status NOT IN ('not_uploaded', 'failed')
            OR NEW.privacy_status IN ('public', 'unlisted')
        ) AND (
            NEW.youtube_account_id IS NULL
            OR NOT EXISTS (
                SELECT 1 FROM youtube_accounts
                WHERE id = NEW.youtube_account_id
                  AND authorization_status = 'authorized'
                  AND explicit_user_consent = 1
            )
        ) THEN
            RAISE(ABORT, 'Upload blocked: requires an explicitly consented and authorized YouTube account')
        WHEN (
            NEW.privacy_status IN ('public', 'unlisted')
            OR NEW.upload_status IN ('scheduled', 'published')
        ) AND (
            NEW.approval_id IS NULL
            OR NOT EXISTS (
                SELECT 1 FROM approvals
                WHERE id = NEW.approval_id
                  AND project_id = NEW.project_id
                  AND stage = 'youtube_publish'
                  AND decision = 'approved'
            )
        ) THEN
            RAISE(ABORT, 'Publish blocked: requires an approved youtube_publish approval belonging to the same project')
    END;
END;

-- Trigger 3: Protect approved youtube_uploads rows from deletion (also prevents cascade wipe of publish history!)
CREATE TRIGGER IF NOT EXISTS trg_youtube_uploads_protect_approved_delete
BEFORE DELETE ON youtube_uploads
WHEN OLD.approval_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'Upload delete blocked: cannot delete a youtube_uploads record linked to an approval (archive project instead)');
END;

-- Trigger 3: Ensure project branding is compatible with project's YouTube account on INSERT
-- Compatible if branding is shared (channel_branding.youtube_account_id IS NULL)
-- OR matches projects.youtube_account_id.
CREATE TRIGGER IF NOT EXISTS trg_projects_branding_compat_insert
BEFORE INSERT ON projects
WHEN NEW.branding_id IS NOT NULL
BEGIN
    SELECT CASE
        WHEN EXISTS (
            SELECT 1 FROM channel_branding
            WHERE id = NEW.branding_id
              AND youtube_account_id IS NOT NULL
              AND (NEW.youtube_account_id IS NULL OR youtube_account_id != NEW.youtube_account_id)
        ) THEN
            RAISE(ABORT, 'Project blocked: branding_id belongs to a different YouTube account')
    END;
END;

-- Trigger 4: Ensure project branding and existing upload accounts stay compatible on UPDATE
CREATE TRIGGER IF NOT EXISTS trg_projects_branding_compat_update
BEFORE UPDATE ON projects
BEGIN
    SELECT CASE
        WHEN NEW.branding_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM channel_branding
            WHERE id = NEW.branding_id
              AND youtube_account_id IS NOT NULL
              AND (NEW.youtube_account_id IS NULL OR youtube_account_id != NEW.youtube_account_id)
        ) THEN
            RAISE(ABORT, 'Project update blocked: branding_id belongs to a different YouTube account')
        WHEN EXISTS (
            SELECT 1 FROM youtube_uploads
            WHERE project_id = NEW.id
              AND youtube_account_id IS NOT NULL
              AND (NEW.youtube_account_id IS NULL OR youtube_account_id != NEW.youtube_account_id)
        ) THEN
            RAISE(ABORT, 'Project update blocked: existing youtube_uploads reference a different YouTube account')
    END;
END;

-- Trigger 5: Prevent changing channel_branding.youtube_account_id in a way that breaks existing projects
CREATE TRIGGER IF NOT EXISTS trg_channel_branding_compat_update
BEFORE UPDATE ON channel_branding
WHEN NEW.youtube_account_id IS NOT NULL
BEGIN
    SELECT CASE
        WHEN EXISTS (
            SELECT 1 FROM projects
            WHERE branding_id = NEW.id
              AND (youtube_account_id IS NULL OR youtube_account_id != NEW.youtube_account_id)
        ) THEN
            RAISE(ABORT, 'Branding update blocked: linked project uses a different YouTube account')
    END;
END;

-- Trigger 6 & 7: Protect referenced approval records from tampering or deletion
-- Preserves full historical approval trail once referenced by any youtube_uploads row.
-- Unrelated / unreferenced approvals can still follow the normal review workflow.
CREATE TRIGGER IF NOT EXISTS trg_approvals_protect_referenced_update
BEFORE UPDATE ON approvals
WHEN EXISTS (
    SELECT 1 FROM youtube_uploads
    WHERE approval_id = OLD.id
)
BEGIN
    SELECT RAISE(ABORT, 'Approval locked: cannot modify an approval record already referenced by youtube_uploads');
END;

CREATE TRIGGER IF NOT EXISTS trg_approvals_protect_referenced_delete
BEFORE DELETE ON approvals
WHEN EXISTS (
    SELECT 1 FROM youtube_uploads
    WHERE approval_id = OLD.id
)
BEGIN
    SELECT RAISE(ABORT, 'Approval locked: cannot delete an approval record already referenced by youtube_uploads');
END;

-- Trigger 9, 10 & 11: Validate audit_logs project_id on INSERT & preserve append-only immutability
CREATE TRIGGER IF NOT EXISTS trg_audit_logs_validate_project_insert
BEFORE INSERT ON audit_logs
WHEN NEW.project_id IS NOT NULL
BEGIN
    SELECT CASE
        WHEN NOT EXISTS (SELECT 1 FROM projects WHERE id = NEW.project_id) THEN
            RAISE(ABORT, 'Audit log blocked: referenced project_id does not exist')
    END;
END;

CREATE TRIGGER IF NOT EXISTS trg_audit_logs_prevent_update
BEFORE UPDATE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'Audit logs are append-only and cannot be modified');
END;

CREATE TRIGGER IF NOT EXISTS trg_audit_logs_prevent_delete
BEFORE DELETE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'Audit logs are append-only and cannot be deleted');
END;

-- ============================================================================
-- INDEXES (14 INDEXES — INCLUDES DUPLICATE-UPLOAD & CONCURRENT-RENDER LOCKS)
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_youtube_accounts_status ON youtube_accounts(authorization_status);
CREATE INDEX IF NOT EXISTS idx_channel_branding_account ON channel_branding(youtube_account_id);
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_youtube_account ON projects(youtube_account_id);
CREATE INDEX IF NOT EXISTS idx_scenes_project_num ON scenes(project_id, scene_number);
CREATE INDEX IF NOT EXISTS idx_media_project_type ON media_assets(project_id, asset_type);
CREATE INDEX IF NOT EXISTS idx_approvals_project_stage ON approvals(project_id, stage, decision);
CREATE INDEX IF NOT EXISTS idx_render_jobs_project ON render_jobs(project_id, status);
CREATE UNIQUE INDEX IF NOT EXISTS idx_render_jobs_single_running
    ON render_jobs(status)
    WHERE status = 'running';
CREATE INDEX IF NOT EXISTS idx_youtube_uploads_project ON youtube_uploads(project_id);
CREATE INDEX IF NOT EXISTS idx_youtube_uploads_account ON youtube_uploads(youtube_account_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_youtube_uploads_one_active_per_project
    ON youtube_uploads(project_id, youtube_account_id)
    WHERE upload_status IN (
        'ready_private', 'uploading', 'uncertain_needs_verification',
        'uploaded_private', 'scheduled', 'published'
    );
CREATE INDEX IF NOT EXISTS idx_analytics_project_date ON analytics_snapshots(project_id, snapshot_date);
CREATE INDEX IF NOT EXISTS idx_audit_project_time ON audit_logs(project_id, created_at);
