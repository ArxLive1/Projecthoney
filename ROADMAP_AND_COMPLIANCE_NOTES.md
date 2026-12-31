# Projecthoney — Roadmap & Clean-Room Compliance Notes

> **Project:** Projecthoney (`ArxLive1/Projecthoney`) — **MIT License (`Copyright (c) 2026 ARX`)**
> **Architecture:** 100% external screen capture + Win32 `SendInput` native Windows desktop automation (`desktop/go/` + `desktop/vision/`). Zero Roblox memory injection, zero account cookies, zero paid cloud API keys.
> **Credits:** **ARX**

> [!NOTE]
> **Clean-Room Audit Attestation (`2026-12-31 UTC`)**
> External research on `Fuzzy-Team/Fuzzy-Macro` was strictly limited to two public, non-code documents:
> 1. The repository `LICENSE` file: https://github.com/Fuzzy-Team/Fuzzy-Macro/blob/main/LICENSE
> 2. The public `1.5.1` release notes: https://github.com/Fuzzy-Team/Fuzzy-Macro/releases/tag/1.5.1 (published `2026-12-29T10:13:46Z`)
>
> **Zero** source files, scripts, pattern files, coordinate tables, HSV thresholds, template images, model weights, or verbatim UI strings were viewed, cloned, copied, or ported. All architecture proposals below are original designs tailored strictly to Projecthoney's own Go + Python codebase.

---

## Clean-Room Research & Architecture Gap Analysis

### 1. License Summary & Derivative-Work Boundaries

#### Exact `Fuzzy-Macro` License Terms

From `Fuzzy-Team/Fuzzy-Macro`'s `LICENSE` file (https://github.com/Fuzzy-Team/Fuzzy-Macro/blob/main/LICENSE):

| Field | Exact Term |
| --- | --- |
| **SPDX Identifier** | `GPL-3.0` |
| **Full License** | GNU General Public License, Version 3 (`29 June 2007`), Free Software Foundation, Inc. |
| **Copyright Notice** | `Fuzzy Macro. Copyright (c) 2026 Fuzzy Team.` |
| **Upstream Attribution Footer** | States that portions inherited from **Existance Macro** are originally under the **BSD 4-Clause** license; Existance explicitly agreed to `Fuzzy-Macro` being released under `GPL-3.0` with those portions included. As part of `Fuzzy-Macro`, they are distributed under `GPL-3.0`, while the original BSD 4-Clause notice is retained as credit in `NOTICE`. |
| **Derivative-Work Propagation** | Strong viral copyleft (`GPL-3.0` §§ 0, 2, 4, 5). |
| **Binary Redistribution** | Must furnish complete Corresponding Source under `GPL-3.0` (`GPL-3.0` § 6). |
| **Patent & Anti-Tivoization Clauses** | Express patent license with non-discriminatory conditions and anti-Tivoization rules prohibiting consumer-device modification locks (`GPL-3.0` §§ 6, 7, 11). |
| **Warranty** | Disclaimed (`ABSOLUTELY NO WARRANTY`). |

#### Copyleft Obligations & Why Copying Conflicts with Projecthoney

Projecthoney is distributed under the permissive **MIT License** (`LICENSE`, `Copyright (c) 2026 ARX`), which permits redistribution, modification, and future closed-source or dual licensing without forcing downstream recipients to publish derived source code. By contrast, `GPL-3.0` imposes obligations that are legally incompatible with keeping Projecthoney MIT-licensed or retaining future licensing flexibility:

1. **Strong Copyleft ("Work Based on the Program", §§ 0, 2, 4, 5):** Copying, adapting, translating (including rewriting Python or AutoHotkey logic in Go or Python), or incorporating copyrightable expression from `Fuzzy-Macro` creates a derivative work that must be conveyed **as a whole** under `GPL-3.0` with no additional restrictions.
2. **Corresponding Source for Binaries (§ 6):** Shipping compiled executables (`Projecthoney-Desktop.exe` and `projecthoney-vision.exe`) containing GPL-3.0-derived expression obligates Projecthoney to supply full corresponding source code, build scripts, and installation instructions under `GPL-3.0`.
3. **No Proprietary Incorporation:** The `GPL-3.0` appendix states verbatim: *"The GNU General Public License does not permit incorporating your program into proprietary programs."* Even a single ported helper function, pattern file, or asset contaminates the licensing status of the entire shipped artifact and forecloses future closed-source or dual-licensing options.
4. **No Unchecked BSD 4-Clause Inheritance:** Because the `Fuzzy-Macro` footer explicitly distributes the upstream `Existance Macro` portions **under `GPL-3.0`** as part of `Fuzzy-Macro`, taking any material from `Fuzzy-Macro` triggers `GPL-3.0` obligations (and BSD 4-Clause advertising-clause considerations if sourced separately).

#### Strict Clean-Room Rules Projecthoney Must Follow

To guarantee Projecthoney remains an independent, unencumbered MIT-licensed work:

1. **Rule 1 — Zero External Source, Pattern, or Asset Access:** Contributors, reviewers, and automated agents must **never** view, clone, decompile, copy, or translate `.py`, `.ahk`, `.go`, `.js`, pattern files, coordinate/timing tables, HSV thresholds, template PNGs, ONNX weights, or verbatim UI text from `Fuzzy-Macro` or any other GPL/AGPL-licensed macro.
2. **Rule 2 — Idea vs. Expression Boundary (17 U.S.C. § 102(b)):** Copyright protects concrete *expression*, not abstract *ideas*, procedures, or domain concepts. Only high-level behavioral concepts (for example, benchmarking pattern efficiency per minute, suspending timers on window focus loss, or converting pollen before mob combat) may inform Projecthoney's roadmap, documented strictly in original functional language.
3. **Rule 3 — Independent Clean-Room Implementation:** Every Go package (`desktop/go/internal/*`), Python module (`desktop/vision/*`), IPC schema, state machine, persistence format, and UI layout must be designed and written independently against Projecthoney's own codebase and abstractions.
4. **Rule 4 — Third-Party Pattern & PR Hygiene:** Do not bundle external GPL pattern libraries into the repository or release archive. User-authored custom paths run strictly through Projecthoney's own AST-validated DSL (`compile_custom_dsl` in `desktop/vision/gameplay.py`). External pull requests must confirm original, MIT-compatible authorship.
5. **Rule 5 — Provenance Logging:** Whenever community release notes inspire a high-level roadmap item, record the exact non-code source URL, date reviewed, and clean-room attestation in this document before writing implementation code.

