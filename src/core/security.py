"""HIGH-security fail-closed controls for BBK Studio.

Provides:
1. Path traversal protection (`safe_resolve_under`)
2. Secret redaction (`redact_secrets`, `redact_mapping`)
3. Voice privacy & outbound payload guards (`assert_not_voice_private_path`, `validate_outbound_text_payload`)
4. Safe FFmpeg execution with timeout, argument/protocol validation, and shell=False (`run_ffmpeg_safe`)
5. HTML, SVG, and AI prompt-injection sanitization (`sanitize_html_text`, `sanitize_svg_fragment`, `sanitize_prompt_input`, `build_stage_csp_meta`)
6. Playwright Edge network & local-file access guard (`is_allowed_playwright_url`, `install_playwright_network_guard`)
7. Monetization / copyright-safe license validation (`validate_asset_license`)
"""

from __future__ import annotations

import html
import math
import re
import subprocess
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname


class SecurityViolationError(ValueError):
    """Raised whenever a security boundary or validation check fails closed."""


# ---------------------------------------------------------------------------
# 1. Path Traversal Protection
# ---------------------------------------------------------------------------

WINDOWS_RESERVED_NAMES = frozenset(
    {
        "CON", "PRN", "AUX", "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)


def safe_resolve_under(
    base_dir: Path | str,
    target_path: Path | str,
    *,
    allowed_extensions: Iterable[str] | None = None,
    allow_base_itself: bool = False,
) -> Path:
    """Resolve target_path strictly beneath base_dir, failing closed on any escape.

    Blocks null bytes, UNC paths, '..' traversal, absolute paths outside base_dir,
    symlinks escaping base_dir, Windows reserved device names, and disallowed extensions.
    """
    raw_str = str(target_path)
    if not raw_str or not raw_str.strip():
        raise SecurityViolationError("Target path must not be empty")
    if "\x00" in raw_str or "\x00" in str(base_dir):
        raise SecurityViolationError("Null byte detected in path")
    if raw_str.startswith("\\\\") or raw_str.startswith("//"):
        raise SecurityViolationError(f"UNC/network paths are forbidden: {raw_str!r}")

    target_obj = Path(raw_str)
    if ".." in target_obj.parts:
        raise SecurityViolationError(f"Path traversal ('..') is forbidden: {raw_str!r}")

    for part in target_obj.parts:
        stem = part.split(".", 1)[0].upper()
        if stem in WINDOWS_RESERVED_NAMES:
            raise SecurityViolationError(f"Windows reserved device name forbidden: {part!r}")

    base_resolved = Path(base_dir).resolve(strict=False)
    candidate = target_obj if target_obj.is_absolute() else (base_resolved / target_obj)
    resolved = candidate.resolve(strict=False)

    if not resolved.is_relative_to(base_resolved):
        raise SecurityViolationError(
            f"Path escape blocked: {resolved} is outside allowed directory {base_resolved}"
        )
    if not allow_base_itself and resolved == base_resolved:
        raise SecurityViolationError(
            f"Target path must be inside {base_resolved}, not the base directory itself"
        )

    if allowed_extensions is not None:
        normalized_exts = {
            ext.lower() if ext.startswith(".") else f".{ext.lower()}"
            for ext in allowed_extensions
        }
        if resolved.suffix.lower() not in normalized_exts:
            raise SecurityViolationError(
                f"Disallowed file extension {resolved.suffix!r}; allowed={sorted(normalized_exts)}"
            )

    return resolved


# ---------------------------------------------------------------------------
# 2. Secret Redaction
# ---------------------------------------------------------------------------

SENSITIVE_KEY_EXACT = frozenset(
    {
        "access_token",
        "refresh_token",
        "id_token",
        "oauth_token",
        "token",
        "client_secret",
        "api_key",
        "apikey",
        "password",
        "passwd",
        "pwd",
        "private_key",
        "secret_key",
        "secret",
        "authorization",
        "cookie",
        "set-cookie",
        "x-api-key",
    }
)

SENSITIVE_KEY_SUBSTRINGS = (
    "access_token",
    "refresh_token",
    "client_secret",
    "api_key",
    "apikey",
    "password",
    "passwd",
    "private_key",
    "secret_key",
)

# Operational non-secret fields explicitly preserved (values still scanned by regex!)
SAFE_METADATA_KEYS = frozenset(
    {
        "authorization_status",
        "token_storage_mode",
        "token_reference_key",
        "explicit_user_consent",
    }
)

_SECRET_VALUE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"-----BEGIN[^\r\n]*"),
    re.compile(r"\bya29\.[0-9A-Za-z._-]+"),
    re.compile(r"\b1//[0-9A-Za-z._-]+"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{6,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{6,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{6,}"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+"),
    re.compile(
        r"(?i)\b(access_token|refresh_token|client_secret|api_key|apikey|password|passwd|private_key|secret_key)\b\s*[:=]\s*['\"]?[^\s'\",}]+['\"]?"
    ),
)

REDACTED = "[REDACTED]"


def _is_sensitive_key(key: str) -> bool:
    low = key.strip().lower()
    if low in SAFE_METADATA_KEYS:
        return False
    if low in SENSITIVE_KEY_EXACT:
        return True
    return any(sub in low for sub in SENSITIVE_KEY_SUBSTRINGS)


def redact_secrets(text: str) -> str:
    """Redact tokens, API keys, bearer headers, passwords, and PEM keys from free text."""
    result = text
    for pattern in _SECRET_VALUE_PATTERNS:
        result = pattern.sub(REDACTED, result)
    return result


def redact_mapping(data: Any, *, sanitize_keys: bool = True) -> Any:
    """Recursively redact secrets from dicts/lists/strings.

    When sanitize_keys=True, sensitive key names themselves are replaced with safe
    placeholders so even serialized JSON satisfies SQLite audit_logs CHECK constraints.
    """
    if isinstance(data, dict):
        cleaned: dict[str, Any] = {}
        redacted_counter = 0
        for raw_key, val in data.items():
            key_str = str(raw_key)
            if _is_sensitive_key(key_str):
                redacted_counter += 1
                out_key = f"redacted_field_{redacted_counter}" if sanitize_keys else key_str
                cleaned[out_key] = REDACTED
            else:
                safe_key = redact_secrets(key_str) if sanitize_keys else key_str
                cleaned[safe_key] = redact_mapping(val, sanitize_keys=sanitize_keys)
        return cleaned
    if isinstance(data, list):
        return [redact_mapping(item, sanitize_keys=sanitize_keys) for item in data]
    if isinstance(data, tuple):
        return [redact_mapping(item, sanitize_keys=sanitize_keys) for item in data]
    if isinstance(data, str):
        return redact_secrets(data)
    return data


# ---------------------------------------------------------------------------
# 3. Voice Privacy & Outbound Payload Protection
# ---------------------------------------------------------------------------

_OUTBOUND_FORBIDDEN_TEXT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)[A-Z]:\\Users\\"),
    re.compile(r"(?i)\bvoice_recordings\b"),
    re.compile(r"(?i)\bclient_secret"),
    re.compile(r"(?i)\bsecrets[/\\]"),
    re.compile(r"(?i)\.dpapi\b"),
)


