<div align="center">
  <img src="desktop/assets/projecthoney-logo.svg" width="96" height="96" alt="Projecthoney 3-Honeycomb Logo">

  <h1>Projecthoney</h1>

  <p><strong>Native Windows Desktop App &amp; Open-Source AI Bee Swarm Simulator Macro</strong><br>
  Created &amp; Credited to <strong>ARX</strong></p>

  <p>
    <a href="https://github.com/ArxLive1/Projecthoney/releases/latest"><img src="https://img.shields.io/badge/Release-v0.7.0--alpha-e6a937?style=for-the-badge&logo=github&logoColor=141311" alt="Latest Release v0.7.0-alpha"></a>
    <img src="https://img.shields.io/badge/Platform-Windows%20Native%20Alpha-25221d?style=for-the-badge" alt="Platform Windows Native Alpha">
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-46c496?style=for-the-badge" alt="MIT License"></a>
    <img src="https://img.shields.io/badge/Safety-100%25%20External%20%C2%B7%20Zero%20Injection-1f7a53?style=for-the-badge" alt="100% External Zero Injection">
    <a href="https://github.com/ArxLive1/Projecthoney/actions/workflows/desktop.yml"><img src="https://github.com/ArxLive1/Projecthoney/actions/workflows/desktop.yml/badge.svg" alt="Desktop CI Status"></a>
  </p>

  <p>
    <a href="https://github.com/ArxLive1/Projecthoney/releases/latest"><strong>Download v0.7.0-alpha</strong></a> ·
    <a href="INSTALL.md"><strong>Beginner Setup Guide</strong></a> ·
    <a href="desktop/README.md"><strong>Desktop App Guide</strong></a> ·
    <a href="ROADMAP.md"><strong>Roadmap</strong></a> ·
    <a href="CHANGELOG.md"><strong>Changelog</strong></a> ·
    <a href="https://github.com/ArxLive1/Projecthoney/issues/new/choose"><strong>Report a Bug</strong></a>
  </p>
</div>

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.7.0-alpha`).** Only the native Windows desktop package (`Projecthoney-Desktop-Windows-x64.zip` + `SHA256SUMS.txt`) ships during Alpha (native macOS &amp; Linux desktop builds coming later). Stable backups are preserved on branches [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable) and [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable). See [`ROADMAP.md`](ROADMAP.md) for upcoming features.

> [!NOTE]
> **100% External Automation:** Projecthoney uses OS screen capture and keyboard/mouse input only — **zero Roblox client modification, zero DLL/memory injection, zero Roblox cookies, and zero paid cloud API keys**. Found a bug or have an idea? Open an [Issue](https://github.com/ArxLive1/Projecthoney/issues/new/choose).

---

## Get Started in 3 Steps (Windows — No Coding Required)

1. **Download** **[`Projecthoney-Desktop-Windows-x64.zip`](https://github.com/ArxLive1/Projecthoney/releases/latest)** from the latest release.
2. **Extract** the zip file (right-click → **Extract All…**) into any folder. Keep `Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, `config.json`, and `models/` together.
3. **Run** **`Projecthoney-Desktop.exe`** (look for the 3-honeycomb icon). It opens as its own native Windows PC app — **no black terminal window, no browser tab, and no localhost port**.

*(If Windows SmartScreen shows "Windows protected your PC" on an unsigned open-source build, click **More info → Run anyway** after verifying against `SHA256SUMS.txt`.)*

### Safety Hotkeys

| Hotkey | Action |
| :---: | --- |
| **`F1`** | Start / Pause the macro |
| **`F2`** | Toggle the live Win32 click-through AI Token Overlay (ON by default) |
| **`F3`** | **Instant Emergency Stop** — immediately releases all held keys &amp; mouse buttons (even when locked!) |

> Projecthoney Desktop also **auto-pauses and releases inputs** whenever Roblox loses window focus or enters Shift-Lock/menu guards.

---

## Which Download Should I Pick?