---

### 2. High-Level Concept Extraction (`Fuzzy-Macro` `v1.5.1` Release Notes)

The following high-level automation concepts were abstracted purely from the public `1.5.1` release notes (`2026-12-29`), phrased in original functional terms:

1. **Pattern Honey-Per-Minute Comparison:** Empirically timing full gather cycles on configured fields to measure honey yield per minute across candidate gather patterns. Supports both passive measurement (*observe trips only*) and automated trial selection (*execute each candidate pattern for a fixed trip count, e.g., `3` cycles, then promote the top performer*). Trips returning via character reset are excluded from honey-rate comparison because resetting discards unconverted backpack pollen.
2. **Stuck-Walk Route Learning (Navigation Failsafe):** Observing a baseline set of healthy hive-to-field and field-to-hive walks per route before enabling anomaly detection, then triggering an automatic reset recovery if live traversal gets stuck against terrain or map geometry.
3. **Window-Focus Auto-Pausing with Remaining-Time Preservation:** Monitoring foreground window focus so gathering and hotbar inputs pause whenever another window supersedes Roblox, preserving remaining gather duration when focus returns, excluding paused durations from rate/session reports, and optionally refocusing Roblox after a configurable maximum pause duration (defaulting to a 10-minute grace window in the concept).
4. **Convert-Before-Mob-Fight Sequencing (Pollen Preservation):** Performing a hive conversion pass before dispatching ready quest-mob fights (or non-gather collection runs) instead of immediately resetting and forfeiting carried backpack pollen, paired with clear UI warnings whenever reset-based hive return is selected.
5. **Hotbar Daily Limits & Granular Slot State Tracking:** Augmenting hotbar slot automation with midnight-resetting daily press caps (`0` = unlimited), configurable multi-press burst counts (`1–10`) with inter-press spacing, item timer presets, contextual trigger preconditions (such as waiting until the backpack is empty and a hive balloon is converting before firing conversion buffs, or blocking key presses while chat or another app is active), and live readouts for remaining cooldowns, wait reasons, and session/daily counts.
6. **Remote / Slash-Command Recovery & Non-Blocking Diagnostics:** Avoiding modal desktop dialogs (for permissions, display stalls, or drift warnings) in favor of non-blocking log and remote alerts; validating broken settings at Start with remediation guidance; reporting explicit last-stop reasons; offering interactive remote recovery controls (restart/dismiss actions on stop alerts, task reordering, and timeout-defaulted keep/reroll prompts); and handling network outages without exhausting reconnect budgets.
7. **Additional High-Level Domain Refinements:** Per-field persistent configuration memory and per-field sprinkler spacing, hive-color-specific AI token priority filtering with a *loot-only* mode, manual cooldown offsets for planter bonus drops alongside post-harvest nectar forecasting, and progressive retry backoff after failed boss fights.

---

### 3. Original Architecture Gap Analysis (Tailored to Projecthoney)

#### Capability Comparison Matrix

| Capability Area | Current Projecthoney Engine Baseline (`v0.8.2-alpha` / `v0.9.0-alpha`) | Identified Architectural Gap | Target Projecthoney Modules |
| --- | --- | --- | --- |
| **Pattern Yield Comparison** | `compile_gather_pattern` (`gameplay.py:461`), AST-safe `compile_custom_dsl` (`gameplay.py:560`), 10 Hz `detect_backpack_full_fast` (`gameplay.py:2467`), `MacroCycleController` (`gameplay.py:3630`). | No per-trip duration/yield telemetry, no honey-delta capture across `make_honey`, no exclusion tagging for `reset` returns, and no multi-trial A/B selector. | `desktop/vision/gameplay.py` (`PatternYieldTracker`, `MacroCycleController`), `desktop/go/internal/ipc/hub.go` |
| **Stuck-Walk Route Learning** | `_MAP_NODES` A* `plan_field_route` (`gameplay.py:900`), timed open-loop travel legs `plan_field_travel_legs` (`gameplay.py:3299`), `_advance_leg` (`gameplay.py:3860`), zone check `detect_screen_location` (`gameplay.py:3025`). | No frame-delta / optical-flow stall detection during movement legs, no self-calibrated route checkpoints, and no escalating unjam -> early reset recovery. | `desktop/vision/gameplay.py` (`RouteStuckMonitor`), `desktop/vision/worker.py` |
| **Window-Focus Auto-Pausing** | **Already enforced in Go:** `Safety.PauseOnFocusLoss` -> `StatePausedFocusLoss`, `AutoResumeOnFocus`, immediate `inputCtrl.ReleaseAll()` (`desktop/go/internal/ipc/hub.go:1482, 2023`). | `MacroCycleController.notify_state` (`gameplay.py:3724-3744`) wipes `phase`, `_active_legs`, and `_gather_elapsed_sec` on **every** non-`running` state, causing Alt-Tab resumes to restart from `orient`. No optional `MaxFocusPauseSec` watchdog. | `desktop/vision/gameplay.py` (`MacroCycleController.notify_state`), `desktop/go/internal/config/config.go`, `desktop/go/internal/ipc/hub.go` |
| **Convert-Before-Mob-Fight Sequencing** | `GameplayConfig.TaskPriority` (`config.go:210`) orders `planters`, `beesmas`, `quests`, `dispensers`, `bug_runs`, `gather`; 10 Hz `detect_backpack_full_fast` triggers `return_to_hive` at full bag. | No pre-preemption conversion barrier when a combat/mob or station task interrupts an active gather with a partially full backpack; reset warning can be made more explicit next to `convert_return_mode`. | `desktop/vision/gameplay.py` (`MacroCycleController`, `GameplayEngine`), `desktop/go/uiassets/static/index.html` |
| **Hotbar Daily Limits & State Tracking** | `HotbarToyConfig` (`config.go:91`) has `{Enabled, Slot, IntervalSec}`; `AIGatherController.step` (`gameplay.py:2784-2793`) fires strictly on `interval_sec` while `running`. | No midnight-resetting daily cap ledger, no burst count/spacing controls, no contextual preconditions (e.g., empty bag + converting balloon), no chat-open guard on hotbar taps, and no per-slot live wait/usage telemetry. | `desktop/go/internal/config/config.go`, `desktop/vision/gameplay.py` (`HotbarSlotGovernor`), `desktop/go/internal/ipc/hub.go` |
| **Remote Recovery & Non-Blocking Diagnostics** | On-device PBKDF2 + HMAC-SHA256 Remote Dashboard (`desktop/go/internal/remotedash/server.go`) + LAN/Tailscale/`cloudflared` tunnel (`tunnel.go`) + 12-check Auto-Doctor (`desktop/go/internal/diagnostics/doctor.go`). `POST /api/remote/control` supports `pause`, `resume`, `emergency_stop`. | No Discord bot dependency (intentional), **but** `remotedash` lacks structured pre-start Auto-Doctor blockers, `last_stop_reason`, `relaunch_from_estop` / `unstuck_reset_to_hive` / `relocate_window` / `reorder_tasks` actions, preview snapshot pings, and timeout-defaulted interactive prompts. | `desktop/go/internal/remotedash/server.go`, `desktop/go/internal/ipc/hub.go`, `desktop/go/internal/diagnostics/doctor.go` |

