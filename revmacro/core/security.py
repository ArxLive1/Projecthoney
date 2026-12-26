"""Local secret isolation, redaction, and repository anti-leak scanning."""

from __future__ import annotations

import json
import os
import re
import threading
from collections.abc import Sequence
from pathlib import Path
import sys

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z\-_]{35}")),
    ("OpenAI/Generic sk- Key", re.compile(r"\bsk-[A-Za-z0-9\-_]{20,}")),
    ("GitHub Token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("Discord Webhook", re.compile(r"https://discord(?:app)?\.com/api/webhooks/[0-9]+/[A-Za-z0-9\-_]+")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Roblox Security Cookie", re.compile(r"_\|WARNING:-DO-NOT-SHARE-THIS")),
)

DEFAULT_SKIP_DIRS = frozenset({".venv", ".git", "__pycache__", ".pytest_cache", "node_modules"})
DEFAULT_SKIP_FILES = frozenset({".projecthoney_secrets.json", ".revmacro_secrets.json", ".env"})
_ENV_KEY_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")


def mask_secret(val: str) -> str:
    """Return a safe masked indicator without exposing any secret characters."""
    return "•••••••• (hidden)" if val else ""


def redact_secrets(text: str) -> str:
    """Replace any detected secret or webhook URL in `text` with a redaction marker."""
    if not text:
        return text
    out = text
    for label, pattern in SECRET_PATTERNS:
        out = pattern.sub(f"[REDACTED:{label}]", out)
    return out