| Download | OS | Description | Python Required? |
| --- | --- | --- | :---: |
| **[`Projecthoney-Desktop-Windows-x64.zip`](https://github.com/ArxLive1/Projecthoney/releases/latest)** | Windows x64 | **Native WebView2 Desktop App (Alpha)** — Go backend + bundled `yolov8n_bss.onnx` &amp; OpenCV vision worker + Win32 Token Overlay + 6-tab UI + 12-check Auto-Doctor + global `F3` stop | **No** |
| **[`SHA256SUMS.txt`](https://github.com/ArxLive1/Projecthoney/releases/latest)** | All | SHA-256 verification checksums for the release archive | — |

*(Non-native Studio and WebInstaller binaries have been removed. Native macOS and Linux desktop builds are planned for a later Alpha release; developers can run from source via [`INSTALL.md`](INSTALL.md).)*

---

## Highlights (`v0.7.0-alpha` — Friend-Feedback Fixes, Hive AI &amp; Auto-Doctor)

- **Hive AI Token Gathering (`ai_gather`, Default ON):** 1-click **Blue**, **Red**, **White**, and **Mixed** Hive AI modes in **Gather &amp; Presets**, targeting Token Links, Bubbles &amp; Frogs, Precise Targets (with Red Sniper hold), Flames, Marks &amp; Triangulate, Abilities, Blooms/Snowflakes, and Rare Loot — plus Auto-Sprinkler (Slot 1–7), Drift Compensation to Field Anchor, Eco/Loot modes, Auto-Convert Bag, and 5 opt-in Hotbar Auto-Use Toys.
- **Bundled `yolov8n_bss.onnx` + OpenCV Fusion:** Ships a ready-to-run spatial patch-grid `models/yolov8n_bss.onnx` detector inside the package alongside OpenCV HSV fusion — zero manual downloads required.
- **Fixed Pure-Win32 Live Token Overlay (`F2`, ON by Default):** Removed the `--no-overlay` startup flag bug so toggling the transparent click-through overlay works dynamically anytime via `F2`, **Dashboard**, or **Vision &amp; AI**, complete with bounding boxes, confidence pills, AI Target Lock vector line, and Hive AI badge.
- **Black-Screen Fix (`PrintWindow`) &amp; Live Camera Preview:** Adds `window_direct` (`PrintWindow`) capture mode with automatic black-frame fallback in `auto` mode, plus a live annotated camera snapshot preview and **Capture Test Frame** button in **Vision &amp; AI**.
- **Green (ON) / Red (OFF) Toggle Switches Everywhere:** Every switch uses emerald green when **ON**, crimson red when **OFF**, an explicit `ON`/`OFF` pill, and plain-English helper descriptions — including **8 Quick Master Switches** right on the **Dashboard**.
- **12-Check Interactive Auto-Troubleshooter &amp; 1-Click Auto-Fix:** Rebuilt the **Self-Troubleshooter** tab with a live health score (`12 / 12 Checks Passing`), **Run Full System Check**, **Auto-Fix All Issues**, **Copy Diagnostic Report**, and individual **Auto-Fix Now** buttons.
- **On-Device Local Account Lock (Optional):** Pure-Go PBKDF2-HMAC-SHA256 username &amp; password lock saved strictly locally on your PC (`%LOCALAPPDATA%\Projecthoney\local_account.json`, never transmitted or stored in plaintext) with startup lock toggle, native modal unlock screen, and **`F3` Emergency Stop bypass**.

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

Projecthoney Desktop ships with a bundled `models/yolov8n_bss.onnx` spatial patch-grid detector. To swap in custom YOLOv8/v11 `.onnx` weights, drop them into `models/` (see [`models/README.md`](models/README.md) for tensor specs and class mapping) and click **Refresh Models** in the **Vision &amp; AI** tab. Predictions automatically fuse with the OpenCV/HSV fallback detector.

</details>

<details>
<summary><strong>Building Executables &amp; Running Tests</strong></summary>

```bash
# Desktop Go app (Windows + Linux)
bash desktop/scripts/build_all.sh

# Standalone Python vision worker (auto-generates & bundles desktop/models/yolov8n_bss.onnx)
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
├── ROADMAP.md                 # Planned enhancements for future releases
├── CHANGELOG.md               # Release history
├── CONTRIBUTING.md            # How to contribute & run checks
├── SECURITY.md                # Privacy, .env vault & anti-leak policy
├── LICENSE                    # MIT License (Copyright ARX)
├── desktop/                   # Native Windows WebView2 app (v0.7.0-alpha)
│   ├── assets/                # 3-honeycomb logo (.svg/.png/.ico) & DPI manifest
│   ├── models/                # Bundled yolov8n_bss.onnx + classes metadata
│   ├── go/                    # Go backend, localauth, diagnostics, AI controller & 6-tab UI
│   ├── vision/                # Python OpenCV + ONNX worker, Win32 overlay, PrintWindow & AI Gather
│   ├── scripts/               # Build, ONNX generator & launch scripts
│   ├── tests/                 # Capture, DPI, ONNX, gameplay, AI Gather & E2E tests
│   └── config.json            # External runtime configuration
├── revmacro/                  # Core Python package & reference modules
├── profiles/                  # 4 built-in hive preset JSON files
├── models/                    # Drop-in custom YOLOv8/v11 .onnx models
└── tests/                     # Core API, CV, automation & security tests
```

</details>

---

## Security &amp; Privacy

- **100% Local AI &amp; Local Credentials:** No cloud APIs, no billing credentials, and no Roblox cookies required. Optional local app-lock accounts use PBKDF2-HMAC-SHA256 (`210,000` iterations) saved exclusively on your PC.
- **Automatic Secret Isolation:** Optional API keys (`PROJECTHONEY_API_KEY`) and Discord webhooks (`PROJECTHONEY_DISCORD_WEBHOOK_URL`) are stored only in local git-ignored `.env` (`0600`) or `.projecthoney_secrets.json`. See [`SECURITY.md`](SECURITY.md) and [`.env.example`](.env.example).
- **Pre-Push Audit:** Run `pytest tests/test_security.py -v` anytime to verify zero leaked credentials.

---

<div align="center">
  <p><strong>Credits: ARX</strong> · Licensed under the <a href="LICENSE">MIT License</a></p>
</div>
