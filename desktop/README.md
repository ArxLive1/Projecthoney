# Projecthoney Desktop

**Created & Credited to ARX** · **License: MIT**

Projecthoney Desktop is a lightweight, transparent, external Roblox automation controller built with a **pure-stdlib Go backend** (`desktop/go/`), an **embedded modern Web UI** (`desktop/go/uiassets/`), and a **Python OpenCV + ONNX Runtime vision worker** (`desktop/vision/`).

- **100% External Automation:** Uses OS screen capture (`mss` / Win32 client rect) and OS input (`SendInput` scan codes) only. Zero Roblox client modification or memory injection.
- **Zero Black Console Windows on Windows:** Built with `-ldflags="-H=windowsgui -s -w"` and `CREATE_NO_WINDOW` subprocess spawning.
- **Instant Safety First:** Dedicated global **`F3` Emergency Stop** hotkey, automatic focus-loss pausing, and sub-millisecond held-key release.

---

## Architecture

| Component | Path | Responsibility |
| --- | --- | --- |
| Go Control Backend | `desktop/go/` | Pure-stdlib HTTP/WS server (`:8787`), Win32 DPI-aware Roblox window locator, non-blocking input controller (`SendInput` scan codes), global hotkeys (`F1`/`F2`/`F3`), Python worker supervisor |
| Embedded GUI | `desktop/go/uiassets/` | 4-tab Obsidian & Honey Amber interface (`Dashboard`, `Vision & AI`, `Settings`, `Troubleshooting Guide`) embedded via `go:embed` |
| Python Vision Worker | `desktop/vision/` | Per-Monitor V2 DPI-aware `mss` capture, YOLOv8/v11 ONNX Runtime detector, automatic OpenCV HSV fallback, click-through transparent overlay, synthetic test feed |
| External Config | `desktop/config.json` | Editable runtime configuration (validated & saved atomically by the Go server) |

---

## Prerequisites & Dependencies

### Go Backend (zero external Go packages)
- **Go 1.24+** (uses only the Go standard library — no `go get` dependencies)

### Python Vision Worker
- **Python 3.12+**
- Packages installed in the repository virtualenv (`.venv/`):
  - `opencv-python-headless`
  - `onnxruntime`
  - `numpy`
  - `mss`
  - `websockets`
  - `pytest` (for running the test suite)

Install OpenCV headless if missing:

```bash
uv pip install --python .venv/bin/python opencv-python-headless
```

---

## Building From Source

### Windows Executable (no black console window)

Build directly from `desktop/go/` with `-ldflags="-H=windowsgui -s -w"` so Windows launches the binary with PE Subsystem `2` (`IMAGE_SUBSYSTEM_WINDOWS_GUI`):

```bat
cd desktop\go
set GOOS=windows
set GOARCH=amd64
set CGO_ENABLED=0
go build -ldflags="-H=windowsgui -s -w" -o ..\dist\Projecthoney-Desktop.exe ./cmd/projecthoney-desktop
```

Or use the helper scripts in `desktop/scripts/`:
- `desktop/scripts/build_windows.bat` — builds `desktop/dist/Projecthoney-Desktop.exe`
- `desktop/scripts/run_desktop.bat` — launches the desktop app cleanly on Windows
- `desktop/scripts/build_all.sh` — cross-compiles both `Projecthoney-Desktop.exe` and `projecthoney-desktop-linux-amd64`

### Linux Executable

```bash
GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go -C desktop/go build -ldflags="-s -w" -o ../dist/projecthoney-desktop-linux-amd64 ./cmd/projecthoney-desktop
```

### Quick Self-Test

```bash
# Go backend
./desktop/dist/projecthoney-desktop-linux-amd64 --self-test

# Python vision worker
.venv/bin/python -m desktop.vision.worker --self-test
```

Both emit JSON containing `"credits": "ARX"` and `"status": "ok"`.

---

## Global Hotkeys & Emergency Stop (`F3`)

| Default Key | Action | Notes |
| --- | --- | --- |
| **`F3`** | **Emergency Stop** | Immediately flushes the input queue, releases all held keys & mouse buttons, enters `emergency_stopped`, and notifies the vision worker. |
| **`F1`** | **Toggle Pause / Resume** | Pauses or resumes automation cleanly (respects focus-loss protection). |
| **`F2`** | **Toggle Overlay** | Shows or hides the topmost click-through bounding-box overlay. |

On Windows, global hotkeys are registered via `RegisterHotKey` on a locked OS thread so **`F3`** responds even while Roblox holds focus. All keybinds can be remapped interactively inside the **Settings** tab and saved to `config.json`.

---

## Screen Scaling & DPI Tips

- **Per-Monitor V2 DPI Awareness:** Projecthoney Desktop calls `SetProcessDpiAwarenessContext(PER_MONITOR_AWARE_V2)` with fallbacks to `shcore.SetProcessDpiAwareness(2)` and `user32.SetProcessDPIAware()`. Capture coordinates match physical pixels across **100%, 125%, 150%, 175%, and 200%** Windows display scaling.
- **Multi-Monitor Negative Coordinates:** Displays placed left of or above your primary monitor use negative X/Y offsets. Capture bounds are clamped safely against the virtual desktop rect.
- **Windowed vs Fullscreen:** Use windowed or borderless Roblox for exact client-rect detection (`GetClientRect` + `ClientToScreen`) and reliable topmost overlay rendering.
- **Recalibrating Regions:** Normalized `screen_regions` values (`0.0–1.0`) adapt automatically to any resolution. Hover inside the **Vision & AI** preview canvas to read exact cursor coordinates when adjusting zones.

