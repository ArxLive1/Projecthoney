"""Build self-contained cross-platform Go WebInstaller launchers into dist/."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from revmacro.core.security import scan_directory_for_secrets  # noqa: E402

PAYLOAD_PATH = REPO_ROOT / "launcher" / "payload.zip"
DIST_DIR = REPO_ROOT / "dist"

TOP_LEVEL_FILES = (
    "pyproject.toml",
    "LICENSE",
    "README.md",
    "SECURITY.md",
    ".env.example",
)

TARGETS = (
    ("windows", "amd64", "OpenRevolutionMacro-WebInstaller.exe"),
    ("darwin", "arm64", "OpenRevolutionMacro-WebInstaller-macos-arm64"),
    ("darwin", "amd64", "OpenRevolutionMacro-WebInstaller-macos-amd64"),
    ("linux", "amd64", "OpenRevolutionMacro-linux-amd64"),
)


def build_payload() -> int:
    PAYLOAD_PATH.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(PAYLOAD_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in TOP_LEVEL_FILES:
            p = REPO_ROOT / rel
            if p.is_file():
                zf.write(p, arcname=rel)
                count += 1

        models_readme = REPO_ROOT / "models" / "README.md"
        if models_readme.is_file():
            zf.write(models_readme, arcname="models/README.md")
            count += 1

        for prof in sorted((REPO_ROOT / "profiles").glob("*.json")):
            zf.write(prof, arcname=f"profiles/{prof.name}")
            count += 1

        for src in sorted((REPO_ROOT / "revmacro").rglob("*")):
            if not src.is_file():
                continue
            if "__pycache__" in src.parts or src.suffix in (".pyc", ".pyo"):
                continue
            arc = src.relative_to(REPO_ROOT).as_posix()
            zf.write(src, arcname=arc)
            count += 1
    return count


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    findings = scan_directory_for_secrets(REPO_ROOT)
    if findings:
        print(f"ABORTING BUILD — secret scanner found {len(findings)} issue(s): {findings}", file=sys.stderr)
        sys.exit(1)
    print("[security] Repository scan clean (0 secrets found).")

    count = build_payload()
    size_kb = PAYLOAD_PATH.stat().st_size / 1024.0
    print(f"[payload] Embedded {count} files into {PAYLOAD_PATH.relative_to(REPO_ROOT)} ({size_kb:.1f} KiB)")

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    checksums: list[str] = []

    for goos, goarch, out_name in TARGETS:
        out_path = DIST_DIR / out_name
        env = os.environ.copy()
        env["CGO_ENABLED"] = "0"
        env["GOOS"] = goos
        env["GOARCH"] = goarch
        cmd = ["go", "build", "-trimpath", "-ldflags=-s -w", "-o", str(out_path), "."]
        print(f"[build] {goos}/{goarch} -> dist/{out_name}")
        subprocess.run(cmd, cwd=REPO_ROOT / "launcher", env=env, check=True)
        digest = sha256_file(out_path)
        checksums.append(f"{digest}  {out_name}")
        print(f"        size={out_path.stat().st_size / (1024 * 1024):.2f} MiB sha256={digest[:16]}...")

    sums_path = DIST_DIR / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(checksums) + "\n", encoding="utf-8")
    print(f"[done] Wrote {sums_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
