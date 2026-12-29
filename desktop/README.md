<img src="assets/projecthoney-logo.svg" width="72" height="72" alt="Projecthoney 3-Honeycomb Logo">

# Projecthoney Desktop (`v0.6.0-alpha`)

**Created &amp; Credited to ARX** · **License: MIT**

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.6.0-alpha`).** Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases (macOS &amp; Linux native desktop builds coming later). Stable backup preserved on branch [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable).

Projecthoney Desktop runs as its **own native Windows PC application window** powered by Microsoft Edge WebView2 (`github.com/jchv/go-webview2`), a **Go control backend** (`desktop/go/`), an **in-memory embedded 6-tab UI** (`desktop/go/uiassets/`), and a **Python OpenCV + ONNX Runtime vision &amp; gameplay worker** (`desktop/vision/`).

- **True Native Desktop Window on Windows:** Zero browser tabs, zero localhost website, zero listening TCP ports, and zero black console windows (`-ldflags="-H=windowsgui -s -w"` + `CREATE_NO_WINDOW`).
- **Anonymous OS Pipe IPC:** Go communicates directly with the bundled `projecthoney-vision.exe` (or fallback Python worker) over anonymous `stdin`/`stdout` NDJSON pipes (`--pipe`) — closing the desktop app immediately closes the pipe with zero orphan processes.
- **100% External Automation:** Uses OS screen capture (`mss` / Win32 client rect, optional `wgc_dxgi` mode with graceful `mss` fallback) and OS input (`SendInput` scan codes) only. Zero Roblox client modification or memory injection.
- **Instant Safety First:** Dedicated global **`F3` Emergency Stop** hotkey, same-session RDP isolation, Shift-Lock &amp; menu guards, disconnect/loading grace timers, and automatic focus-loss pausing.

---

## Architecture

| Component | Path | Responsibility |
| --- | --- | --- |
| Native Go Desktop App | `desktop/go/` | WebView2 native window (`SetHtml` + `__phBridgeCall` in-memory RPC), Win32 DPI-aware &amp; session-isolated Roblox window locator, non-blocking input controller (`SendInput` scan codes), global hotkeys (`F1`/`F2`/`F3`), anonymous pipe worker supervisor, GitHub Releases update checker, plus optional `--headless-server` mode for Linux/CI |
| Embedded 6-Tab GUI | `desktop/go/uiassets/` | Obsidian &amp; Honey Amber interface (**Dashboard**, **Gather &amp; Presets**, **Timers &amp; Beesmas**, **Vision &amp; AI**, **Settings**, **Troubleshooting Guide**) compiled via `go:embed` and inlined into a single HTML document by `BuildNativeHTML()` |
| Standalone Vision &amp; Gameplay Worker | `desktop/vision/` | Per-Monitor V2 DPI-aware capture (`auto`/`mss`/`wgc_dxgi`), YOLOv8/v11 ONNX Runtime detector &amp; model inspector, OpenCV HSV fallback, buff bar detector, UI/client health guards, 4 hive presets, haste-compensated patterns + safe AST DSL, no-reset A\* pathfinder (17 fields), Smart Planters+ v2 (16 planters), Quests v2, Beesmas 2026 &amp; Blooms (9 stations), utility tools, and click-through transparent overlay |
| External Config | `desktop/config.json` | Editable runtime configuration (validated &amp; saved atomically by the Go backend) |

---

## Phases 1–3 Features in `v0.6.0-alpha`

### Phase 1 — Capture, RDP Safety, Guards &amp; Update Channels
- **RDP Session Safety (`safety.current_session_only`):** Uses `ProcessIdToSessionId` on Windows so Projecthoney Desktop skips Roblox windows belonging to other RDP/Windows sessions and displays the active `Session ID` on the Dashboard.
- **Shift-Lock &amp; Menu Guards (`shift_lock_guard`, `close_menus_before_travel`):** Detects stuck Shift-Lock and open menus before field travel; tracks client health (`ok`, `disconnected`, `stuck_loading`, `updating`) with configurable `disconnect_grace_sec` (`15–600s`).
- **Capture Mode &amp; HUD Calibration:** Switch `vision.capture_mode` between `auto`, `mss`, and `wgc_dxgi` (graceful `mss` fallback) and toggle `hud_calibration_overlay`.
- **`.onnx` Model Manager:** Inspects `models/` and `vision.model_path` for `.onnx` weights (size, short SHA-256, active flag, backend) via **Refresh Models**.
- **Read-Only Update Checker (`updates.channel`):** Checks GitHub Releases (`ArxLive1/Projecthoney`) across `alpha` / `beta` / `stable` channels while ignoring drafts and `"NOT READY"` releases. Includes SHA-256 verification helpers.

### Phase 2 — Presets, Buff Bar, Patterns &amp; No-Reset A\* Pathfinder
- **Hive Presets Manager:** 4 built-in presets (`blue_pine_meta`, `red_scorch_precise`, `white_gummy_vector`, `mixed_progression`) with Activate, Duplicate, Rename, Delete (custom only), and Import/Export JSON modal (`<dialog>`).
- **Live Buff Bar Telemetry:** Detects Haste (`0–10`), Bear Morph, Oil, Super Smoothie, Star Passive (`pop_star`, `scorching_star`, `gummy_star`, `none`), and computes Effective Movespeed.
- **8 Haste-Compensated Patterns &amp; Safe Python DSL:** `e_lol`, `corner_x_snake`, `super_cat`, `fork`, `kettle`, `stationary`, `lines`, `slimline` scaled by effective movespeed, plus an AST-whitelisted DSL validator (`step()`, `turn()`, bounded `for`-range loops).
- **No-Reset A\* Pathfinder:** Weighted routing across all 17 BSS fields and 9 Beesmas stations with bee-count gate checks (`0–50`) that report `blocked` instead of entering infinite reset loops.

### Phase 3 — Smart Planters+ v2, Quests v2, Beesmas 2026 &amp; Utility Tools
- **Reorderable Task Priority Queue:** `planters`, `beesmas`, `quests`, `dispensers`, `bug_runs`, and `gather` with keyboard-accessible Up/Down buttons and live screen-reader announcements.
- **Smart Planters+ v2 (16 Planters):** Full support for Paper, Ticket, Plastic, Candy, Red Clay, Blue Clay, Tacky, Pesticide, Heat-Treated, Hydroponic, Petal, Planter of Plenty, Festive, Sticker, Gummy, and Classic planters across 3 isolated slots, 5 nectars, loot modes, and plain-English diagnostics.
- **Quests v2:** Strict `100%` turn-in guard, `pause_on_sticker_prompt`, and per-giver skip toggles across Polar Bear, Black Bear, Bucko Bee, Riley Bee, Brown Bear, Spirit Bear, and Bee Bear.
- **Beesmas 2026, Blooms &amp; Dispensers:** `menu_layout_mode` (`auto`/`grid_view`/`classic_list`), `pinned_quests_hud` center-band bag guard, Field Blooms + 3m Auto-Bloom Shaker (`slot 1–7`), all 9 holiday stations with Claim/Reset actions, plus 7 dispensers &amp; Bug Runs.
- **Utility Tools:** Auto-Jelly with Hive Combo Warning pause, Auto Feed Bee Grid View sequence planner (with mandatory close-menu post-step), and Memory Match perceptual hash solver.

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

Helper scripts in `desktop/scripts/`:
- `desktop/scripts/build_windows.bat`
- `desktop/scripts/run_desktop.bat`
- `desktop/scripts/build_all.sh`

### Standalone Vision Worker (`projecthoney-vision.exe`)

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
| `--headless-server` | Runs the loopback HTTP/WebSocket control server instead of a native WebView2 window (required on Linux/macOS and CI) |
| `--config <path>` | Overrides the default `desktop/config.json` path |
| `--port <n>` | Overrides the loopback port in headless mode (`> 0` selects headless server mode) |
| `--no-browser` | Disables browser launching (forces headless server mode on Windows) |
| `--no-spawn-vision` | Disables automatic spawning of the vision worker subprocess |
| `--self-test` | Emits JSON health check (`"version": "0.6.0-alpha"`, `"credits": "ARX"`, `"status": "ok"`) and exits |

---

## API &amp; Native Bridge Routes

All requests work identically via `window.__phBridgeCall` (native WebView2, zero open ports) or HTTP in `--headless-server` mode:
- `GET /api/status`, `GET /api/window/locate`
- `GET /api/config`, `POST /api/config`, `POST /api/config/reset`
- `POST /api/control`, `POST /api/emergency-stop`
- `GET /api/presets`, `POST /api/presets` (`activate`, `duplicate`, `rename`, `delete`, `import`, `export`)
- `POST /api/gameplay/action` (`plan_route`, `compile_pattern`, `harvest_planter`, `place_planter`, `claim_station`, `solve_memory_match`, `inspect_models`, `reset_timers`, `check_auto_jelly`, `plan_auto_feed`)
- `GET /api/updates/check`, `POST /api/updates/check`

---

## Global Hotkeys &amp; Emergency Stop (`F3`)

| Default Key | Action | Notes |
| --- | --- | --- |
| **`F3`** | **Emergency Stop** | Immediately flushes the input queue, releases all held keys &amp; mouse buttons, enters `emergency_stopped`, and notifies the vision worker. |
| **`F1`** | **Toggle Pause / Resume** | Pauses or resumes automation cleanly (respects focus-loss protection). |
| **`F2`** | **Toggle Overlay** | Shows or hides the topmost click-through bounding-box overlay. |

---

## `config.json` Sections (`v0.6.0-alpha`)

Default location: `desktop/config.json` (override with `--config <path>`):
- **`app`** — Name, version (`0.6.0-alpha`), credits (`ARX`), headless host/port, `open_gui_on_start`.
- **`keybinds`** — Customizable hotkeys &amp; movement keys.
- **`safety`** — `pause_on_focus_loss`, `auto_resume_on_focus`, `release_inputs_on_pause`, `current_session_only`, `shift_lock_guard`, `close_menus_before_travel`, `disconnect_grace_sec` (`15–600`), window titles &amp; process names.
- **`vision`** — Confidence/IoU thresholds, target FPS, `model_path`, `hybrid_cv_fallback`, `overlay_enabled`, `overlay_opacity`, `capture_source`, `capture_mode` (`auto`/`mss`/`wgc_dxgi`), `hud_calibration_overlay`.
- **`screen_regions`** — Normalized `[0.0–1.0]` rectangles (`active_capture`, `field_play_area`, `top_hud_bars`, `hotbar_slots`).
- **`automation`** — `field`, `bee_count`, `pattern` (8 patterns), `pattern_width`, `move_speed`, `haste_compensation`, `custom_pattern_dsl`, `mouse_hold_gather`, `seek_detected_tokens`, `target_priority`.
- **`presets`** — `active` preset ID and `saved` preset map (4 built-in presets + custom presets).
- **`gameplay`** — `task_priority`, `planters` (16 planters, 3 slots, loot mode), `quests` (strict 100%, sticker guard, skip list), `beesmas` (menu layout, pinned HUD, blooms, shaker slot, 9 stations), `dispensers` (7 items + bug runs), and `tools` (Auto-Jelly, Auto Feed Bee, Memory Match).
- **`updates`** — `channel` (`alpha`/`beta`/`stable`) and `check_on_startup`.

---

## Troubleshooting Summary

See the **Troubleshooting Guide** tab inside the desktop app for full expandable steps:
1. **DPI Scaling &amp; Multi-Monitor Coordinates**
2. **RDP Session Isolation, UIPI Elevation &amp; Global F3 Stop**
3. **Shift-Lock Guard, Grid View Menus &amp; Pinned Quests HUD**
4. **Windows SmartScreen &amp; Antivirus False Positives (`SHA256SUMS.txt`)**
5. **Local `.onnx` Models, OpenCV HSV &amp; Transparent Overlay**

---

## Credits &amp; License

- **Created &amp; Credited to:** **ARX**
- **Repository:** [ArxLive1/Projecthoney](https://github.com/ArxLive1/Projecthoney)
- **License:** MIT (see root [`LICENSE`](../LICENSE))
