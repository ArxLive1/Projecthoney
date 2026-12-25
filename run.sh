#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "============================================================"
echo "  Open Revolution Macro v0.1.0 (Credits: ARX)"
echo "  100% Local External Automation — No Injection"
echo "============================================================"

if [ ! -x ".venv/bin/python" ]; then
  if command -v uv >/dev/null 2>&1; then
    echo "[setup] Creating virtual environment with uv..."
    uv venv .venv
    uv pip install --python .venv/bin/python -e ".[dev]"
  elif command -v python3 >/dev/null 2>&1; then
    echo "[setup] Creating virtual environment with python3..."
    python3 -m venv .venv
    .venv/bin/pip install -e ".[dev]"
  else
    echo "[error] Python 3.11+ not found. Install Python 3.11+ and try again." >&2
    exit 1
  fi
fi

exec .venv/bin/python -m revmacro.cli "$@"
