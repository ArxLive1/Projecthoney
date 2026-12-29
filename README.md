<div align="center">
  <img src="desktop/assets/projecthoney-logo.svg" width="96" height="96" alt="Projecthoney 3-Honeycomb Logo">

  <h1>Projecthoney</h1>

  <p><strong>Native Windows Desktop App &amp; Open-Source AI Bee Swarm Simulator Macro</strong><br>
  Created &amp; Credited to <strong>ARX</strong></p>

  <p>
    <a href="https://github.com/ArxLive1/Projecthoney/releases/latest"><img src="https://img.shields.io/badge/Release-v0.6.0--alpha-e6a937?style=for-the-badge&logo=github&logoColor=141311" alt="Latest Release v0.6.0-alpha"></a>
    <img src="https://img.shields.io/badge/Platform-Windows%20Native%20Alpha-25221d?style=for-the-badge" alt="Platform Windows Native Alpha">
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-46c496?style=for-the-badge" alt="MIT License"></a>
    <img src="https://img.shields.io/badge/Safety-100%25%20External%20%C2%B7%20Zero%20Injection-1f7a53?style=for-the-badge" alt="100% External Zero Injection">
    <a href="https://github.com/ArxLive1/Projecthoney/actions/workflows/desktop.yml"><img src="https://github.com/ArxLive1/Projecthoney/actions/workflows/desktop.yml/badge.svg" alt="Desktop CI Status"></a>
  </p>

  <p>
    <a href="https://github.com/ArxLive1/Projecthoney/releases/latest"><strong>Download v0.6.0-alpha</strong></a> ·
    <a href="INSTALL.md"><strong>Beginner Setup Guide</strong></a> ·
    <a href="desktop/README.md"><strong>Desktop App Guide</strong></a> ·
    <a href="CHANGELOG.md"><strong>Changelog</strong></a> ·
    <a href="https://github.com/ArxLive1/Projecthoney/issues/new/choose"><strong>Report a Bug</strong></a>
  </p>
</div>

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.6.0-alpha`).** Non-native Studio/WebInstaller downloads have been removed while native desktop apps remain in Alpha development (macOS &amp; Linux native desktop builds coming later). Stable backup preserved on branch [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable).

> [!NOTE]
> **100% External Automation:** Projecthoney uses OS screen capture and keyboard/mouse input only — **zero Roblox client modification, zero DLL/memory injection, zero Roblox cookies, and zero paid cloud API keys**. Found a bug or have an idea? Open an [Issue](https://github.com/ArxLive1/Projecthoney/issues/new/choose).

---

## Get Started in 3 Steps (Windows — No Coding Required)

1. **Download** **[`Projecthoney-Desktop-Windows-x64.zip`](https://github.com/ArxLive1/Projecthoney/releases/latest)** from the latest release.
2. **Extract** the zip file (right-click → **Extract All…**) into any folder. Keep `Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, and `config.json` together.
3. **Run** **`Projecthoney-Desktop.exe`** (look for the 3-honeycomb icon). It opens as its own native Windows PC app — **no black terminal window, no browser tab, and no localhost port**.

*(If Windows SmartScreen shows "Windows protected your PC" on an unsigned open-source build, click **More info → Run anyway** after verifying against `SHA256SUMS.txt`.)*

### Safety Hotkeys

| Hotkey | Action |
| :---: | --- |
| **`F1`** | Start / Pause the macro |
| **`F2`** | Toggle the transparent click-through AI overlay |
| **`F3`** | **Instant Emergency Stop** — immediately releases all held keys &amp; mouse buttons |

> Projecthoney Desktop also **auto-pauses and releases inputs** whenever Roblox loses window focus or enters Shift-Lock/menu guards.

---

## Which Download Should I Pick?

