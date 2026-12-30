<img src="assets/projecthoney-logo.svg" width="72" height="72" alt="Projecthoney 3-Honeycomb Logo">

# Projecthoney Desktop (`v0.8.0-alpha`)

**Created &amp; Credited to ARX** · **License: MIT** · **[Roadmap](../ROADMAP.md)**

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.8.0-alpha`).** Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases (native macOS &amp; Linux desktop builds coming later). Stable backups are preserved on branches [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable), [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable), and [`backup/v0.7.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.7.0-alpha-stable).

Projecthoney Desktop runs as its **own native Windows PC application window** powered by Microsoft Edge WebView2 (`github.com/jchv/go-webview2`), a **Go control backend** (`desktop/go/`), an **in-memory embedded 6-tab UI** (`desktop/go/uiassets/`), and a **Python OpenCV + ONNX Runtime vision &amp; gameplay worker** (`desktop/vision/`).

- **True Native Desktop Window on Windows:** Zero browser tabs, zero localhost website, zero listening TCP ports (unless you opt into the password-protected Remote Progress Dashboard), and zero black console windows (`-ldflags="-H=windowsgui -s -w"` + `CREATE_NO_WINDOW`).
- **Compact Revolution-Sized Window (`720×500`, min `560×400`):** Single-row compact header + tablist with a live **Always on Top** toggle (`HWND_TOPMOST`) and **Revo Size** quick preset.
- **Anonymous OS Pipe IPC:** Go communicates directly with the bundled `projecthoney-vision.exe` (or fallback Python worker) over anonymous `stdin`/`stdout` NDJSON pipes (`--pipe`) — closing the desktop app immediately closes the pipe with zero orphan processes.
- **100% External Automation:** Uses OS screen capture (`auto` / `mss` / `window_direct` `PrintWindow` / `wgc_dxgi`) and OS input (`SendInput` scan codes) only. Zero Roblox client modification or memory injection.
- **Instant Safety First:** Dedicated global **`F3` Emergency Stop** hotkey (always active even while locally locked or via Remote Dashboard), same-session RDP isolation, Shift-Lock &amp; menu guards, disconnect/loading grace timers, and automatic focus-loss pausing.

---

## Architecture

| Component | Path | Responsibility |
| --- | --- | --- |
| Native Go Desktop App | `desktop/go/` | WebView2 native window (`720×500` default, live `AlwaysOnTop`, `SetHtml` + `__phBridgeCall` in-memory RPC), Win32 DPI-aware &amp; session-isolated Roblox locator, AI Gather &amp; 8-pattern non-blocking input controller (`SendInput` scan codes), PBKDF2-HMAC-SHA256 `localauth`, 12-check `diagnostics` Auto-Doctor, global hotkeys (`F1`/`F2`/`F3`), anonymous pipe worker supervisor, `updater` (SHA-256 local staging &amp; rollback), `wikisync` (BSS Wiki &amp; cross-macro sync), optional `remotedash` (password-protected mobile web dashboard), plus `--headless-server` mode |
| Embedded 6-Tab GUI | `desktop/go/uiassets/` | Compact Obsidian &amp; Honey Amber interface with 5 `light-dark()` themes, reduced-motion-safe animated CSS backgrounds, custom image upload (≤ 120 KB), **Smart Update Notification Bar**, **Green (ON) / Red (OFF) toggle switches** (**Dashboard**, **Gather &amp; Presets**, **Timers &amp; Beesmas**, **Vision &amp; AI**, **Settings**, **Self-Troubleshooter**), direct WebView2 RPC wire fallback, compiled via `go:embed` and inlined by `BuildNativeHTML()` (`< 300 KB`) |
| Standalone Vision &amp; AI Worker | `desktop/vision/` | Per-Monitor V2 DPI-aware capture (`auto`/`mss`/`window_direct`/`wgc_dxgi` + `PrintWindow` black-frame fallback + deduplicated live preview JPEG), bundled `models/yolov8n_bss.onnx` spatial detector + OpenCV HSV fusion, TemporalTokenTracker, dedicated-thread pure-Win32 ctypes topmost click-through overlay with focus gating &amp; window cutout regions (`RGN_DIFF`, zero Tcl/Tk!), buff bar detector, UI guards, `AIGatherController` (Blue/Red/White/Mixed), no-reset A\* pathfinder (17 fields), Smart Planters+ v2, Quests v2, Beesmas 2026, and utility tools |
| Bundled ONNX Model | `desktop/models/` | Ready-to-run `yolov8n_bss.onnx` spatial 20×20 patch-grid detector + `yolov8n_bss.classes.json` (32 BSS token classes) |
| External Config | `desktop/config.json` | Editable runtime configuration (validated &amp; saved atomically by the Go backend) |

---

## What's New in `v0.8.0-alpha`