#### Clean-Room Target Architecture Diagram

```mermaid
flowchart TD
    subgraph GoShell["Go Native Desktop Core (desktop/go/)"]
        Hub["IPC State Hub (internal/ipc/hub.go)"]
        Config["Config & Schema (internal/config/config.go)"]
        Input["Win32 SendInput (internal/input/controller.go)"]
        Win["Window Locator (internal/window/)"]
        Doc["Auto-Doctor (internal/diagnostics/doctor.go)"]
        Remote["Remote Dashboard (internal/remotedash/server.go)"]
        Upd["Updater & TX Runner (internal/updater/)"]
    end

    subgraph PyWorker["Python Vision Worker (desktop/vision/)"]
        Worker["Worker Loop & Pipe (worker.py)"]
        Engine["GameplayEngine (gameplay.py)"]
        Cycle["MacroCycleController (gameplay.py)"]
        AIGather["AIGatherController (gameplay.py)"]
        Yield["NEW: PatternYieldTracker"]
        Stuck["NEW: RouteStuckMonitor"]
        Hotbar["NEW: HotbarSlotGovernor"]
    end

    subgraph LocalStore["Local On-Device Storage (%LOCALAPPDATA%/Projecthoney/)"]
        TelJSON["pattern_telemetry.json"]
        RouteJSON["route_signatures.json"]
        HotbarJSON["hotbar_ledger.json"]
        AcctJSON["local_account.json (0600)"]
    end

    Hub <-->|"Anonymous Pipe / JSON"| Worker
    Config --> Hub
    Win -->|"IsFocused & Client Rect"| Hub
    Hub -->|"PauseOnFocusLoss / ReleaseAll"| Input
    Doc -->|"Pre-flight blockers"| Remote
    Remote <-->|"PBKDF2 + HMAC cookie"| AcctJSON
    Worker --> Engine
    Engine --> Cycle
    Engine --> AIGather
    Cycle -->|"Suspend / Resume / Barrier"| Yield
    Cycle -->|"Leg frame delta & checkpoints"| Stuck
    AIGather -->|"Quota / Burst / Chat guard"| Hotbar
    Yield --> TelJSON
    Stuck --> RouteJSON
    Hotbar --> HotbarJSON
    Upd -.->|"Detached Swap & Boot Verify"| GoShell
```

#### Original Clean-Room Implementation Designs

##### 3.1 Pattern Yield Telemetry & Multi-Trial Selector (`PatternYieldTracker`)
- **Existing Baseline:** `compile_gather_pattern` (`desktop/vision/gameplay.py:461`), `compile_custom_dsl` (`gameplay.py:560`), 10 Hz `detect_backpack_full_fast` (`gameplay.py:2467`), and `MacroCycleController` (`gameplay.py:3630`).
- **Original Design:**
  - Hook lifecycle boundaries inside `MacroCycleController` (`_enter_gather` -> `_enter_return` -> `_enter_make_honey` completion) to capture:
    1. `active_gather_sec`: monotonic seconds accumulated **only** while `state == "running"` and `phase == "gather"`.
    2. `bag_fill_rate_pct_per_min`: slope computed from `estimate_bag_fill_pct` samples over `active_gather_sec`.
    3. `honey_delta` (optional): difference in top-HUD honey counter readings captured immediately before leaving the field and immediately after `make_honey` empties the bag.
  - **Reset-Loss Guard:** Automatically classify any cycle using `convert_return_mode == "reset"` when `bag_fill_pct > 5.0` as `measurement_kind = "fill_rate_only"`, excluding it from honey-per-minute rankings so reset losses never distort comparisons.
  - **Statistical Tracking & Storage:** Maintain Welford online mean/variance plus bounded rolling median samples keyed by `(field, pattern, pattern_width, hive_color)` in `%LOCALAPPDATA%\Projecthoney\pattern_telemetry.json`.
  - **Opt-In Trial Mode:** Add a `measure_only` vs. `auto_select` mode executing `K` complete valid trips per candidate pattern (default `K = 3`), promoting the pattern with the highest median honey/min (or fill-rate/min if HUD digits are unavailable) via a clean-room IPC event back to `config.Automation.Pattern`.

