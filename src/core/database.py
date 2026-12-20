"""SQLite database connection, atomic migration runner, WAL-safe backup API,
and safe stale-job recovery for BBK Studio.

Safety guarantees:
- Importing this module NEVER creates or modifies any database file.
- Running this module from CLI defaults to --dry-run (read-only inspection).
- CLI --db paths are strictly confined inside <BBK_DATA_ROOT>\\database\\ (fail closed).
- Each SQL migration executes inside ONE atomic BEGIN IMMEDIATE ... COMMIT transaction
  (rolls back 100% cleanly on any error).
- Backups use SQLite's official Online Backup API (Connection.backup) + PRAGMA integrity_check
  + SHA-256 checksum + collision-safe unique naming.
- Stale running render jobs are NEVER blindly unlocked while the worker PID is alive.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from src.core.config import load_config

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def validate_db_path(db_path: Path | str, allowed_db_dir: Path) -> Path:
    """Validate that a file-backed SQLite DB path stays strictly inside allowed_db_dir.

    Fails closed against path traversal (..), external drives, symlinks escaping the
    allowed directory, and non-.db extensions.
    """
    raw = Path(db_path)
    if str(raw).strip() == "" or str(raw) == ":memory:":
        raise ValueError("Database path must be a valid file path inside the database directory")
    if ".." in raw.parts:
        raise ValueError(f"Path traversal ('..') is forbidden in database path: {db_path}")

    allowed_root = allowed_db_dir.resolve(strict=False)
    resolved = raw.resolve(strict=False)

    if not resolved.is_relative_to(allowed_root):
        raise ValueError(
            f"Database path {resolved} escapes allowed directory {allowed_root}"
        )
    if resolved.suffix.lower() != ".db":
        raise ValueError(f"Database file must use .db extension (got {resolved.name!r})")
    return resolved


def get_migration_files(migrations_dir: Path = MIGRATIONS_DIR) -> list[Path]:
    """Return sorted SQL migration files."""
    if not migrations_dir.exists():
        return []
    return sorted(migrations_dir.glob("*.sql"))


def split_sql_statements(sql_text: str) -> list[str]:
    """Split a SQL script into individual complete statements using SQLite's own parser.

    Correctly preserves multi-line CREATE TRIGGER ... BEGIN ... END; blocks.
    """
    statements: list[str] = []
    buffer: list[str] = []

    for line in sql_text.splitlines(keepends=True):
        stripped = line.strip()
        if not buffer and (not stripped or stripped.startswith("--")):
            continue
        buffer.append(line)
        candidate = "".join(buffer)
        if sqlite3.complete_statement(candidate):
            cleaned = candidate.strip()
            if cleaned and not all(
                l.strip() == "" or l.strip().startswith("--")
                for l in cleaned.splitlines()
            ):
                statements.append(cleaned)
            buffer = []

    leftover = "".join(buffer).strip()
    if leftover and not all(
        l.strip() == "" or l.strip().startswith("--") for l in leftover.splitlines()
    ):
        raise ValueError(f"Incomplete SQL statement at end of migration:\n{leftover}")

    return statements


def connect_db(db_path: Path | str) -> sqlite3.Connection:
    """Open a SQLite connection with explicit transaction control, foreign keys, and WAL."""
    conn = sqlite3.connect(str(db_path), isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    if str(db_path) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
    return conn


def verify_connection_integrity(conn: sqlite3.Connection) -> str:
    """Run PRAGMA integrity_check and fail closed if the database is not 'ok'."""
    rows = [r[0] for r in conn.execute("PRAGMA integrity_check;").fetchall()]
    if rows != ["ok"]:
        raise RuntimeError(f"SQLite integrity_check failed: {rows}")
    return "ok"


def backup_connection(
    src_conn: sqlite3.Connection,
    dst_conn: sqlite3.Connection,
    verify_integrity: bool = True,
) -> str:
    """Perform an atomic, WAL-safe copy using SQLite's official Online Backup API."""
    src_conn.backup(dst_conn)
    if verify_integrity:
        return verify_connection_integrity(dst_conn)
    return "skipped"