def assert_not_voice_private_path(
    target_path: Path | str,
    data_root: Path | str = Path(r"D:\BBK-Studio-Data"),
) -> None:
    """Fail closed if target_path points inside private voice recordings or secrets."""
    raw = str(target_path)
    if "\x00" in raw:
        raise SecurityViolationError("Null byte detected in path")

    resolved = Path(raw).resolve(strict=False)
    voice_dir = (Path(data_root) / "voice_recordings").resolve(strict=False)

    if resolved == voice_dir or resolved.is_relative_to(voice_dir):
        raise SecurityViolationError(
            "Voice privacy violation: private voice_recordings files may never be sent externally"
        )

    lower_parts = {p.lower() for p in resolved.parts}
    if "voice_recordings" in lower_parts or "secrets" in lower_parts:
        raise SecurityViolationError(
            "Privacy violation: path references protected private directory"
        )
    if resolved.name.lower() == ".env" or resolved.name.lower().startswith(".env."):
        raise SecurityViolationError("Privacy violation: .env files may never be sent externally")


def validate_outbound_text_payload(text: str, *, max_chars: int = 50000) -> str:
    """Validate public text before sending to an online service (e.g., Edge TTS).

    Rejects text containing secrets, tokens, private paths, or oversized payloads.
    """
    if not isinstance(text, str) or not text.strip():
        raise SecurityViolationError("Outbound text payload must be a non-empty string")
    if len(text) > max_chars:
        raise SecurityViolationError(f"Outbound text payload exceeds limit ({max_chars} chars)")
    if redact_secrets(text) != text:
        raise SecurityViolationError("Outbound payload blocked: secret or token pattern detected")
    for pattern in _OUTBOUND_FORBIDDEN_TEXT_PATTERNS:
        if pattern.search(text):
            raise SecurityViolationError(
                "Outbound payload blocked: private local path or secret reference detected"
            )
    return text


