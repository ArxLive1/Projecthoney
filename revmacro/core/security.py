"""Local secret isolation, redaction, and repository anti-leak scanning."""

from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path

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
DEFAULT_SKIP_FILES = frozenset({".revmacro_secrets.json", ".env"})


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


class LocalSecretVault:
    """Stores sensitive values locally in a git-ignored, owner-readable (0600) JSON file."""

    def __init__(self, vault_path: Path | None = None) -> None:
        self.vault_path = Path(
            vault_path or (Path(__file__).resolve().parent.parent.parent / ".revmacro_secrets.json")
        )
        self._lock = threading.RLock()

    def _read(self) -> dict[str, str]:
        if not self.vault_path.is_file():
            return {}
        try:
            data = json.loads(self.vault_path.read_text(encoding="utf-8"))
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
        env_val = os.environ.get("REVMACRO_DISCORD_WEBHOOK_URL", "").strip()
        if env_val:
            return env_val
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
        env_val = os.environ.get("REVMACRO_API_KEY", "").strip()
        if env_val:
            return env_val
        with self._lock:
            return self._read().get("api_key", "").strip()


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
        if path.name.startswith(".env.") and path.name != ".env.example":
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
