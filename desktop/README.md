<img src="assets/projecthoney-logo.svg" width="72" height="72" alt="Projecthoney 3-Honeycomb Logo">

# Projecthoney Desktop (`v0.8.2-alpha`)

**Created &amp; Credited to ARX** · **License: MIT** · **[Roadmap](../ROADMAP.md)**

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.8.2-alpha`).** Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases (native macOS &amp; Linux desktop builds coming later). Stable backups are preserved on branches [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable), [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable), [`backup/v0.7.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.7.0-alpha-stable), [`backup/v0.8.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.8.0-alpha-stable), and [`backup/v0.8.1-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.8.1-alpha-stable).

Projecthoney Desktop runs as its **own native Windows PC application window** powered by Microsoft Edge WebView2 (`github.com/jchv/go-webview2`), a **Go control backend** (`desktop/go/`), an **in-memory embedded 6-tab UI** (`desktop/go/uiassets/`), and a **Python OpenCV + ONNX Runtime vision &amp; gameplay worker** (`desktop/vision/`).

- **True Native Desktop Window on Windows:** Zero browser tabs, zero localhost website, zero listening TCP ports (unless you opt into the password-protected Remote Progress Dashboard), and zero black console windows (`-ldflags="-H=windowsgui -s -w"` + `CREATE_NO_WINDOW`).
- **Compact Revolution-Sized Window (`720×500`, min `560×400`):** Single-row compact header + tablist with a live **Always on Top** toggle (`HWND_TOPMOST`) and **Revo Size** quick preset.
- **Anonymous OS Pipe IPC:** Go communicates directly with the bundled `projecthoney-vision.exe` (or fallback Python worker) over anonymous `stdin`/`stdout` NDJSON pipes (`--pipe`) — closing the desktop app immediately closes the pipe with zero orphan processes.
- **100% External Automation:** Uses OS screen capture (`auto` / `mss` / `window_direct` `PrintWindow` / `wgc_dxgi`) and OS input (`SendInput` scan codes, `SetCursorPos` cursor anchoring) only. Zero Roblox client modification or memory injection.
- **Instant Safety First:** Hybrid 40 Hz `GetAsyncKeyState` + `RegisterHotKey` global **`F1`/`F2`/`F3`** hotkeys (dedicated **`F3` Emergency Stop** even when locked or via Remote Dashboard; **`F1`** clears F3 latch &amp; relaunches), same-session RDP isolation, Shift-Lock &amp; menu guards, disconnect/loading grace timers, and automatic focus-loss pausing with focus-armed launch.

---

## Architecture

