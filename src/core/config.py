"""Centralized, stdlib-only configuration loader for BBK Studio.

Reads config/settings.json, config/brand_identity.json, and optional .env overrides
without requiring extra third-party packages.

Security guarantees:
- env_overrides is excluded from repr() so secrets are never leaked in logs/tracebacks.
- OLLAMA_BASE_URL is strictly validated as a loopback-only HTTP(S) endpoint (fail closed).
- project_root is resolved dynamically (no hardcoded local username paths).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"
SETTINGS_FILE = CONFIG_DIR / "settings.json"
BRAND_FILE = CONFIG_DIR / "brand_identity.json"
ENV_FILE = PROJECT_ROOT / ".env"

ALLOWED_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def load_dotenv_file(env_path: Path = ENV_FILE) -> dict[str, str]:
    """Parse a simple KEY=VALUE .env file without modifying os.environ globally."""
    values: dict[str, str] = {}
    if not env_path.exists():
        return values

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            values[key] = val
    return values


def validate_loopback_url(url: str, label: str = "OLLAMA_BASE_URL") -> str:
    """Validate that a local service URL uses http/https and targets loopback only."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"{label} must use http or https scheme (got {parsed.scheme!r})")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_LOOPBACK_HOSTS:
        raise ValueError(
            f"{label} must target a loopback address only ({sorted(ALLOWED_LOOPBACK_HOSTS)}); "
            f"rejected host {host!r}"
        )
    if parsed.username or parsed.password:
        raise ValueError(f"{label} must not embed credentials in URL")
    return url.strip().rstrip("/")


@dataclass(frozen=True)
class BBKConfig:
    project_root: Path
    settings: dict[str, Any]
    brand: dict[str, Any]
    env_overrides: dict[str, str] = field(repr=False)

    def get_env(self, key: str, default: str = "") -> str:
        return os.environ.get(key) or self.env_overrides.get(key) or default

    @property
    def data_root(self) -> Path:
        return Path(self.get_env("BBK_DATA_ROOT", self.settings["paths"]["data_root"]))

    @property
    def database_path(self) -> Path:
        return Path(self.get_env("BBK_DB_PATH", self.settings["paths"]["database_file"]))

    @property
    def video_exports_dir(self) -> Path:
        return Path(self.settings["paths"]["video_exports_dir"])

    @property
    def projects_dir(self) -> Path:
        return Path(self.settings["paths"]["projects_dir"])

    @property
    def voice_engine(self) -> str:
        return self.get_env(
            "BBK_VOICE_ENGINE", self.settings["audio"]["default_voice_engine"]
        )

    @property
    def ollama_base_url(self) -> str:
        raw = self.get_env("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        return validate_loopback_url(raw, label="OLLAMA_BASE_URL")


def load_config(
    settings_path: Path = SETTINGS_FILE,
    brand_path: Path = BRAND_FILE,
    env_path: Path = ENV_FILE,
) -> BBKConfig:
    """Load validated BBK Studio JSON settings and brand identity."""
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    brand = json.loads(brand_path.read_text(encoding="utf-8"))
    env_overrides = load_dotenv_file(env_path)
    return BBKConfig(
        project_root=PROJECT_ROOT,
        settings=settings,
        brand=brand,
        env_overrides=env_overrides,
    )