##### 3.2 Dual-Layer Visual Odometry & Milestone Signature Route Guard (`RouteStuckMonitor`)
- **Existing Baseline:** `_MAP_NODES` A* `plan_field_route` (`gameplay.py:900`), movespeed-scaled open-loop travel legs in `plan_field_travel_legs` (`gameplay.py:3299`), `_advance_leg` (`gameplay.py:3860`), and `detect_screen_location` (`gameplay.py:3025`).
- **Original Design:**
  - **Layer 1 — Real-Time Masked Motion Energy (Zero-Training):** During `travel_to_field` or `return_to_hive` whenever `move_keys` is non-empty, downsample consecutive frames to `160×90` grayscale, mask out the center player avatar rectangle (so idle animations do not count as travel), and compute mean L1 frame difference (or sparse Lucas-Kanade optical flow). If motion energy stays below an adaptive noise floor for `>= 1.8s`, execute a bounded 2-step micro-unjam (`Space` jump + brief orthogonal strafe) before escalating.
  - **Layer 2 — Self-Calibrated Route Checkpoints:** Across the first `3` healthy traversals per `(hive_slot, field)` that confirm arrival via `detect_screen_location` within `1.25×` nominal leg duration, capture compact 24-bin HSV color + 4-quadrant Sobel edge descriptors at `25%`, `50%`, and `75%` of route progress and store exponentially smoothed centroids in `%LOCALAPPDATA%\Projecthoney\route_signatures.json`.
  - **Escalation & Cooldown:** On subsequent trips, if checkpoint cosine dissimilarity remains high *and* motion energy stalls, call `MacroCycleController.queue_reset_to_hive()` early instead of walking blindly until timeout. Cap consecutive auto-resets at `3` before surfacing a non-blocking pause alert.

##### 3.3 Phase-Preserving Focus-Loss Suspend & Max-Pause Watchdog
- **Existing Baseline:** Go Hub already monitors Roblox focus and transitions `StateRunning -> StatePausedFocusLoss` with immediate `inputCtrl.ReleaseAll()` and optional `AutoResumeOnFocus` (`desktop/go/internal/ipc/hub.go:1482, 2023`).
- **Concrete Audit Gap:** `MacroCycleController.notify_state` (`desktop/vision/gameplay.py:3724-3744`) treats **every** non-`"running"` state as a hard stop—unconditionally wiping `self.phase = "idle"`, clearing `self._active_legs = []`, and resetting `self._gather_elapsed_sec = 0.0`. Any Alt-Tab therefore throws away in-progress gather timers and travel legs.
- **Original Design:**
  - Partition `notify_state` transitions into **Hard Reset States** (`idle`, `emergency_stopped`) and **Suspended States** (`paused`, `paused_focus_loss`).
  - On entering a Suspended State: freeze `_gather_elapsed_sec`, record `suspended_at = ts`, store `remaining_leg_sec = max(0.0, leg_duration - (ts - _leg_started_at))`, and keep `self.phase` and `_active_legs` intact. Exclude suspended intervals from `PatternYieldTracker` and session rate denominators.
  - On resuming (`paused_focus_loss -> running`): re-run `detect_screen_location`. If the player is still inside the expected zone (e.g., `in_field` during suspended `gather`), shift `_leg_started_at` forward and resume with the exact remaining time; if displaced (e.g., died or respawned), fall back cleanly to `orient`.
  - Add optional `Safety.MaxFocusPauseSec` (`int`, default `0` = disabled) in `desktop/go/internal/config/config.go`: when exceeded, emit a Remote Dashboard alert and optionally invoke `window.FocusWindow` (only when explicitly enabled by the user).

##### 3.4 Pre-Preemption Hive Conversion Barrier (`Convert-Before-Task` Transaction)
- **Existing Baseline:** `GameplayConfig.TaskPriority` (`desktop/go/internal/config/config.go:210`) schedules `planters`, `beesmas`, `quests`, `dispensers`, `bug_runs`, and `gather`; `< 2s` 10 Hz `detect_backpack_full_fast` triggers `return_to_hive` at full capacity.
- **Original Design:**
  - Add a `deferred_next_phase` / `deferred_task` slot inside `MacroCycleController` and `GameplayEngine`, plus `Automation.PreTaskConvertThresholdPct` (default `20`, range `0–100`).
  - Whenever a scheduled combat/quest-mob task (`bug_runs`, quest mob encounter, or any reset-routed task) requests preemption during `gather` and `last_bag_fill_pct >= PreTaskConvertThresholdPct`, interpose a non-destructive `return_to_hive(mode="walk") -> make_honey` flush pass (or use an enabled `micro_converter` slot if configured) before executing the preempting task.
  - Surface a clear inline amber badge beside `convert_return_mode` in `desktop/go/uiassets/static/index.html` whenever `"reset"` is selected: *"Resetting to hive discards unconverted pollen in your backpack."*

