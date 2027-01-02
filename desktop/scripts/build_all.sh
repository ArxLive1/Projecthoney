#!/usr/bin/env bash
# Projecthoney Desktop - Cross-Platform Go Binary Build Script
# MIT License - Copyright (c) 2026 ARX

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DESKTOP_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
GO_DIR="${DESKTOP_DIR}/go"
DIST_DIR="${DESKTOP_DIR}/dist"

mkdir -p "${DIST_DIR}"

echo "[Projecthoney Desktop] Building Linux amd64 binary (headless IPC + pipe mode)..."
(
  cd "${GO_DIR}"
  GOOS=linux GOARCH=amd64 CGO_ENABLED=0 \
    go build -trimpath -buildvcs=false -ldflags="-s -w" \
    -o "${DIST_DIR}/projecthoney-desktop-linux-amd64" \
    ./cmd/projecthoney-desktop
)
chmod +x "${DIST_DIR}/projecthoney-desktop-linux-amd64"

echo "[Projecthoney Desktop] Building Windows amd64 native WebView2 GUI binary (-H=windowsgui)..."
(
  cd "${GO_DIR}"
  GOOS=windows GOARCH=amd64 CGO_ENABLED=0 \
    go build -trimpath -buildvcs=false -ldflags="-H=windowsgui -s -w" \
    -o "${DIST_DIR}/Projecthoney-Desktop.exe" \
    ./cmd/projecthoney-desktop
)

echo "[Projecthoney Desktop] Built Go artifacts:"
ls -lh "${DIST_DIR}/projecthoney-desktop-linux-amd64" "${DIST_DIR}/Projecthoney-Desktop.exe"
echo "[Projecthoney Desktop] Note: build standalone projecthoney-vision(.exe) with: python desktop/scripts/build_pyinstaller_vision.py"
echo "[Projecthoney Desktop] Note: Windows CI builds both binaries into the Projecthoney-Desktop-Windows-x64 artifact."
