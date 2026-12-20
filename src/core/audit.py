"""Append-only, secret-redacted audit logging for BBK Studio.

All audit details are deeply redacted via `redact_mapping(sanitize_keys=True)` and
`redact_secrets()` BEFORE serialization so tokens, API keys, passwords, and private
keys can never be persisted in SQLite or leaked in logs.
"""

from __future__ import annotations

import json
import re
import sqlite3
from typing import Any

from src.core.security import SecurityViolationError, redact_mapping, redact_secrets

VALID_AUDIT_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR"})
_SAFE_IDENT_RE = re.compile(r"^[a-zA-Z0-9_.-]{1,64}$")


def _validate_identifier(value: str, label: str) -> str:
    cleaned = str(value).strip()
    if not _SAFE_IDENT_RE.match(cleaned):
        raise SecurityViolationError(
            f"Invalid audit {label} {value!r}; must match {_SAFE_IDENT_RE.pattern}"
        )
    return cleaned


def serialize_audit_details(details: dict[str, Any] | None) -> str:
    """Deeply redact and serialize an audit payload to compact UTF-8 JSON."""
    if details is None:
        return "{}"
    if not isinstance(details, dict):
        raise SecurityViolationError("Audit details must be a dict or None")

    redacted = redact_mapping(details, sanitize_keys=True)
    serialized = json.dumps(redacted, ensure_ascii=False, separators=(",", ":"))
    return redact_secrets(serialized)


def record_audit_event(
    conn: sqlite3.Connection,
    *,
    module: str,
    action: str,
    level: str = "INFO",
    project_id: int | None = None,
    details: dict[str, Any] | None = None,
) -> int:
    """Insert a secret-redacted, append-only audit record into SQLite `audit_logs`.

    Uses parameterized SQL exclusively and respects an active caller transaction.
    """
    safe_module = _validate_identifier(module, "module")
    safe_action = _validate_identifier(action, "action")
    safe_level = str(level).strip().upper()
    if safe_level not in VALID_AUDIT_LEVELS:
        raise SecurityViolationError(
            f"Invalid audit level {level!r}; allowed={sorted(VALID_AUDIT_LEVELS)}"
        )

    details_json = serialize_audit_details(details)

    manage_tx = not conn.in_transaction
    if manage_tx:
        conn.execute("BEGIN IMMEDIATE;")
    try:
        cur = conn.execute(
            """
            INSERT INTO audit_logs (project_id, module, action, level, details_json)
            VALUES (?, ?, ?, ?, ?);
            """,
            (project_id, safe_module, safe_action, safe_level, details_json),
        )
        row_id = int(cur.lastrowid)
        if manage_tx:
            conn.execute("COMMIT;")
        return row_id
    except Exception:
        if manage_tx and conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise


def query_audit_logs(
    conn: sqlite3.Connection,
    *,
    project_id: int | None = None,
    module: str | None = None,
    level: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Query audit logs safely using parameterized SQL only."""
    if not isinstance(limit, int) or limit < 1 or limit > 1000:
        raise SecurityViolationError("Audit query limit must be an integer between 1 and 1000")

    clauses: list[str] = []
    params: list[Any] = []

    if project_id is not None:
        clauses.append("project_id = ?")
        params.append(int(project_id))
    if module is not None:
        clauses.append("module = ?")
        params.append(_validate_identifier(module, "module"))
    if level is not None:
        lvl = str(level).strip().upper()
        if lvl not in VALID_AUDIT_LEVELS:
            raise SecurityViolationError(f"Invalid audit level filter: {level!r}")
        clauses.append("level = ?")
        params.append(lvl)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)

    rows = conn.execute(
        f"""
        SELECT id, project_id, module, action, level, details_json, created_at
        FROM audit_logs
        {where_sql}
        ORDER BY id DESC
        LIMIT ?;
        """,
        tuple(params),
    ).fetchall()
    return [dict(r) for r in rows]
