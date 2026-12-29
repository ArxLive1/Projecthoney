<div align="center">
  <img src="desktop/assets/projecthoney-logo.svg" width="96" height="96" alt="Projecthoney 3-Honeycomb Logo">

  <h1>Projecthoney</h1>

  <p><strong>Native Windows Desktop App &amp; Open-Source AI Bee Swarm Simulator Macro</strong><br>
  Created &amp; Credited to <strong>ARX</strong></p>

  <p>
    <a href="https://github.com/ArxLive1/Projecthoney/releases/latest"><img src="https://img.shields.io/badge/Release-v0.5.0--alpha-e6a937?style=for-the-badge&logo=github&logoColor=141311" alt="Latest Release v0.5.0-alpha"></a>
    <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-25221d?style=for-the-badge" alt="Platforms">
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-46c496?style=for-the-badge" alt="MIT License"></a>
    <img src="https://img.shields.io/badge/Safety-100%25%20External%20%C2%B7%20Zero%20Injection-1f7a53?style=for-the-badge" alt="100% External Zero Injection">
    <a href="https://github.com/ArxLive1/Projecthoney/actions/workflows/desktop.yml"><img src="https://github.com/ArxLive1/Projecthoney/actions/workflows/desktop.yml/badge.svg" alt="Desktop CI Status"></a>
  </p>

  <p>
    <a href="https://github.com/ArxLive1/Projecthoney/releases/latest"><strong>Download v0.5.0-alpha</strong></a> ·
    <a href="INSTALL.md"><strong>Beginner Setup Guide</strong></a> ·
    <a href="desktop/README.md"><strong>Desktop App Guide</strong></a> ·
    <a href="CHANGELOG.md"><strong>Changelog</strong></a> ·
    <a href="https://github.com/ArxLive1/Projecthoney/issues/new/choose"><strong>Report a Bug</strong></a>
  </p>
</div>

