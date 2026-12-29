# Changelog

**Credits: ARX** · All releases are published on **[GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases)**.

## `v0.6.0-alpha` — Native Desktop 6-Tab Upgrade (Phases 1–3)

*Work in progress — Native desktop apps remain in Alpha development. Stable `v0.5.0-alpha` backup is preserved on branch [`backup/v0.5.0-alpha-stable`](https://github.com/ArxLive1/Projecthoney/tree/backup/v0.5.0-alpha-stable).*

### Changed &amp; Cleaned Up
- **Native-Only Release Downloads:** Removed non-native Studio and WebInstaller binaries (`Projecthoney.exe`, `Projecthoney-macos-arm64`, `Projecthoney-Standalone-linux-amd64`, and all WebInstallers) from releases and CI. Releases now ship only `Projecthoney-Desktop-Windows-x64.zip` and `SHA256SUMS.txt` (native macOS and Linux desktop builds coming later).
- **Removed Vic Hop:** Permanently stripped Vic Hop from task queues, presets, configuration defaults, UI, and documentation per current project rules.
- **Unified Version `0.6.0-alpha`:** Aligned Go backend, embedded UI, Python vision/gameplay worker, config defaults, launchers, tests, and CI self-test assertions.

### Added (Phases 1–3)
- **6-Tab Native WebView2 UI:** Expanded from 4 tabs to **Dashboard**, **Gather &amp; Presets**, **Timers &amp; Beesmas**, **Vision &amp; AI**, **Settings**, and **Troubleshooting Guide** with accessible `focusgroup` tabs, responsive container-query tables, native modal `<dialog>`, and `moveBefore`-backed priority reordering.
- **Phase 1 — Safety, RDP &amp; Diagnostics:** Same-session Windows RDP isolation (`current_session_only` via `ProcessIdToSessionId`), `Session ID` readout, Shift-Lock stuck &amp; close-menus-before-travel guards, disconnect/loading grace timer (`disconnect_grace_sec`), `auto` / `mss` / `wgc_dxgi` capture mode selector, HUD calibration overlay switch, local `.onnx` model manager, and read-only GitHub Releases update checker (`alpha` / `beta` / `stable`).
- **Phase 2 — Presets, Buff Bar, Patterns &amp; A\* Pathfinder:** 4 built-in hive presets (`blue_pine_meta`, `red_scorch_precise`, `white_gummy_vector`, `mixed_progression`) with Activate/Duplicate/Rename/Delete/Import/Export JSON modal, live top buff bar detector (Haste 0–10, Bear Morph, Oil, Super Smoothie, Star Passive, Effective Movespeed), 8 haste-compensated gather patterns, AST-safe Python DSL validator, and weighted no-reset A\* routing across all 17 BSS fields with bee-count gate checks.
- **Phase 3 — Smart Planters+ v2, Quests v2, Beesmas 2026 &amp; Tools:** Reorderable task priority queue, 16-planter tracker (including Paper &amp; Ticket) across 3 slots with plain-English diagnostics, strict 100% quest check with sticker prompt guard and per-giver skip toggles, Grid View / Pinned Quests HUD guard / Field Blooms &amp; 3m Auto-Bloom Shaker / 9 Holiday Stations with Claim/Reset actions, Dispensers &amp; Bug Runs, Auto-Jelly Hive Combo warning pause, Auto Feed Bee Grid View planner, and Memory Match solver.

---

## `v0.5.0-alpha` — Native Windows Desktop App & 3-Honeycomb Edition

*First public Alpha release replacing older experimental builds (`v0.1.0`–`v0.5.0`).*

### Added
- **Standalone Native Windows Desktop App (`Projecthoney-Desktop-Windows-x64.zip`):** Native Win32/WebView2 desktop window with a dark Windows 10/11 title bar, Go backend (`SendInput` scan codes, `PER_MONITOR_AWARE_V2` DPI window tracking), bundled Python OpenCV + ONNX Runtime vision worker (`projecthoney-vision.exe`), optional click-through transparent overlay, global **`F1`/`F2`/`F3`** hotkeys, and zero-port anonymous `stdin`/`stdout` pipe IPC — no browser tab, no localhost website, and no black console window.
- **Simplistic 3-Honeycomb App Logo:** Custom geometric 3-honeycomb emblem embedded in Windows `.exe` icons (`16px`–`256px` `.ico`), native titlebar/taskbar, favicons, UI headers, and READMEs.
- **First-Time-User GitHub Experience:** Streamlined storefront `README.md`, beginner quick-jump `INSTALL.md`, structured issue templates, PR checklist, and `CONTRIBUTING.md`.
- **Included Beesmas 2026 & Blooms Studio (`Projecthoney.exe`):** All-in-one Studio bundle covering Blue, Red, White, and Mixed hive presets, Grid View menu compatibility, Pinned Quests HUD guard, Field Blooms & Auto-Bloom Shaker (3m CD), all 9 Beesmas holiday machines, Bee Bear quests, Smart Planters+, no-reset A\* pathfinding, and AI Vic Hop.

### Changed
- **Unified Alpha Versioning:** Aligned Go, Python, Studio, launchers, config, and tests to `v0.5.0-alpha`.
- **Clean Node 24 CI Workflows:** Upgraded GitHub Actions workflows to `@v7`/`@v8`, hardened Windows PowerShell `--self-test` verification, and added automated PE `Subsystem == 2` + `.rsrc` icon/manifest checks.
- **Release Cleanup:** Removed older pre-Alpha releases (`v0.1.0`–`v0.4.0`) and superseded `v0.5.0` builds so new users always download the single latest release cleanly.