##### 3.5 Persistent Quota, Burst & Predicate Hotbar Engine (`HotbarSlotGovernor`)
- **Existing Baseline:** `HotbarToyConfig` (`desktop/go/internal/config/config.go:91`) defines `{Enabled, Slot, IntervalSec}`, evaluated unconditionally inside `AIGatherController.step` (`desktop/vision/gameplay.py:2784-2793`) whenever `norm_state == "running"`.
- **Original Design:**
  - Extend `HotbarToyConfig` with backward-compatible defaults:
    - `DailyLimit int` (`0` = unlimited, resets at local midnight `YYYY-MM-DD`)
    - `BurstPresses int` (`1..10`, default `1`)
    - `BurstSpacingMs int` (`50..500`, default `90`)
    - `TriggerCondition string` (`running_any` | `in_field_gather` | `at_hive_make_honey` | `balloon_converting_bag_empty` | `bag_above_threshold`)
    - `ItemPreset string` (optional identifier populating recommended cooldown defaults without touching external tables)
  - Gate every hotbar emission on `last_ui_guards["chat_open"] == False` (`inspect_ui_guards` in `gameplay.py:2052`) and `window.IsFocused == True` so slot numbers never type into Roblox chat or background windows.
  - Persist daily counters atomically in `%LOCALAPPDATA%\Projecthoney\hotbar_ledger.json` keyed by local date; auto-roll counters at midnight.
  - Publish `{slot, cooldown_rem_sec, waiting_on, session_uses, daily_uses, daily_limit}` into `StatusSnapshot.Gameplay["hotbar_status"]` for compact UI countdown badges.

##### 3.6 Zero-Third-Party Remote Recovery Console (`remotedash` Enhancements)
- **Existing Baseline:** Projecthoney intentionally avoids storing third-party Discord bot tokens or webhooks, providing a self-contained **Remote Progress Dashboard** (`desktop/go/internal/remotedash/server.go`) backed by local PBKDF2 authentication, HMAC-SHA256 `HttpOnly` session cookies, per-IP rate-limiting, LAN/Tailscale discovery, and optional `cloudflared` Quick Tunnel (`tunnel.go`). Currently `POST /api/remote/control` accepts `pause`, `resume`, and `emergency_stop`.
- **Original Design (Zero Discord Dependency):**
  1. **Non-Blocking Pre-Start Auto-Doctor Gate:** On `Start`, evaluate `diagnostics.Doctor` checks without spawning modal Win32 message boxes; record structured `{blocker_id, severity, summary, fix_action}` and `last_stop_reason` in both `StatusSnapshot` and `remotedash.Summary`.
  2. **Expanded Authenticated Recovery Actions (`POST /api/remote/control`):**
     - `relaunch_from_estop` — clears F3 latch and re-enters `orient` (only when `auth` unlocked / valid remote session)
     - `unstuck_reset_to_hive` — triggers `queue_reset_to_hive()`
     - `relocate_window` — re-runs `window.LocateRobloxWindow`
     - `reorder_tasks` — validates and updates `Gameplay.TaskPriority`
     - `request_preview_frame` — rate-limited on-demand JPEG health snapshot (e.g., max 1 frame per 5s)
  3. **Safe Interactive Prompt Timeouts:** For decision-pausing tools (e.g., `Auto-Jelly` hive combo pause), expose one-tap **Keep & Pause** / **Continue** buttons on the Remote Dashboard with a configurable fallback timeout (default `600s` -> safe *keep and pause*, never auto-rerolling valuable outcomes on timeout).
  4. **Network-Outage Tolerance:** Distinguish temporary internet/DNS loss from fatal runtime errors in reconnect loops so brief outages pause retry exhaustion instead of aborting an unattended session.

---

## Auto-Updater Fix Plan

### 1. Current Auto-Updater Audit & Failure Root Causes

A direct line-by-line review of Projecthoney's current updater (`desktop/go/internal/updater/updater.go`), HTTP handlers (`desktop/go/internal/ui/server.go`), supervisor (`desktop/go/internal/proc/supervisor.go`), and desktop entrypoint (`desktop/go/cmd/projecthoney-desktop/main.go`) identified **five concrete root causes** behind failing or incomplete Windows updates:

| # | Failure Mode | Exact Code Location | Observed Behavior & Root Cause |
| --- | --- | --- | --- |
| **1** | **5s Shared HTTP Timeout & In-Memory 100 MB Zip Buffering** | `updater.go:36, 123, 391-414` | `defaultHTTPTimeout = 5 * time.Second` is used for both small JSON API checks *and* downloading `Projecthoney-Desktop-Windows-x64.zip` (~`100.7 MB`). Any connection slower than ~161 Mbps fails with `Client.Timeout exceeded`. Furthermore, `downloadBytes` calls `io.ReadAll` up to `maxZipDownloadBytes = 128 MiB`, buffering the entire archive in RAM instead of streaming to disk. |
| **2** | **Windows NTFS Executable File-Locking (`ERROR_SHARING_VIOLATION`)** | `updater.go:692-747, 825-844`; `server.go:696` | `RollbackUpdate` runs **in-process** inside the live `Projecthoney-Desktop.exe` HTTP handler and attempts `os.OpenFile(dst, os.O_CREATE\|os.O_TRUNC\|os.O_WRONLY)` over `<appRootDir>`, which Windows NTFS rejects with `Access is denied` / `ERROR_SHARING_VIOLATION` on active executables (`Projecthoney-Desktop.exe`, `projecthoney-vision.exe`, and loaded ONNX/OpenCV DLLs). Meanwhile, `buildApplyBatchScript` sleeps only a hardcoded `timeout /t 2` without checking PID exit, omits `/R` retry limits on `robocopy` (defaulting to 1,000,000 retries on locked files), and ignores `robocopy`'s failure bitmask (`ERRORLEVEL >= 8`). |
| **3** | **Stage-Only Dead End (No Detached Apply & Relaunch)** | `updater.go:604-624`; `server.go:657-690` | `POST /api/updates/stage` extracts files and writes `updates\apply-staged-update.bat`, then stops and asks the user to manually close the app and launch the batch file in Explorer. There is no `POST /api/updates/apply` transaction coordinating `sup.Stop()`, WebView2 teardown, locked-file swap, and automatic relaunch. |
| **4** | **Incomplete Config & User-Data Backups (Destructive Single Slot)** | `updater.go:554-560, 646-688` | `backupExistingFiles` explicitly **skips `config.json`** (`updater.go:677`) and wipes any prior backup via `os.RemoveAll(backupDir)` (`updater.go:647`). It also ignores `%LOCALAPPDATA%\Projecthoney\` (`local_account.json`, `ui_background.bin`, `ui_background_meta.json`, `ui_sprites.json`, `wiki_sync_cache.json`). If a new release migrates or corrupts user configs, macros, DSLs, or custom paths, rollback cannot restore the pre-update state. |
| **5** | **No Pre-Swap `--self-test` & No Post-Launch Auto-Rollback Watchdog** | `main.go:87`; `worker.py:286`; `.github/workflows/release.yml:115-157` | Both binaries already expose `--self-test` JSON verification (used in CI), yet `StageUpdate` never invokes `--self-test` on staged binaries before swapping. Likewise, there is no boot-health handshake or detached crash watchdog to automatically restore the previous version if an update panics or hangs on launch. |

---

### 2. Three-Pillar Technical Fix Plan

```mermaid
sequenceDiagram
    participant App as "Projecthoney-Desktop.exe (Old)"
    participant Stage as "Updater Stager (Disk Stream)"
    participant Runner as "Detached projecthoney-updater.exe"
    participant NewApp as "Projecthoney-Desktop.exe (New)"

    App->>Stage: POST /api/updates/stage
    Stage->>Stage: Stream zip -> disk + SHA-256 verify
    Stage->>Stage: Zip-slip check & extract staged/<ver>/
    Stage->>Stage: Run --self-test on staged Go + Python EXEs
    Stage-->>App: Ready (status=ok, verified=true)

    App->>Stage: POST /api/updates/apply
    Stage->>Stage: Snapshot binaries + config.json + profiles + LOCALAPPDATA
    Stage->>Stage: Write update_transaction.json (phase=swapping)
    App->>Runner: Spawn detached (Cwd=updates/runner, no inherited handles)
    App->>App: ReleaseAll() -> BroadcastShutdown() -> sup.Stop() -> exit 0

    Runner->>Runner: Wait desktopPID & visionPID + probe exclusive NTFS lock
    Runner->>Runner: Same-volume atomic rename: old -> tx_prev/, staged -> appRoot
    Runner->>Runner: Set phase=verifying_boot (attempt=1, deadline=+15s)
    Runner->>NewApp: Launch --post-update-verify

    alt Healthy startup within 15s
        NewApp->>NewApp: Load config + Hub + Vision hello + WebView2 OK
        NewApp->>Runner: Atomic write phase=committed
        Runner->>Runner: Cleanup tx_prev/ & exit 0
    else Crash, non-zero exit, or 15s timeout
        Runner->>NewApp: Terminate unhealthy process tree
        Runner->>Runner: Verify backup_manifest.json SHA-256 & restore bins + configs
        Runner->>Runner: Write last_rollback.json & phase=rolled_back
        Runner->>App: Relaunch restored build with --notify-rollback
    end
