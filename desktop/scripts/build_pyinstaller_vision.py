"""Build standalone Projecthoney Desktop vision worker with PyInstaller.

Credits: ARX
Produces desktop/dist/projecthoney-vision.exe on Windows or
desktop/dist/projecthoney-vision on Linux/macOS using --onefile --noconsole.
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DESKTOP_DIR = REPO_ROOT / "desktop"
MODELS_DIR = DESKTOP_DIR / "models"
DEFAULT_ONNX = MODELS_DIR / "yolov8n_bss.onnx"
DEFAULT_CLASSES_JSON = MODELS_DIR / "yolov8n_bss.classes.json"
GEN_ONNX_SCRIPT = DESKTOP_DIR / "scripts" / "generate_default_onnx.py"
DIST_DIR = DESKTOP_DIR / "dist"
WORK_DIR = DESKTOP_DIR / "build" / "pyinstaller"
ENTRYPOINT = DESKTOP_DIR / "vision" / "worker.py"
BINARY_NAME = "projecthoney-vision"

REQUIRED_HIDDEN_IMPORTS = (
    "desktop",
    "desktop.vision",
    "desktop.vision.capture",
    "desktop.vision.detector",
    "desktop.vision.gameplay",
    "desktop.vision.overlay",
)

OPTIONAL_HIDDEN_IMPORTS = (
    "cv2",
    "onnxruntime",
    "mss",
    "websockets",
    "websockets.asyncio.client",
    "numpy",
    "PIL",
    "PIL.Image",
    "tkinter",
)

OPTIONAL_COLLECT_ALL = (
    "onnxruntime",
)

OPTIONAL_COLLECT_SUBMODULES = (
    "mss",
)


def _module_available(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_default_onnx() -> None:
    if DEFAULT_ONNX.is_file() and DEFAULT_CLASSES_JSON.is_file():
        return
    if not GEN_ONNX_SCRIPT.is_file():
        print(f"[build] Warning: missing {GEN_ONNX_SCRIPT}", file=sys.stderr)
        return
    print("[build] Generating default bundled ONNX model (yolov8n_bss.onnx)...")
    subprocess.run([sys.executable, str(GEN_ONNX_SCRIPT)], cwd=REPO_ROOT, check=True)


def build() -> Path:
    if not _module_available("PyInstaller"):
        print("PyInstaller is not installed. Install it with: pip install pyinstaller", file=sys.stderr)
        sys.exit(1)

    ensure_default_onnx()
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    hidden_imports = list(REQUIRED_HIDDEN_IMPORTS)
    skipped_optional: list[str] = []
    for mod in OPTIONAL_HIDDEN_IMPORTS:
        if _module_available(mod):
            hidden_imports.append(mod)
        else:
            skipped_optional.append(mod)

    collect_all = [pkg for pkg in OPTIONAL_COLLECT_ALL if _module_available(pkg)]
    collect_submodules = [pkg for pkg in OPTIONAL_COLLECT_SUBMODULES if _module_available(pkg)]

    if skipped_optional:
        print(f"[build] Skipping unavailable optional module(s): {', '.join(skipped_optional)}")

    mode = os.environ.get("PROJECTHONEY_PYINSTALLER_MODE", "onefile").strip().lower()
    if mode not in ("onefile", "onedir"):
        mode = "onefile"
    os.environ.setdefault("PYTHONHASHSEED", "0")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        f"--{mode}",
        "--noconsole",
        "--clean",
        "--noconfirm",
        "--name",
        BINARY_NAME,
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(WORK_DIR),
        "--specpath",
        str(WORK_DIR),
        "--paths",
        str(REPO_ROOT),
    ]
    if MODELS_DIR.is_dir() and DEFAULT_ONNX.is_file():
        cmd.append(f"--add-data={MODELS_DIR}{os.pathsep}models")
        print(f"[build] Bundling models directory: {MODELS_DIR.relative_to(REPO_ROOT)}")
    ico_path = REPO_ROOT / "desktop" / "assets" / "projecthoney.ico"
    if sys.platform == "win32" and ico_path.is_file():
        cmd.extend(["--icon", str(ico_path)])
        print(f"[build] Embedding icon: {ico_path.relative_to(REPO_ROOT)}")
    version_info = REPO_ROOT / "desktop" / "assets" / "vision_version_info.txt"
    if sys.platform == "win32" and version_info.is_file():
        cmd.extend(["--version-file", str(version_info)])
        print(f"[build] Embedding version info: {version_info.relative_to(REPO_ROOT)}")
    for pkg in collect_all:
        cmd.extend(["--collect-all", pkg])
    for pkg in collect_submodules:
        cmd.extend(["--collect-submodules", pkg])
    for mod in hidden_imports:
        cmd.extend(["--hidden-import", mod])
    cmd.append(str(ENTRYPOINT))

    out_filename = f"{BINARY_NAME}.exe" if sys.platform == "win32" else BINARY_NAME
    out_path = (DIST_DIR / BINARY_NAME / out_filename) if mode == "onedir" else (DIST_DIR / out_filename)
    print(f"[build] Projecthoney Desktop Vision (ARX, mode={mode}) -> {out_path.relative_to(REPO_ROOT)}")
    subprocess.run(cmd, cwd=REPO_ROOT, check=True)

    if not out_path.is_file():
        print(f"Expected output binary not found: {out_path}", file=sys.stderr)
        sys.exit(1)

    sha256 = _sha256_file(out_path)
    size_mib = out_path.stat().st_size / (1024 * 1024)
    print(f"[done] Built {out_path.relative_to(REPO_ROOT)} size={size_mib:.2f} MiB sha256={sha256}")
    return out_path


if __name__ == "__main__":
    build()
