<img src="assets/projecthoney-logo.svg" width="72" height="72" alt="Projecthoney 3-Honeycomb Logo">

# Projecthoney Desktop (`v0.7.0-alpha`)

**Created &amp; Credited to ARX** · **License: MIT** · **[Roadmap](../ROADMAP.md)**

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.7.0-alpha`).** Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases (native macOS &amp; Linux desktop builds coming later). Stable backups are preserved on branches [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable) and [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable).

Projecthoney Desktop runs as its **own native Windows PC application window** powered by Microsoft Edge WebView2 (`github.com/jchv/go-webview2`), a **Go control backend** (`desktop/go/`), an **in-memory embedded 6-tab UI** (`desktop/go/uiassets/`), and a **Python OpenCV + ONNX Runtime vision &amp; gameplay worker** (`desktop/vision/`).

- **True Native Desktop Window on Windows:** Zero browser tabs, zero localhost website, zero listening TCP ports, and zero black console windows (`-ldflags="-H=windowsgui -s -w"` + `CREATE_NO_WINDOW`).
- **Anonymous OS Pipe IPC:** Go communicates directly with the bundled `projecthoney-vision.exe` (or fallback Python worker) over anonymous `stdin`/`stdout` NDJSON pipes (`--pipe`) — closing the desktop app immediately closes the pipe with zero orphan processes.
- **100% External Automation:** Uses OS screen capture (`auto` / `mss` / `window_direct` `PrintWindow` / `wgc_dxgi`) and OS input (`SendInput` scan codes) only. Zero Roblox client modification or memory injection.
- **Instant Safety First:** Dedicated global **`F3` Emergency Stop** hotkey (always active even while locally locked), same-session RDP isolation, Shift-Lock &amp; menu guards, disconnect/loading grace timers, and automatic focus-loss pausing.

---

## Architecture

| Component | Path | Responsibility |
| --- | --- | --- |
| Native Go Desktop App | `desktop/go/` | WebView2 native window (`SetHtml` + `__phBridgeCall` in-memory RPC), Win32 DPI-aware &amp; session-isolated Roblox locator, AI Gather &amp; 8-pattern non-blocking input controller (`SendInput` scan codes), PBKDF2-HMAC-SHA256 `localauth`, 12-check `diagnostics` Auto-Doctor, global hotkeys (`F1`/`F2`/`F3`), anonymous pipe worker supervisor (dynamic overlay toggle — no `--no-overlay`), GitHub Releases updater, plus optional `--headless-server` mode |
| Embedded 6-Tab GUI | `desktop/go/uiassets/` | Obsidian &amp; Honey Amber interface with **Green (ON) / Red (OFF) toggle switches** (**Dashboard**, **Gather &amp; Presets**, **Timers &amp; Beesmas**, **Vision &amp; AI**, **Settings**, **Self-Troubleshooter**) compiled via `go:embed` and inlined by `BuildNativeHTML()` (`< 300 KB`) |
| Standalone Vision &amp; AI Worker | `desktop/vision/` | Per-Monitor V2 DPI-aware capture (`auto`/`mss`/`window_direct`/`wgc_dxgi` + `PrintWindow` black-frame fallback + annotated live preview JPEG), bundled `models/yolov8n_bss.onnx` spatial detector + OpenCV HSV fusion, TemporalTokenTracker, pure-Win32 ctypes topmost click-through overlay (zero Tcl/Tk!), buff bar detector, UI guards, `AIGatherController` (Blue/Red/White/Mixed), no-reset A\* pathfinder (17 fields), Smart Planters+ v2, Quests v2, Beesmas 2026, and utility tools |
| Bundled ONNX Model | `desktop/models/` | Ready-to-run `yolov8n_bss.onnx` spatial 20×20 patch-grid detector + `yolov8n_bss.classes.json` (32 BSS token classes) |
| External Config | `desktop/config.json` | Editable runtime configuration (validated &amp; saved atomically by the Go backend) |

---

## What's New in `v0.7.0-alpha`

### 5 Friend-Feedback Fixes
1. **Real Bundled `yolov8n_bss.onnx` + OpenCV Fusion:** Pure-Python generated spatial 20×20 patch-grid ONNX detector bundled alongside OpenCV HSV fusion so detection works out of the box (`onnx_model_bundled: true` in `--self-test`).
2. **Pure-Win32 Live Token Overlay (`F2`, ON by Default):** Removed the Go supervisor `--no-overlay` flag bug and replaced Tcl/Tk on Windows with a pure Win32 ctypes layered click-through window showing bounding boxes, confidence pills, AI Target Lock vector line, and active Hive AI badge.
3. **`PrintWindow` Black-Screen Fix &amp; Live Camera Preview:** Adds `window_direct` (`PrintWindow`) capture mode, automatic fallback in `auto` mode when `mss` returns black frames, Vision Health diagnostics strip, live camera snapshot preview (`status.preview_frame`), and **Capture Test Frame** button.
4. **Revolution-Style Hive AI Token Gathering (`ai_gather`):** Default movement pattern upgraded to `ai_gather` with 1-click **Blue**, **Red** (Precise Target sniper hold), **White** (Triangulate &amp; Marks), and **Mixed** Hive AI cards, Auto-Sprinkler (`slot 1–7`), Drift Compensation to Field Anchor, Eco/Loot modes, Duped Token Priority, Hazard Spike Dodge, Auto-Convert Bag (`50–100%`), 8 Token Category Priority toggles, and 5 opt-in Hotbar Auto-Use Toys.
5. **12-Check Interactive Auto-Doctor, Green/Red Switches &amp; Local Auth Lock:**
   - Every toggle switch renders **Emerald Green (`ON`)** / **Crimson Red (`OFF`)** with explicit `ON`/`OFF` text pills and plain-English descriptions.
   - **Self-Troubleshooter** runs 12 live plain-English checks with **Run Full System Check**, **Auto-Fix All Issues**, individual **Auto-Fix Now** buttons, and **Copy Diagnostic Report**.
   - Optional **On-Device Local Account Lock** stores PBKDF2-HMAC-SHA256 (`210,000` iterations, random salt) in `%LOCALAPPDATA%\Projecthoney\local_account.json` and enforces HTTP `423 Locked` on mutating routes while **never blocking `POST /api/emergency-stop` (`F3`)**.

---

## Building From Source

### Windows Native Desktop Executable (`Projecthoney-Desktop.exe`)

```bat
cd desktop\go
set GOOS=windows
set GOARCH=amd64
set CGO_ENABLED=0
go build -ldflags="-H=windowsgui -s -w" -o ..\dist\Projecthoney-Desktop.exe ./cmd/projecthoney-desktop
```

### Standalone Vision Worker (`projecthoney-vision.exe`)

Automatically generates `desktop/models/yolov8n_bss.onnx` if absent and bundles `desktop/models/` inside the executable:

```bash
python desktop/scripts/build_pyinstaller_vision.py
```

### Linux Executable (Headless / CI)

```bash
GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go -C desktop/go build -ldflags="-s -w" -o ../dist/projecthoney-desktop-linux-amd64 ./cmd/projecthoney-desktop
```

### CLI Flags

| Flag | Purpose |
| --- | --- |
| *(none on Windows)* | Launches the native WebView2 desktop window with zero TCP ports and `--pipe` IPC to the vision worker |
| `--headless-server` | Runs the loopback HTTP/WebSocket control server instead of a native WebView2 window (Linux/macOS/CI) |
| `--config <path>` | Overrides the default `desktop/config.json` path |
| `--port <n>` | Overrides the loopback port in headless mode (`> 0` selects headless server mode) |
| `--no-browser` | Disables browser launching (forces headless server mode on Windows) |
| `--no-spawn-vision` | Disables automatic spawning of the vision worker subprocess |
| `--self-test` | Emits JSON health check (`"version": "0.7.0-alpha"`, `"credits": "ARX"`, `"status": "ok"`) and exits |

---

## API &amp; Native Bridge Routes

All requests work identically via `window.__phBridgeCall` (native WebView2, zero open ports) or HTTP in `--headless-server` mode:
- `GET /api/status`, `GET /api/window/locate`
- `GET /api/config`, `POST /api/config`, `POST /api/config/reset`
- `POST /api/control`, `POST /api/emergency-stop` *(always allowed, even when locked!)*
- `GET /api/presets`, `POST /api/presets` (`activate`, `duplicate`, `rename`, `delete`, `import`, `export`)
- `POST /api/gameplay/action` (`plan_route`, `compile_pattern`, `harvest_planter`, `place_planter`, `claim_station`, `solve_memory_match`, `inspect_models`, `reset_timers`, `check_auto_jelly`, `plan_auto_feed`, `capture_preview`)
- `GET /api/diagnostics/run`, `POST /api/diagnostics/run`, `POST /api/diagnostics/autofix`
- `GET /api/auth/status`, `POST /api/auth/setup`, `POST /api/auth/login`, `POST /api/auth/lock`, `POST /api/auth/toggle-startup-lock`, `POST /api/auth/reset-local`
- `GET /api/updates/check`, `POST /api/updates/check`

---

## Global Hotkeys &amp; Emergency Stop (`F3`)

| Default Key | Action | Notes |
| --- | --- | --- |
| **`F3`** | **Emergency Stop** | Immediately flushes the input queue, releases all held keys &amp; mouse buttons, enters `emergency_stopped`, and bypasses local app lock. |
| **`F1`** | **Toggle Pause / Resume** | Pauses or resumes automation cleanly (respects focus-loss protection). |
| **`F2`** | **Toggle Overlay** | Dynamically shows or hides the pure-Win32 topmost click-through bounding-box overlay. |

---

## Credits &amp; License

- **Created &amp; Credited to:** **ARX**
- **Repository:** [ArxLive1/Projecthoney](https://github.com/ArxLive1/Projecthoney)
- **License:** MIT (see root [`LICENSE`](../LICENSE))