```

#### Pillar A — Automatic Config, Macro, Path & User-Data Backups

Replace the single destructive `updates/backup/` directory with a versioned, SHA-256-indexed ring buffer under `<appRootDir>\updates\backups\<UTC_YYYYMMDDTHHMMSSZ>-v<currentVersion>\` (retaining the **3 most recent** verified snapshots):

- **Snapshot Contents:**
  - `app_root/config.json` — complete snapshot of keybinds, screen regions, custom pattern DSLs, hive presets, planter/nectar goals, travel paths, and safety toggles.
  - `app_root/profiles/**` and any custom non-default `app_root/models/**`.
  - `app_root/Projecthoney-Desktop.exe`, `app_root/projecthoney-vision.exe`, and `app_root/README.md`.
  - `local_appdata/` — atomic copies of `%LOCALAPPDATA%\Projecthoney\` files: `local_account.json` (preserving owner-only `0600` ACL/mode), `ui_background.bin`, `ui_background_meta.json`, `ui_sprites.json`, and `wiki_sync_cache.json`.
  - `backup_manifest.json` — schema version, `source_version`, `created_at_utc`, and per-file `{logical_root, rel_path, sha256, size_bytes, mode}`, written via temp file + `fsync` + atomic rename (`writeJSONAtomic`).
- **Forward Update Preservation Rule:** During a forward update swap, live `config.json`, `profiles/`, and `%LOCALAPPDATA%\Projecthoney\` remain untouched on disk so `config.LoadOrCreate` + `Normalize()` can migrate new fields additively. The backup snapshot preserves the exact pre-update copy exclusively so rollback can recover cleanly if a new release corrupts settings or fails to boot.
- **Pre-Backup Verification:** Reject starting a swap if backup creation fails, disk free space is below `2× (staged_size + backup_size)`, or any `backup_manifest.json` hash fails read-back verification.

#### Pillar B — Streaming Download, Pre-Swap `--self-test` & Detached Windows File Swap

1. **Split HTTP Timeouts & Constant-Memory Disk Streaming:**
   - Keep `checkClient.Timeout = 8 * time.Second` strictly for GitHub Releases JSON metadata checks.
   - Use a dedicated `downloadClient` with `http.Transport{ResponseHeaderTimeout: 15 * time.Second}` and an overall download context timeout of `10 * time.Minute` for `Projecthoney-Desktop-Windows-x64.zip`.
   - Stream the response body directly to `updates/downloads/<version>.zip.part` through `io.TeeReader` feeding `sha256.New()` (`<= 64 KiB` heap buffer, constant memory usage), verifying constant-time SHA-256 digest match before atomically renaming `.part` -> `.zip` and running zip-slip + symlink + uncompressed-size validation prior to extraction.
2. **Pre-Swap Binary Self-Test Gate:**
   - After extraction into `updates/staged/<version>/`, invoke both staged executables with hidden window attributes (`HiddenSysProcAttr()`) and a `15s` timeout:
     - `Projecthoney-Desktop.exe --self-test`
     - `projecthoney-vision.exe --self-test`
   - Parse stdout JSON and require `status == "ok"`, `version == <targetVersion>`, `credits == "ARX"`, and `onnx_model_bundled == true` (for the vision binary) before marking the staged update eligible for **Apply & Restart**.
3. **Detached Helper Process (Zero External Dependencies):**
   - Copy the verified updater executable out of the locked install root into `<appRootDir>\updates\runner\projecthoney-updater.exe`.
   - Implement two dedicated hidden CLI modes in the Go binary (keeping zero console flash via `-H=windowsgui`):
     - `--run-update-tx "<tx_json>" --wait-pid <desktopPID> --vision-pid <visionPID>`
     - `--run-rollback-tx "<tx_json>" --wait-pid <desktopPID> --vision-pid <visionPID>`
   - Wire `POST /api/updates/apply` (and migrate `POST /api/updates/rollback` away from in-process `os.OpenFile` overwrites to the detached runner):
     1. Atomically write `updates/update_transaction.json` (`tx_id`, `phase: "swapping"`, `from_version`, `target_version`, `staged_dir`, `backup_id`, `desktop_pid`, `vision_pid`, `created_at_utc`).
     2. Spawn `updates/runner/projecthoney-updater.exe` with `CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS`, `Cwd = updates\runner` (prevents the helper's working directory from holding an NTFS handle on `<appRootDir>`), and zero inherited stdio/pipe handles.
     3. Main process executes orderly teardown: `inputCtrl.ReleaseAll()` -> `hub.BroadcastShutdown()` -> `sup.Stop()` (terminating `projecthoney-vision.exe`) -> WebView2 close -> exit `0`.
     4. Detached runner polls `OpenProcess(SYNCHRONIZE)` on `desktop_pid` and `vision_pid` **and** probes exclusive write access (`CreateFileW` with `GENERIC_READ|GENERIC_WRITE`, `dwShareMode = 0`) on `Projecthoney-Desktop.exe` and `projecthoney-vision.exe` with 150ms backoff up to `15s` (force-terminating any orphaned `projecthoney-vision.exe` residing inside `<appRootDir>` after `8s`).
     5. Execute **same-volume atomic rename swap**: move existing release files into `updates/tx_prev/<tx_id>/`, then move staged files from `updates/staged/<version>/` into `<appRootDir>` (explicitly excluding `config.json`, `profiles/`, and `updates/`). On any rename error mid-flight, immediately reverse-rename `updates/tx_prev/<tx_id>/` back into `<appRootDir>` so `<appRootDir>` is never left half-updated.
   - Keep `apply-staged-update.bat` solely as a hardened manual fallback script (adds `tasklist` wait loop, `/R:3 /W:2`, and `if %ERRORLEVEL% GEQ 8` failure exit), clearly labeled as fallback-only.

#### Pillar C — Post-Update Health Verification & Automatic Crash Rollback Plan

1. **Startup Health Handshake (`--post-update-verify`):**
   - Detached `projecthoney-updater.exe` updates `update_transaction.json` to `phase: "verifying_boot"` (`attempt: 1`, `deadline_utc: now + 15s`) and launches `<appRootDir>\Projecthoney-Desktop.exe --post-update-verify`.
   - Inside `Projecthoney-Desktop.exe`, once **all** critical startup milestones succeed:
     - `config.LoadOrCreate` + `Normalize()` succeeds
     - `ipc.NewHub` and `hotkey.Listener` initialize without panic
     - `proc.Supervisor` receives initial vision worker `hello` (or survives 3s without crash loop)
     - UI server / WebView2 native window renders cleanly
     the app atomically writes `phase: "committed"` (`committed_at_utc`) to `updates/update_transaction.json` and schedules cleanup of `updates/tx_prev/<tx_id>/`.
2. **Watchdog-Driven Automatic Rollback:**
   - The detached runner monitors both the child PID and `update_transaction.json` up to `deadline_utc` (`15s`):
     - **Success (`phase == "committed"`):** Log success to `updates/updater.log` and exit `0`.
     - **Failure (non-zero exit, crash/panic, or timeout):** Terminate the unhealthy process tree under `<appRootDir>`, verify SHA-256 checksums in `updates/backups/<backup_id>/backup_manifest.json`, **atomically restore both executables AND exact pre-update `config.json` / `profiles/` / `%LOCALAPPDATA%\Projecthoney\` files**, write `updates/last_rollback.json` (`tx_id`, `failed_version`, `restored_version`, `reason`, `rolled_back_at_utc`), transition `update_transaction.json` to `phase: "rolled_back"`, and relaunch the known-good binary with `--notify-rollback`.
3. **Cold-Boot Crash-Loop Failsafe (`main.go`):**
   - At the very start of `main()` (before loading heavy subsystems or spawning vision), inspect `updates/update_transaction.json`. If `phase == "verifying_boot"` and `attempt >= 2` (for example, power loss or forced kill after the watchdog exited), immediately spawn `updates/runner/projecthoney-updater.exe --run-rollback-tx` and exit `0` so the user is never trapped in a crash loop.
4. **User-Facing Rollback Banner & Diagnostics:**
   - Surface an unread `updates/last_rollback.json` as a non-blocking amber banner in the Dashboard and Updates section stating which version failed verification, confirming that previous binaries and user configs were restored automatically, and providing a 1-click **`Copy PH-DIAG Code`** button (`PH-DIAG-v1-...` redacted diagnostics including the tail of `updates/updater.log`).

---

### 3. GitHub Issue Template (Roadmap Issue — Failing Auto-Updater)

> Copy the block below into a new GitHub Issue on `ArxLive1/Projecthoney` when scheduling implementation.

```markdown
### Title
[Bug / Roadmap] Harden Windows auto-updater: streaming download, full config/data backups, detached file swap, and crash auto-rollback

### Labels
`bug`, `area:updater`, `platform:windows`, `priority:high`

### Environment
- **App:** Projecthoney Desktop (`v0.8.2-alpha` / `v0.9.0-alpha`)
- **OS:** Windows 10 / 11 x64 (`Projecthoney-Desktop.exe` + `projecthoney-vision.exe`)
- **Components:** `desktop/go/internal/updater/updater.go`, `desktop/go/internal/ui/server.go`, `desktop/go/internal/proc/supervisor.go`, `desktop/go/cmd/projecthoney-desktop/main.go`

### Problem Statement & Root Causes
The current local updater checks releases and stages verified zips, but fails or stops short in real Windows upgrades due to five gaps:
1. **5s HTTP timeout & RAM buffering (`updater.go:36, 391-414`):** `Projecthoney-Desktop-Windows-x64.zip` (~100.7 MB) shares the 5-second metadata timeout and buffers up to 128 MiB in heap RAM via `io.ReadAll`.
2. **Windows NTFS file-locking (`updater.go:692-747, 825-844`):** `RollbackUpdate` overwrites files in-process while `Projecthoney-Desktop.exe` and `projecthoney-vision.exe` are locked; `apply-staged-update.bat` sleeps only 2s with no PID wait, unbounded `robocopy` retries, and no exit-code check (`>= 8`).
3. **No automated detached apply/relaunch (`server.go:657-690`):** Staging stops at a manual `.bat` instruction instead of offering an atomic **Install & Restart** flow.
4. **Incomplete backups (`updater.go:647, 677`):** `backupExistingFiles` wipes the single backup folder, skips `config.json`, and omits `%LOCALAPPDATA%\Projecthoney\` (`local_account.json`, custom backdrop media, sprites, wiki cache).
5. **No pre-swap `--self-test` or post-launch auto-rollback watchdog:** Extracted binaries are never self-tested before replacement, and a crashing update is not automatically rolled back.

### Proposed Architecture
1. **Config & Data Backups (`updates/backups/<timestamp>-v<ver>/`):**
   - Ring-buffer of the 3 latest SHA-256-indexed snapshots covering binaries, `config.json`, `profiles/**`, custom `models/**`, and `%LOCALAPPDATA%\Projecthoney\` (preserving `0600` on `local_account.json`).
   - Forward updates keep live user data untouched; rollback restores both binaries and exact pre-update configs.
2. **Streaming Stage + Detached File Swap (`updates/runner/projecthoney-updater.exe`):**
   - Split API (`8s`) vs. streaming disk download (`10m`, `<= 64 KiB` buffer, `io.TeeReader` SHA-256).
   - Gate swap on staged `Projecthoney-Desktop.exe --self-test` and `projecthoney-vision.exe --self-test`.
   - Add `POST /api/updates/apply` + migrate `POST /api/updates/rollback` to spawn a detached hidden runner (`CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS`, `Cwd = updates\runner`) that waits for PID exit + exclusive NTFS write lock, then performs same-volume atomic renames with immediate reverse-rename on partial failure.
3. **Health-Verified Rollback Plan (`--post-update-verify`):**
   - Relaunch updated binary under a 15s watchdog deadline; new app writes `phase: "committed"` once config, IPC hub, hotkeys, vision worker handshake, and WebView2 init succeed.
   - On crash/non-zero exit/timeout (or cold-boot `attempt >= 2`), auto-restore verified backup binaries + configs, emit `updates/last_rollback.json`, relaunch the restored version, and display a non-blocking amber banner with `PH-DIAG-v1-...` export.

### Acceptance Criteria
- [ ] Release checks keep `<= 8s` timeout; archive downloads stream to disk under `<= 64 KiB` buffer with constant-time SHA-256 verification and zip-slip rejection.
- [ ] `StageUpdate` runs `--self-test` on both extracted binaries and rejects failing/mismatched builds before allowing apply.
- [ ] Versioned ring-buffer backup (`max 3`) snapshots binaries, `config.json`, `profiles/`, custom `models/`, and `%LOCALAPPDATA%\Projecthoney\` with verified `backup_manifest.json` SHA-256 hashes.
- [ ] `POST /api/updates/apply` and `POST /api/updates/rollback` execute through detached `updates/runner/projecthoney-updater.exe` with PID wait + exclusive lock probe + same-volume atomic rename swap (zero `ERROR_SHARING_VIOLATION`).
- [ ] Forced mid-swap failure leaves `<appRootDir>` intact via reverse-rename.
- [ ] Forced post-swap crash or hang (`> 15s`) triggers automatic rollback of both binaries and pre-update configs, writes `updates/last_rollback.json`, relaunches the prior version, and shows the rollback banner.
- [ ] Cold-boot startup detects `phase == "verifying_boot"` with `attempt >= 2` and avoids crash loops.
- [ ] `apply-staged-update.bat` fallback adds PID wait, `/R:3 /W:2`, and `ERRORLEVEL >= 8` handling.

### Automated Test & Windows CI Plan
- **Unit/Integration (Linux + Windows):**
  - Mock slow/throttled HTTP server verifying streaming SHA-256 stage succeeds past 5s without buffering full zip in RAM.
  - Mock corrupted `--self-test` output verifying stage rejection.
  - Simulate mid-swap rename error verifying reverse-rename restores original tree.
  - Simulate child exit code `1` and `15s` timeout during `verifying_boot` verifying `backup_manifest.json` restore of binaries + `config.json` + `local_account.json` (`0600`).
  - Simulate cold-boot `attempt >= 2` transaction file.
- **Windows CI (`.github/workflows/desktop.yml`):**
  - End-to-end NTFS locked-file swap test with running dummy `Projecthoney-Desktop.exe` + `projecthoney-vision.exe` processes verifying zero `ERROR_SHARING_VIOLATION` and clean relaunch.
  - Run `go test -race -count=1 ./internal/updater/... ./internal/ui/...` and `.venv/bin/pytest tests/test_security.py`.
```