1. **Click-Safety &amp; WebView2 RPC Fixes:** Hidden tab panels &amp; `#app-bg-layer` use `pointer-events: none` (zero intercepted clicks); `app.js` adds a direct `window.chrome.webview.postMessage` RPC wire fallback eliminating the async WebView2 bind race; DOM updates use `dataset.sig` guards to stop telemetry churn; Win32 overlay runs on a dedicated GUI thread, stays hidden until Roblox is focused &amp; running (or HUD calibration is active), returns `HTTRANSPARENT` / `MA_NOACTIVATE`, and subtracts `Projecthoney Desktop` window rects (`RGN_DIFF`).
2. **Compact Revolution-Sized Window (`720×500`) &amp; Always on Top:** Default window size `720×500` (min `560×400`), compact single-row header + tablist, **Revo Size (`720×500`)** quick button, and live **On Top** Green/Red switch in both header and **Settings**.
3. **Local Update Staging, Verification &amp; Rollback:** Downloads `SHA256SUMS.txt` + archive, verifies SHA-256 before extraction (blocking mismatches, zip-slip, and symlinks), backs up existing files while preserving `config.json`, writes `apply-staged-update.bat`, and offers 1-click **Rollback Last Update**.
4. **Smart Update Notifications:** In-app notification bar displaying urgency (`optional`, `game_patch`, `critical_fix`), version, recommendation summary, **Stage Update**, and persistent **Dismiss**.
5. **Bee Swarm Wiki &amp; Cross-Macro Sync:** Queries the BSS Fandom MediaWiki API and latest release tags for `nosyliam/revolution-macro` &amp; `NatroTeam/NatroMacro` (`5s` timeout, cached locally in `wiki_sync_cache.json`, with offline 2026 Beesmas baseline fallback).
6. **Themes, Animated Backgrounds &amp; Custom Upload:** 5 `light-dark()` color themes (`obsidian_amber`, `midnight_blue`, `crimson_scorch`, `gummy_nebula`, `emerald_clover`), 2 compositor-only CSS animations (`honeycomb_pulse`, `golden_particles`, disabled under `prefers-reduced-motion: reduce`), dim opacity slider (`0.50–0.98`), and client-side resized/compressed JPEG background uploader (≤ 120 KB).
7. **Password-Protected Remote Progress Dashboard:** Optional self-contained mobile web dashboard (`127.0.0.1` or `0.0.0.0`, default port `8790`) authenticated against your on-device local account (HMAC-SHA256 `HttpOnly` cookie, 12h TTL, per-IP rate limiting, live telemetry summary, `pause`/`resume`/**`F3 Emergency Stop`**; refuses to enable without local auth configured and auto-stops on auth reset).

*(Also keeps all `v0.7.0-alpha` capabilities: Hive AI Gather, bundled `yolov8n_bss.onnx` + OpenCV fusion, `PrintWindow` fallback, live camera preview, 12-check Auto-Doctor with 1-click Auto-Fix, Green/Red switches, and on-device local app lock.)*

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
| `--self-test` | Emits JSON health check (`"version": "0.8.0-alpha"`, `"credits": "ARX"`, `"status": "ok"`) and exits |

---

## API &amp; Native Bridge Routes

All requests work identically via `window.__phBridgeCall` / WebView2 RPC (native WebView2, zero open ports) or HTTP in `--headless-server` mode:
- `GET /api/status`, `GET /api/window/locate`
- `GET /api/config`, `POST /api/config`, `POST /api/config/reset`
- `POST /api/control` (`start`, `resume`, `pause`, `toggle_pause`, `set_overlay`, `set_always_on_top`, `simulate_focus`, `shutdown`), `POST /api/emergency-stop` *(always allowed, even when locked!)*
- `GET /api/presets`, `POST /api/presets` (`activate`, `duplicate`, `rename`, `delete`, `import`, `export`)
- `POST /api/gameplay/action` (`plan_route`, `compile_pattern`, `harvest_planter`, `place_planter`, `claim_station`, `solve_memory_match`, `inspect_models`, `reset_timers`, `check_auto_jelly`, `plan_auto_feed`, `capture_preview`)
- `GET /api/diagnostics/run`, `POST /api/diagnostics/run`, `POST /api/diagnostics/autofix`
- `GET /api/auth/status`, `POST /api/auth/setup`, `POST /api/auth/login`, `POST /api/auth/lock`, `POST /api/auth/toggle-startup-lock`, `POST /api/auth/reset-local`
- `GET /api/updates/check`, `POST /api/updates/check`, `POST /api/updates/stage`, `POST /api/updates/rollback`
- `GET /api/wikisync/status`, `POST /api/wikisync/sync`
- `GET /api/ui/background`, `POST /api/ui/background`
- `GET /api/remote/status`, `POST /api/remote/toggle` *(remote server exposes `/`, `/api/remote/login`, `/api/remote/logout`, `/api/remote/summary`, `/api/remote/control`)*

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