| Download | OS | Description | Python Required? |
| --- | --- | --- | :---: |
| **[`Projecthoney-Desktop-Windows-x64.zip`](https://github.com/ArxLive1/Projecthoney/releases/latest)** | Windows x64 | **Native WebView2 Desktop App (Alpha)** — Go backend + OpenCV/ONNX vision worker + click-through overlay + 6-tab UI + global `F3` stop | **No** |
| **[`SHA256SUMS.txt`](https://github.com/ArxLive1/Projecthoney/releases/latest)** | All | SHA-256 verification checksums for the release archive | — |

*(Non-native Studio and WebInstaller binaries have been removed. Native macOS and Linux desktop builds are planned for a later Alpha release; developers can run from source via [`INSTALL.md`](INSTALL.md).)*

---

## Highlights (`v0.6.0-alpha` — Phases 1–3)

- **6-Tab Native Windows Desktop App (`desktop/`)** — Pure-Go backend (`SendInput` scan codes, `PER_MONITOR_AWARE_V2` DPI window tracking) with an embedded 6-tab WebView2 interface (**Dashboard**, **Gather &amp; Presets**, **Timers &amp; Beesmas**, **Vision &amp; AI**, **Settings**, **Troubleshooting Guide**) over zero-port anonymous `stdin`/`stdout` pipe IPC.
- **Phase 1 — Reliability, RDP &amp; UI Safety Guards** — Same-session Windows RDP filtering (`current_session_only`), Shift-Lock stuck detection (`shift_lock_guard`), close-menus-before-travel guard, configurable disconnect/loading grace timer (`disconnect_grace_sec`), `auto` / `mss` / `wgc_dxgi` capture mode selector, HUD calibration overlay toggle, and local `.onnx` model manager.
- **Phase 2 — Presets, Buff Bar, Haste Patterns &amp; No-Reset A\* Pathfinder** — 4 built-in Hive Presets (`blue_pine_meta`, `red_scorch_precise`, `white_gummy_vector`, `mixed_progression`) with Duplicate/Rename/Delete/Import/Export JSON modal, live top buff bar detector (Haste 0–10, Bear Morph, Oil, Super Smoothie, Star Passive, Effective Movespeed), 8 haste-compensated patterns, AST-safe custom Python DSL validator, and weighted no-reset routing across all 17 BSS fields with bee-count gate checks.
- **Phase 3 — Smart Planters+ v2, Quests v2, Beesmas 2026 &amp; Utility Tools** — Reorderable task priority queue (`planters`, `beesmas`, `quests`, `dispensers`, `bug_runs`, `gather`), 16-planter tracker (including Paper &amp; Ticket) with plain-English diagnostics, strict 100% quest turn-in + sticker guard + per-giver skip toggles, Grid View / Pinned Quests HUD guard / Field Blooms &amp; 9 Holiday Stations, Dispensers &amp; Bug Runs, Auto-Jelly Hive Combo warning pause, Auto Feed Bee Grid View sequence planner, Memory Match solver, and read-only GitHub Releases update channel checker (`alpha` / `beta` / `stable`).
- **Local OpenCV &amp; ONNX AI Vision (`desktop/vision/`)** — Runs YOLOv8/v11 `.onnx` models locally via `onnxruntime` with automatic OpenCV HSV fallback and an optional click-through transparent overlay showing live bounding boxes and confidence scores.

---

## Before You Press Start (Roblox Checklist)

- [ ] **Display Scaling:** Set Windows scaling to 100% (or let Projecthoney Desktop track Per-Monitor DPI automatically)
- [ ] **Camera Mode:** **Classic** (Roblox `Esc` → *Settings*)
- [ ] **Movement Mode:** **Default (Keyboard+Mouse)**
- [ ] **Shift Lock Switch:** **Off**
- [ ] **Sprinkler:** Equipped in **Hotbar Slot 1**
- [ ] **Focus &amp; Permissions:** Run Roblox and Projecthoney at the same privilege level in the same Windows/RDP session (avoid running only one as Administrator)

---

## More Details (Click to Expand)

<details>
<summary><strong>Beesmas 2026 &amp; Blooms Options</strong></summary>

Open the **Timers &amp; Beesmas** tab in Projecthoney Desktop to configure:
- **Grid View Menu Compatibility (`menu_layout_mode`):** `auto`, `grid_view`, or `classic_list` for updated Quest/Badge/Inventory menus.
- **Pinned Quests HUD Guard (`pinned_quests_hud`):** Restricts bag-fill reading to the center band (`28.1%–71.9%` width).
- **Blooms &amp; Auto-Bloom Shaker:** Targets Field Blooms, Bloom Petals, and Shooting Stars with an optional 3m CD Auto-Bloom Shaker (`Hotbar Slot 1–7`).
- **9 Holiday Stations:** Brown Bear's Stockings (`60m`), Honey Bee's Honey Wreath (`30m`), Polar Bear's Beesmas Feast (`90m`), Mother Bear's Gingerbread House (`120m`), Blue HQ Snow Machine (`120m`), Riley Bee's Honeyday Candles (`240m`), Dapper Bear's Samovar (`360m`), Onett's Lid Art (`240m`), and Gummy Bear's Gummy Beacon (`240m`).

</details>

<details>
<summary><strong>Run From Source (Development Setup)</strong></summary>

**Native Desktop App setup:** See [`desktop/README.md`](desktop/README.md) for Go 1.24 + Python 3.12 OpenCV/ONNX build commands.

**Source helper scripts (Python dev environment):**
- **Windows:** `Run-Projecthoney.bat` (auto-bootstraps `uv` + Python 3.12 if missing)
- **macOS / Linux:** `chmod +x run.sh && ./run.sh`

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[desktop,dev]"
```

</details>

<details>
<summary><strong>Custom ONNX Vision Models</strong></summary>

Drop YOLOv8/v11 `.onnx` weights into `models/` (see [`models/README.md`](models/README.md) for tensor specs and class mapping). Click **Refresh Models** in the **Vision &amp; AI** tab to inspect file size, short SHA-256 hash, and active status. Predictions automatically fuse with the OpenCV/HSV fallback detector.

</details>

<details>
<summary><strong>Building Executables &amp; Running Tests</strong></summary>

```bash
# Desktop Go app (Windows + Linux)
bash desktop/scripts/build_all.sh

# Standalone Python vision worker
python desktop/scripts/build_pyinstaller_vision.py

# Verification suites
go -C desktop/go vet ./...
go -C desktop/go test -race ./...
pytest desktop/tests/ -v
pytest tests/ -v
```

</details>

<details>
<summary><strong>Repository Structure</strong></summary>

```text
Projecthoney/
├── README.md                  # Quick-start overview (you are here)
├── INSTALL.md                 # Step-by-step beginner install & FAQ guide
├── CHANGELOG.md               # Release history
├── CONTRIBUTING.md            # How to contribute & run checks
├── SECURITY.md                # Privacy, .env vault & anti-leak policy
├── LICENSE                    # MIT License (Copyright ARX)
├── desktop/                   # Native Windows WebView2 app (v0.6.0-alpha)
│   ├── assets/                # 3-honeycomb logo (.svg/.png/.ico) & DPI manifest
│   ├── go/                    # Go backend, Win32 input/hotkey/DPI/RDP, updater & embedded 6-tab UI
│   ├── vision/                # Python OpenCV + ONNX Runtime worker, gameplay engine & overlay
│   ├── scripts/               # Build & launch scripts
│   ├── tests/                 # Capture, DPI, ONNX, gameplay, pipe & E2E tests
│   └── config.json            # External runtime configuration
├── revmacro/                  # Core Python package & reference modules
├── profiles/                  # 4 built-in hive preset JSON files
├── models/                    # Drop-in YOLOv8/v11 .onnx models
└── tests/                     # Core API, CV, automation & security tests
```

</details>

---

## Security &amp; Privacy

- **100% Local AI:** No cloud APIs, no billing credentials, and no Roblox cookies required.
- **Automatic Secret Isolation:** Optional API keys (`PROJECTHONEY_API_KEY`) and Discord webhooks (`PROJECTHONEY_DISCORD_WEBHOOK_URL`) are stored only in local git-ignored `.env` (`0600`) or `.projecthoney_secrets.json`. See [`SECURITY.md`](SECURITY.md) and [`.env.example`](.env.example).
- **Pre-Push Audit:** Run `pytest tests/test_security.py -v` anytime to verify zero leaked credentials.

---

<div align="center">
  <p><strong>Credits: ARX</strong> · Licensed under the <a href="LICENSE">MIT License</a></p>
</div>
