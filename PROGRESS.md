# Projecthoney Upgrade Progress (`v0.6.0-alpha`)

- **Repository:** `ArxLive1/Projecthoney` (PUBLIC)
- **License:** MIT
- **Credits:** ARX
- **Target Release:** `v0.6.0-alpha` (Pre-release — Native Windows Desktop App ONLY)

## Safety Backup & Release Lock

- **Backup Branch:** `backup/v0.5.0-alpha-stable`
  - **Pinned Commit:** `38c05dc` (`38c05dccf256622fb8f23a814f4514fd74167792`)
  - **Verified on Remote:** `refs/heads/backup/v0.5.0-alpha-stable`
- **Draft Release Fail-Safe Lock:** `v0.5.0-alpha` is locked as **draft** (`isDraft: true`, `isPrerelease: true`) and titled `[NOT READY — WORK IN PROGRESS] Projecthoney Native Desktop Alpha (by ARX)` so it cannot be downloaded while the `v0.6.0-alpha` upgrade is in progress.
  - All 7 non-native assets (`Projecthoney.exe`, `Projecthoney-macos-arm64`, `Projecthoney-Standalone-linux-amd64`, `Projecthoney-WebInstaller.exe`, `Projecthoney-WebInstaller-macos-arm64`, `Projecthoney-WebInstaller-macos-amd64`, `Projecthoney-linux-amd64`) have been deleted from `v0.5.0-alpha`.
  - Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` remain on the locked draft release.

## Policy & Packaging Notes

- **Vic Hop Policy:** Vic Hop is permanently removed per Bee Swarm Simulator / Revolution `v0.9d-hotfix7` rules. Do not re-add or claim Vic Hop support in code, UI, docs, or release notes.
- **Native Desktop Packaging Only:** Non-native Studio and WebInstaller binaries are removed from release workflows and distribution. Going forward, only **`Projecthoney-Desktop-Windows-x64.zip`** (containing `Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, `config.json`, `README.md`) and **`SHA256SUMS.txt`** ship.

## Upgrade Checklist

- [x] **Wave 1 — Safety Backup, Draft Lock, Workflow Cleanup & `PROGRESS.md`**
  - [x] Created & pushed `backup/v0.5.0-alpha-stable` at `38c05dc` (`38c05dccf256622fb8f23a814f4514fd74167792`)
  - [x] Deleted all 7 non-native assets from `v0.5.0-alpha`
  - [x] Locked `v0.5.0-alpha` as draft + prerelease (`[NOT READY — WORK IN PROGRESS] Projecthoney Native Desktop Alpha (by ARX)`)
  - [x] Cleaned `.github/workflows/release.yml` (kept Node 24 v7/v8 actions, removed `standalone`/`webinstaller`/`standalone-macos` jobs, kept `desktop-windows` + `release`, bumped `--self-test` version assertion to `0.6.0-alpha`, updated release notes & `--prerelease` flag)
  - [x] Updated `.github/workflows/desktop.yml` (`--self-test` version assertion bumped to `0.6.0-alpha`)
  - [x] Created `PROGRESS.md`
- [x] **Phase 1 — Session Safety, Capture, Onboarding, Updater & Docs Cleanup**
  - [x] RDP/multi-session `SessionID` guard (`ProcessIdToSessionId` + `MatchesSession`/`matches_process_session`), `capture_mode` (`auto`/`mss`/`wgc_dxgi`), Shift-Lock & menu guards, disconnect grace (`15..600s`, default `90s`), and local `.onnx` model discovery (`inspect_onnx_models`)
  - [x] Read-only GitHub Releases update checker (`desktop/go/internal/updater/`) filtering drafts and `"NOT READY"` notices across `alpha`/`beta`/`stable` channels with `SHA256SUMS.txt` verification
  - [x] Non-native Studio/WebInstaller downloads removed from `README.md`, `INSTALL.md`, `desktop/README.md`, and `.github/ISSUE_TEMPLATE/bug_report.yml`; `v0.6.0-alpha` version bump & WIP Alpha notice added
- [x] **Phase 2 — Core BSS Gameplay Engine & 6-Tab Native Desktop UI**
  - [x] `desktop/vision/gameplay.py`: 4 built-in hive presets, `sanitize_task_priority` (zero Vic Hop), utility curve scorer, 8 haste-compensated patterns + AST-whitelisted Python DSL, no-reset A* pathfinder (17 fields + Hive + cannons + 9 Beesmas stations + bee gates), and synthetic/CV buff-bar detector
  - [x] 6-tab Obsidian & Honey Amber `light-dark()` native WebView2 UI (`Dashboard`, `Gather & Presets`, `Timers & Beesmas`, `Vision & AI`, `Settings`, `Troubleshooting Guide`) with `BuildNativeHTML()` size `191,826` bytes (`< 300,000`), zero `innerHTML`/`outerHTML`, native modal `<dialog>`, `moveBefore` reorderable priority queue, and `apiFetch()` bridge routing
