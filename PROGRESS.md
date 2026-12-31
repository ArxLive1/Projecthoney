# Projecthoney Upgrade Progress (`v0.8.2-alpha`)

- **Repository:** `ArxLive1/Projecthoney` (PUBLIC)
- **License:** MIT
- **Credits:** ARX
- **Target Release:** `v0.8.2-alpha` (Pre-release — Native Windows Desktop App ONLY)
- **Future Roadmap:** [`ROADMAP.md`](ROADMAP.md)

## Safety Backup Branches

- **`backup/v0.8.1-alpha-stable`**
  - **Source Release:** `v0.8.1-alpha` (`943e4b6` release commit / `34ba82e` tag)
- **`backup/v0.8.0-alpha-stable`**
  - **Source Release:** `v0.8.0-alpha` (`a6e1cfe` release commit / `196fe0f` final docs)
- **`backup/v0.7.0-alpha-stable`**
  - **Pinned Commit:** `f3c3bf7` (`f3c3bf7c01a801d05e67c805f415f148a1cffc39`)
  - **Verified on Remote:** `refs/heads/backup/v0.7.0-alpha-stable`
- **`backup/v0.6.0-alpha-stable`**
  - **Pinned Commit:** `8c6e0fd` (`8c6e0fdfe9a34d7442b76ea26bb502022bc8d8da`)
  - **Verified on Remote:** `refs/heads/backup/v0.6.0-alpha-stable`
- **`backup/v0.5.0-alpha-stable`**
  - **Pinned Commit:** `38c05dc` (`38c05dccf256622fb8f23a814f4514fd74167792`)
  - **Verified on Remote:** `refs/heads/backup/v0.5.0-alpha-stable`

## Policy & Packaging Notes

