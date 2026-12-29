# Changelog

**Credits: ARX** · All releases are published on **[GitHub Releases](https://github.com/ArxLive1/Projecthoney/releases)**.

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
