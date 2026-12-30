<img src="assets/projecthoney-logo.svg" width="72" height="72" alt="Projecthoney 3-Honeycomb Logo">

# Projecthoney Desktop (`v0.8.1-alpha`)

**Created &amp; Credited to ARX** · **License: MIT** · **[Roadmap](../ROADMAP.md)**

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.8.1-alpha`).** Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases (native macOS &amp; Linux desktop builds coming later). Stable backups are preserved on branches [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable), [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable), [`backup/v0.7.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.7.0-alpha-stable), and [`backup/v0.8.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.8.0-alpha-stable).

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
| Embedded 6-Tab GUI | `desktop/go/uiassets/` | Compact Obsidian &amp; Honey Amber interface with **Offline-Safe Appearance Studio** (5 `light-dark()` themes, 16 multi-niche low-memory animations across 6 categories, 6 system font vibes, accent picker + 6 swatches, speed/density/glass-opacity sliders, Pause/Play Motion + Eco-Pause When Roblox Focused, disk-backed GIF/WebP/video upload ≤ 8 MB, 4 floating stickers ≤ 512 KB each), **Smart Update Notification Bar**, **Green (ON) / Red (OFF) toggle switches** (**Dashboard**, **Gather &amp; Presets**, **Timers &amp; Beesmas**, **Vision &amp; AI**, **Settings**, **Self-Troubleshooter**), direct WebView2 RPC wire fallback, compiled via `go:embed` and inlined by `BuildNativeHTML()` (`< 360 KB`) |
| Standalone Vision &amp; AI Worker | `desktop/vision/` | Per-Monitor V2 DPI-aware capture (`auto`/`mss`/`window_direct`/`wgc_dxgi` + `PrintWindow` black-frame fallback + deduplicated live preview JPEG), bundled `models/yolov8n_bss.onnx` spatial detector + OpenCV HSV fusion, TemporalTokenTracker, dedicated-thread pure-Win32 ctypes topmost click-through overlay with focus gating &amp; window cutout regions (`RGN_DIFF`, zero Tcl/Tk!), buff bar detector, UI guards, `AIGatherController` (Blue/Red/White/Mixed), no-reset A\* pathfinder (17 fields), Smart Planters+ v2, Quests v2, Beesmas 2026, and utility tools |
| Bundled ONNX Model | `desktop/models/` | Ready-to-run `yolov8n_bss.onnx` spatial 20×20 patch-grid detector + `yolov8n_bss.classes.json` (32 BSS token classes) |
| External Config | `desktop/config.json` | Editable runtime configuration (validated &amp; saved atomically by the Go backend) |

---

## What's New in `v0.8.1-alpha`

1. **16 Multi-Niche Low-Memory Background Animations (6 Categories):**
   - **Pro Studio:** Liquid Gold Silk (`liquid_gold_silk`), Glass Bokeh Lounge (`glass_bokeh`).
   - **Bee Swarm:** Honeycomb Pulse (`honeycomb_pulse`), Golden Pollen (`golden_particles`), Pollen &amp; Busy Bees (`pollen_bees`), Hive Mind Neural (`hive_mind_neural`).
   - **Space:** Saturn Orrery (`saturn_orrery`), Earth Horizon Orbit (`earth_horizon`), Nebula &amp; Star Shower (`nebula_star_shower`).
   - **Cozy:** Sky &amp; River Lanterns (`sky_lanterns`), Sakura Twilight (`sakura_twilight`), Midnight Rain on Glass (`rain_on_glass`).
   - **Coder:** Monokai/Matrix Stream (`coder_stream`), PCB Circuit Pulse (`circuit_nodes`).
   - **Roblox &amp; Custom:** Obby Studs &amp; Pads (`roblox_obby_studs`), Custom Floating Sprites (`custom_sprites`).
2. **Memory-Safe Animated Backdrops (≤ 8 MB, Disk-Backed) &amp; Blob URL Lifecycle:** Supports `image/gif`, `image/webp`, `image/png`, `image/jpeg`, `video/webm`, and `video/mp4` persisted atomically in `ui_background.bin` + `ui_background_meta.json` (zero steady-state Go RAM bloat; auto-migrates legacy `ui_background.json`; rejects SVG/HTML/external URLs) and served cleanly via `GET /api/ui/background/raw`.
3. **4 Custom Floating Stickers (`GET`/`POST /api/ui/sprites`):** Upload up to 4 PNG/GIF/WebP/JPEG stickers (≤ 512 KB raw each, disk-backed in `ui_sprites.json`, SVG rejected) layered directly behind transparent cards.
4. **Offline-Safe Appearance Studio:** 6 system font vibes (`clean_sans`, `coder_mono`, `hacker_term`, `cyber_display`, `playful_round`, `retro_arcade`), custom accent color picker + 6 swatches, `anim_speed` (`0.25–3.0`), `anim_intensity` (`0.25–2.0`), and `card_opacity` (`0.45–1.0`) sliders, translucent cards &amp; glow toggles, **Pause/Play Motion** button (WCAG 2.2.2) + `prefers-reduced-motion` support, and **Eco-Pause When Roblox Focused** (0% background CPU while farming).

*(Also keeps all `v0.8.0-alpha` &amp; `v0.7.0-alpha` capabilities: click-safety &amp; WebView2 RPC fallback, compact `720×500` window with Always on Top, local SHA-256 update staging/rollback, Smart Update banner, BSS Wiki &amp; cross-macro sync, Remote Progress Dashboard, Hive AI Gather, bundled `yolov8n_bss.onnx`, `PrintWindow` fallback, 12-check Auto-Doctor, and on-device local app lock.)*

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
| `--self-test` | Emits JSON health check (`"version": "0.8.1-alpha"`, `"credits": "ARX"`, `"status": "ok"`) and exits |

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
- `GET /api/ui/background`, `POST /api/ui/background`, `GET /api/ui/background/raw` *(HTTP raw stream, `Cache-Control: no-store`)*
- `GET /api/ui/sprites`, `POST /api/ui/sprites` *(up to 4 floating PNG/GIF/WebP/JPEG stickers, ≤ 512 KB raw each)*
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
