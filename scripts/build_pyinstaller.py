"""Build a standalone zero-Python executable with PyInstaller into dist/."""

from __future__ import annotations

import hashlib
import importlib.util
import os
import platform
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from revmacro.core.security import scan_directory_for_secrets  # noqa: E402

DIST_DIR = REPO_ROOT / "dist"
WORK_DIR = REPO_ROOT / "build" / "pyinstaller"
ENTRYPOINT = REPO_ROOT / "revmacro" / "cli.py"

REQUIRED_HIDDEN_IMPORTS = (
    "revmacro.server",
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.websockets_impl",
    "uvicorn.lifespan.on",
)

OPTIONAL_HIDDEN_IMPORTS = (
    "mss",
    "pynput",
    "pynput.keyboard",
    "pynput.mouse",
)

OPTIONAL_COLLECT_SUBMODULES = (
    "mss",
    "pynput",
)


def _target_name_and_filename() -> tuple[str, str]:
    """Return (PyInstaller --name stem, expected output filename in dist/)."""
    if sys.platform == "win32":
        return "Projecthoney", "Projecthoney.exe"
    if sys.platform == "darwin":
        arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "amd64"
        name = f"Projecthoney-macos-{arch}"
        return name, name
    # Keep dist/Projecthoney-linux-amd64 reserved for the Go launcher test.
    name = "Projecthoney-Standalone-linux-amd64"
    return name, name


def _module_available(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build() -> Path:
    findings = scan_directory_for_secrets(REPO_ROOT)
    if findings:
        print(f"ABORTING BUILD — secret scanner found {len(findings)} issue(s): {findings}", file=sys.stderr)
        sys.exit(1)
    print("[security] Repository scan clean (0 secrets found).")

    if not _module_available("PyInstaller"):
        print("PyInstaller is not installed. Install it with: pip install '.[build]'", file=sys.stderr)
        sys.exit(1)

    name_stem, out_filename = _target_name_and_filename()
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    add_data_args = [
        f"{REPO_ROOT / 'revmacro' / 'web'}{os.pathsep}revmacro/web",
        f"{REPO_ROOT / 'profiles'}{os.pathsep}profiles",
    ]

    hidden_imports = list(REQUIRED_HIDDEN_IMPORTS)
    skipped_optional: list[str] = []
    for mod in OPTIONAL_HIDDEN_IMPORTS:
        if _module_available(mod):
            hidden_imports.append(mod)
        else:
            skipped_optional.append(mod)

    collect_submodules = [mod for mod in OPTIONAL_COLLECT_SUBMODULES if _module_available(mod)]

    if skipped_optional:
        print(f"[build] Skipping unavailable optional module(s): {', '.join(skipped_optional)}")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--clean",
        "--noconfirm",
        "--name",
        name_stem,
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(WORK_DIR),
        "--specpath",
        str(WORK_DIR),
        "--paths",
        str(REPO_ROOT),
    ]
    ico_path = REPO_ROOT / "desktop" / "assets" / "projecthoney.ico"
    if sys.platform == "win32" and ico_path.is_file():
        cmd.extend(["--icon", str(ico_path)])
        print(f"[build] Embedding icon: {ico_path.relative_to(REPO_ROOT)}")
    for data_spec in add_data_args:
        cmd.extend(["--add-data", data_spec])
    for mod in hidden_imports:
        cmd.extend(["--hidden-import", mod])
    for mod in collect_submodules:
        cmd.extend(["--collect-submodules", mod])
    cmd.append(str(ENTRYPOINT))

    print(f"[build] Building standalone binary -> dist/{out_filename}")
    subprocess.run(cmd, cwd=REPO_ROOT, check=True)

    out_path = DIST_DIR / out_filename
    if not out_path.is_file():
        print(f"Expected output binary not found: {out_path}", file=sys.stderr)
        sys.exit(1)

    digest = _sha256_file(out_path)
    size_mib = out_path.stat().st_size / (1024 * 1024)
    print(f"[done] Built {out_path.relative_to(REPO_ROOT)} size={size_mib:.2f} MiB sha256={digest}")
    return out_path


if __name__ == "__main__":
    build()
