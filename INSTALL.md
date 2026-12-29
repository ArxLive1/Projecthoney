# Projecthoney — Beginner Install & Setup Guide (`v0.5.0-alpha`)

**Credits: ARX** · **[Back to README](README.md)**

Welcome! This beginner-friendly guide walks you through downloading, running, and configuring **Projecthoney** — a 100% local, open-source AI Bee Swarm Simulator macro featuring the **Native Windows Desktop App** and **Beesmas 2026 & Blooms** Studio.

> **Jump to:** [Windows (Recommended)](#1-windows-1-click-install-recommended--no-python-required) · [WebInstaller & Source](#2-lightweight-alternative-webinstaller--source-launchers) · [macOS](#3-macos-install-apple-silicon) · [Linux](#4-linux-install-x64) · [Roblox Checklist](#5-in-game-bee-swarm-simulator--roblox-checklist) · [Beesmas 2026](#6-beesmas-2026--blooms-options) · [Verify Checksums](#7-verifying-sha256sumstxt----self-test) · [Troubleshooting](#9-troubleshooting-faq)

> **Safety note:** Projecthoney is **100% external automation** (screen capture + OS keyboard/mouse input only). It requires **zero Roblox client modification**, **zero memory injection**, **zero Roblox cookies**, and **zero paid cloud API keys**.

---

## Which Download Should I Pick?

Visit the **[Latest GitHub Release](https://github.com/ArxLive1/Projecthoney/releases/latest)** and pick the file for your computer:

| Platform | Recommended File | Python Required? | Notes |
| --- | --- | --- | --- |
| **Windows (x64) Native App** | `Projecthoney-Desktop-Windows-x64.zip` | **No** | Native WebView2 desktop window (Go backend + OpenCV/ONNX vision worker + transparent overlay + global `F3` stop, zero browser/localhost) |
| **Windows (x64) Studio** | `Projecthoney.exe` | **No** | All-in-one standalone Studio bundle (Python 3.12 + AI vision + Beesmas 2026 Studio UI + `mss`/`pynput` built in) |
| **Windows (x64) Lightweight** | `Projecthoney-WebInstaller.exe` | Auto-installed | Tiny ~2.8 MB Go launcher; downloads standalone Python 3.12 via `uv` if needed |
| **macOS (Apple Silicon)** | `Projecthoney-macos-arm64` | **No** | Standalone binary for M1 / M2 / M3 / M4 Macs *(attached asynchronously after main release)* |
| **Linux (x64)** | `Projecthoney-Standalone-linux-amd64` | **No** | Standalone binary (X11 / XWayland required for live desktop control) |
| **All (from source)** | `Run-Projecthoney.bat` / `run.sh` | Auto-installed on Windows; Python 3.11+ or `uv` on macOS/Linux | One-click launchers inside the repo |

*(Every release also attaches `SHA256SUMS.txt`, plus lightweight WebInstaller alternatives: `Projecthoney-WebInstaller-macos-arm64`, `Projecthoney-WebInstaller-macos-amd64`, and `Projecthoney-linux-amd64`.)*

---

## 1. Windows 1-Click Install (Recommended — No Python Required)

### Option A: Native Windows Desktop App (`Projecthoney-Desktop-Windows-x64.zip`)
1. Go to **[Releases (Latest)](https://github.com/ArxLive1/Projecthoney/releases/latest)** and download **`Projecthoney-Desktop-Windows-x64.zip`**.
2. Right-click the `.zip` and choose **Extract All…** into a folder you want to keep (for example, `C:\Tools\Projecthoney-Desktop\`). Keep `Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, and `config.json` together in the same folder.
3. Double-click **`Projecthoney-Desktop.exe`**. It opens its own **native WebView2 desktop window** with the bundled OpenCV/ONNX vision worker, click-through transparent overlay, and global **`F3`** emergency stop — **no Python, no browser tab, and no localhost port**.
4. *(If Windows SmartScreen warns on an unsigned open-source build, click **More info → Run anyway** after verifying `SHA256SUMS.txt` below.)*

### Option B: Standalone Studio Bundle (`Projecthoney.exe`)
1. Go to **[Releases (Latest)](https://github.com/ArxLive1/Projecthoney/releases/latest)** and download **`Projecthoney.exe`**.
   - **You do NOT need to install Python.** Python 3.12, the FastAPI + WebSocket Studio UI, AI vision (`numpy`/Pillow/ONNX), and desktop capture (`mss`/`pynput`) are all bundled inside the single `.exe`.
2. Double-click **`Projecthoney.exe`** to launch it.
3. **If Windows SmartScreen shows *"Windows protected your PC"*:**
   - This appears for unsigned open-source releases.
   - Click **More info**, verify the publisher/source is the GitHub repo you downloaded from (you can also verify the checksum below), and click **Run anyway**.
4. **Wait a few seconds on first run:**
   - Single-file PyInstaller bundles briefly unpack and may trigger a quick Microsoft Defender scan on first launch. Subsequent launches are faster.
5. **Your web browser opens automatically** to **`http://127.0.0.1:8765`**.
   - If port `8765` is already in use, it automatically picks the next free port (`8766`–`8785`) and opens that URL.
6. **Keep the black console window open** while the macro is running — closing that window stops the macro.
   - If something goes wrong on startup, the window **stays open and pauses** (*"Press Enter to close..."*) instead of flashing shut, and saves the full error log to `%LOCALAPPDATA%\Projecthoney\userdata\launch.log`.

### Optional Flags (Windows Command Prompt / PowerShell)

- **Native desktop window** (uses `pywebview` if available, falls back to your browser):
  ```powershell
  .\Projecthoney.exe --desktop
  ```
- **Custom port or skip auto-opening the browser:**
  ```powershell
  .\Projecthoney.exe --port 9000 --no-browser
  ```

---

## 2. Lightweight Alternative (WebInstaller & Source Launchers)

Prefer a tiny download (~2.8 MB) or want to run straight from the cloned repository?

### `Projecthoney-WebInstaller.exe` (Windows)
1. Download **`Projecthoney-WebInstaller.exe`** from the **[Latest Release](https://github.com/ArxLive1/Projecthoney/releases/latest)**.
2. Double-click it. If Python 3.11+ is missing (it automatically ignores broken Microsoft Store `python.exe` stubs), the WebInstaller automatically downloads standalone **Python 3.12 via `uv`** into `%LOCALAPPDATA%\Projecthoney\bin\uv.exe`, creates a `.venv`, installs dependencies, and launches Studio.
3. If an error occurs, it logs to `%LOCALAPPDATA%\Projecthoney\launcher.log` and pauses before closing.

### `Run-Projecthoney.bat` (Windows from Source)
1. Download/clone the repository.
2. Double-click **`Run-Projecthoney.bat`**.
3. On first run, if neither `uv` nor Python 3.11+ is installed, it automatically downloads `uv.exe` into `.tools\uv.exe`, sets up Python 3.12 inside `.venv`, installs `.[desktop]`, and launches with `--desktop` (falling back to browser mode).

### Manual Python Setup (Only if Running `pip install` Yourself)
If you skip the standalone `.exe` and WebInstaller and want to install manually from source:
- Install **Python 3.11 or newer** from [python.org/downloads](https://www.python.org/downloads/).
- **Important on Windows:** Check **"Add python.exe to PATH"** at the bottom of the Python installer before clicking Install.
- Then run:
  ```powershell
  python -m venv .venv
  .venv\Scripts\activate
  pip install -e ".[desktop]"
  projecthoney --desktop
  ```

---

## 3. macOS Install (Apple Silicon)

1. Download **`Projecthoney-macos-arm64`** from the **[Latest Release](https://github.com/ArxLive1/Projecthoney/releases/latest)**.
   *(On Intel Macs, use `Projecthoney-WebInstaller-macos-amd64` or `./run.sh` from source.)*
2. Open **Terminal** in the folder containing the downloaded file, remove Apple's quarantine flag, make it executable, and run it:
   ```bash
   xattr -d com.apple.quarantine ./Projecthoney-macos-arm64
   chmod +x ./Projecthoney-macos-arm64
   ./Projecthoney-macos-arm64
   ```
3. **Grant macOS permissions** so screen capture (`mss`) and keyboard control / hotkeys (`pynput`) work with Roblox:
   - Open **System Settings → Privacy & Security → Screen Recording** and enable **Terminal** (or `Projecthoney-macos-arm64`).
   - Open **System Settings → Privacy & Security → Accessibility** and enable **Terminal** (or `Projecthoney-macos-arm64`).
   - Restart the app after toggling permissions.

---

## 4. Linux Install (x64)

### Standalone Binary
```bash
chmod +x ./Projecthoney-Standalone-linux-amd64
./Projecthoney-Standalone-linux-amd64
```

### From Source (`run.sh`)
```bash
chmod +x ./run.sh
./run.sh
```
*(Requires `uv` or Python 3.11+ with `venv` on PATH.)*

### Display Server Notes (X11 / XWayland)
- Live **Desktop (`mss + pynput`)** capture and global hotkeys require an **X11** or **XWayland** session (`$DISPLAY` set).
- Pure Wayland compositors block unprivileged screen scraping and global keyboard injection — log into an X11 session (or run under XWayland) for live control.
- On headless machines without a display, **Physics Simulator** mode still works cleanly in your browser.

---

## 5. In-Game Bee Swarm Simulator / Roblox Checklist

Before hitting **Start** on your live Roblox client, confirm every item below:

- [ ] **Display Scaling:** Set to **100%** (Windows: *Settings → System → Display → Scale → 100%*).
- [ ] **Camera Mode:** **Classic** (in Roblox Esc menu → *Settings*).
- [ ] **Movement Mode:** **Default (Keyboard+Mouse)**.
- [ ] **Shift Lock Switch:** **Off**.
- [ ] **Sprinkler:** Equipped in **Hotbar Slot 1**.
- [ ] **Hive Profile Stats:** Open **Import / Export** (top-right bar of Studio) — or edit your profile JSON inside `userdata/profiles/` — and enter your exact:
  - **`base_movespeed`** — your character's base movespeed **without Haste** stacks (so haste-compensated pattern lengths stay accurate).
  - **`bee_count`** — your actual bee count (also shown as the **Bee Count Gate** slider in the **Map Pathfinder** tab so A\* avoids locked gates like the 35-bee zone).
  - Click **Import & Activate** after editing.
- [ ] **Switch Runtime Adapter:** In the **bottom-left Studio sidebar**, change the dropdown from **`Physics Simulator`** to **`Desktop (mss + pynput)`** to control Roblox live.
- [ ] **Know Your Global Safety Hotkeys:**
  - **`F1`** — Start / Pause
  - **`F3`** — Emergency Stop (immediately releases all held movement keys)

> **Tip:** Try **Physics Simulator** first if you want to safely test hive presets, draggable utility curves, patterns, and A\* routes before switching to **Desktop (mss + pynput)**.

---

## 6. Beesmas 2026 & Blooms Options

Open the **Beesmas & Blooms** tab in the Studio UI to tune Beesmas update compatibility and holiday automation:

- **Menu Layout Mode (`auto` / `grid_view` / `classic_list`):** Supports both the classic Quest/Badge/Inventory list layout and the updated **Grid View** menus without losing bag-fill accuracy.
- **Pinned Quests HUD Guard:** Samples the center horizontal band (`28.1%–71.9%` width) so left/right **Pinned Quests** panels never affect bag capacity detection.
- **Auto-Pop Field Blooms & Petals:** Prioritizes field **Bloom** flowers, **Bloom Petals**, and high-level **Shooting Stars** for extra pollen and instant conversion buffs.
- **Auto-Bloom Shaker (3m CD):** Set your **Hotbar Slot (`1–7`)** and toggle auto-triggering (or press **Use Bloom Shaker** manually / **Spawn Blooms** in simulator mode).
- **9 Automated Beesmas Holiday Stations:** Enable or pause individual machines, check live `READY` / cooldown status, and click **Claim Ready Stations** (all wired into the no-reset A\* Map Pathfinder):
  - **Brown Bear's Stockings** (`60m` CD, 0+ bees)
  - **Honey Bee's Honey Wreath** (`30m` CD, 0+ bees)
  - **Polar Bear's Beesmas Feast** (`90m` CD, 15+ bees)
  - **Mother Bear's Gingerbread House** (`120m` CD, 0+ bees)
  - **Blue HQ Snow Machine** (`120m` CD, 5+ bees)
  - **Riley Bee's Honeyday Candles** (`240m` CD, 5+ bees)
  - **Dapper Bear's Samovar** (`360m` CD, 10+ bees)
  - **Onett's Lid Art** (`240m` CD, 25+ bees)
  - **Gummy Bear's Gummy Beacon** (`240m` CD, 20+ bees)
- **Bee Bear Quests & Holiday Extras:** Toggle **Bee Bear Festive Quests**, **Festive Gift & Gingerbread Priority**, **Snowbear Assist**, and **Auto-Snowflake Buff**.

Existing profile JSON files from earlier releases load cleanly with safe default `beesmas_config` values.

---

## 7. Verifying `SHA256SUMS.txt` & `--self-test`

Every GitHub Release includes `SHA256SUMS.txt` so you can confirm your download was not corrupted or tampered with.

### Check the SHA-256 Hash

- **Windows (PowerShell):**
  ```powershell
  Get-FileHash .\Projecthoney.exe -Algorithm SHA256
  Get-Content .\SHA256SUMS.txt
  ```
  Verify the hex hash printed for `Projecthoney.exe` matches the line in `SHA256SUMS.txt`.

- **macOS:**
  ```bash
  shasum -a 256 ./Projecthoney-macos-arm64
  grep Projecthoney-macos-arm64 SHA256SUMS.txt
  ```

- **Linux:**
  ```bash
  sha256sum -c SHA256SUMS.txt --ignore-missing
  ```

### Run `--self-test`

You can test that the executable unpacks properly and contains the Studio UI + all 4 built-in hive presets without opening a browser or touching Roblox:

- **Windows (PowerShell):**
  ```powershell
  .\Projecthoney.exe --self-test
  ```
- **macOS / Linux:**
  ```bash
  ./Projecthoney-macos-arm64 --self-test
  # or on Linux:
  ./Projecthoney-Standalone-linux-amd64 --self-test
  ```

Expected output for the standalone binary:
```json
{"app": "Projecthoney", "version": "0.5.0-alpha", "credits": "ARX", "frozen": true, "status": "ok"}
```
*(The Go WebInstaller outputs the same fields with `"embedded_files": <count>` instead of `"frozen": true`.)*

---

## 8. User Data, Logs & Updating

Standalone builds store writable data in your OS user-data directory so the app never writes into temporary unpack folders and your settings survive updates:

| OS | User Data Folder (`userdata`) |
| --- | --- |
| **Windows** | `%LOCALAPPDATA%\Projecthoney\userdata\` |
| **macOS** | `~/Library/Application Support/Projecthoney/userdata/` |
| **Linux** | `~/.local/share/projecthoney/userdata/` *(or `$XDG_DATA_HOME/projecthoney/userdata/`)* |

Inside that folder you will find:
- **`launch.log`** — Full traceback if the standalone app or Python CLI hits a startup/runtime error.
- **`profiles/`** — Your saved Hive Profiles (`blue_pine_meta.json`, `red_scorch_precise.json`, `white_gummy_vector.json`, `mixed_progression.json`, plus any custom profiles). Automatically seeded on first run.
- **`.projecthoney_secrets.json`** — Local-only, git-ignored, owner-only (`0600`) vault storing your optional Discord webhook URL. **Never share this file.**

The Go WebInstaller also writes **`launcher.log`** one level up in the base directory (e.g., `%LOCALAPPDATA%\Projecthoney\launcher.log`, `~/Library/Application Support/Projecthoney/launcher.log`, or `~/.local/share/projecthoney/launcher.log`).

### How to Update
1. Close any running Projecthoney window (press **`F3`** first if it's active).
2. Download the new release executable from **[GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases/latest)** and replace your old file.
3. Launch it — your saved profiles and local webhook settings in `userdata/` stay intact. (As a good habit, export any heavily customized profiles using **Import / Export** before major updates.)

---

## 9. Troubleshooting FAQ

### Windows SmartScreen or my antivirus flagged `Projecthoney.exe`
Unsigned single-file PyInstaller bundles often trigger heuristic warnings in Windows SmartScreen or Microsoft Defender because they unpack an embedded Python runtime to a temporary folder on launch.
- Verify your file matches **`SHA256SUMS.txt`** from the official [GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases/latest) page.
- All code is open-source and built publicly in GitHub Actions (`.github/workflows/release.yml`).
- For SmartScreen: click **More info → Run anyway**.
- If Defender quarantines the unpacked bundle or slows startup significantly, check *Windows Security → Protection history* and add an exclusion for the folder where you placed `Projecthoney.exe`.

### My character isn't moving in Roblox
Check these in order:
1. **Wrong Runtime Adapter:** Make sure the bottom-left sidebar dropdown is set to **`Desktop (mss + pynput)`**, not `Physics Simulator`.
2. **Admin vs. non-Admin mismatch (Windows UIPI):** If Roblox is running as Administrator while Projecthoney is running as a standard user (or vice versa), Windows blocks simulated keystrokes. Close Roblox and run it normally (recommended), or launch both with matching privileges.
3. **Roblox window isn't focused:** Click inside the Roblox window after pressing **Start** or use global hotkey **`F1`**.
4. **Shift Lock / Camera / Movement settings:** Confirm **Shift Lock is Off**, **Camera Mode is Classic**, and **Movement Mode is Default (Keyboard+Mouse)**.
5. **macOS permissions:** Re-check **Screen Recording** and **Accessibility** under **System Settings → Privacy & Security**, then restart the macro.

### Port `8765` is already in use (or the browser didn't open)
- Projecthoney automatically scans ports **`8765` through `8785`** and binds the first free port. Check the console window for the exact `http://127.0.0.1:<PORT>` URL.
- To choose a specific port manually, launch with:
  ```powershell
  .\Projecthoney.exe --port 9000
  ```
- If your firewall or default browser prevented auto-opening, copy the printed URL into your browser manually (or pass `--no-browser`).

### The app failed to start or printed an error
- Windows builds do not flash shut — check the message in the console window and inspect **`%LOCALAPPDATA%\Projecthoney\userdata\launch.log`** (or **`launcher.log`** one level up if using the WebInstaller).
- Run `--self-test` to verify the download isn't incomplete or corrupted.
- Re-download the file from [Releases](https://github.com/ArxLive1/Projecthoney/releases/latest) if `--self-test` fails or checksums don't match.

### The WebInstaller couldn't download Python (offline / firewall / Store stub)
- Switch to the standalone **`Projecthoney.exe`**, which bundles Python 3.12 directly and does not need to download anything on launch.
- Or install Python 3.11+ manually from [python.org/downloads](https://www.python.org/downloads/) with **"Add python.exe to PATH"** checked, then double-click `Run-Projecthoney.bat`.

### Is it safe to share my profiles or store a personal API key locally?
- Yes — personal API keys (`PROJECTHONEY_API_KEY`) can be stored in a local `.env` file (`0600` permissions, strictly hidden by `.gitignore` across `.env`, `.env.*`, and `*.env`) or saved via the **Local `.env` API Key Vault** in the Studio UI (**Telemetry, Logs & Profiles** tab). Discord webhook URLs are automatically stripped from exported/saved `profiles/*.json` files and isolated locally (see [SECURITY.md](SECURITY.md)). Never share `.env` or `.projecthoney_secrets.json`.

---

## Credits

**ARX** — Creator & lead credits for Projecthoney.

Released under the [MIT License](LICENSE).