| Component | Path | Responsibility |
| --- | --- | --- |
| Native Go Desktop App | `desktop/go/` | WebView2 native window (`720×500` default, live `AlwaysOnTop`, `SetHtml` + `__phBridgeCall` in-memory RPC), Win32 DPI-aware &amp; session-isolated Roblox locator + `FocusWindow`, AI Gather &amp; 8-pattern non-blocking input controller (`SendInput` scan codes, `MoveCursor`/`ClickAt`, `hold_reengage`/`rapid_click` left-click), PBKDF2-HMAC-SHA256 `localauth`, 12-check `diagnostics` Auto-Doctor + `PH-DIAG-v1-...` bundle/decoder, hybrid 40 Hz global hotkeys (`F1`/`F2`/`F3`) with live `UpdateKeybinds`, anonymous pipe worker supervisor, `updater` (SHA-256 local staging &amp; rollback), `wikisync` (BSS Wiki &amp; cross-macro sync), optional `remotedash` (password-protected mobile web dashboard), plus `--headless-server` mode |
| Embedded 6-Tab GUI | `desktop/go/uiassets/` | Compact Obsidian &amp; Honey Amber interface with **Offline Font &amp; Typography Overhaul** (`Segoe UI Variable`, `Cascadia Code`, `Bahnschrift`, `Trebuchet MS`, `Consolas`, `Reset Font`), **Offline-Safe Appearance Studio** (5 `light-dark()` themes, 16 multi-niche animations, 6 font vibes, accent picker + 6 swatches, speed/density/glass-opacity sliders, Pause/Play Motion + Eco-Pause When Roblox Focused, disk-backed GIF/WebP/video upload ≤ 8 MB, 4 floating stickers ≤ 512 KB each), **F3 Relaunch Alert Banner**, **Live Macro Phase/Zone/Sprinkler Pills**, **Custom Auto-Buy Treats**, **Send Troubleshoot Code to ARX (`PH-DIAG-v1-...`) &amp; Decoder**, **Smart Update Notification Bar**, **Green (ON) / Red (OFF) toggle switches**, direct WebView2 RPC wire fallback, compiled via `go:embed` and inlined by `BuildNativeHTML()` (`< 400 KB`) |
| Standalone Vision &amp; AI Worker | `desktop/vision/` | Per-Monitor V2 DPI-aware capture (`auto`/`mss`/`window_direct`/`wgc_dxgi` + `PrintWindow` black-frame fallback + deduplicated live preview JPEG), bundled `models/yolov8n_bss.onnx` spatial detector + OpenCV HSV fusion, TemporalTokenTracker, dedicated-thread pure-Win32 ctypes topmost ClearType click-through overlay with focus gating &amp; window cutout regions (`RGN_DIFF`, zero Tcl/Tk!), buff bar detector, UI guards, screen-aware `MacroCycleController` (`detect_screen_location`, `detect_sprinkler_state`, `plan_field_travel_legs`, `plan_return_to_hive_legs`, `plan_auto_buy_treats`), `AIGatherController` (Blue/Red/White/Mixed), no-reset A\* pathfinder (17 fields), Smart Planters+ v2, Quests v2, Beesmas 2026, and utility tools |
| Bundled ONNX Model | `desktop/models/` | Ready-to-run `yolov8n_bss.onnx` spatial 20×20 patch-grid detector + `yolov8n_bss.classes.json` (32 BSS token classes) |
| External Config | `desktop/config.json` | Editable runtime configuration (validated &amp; saved atomically by the Go backend) |

---

## What's New in `v0.8.2-alpha`

1. **Send Troubleshoot Code to ARX (`PH-DIAG-v1-...`) &amp; Local Decoder:** 1-click redacted diagnostic bundle (`GET /api/diagnostics/bundle`) with Windows/Unix home-path redaction (`%USERPROFILE%`, `$HOME`), zlib + base64url encoding, allowlisted pre-filled GitHub Issue launch (`POST /api/ui/open-url`), and a local paste-to-decode viewer (`POST /api/diagnostics/decode`, zip-bomb-safe `256 KB` cap).
2. **Reliable Global `F1` / `F2` / `F3` Hotkeys &amp; F3 Relaunch:** 40 Hz `GetAsyncKeyState` + `RegisterHotKey` hybrid listener (`220ms` shared debounce) with live `UpdateKeybinds`, focus-armed Start (`auto_resume_on_focus: true` by default), `F1` / `relaunch` clearing the F3 latch immediately, an in-app **Reset F3 &amp; Relaunch (`F1`)** alert banner, and window `keydown` guards (blocking Edge `F1` help).
3. **Real Win32 Left-Click, Auto-Sprinkler Detection &amp; Smooth Sweep Lanes:** Viewport cursor anchoring (`SetCursorPos`), `ClickAt`, `Hold + Auto Re-Engage` / `Rapid Left-Click` / `Off` modes, hotbar sprinkler tier + field water-mist detection (with 45s re-check), and smooth `e_lol`-style sweep lanes replacing rapid random WASD twitching.
4. **Screen-Aware Revolution Macro Cycle (`Hive ↔ Field ↔ Make Honey`):** Detects `[E]` prompts, `in_field` / `hive_hub` / `unknown` zone, and flower balance; adds **Hive Slot (`1–6`)**, **Return Mode** (`reset` fastest vs `walk` no-reset), **Max Gather Minutes (`1–60`)**, and **Sprinkler Type** (`auto`/`supreme`/`diamond`/`golden`/`silver`/`basic`) controls with live Dashboard pills.
5. **Custom Auto-Buy Treats:** Buy any custom amount (`1–10,000,000`, quick chips `1k` / `10k` / `100k`) with optional auto-walk to the Treat Shop and auto-feed after buying (`buy_treats` / `plan_auto_buy_treats`).
6. **Offline Font &amp; Typography Overhaul:** Crisp Windows system stacks (`Segoe UI Variable`, `Cascadia Code`, `Bahnschrift`, `Trebuchet MS`, `Consolas`), ClearType Win32 overlay fonts (`Segoe UI`, quality `5`), **`Reset Font`** button, and WCAG-friendly readability fixes.