# ---------------------------------------------------------------------------
# 4. Safe FFmpeg Execution (No shell=True, Argument/Protocol Validation, Timeout)
# ---------------------------------------------------------------------------

_FFMPEG_FORBIDDEN_PROTOCOLS = (
    "http://",
    "https://",
    "ftp://",
    "rtmp://",
    "rtsp://",
    "tcp://",
    "udp://",
    "concat:",
    "subfile:",
    "subfile,",
    "crypto:",
    "cache:",
    "async:",
    "pipe:",
    "data:",
    "file:",
)

_WIN_DRIVE_PREFIX_RE = re.compile(r"^[A-Za-z]:[\\/]")


def validate_numeric_bound(
    value: float | int,
    *,
    min_val: float,
    max_val: float,
    name: str,
) -> float:
    """Validate finite numeric parameters to prevent FFmpeg filter/memory DoS."""
    num = float(value)
    if not math.isfinite(num):
        raise SecurityViolationError(f"{name} must be finite (got {value!r})")
    if num < min_val or num > max_val:
        raise SecurityViolationError(
            f"{name} out of safe range [{min_val}, {max_val}] (got {num})"
        )
    return num


def validate_ffmpeg_path_arg(
    path_arg: Path | str,
    *,
    allowed_base_dir: Path | str | None = None,
    allowed_extensions: Iterable[str] | None = None,
) -> Path:
    """Validate a file path passed to FFmpeg (blocks flag injection and all URL/stream protocols)."""
    raw = str(path_arg).strip()
    if not raw or "\x00" in raw:
        raise SecurityViolationError("FFmpeg path argument must be non-empty without null bytes")
    if raw.startswith("-"):
        raise SecurityViolationError(f"FFmpeg flag injection blocked in path: {raw!r}")

    low = raw.lower()
    for proto in _FFMPEG_FORBIDDEN_PROTOCOLS:
        if low.startswith(proto):
            raise SecurityViolationError(f"FFmpeg protocol forbidden: {proto}")

    # Block ANY colon outside a standard Windows drive prefix (e.g., D:\...)
    remainder = raw[2:] if _WIN_DRIVE_PREFIX_RE.match(raw) else raw
    if ":" in remainder:
        raise SecurityViolationError(
            f"FFmpeg protocol/stream specifier (':') forbidden in file path: {raw!r}"
        )

    if allowed_base_dir is not None:
        return safe_resolve_under(
            allowed_base_dir,
            raw,
            allowed_extensions=allowed_extensions,
        )

    p = Path(raw)
    if ".." in p.parts:
        raise SecurityViolationError(f"Path traversal ('..') forbidden in FFmpeg path: {raw!r}")
    if allowed_extensions is not None:
        normalized = {
            e.lower() if e.startswith(".") else f".{e.lower()}" for e in allowed_extensions
        }
        if p.suffix.lower() not in normalized:
            raise SecurityViolationError(f"Disallowed FFmpeg file extension: {p.suffix!r}")
    return p.resolve(strict=False)


