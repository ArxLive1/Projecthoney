"""Thread-safe profile loader, validator, saver, and hot-reload store."""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path

from revmacro.core.models import HiveProfile
from revmacro.core.security import LocalSecretVault, _default_production_dotenv_paths
from revmacro.gather.presets import default_profiles, ensure_default_profile_files


def default_user_data_dir() -> Path:
    """Return the per-OS writable user data directory for profiles, vault, and logs."""
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
        base = Path(local_app_data) if local_app_data else (Path.home() / "AppData" / "Local")
        return base / "Projecthoney" / "userdata"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Projecthoney" / "userdata"
    xdg_data_home = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg_data_home) if xdg_data_home else (Path.home() / ".local" / "share")
    return base / "projecthoney" / "userdata"


def resolve_default_profiles_dir() -> Path:
    """Resolve default profiles directory (env override > frozen userdata > repo profiles/)."""
    env_profiles = (
        os.environ.get("PROJECTHONEY_PROFILES_DIR", "").strip()
        or os.environ.get("REVMACRO_PROFILES_DIR", "").strip()
    )
    if env_profiles:
        return Path(env_profiles)
    if getattr(sys, "frozen", False):
        return default_user_data_dir() / "profiles"
    return Path(__file__).resolve().parent.parent.parent / "profiles"


DEFAULT_PROFILES_DIR = resolve_default_profiles_dir()


class ProfileStore:
    """Manages HiveProfile JSON files on disk with live hot-reload support."""

    def __init__(self, profiles_dir: Path | None = None, vault_path: Path | None = None) -> None:
        is_default = profiles_dir is None and vault_path is None
        self.profiles_dir = Path(profiles_dir) if profiles_dir is not None else resolve_default_profiles_dir()
        resolved_vault = (
            Path(vault_path)
            if vault_path is not None
            else (self.profiles_dir.parent / ".projecthoney_secrets.json")
        )
        dotenv_paths = (
            _default_production_dotenv_paths(resolved_vault.parent)
            if is_default
            else (resolved_vault.parent / ".env",)
        )
        self.vault = LocalSecretVault(vault_path=resolved_vault, dotenv_paths=dotenv_paths)
        self._lock = threading.RLock()
        self._profiles: dict[str, HiveProfile] = {}
        self.active_profile_id: str = "blue_pine_meta"
        ensure_default_profile_files(self.profiles_dir)
        self.sync_from_disk()

    def sync_from_disk(self) -> int:
        with self._lock:
            loaded: dict[str, HiveProfile] = {}
            for path in sorted(self.profiles_dir.glob("*.json")):
                try:
                    raw = json.loads(path.read_text(encoding="utf-8"))
                    profile = HiveProfile.model_validate(raw)
                    loaded[profile.id] = profile
                except Exception:
                    continue
            if not loaded:
                loaded = default_profiles()
            self._profiles = loaded
            if self.active_profile_id not in self._profiles:
                self.active_profile_id = next(iter(self._profiles.keys()))
            return len(self._profiles)

    def list_profiles(self) -> list[HiveProfile]:
        with self._lock:
            return [p.model_copy(deep=True) for p in self._profiles.values()]

    def get(self, profile_id: str) -> HiveProfile:
        with self._lock:
            if profile_id not in self._profiles:
                raise KeyError(f"Profile '{profile_id}' not found")
            return self._profiles[profile_id].model_copy(deep=True)

    def get_active(self) -> HiveProfile:
        with self._lock:
            return self._profiles[self.active_profile_id].model_copy(deep=True)

    def set_active(self, profile_id: str) -> HiveProfile:
        with self._lock:
            if profile_id not in self._profiles:
                raise KeyError(f"Profile '{profile_id}' not found")
            self.active_profile_id = profile_id
            return self._profiles[profile_id].model_copy(deep=True)

    def save(self, profile: HiveProfile) -> HiveProfile:
        with self._lock:
            profile.updated_at = time.time()
            validated = HiveProfile.model_validate(profile.model_dump())
            # Strip webhook URLs from shareable/git-tracked profile JSON into local 0600 vault
            if validated.webhook_url.strip():
                self.vault.set_webhook_url(validated.webhook_url)
                validated.webhook_url = ""
            self._profiles[validated.id] = validated
            target = self.profiles_dir / f"{validated.id}.json"
            target.write_text(json.dumps(validated.model_dump(), indent=2), encoding="utf-8")
            return validated.model_copy(deep=True)