- **Native Desktop Packaging Only:** Only **`Projecthoney-Desktop-Windows-x64.zip`** (containing `Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, `config.json`, `README.md`, and `models/`) and **`SHA256SUMS.txt`** ship.
- **Bundled Model Verification:** Both `.github/workflows/desktop.yml` and `.github/workflows/release.yml` copy `desktop\models` into `desktop\package\models` and enforce `onnx_model_bundled == true` for `vision-py --self-test` alongside `version == "0.8.2-alpha"`.
- **Alpha Notice:** Work in progress — Native desktop apps are still in Alpha.

## `v0.8.2-alpha` Checklist

- [ ] **Go Backend: Hotkeys, Left-Click, Troubleshoot Bundle & Config (`go-core-v082`)**
  - [ ] Bump `DefaultVersion = "0.8.2-alpha"`, set `AutoResumeOnFocus = true`, add `HiveSlot`, `ConvertReturnMode`, `GatherMins`, `SprinklerType`, `LeftClickMode`, and `AutoBuyTreats*` config fields
  - [ ] `BuildTroubleshootBundle` (`PH-DIAG-v1-...` with home-path redaction + GitHub Issue URL), `DecodeTroubleshootCode` (256 KB zip-bomb cap), `GET /api/diagnostics/bundle`, `POST /api/diagnostics/decode`, allowlisted `POST /api/ui/open-url`
  - [ ] Hybrid 40 Hz `GetAsyncKeyState` + `RegisterHotKey` listener with live `UpdateKeybinds`, `FocusWindow`, `armedFocusLaunch`, `F1`/`relaunch` F3 latch clearing, `MoveCursor`/`ClickAt` Win32 left-click anchoring, `hold_reengage`/`rapid_click`, and smooth `ai_gather` sweep lanes
- [ ] **Python Vision & Screen-Aware Macro Cycle (`py-macro-v082`)**
  - [ ] Bump `__version__ = "0.8.2-alpha"`, add `detect_screen_location`, `detect_sprinkler_state`, `plan_field_travel_legs`, `plan_return_to_hive_legs`, `plan_auto_buy_treats`, and 6-stage `MacroCycleController`
  - [ ] Upgrade Win32 overlay font to ClearType `Segoe UI` (quality `5`) with `macro_phase` badge, plus `desktop/tests/test_macro_cycle_v082.py`
- [ ] **UI Typography, F3 Relaunch, Macro Controls, Auto-Buy Treats & Troubleshoot Panel (`ui-studio-v082`)**
  - [ ] Offline Windows system font stacks + `Reset Font` button + WCAG readability fixes (`< 400,000` bytes combined)
  - [ ] `#estop-relaunch-banner`, live Phase/Screen/Sprinkler pills, window `F1`/`F2`/`F3` `keydown` guards, Hive Slot / Return Mode / Gather Mins / Sprinkler Type / Left-Click Mode controls, Custom Auto-Buy Treats card, and Send Troubleshoot Code + Local Decoder card
- [x] **Version Bump, Docs, Release Notes & CI Assertions (`docs-ci-v082`)**
  - [x] Bumped active version strings/assertions to `0.8.2-alpha` across Python, Go launcher, `pyproject.toml`, `Run-Projecthoney.bat`, `run.sh`, tests, issue template, and `.github/workflows/{desktop,release}.yml`
  - [x] Updated `release.yml` notes, `CHANGELOG.md`, `README.md`, `desktop/README.md`, `INSTALL.md`, `PROGRESS.md`, and `ROADMAP.md` (with `backup/v0.8.1-alpha-stable` reference)
- [ ] **QA, Windows CI & Pre-Release Publish (`v0.8.2-alpha`)**
  - [ ] Run Go race tests, Python test suites, Playwright browser tests, Windows CI green, push `backup/v0.8.1-alpha-stable`, tag & publish pre-release `v0.8.2-alpha`

## Historical Milestone Checklist (`v0.8.1-alpha`)

- [x] **Go Backend & Disk-Backed Media Storage (`go-backend`)**
  - [x] Bumped `DefaultVersion = "0.8.1-alpha"`, extended `UIConfig` (17 `animated_background` values, 6 `font_vibe` values, custom accent, speed/intensity/card opacity, translucency, glow, `eco_pause_on_focus`)
  - [x] Disk-backed custom GIF/WebP/PNG/JPEG/WebM/MP4 backdrop storage (≤ 8 MB raw, zero steady-state Go RAM bloat, `GET /api/ui/background/raw`) + 4 custom floating sprites (≤ 512 KB raw each, `GET`/`POST /api/ui/sprites`)
- [x] **Offline-Safe Appearance Studio UI & 16 Animations (`ui-html-css`, `ui-anim-js`)**
  - [x] 16 multi-niche low-memory animations across 6 categories, 6 system font vibes, accent picker + 6 swatches, speed/density/glass-opacity sliders, Pause/Play Motion (WCAG 2.2.2) + `prefers-reduced-motion`, Eco-Pause When Roblox Focused (`is_focused`), Blob URL cleanup, 4-sticker layer
- [x] **Version Bump, Docs, Release Notes & CI Assertions (`version-docs-ci`)**
  - [x] Bumped active version strings/assertions to `0.8.1-alpha` across Python, Go launcher, `pyproject.toml`, `Run-Projecthoney.bat`, tests, issue template, and `.github/workflows/{desktop,release}.yml`
  - [x] Updated `release.yml` notes, `CHANGELOG.md`, `README.md`, `desktop/README.md`, `INSTALL.md`, `PROGRESS.md`, `ROADMAP.md`, and `run.sh`
- [x] **QA, Windows CI & Pre-Release Publish (`v0.8.1-alpha`)**
  - [x] Go `12/12` tested packages `-race`, `desktop/tests/` `80 passed`, `tests/` `38 passed`, Playwright Chrome `9 passed`, PyInstaller `135.73 MiB`, PE header verified, `--self-test` verified
  - [x] Pushed `backup/v0.8.0-alpha-stable` (`196fe0f`), committed & pushed `943e4b6` to `main`, Windows CI green ([`desktop.yml` #52816976084](https://github.com/ArxLive1/Projecthoney/actions/runs/52816976084))
  - [x] Tagged & published pre-release [`v0.8.1-alpha`](https://github.com/ArxLive1/Projecthoney/releases/tag/v0.8.1-alpha) (`34ba82e` -> `943e4b6`) via [`release.yml` #52817415521](https://github.com/ArxLive1/Projecthoney/actions/runs/52817415521) (`Projecthoney-Desktop-Windows-x64.zip` `100,552,701` bytes + `SHA256SUMS.txt` `103` bytes); superseded `v0.8.0-alpha` release/tag deleted

## Previous Milestone Summary (`v0.8.1-alpha`)

- **Release Commit:** `943e4b6` (`943e4b632309458613baa57f7567067cd81b287a`)
- **Annotated Tag:** `v0.8.1-alpha` (`34ba82e0dbd757423b81f46ffdd50a77bc568fc4` -> `943e4b6`)
- **Pre-Release:** [`v0.8.1-alpha`](https://github.com/ArxLive1/Projecthoney/releases/tag/v0.8.1-alpha) (`isDraft: false`, `isPrerelease: true`; `Projecthoney-Desktop-Windows-x64.zip` `100,552,701` bytes + `SHA256SUMS.txt` `103` bytes)
- **CI Runs:** [`desktop.yml` #52816976084](https://github.com/ArxLive1/Projecthoney/actions/runs/52816976084) (`success`, `2m18s`), [`release.yml` #52817415521](https://github.com/ArxLive1/Projecthoney/actions/runs/52817415521) (`success`, `desktop-windows` `1m39s`, `release` `29s`)
- **Local Test Totals:** Go `12/12` tested packages `-race`, `desktop/tests/` `80 passed`, Playwright Chrome `9 passed`, `tests/` `38 passed`

## Historical Milestone Checklist (`v0.8.0-alpha`)

- [x] **Python Overlay Click-Safety & Payload Dedup (`v08-py-overlay`)**
  - [x] Dedicated daemon Win32 GUI thread (`win32-overlay-gui`), `HTTRANSPARENT` / `MA_NOACTIVATE`, focus/state gating (`should_display_overlay`), and `RGN_DIFF` window cutouts (`compute_cutout_rects`)
  - [x] Omitted duplicate `preview_frame` from `gameplay.snapshot()` and 30 Hz ticks
  - [x] Added `desktop/tests/test_overlay_click_safety_v08.py` (26 tests)
- [x] **Compact `720×500` UI & Click/RPC/DOM Fixes (`v08-compact-ui`)**
  - [x] Blocked hidden panel and `#app-bg-layer` pointer interception; added WebView2 `postMessage` RPC wire fallback; added `dataset.sig` DOM churn guards
  - [x] Compact single-row header/tablist, **Always on Top** switch, **Revo Size (`720×500`)**, Smart Update bar, Wiki Sync card, 5 themes + animated backgrounds + custom upload, Remote Dashboard card
- [x] **Go Backend v0.8.0-alpha (`v08-go-backend`)**
  - [x] `AppConfig.{AlwaysOnTop,CompactMode,WindowWidth,WindowHeight}`, `UpdatesConfig.AutoWikiSync`, `UIConfig`, `RemoteDashboardConfig`
  - [x] Local updater SHA-256 staging & rollback (`updater`), BSS Wiki & cross-macro sync (`wikisync`), password-protected Remote Progress Dashboard (`remotedash`), `200ms` UI status throttle, `set_always_on_top` control + `setWindowTopmost` Win32 handler
- [x] **QA, Tests, CI & Docs (`v08-qa-release`)**
  - [x] Fixed `desktop/tests/test_vision_detector_onnx.py` & `desktop/tests/test_e2e_full_v07.py`; bumped `revmacro/server.py`
  - [x] Added `desktop/tests/test_e2e_full_v08.py` and `desktop/tests/test_ui_browser_clicks.py` (Playwright Chrome at `720×500` & `560×400` + WebView2 RPC fallback)
  - [x] Updated `.github/workflows/desktop.yml`, `.github/workflows/release.yml`, `.github/ISSUE_TEMPLATE/bug_report.yml`, `README.md`, `INSTALL.md`, `desktop/README.md`, `CHANGELOG.md`, `ROADMAP.md`, `PROGRESS.md`
  - [x] Local Go (`12/12` tested packages `-race`), Python (`desktop/tests/` `80 passed, 1 skipped` incl. `test_e2e_full_v07.py` & `test_e2e_full_v08.py`; `tests/` `38 passed`), Playwright Chrome (`4 passed` at `720×500` & `560×400` + WebView2 RPC fallback), PyInstaller (`135.73 MiB` standalone), PE header (`Subsystem=2`, `.rsrc`), isolated `--self-test` (`version="0.8.0-alpha"`, `onnx_model_bundled=true`) green
  - [x] Pushed `backup/v0.7.0-alpha-stable` (`f3c3bf7`), committed & pushed `a6e1cfe` to `main`, Windows CI green ([`desktop.yml` #52760675990](https://github.com/ArxLive1/Projecthoney/actions/runs/52760675990))
  - [x] Tagged & published pre-release [`v0.8.0-alpha`](https://github.com/ArxLive1/Projecthoney/releases/tag/v0.8.0-alpha) (`86f5cad` -> `a6e1cfe`) via [`release.yml` #52761111967](https://github.com/ArxLive1/Projecthoney/actions/runs/52761111967) & [`desktop.yml` #52761112047](https://github.com/ArxLive1/Projecthoney/actions/runs/52761112047) (ONLY `Projecthoney-Desktop-Windows-x64.zip` `100,520,603` bytes + `SHA256SUMS.txt` `103` bytes); superseded `v0.7.0-alpha` release/tag deleted while all 3 backup branches remain intact

## Previous Milestone Summary (`v0.8.0-alpha`)

- **Release Commit:** `a6e1cfe` (`a6e1cfeaf22793c0eab81c7b42a66fd1fc3ee2a9`)
- **Annotated Tag:** `v0.8.0-alpha` (`86f5cadb2621bc59023452464ae588f9516ee059` -> `a6e1cfe`)
- **Pre-Release:** [`v0.8.0-alpha`](https://github.com/ArxLive1/Projecthoney/releases/tag/v0.8.0-alpha) (`isDraft: false`, `isPrerelease: true`; `Projecthoney-Desktop-Windows-x64.zip` `100,520,603` bytes + `SHA256SUMS.txt` `103` bytes)
- **CI Runs:** [`desktop.yml` #52760675990](https://github.com/ArxLive1/Projecthoney/actions/runs/52760675990) (`success`, `2m7s`), [`desktop.yml` #52761112047](https://github.com/ArxLive1/Projecthoney/actions/runs/52761112047) (`success`, `2m45s`), [`release.yml` #52761111967](https://github.com/ArxLive1/Projecthoney/actions/runs/52761111967) (`success`, `1m54s`)
- **Local Test Totals:** Go `12/12` tested packages `-race`, `desktop/tests/` `80 passed, 1 skipped`, Playwright Chrome `4 passed`, `tests/` `38 passed`

## Earlier Milestone Summary (`v0.7.0-alpha`)

- **HEAD prior to `v0.8.0-alpha`:** `f3c3bf7` (release commit `a3e9505`, backed up on `backup/v0.7.0-alpha-stable`)
- **CI Runs:** [`desktop.yml` #52640010428](https://github.com/ArxLive1/Projecthoney/actions/runs/52640010428) (`success`), [`desktop.yml` #52640420790](https://github.com/ArxLive1/Projecthoney/actions/runs/52640420790) (`success`), [`release.yml` #52640420751](https://github.com/ArxLive1/Projecthoney/actions/runs/52640420751) (`success`)
- **Local Test Totals:** Go `10/10` packages (`44` top-level PASS `-race`), `desktop/tests/` `53 passed`, `tests/` `38 passed`
