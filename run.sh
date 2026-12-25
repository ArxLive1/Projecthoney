#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "============================================================"
echo "  Open Revolution Macro v0.2.0 (Credits: ARX)"
echo "  100% Local External Automation — No Injection"
echo "============================================================"

if [ ! -x ".venv/bin/python" ]; then
  if command -v uv >/dev/null 2>&1; then
    echo "[setup] Creating Python 3.12 virtual environment with uv..."
    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -e ".[dev]"
  elif command -v python3 >/dev/null 2>&1 && python3 -c 'import sys, venv; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
    echo "[setup] Creating virtual environment with python3..."
    python3 -m venv .venv
    .venv/bin/pip install -e ".[dev]"
  else
    echo "[error] Python 3.11+ (with venv) or uv was not found." >&2
    echo "        Install Python 3.11+ (on Debian/Ubuntu also install python3-venv) or uv:" >&2
    echo "          curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
    echo "        Then re-run ./run.sh" >&2
    exit 1
  fi
fi

exec .venv/bin/python -m revmacro.cli "$@"
