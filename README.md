# Open Revolution Macro

**Credits: ARX**

> **[Download `OpenRevolutionMacro.exe` (Latest Release — No Python Needed!)](https://github.com/ArxLive1/open-revolution-macro/releases/latest)** · **[Full Step-by-Step User Install Guide (`INSTALL.md`)](INSTALL.md)**

An open-source, transparent, cross-platform AI Bee Swarm Simulator macro built from scratch in Python 3.12 with a live FastAPI + WebSocket Studio UI.

Created to offer an inspectable, customizable, and higher-precision alternative to closed-source binaries like `RevolutionMacro.exe`, covering **Blue, Red, White, and Mixed** hive playstyles.

---

## Key Improvements & Features

- **Hybrid AI Vision + Temporal TTL Tracker (`revmacro/vision/`)**:
  - Combines drop-in YOLOv8/v11 `.onnx` detection (`models/`) with a fast vectorized NumPy/Pillow color-blob detector and NMS fusion.
  - Tracks persistent `track_id`, velocity, duped status, and remaining `estimated_ttl_sec`, filtering out unreachable tokens before wasting movement.
  - Extracts bag fill percentage and day/night ambient luminance directly from RGB frames.
- **Hive-Specialized Utility-Curve Gathering (`revmacro/gather/`)**:
  - Ships 4 deeply tuned presets in `profiles/`:
    - **`blue_pine_meta`** — Pine Tree anchor drift control, Pop Star bubble/balloon burst multiplier, tight tether guard.
    - **`red_scorch_precise`** — Pepper/Rose/Strawberry boosting, shortest-arc **Precise 3-target sniper solver**, Scorch Star flame overdrive.
    - **`white_gummy_vector`** — Spider/Pineapple/Coconut, **Vector Mark centroid & Triangulate alignment**, elevated Duped token hunter, Gummy Star bursts.
    - **`mixed_progression`** — Multi-field progression rotation with quests, bug runs, Smart Planters+, dispensers, and Night Vic Hop.
  - Draggable piecewise/linear/exponential scoring curves (`distance_curve`, `cluster_curve`, `tether_curve`, `ttl_urgency_curve`) with live 5-scenario benchmarking against blind pattern-only gathering.
- **Haste-Compensated Patterns & AST-Safe Python DSL (`revmacro/patterns/`)**:
  - 8 built-in patterns (`e_lol`, `pine_tide_drift`, `stationary_mark`, `super_cat`, `corner_x_snake`, `diamonds`, `kettle`, `figure_eight`).
  - Scales hold durations inversely by effective movespeed (`base_movespeed`, Haste 0–10, Bear Morph, Oil) so field geometry stays identical across buff spikes.
  - Supports custom JSON waypoints and strictly AST-whitelisted Python scripts.
- **No-Reset A\* Map Pathfinder (`revmacro/navigation/`)**:
  - Weighted directed topological graph covering Hive, all 17 fields, Red/Blue/Yellow Cannons, Mountain Top Portal, 35-Bee Gate, Dispensers, and Quest Givers.
  - Routes directly task-to-task via cannon-glides and ledges without resetting character (preserving balloons, flames, and buff stacks) while respecting bee-count gates.
- **Fault-Tolerant Automation (`revmacro/automation/`)**:
  - **Smart Planters+**: Optimizes 3 slots across 14 planters and 5 nectars. Missing planters are isolated to their single slot and never block sibling harvests or replants.
  - **Quests & Bug Runs**: Tracks bear quests and mob respawn timers across no-reset routes.
  - **Dispensers**: Cooldown tracker for Wealth Clock, Dispensers, and hourly Mondo Chick.
  - **AI Vic Hop**: Nighttime HUD luminance preemption, 6-field patrol routing, circular spike-dodge combat strafing, and deduplicated server hopping.
- **Modern Studio UI (`revmacro/web/`)**:
  - Live 20Hz canvas overlay, interactive curve editor, 5-scenario benchmark dashboard, Pattern Lab, clickable A\* map router, automation panel, honey/hr chart, Discord webhook embed preview, and JSON Profile Import/Export.

---

## Quick Start (`v0.2.0`)

New here? Follow the **[Full Step-by-Step User Install Guide (`INSTALL.md`)](INSTALL.md)** for SmartScreen tips, macOS permissions, Linux X11 notes, checksum verification, and troubleshooting.

### Option 1: Standalone Zero-Python Executables (Recommended)

Grab the ready-to-run standalone binary for your OS from **[GitHub Releases](https://github.com/ArxLive1/open-revolution-macro/releases/latest)** — **no Python installation required**:

- **Windows (x64):** **`OpenRevolutionMacro.exe`** — double-click to launch! Python 3.12, AI vision, Studio UI, and `mss`/`pynput` capture are all built inside. Auto-opens `http://127.0.0.1:8765` (falls back cleanly if busy), logs errors to `%LOCALAPPDATA%\OpenRevolutionMacro\userdata\launch.log`, and pauses on error instead of flashing shut. *(SmartScreen: click **More info → Run anyway** for unsigned open-source builds.)*
- **macOS (Apple Silicon):** **`OpenRevolutionMacro-macos-arm64`** — run `xattr -d com.apple.quarantine` + `chmod +x`, and allow **Screen Recording** & **Accessibility** in System Settings.
- **Linux (x64):** **`OpenRevolutionMacro-Standalone-linux-amd64`** — `chmod +x` and run (X11 / XWayland needed for live desktop capture).
- **Lightweight Alternative:** **`OpenRevolutionMacro-WebInstaller.exe`** (~2.8 MB Go launcher that auto-downloads standalone Python 3.12 via `uv` if Python isn't installed).
- **Verify integrity:** Compare against `SHA256SUMS.txt` attached to every release, or run `--self-test` on any downloaded binary.

Note: **Open Revolution Macro is 100% external automation** (screen capture + OS input only — **zero Roblox client or memory injection**).

### Option 2: One-Click Source Launchers

Clone the repo and run:
- **Windows:** Double-click `Run-OpenRevolution.bat` (auto-bootstraps `uv` + Python 3.12 if missing)
- **macOS / Linux:** `chmod +x run.sh && ./run.sh`

### Option 3: Manual Python Setup (Simulator / Dev Mode)

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
revmacro --host 127.0.0.1 --port 8765
```

### In-Game Roblox Checklist & Live Desktop Mode

Before switching to live capture, set Roblox to **100% display scaling**, **Classic** camera mode, **Default (Keyboard+Mouse)** movement, **Shift Lock Off**, and equip your sprinkler in **Hotbar Slot 1**. Set your exact `base_movespeed` (without Haste) and `bee_count` in your Hive Profile (**Import / Export** or `userdata/profiles/*.json`).

To run from source with live capture (`mss` + `pynput`):
```bash
pip install -e ".[desktop]"
revmacro --desktop
```

Switch the bottom-left sidebar **Runtime Adapter** dropdown from **`Physics Simulator`** to **`Desktop (mss + pynput)`**.
Global safety hotkeys:
- **`F1`**: Start / Pause
- **`F3`**: Emergency Stop (immediately releases all held keys)

See **[INSTALL.md](INSTALL.md)** for full setup steps, user-data paths, updating, and troubleshooting.

### Live In-App Pattern & Script Executor

Open the **Pattern & Script Executor** tab in the Studio UI to choose a quick preset (`Pine Box Sweep`, `Precise Micro-Hold`, `Triangulate Star`, `Corner Drift Reset`) or write your own AST-sandboxed Python DSL script (`move`, `turn`, `wait`, `anchor`), preview haste-compensated geometry, and click **Execute Live in Macro** (`POST /api/patterns/execute`) to run it immediately.

### Building Executables From Source

```bash
# Standalone zero-Python PyInstaller binary for your current OS
python scripts/build_pyinstaller.py

# Lightweight Go WebInstallers + dist/SHA256SUMS.txt
python scripts/build_executables.py
```

Both builders run the repository secret audit before packaging.

### Custom ONNX Vision Models

Drop YOLOv8/v11 `.onnx` weights into `models/` (see [models/README.md](models/README.md) for tensor specs and class mapping). `ONNXDetector` automatically activates and fuses predictions with `HybridCVDetector`.

---

## Running Tests

```bash
pytest -v
```

---

## Project Structure

```text
open-revolution-macro/
├── INSTALL.md             # Beginner-friendly v0.2.0 install & setup guide
├── LICENSE
├── SECURITY.md            # Security, secret-isolation & privacy policy
├── Run-OpenRevolution.bat # Windows one-click source launcher (auto uv + Py 3.12)
├── run.sh                 # macOS / Linux one-click source launcher
├── pyproject.toml
├── launcher/              # Go WebInstaller source (go.mod, main.go)
├── scripts/               # build_pyinstaller.py, build_executables.py
├── models/
│   └── README.md
├── profiles/
│   ├── blue_pine_meta.json
│   ├── red_scorch_precise.json
│   ├── white_gummy_vector.json
│   └── mixed_progression.json
├── revmacro/
│   ├── __init__.py
│   ├── cli.py
│   ├── server.py
│   ├── core/          # bss_data, models, config, security, webhooks, orchestrator
│   ├── adapters/      # base, desktop (mss/pynput), simulator
│   ├── vision/        # detector (ONNX + CV), tracker, hud
│   ├── gather/        # curves, presets, scorer, benchmark
│   ├── patterns/      # library, engine (haste scaling + safe AST DSL)
│   ├── navigation/    # graph, pathfinder (A* no-reset)
│   ├── automation/    # planters, quests, dispensers, vichop
│   └── web/           # index.html, styles.css, app.js
└── tests/
```

---

## Security & Privacy (Safe to Share)

- **100% Local AI**: Vision, utility-curve scoring, patterns, and pathfinding require **no paid cloud API keys**, no billing accounts, and no Roblox cookies.
- **Automatic Secret Isolation**: Optional Discord webhook URLs are stripped from `profiles/*.json` and stored only in git-ignored `.revmacro_secrets.json` (`0600` permissions) or `.env` (see [SECURITY.md](SECURITY.md) and [.env.example](.env.example)).
- **Automated Leak Scan**: Run `pytest tests/test_security.py -v` anytime before pushing changes.

---

## Credits

**ARX** — Creator & lead credits for Open Revolution Macro.

Released under the [MIT License](LICENSE).