> [!NOTE]
> **Alpha Release (`v0.5.0-alpha`):** Projecthoney is actively developed and **100% external** (OS screen capture + keyboard/mouse input only — **zero Roblox client modification, zero DLL/memory injection, zero Roblox cookies, and zero paid cloud API keys**). Found a bug or have an idea? Open an [Issue](https://github.com/ArxLive1/Projecthoney/issues/new/choose).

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

> Projecthoney Desktop also **auto-pauses and releases inputs** whenever Roblox loses window focus.

---

## Which Download Should I Pick?

| Download | OS | Best For | Python Required? |
| --- | --- | --- | :---: |
| **[`Projecthoney-Desktop-Windows-x64.zip`](https://github.com/ArxLive1/Projecthoney/releases/latest)** | Windows x64 | **Recommended** — Standalone native WebView2 desktop app (Go backend + OpenCV/ONNX vision + click-through overlay + `F3` stop) | **No** |
| **[`Projecthoney.exe`](https://github.com/ArxLive1/Projecthoney/releases/latest)** | Windows x64 | Full **Beesmas 2026 &amp; Blooms Studio** (all-in-one Python 3.12 bundle; auto-opens local Studio UI) | **No** |
| **[`Projecthoney-macos-arm64`](https://github.com/ArxLive1/Projecthoney/releases/latest)** | macOS (M1–M4) | Standalone Studio binary *(attached after macOS build completes)* | **No** |
| **[`Projecthoney-Standalone-linux-amd64`](https://github.com/ArxLive1/Projecthoney/releases/latest)** | Linux x64 | Standalone Studio binary (X11 / XWayland required for live capture) | **No** |

*(Lightweight Go WebInstallers and `SHA256SUMS.txt` are also attached to every release. See [`INSTALL.md`](INSTALL.md) for step-by-step OS guides.)*

---

## Highlights

- **Native Windows Desktop App (`desktop/`)** — Pure-Go backend (`SendInput` scan codes, `PER_MONITOR_AWARE_V2` DPI window tracking) with an embedded 4-tab WebView2 interface (**Dashboard**, **Vision & AI**, **Settings**, **Troubleshooting Guide**) and anonymous `stdin`/`stdout` pipe IPC — zero open TCP ports.
- **Local OpenCV &amp; ONNX AI Vision (`desktop/vision/`, `revmacro/vision/`)** — Runs YOLOv8/v11 `.onnx` models locally via `onnxruntime` with automatic OpenCV HSV fallback, NMS fusion, temporal TTL tracking, and an optional click-through transparent overlay showing live bounding boxes and confidence scores.
- **4 Hive Presets &amp; Utility-Curve Gathering (`profiles/`)** — Pre-tuned configs for **Blue** (`blue_pine_meta`), **Red** (`red_scorch_precise`), **White** (`white_gummy_vector`), and **Mixed** (`mixed_progression`) hives with draggable scoring curves and 5-scenario benchmarking.
- **Beesmas 2026 &amp; Blooms Automation (`revmacro/automation/`)** — Grid View menu compatibility, Pinned Quests HUD guard, Field Blooms &amp; Auto-Bloom Shaker (3m CD), all 9 Beesmas holiday stations, and Bee Bear festive quests.
- **Haste-Compensated Patterns &amp; No-Reset A\* Pathfinding** — 8 built-in patterns scaled dynamically for Haste/Bear Morph/Oil buffs, an AST-safe custom Python DSL, and weighted no-reset routing across all 17 fields.
- **Smart Planters+, Dispensers &amp; AI Vic Hop** — Slot-isolated 14-planter optimizer, cooldown tracking, nighttime luminance preemption, and circular spike-dodge combat strafing.

---

## Before You Press Start (Roblox Checklist)

- [ ] **Display Scaling:** Set Windows scaling to 100% (or let Projecthoney Desktop track Per-Monitor DPI automatically)
- [ ] **Camera Mode:** **Classic** (Roblox `Esc` → *Settings*)
- [ ] **Movement Mode:** **Default (Keyboard+Mouse)**
- [ ] **Shift Lock Switch:** **Off**
- [ ] **Sprinkler:** Equipped in **Hotbar Slot 1**
- [ ] **Focus &amp; Permissions:** Run Roblox and Projecthoney at the same privilege level (avoid running only one as Administrator)

---

## More Details (Click to Expand)

<details>
<summary><strong>Beesmas 2026 &amp; Blooms Options</strong></summary>

Open the **Beesmas &amp; Blooms** tab in Studio (`Projecthoney.exe`) to configure:
- **Grid View Menu Compatibility (`menu_layout_mode`):** `auto`, `grid_view`, or `classic_list` for updated Quest/Badge/Inventory menus.
- **Pinned Quests HUD Guard (`pinned_quests_hud`):** Restricts bag-fill reading to the center band (`28.1%–71.9%` width).
- **Blooms &amp; Auto-Bloom Shaker:** Targets Field Blooms, Bloom Petals, and Shooting Stars with an optional 3m CD Auto-Bloom Shaker (`Hotbar Slot 1–7`).
- **9 Holiday Stations:** Brown Bear's Stockings (`60m`), Honey Bee's Honey Wreath (`30m`), Polar Bear's Beesmas Feast (`90m`), Mother Bear's Gingerbread House (`120m`), Blue HQ Snow Machine (`120m`), Riley Bee's Honeyday Candles (`240m`), Dapper Bear's Samovar (`360m`), Onett's Lid Art (`240m`), and Gummy Bear's Gummy Beacon (`240m`).
- **Bee Bear Quests &amp; Extras:** Festive Gifts, Gingerbread priority, Snowbear Assist, and Auto-Snowflake Buff.

</details>

<details>
<summary><strong>Run From Source (One-Click &amp; Manual Dev Setup)</strong></summary>

**One-click source launchers:**
- **Windows:** Double-click `Run-Projecthoney.bat` (auto-bootstraps `uv` + Python 3.12 if missing)
- **macOS / Linux:** `chmod +x run.sh && ./run.sh`

**Manual Studio setup:**
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[desktop,dev]"
projecthoney --desktop
```

**Native Desktop App setup:** See [`desktop/README.md`](desktop/README.md) for Go 1.24 + Python 3.12 OpenCV/ONNX build commands.

</details>

<details>
<summary><strong>Custom ONNX Vision Models</strong></summary>

Drop YOLOv8/v11 `.onnx` weights into `models/` (see [`models/README.md`](models/README.md) for tensor specs and class mapping). Both `ONNXDetector` engines automatically activate neural inference and fuse predictions with the OpenCV/HSV fallback detector.

</details>

<details>
<summary><strong>Building Executables &amp; Running Tests</strong></summary>

```bash
# Desktop Go app (Windows + Linux)
bash desktop/scripts/build_all.sh

# Standalone Python vision worker
python desktop/scripts/build_pyinstaller_vision.py

# Studio standalone binary & Go WebInstallers
python scripts/build_pyinstaller.py
python scripts/build_executables.py

# Verification suites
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
├── desktop/                   # Native Windows WebView2 app (v0.5.0-alpha)
│   ├── assets/                # 3-honeycomb logo (.svg/.png/.ico) & DPI manifest
│   ├── go/                    # Go backend, Win32 input/hotkey/DPI & embedded UI
│   ├── vision/                # Python OpenCV + ONNX Runtime worker & overlay
│   ├── scripts/               # Build & launch scripts
│   ├── tests/                 # Capture, DPI, ONNX, pipe & E2E tests
│   └── config.json            # External runtime configuration
├── revmacro/                  # Beesmas 2026 & Blooms Studio package
├── profiles/                  # 4 hive presets (blue, red, white, mixed)
├── models/                    # Drop-in YOLOv8/v11 .onnx models
├── launcher/                  # Lightweight Go WebInstaller launchers
├── scripts/                   # Studio PyInstaller & WebInstaller builders
└── tests/                     # Studio API, CV, automation & security tests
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
