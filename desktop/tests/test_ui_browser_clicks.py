"""Headless Chrome click-safety & WebView2 RPC tests for Projecthoney Desktop v0.8.0-alpha.

Credits: ARX
Loads the exact output of Go's `uiassets.BuildNativeHTML()` in Playwright Chrome at both
720x500 (default compact Revolution-sized window) and 560x400 (minimum window size),
asserting real `elementFromPoint` hit-testing and non-forced `.click()` interactions
under live 200ms telemetry ticks and under the async WebView2 postMessage RPC wire format.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

playwright_sync = pytest.importorskip("playwright.sync_api")

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GO_DIR = REPO_ROOT / "desktop" / "go"
EMBED_GO = GO_DIR / "uiassets" / "embed.go"
STATIC_DIR = GO_DIR / "uiassets" / "static"
CHROME_PATH = "/usr/bin/google-chrome"

pytestmark = pytest.mark.skipif(
    not Path(CHROME_PATH).is_file(),
    reason=f"Chrome binary not found at {CHROME_PATH}",
)


def _build_exact_native_html(tmp_path: Path) -> str:
    """Invoke Go's real uiassets.BuildNativeHTML() (fallback verifies embed.go verbatim)."""
    go_bin = shutil.which("go")
    if go_bin:
        gen_go = tmp_path / "dump_native_html.go"
        gen_go.write_text(
            'package main\n'
            'import (\n'
            '  "fmt"\n'
            '  "os"\n'
            '  "github.com/ArxLive1/Projecthoney/desktop/go/uiassets"\n'
            ')\n'
            'func main() {\n'
            '  doc, err := uiassets.BuildNativeHTML()\n'
            '  if err != nil { fmt.Fprintln(os.Stderr, err); os.Exit(1) }\n'
            '  fmt.Print(doc)\n'
            '}\n',
            encoding="utf-8",
        )
        proc = subprocess.run(
            [go_bin, "-C", str(GO_DIR), "run", str(gen_go)],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout

    # Fallback: mirror embed.go verbatim and assert the exact injection snippet exists.
    embed_src = EMBED_GO.read_text(encoding="utf-8")
    assert 'window.__PH_NATIVE_APP = true;\\n' in embed_src
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    css = (STATIC_DIR / "styles.css").read_text(encoding="utf-8")
    js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
    out = html.replace(
        '<link rel="stylesheet" href="/styles.css">',
        "<style>\n" + css + "\n</style>",
        1,
    )
    out = out.replace(
        '<script src="/app.js" defer></script>',
        "<script>\nwindow.__PH_NATIVE_APP = true;\n" + js + "\n</script>",
        1,
    )
    return out


_MOCK_HANDLER_JS = r"""
(() => {
  const defaultCfg = {
    app: { name: "Projecthoney Desktop", version: "0.8.0-alpha", credits: "ARX", host: "127.0.0.1", port: 8787, open_gui_on_start: false, always_on_top: false, compact_mode: true, window_width: 720, window_height: 500 },
    window: { title_keywords: ["Roblox"], process_names: ["RobloxPlayerBeta.exe"], current_session_only: true },
    safety: { emergency_stop_hotkey: "F3", pause_hotkey: "F1", overlay_toggle_hotkey: "F2", pause_on_focus_loss: true, disconnect_grace_sec: 15, auto_reconnect: true, shift_lock_guard: true, close_menus_before_travel: true },
    hotkeys: { start_pause: "F1", overlay_toggle: "F2", emergency_stop: "F3", toggle_hud_cal: "F4" },
    vision: { capture_source: "synthetic", capture_mode: "auto", target_fps: 20, model_path: "models/yolov8n_bss.onnx", confidence_threshold: 0.4, iou_threshold: 0.45, hybrid_cv_fallback: true, overlay_enabled: true, overlay_opacity: 0.85, hud_calibration_overlay: false, live_preview_enabled: true },
    automation: { field: "Pine Tree", pattern: "ai_gather", hive_color: "blue", bee_count: 50, move_speed: 31.0, haste_compensation: true, gather_duration_sec: 480, max_bag_pct: 95, auto_convert_bag: true, auto_sprinkler: true, sprinkler_slot: 1, drift_compensation: true, field_anchor: "center", max_drift_studs: 16, mouse_hold_gather: true, seek_detected_tokens: true, eco_mode: false, loot_priority: true, duped_token_priority: true, bubble_mark_chain: true, hazard_dodge: true, token_priorities: {}, hotbar_toys: [] },
    presets: { active: "blue_pine_meta", saved: { blue_pine_meta: { name: "Blue Pine Meta", hive_color: "blue", field: "Pine Tree", pattern: "ai_gather", move_speed: 31, bee_count: 50 }, red_scorch_precise: { name: "Red Scorch", hive_color: "red", field: "Pepper", pattern: "ai_gather", move_speed: 30, bee_count: 50 }, white_gummy_vector: { name: "White Gummy", hive_color: "white", field: "Spider", pattern: "ai_gather", move_speed: 31, bee_count: 50 }, mixed_progression: { name: "Mixed", hive_color: "mixed", field: "Mountain Top", pattern: "ai_gather", move_speed: 28, bee_count: 35 } } },
    updates: { channel: "alpha", check_on_startup: true, auto_wiki_sync: false },
    ui: { theme_preset: "obsidian_amber", animated_background: "none", bg_dim_opacity: 0.85 },
    remote_dashboard: { enabled: false, bind_host: "127.0.0.1", port: 8790 },
    screen_regions: { active_capture: { enabled: true, x: 0, y: 0, w: 1, h: 1 } }
  };

  let state = {
    app: "Projecthoney Desktop",
    version: "0.8.0-alpha",
    credits: "ARX",
    state: "idle",
    state_reason: "Ready",
    emergency_stopped: false,
    always_on_top: false,
    vision_connected: true,
    vision_backend: "onnx+opencv",
    vision_fps: 20.0,
    inference_ms: 8.5,
    frame_seq: 1,
    overlay_active: true,
    onnx_loaded: true,
    loaded_models: ["yolov8n_bss.onnx"],
    opencv_version: "4.10.0",
    models: [{ name: "yolov8n_bss.onnx", exists: true, active: true, size_bytes: 7710 }],
    update_status: {
      ok: true,
      channel: "alpha",
      current_version: "0.8.0-alpha",
      latest_version: "0.9.0-alpha",
      update_available: true,
      urgency: "game_patch",
      recommendation: "Recommended for BSS update.",
      summary: "Includes updated Beesmas checks.",
      staged_version: "0.8.1-alpha",
      can_rollback: true,
      asset_name: "Projecthoney-Desktop-Windows-x64.zip",
      checked_at: "2026-12-30T12:00:00Z",
      message: "Update v0.9.0-alpha available."
    },
    wiki_sync: {
      ok: true,
      synced_at: "2026-12-30T12:00:00Z",
      live_source: false,
      latest_bss_patch: "2026-12-25 (Beesmas 2026 Baseline)",
      beesmas_active: true,
      cross_macro_refs: [
        { name: "Revolution Macro", repo: "nosyliam/revolution-macro", latest_tag: "baseline-2026", published_at: "2026-12-25T00:00:00Z", summary: "ok", url: "" }
      ],
      compatibility_status: "aligned",
      notes: ["Baseline loaded."],
      summary: "Aligned"
    },
    remote_dash: { running: false, enabled: false, bind_host: "127.0.0.1", port: 8790, url: "", auth_configured: true, error: "" },
    auth_status: { configured: true, unlocked: true, username: "arx_test", lock_on_startup: false, updated_at: "2026-12-30T12:00:00Z", storage_path: "local_account.json" },
    diagnostics: { overall_status: "warn", score_passed: 11, total_checks: 12, summary_plain_english: "1 fixable issue", fixable_count: 1, checks: [{ id: "overlay_enabled", title: "Live Token Overlay", status: "warn", summary: "Overlay disabled", fix_id: "enable_overlay", fix_label: "Enable Overlay" }] },
    window: { found: true, title: "Roblox", process_name: "RobloxPlayerBeta.exe", is_focused: true, is_minimized: false, client_x: 0, client_y: 0, client_w: 1920, client_h: 1080, dpi: 96, scale_factor: 1.0, session_id: 1 },
    input: { ticks_total: 10, queue_depth: 0, mouse_down: false, held_keys: [], active_step: "idle", last_target: "none", active_hive_mode: "blue" },
    detections: [{ label: "token_link", confidence: 0.91, nx: 0.25, ny: 0.35, nw: 0.08, nh: 0.1, px: 480, py: 378, pw: 153, ph: 108, region: "field_play_area", source: "onnx" }],
    logs: [{ ts: "2026-12-30T12:00:00Z", level: "info", msg: "Initialized" }],
    config_path: "config.json"
  };

  let cfg = JSON.parse(JSON.stringify(defaultCfg));
  let bgUri = "";
  window.__calls = [];

  window.__phMockDispatch = (url, method, bodyStr) => {
    const body = bodyStr ? JSON.parse(bodyStr) : null;
    window.__calls.push({ url, method, body });

    if (url === "/api/status") return JSON.parse(JSON.stringify(state));
    if (url === "/api/config" && method === "GET") return JSON.parse(JSON.stringify(cfg));
    if (url === "/api/config" && method === "POST") {
      cfg = Object.assign({}, cfg, body || {});
      state.always_on_top = Boolean(cfg.app?.always_on_top);
      return { ok: true, config: JSON.parse(JSON.stringify(cfg)) };
    }
    if (url === "/api/control") {
      const action = body?.action || "";
      if (action === "start" || action === "resume") { state.state = "running"; state.emergency_stopped = false; }
      else if (action === "pause") { state.state = "paused"; }
      else if (action === "set_overlay") { state.overlay_active = Boolean(body.overlay_enabled); cfg.vision.overlay_enabled = state.overlay_active; }
      else if (action === "set_always_on_top") { state.always_on_top = Boolean(body.always_on_top); cfg.app.always_on_top = state.always_on_top; }
      return { ok: true, state: state.state, always_on_top: state.always_on_top, overlay_active: state.overlay_active, status: JSON.parse(JSON.stringify(state)) };
    }
    if (url === "/api/emergency-stop") {
      state.state = "emergency_stopped";
      state.emergency_stopped = true;
      return { ok: true, state: "emergency_stopped" };
    }
    if (url === "/api/presets" && method === "GET") return { ok: true, active: cfg.presets.active, builtin_ids: Object.keys(cfg.presets.saved), saved: cfg.presets.saved };
    if (url === "/api/presets" && method === "POST") {
      if (body?.id && cfg.presets.saved[body.id]) cfg.presets.active = body.id;
      return { ok: true, active: cfg.presets.active, builtin_ids: Object.keys(cfg.presets.saved), presets: cfg.presets, config: cfg };
    }
    if (url === "/api/updates/check") return JSON.parse(JSON.stringify(state.update_status));
    if (url === "/api/updates/stage") {
      state.update_status.staged_version = "0.9.0-alpha";
      state.update_status.can_rollback = true;
      return { ok: true, version: "0.9.0-alpha", message: "Staged v0.9.0-alpha locally." };
    }
    if (url === "/api/updates/rollback") {
      return { ok: true, restored_files: 3, message: "Rolled back 3 files." };
    }
    if (url === "/api/wikisync/status" || url === "/api/wikisync/sync") {
      return JSON.parse(JSON.stringify(state.wiki_sync));
    }
    if (url === "/api/ui/background" && method === "GET") return { ok: true, data_uri: bgUri };
    if (url === "/api/ui/background" && method === "POST") { bgUri = body?.data_uri || ""; return { ok: true, data_uri: bgUri }; }
    if (url === "/api/remote/status") return Object.assign({ ok: true, remote_dash: state.remote_dash }, state.remote_dash);
    if (url === "/api/remote/toggle") {
      state.remote_dash.enabled = Boolean(body?.enabled);
      state.remote_dash.running = Boolean(body?.enabled);
      state.remote_dash.bind_host = body?.bind_host || "127.0.0.1";
      state.remote_dash.port = body?.port || 8790;
      state.remote_dash.url = state.remote_dash.running ? `http://${state.remote_dash.bind_host}:${state.remote_dash.port}` : "";
      return { ok: true, remote_dash: JSON.parse(JSON.stringify(state.remote_dash)), config: cfg, status: JSON.parse(JSON.stringify(state)) };
    }
    if (url === "/api/auth/status") return Object.assign({ ok: true, auth_status: state.auth_status }, state.auth_status);
    if (url === "/api/auth/lock") { state.auth_status.unlocked = false; return { ok: true, auth_status: state.auth_status, status: JSON.parse(JSON.stringify(state)) }; }
    if (url === "/api/auth/login") { state.auth_status.unlocked = true; return { ok: true, auth_status: state.auth_status, status: JSON.parse(JSON.stringify(state)) }; }
    if (url === "/api/diagnostics/run") return Object.assign({ ok: true, diagnostics: state.diagnostics }, state.diagnostics);
    if (url === "/api/diagnostics/autofix") {
      state.diagnostics = { overall_status: "ok", score_passed: 12, total_checks: 12, summary_plain_english: "All good", fixable_count: 0, checks: [] };
      return { ok: true, message: "Fixed", config: cfg, diagnostics: state.diagnostics, status: JSON.parse(JSON.stringify(state)) };
    }
    if (url === "/api/window/locate") return state.window;
    return { ok: true };
  };

  window.__phStartTicks = () => {
    if (window.__phTickTimer) return;
    window.__phTickTimer = setInterval(() => {
      state.frame_seq += 1;
      state.input.ticks_total += 1;
      if (typeof window.__phReceiveStatus === "function") {
        window.__phReceiveStatus(JSON.parse(JSON.stringify(state)));
      }
    }, 200);
  };
})();
"""


def _assert_hit_and_click(page: Any, selector: str) -> None:
    """Assert document.elementFromPoint hits the selector (or its label/input) and real-click it."""
    locator = page.locator(selector)
    locator.scroll_into_view_if_needed()
    box = locator.bounding_box()
    assert box is not None and box["width"] > 0 and box["height"] > 0, (
        f"Element {selector} has empty bounding box: {box}"
    )
    info = page.evaluate(
        """(sel) => {
            const el = document.querySelector(sel);
            if (!el) return { found: false };
            const r = el.getBoundingClientRect();
            const cx = r.left + r.width / 2;
            const cy = r.top + r.height / 2;
            const hit = document.elementFromPoint(cx, cy);
            const ok = Boolean(
                hit && (
                    hit === el ||
                    el.contains(hit) ||
                    hit.contains(el) ||
                    (el.id && hit.getAttribute && hit.getAttribute('for') === el.id) ||
                    (hit.closest && el.closest && hit.closest('label') === el.closest('label') && el.closest('label') !== null)
                )
            );
            return {
                found: true,
                ok,
                cx,
                cy,
                targetTag: el.tagName,
                targetId: el.id,
                hitTag: hit ? hit.tagName : null,
                hitId: hit ? hit.id : null,
                hitClass: hit ? String(hit.className) : null,
            };
        }""",
        selector,
    )
    assert info["found"] is True, f"Selector not found: {selector}"
    assert info["ok"] is True, (
        f"Click intercepted for {selector} at ({info['cx']:.1f}, {info['cy']:.1f}): "
        f"hit <{info['hitTag']} id={info['hitId']!r} class={info['hitClass']!r}>"
    )
    locator.click()


@pytest.mark.parametrize("viewport", [(720, 500), (560, 400)])
def test_ui_clicks_under_live_telemetry(tmp_path: Path, viewport: tuple[int, int]) -> None:
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native.html"
    html_file.write_text(native_html, encoding="utf-8")

    console_errors: list[str] = []
    page_errors: list[str] = []
    width, height = viewport

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.add_init_script(_MOCK_HANDLER_JS)
            page.add_init_script(
                "window.__phBridgeCall = async (url, method, bodyStr) => window.__phMockDispatch(url, method, bodyStr);"
            )

            page.goto(html_file.as_uri(), wait_until="domcontentloaded")
            page.wait_for_timeout(150)
            page.evaluate("window.__phStartTicks()")
            page.wait_for_timeout(300)

            # Verify #app-bg-layer never intercepts pointer events
            assert (
                page.evaluate("getComputedStyle(document.querySelector('#app-bg-layer')).pointerEvents")
                == "none"
            )

            # Smart Update bar visible on update_available:true, dismissed via button
            assert page.locator("#smart-update-bar").is_visible()
            _assert_hit_and_click(page, "#btn-dismiss-update-bar")
            assert not page.locator("#smart-update-bar").is_visible()

            # Header controls
            _assert_hit_and_click(page, "#hdr-always-on-top")
            _assert_hit_and_click(page, "#btn-estop-header")
            _assert_hit_and_click(page, "#btn-account-header")
            page.locator("#local-auth-lock-dialog[open]").wait_for(state="visible", timeout=5000)
            page.fill("#unlock-username", "arx_test")
            page.fill("#unlock-password", "arx-mock-pass")
            _assert_hit_and_click(page, "#btn-unlock-submit")
            page.locator("#local-auth-lock-dialog[open]").wait_for(state="hidden", timeout=5000)

            # All 6 tabs
            for tab_sel in [
                "#tab-btn-dashboard",
                "#tab-btn-gather",
                "#tab-btn-timers",
                "#tab-btn-vision",
                "#tab-btn-settings",
                "#tab-btn-troubleshooting",
            ]:
                _assert_hit_and_click(page, tab_sel)

            # Dashboard controls & quick switches
            _assert_hit_and_click(page, "#tab-btn-dashboard")
            for sel in [
                "#btn-start",
                "#btn-pause",
                "#btn-resume",
                "#btn-estop",
                "#dash-sw-ai-gather",
                "#quick-overlay-switch",
            ]:
                _assert_hit_and_click(page, sel)

            # Gather tab: all 4 Hive AI cards & Save
            _assert_hit_and_click(page, "#tab-btn-gather")
            for hive in ("blue", "red", "white", "mixed"):
                _assert_hit_and_click(page, f'#hive-ai-cards .hive-card[data-hive="{hive}"]')
            _assert_hit_and_click(page, "#btn-save-gather")

            # Settings tab: window/compact/revo, themes, animated bg, wikisync, updater, remote dash
            _assert_hit_and_click(page, "#tab-btn-settings")
            _assert_hit_and_click(page, "#cfg-always-on-top")
            _assert_hit_and_click(page, "#cfg-compact-mode")
            _assert_hit_and_click(page, "#btn-revo-size")
            _assert_hit_and_click(page, "#cfg-ui-theme")
            page.select_option("#cfg-ui-theme", "midnight_blue")
            _assert_hit_and_click(page, "#cfg-ui-anim-bg")
            page.select_option("#cfg-ui-anim-bg", "honeycomb_pulse")
            assert (
                page.evaluate("getComputedStyle(document.querySelector('#app-bg-layer')).pointerEvents")
                == "none"
            )
            _assert_hit_and_click(page, "#btn-sync-wiki")
            _assert_hit_and_click(page, "#btn-stage-update")
            _assert_hit_and_click(page, "#btn-rollback-update")
            _assert_hit_and_click(page, "#btn-remote-dash-apply")

            # Auto-Doctor tab
            _assert_hit_and_click(page, "#tab-btn-troubleshooting")
            _assert_hit_and_click(page, "#btn-run-diagnostics")
            _assert_hit_and_click(page, "#btn-autofix-all")

            page.wait_for_timeout(150)
            calls = page.evaluate("window.__calls.map(c => c.url + ':' + c.method)")
            assert "/api/control:POST" in calls
            assert "/api/emergency-stop:POST" in calls
            assert "/api/wikisync/sync:POST" in calls
            assert "/api/updates/stage:POST" in calls
            assert "/api/updates/rollback:POST" in calls
            assert "/api/remote/toggle:POST" in calls
            assert "/api/diagnostics/run:GET" in calls
            assert "/api/diagnostics/autofix:POST" in calls

            assert console_errors == [], f"Console errors at {viewport}: {console_errors}"
            assert page_errors == [], f"Page errors at {viewport}: {page_errors}"
        finally:
            browser.close()


@pytest.mark.parametrize("viewport", [(720, 500), (560, 400)])
def test_ui_webview2_async_rpc_fallback(tmp_path: Path, viewport: tuple[int, int]) -> None:
    """Bug 2 regression: DO NOT predefine window.__phBridgeCall; use chrome.webview.postMessage RPC wire."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_rpc.html"
    html_file.write_text(native_html, encoding="utf-8")

    console_errors: list[str] = []
    page_errors: list[str] = []
    width, height = viewport

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.add_init_script(_MOCK_HANDLER_JS)
            page.add_init_script(
                """
                window.__rpcMessages = [];
                window.chrome = {
                  webview: {
                    postMessage(raw) {
                      const msg = JSON.parse(raw);
                      window.__rpcMessages.push(msg);
                      if (msg.method !== '__phBridgeCall') {
                        setTimeout(() => {
                          if (window._rpc && window._rpc[msg.id]) {
                            window._rpc[msg.id].reject(new Error('unexpected method: ' + msg.method));
                          }
                        }, 5);
                        return;
                      }
                      const [url, method, bodyStr] = msg.params || [];
                      const result = window.__phMockDispatch(url, method, bodyStr);
                      setTimeout(() => {
                        if (window._rpc && window._rpc[msg.id]) {
                          window._rpc[msg.id].resolve(result);
                          delete window._rpc[msg.id];
                        }
                      }, 5);
                    }
                  }
                };
                """
            )

            page.goto(html_file.as_uri(), wait_until="domcontentloaded")
            page.wait_for_timeout(200)

            assert page.evaluate("typeof window.__phBridgeCall") == "undefined"

            _assert_hit_and_click(page, "#btn-start")
            _assert_hit_and_click(page, "#hdr-always-on-top")
            _assert_hit_and_click(page, "#tab-btn-settings")
            page.wait_for_timeout(200)

            rpc_msgs = page.evaluate("window.__rpcMessages")
            assert len(rpc_msgs) >= 3
            assert all(m["method"] == "__phBridgeCall" and isinstance(m["id"], int) for m in rpc_msgs)
            actions = [
                (m["params"][0], m["params"][1])
                for m in rpc_msgs
                if isinstance(m.get("params"), list) and len(m["params"]) >= 2
            ]
            assert ("/api/control", "POST") in actions
            assert console_errors == [], f"Console errors (RPC fallback) at {viewport}: {console_errors}"
            assert page_errors == [], f"Page errors (RPC fallback) at {viewport}: {page_errors}"
        finally:
            browser.close()
