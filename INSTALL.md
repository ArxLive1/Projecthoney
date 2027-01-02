# Projecthoney — Beginner Install &amp; Setup Guide (`v0.8.2-alpha`)

**Credits: ARX** · **[Back to README](README.md)** · **[Roadmap](ROADMAP.md)**

> [!IMPORTANT]
> **Work in progress — Native desktop apps are still in Alpha (`v0.8.2-alpha`).** Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases (native macOS &amp; Linux desktop builds coming later). Stable backups are preserved on branches [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable), [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable), [`backup/v0.7.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.7.0-alpha-stable), [`backup/v0.8.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.8.0-alpha-stable), and [`backup/v0.8.1-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.8.1-alpha-stable).

Welcome! This beginner-friendly guide walks you through downloading, verifying, running, and configuring **Projecthoney Desktop** — a 100% local, open-source AI Bee Swarm Simulator macro built as a native Windows WebView2 desktop app.

> **Jump to:** [Windows Download](#1-windows-native-desktop-app-install-no-python-required) · [Source Dev Setup](#2-source-development-setup) · [Roblox Checklist](#3-in-game-bee-swarm-simulator--roblox-checklist) · [Hive AI &amp; Switches](#4-hive-ai-gathering-local-lock--auto-doctor) · [Verify Checksums](#5-verifying-sha256sumstxt----self-test) · [Updating &amp; Channels](#6-updating-local-staging--release-channels) · [Troubleshooting](#7-troubleshooting-faq)

> **Safety note:** Projecthoney is **100% external automation** (screen capture + OS keyboard/mouse input only). It requires **zero Roblox client modification**, **zero memory injection**, **zero Roblox cookies**, and **zero paid cloud API keys**.

---

## Which Download Should I Pick?

Visit the **[Latest GitHub Release](https://github.com/ArxLive1/Projecthoney/releases/latest)** and download the native desktop package:

| Platform | File | Python Required? | Notes |
| --- | --- | :---: | --- |
| **Windows (x64) Native App** | `Projecthoney-Desktop-Windows-x64.zip` | **No** | Native WebView2 desktop window (Go backend + bundled `yolov8n_bss.onnx` &amp; OpenCV vision worker + ClearType Win32 Token Overlay + 6-tab UI + 12-check Auto-Doctor + `PH-DIAG` troubleshoot codes + global `F1`/`F2`/`F3` hotkeys, zero browser/localhost) |
| **Checksums** | `SHA256SUMS.txt` | — | Verify integrity before launching |
| **Source Dev Setup** | Repository (`desktop/`) | Yes (Go 1.24 + Python 3.12) | Build/run locally on Windows, or headless CI/testing on macOS &amp; Linux |

*(Non-native Studio and WebInstaller binaries have been removed while native desktop apps remain in Alpha development. Native macOS and Linux desktop builds are planned later.)*

---

## 1. Windows Native Desktop App Install (No Python Required)

1. Go to **[Releases (Latest)](https://github.com/ArxLive1/Projecthoney/releases/latest)** and download **`Projecthoney-Desktop-Windows-x64.zip`** and **`SHA256SUMS.txt`**.
2. Right-click the `.zip` and choose **Extract All…** into a folder you want to keep (for example, `C:\Tools\Projecthoney-Desktop\`). Keep `Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, `config.json`, and the `models\` folder together.
3. Verify the download checksum (see [Section 5](#5-verifying-sha256sumstxt----self-test)).
4. Double-click **`Projecthoney-Desktop.exe`**. It opens its own **native WebView2 desktop window** with the bundled `yolov8n_bss.onnx` + OpenCV vision worker, live ClearType Win32 click-through Token Overlay (**ON by default**), and global **`F1`/`F2`/`F3`** hotkeys — **no Python, no browser tab, and no localhost port**.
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
- [ ] **Shift Lock Switch:** **Off** (keep *Shift-Lock Stuck Guard* **GREEN / ON** in **Settings**).
- [ ] **Sprinkler &amp; Hive Slot:** Equip your sprinkler in **Hotbar Slot 1** (choose **Sprinkler Type** or leave on `auto`) and set your **Hive Slot (`1–6`)**, **Return Mode** (`Cannon Return (No Reset)` default vs `Walk & Cannon Back (No Reset)` — never resets in field!), and **Gather Time Before Convert (sec)** (default **`5`** sec) in **Gather &amp; Presets**.
- [ ] **Hive AI Mode &amp; Stats:** Open **Gather &amp; Presets**, click your **Blue / Red / White / Mixed Hive AI** card, confirm your **`bee_count`** (so no-reset A\* respects bee gates), and confirm your base movespeed.
- [ ] **Same Session &amp; Elevation:** Run Roblox and Projecthoney Desktop inside the same Windows/RDP session and at the same privilege level (standard user recommended).
- [ ] **Global Safety Hotkeys:**
  - **`F1`** — Start / Pause *(also clears an active F3 Emergency Stop latch &amp; relaunches immediately; switching to Roblox after clicking Start auto-launches too)*
  - **`F2`** — Toggle Click-Through Token Overlay (works dynamically anytime!)
  - **`F3`** — Emergency Stop (immediately releases all held keys &amp; mouse buttons — even while locked!)

---

## 4. Hive AI Gathering, Macro Cycle, Local Lock &amp; Auto-Doctor

- **Green (ON) / Red (OFF) Toggle Switches:** Every setting switch across the app shows **Emerald Green + `ON`** when active and **Crimson Red + `OFF`** when disabled, with plain-English helper descriptions. The **Dashboard** includes 8 quick master switches, live **Phase / Screen Zone / Sprinkler** status pills, and an automatic **Reset F3 &amp; Relaunch (`F1`)** banner whenever Emergency Stop is latched.
- **Screen-Aware Macro Cycle &amp; Hive AI Gathering (`ai_gather`):** Choose **Blue Hive AI** (Bubbles &amp; Balloons), **Red Hive AI** (Scorch &amp; Precise Sniper hold), **White Hive AI** (Triangulate &amp; Marks), or **Mixed Hive AI** (All-Round &amp; Blooms). Uses Nacho-style cannon + glider field travel, **strict no-reset return** (walks straight back, aligns, turns `180°`, and uses the cannon to return to hive — never resets in a field!), **Hive Slot `1–6`**, **Gather Time Before Convert (sec)** (default `5s`), **Sprinkler Type**, and **Left-Click Mode** (`Hold + Auto Re-Engage`, `Rapid Left-Click`, or `Off`), alongside Eco Mode, Loot Priority, Duped Tokens, Hazard Spike Dodge, Drift Return, Auto-Convert Bag, 8 Token Categories, and 5 opt-in Hotbar Auto-Use Toys.
- **Custom Auto-Buy Treats (Shorthand up to `1,000T`):** Inside **Gather &amp; Presets**, enter exact or shorthand Treat amounts (`1` to `1,000T` / `1Qa`, e.g. `1.25M`, `1T`, `25.5T`) or tap **`100k` / `1.25M` / `1B` / `1T` / `10T`**, toggle **Auto-Walk to Treat Shop** and **Auto-Feed After Buying**, and click **Buy Custom Treats Now**.
- **Self-Troubleshooter (12-Check Auto-Doctor) &amp; `PH-DIAG` Codes:** Open **Self-Troubleshooter** and click **Run Full System Check** → **Auto-Fix All Issues** to repair safe config issues in 1 click. Click **Copy PH-DIAG Code** or **Send to ARX via GitHub Issue** to share a redacted, PII-free `PH-DIAG-v1-...` diagnostic bundle (or paste a friend's code into **Decode Friend's Troubleshoot Code**).
- **Optional On-Device Local Account Lock:** Open **Settings → On-Device Local Account** to set a local username &amp; password (hashed with PBKDF2-HMAC-SHA256 `210,000` iterations in `%LOCALAPPDATA%\Projecthoney\local_account.json`). Credentials never leave your PC, and **`F3` Emergency Stop always works** even when locked.
- **Beesmas 2026, Planters+ &amp; Quests v2:** Open **Timers &amp; Beesmas** for the reorderable task priority queue, 16-planter tracker (including Paper &amp; Ticket), strict `100%` quest guard + sticker pause, Grid View / Pinned Quests HUD guard, Field Blooms + 3m Auto-Bloom Shaker, 9 Holiday Stations, 7 Dispensers, and Bug Runs.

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

Verify that both executables start cleanly and report `"status": "ok"` (and `"onnx_model_bundled": true` for the vision worker):

```powershell
.\Projecthoney-Desktop.exe --self-test
.\projecthoney-vision.exe --self-test
```

Expected Go backend JSON:
```json
{"app": "Projecthoney Desktop", "credits": "ARX", "status": "ok", "version": "0.10.0-alpha"}
```

---

## 6. Updating, In-App Apply &amp; Release Channels

Projecthoney Desktop includes a **GitHub Releases update checker, Smart Update banner, and transactional apply/rollback** in the **Settings** tab (**Update Channel**):
- **`alpha`** (default) — receives Alpha, Beta, and Stable releases.
- **`beta`** — receives Beta and Stable releases.
- **`stable`** — receives final non-prerelease releases only.

Draft and `"NOT READY"` releases are automatically skipped.

- **Install &amp; Restart in-app:** Click **Install &amp; Restart** (on the Smart Update bar or **Settings**) to stream `Projecthoney-Desktop-Windows-x64.zip` + `SHA256SUMS.txt` directly to disk, verify SHA-256 before extraction, snapshot `config.json` into `updates\backup_config.json`, run `--self-test`, swap files via a detached updater runner copy (`--apply-update-tx`), and auto-rollback if `--post-update-verify` fails to start cleanly.
- **Stage locally in-app:** Click **Download &amp; Stage Locally** if you prefer inspecting staged files before running `updates\apply-staged-update.bat` (uses PID wait + `robocopy /R:5 /W:1` + `ERRORLEVEL >= 8` guard, preserving `config.json` and `profiles\`).
- **Rollback safely:** Click **Rollback Last Update** in **Settings** to restore the previous backup snapshot while keeping `config.json`.
- **Appearance Studio, Offline Fonts, Remote Progress Dashboard &amp; Wiki Sync:** In **Settings**, customize your offline-safe **Appearance Studio** (16 animations across 6 categories, 6 crisp Windows system font vibes + **Reset Font**, custom accent + 6 swatches, speed/density/glass-opacity sliders, **Pause/Play Motion** &amp; **Eco-Pause When Roblox Focused**, disk-backed GIF/WebP/video backdrop ≤ 8 MB, and up to 4 floating PNG/GIF stickers ≤ 512 KB each), click **Sync Now** for Bee Swarm Wiki patch/Beesmas status + cross-macro tags, or opt into the password-protected **Remote Progress Dashboard** (requires setting up your on-device local account first).

To update manually:
1. Close any running Projecthoney Desktop window (press **`F3`** first if active).
2. Download the newer `Projecthoney-Desktop-Windows-x64.zip` from **[GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases/latest)** and verify `SHA256SUMS.txt`.
3. Extract the updated executables and `models\` folder; keep your customized `config.json` (your local account file in `%LOCALAPPDATA%\Projecthoney\` is preserved automatically).

---

## 7. Troubleshooting FAQ

### Start with the Built-In **Self-Troubleshooter**
Open the **Self-Troubleshooter** tab and click **Run Full System Check** → **Auto-Fix All Issues**. If you still need help, click **Send to ARX via GitHub Issue** (or **Copy PH-DIAG Code**) to generate a redacted `PH-DIAG-v1-...` bundle with zero personal paths or secrets.

### Screen preview is black or no tokens are detected
- Open **Vision &amp; AI** and click **Capture Test Frame** to inspect the live camera snapshot preview.
- Switch **Capture Mode** to **`window_direct` (PrintWindow)** if `mss` captures a black frame on hardware-accelerated Roblox windows.

### Token Overlay boxes aren't showing
- Press **`F2`** or check the **Show Live Token Overlay (F2)** switch on the **Dashboard** (must be **GREEN / ON**).
- Switch Roblox to **Windowed** or **Borderless Windowed** mode (exclusive fullscreen hides topmost overlays).

### Windows Defender / Chrome Safe Browsing flagged `Projecthoney-Desktop.exe`
Unsigned open-source Go `-H=windowsgui -s -w` and PyInstaller `--onefile` executables frequently trigger heuristic warnings because they capture the screen, call Win32 `SendInput`/`GetAsyncKeyState`, and unpack `.pyd`/`.dll` runtime files into `%TEMP%\_MEI*`.
- **Never disable Windows Defender or Chrome Safe Browsing.** Keep real-time protection enabled.
- Verify `Projecthoney-Desktop-Windows-x64.zip` matches **`SHA256SUMS.txt`** from official [GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases/latest) using `Get-FileHash -Algorithm SHA256`.
- Safe long-term mitigations include Authenticode code signing (`WINDOWS_CERT_PFX_BASE64` in CI), embedded `VS_VERSION_INFO` (`desktop/assets/vision_version_info.txt`), optional `--onedir` packaging (`PROJECTHONEY_PYINSTALLER_MODE=onedir`), reproducible builds (`-trimpath -buildvcs=false`, `PYTHONHASHSEED=0`), and reporting hash-verified false positives to Microsoft WDSI (`https://www.microsoft.com/en-us/wdsi/filesubmission`). See [SECURITY.md](SECURITY.md) for full details.

### Forgot my local app-lock password
- Use the collapsible **Reset Local Lock on This PC** section in **Settings** (requires typing `RESET` exactly), or delete `%LOCALAPPDATA%\Projecthoney\local_account.json` manually. Your `config.json` presets are kept intact.

### Is it safe to keep personal API keys locally?
- Yes — optional API keys (`PROJECTHONEY_API_KEY`) and Discord webhooks (`PROJECTHONEY_DISCORD_WEBHOOK_URL`) are stored only in local git-ignored `.env` (`0600`) or `.projecthoney_secrets.json`. Never share those files. See [SECURITY.md](SECURITY.md).

---

## Credits

**ARX** — Creator &amp; lead credits for Projecthoney.

Released under the [MIT License](LICENSE).
