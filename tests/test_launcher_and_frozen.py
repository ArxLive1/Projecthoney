"""Tests for Projecthoney v0.10.0-alpha CLI self-test, port fallback, frozen profile paths, and secrets."""

from __future__ import annotations

import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from revmacro.core import config as config_mod
from revmacro.core.config import ProfileStore
from revmacro.core.security import scan_directory_for_secrets

REPO_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_PRESET_IDS = {
    "blue_pine_meta",
    "red_scorch_precise",
    "white_gummy_vector",
    "mixed_progression",
}


def test_cli_self_test_json() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "revmacro.cli", "--self-test"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr!r}\nstdout={proc.stdout!r}"
    payload = json.loads(proc.stdout.strip())
    assert payload["status"] == "ok"
    assert payload["app"] == "Projecthoney"
    assert payload["version"] == "0.10.0-alpha"
    assert payload["credits"] == "ARX"


def test_pick_free_port_skips_occupied_port() -> None:
    from revmacro.cli import pick_free_port  # noqa: PLC0415

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
        occupied.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        occupied.bind(("127.0.0.1", 0))
        occupied.listen(1)
        occupied_port = occupied.getsockname()[1]

        free_port = pick_free_port("127.0.0.1", occupied_port)
        assert free_port > occupied_port

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as check:
            check.bind(("127.0.0.1", free_port))


def test_frozen_profile_store_uses_writable_user_data_dir(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_profiles = REPO_ROOT / "profiles"
    before_snapshot = {
        p.name: (p.stat().st_mtime_ns, p.read_bytes())
        for p in sorted(repo_profiles.glob("*.json"))
    }

    fake_userdata = tmp_path / "userdata"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.delenv("PROJECTHONEY_PROFILES_DIR", raising=False)
    monkeypatch.delenv("REVMACRO_PROFILES_DIR", raising=False)
    monkeypatch.setattr(config_mod, "default_user_data_dir", lambda: fake_userdata)

    store = ProfileStore()
    expected_dir = fake_userdata / "profiles"
    assert store.profiles_dir == expected_dir
    assert expected_dir.is_dir()

    seeded_files = {p.stem for p in expected_dir.glob("*.json")}
    assert EXPECTED_PRESET_IDS.issubset(seeded_files)
    loaded_ids = {p.id for p in store.list_profiles()}
    assert EXPECTED_PRESET_IDS.issubset(loaded_ids)

    profile = store.get_active()
    profile.description = "Frozen writable path test"
    store.save(profile)
    saved_disk = json.loads((expected_dir / f"{profile.id}.json").read_text(encoding="utf-8"))
    assert saved_disk["description"] == "Frozen writable path test"

    after_snapshot = {
        p.name: (p.stat().st_mtime_ns, p.read_bytes())
        for p in sorted(repo_profiles.glob("*.json"))
    }
    assert after_snapshot == before_snapshot


def test_repo_secret_scan_clean() -> None:
    assert scan_directory_for_secrets(REPO_ROOT) == []
