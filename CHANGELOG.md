# Changelog

**Credits: ARX** · All releases are published on **[GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases)** · Upcoming plans in **[`ROADMAP.md`](ROADMAP.md)**.

## `v0.8.1-alpha` — 16 Multi-Niche Animations, GIF/WebP/Video Backdrops, Floating Stickers &amp; Appearance Studio

*Work in progress — Native desktop apps remain in Alpha development. Stable backups are preserved on branches [`backup/v0.8.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.8.0-alpha-stable), [`backup/v0.7.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.7.0-alpha-stable), [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable), and [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable). Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases.*

### Added
- **16 Multi-Niche Low-Memory Background Animations (6 Categories):**
  - **Pro Studio:** `liquid_gold_silk` (Liquid Gold Silk), `glass_bokeh` (Glass Bokeh Lounge).
  - **Bee Swarm:** `honeycomb_pulse` (Honeycomb Pulse), `golden_particles` (Golden Pollen), `pollen_bees` (Pollen &amp; Busy Bees), `hive_mind_neural` (Hive Mind Neural).
  - **Space:** `saturn_orrery` (Saturn Orrery), `earth_horizon` (Earth Horizon Orbit), `nebula_star_shower` (Nebula &amp; Star Shower).
  - **Cozy:** `sky_lanterns` (Sky &amp; River Lanterns), `sakura_twilight` (Sakura Twilight), `rain_on_glass` (Midnight Rain on Glass).
  - **Coder:** `coder_stream` (Monokai/Matrix Stream), `circuit_nodes` (PCB Circuit Pulse).
  - **Roblox &amp; Custom:** `roblox_obby_studs` (Obby Studs &amp; Pads), `custom_sprites` (Custom Floating Sprites).
- **Memory-Safe Animated GIF, WebP &amp; Short Loop Video Backdrop Uploads (≤ 8 MB, disk-backed):** Replaces the 120 KB JPEG limit with disk-backed raw media storage (`ui_background.bin` + `ui_background_meta.json`, migrating legacy `ui_background.json` automatically) and `GET /api/ui/background/raw` for zero steady-state Go RAM bloat and clean Blob URL lifecycle management. Supports `image/gif`, `image/webp`, `image/png`, `image/jpeg`, `video/webm`, and `video/mp4`; rejects SVG/HTML/external URLs.
- **4 Custom Floating Stickers (`GET`/`POST /api/ui/sprites`):** Upload up to 4 custom floating PNG/GIF/WebP/JPEG stickers (≤ 512 KB raw each, disk-backed in `ui_sprites.json`, SVG rejected) layered directly behind transparent cards.
- **Offline-Safe Appearance Studio:** 6 offline system font vibes (`clean_sans`, `coder_mono`, `hacker_term`, `cyber_display`, `playful_round`, `retro_arcade`), custom accent color picker + 6 swatches, `anim_speed` / `anim_intensity` (density) / `card_opacity` (glass opacity) sliders, translucent cards &amp; glow switches, **Pause/Play Motion** control (WCAG 2.2.2) + `prefers-reduced-motion` support, and **Eco-Pause When Roblox Focused** (0% background CPU while farming).

---

## `v0.8.0-alpha` — Click Fix, Compact 720×500 UI, Local Staging/Rollback, Wiki Sync, Themes &amp; Remote Dashboard

