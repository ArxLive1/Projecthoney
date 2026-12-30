# Projecthoney Roadmap

Projecthoney native desktop apps are currently in Alpha (`v0.8.1-alpha`). All implemented and planned items keep Projecthoney 100% open-source, external-only (zero Roblox injection, zero cookies, zero paid cloud API keys), and store any user credentials strictly locally on-device. **Credits: ARX.**

---

## Shipped in `v0.8.0-alpha`

### 1. Local Update Handling
- [x] Download, verify (`SHA256SUMS.txt`), stage updates locally inside the app (blocking mismatches, zip-slip, and symlinks), emit `apply-staged-update.bat`, preserve `config.json`, and support 1-click **Rollback Last Update**.

### 2. Automated Bee Swarm Wiki Sync & Cross-Macro Intelligence
- [x] Pull Bee Swarm Simulator patch/Beesmas status from the Fandom MediaWiki API and cross-reference `nosyliam/revolution-macro` & `NatroTeam/NatroMacro` release tags (cached locally with offline 2026 Beesmas baseline fallback).

### 3. Smart Update Notifications
- [x] In-app notification banner surfacing urgency (`optional`, `game_patch`, `critical_fix`), version, recommendation summary, **Stage Update**, and persistent **Dismiss**.

### 4. Deep UI & Style Customization
- [x] 5 `light-dark()` color themes (`obsidian_amber`, `midnight_blue`, `crimson_scorch`, `gummy_nebula`, `emerald_clover`), 2 reduced-motion-safe animated CSS backgrounds, dim opacity slider (`0.50–0.98`), and client-side compressed custom background upload (≤ 120 KB).

### 5. Remote Progress Tracking Web Dashboard
- [x] Password-protected mobile web dashboard authenticated against strictly on-device local credentials (HMAC-SHA256 `HttpOnly` cookie, per-IP rate limiting, live telemetry summary, and remote **F3 Emergency Stop**).

---

## Next Priorities (`v0.9.0-alpha` & Later)

- **Automated Signed Native Builds & Native Auto-Apply Helper:** Optional code-signing when available and seamless restart-and-apply flow for staged updates.
- **Native macOS & Linux Desktop Shells:** Package native desktop windows beyond Windows x64 while preserving anonymous pipe IPC.
- **Expanded Cross-Macro Patch Diffs:** Deeper automated field/timer diff hints when upstream BSS Wiki or community macro notes indicate mechanic changes.
- **Remote Dashboard TLS / Tunnel Guidance & Mobile History Charts:** Optional local HTTPS setup guide and rolling honey/token rate charts in the remote dashboard.
- **Community ONNX Model Pack Manager:** Opt-in checksum-verified model pack imports alongside the bundled `yolov8n_bss.onnx` detector.

---

## References
- Current progress tracker: [`PROGRESS.md`](PROGRESS.md)
- Desktop App Guide: [`desktop/README.md`](desktop/README.md)