---

## `config.json` Reference

Default location: `desktop/config.json` (override with `--config <path>`).

### `app`
| Key | Default | Description |
| --- | --- | --- |
| `name` | `"Projecthoney Desktop"` | Application display name |
| `version` | `"1.0.0"` | Application version |
| `credits` | `"ARX"` | Creator attribution |
| `host` | `"127.0.0.1"` | Local loopback bind address |
| `port` | `8787` | HTTP & WebSocket server port |
| `open_gui_on_start` | `true` | Automatically open default browser to the GUI |

### `keybinds`
| Key | Default | Description |
| --- | --- | --- |
| `emergency_stop` | `"F3"` | Instant kill-switch & input release |
| `toggle_pause` | `"F1"` | Toggle running / paused state |
| `toggle_overlay` | `"F2"` | Toggle click-through transparent overlay |
| `move_forward` / `left` / `backward` / `right` | `"W"` / `"A"` / `"S"` / `"D"` | Movement scan-code keys |
| `jump` | `"Space"` | Jump key |
| `interact` | `"E"` | Interact key |
| `camera_left` / `camera_right` | `","` / `"."` | Camera rotation keys |

### `safety`
| Key | Default | Description |
| --- | --- | --- |
| `pause_on_focus_loss` | `true` | Transition to `paused_focus_loss` when Roblox loses focus |
| `auto_resume_on_focus` | `false` | Automatically resume when Roblox regains focus |
| `release_inputs_on_pause` | `true` | Release all held keys and mouse buttons on pause |
| `roblox_window_titles` | `["Roblox"]` | Allowed window title matches |
| `roblox_process_names` | `["RobloxPlayerBeta.exe", "Windows10Universal.exe"]` | Allowed process names |

### `vision`
| Key | Default | Description |
| --- | --- | --- |
| `confidence_threshold` | `0.40` | Minimum confidence score for kept detections |
| `iou_threshold` | `0.45` | Non-maximum suppression (NMS) IoU threshold |
| `target_fps` | `30` | Target capture & inference frame rate |
| `model_path` | `"../models/yolov8n_bss.onnx"` | Drop-in YOLOv8/v11 `.onnx` model path |
| `hybrid_cv_fallback` | `true` | Enable OpenCV HSV detector when no ONNX model is loaded |
| `overlay_enabled` | `false` | Initial state of transparent bounding-box overlay |
| `overlay_opacity` | `0.88` | Overlay opacity (`0.10–1.00`) |
| `capture_source` | `"roblox"` | `"roblox"` for live capture or `"synthetic"` for demo/CI feed |

### `screen_regions`
Normalized `{ label, enabled, x, y, w, h }` rectangles relative to the physical Roblox client area:
- `active_capture` (`0.0, 0.0, 1.0, 1.0`) — Full Roblox Client Area
- `field_play_area` (`0.06, 0.14, 0.88, 0.74`) — Field & Token Detection Zone
- `top_hud_bars` (`0.20, 0.01, 0.60, 0.09`) — Pollen & Health HUD Strip
- `hotbar_slots` (`0.25, 0.89, 0.50, 0.10`) — Bottom Action Hotbar

### `automation`
| Key | Default | Description |
| --- | --- | --- |
| `pattern` | `"e_lol"` | Gather movement pattern name |
| `pattern_width` | `5` | Pattern loop width |
| `move_speed` | `28.0` | Base movespeed (studs/sec) |
| `mouse_hold_gather` | `true` | Hold left mouse button while gathering |
| `seek_detected_tokens` | `true` | Steer toward detected high-priority tokens |
| `target_priority` | `["token_link", "ability_token", "rare_drop", "beesmas_snowflake", "pollen_bubble", "hazard"]` | Priority ordering |

---

## Troubleshooting Summary

See the **Troubleshooting Guide** tab inside the GUI for full expandable steps:

1. **DPI & Scaling:** Match physical pixel capture with Per-Monitor V2 awareness; prefer windowed/borderless Roblox and recalibrate normalized `screen_regions` if HUD layouts differ.
2. **Permissions & UIPI Focus:** Run Projecthoney Desktop at the same elevation level as Roblox (standard user recommended). On macOS enable Screen Recording & Accessibility; on Linux use X11/XWayland for live capture (`synthetic` works headless and on Wayland).
3. **Antivirus & SmartScreen False Positives:** Unsigned Go `windowsgui` and Python/PyInstaller builds often trigger heuristic warnings. Verify SHA-256 checksums against GitHub Releases, build from source for full transparency, submit false positives to Microsoft Defender, or optionally add a folder exclusion in Windows Security at your own discretion.
4. **ONNX Models & Transparent Overlay:** Drop YOLOv8/v11 `.onnx` models (with optional `<stem>.classes.json`) into `models/`, or rely on automatic OpenCV HSV fallback. Windows overlays use `WS_EX_TRANSPARENT | WS_EX_NOACTIVATE` so clicks pass through without stealing focus; headless Linux safely degrades to metadata tracking.

---

## Credits & License

- **Created & Credited to:** **ARX**
- **Repository:** [ArxLive1/Projecthoney](https://github.com/ArxLive1/Projecthoney)
- **License:** MIT (see root [`LICENSE`](../LICENSE))
