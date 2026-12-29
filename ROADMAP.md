# Projecthoney Roadmap

Planned enhancements for future releases (not part of `v0.7.0-alpha`; targeted for the coming weeks).

> **Alpha Status:** Projecthoney native desktop apps are currently in Alpha (`v0.7.0-alpha`). All roadmap items keep Projecthoney 100% open-source, external-only (zero Roblox injection, zero cookies, zero paid cloud API keys), and store any user credentials strictly locally on-device. **Credits: ARX.**

---

## Upcoming Priorities

### 1. Local Update Handling
- Manage downloading, verifying (`SHA256SUMS.txt`), staging, and applying updates locally inside the desktop app without requiring manual GitHub downloads.
- Preserve local settings, profiles, and on-device credentials cleanly across upgrades, with safe rollback support.

### 2. Automated Bee Swarm Wiki Sync & Cross-Macro Intelligence
- Automatically pull Bee Swarm Simulator patch notes and update details from the Bee Swarm Wiki.
- Cross-reference updates and verified behavior changes across other macros and community repositories to keep field data, timers, and mechanics current.

### 3. Smart Update Notifications
- Display in-app alerts whenever a new Projecthoney release is available.
- Include a clear summary and practical recommendation on whether updating is necessary (for example: critical bug fix, game-patch compatibility, or optional enhancement).

### 4. Deep UI & Style Customization
- Support custom color themes and style presets beyond the default appearance.
- Add optional animated backgrounds and user-uploaded background images with readable foreground contrast.

### 5. Remote Progress Tracking Web Dashboard
- Offer a global web dashboard as an alternative to Discord webhooks for monitoring macro progress remotely.
- Protect access with password authentication where credentials remain stored strictly locally on the user's device.

---

## References
- Current progress tracker: [`PROGRESS.md`](PROGRESS.md)
- Desktop App Guide: [`desktop/README.md`](desktop/README.md)
