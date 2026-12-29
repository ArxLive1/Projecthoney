# Projecthoney Upgrade Progress (`v0.7.0-alpha`)

- **Repository:** `ArxLive1/Projecthoney` (PUBLIC)
- **License:** MIT
- **Credits:** ARX
- **Target Release:** `v0.7.0-alpha` (Pre-release — Native Windows Desktop App ONLY)
- **Future Roadmap:** [`ROADMAP.md`](ROADMAP.md)

## Safety Backup Branches

- **`backup/v0.6.0-alpha-stable`**
  - **Pinned Commit:** `8c6e0fd` (`8c6e0fdfe9a34d7442b76ea26bb502022bc8d8da`)
  - **Verified on Remote:** `refs/heads/backup/v0.6.0-alpha-stable`
- **`backup/v0.5.0-alpha-stable`**
  - **Pinned Commit:** `38c05dc` (`38c05dccf256622fb8f23a814f4514fd74167792`)
  - **Verified on Remote:** `refs/heads/backup/v0.5.0-alpha-stable`

## Policy & Packaging Notes

- **Native Desktop Packaging Only:** Non-native Studio and WebInstaller binaries remain retired. Only **`Projecthoney-Desktop-Windows-x64.zip`** (containing `Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, `config.json`, `README.md`, and `models/`) and **`SHA256SUMS.txt`** ship.
- **Bundled Model Verification:** Both `.github/workflows/desktop.yml` and `.github/workflows/release.yml` copy `desktop\models` into `desktop\package\models` and enforce `onnx_model_bundled == true` for `vision-py --self-test` alongside `version == "0.7.0-alpha"`.
- **Alpha Notice:** Work in progress — Native desktop apps are still in Alpha.

## `v0.7.0-alpha` Checklist

- [x] **Wave 1 — Backup Branch, `.gitignore` Model Un-ignore, CI Packaging, `ROADMAP.md` & `PROGRESS.md`**
  - [x] Created & pushed `backup/v0.6.0-alpha-stable` at `8c6e0fd` (`8c6e0fdfe9a34d7442b76ea26bb502022bc8d8da`)
  - [x] Verified both `backup/v0.5.0-alpha-stable` (`38c05dc`) and `backup/v0.6.0-alpha-stable` (`8c6e0fd`) exist on `origin`
  - [x] Updated `.gitignore` to un-ignore `!desktop/models/*.onnx` and `!desktop/models/*.json` (all secret/credential/.env ignore rules preserved)
  - [x] Updated `.github/workflows/desktop.yml` (`desktop\models` staging into `desktop\package\models`, `Assert-SelfTestJson` bumped to `0.7.0-alpha` + `onnx_model_bundled -eq $true` check for `vision-py`)
  - [x] Updated `.github/workflows/release.yml` (native-only `desktop-windows` + `release` jobs, `desktop\models` staging, `0.7.0-alpha` + `onnx_model_bundled -eq $true` assertion, updated `release_notes.md` with `ROADMAP.md` link and both backup branches)
  - [x] Updated `.github/ISSUE_TEMPLATE/bug_report.yml` from `v0.6.0-alpha` to `v0.7.0-alpha`
  - [x] Created [`ROADMAP.md`](ROADMAP.md) covering future items (Local Update Handling, Automated Bee Swarm Wiki Sync & Cross-Macro Intelligence, Smart Update Notifications, Deep UI & Style Customization, Remote Progress Tracking Web Dashboard)
  - [x] Updated `PROGRESS.md` for `v0.7.0-alpha`
- [x] **Bundle `yolov8n_bss.onnx` Model & OpenCV Fusion**
  - [x] Stage/commit `desktop/models/yolov8n_bss.onnx` (`7,710` bytes) and `desktop/models/yolov8n_bss.classes.json` (`526` bytes)
  - [x] Fuse bundled ONNX model with OpenCV detection and emit `onnx_model_bundled: true` in `projecthoney-vision --self-test` (verified from both repo root and isolated `/tmp`)
- [x] **Vision, Overlay & Capture Upgrades**
  - [x] Revolution-style Hive AI Token Gathering (Blue / Red / White / Mixed) + fixed `applyPresetToAutomation` `HiveColor` sync in `desktop/go/internal/ipc/hub.go`
  - [x] Fixed pure-Win32 live Token Overlay (ON by default, `F2` toggle, supervisor `--no-overlay` bug removed)
  - [x] Live in-app camera snapshot preview (`data:image/jpeg;base64,...`)
  - [x] `PrintWindow` direct-capture fallback
- [x] **Diagnostics, UI & Security**
  - [x] Self-Integrated 12-Check Auto-Troubleshooter (1-click Auto-Fix)
  - [x] Green (ON) / Red (OFF) switches
  - [x] On-Device Local Username & Password app lock (PBKDF2-HMAC-SHA256, F3 emergency stop bypass verified)
- [x] **Verification, Windows CI & Pre-Release**
  - [x] Local Go (`10/10` packages, `44` top-level tests `-race`), Python (`desktop/tests/` `53 passed` incl. real multi-process `test_e2e_full_v07.py`; `tests/` `38 passed`), PyInstaller (`135.72 MiB` standalone), PE header (`Subsystem=2`, `.rsrc`), JS checks (`0` `innerHTML`/`outerHTML`) green (`0.7.0-alpha`)
  - [x] Secret/email scan clean
  - [x] `desktop.yml` Windows CI green ([`#52640010428`](https://github.com/ArxLive1/Projecthoney/actions/runs/52640010428) on `main`, [`#52640420790`](https://github.com/ArxLive1/Projecthoney/actions/runs/52640420790) on `v0.7.0-alpha`; `PE Subsystem = 2`, `.rsrc`, `onnx_model_bundled: true`, `overlay_backend: "win32_gdi"`)
  - [x] Tagged pre-release [`v0.7.0-alpha`](https://github.com/ArxLive1/Projecthoney/releases/tag/v0.7.0-alpha) published via [`release.yml` #52640420751](https://github.com/ArxLive1/Projecthoney/actions/runs/52640420751) (ONLY `Projecthoney-Desktop-Windows-x64.zip` `100,349,542` bytes + `SHA256SUMS.txt` `103` bytes); old `v0.6.0-alpha` release & tag deleted while both backup branches remain intact

## Current Milestone Summary (`v0.7.0-alpha`)

- **Release Commit:** `a3e9505` (`a3e9505ea28140913b4bf7bdbbbdfbbe61e509dd`)
- **Pre-Release:** [`v0.7.0-alpha`](https://github.com/ArxLive1/Projecthoney/releases/tag/v0.7.0-alpha) (`isDraft: false`, `isPrerelease: true`; `Projecthoney-Desktop-Windows-x64.zip` `100,349,542` bytes + `SHA256SUMS.txt` `103` bytes)
- **CI Runs:** [`desktop.yml` #52640010428](https://github.com/ArxLive1/Projecthoney/actions/runs/52640010428) (`success`), [`desktop.yml` #52640420790](https://github.com/ArxLive1/Projecthoney/actions/runs/52640420790) (`success`), [`release.yml` #52640420751](https://github.com/ArxLive1/Projecthoney/actions/runs/52640420751) (`success`)
- **Local Test Totals:** Go `10/10` packages (`44` top-level PASS `-race`), `desktop/tests/` `53 passed` (incl. `test_e2e_full_v07.py`), `tests/` `38 passed`

## Previous Milestone Summary (`v0.6.0-alpha`)

- **Release Commit:** `3fd5e7f` (HEAD prior to `v0.7.0-alpha` work: `8c6e0fd`, backed up on `backup/v0.6.0-alpha-stable`)
- **Pre-Release:** `v0.6.0-alpha` (superseded & deleted after `v0.7.0-alpha` verification; source preserved on `backup/v0.6.0-alpha-stable`)
- **CI Runs:** [`desktop.yml` #52580233361](https://github.com/ArxLive1/Projecthoney/actions/runs/52580233361) (`success`), [`release.yml` #52580659118](https://github.com/ArxLive1/Projecthoney/actions/runs/52580659118) (`success`)
- **Local Test Totals:** Go `8/8` packages (`80` total PASS), `desktop/tests/` `45 passed`, `tests/` `38 passed`