*(Also keeps all `v0.8.1-alpha`, `v0.8.0-alpha`, and `v0.7.0-alpha` capabilities: 16 multi-niche animations, disk-backed GIF/WebP/video backdrops ≤ 8 MB, 4 floating stickers ≤ 512 KB, Appearance Studio + Eco-Pause, compact `720×500` window with Always on Top, local SHA-256 update staging/rollback, Smart Update banner, BSS Wiki &amp; cross-macro sync, Remote Progress Dashboard, Hive AI Gather, bundled `yolov8n_bss.onnx`, `PrintWindow` fallback, 12-check Auto-Doctor, and on-device local app lock.)*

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
| `--self-test` | Emits JSON health check (`"version": "0.8.2-alpha"`, `"credits": "ARX"`, `"status": "ok"`) and exits |

---

## API &amp; Native Bridge Routes

All requests work identically via `window.__phBridgeCall` / WebView2 RPC (native WebView2, zero open ports) or HTTP in `--headless-server` mode:
- `GET /api/status`, `GET /api/window/locate`
- `GET /api/config`, `POST /api/config`, `POST /api/config/reset`
- `POST /api/control` (`start`, `resume`, `relaunch`, `pause`, `toggle_pause`, `set_overlay`, `set_always_on_top`, `simulate_focus`, `shutdown`), `POST /api/emergency-stop` *(always allowed, even when locked!)*
- `GET /api/presets`, `POST /api/presets` (`activate`, `duplicate`, `rename`, `delete`, `import`, `export`)
- `POST /api/gameplay/action` (`plan_route`, `compile_pattern`, `harvest_planter`, `place_planter`, `claim_station`, `solve_memory_match`, `inspect_models`, `reset_timers`, `check_auto_jelly`, `plan_auto_feed`, `buy_treats`, `plan_auto_buy_treats`, `capture_preview`)
- `GET /api/diagnostics/run`, `POST /api/diagnostics/run`, `POST /api/diagnostics/autofix`, `GET /api/diagnostics/bundle`, `POST /api/diagnostics/decode`
- `POST /api/ui/open-url` *(strictly allowlisted to `https://github.com/ArxLive1/Projecthoney/...`)*
- `GET /api/auth/status`, `POST /api/auth/setup`, `POST /api/auth/login`, `POST /api/auth/lock`, `POST /api/auth/toggle-startup-lock`, `POST /api/auth/reset-local`
- `GET /api/updates/check`, `POST /api/updates/check`, `POST /api/updates/stage`, `POST /api/updates/rollback`
- `GET /api/wikisync/status`, `POST /api/wikisync/sync`
- `GET /api/ui/background`, `POST /api/ui/background`, `GET /api/ui/background/raw` *(HTTP raw stream, `Cache-Control: no-store`)*
- `GET /api/ui/sprites`, `POST /api/ui/sprites` *(up to 4 floating PNG/GIF/WebP/JPEG stickers, ≤ 512 KB raw each)*
- `GET /api/remote/status`, `POST /api/remote/toggle` *(remote server exposes `/`, `/api/remote/login`, `/api/remote/logout`, `/api/remote/summary`, `/api/remote/control`)*

---

## Global Hotkeys &amp; Emergency Stop (`F3`)

| Default Key | Action | Notes |
| --- | --- | --- |
| **`F3`** | **Emergency Stop** | Immediately flushes the input queue, releases all held keys &amp; mouse buttons, enters `emergency_stopped`, and bypasses local app lock. |
| **`F1`** | **Start / Pause &amp; Relaunch** | Pauses or resumes automation cleanly; clears any active `F3` Emergency Stop latch and relaunches immediately (respects focus-armed start). |
| **`F2`** | **Toggle Overlay** | Dynamically shows or hides the pure-Win32 topmost ClearType click-through bounding-box overlay. |

---

## Credits &amp; License

- **Created &amp; Credited to:** **ARX**
- **Repository:** [ArxLive1/Projecthoney](https://github.com/ArxLive1/Projecthoney)
- **License:** MIT (see root [`LICENSE`](../LICENSE))
