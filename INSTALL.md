# Projecthoney — Beginner Install &amp; Setup Guide (`v0.6.0-alpha`)

**Credits: ARX** · **[Back to README](README.md)**

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.6.0-alpha`).** Non-native Studio/WebInstaller downloads have been removed while native desktop apps remain in Alpha development (macOS &amp; Linux native desktop builds coming later). Stable backup preserved on branch [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable).

Welcome! This beginner-friendly guide walks you through downloading, verifying, running, and configuring **Projecthoney Desktop** — a 100% local, open-source AI Bee Swarm Simulator macro built as a native Windows WebView2 desktop app.

> **Jump to:** [Windows Download](#1-windows-native-desktop-app-install-no-python-required) · [Source Dev Setup](#2-source-development-setup) · [Roblox Checklist](#3-in-game-bee-swarm-simulator--roblox-checklist) · [Beesmas 2026 &amp; Timers](#4-beesmas-2026-planters--quests-v2) · [Verify Checksums](#5-verifying-sha256sumstxt----self-test) · [Updating &amp; Channels](#6-updating--release-channels) · [Troubleshooting](#7-troubleshooting-faq)

> **Safety note:** Projecthoney is **100% external automation** (screen capture + OS keyboard/mouse input only). It requires **zero Roblox client modification**, **zero memory injection**, **zero Roblox cookies**, and **zero paid cloud API keys**.

---

## Which Download Should I Pick?

Visit the **[Latest GitHub Release](https://github.com/ArxLive1/Projecthoney/releases/latest)** and download the native desktop package:

| Platform | File | Python Required? | Notes |
| --- | --- | :---: | --- |
| **Windows (x64) Native App** | `Projecthoney-Desktop-Windows-x64.zip` | **No** | Native WebView2 desktop window (Go backend + OpenCV/ONNX vision worker + 6-tab UI + click-through overlay + global `F3` stop, zero browser/localhost) |
| **Checksums** | `SHA256SUMS.txt` | — | Verify integrity before launching |
| **Source Dev Setup** | Repository (`desktop/`) | Yes (Go 1.24 + Python 3.12) | Build/run locally on Windows, or headless CI/testing on macOS &amp; Linux |

*(Non-native Studio and WebInstaller binaries have been removed while native desktop apps remain in Alpha development. Native macOS and Linux desktop builds are planned later.)*

---

## 1. Windows Native Desktop App Install (No Python Required)

1. Go to **[Releases (Latest)](https://github.com/ArxLive1/Projecthoney/releases/latest)** and download **`Projecthoney-Desktop-Windows-x64.zip`** and **`SHA256SUMS.txt`**.
2. Right-click the `.zip` and choose **Extract All…** into a folder you want to keep (for example, `C:\Tools\Projecthoney-Desktop\`). Keep `Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, and `config.json` together in the same folder.
3. Verify the download checksum (see [Section 5](#5-verifying-sha256sumstxt----self-test)).
4. Double-click **`Projecthoney-Desktop.exe`**. It opens its own **native WebView2 desktop window** with the bundled OpenCV/ONNX vision worker, click-through transparent overlay, and global **`F3`** emergency stop — **no Python, no browser tab, and no localhost port**.
5. *(If Windows SmartScreen shows **"Windows protected your PC"** on an unsigned open-source build, click **More info → Run anyway** after verifying `SHA256SUMS.txt`.)*

> **WebView2 Runtime:** Windows 11 and modern Windows 10 systems include Microsoft Edge WebView2 Runtime out of the box. If it is missing on an older system, Projecthoney Desktop shows a native Win32 dialog.

---

## 2. Source Development Setup

For contributors or users on macOS/Linux testing the headless server mode:

- **Native desktop build guide:** See [`desktop/README.md`](desktop/README.md) for Go 1.24 + Python 3.12 OpenCV/ONNX build commands and `--headless-server` usage.
- **Python environment (manual):**
  ```bash
  python -m venv .venv
  source .venv/bin/activate   # Windows: .venv\Scripts\activate
  pip install -e ".[desktop,dev]"
  ```
- **Source helper launchers:**
  - Windows: `Run-Projecthoney.bat` (auto-bootstraps `uv` + Python 3.12 if missing)
  - macOS / Linux: `chmod +x run.sh && ./run.sh` (requires `uv` or Python 3.11+ with `venv`; live capture requires X11/XWayland on Linux)

---

## 3. In-Game Bee Swarm Simulator / Roblox Checklist

Before hitting **Start** in the **Dashboard** tab, confirm every item below:

- [ ] **Display Scaling:** Set to **100%** (or let Projecthoney Desktop handle Per-Monitor V2 DPI automatically across 100%–200%).
- [ ] **Camera Mode:** **Classic** (in Roblox Esc menu → *Settings*).
- [ ] **Movement Mode:** **Default (Keyboard+Mouse)**.
- [ ] **Shift Lock Switch:** **Off** (keep *Shift-Lock Stuck Guard* enabled in **Settings**).
- [ ] **Sprinkler:** Equipped in **Hotbar Slot 1**.
- [ ] **Hive Preset &amp; Stats:** Open **Gather &amp; Presets** to pick one of the 4 built-in presets (`blue_pine_meta`, `red_scorch_precise`, `white_gummy_vector`, `mixed_progression`), set your exact **`bee_count`** (so no-reset A\* respects bee gates), and confirm your base movespeed.
- [ ] **Same Session &amp; Elevation:** Run Roblox and Projecthoney Desktop inside the same Windows/RDP session and at the same privilege level (standard user recommended).
- [ ] **Global Safety Hotkeys:**
  - **`F1`** — Start / Pause
  - **`F2`** — Toggle Click-Through Overlay
  - **`F3`** — Emergency Stop (immediately releases all held keys &amp; mouse buttons)

---

## 4. Beesmas 2026, Planters+ &amp; Quests v2

Open the **Timers &amp; Beesmas** tab to configure task priorities and automation timers:

- **Task Priority Queue:** Reorder `planters`, `beesmas`, `quests`, `dispensers`, `bug_runs`, and `gather` with the accessible **Move Up / Move Down** buttons.
- **Smart Planters+ v2:** Supports **16 planters** (including **Paper** and **Ticket**), up to 3 isolated slots, 5 nectar types, loot modes (`full_grown`, `timed_interval`, `nectar_threshold`), and plain-English diagnostics if a planter or inventory screen cannot be read.
- **Quests v2:** Strict `100%` completion check (prevents `99%` almost-finished turn-in loops), `pause_on_sticker_prompt` safety guard, and per-giver skip toggles for Polar Bear, Black Bear, Bucko Bee, Riley Bee, Brown Bear, Spirit Bear, and Bee Bear.
- **Menu Layout Mode (`auto` / `grid_view` / `classic_list`):** Works with both classic lists and updated **Grid View** menus.
- **Pinned Quests HUD Guard:** Samples the center band (`28.1%–71.9%` width) so pinned quest panels never corrupt bag-fill reads.
- **Field Blooms &amp; Auto-Bloom Shaker (3m CD):** Choose Hotbar Slot `1–7`.
- **9 Holiday Stations:** Brown Bear's Stockings (`60m`), Honey Bee's Honey Wreath (`30m`), Polar Bear's Beesmas Feast (`90m`), Mother Bear's Gingerbread House (`120m`), Blue HQ Snow Machine (`120m`), Riley Bee's Honeyday Candles (`240m`), Dapper Bear's Samovar (`360m`), Onett's Lid Art (`240m`), and Gummy Bear's Gummy Beacon (`240m`).
- **Dispensers &amp; Bug Runs:** Toggle `wealth_clock`, `blueberry`, `strawberry`, `coconut`, `royal_jelly`, `treat`, `glue`, and Bug Runs.

---

## 5. Verifying `SHA256SUMS.txt` &amp; `--self-test`

Every GitHub Release includes `SHA256SUMS.txt` so you can confirm your download was not corrupted or tampered with.

### Check the SHA-256 Hash (Windows PowerShell)

```powershell
Get-FileHash .\Projecthoney-Desktop-Windows-x64.zip -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

Confirm the hex hash printed matches the entry in `SHA256SUMS.txt`.

### Run `--self-test`

Verify that both executables start cleanly and report `"status": "ok"`:

```powershell
.\Projecthoney-Desktop.exe --self-test
.\projecthoney-vision.exe --self-test
```

Expected Go backend JSON:
```json
{"app": "Projecthoney Desktop", "credits": "ARX", "status": "ok", "version": "0.6.0-alpha"}
```

---

## 6. Updating &amp; Release Channels

Projecthoney Desktop includes a **read-only GitHub Releases update checker** in the **Settings** tab (**Update Channel**):
- **`alpha`** (default) — receives Alpha, Beta, and Stable releases.
- **`beta`** — receives Beta and Stable releases.
- **`stable`** — receives final non-prerelease releases only.

Draft and `"NOT READY"` releases are automatically skipped.

To update manually:
1. Close any running Projecthoney Desktop window (press **`F3`** first if active).
2. Download the newer `Projecthoney-Desktop-Windows-x64.zip` from **[GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases/latest)** and verify `SHA256SUMS.txt`.
3. Extract the updated executables; keep your customized `config.json` (or back up presets using **Import / Export JSON** inside **Gather &amp; Presets**).

---

## 7. Troubleshooting FAQ

### Windows SmartScreen or my antivirus flagged `Projecthoney-Desktop.exe`
Unsigned open-source Go `windowsgui` and PyInstaller vision binaries often trigger heuristic warnings in SmartScreen or Microsoft Defender because they capture the screen and call Win32 `SendInput`.
- Verify `Projecthoney-Desktop-Windows-x64.zip` matches **`SHA256SUMS.txt`** from official [GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases/latest).
- All source code and workflows (`.github/workflows/release.yml`, `.github/workflows/desktop.yml`) are public and auditable.
- For SmartScreen: click **More info → Run anyway** after verifying the hash.
- Users who have verified checksums may submit false positives to Microsoft Security Intelligence or add a folder exclusion in *Windows Security* at their own discretion.

### My character isn't moving or Roblox isn't found
1. **Admin vs. non-Admin mismatch (Windows UIPI):** Run both Roblox and Projecthoney Desktop as a standard user (recommended), or match privilege levels.
2. **RDP / Multiple Windows Sessions:** Keep *RDP / Same Windows Session Only* enabled in **Settings** and make sure Projecthoney Desktop and Roblox run inside the same active session ID (shown on the **Dashboard**).
3. **Shift Lock / Menus Open:** Confirm **Shift Lock is Off**, **Camera Mode is Classic**, and **Close Menus Before Travel** is enabled.
4. **Roblox window unfocused:** Click inside Roblox after pressing **Start**, or press global hotkey **`F1`**.

### My `.onnx` model isn't loading
- Place your exported `.onnx` model in `models/` (with optional `<model-stem>.classes.json`).
- Open **Vision &amp; AI** and click **Refresh Models** to check file existence, size, short SHA-256, and active status. When no `.onnx` file is active, OpenCV HSV fallback runs automatically on CPU.

### Is it safe to keep personal API keys locally?
- Yes — optional API keys (`PROJECTHONEY_API_KEY`) and Discord webhooks (`PROJECTHONEY_DISCORD_WEBHOOK_URL`) are stored only in local git-ignored `.env` (`0600`) or `.projecthoney_secrets.json`. Never share those files. See [SECURITY.md](SECURITY.md).

---

## Credits

**ARX** — Creator &amp; lead credits for Projecthoney.

Released under the [MIT License](LICENSE).