def parse_dotenv(dotenv_path: Path) -> dict[str, str]:
    """Parse non-empty KEY=VALUE entries from a local `.env` file without mutating `os.environ`."""
    path = Path(dotenv_path)
    if not path.is_file():
        return {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return {}

    parsed: dict[str, str] = {}
    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _ENV_KEY_RE.match(raw_line)
        if not match:
            continue
        key, raw_val = match.group(1), match.group(2).strip()
        if len(raw_val) >= 2 and raw_val[0] == raw_val[-1] and raw_val[0] in ("'", '"'):
            val = raw_val[1:-1].strip()
        else:
            val = re.split(r"\s+#", raw_val, maxsplit=1)[0].strip()
        if val:
            parsed[key] = val
    return parsed


def write_dotenv_var(dotenv_path: Path, key: str, value: str) -> Path:
    """Create or update `key` in a local git-ignored `.env` file with `0600` permissions."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
        raise ValueError(f"Invalid environment variable name: {key!r}")
    path = Path(dotenv_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    clean_val = value.replace("\r", "").replace("\n", "").strip()
    formatted_val = (
        f'"{clean_val.replace(chr(92), chr(92) * 2).replace(chr(34), chr(92) + chr(34))}"'
        if any(ch in clean_val for ch in (" ", "#", '"', "'"))
        else clean_val
    )
    new_entry = f"{key}={formatted_val}"

    existing_lines: list[str] = []
    if path.is_file():
        try:
            existing_lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            existing_lines = []

    updated = False
    out_lines: list[str] = []
    for line in existing_lines:
        match = _ENV_KEY_RE.match(line)
        if match and match.group(1) == key:
            if not updated:
                out_lines.append(new_entry)
                updated = True
        else:
            out_lines.append(line)

    if not updated:
        if not out_lines:
            out_lines.append("# Local git-ignored secrets for Projecthoney (0600 owner-only)")
        out_lines.append(new_entry)

    path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def _default_production_dotenv_paths(primary_dir: Path) -> tuple[Path, ...]:
    candidates: list[Path] = [primary_dir / ".env", Path.cwd() / ".env"]
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / ".env")
    candidates.append(Path.home() / ".env")
    deduped: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate.resolve()) if candidate.exists() else str(candidate)
        if key not in seen:
            seen.add(key)
            deduped.append(candidate)
    return tuple(deduped)


class LocalSecretVault:
    """Stores sensitive values locally in git-ignored `.env` and owner-readable (0600) vault files."""

    def __init__(
        self,
        vault_path: Path | None = None,
        dotenv_paths: Sequence[Path] | None = None,
    ) -> None:
        default_root = Path(__file__).resolve().parent.parent.parent
        self.vault_path = Path(vault_path) if vault_path is not None else (default_root / ".projecthoney_secrets.json")
        if dotenv_paths is not None:
            self.dotenv_paths: tuple[Path, ...] = tuple(Path(p) for p in dotenv_paths)
        elif vault_path is not None:
            self.dotenv_paths = (self.vault_path.parent / ".env",)
        else:
            self.dotenv_paths = _default_production_dotenv_paths(self.vault_path.parent)
        self._lock = threading.RLock()

    @property
    def primary_dotenv_path(self) -> Path:
        return self.dotenv_paths[0] if self.dotenv_paths else (self.vault_path.parent / ".env")

    def _get_dotenv_var(self, *keys: str) -> str:
        with self._lock:
            for dotenv_file in self.dotenv_paths:
                values = parse_dotenv(dotenv_file)
                for key in keys:
                    val = values.get(key, "").strip()
                    if val:
                        return val
        return ""

    def _read(self) -> dict[str, str]:
        target = self.vault_path
        if not target.is_file():
            legacy = target.parent / ".revmacro_secrets.json"
            if target.name == ".projecthoney_secrets.json" and legacy.is_file():
                target = legacy
            else:
                return {}
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items() if isinstance(v, str)}
        except (OSError, json.JSONDecodeError):
            pass
        return {}

    def _write(self, data: dict[str, str]) -> None:
        self.vault_path.parent.mkdir(parents=True, exist_ok=True)
        self.vault_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        try:
            os.chmod(self.vault_path, 0o600)
        except OSError:
            pass

    def get_webhook_url(self) -> str:
        env_val = (
            os.environ.get("PROJECTHONEY_DISCORD_WEBHOOK_URL", "").strip()
            or os.environ.get("REVMACRO_DISCORD_WEBHOOK_URL", "").strip()
        )
        if env_val:
            return env_val
        dotenv_val = self._get_dotenv_var("PROJECTHONEY_DISCORD_WEBHOOK_URL", "REVMACRO_DISCORD_WEBHOOK_URL")
        if dotenv_val:
            return dotenv_val
        with self._lock:
            return self._read().get("discord_webhook_url", "").strip()

    def set_webhook_url(self, url: str) -> None:
        cleaned = url.strip()
        with self._lock:
            data = self._read()
            if cleaned:
                data["discord_webhook_url"] = cleaned
            else:
                data.pop("discord_webhook_url", None)
            self._write(data)

    def has_webhook(self) -> bool:
        return bool(self.get_webhook_url())

    def get_api_key(self) -> str:
        env_val = (
            os.environ.get("PROJECTHONEY_API_KEY", "").strip()
            or os.environ.get("REVMACRO_API_KEY", "").strip()
        )
        if env_val:
            return env_val
        dotenv_val = self._get_dotenv_var("PROJECTHONEY_API_KEY", "REVMACRO_API_KEY", "API_KEY")
        if dotenv_val:
            return dotenv_val
        with self._lock:
            return self._read().get("api_key", "").strip()

    def set_api_key(self, api_key: str) -> Path:
        """Persist `PROJECTHONEY_API_KEY` into the local git-ignored `.env` file (`0600`)."""
        cleaned = api_key.strip()
        with self._lock:
            target = write_dotenv_var(self.primary_dotenv_path, "PROJECTHONEY_API_KEY", cleaned)
            if not cleaned:
                if parse_dotenv(self.primary_dotenv_path).get("REVMACRO_API_KEY"):
                    write_dotenv_var(self.primary_dotenv_path, "REVMACRO_API_KEY", "")
                if self.vault_path.is_file():
                    data = self._read()
                    if "api_key" in data:
                        data.pop("api_key", None)
                        self._write(data)
            return target

    def has_api_key(self) -> bool:
        return bool(self.get_api_key())


def scan_directory_for_secrets(
    root: Path,
    *,
    extra_skip_files: set[str] | None = None,
) -> list[dict[str, str]]:
    """Scan all non-ignored files under `root` for accidental secrets or webhooks."""
    findings: list[dict[str, str]] = []
    skip_files = DEFAULT_SKIP_FILES | (extra_skip_files or set())
    root = Path(root)

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in DEFAULT_SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.name in skip_files:
            continue
        if path.name != ".env.example" and (path.name.startswith(".env.") or path.suffix == ".env"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = str(path.relative_to(root))
        for label, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                findings.append({
                    "file": rel,
                    "kind": label,
                    "preview": match.group(0)[:8] + "…",
                })
    return findings
