# Contributing to Projecthoney

**Credits: ARX** · **License: MIT**

Thanks for helping make **Projecthoney** easier, safer, and more accurate for everyone!

## Ground Rules

- **100% External Automation Only:** Screen capture and OS keyboard/mouse inputs only. Do not add Roblox memory reading, DLL hooking, or cookie handling.
- **Zero Paid Cloud APIs:** Keep computer vision and pathfinding 100% local.
- **Zero Secrets:** Never commit `.env`, `.projecthoney_secrets.json`, personal emails, API keys, or Discord webhook URLs.

## Local Development Setup

### Studio (`revmacro/`)
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[desktop,dev]"
```

### Native Desktop App (`desktop/`)
Requires **Go 1.24+** and **Python 3.12+** with OpenCV headless & ONNX Runtime:
```bash
uv pip install --python .venv/bin/python opencv-python-headless onnxruntime mss websockets numpy pillow pytest pyinstaller
bash desktop/scripts/build_all.sh
```

See [`desktop/README.md`](desktop/README.md) for Windows `.exe` builds and architecture details.

## Running Checks Before Opening a PR

```bash
go -C desktop/go vet ./...
go -C desktop/go test -race ./...
GOOS=windows GOARCH=amd64 go -C desktop/go vet ./...
node --check desktop/go/uiassets/static/app.js
pytest desktop/tests/ -v
pytest tests/ -v   # includes tests/test_security.py secret & email scan
```

## Reporting Issues

Use the structured forms on the **[Issues](https://github.com/ArxLive1/Projecthoney/issues/new/choose)** page and remove any personal credentials or webhook URLs from logs before submitting.