def validate_ffmpeg_args(args: Sequence[str]) -> list[str]:
    """Validate an FFmpeg argument list before subprocess execution."""
    if not args or isinstance(args, (str, bytes)):
        raise SecurityViolationError("FFmpeg args must be a non-empty sequence of strings (not a shell string)")

    cleaned: list[str] = []
    for idx, item in enumerate(args):
        if not isinstance(item, str):
            raise SecurityViolationError(f"FFmpeg arg #{idx} must be str (got {type(item).__name__})")
        if "\x00" in item:
            raise SecurityViolationError(f"Null byte forbidden in FFmpeg arg #{idx}")
        low = item.strip().lower()
        for proto in _FFMPEG_FORBIDDEN_PROTOCOLS:
            if low.startswith(proto):
                raise SecurityViolationError(f"FFmpeg network/stream protocol blocked in arg: {item!r}")
        cleaned.append(item)

    return cleaned


def run_ffmpeg_safe(
    args: Sequence[str],
    *,
    timeout_sec: float = 120.0,
    ffmpeg_exe: Path | str | None = None,
    cwd: Path | str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Execute FFmpeg safely with shell=False, validated arguments, and strict timeout."""
    validate_numeric_bound(timeout_sec, min_val=0.5, max_val=1800.0, name="timeout_sec")
    safe_args = validate_ffmpeg_args(args)

    if ffmpeg_exe is None:
        import imageio_ffmpeg

        exe_path = Path(imageio_ffmpeg.get_ffmpeg_exe()).resolve(strict=True)
    else:
        exe_path = Path(ffmpeg_exe).resolve(strict=True)

    if not exe_path.is_file():
        raise SecurityViolationError(f"FFmpeg executable not found: {exe_path}")
    if not exe_path.name.lower().startswith("ffmpeg"):
        raise SecurityViolationError(
            f"Refusing to execute non-FFmpeg binary: {exe_path.name!r}"
        )

    try:
        proc = subprocess.run(
            [str(exe_path), *safe_args],
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
            cwd=str(cwd) if cwd is not None else None,
        )
    except subprocess.TimeoutExpired as exc:
        raise SecurityViolationError(
            f"FFmpeg execution timed out after {timeout_sec}s and was terminated"
        ) from exc

    return proc


# ---------------------------------------------------------------------------
# 5. HTML / SVG / Prompt Sanitization
# ---------------------------------------------------------------------------

ALLOWED_SVG_TAGS = frozenset(
    {
        "svg", "g", "path", "circle", "ellipse", "rect", "line",
        "polyline", "polygon", "text", "tspan", "defs",
        "lineargradient", "radialgradient", "stop", "clippath", "pattern",
    }
)

ALLOWED_SVG_ATTRS = frozenset(
    {
        "id", "class", "viewbox", "width", "height",
        "x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry",
        "dx", "dy", "d", "points",
        "fill", "fill-opacity", "fill-rule",
        "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin",
        "stroke-dasharray", "stroke-dashoffset", "stroke-opacity",
        "opacity", "transform",
        "font-family", "font-size", "font-weight", "text-anchor", "letter-spacing",
        "offset", "stop-color", "stop-opacity",
        "clip-path", "patternunits", "gradientunits", "xmlns",
    }
)

_FORBIDDEN_SVG_VALUE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)javascript\s*:"),
    re.compile(r"(?i)vbscript\s*:"),
    re.compile(r"(?i)data\s*:"),
    re.compile(r"(?i)https?\s*://"),
    re.compile(r"(?i)file\s*://"),
    re.compile(r"(?i)expression\s*\("),
)

_PROMPT_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ignore_instructions", re.compile(r"(?i)\bignore\s+(all\s+|any\s+)?(previous|prior|above)\s+instructions?\b")),
    ("disregard_system", re.compile(r"(?i)\b(disregard|override|forget)\s+(the\s+)?(system|safety|security)\b")),
    ("role_hijack", re.compile(r"(?i)(</?system>|<\|im_start\|>|<\|system\|>)")),
    ("publish_bypass", re.compile(r"(?i)\b(bypass|skip)\s+(human\s+)?(approval|authorization|security)\b")),
    ("auto_publish", re.compile(r"(?i)\bpublish\s+(immediately|automatically)\s+without\s+approval\b")),
    ("script_tag", re.compile(r"(?i)<\s*script\b")),
)


def sanitize_html_text(text: str) -> str:
    """Escape untrusted text for safe insertion into HTML/SVG text nodes."""
    cleaned = "".join(
        ch for ch in str(text) if ch in ("\n", "\t") or ord(ch) >= 32
    )
    return html.escape(cleaned, quote=True)


def sanitize_svg_fragment(svg_xml: str) -> str:
    """Strictly validate and sanitize an SVG fragment against XSS, XXE, and SSRF.

    Fails closed by raising SecurityViolationError if disallowed tags, event handlers,
    XML entities, or external/script URLs are present.
    """
    if not isinstance(svg_xml, str) or not svg_xml.strip():
        raise SecurityViolationError("SVG fragment must be a non-empty string")
    if re.search(r"(?i)<!\s*(DOCTYPE|ENTITY)", svg_xml):
        raise SecurityViolationError("XML DOCTYPE/ENTITY declarations are forbidden in SVG")

    try:
        root = ET.fromstring(svg_xml)
    except ET.ParseError as exc:
        raise SecurityViolationError(f"Invalid SVG XML syntax: {exc}") from exc

    for elem in root.iter():
        tag_raw = elem.tag
        tag = tag_raw.split("}", 1)[-1].lower() if "}" in tag_raw else tag_raw.lower()
        if tag not in ALLOWED_SVG_TAGS:
            raise SecurityViolationError(f"Disallowed SVG element blocked: <{tag}>")

        for attr_raw, val in list(elem.attrib.items()):
            attr = attr_raw.split("}", 1)[-1].lower() if "}" in attr_raw else attr_raw.lower()
            if attr.startswith("on"):
                raise SecurityViolationError(f"SVG event handler blocked: {attr}")
            if attr not in ALLOWED_SVG_ATTRS:
                raise SecurityViolationError(f"Disallowed SVG attribute blocked: {attr}")
            for pat in _FORBIDDEN_SVG_VALUE_PATTERNS:
                if pat.search(val):
                    raise SecurityViolationError(
                        f"Unsafe SVG attribute value blocked in {attr}"
                    )

    return ET.tostring(root, encoding="unicode")


@dataclass(frozen=True)
class PromptSanitizationResult:
    wrapped_text: str
    flagged: bool
    matched_rules: tuple[str, ...]


def sanitize_prompt_input(
    untrusted_text: str,
    *,
    max_chars: int = 20000,
    tag_name: str = "untrusted_research_data",
) -> PromptSanitizationResult:
    """Detect prompt-injection attempts and wrap untrusted external text in safe delimiters."""
    if not isinstance(untrusted_text, str):
        raise SecurityViolationError("Prompt input must be a string")

    cleaned = "".join(
        ch for ch in untrusted_text if ch in ("\n", "\r", "\t") or ord(ch) >= 32
    )
    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars]

    matched = tuple(
        name for name, pat in _PROMPT_INJECTION_PATTERNS if pat.search(cleaned)
    )

    # Neutralize any attempt to break out of the untrusted data XML delimiter
    safe_body = cleaned.replace(f"</{tag_name}>", f"&lt;/{tag_name}&gt;")
    safe_body = safe_body.replace(f"<{tag_name}>", f"&lt;{tag_name}&gt;")
    wrapped = f"<{tag_name}>\n{safe_body}\n</{tag_name}>"
    return PromptSanitizationResult(
        wrapped_text=wrapped,
        flagged=bool(matched),
        matched_rules=matched,
    )


def build_stage_csp_meta() -> str:
    """Return a strict Content-Security-Policy meta tag for local HTML/SVG animation stages."""
    policy = (
        "default-src 'none'; "
        "style-src 'unsafe-inline'; "
        "font-src file:; "
        "script-src 'unsafe-inline'; "
        "img-src data:; "
        "connect-src 'none'; "
        "frame-src 'none'; "
        "object-src 'none'; "
        "base-uri 'none';"
    )
    return f'<meta http-equiv="Content-Security-Policy" content="{policy}" />'


# ---------------------------------------------------------------------------
# 6. Playwright Edge Network & Local File Restrictions
# ---------------------------------------------------------------------------

ALLOWED_DATA_IMAGE_PREFIXES = (
    "data:image/png;",
    "data:image/jpeg;",
    "data:image/webp;",
    "data:image/svg+xml;",
)


def is_allowed_playwright_url(
    url: str,
    allowed_local_dirs: Sequence[Path | str],
) -> bool:
    """Return True ONLY for safe image data URIs or file:/// URLs inside allowed_local_dirs.

    Blocks ALL external network protocols (http, https, ws, wss, ftp) and blocks local
    file:/// reads outside the approved stage/assets/fonts directories.
    """
    if not isinstance(url, str) or not url.strip():
        return False

    low = url.strip().lower()
    if low == "about:blank":
        return True
    if any(low.startswith(prefix) for prefix in ALLOWED_DATA_IMAGE_PREFIXES):
        return True

    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "file":
        return False

    # Reject remote UNC hosts in file://hostname/share
    if parsed.netloc and parsed.netloc.lower() not in ("", "localhost"):
        return False

    local_path_str = url2pathname(unquote(parsed.path))
    if not local_path_str or "\x00" in local_path_str:
        return False

    for allowed_dir in allowed_local_dirs:
        try:
            safe_resolve_under(allowed_dir, local_path_str, allow_base_itself=False)
            return True
        except SecurityViolationError:
            continue
    return False


def install_playwright_network_guard(
    page: Any,
    allowed_local_dirs: Sequence[Path | str],
    *,
    on_blocked: Callable[[str], None] | None = None,
) -> None:
    """Attach a fail-closed Playwright route interceptor blocking all external/unauthorized URLs."""
    dirs_snapshot = tuple(Path(d).resolve(strict=False) for d in allowed_local_dirs)

    def _route_handler(route: Any) -> None:
        req_url = str(route.request.url)
        if is_allowed_playwright_url(req_url, dirs_snapshot):
            route.continue_()
        else:
            if on_blocked is not None:
                on_blocked(req_url)
            route.abort("blockedbyclient")

    page.route("**/*", _route_handler)


# ---------------------------------------------------------------------------
# 7. Monetization & Copyright-Safe Asset Licensing Validation
# ---------------------------------------------------------------------------

ALLOWED_ASSET_LICENSES = frozenset(
    {
        "original_bbk_studio",
        "apache-2.0",
        "mit",
        "cc0",
        "public_domain",
        "youtube_audio_library",
        "cc-by-4.0-attributed",
    }
)


def validate_asset_license(license_info: str) -> str:
    """Ensure every media/voice/music asset carries an approved monetization-safe license."""
    normalized = str(license_info).strip().lower()
    if normalized not in ALLOWED_ASSET_LICENSES:
        raise SecurityViolationError(
            f"Unapproved asset license {license_info!r}; allowed={sorted(ALLOWED_ASSET_LICENSES)}"
        )
    return normalized