*Work in progress — Native desktop apps remain in Alpha development. Stable backups are preserved on branches [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable), [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable), and [`backup/v0.7.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.7.0-alpha-stable). Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases.*

### Fixed
- **Unclickable Buttons &amp; Hidden Layer Interception:** Disabled pointer events on hidden tab panels (`[role="tabpanel"][hidden]`) and `#app-bg-layer`, kept `.app-shell` above backgrounds, and stabilized `clearChildren()` DOM churn using `dataset.sig` guards across telemetry ticks.
- **WebView2 Async Bind Race:** Added a direct `window.chrome.webview.postMessage` RPC wire fallback (`window._rpc`) in `apiFetch()` and replaced cached `isNativeApp` with dynamic `isNativeMode()`.
- **Win32 Overlay Focus Gating &amp; Window Cutouts:** Moved `_Win32GDIOverlay` to a dedicated daemon GUI thread with `WM_NCHITTEST -&gt; HTTRANSPARENT` and `WM_MOUSEACTIVATE -&gt; MA_NOACTIVATE`, kept it hidden unless Roblox is focused &amp; running (or HUD calibration is active), and subtracted intersecting `Projecthoney Desktop` top-level windows using `CombineRgn(RGN_DIFF)`.
- **Preview Payload Deduplication &amp; Throttling:** Stopped re-sending duplicate `preview_frame` blobs inside `gameplay` and on 30 Hz ticks, throttled Go `detections` UI pushes to `200ms`, and skipped redundant `ReleaseAll()` calls while idle/paused.

### Added
- **Compact Revolution-Sized Window (`720×500`, min `560×400`):** Single-row compact header + tablist, **Revo Size (`720×500`)** quick button, and live **Always on Top** (`HWND_TOPMOST`) Green/Red switch synced between header and **Settings**.
- **Local Update Staging, SHA-256 Verification &amp; Rollback (`updater`):** Downloads and verifies `SHA256SUMS.txt` + archive (rejecting mismatches, zip-slip, and symlinks), backs up existing files while preserving `config.json`, emits `apply-staged-update.bat` + `staged_manifest.json`, and supports 1-click **Rollback Last Update**.
- **Smart Update Notifications:** In-app banner (`#smart-update-bar`) showing urgency (`optional`, `game_patch`, `critical_fix`), version, recommendation summary, **Stage Update**, and persistent **Dismiss**.
- **Bee Swarm Wiki &amp; Cross-Macro Sync (`wikisync`):** Queries the BSS Fandom MediaWiki API and `nosyliam/revolution-macro` / `NatroTeam/NatroMacro` latest release tags (`5s` timeout, cached locally in `wiki_sync_cache.json`, with offline 2026 Beesmas baseline fallback).
- **Themes, Animated CSS Backgrounds &amp; Custom Image Upload:** 5 `light-dark()` color themes (`obsidian_amber`, `midnight_blue`, `crimson_scorch`, `gummy_nebula`, `emerald_clover`), 2 compositor-only CSS animations (`honeycomb_pulse`, `golden_particles`, opted in under `prefers-reduced-motion: no-preference`), dim slider (`0.50–0.98`), and client-side compressed JPEG background uploader (≤ 120 KB).
- **Password-Protected Remote Progress Dashboard (`remotedash`):** Optional mobile-ready web dashboard authenticated strictly against on-device local credentials (HMAC-SHA256 `HttpOnly` `SameSite=Strict` cookie, per-IP rate limiting, live summary, `pause`/`resume`/**`F3 Emergency Stop`**, auto-stopped on local auth reset).

---

## `v0.7.0-alpha` — Hive AI Gather, Bundled ONNX, Win32 Overlay, 12-Check Auto-Doctor &amp; Local Auth

*Work in progress — Native desktop apps remain in Alpha development. Stable backups are preserved on branches [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable) and [`backup/v0.6.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.6.0-alpha-stable). Only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` ship in Alpha releases.*

### Added
- **Revolution-Style Hive AI Token Gathering (`ai_gather`, Default Pattern):** 1-click **Blue**, **Red** (Precise Target sniper hold), **White** (Triangulate &amp; Marks), and **Mixed** Hive AI mode cards in **Gather &amp; Presets**; Auto-Sprinkler (`slot 1–7`), Drift Compensation to Field Anchor (`center`, corners, max drift studs), Eco/Loot modes, Duped Token Priority, Bubble &amp; Mark Chain, Hazard Spike Dodge, Auto-Convert Bag (`50–100%`), 8 Token Category Priority toggles, and 5 opt-in Hotbar Auto-Use Toys (`snowflake`, `micro_converter`, `coconut`, `gumdrops`, `whirligig`).
- **Bundled `models/yolov8n_bss.onnx` + OpenCV Fusion:** Deterministic pure-Python spatial 20×20 patch-grid ONNX detector bundled in `desktop/models/` and PyInstaller builds so AI token detection works out of the box (`onnx_model_bundled: true` in `--self-test`).
- **Pure-Win32 Live Token Overlay (`F2`, ON by Default):** Replaced Tcl/Tk overlay on Windows with a pure Win32 ctypes topmost click-through layered window drawing bounding boxes, confidence pills, AI Target Lock vector line, and Hive AI badge.
- **Black-Screen Fix (`PrintWindow`) &amp; Live Camera Snapshot Preview:** Added `window_direct` (`PrintWindow`) capture mode with automatic black-frame fallback in `auto` mode, Vision Health strip, live annotated preview `<img>` (`status.preview_frame`), and **Capture Test Frame** action in **Vision &amp; AI**.
- **Green (ON) / Red (OFF) Toggle Switches &amp; Dashboard Quick Controls:** All switches render Emerald Green (`ON`) / Crimson Red (`OFF`) with explicit `ON`/`OFF` pills and plain-English descriptions, plus a Live AI Gather Telemetry Banner and 8 instant-save Quick Master Switches on the **Dashboard**.
- **12-Check Interactive Auto-Troubleshooter (`diagnostics`):** Replaced static help text with **Run Full System Check**, **Auto-Fix All Issues**, **Copy Diagnostic Report**, 12 live PASS/CHECK/FIX NEEDED cards, 1-click **Auto-Fix Now** actions, collapsible quick-fix guides, and a **Roadmap** preview pointing to [`ROADMAP.md`](ROADMAP.md).
- **On-Device Local Account Lock (`localauth`):** Optional PBKDF2-HMAC-SHA256 (`210,000` iterations, random 16-byte salt) username &amp; password lock saved locally in `%LOCALAPPDATA%\Projecthoney\local_account.json`, with header account chip, Settings setup/reset form (`RESET` confirmation), native `<dialog id="local-auth-lock-dialog">` unlock modal, HTTP `423 Locked` route guard, and permanent **`F3` Emergency Stop bypass**.

### Fixed
- **Overlay Toggle Bug in Go Supervisor:** Removed the `--no-overlay` CLI flag passed at vision worker spawn so dynamic `F2` / UI overlay toggles always work cleanly.
- **Classic Gather Pattern Coverage:** Added all 8 built-in haste-compensated patterns natively inside the Go input controller alongside `ai_gather`.

---

## `v0.6.0-alpha` — Native Desktop 6-Tab Upgrade (Phases 1–3)

*Work in progress — Native desktop apps remain in Alpha development. Stable `v0.5.0-alpha` backup is preserved on branch [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable).*

### Changed &amp; Cleaned Up
- **Native-Only Release Downloads:** Removed non-native Studio and WebInstaller binaries from releases and CI. Releases ship only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` (native macOS and Linux desktop builds coming later).
- **Removed Unsupported Legacy Hopping Tasks:** Permanently stripped removed hopping features from task queues, presets, configuration defaults, UI, and documentation per current project rules.
- **Unified Version `0.6.0-alpha`:** Aligned Go backend, embedded UI, Python vision/gameplay worker, config defaults, launchers, tests, and CI self-test assertions.

### Added (Phases 1–3)
- **6-Tab Native WebView2 UI:** Expanded from 4 tabs to **Dashboard**, **Gather &amp; Presets**, **Timers &amp; Beesmas**, **Vision &amp; AI**, **Settings**, and **Troubleshooting Guide** with accessible `focusgroup` tabs, responsive container-query tables, native modal `<dialog>`, and `moveBefore`-backed priority reordering.
- **Phase 1 — Safety, RDP &amp; Diagnostics:** Same-session Windows RDP isolation (`current_session_only` via `ProcessIdToSessionId`), `Session ID` readout, Shift-Lock stuck &amp; close-menus-before-travel guards, disconnect/loading grace timer (`disconnect_grace_sec`), `auto` / `mss` / `wgc_dxgi` capture mode selector, HUD calibration overlay switch, local `.onnx` model manager, and read-only GitHub Releases update checker (`alpha` / `beta` / `stable`).
- **Phase 2 — Presets, Buff Bar, Patterns &amp; A\* Pathfinder:** 4 built-in hive presets (`blue_pine_meta`, `red_scorch_precise`, `white_gummy_vector`, `mixed_progression`) with Activate/Duplicate/Rename/Delete/Import/Export JSON modal, live top buff bar detector (Haste 0–10, Bear Morph, Oil, Super Smoothie, Star Passive, Effective Movespeed), 8 haste-compensated gather patterns, AST-safe Python DSL validator, and weighted no-reset A\* routing across all 17 BSS fields with bee-count gate checks.
- **Phase 3 — Smart Planters+ v2, Quests v2, Beesmas 2026 &amp; Tools:** Reorderable task priority queue, 16-planter tracker (including Paper &amp; Ticket) across 3 slots with plain-English diagnostics, strict 100% quest check with sticker prompt guard and per-giver skip toggles, Grid View / Pinned Quests HUD guard / Field Blooms &amp; 3m Auto-Bloom Shaker / 9 Holiday Stations with Claim/Reset actions, Dispensers &amp; Bug Runs, Auto-Jelly Hive Combo warning pause, Auto Feed Bee Grid View planner, and Memory Match solver.

---

## `v0.5.0-alpha` — Native Windows Desktop App &amp; 3-Honeycomb Edition

*First public Alpha release replacing older experimental builds (`v0.1.0`–`v0.5.0`).*

### Added
- **Standalone Native Windows Desktop App (`Projecthoney-Desktop-Windows-x64.zip`):** Native Win32/WebView2 desktop window with a dark Windows 10/11 title bar, Go backend (`SendInput` scan codes, `PER_MONITOR_AWARE_V2` DPI window tracking), bundled Python OpenCV + ONNX Runtime vision worker (`projecthoney-vision.exe`), optional click-through transparent overlay, global **`F1`/`F2`/`F3`** hotkeys, and zero-port anonymous `stdin`/`stdout` pipe IPC.
- **Simplistic 3-Honeycomb App Logo:** Custom geometric 3-honeycomb emblem embedded in Windows `.exe` icons (`16px`–`256px` `.ico`), native titlebar/taskbar, favicons, UI headers, and READMEs.
- **First-Time-User GitHub Experience:** Streamlined storefront `README.md`, beginner quick-jump `INSTALL.md`, structured issue templates, PR checklist, and `CONTRIBUTING.md`.
- **Beesmas 2026 &amp; Blooms Support:** Covered Blue, Red, White, and Mixed hive presets, Grid View menu compatibility, Pinned Quests HUD guard, Field Blooms &amp; Auto-Bloom Shaker (3m CD), all 9 Beesmas holiday machines, Bee Bear quests, Smart Planters+, and no-reset A\* pathfinding.

### Changed
- **Unified Alpha Versioning:** Aligned Go, Python, launchers, config, and tests to `v0.5.0-alpha`.
- **Clean Node 24 CI Workflows:** Upgraded GitHub Actions workflows to `@v7`/`@v8`, hardened Windows PowerShell `--self-test` verification, and added automated PE `Subsystem == 2` + `.rsrc` icon/manifest checks.