- [x] **Phase 3 — Smart Planters+ v2, Quests v2, Beesmas 2026 & Utility Tools**
  - [x] `PlanterTracker` (16 planters incl. `Paper` & `Ticket`, 3 isolated slots, 5 nectars, 3 loot modes, plain-English diagnostics), `QuestTracker` (7 givers, strict 100%, sticker guard), `BeesmasTracker` (menu layout modes, `0.281..0.719` pinned HUD guard, 180s Auto-Bloom Shaker, 9 stations, 7 dispensers, bug runs)
  - [x] `evaluate_auto_jelly`, `plan_auto_feed` (with `close_bee_menu` guard), `solve_memory_match` (Gaussian-smoothed deadband 8x8 dHash + BGR + MAD), and full Go IPC/UI/bridge endpoints (`GET/POST /api/presets`, `POST /api/gameplay/action`, `GET/POST /api/updates/check`)
- [x] **Local Verification (`v0.6.0-alpha`)**
  - [x] `node --check desktop/go/uiassets/static/app.js` -> OK; zero `innerHTML`/`outerHTML` hits
  - [x] Stale `0.5.0-alpha` & Vic Hop audit clean (only `backup/v0.5.0-alpha-stable` refs, `TestLegacyV05JSONCompat`, and Vic Hop sanitizer/tests; `.github/ISSUE_TEMPLATE/bug_report.yml` updated to `v0.6.0-alpha`)
  - [x] `go -C desktop/go vet ./...` & `GOOS=windows GOARCH=amd64 go -C desktop/go vet ./...` -> exit 0
  - [x] `go -C desktop/go test -race -count=1 ./...` -> 8/8 packages passed (`34` top-level tests + `46` subtests = `80` total PASS)
  - [x] `bash desktop/scripts/build_all.sh` -> `projecthoney-desktop-linux-amd64` (`6.7M`, `--self-test` OK: `status="ok"`, `credits="ARX"`, `version="0.6.0-alpha"`), `Projecthoney-Desktop.exe` (`7.4M`, PE32+ `0x20b`, `Subsystem=2`, `.rsrc` present)
  - [x] `.venv/bin/python desktop/scripts/build_pyinstaller_vision.py` -> `projecthoney-vision` (`135.69 MiB`, sha256 `a5333978...`, `--self-test` OK: `status="ok"`, `credits="ARX"`, `version="0.6.0-alpha"`, OpenCV `5.1.0`, ONNX Runtime `1.32.0`, `mss_available=true`)
  - [x] `.venv/bin/pytest desktop/tests/ -v` -> **45 passed, 0 failed**
  - [x] `.venv/bin/pytest tests/ -v` -> **38 passed, 1 StarletteDeprecationWarning** (`profiles/blue_pine_meta.json` restored)
  - [x] Secret/email scan on diff and new files -> clean
- [x] **Windows GitHub CI (`desktop.yml`)**
  - [x] Run [`52580233361`](https://github.com/ArxLive1/Projecthoney/actions/runs/52580233361) (`main` @ `3fd5e7f`) -> `success` in `2m4s` on `windows-latest`
  - [x] `Projecthoney-Desktop.exe` -> `PE Subsystem = 2`, `sections = 9`, `hasRsrc = True`, `desktop-go exit=0` (`version: "0.6.0-alpha"`, `credits: "ARX"`, `status: "ok"`)
  - [x] `projecthoney-vision.exe` -> `PE Subsystem = 2`, `sections = 7`, `hasRsrc = True`, `vision-py exit=0` (`version: "0.6.0-alpha"`, `credits: "ARX"`, OpenCV `5.1.0`, ONNX Runtime `1.32.0`, `mss_available: true`, `status: "ok"`)
- [x] **Release `v0.6.0-alpha` (`release.yml`)**
  - [x] Annotated tag `v0.6.0-alpha` pushed on `3fd5e7f`
  - [x] Run [`52580659118`](https://github.com/ArxLive1/Projecthoney/actions/runs/52580659118) -> `success` (`desktop-windows` `2m15s` + `release` `45s` only; zero non-native jobs)
  - [x] Published pre-release: [`v0.6.0-alpha`](https://github.com/ArxLive1/Projecthoney/releases/tag/v0.6.0-alpha) (`isDraft: false`, `isPrerelease: true`)
  - [x] Assets ONLY: `Projecthoney-Desktop-Windows-x64.zip` (`100,247,732` bytes, `sha256:e72eeca8590bc4483d2774c76a62cc1cb54f178f3adfc0d3d3b18dcafc27d9bc`) and `SHA256SUMS.txt` (`103` bytes, `sha256:fb3a1d53ad75ae7a76e3abe61157f2c4dba9a45dbcd47db2d7e6924bde10dd8c`)
  - [x] Temporary draft `v0.5.0-alpha` release & tag deleted; backup branch `backup/v0.5.0-alpha-stable` confirmed intact at `38c05dc` (`38c05dccf256622fb8f23a814f4514fd74167792`)