def backup_database_file(source_db_path: Path, backup_dir: Path) -> tuple[Path, str]:
    """Create a collision-safe, WAL-safe, integrity-verified backup + SHA-256 sidecar."""
    if not source_db_path.exists():
        raise FileNotFoundError(f"Source database does not exist: {source_db_path}")

    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    backup_path = backup_dir / f"{source_db_path.stem}_backup_{ts}.db"
    if backup_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing backup: {backup_path}")

    src_conn = connect_db(source_db_path)
    dst_conn = sqlite3.connect(str(backup_path))
    try:
        backup_connection(src_conn, dst_conn, verify_integrity=True)
    finally:
        dst_conn.close()
        src_conn.close()

    digest = hashlib.sha256(backup_path.read_bytes()).hexdigest()
    checksum_path = backup_path.with_suffix(".db.sha256")
    checksum_path.write_text(f"{digest}  {backup_path.name}\n", encoding="utf-8")
    return backup_path, digest


def recover_stale_render_job(
    conn: sqlite3.Connection,
    job_id: int,
    is_pid_alive: Callable[[int], bool],
    stale_after_seconds: int = 300,
    now_utc: datetime | None = None,
) -> dict[str, object]:
    """Safely recover a stale 'running' render_jobs row ONLY when worker is verified dead.

    Never blindly unlocks an active process:
    1. If worker_pid is alive -> refuses unlock (fail closed).
    2. If heartbeat_at is fresher than stale_after_seconds -> refuses unlock (fail closed).
    3. Only unlocks when worker_pid is verified dead (or absent) AND heartbeat is stale,
       recording an immutable audit_logs entry atomically inside BEGIN IMMEDIATE.
    """
    if stale_after_seconds <= 0:
        raise ValueError("stale_after_seconds must be positive")

    now = now_utc or datetime.now(timezone.utc)
    conn.execute("BEGIN IMMEDIATE;")
    try:
        row = conn.execute(
            """
            SELECT id, project_id, status, worker_pid, heartbeat_at, started_at
            FROM render_jobs
            WHERE id = ?;
            """,
            (job_id,),
        ).fetchone()
        if row is None:
            conn.execute("ROLLBACK;")
            return {"recovered": False, "reason": "job_not_found"}

        if row["status"] != "running":
            conn.execute("ROLLBACK;")
            return {"recovered": False, "reason": "not_running"}

        worker_pid = row["worker_pid"]
        if worker_pid is not None and is_pid_alive(int(worker_pid)):
            conn.execute("ROLLBACK;")
            return {"recovered": False, "reason": "worker_pid_alive", "worker_pid": worker_pid}

        hb_str = row["heartbeat_at"] or row["started_at"]
        if not hb_str:
            conn.execute("ROLLBACK;")
            return {"recovered": False, "reason": "missing_heartbeat_fail_closed"}

        hb_dt = datetime.fromisoformat(hb_str.replace("Z", "+00:00"))
        if hb_dt.tzinfo is None:
            hb_dt = hb_dt.replace(tzinfo=timezone.utc)
        age_sec = (now - hb_dt).total_seconds()
        if age_sec < stale_after_seconds:
            conn.execute("ROLLBACK;")
            return {
                "recovered": False,
                "reason": "heartbeat_not_stale",
                "age_seconds": round(age_sec, 1),
            }

        now_iso = now.strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            """
            UPDATE render_jobs
            SET status = 'failed',
                error_message = 'Stale render worker verified dead; safely unlocked',
                finished_at = ?
            WHERE id = ? AND status = 'running';
            """,
            (now_iso, job_id),
        )
        conn.execute(
            """
            INSERT INTO audit_logs (project_id, module, action, level, details_json)
            VALUES (?, 'render_jobs', 'stale_job_recovered', 'WARNING', ?);
            """,
            (
                row["project_id"],
                json.dumps(
                    {
                        "job_id": job_id,
                        "worker_pid": worker_pid,
                        "heartbeat_age_sec": round(age_sec, 1),
                    }
                ),
            ),
        )
        conn.execute("COMMIT;")
        return {"recovered": True, "reason": "verified_dead_and_stale", "job_id": job_id}
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise


def get_applied_versions(conn: sqlite3.Connection) -> set[str]:
    """Return already-applied migration versions if schema_migrations exists."""
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations';"
    ).fetchone()
    if row is None:
        return set()
    rows = conn.execute("SELECT version FROM schema_migrations;").fetchall()
    return {r["version"] for r in rows}


def apply_sql_migration_atomically(
    conn: sqlite3.Connection,
    version: str,
    name: str,
    sql_text: str,
) -> None:
    """Apply a single migration inside one atomic BEGIN IMMEDIATE transaction."""
    statements = split_sql_statements(sql_text)
    conn.execute("BEGIN IMMEDIATE;")
    try:
        for stmt in statements:
            conn.execute(stmt)
        conn.execute(
            "INSERT INTO schema_migrations (version, name) VALUES (?, ?);",
            (version, name),
        )
        conn.execute("COMMIT;")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise


def run_migrations(
    conn: sqlite3.Connection,
    migrations_dir: Path = MIGRATIONS_DIR,
) -> list[str]:
    """Apply all pending SQL migration files atomically and idempotently."""
    applied = get_applied_versions(conn)
    newly_applied: list[str] = []

    for sql_file in get_migration_files(migrations_dir):
        version = sql_file.stem.split("_", 1)[0]
        if version in applied:
            continue
        sql_text = sql_file.read_text(encoding="utf-8")
        apply_sql_migration_atomically(conn, version, sql_file.name, sql_text)
        newly_applied.append(sql_file.name)

    return newly_applied


def list_tables(conn: sqlite3.Connection) -> list[str]:
    """List user-created SQLite tables sorted alphabetically."""
    rows = conn.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type='table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name;
        """
    ).fetchall()
    return [r["name"] for r in rows]


def list_triggers(conn: sqlite3.Connection) -> list[str]:
    """List SQLite triggers sorted alphabetically."""
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='trigger' ORDER BY name;"
    ).fetchall()
    return [r["name"] for r in rows]


def list_indexes(conn: sqlite3.Connection) -> list[str]:
    """List explicit user-created SQLite indexes sorted alphabetically."""
    rows = conn.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type='index' AND name NOT LIKE 'sqlite_autoindex_%'
        ORDER BY name;
        """
    ).fetchall()
    return [r["name"] for r in rows]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="BBK Studio SQLite Migration Tool")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually create/migrate the target SQLite database (ONLY after user approval).",
    )
    parser.add_argument(
        "--db",
        type=str,
        default="",
        help="Optional override path inside <BBK_DATA_ROOT>\\database\\ (*.db only).",
    )
    args = parser.parse_args(argv)

    cfg = load_config()
    allowed_db_dir = cfg.data_root / "database"
    raw_db = Path(args.db) if args.db else cfg.database_path
    db_path = validate_db_path(raw_db, allowed_db_dir)
    migrations = get_migration_files()

    if not args.apply:
        print("[DRY-RUN] No database file was created or modified.")
        print(f"Target DB path : {db_path}")
        print(f"DB exists now  : {db_path.exists()}")
        print(f"SQL migrations : {[m.name for m in migrations]}")
        return 0

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists() and db_path.stat().st_size > 0:
        backup_dir = Path(cfg.settings["paths"]["backups_dir"])
        backup_file, digest = backup_database_file(db_path, backup_dir)
        print(f"[BACKUP] Created WAL-safe SQLite backup: {backup_file} (sha256={digest[:16]}...)")

    conn = connect_db(db_path)
    try:
        applied = run_migrations(conn)
        tables = list_tables(conn)
        triggers = list_triggers(conn)
        indexes = list_indexes(conn)
        print(f"[APPLIED] Database ready: {db_path}")
        print(f"Newly applied migrations: {applied}")
        print(f"Tables ({len(tables)}): {tables}")
        print(f"Triggers ({len(triggers)}): {triggers}")
        print(f"Indexes ({len(indexes)}): {indexes}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
