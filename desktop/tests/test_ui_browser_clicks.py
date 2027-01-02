"""Headless Chrome click-safety, Appearance Studio, Stage A & WebView2 RPC tests for Projecthoney Desktop v0.8.2-alpha.

Credits: ARX
Loads the exact output of Go's `uiassets.BuildNativeHTML()` in Playwright Chrome at both
720x500 (default compact Revolution-sized window) and 560x400 (minimum window size),
asserting real `elementFromPoint` hit-testing and non-forced `.click()` interactions
under live 200ms telemetry ticks, all 16 animated backgrounds, motion/reduced-motion/eco-pause
behavior, real animated GIF + custom sticker uploads, SVG rejection, the async WebView2
postMessage RPC wire format, and Stage A v0.8.2-alpha controls (F1-F3 recovery, PH-DIAG
bundle/decode, auto-save, keybind conflicts, remote guide, Revolution cycle, treats, font vibes).
"""

from __future__ import annotations

import base64
import shutil
import struct
import subprocess
import zlib
from pathlib import Path
from typing import Any

import pytest

playwright_sync = pytest.importorskip("playwright.sync_api")

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GO_DIR = REPO_ROOT / "desktop" / "go"
EMBED_GO = GO_DIR / "uiassets" / "embed.go"
STATIC_DIR = GO_DIR / "uiassets" / "static"
CHROME_PATH = "/usr/bin/google-chrome"

ALL_16_ANIM_PRESETS = (
    "liquid_gold_silk",
    "glass_bokeh",
    "honeycomb_pulse",
    "golden_particles",
    "pollen_bees",
    "hive_mind_neural",
    "saturn_orrery",
    "earth_horizon",
    "nebula_star_shower",
    "sky_lanterns",
    "sakura_twilight",
    "rain_on_glass",
    "coder_stream",
    "circuit_nodes",
    "roblox_obby_studs",
    "custom_sprites",
)

EXPECTED_CAT_FIRST = {
    "studio": "liquid_gold_silk",
    "bee": "honeycomb_pulse",
    "galaxy": "saturn_orrery",
    "cozy": "sky_lanterns",
    "coding": "coder_stream",
    "roblox": "roblox_obby_studs",
}

pytestmark = pytest.mark.skipif(
    not Path(CHROME_PATH).is_file(),
    reason=f"Chrome binary not found at {CHROME_PATH}",
)


def _make_minimal_2frame_gif() -> bytes:
    """Build a valid minimal 2-frame animated GIF89a (1x1, amber & sky frames, infinite loop)."""
    header = b"GIF89a"
    # Logical Screen Descriptor: 1x1, GCT flag=1, color res=0, sort=0, size=0 (2 colors)
    lsd = struct.pack("<HHBBB", 1, 1, 0x80, 0, 0)
    # Global Color Table: index 0 = #f59e0b (amber), index 1 = #38bdf8 (sky)
    gct = bytes([0xF5, 0x9E, 0x0B, 0x38, 0xBD, 0xF8])
    # NETSCAPE2.0 application extension for infinite looping
    netscape = (
        b"\x21\xff\x0bNETSCAPE2.0"
        b"\x03\x01\x00\x00\x00"
    )
    # Graphic Control Extension (delay 10 = 100ms) + 1x1 Image Descriptor + LZW min code size 2
    # 3-bit codes LSB-first: Clear(4), idx, EOI(5)
    frame1 = (
        b"\x21\xf9\x04\x04\x0a\x00\x00\x00"
        b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00"
        b"\x02\x02\x44\x01\x00"
    )
    frame2 = (
        b"\x21\xf9\x04\x04\x0a\x00\x00\x00"
        b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00"
        b"\x02\x02\x4c\x01\x00"
    )
    return header + lsd + gct + netscape + frame1 + frame2 + b"\x3b"


def _make_minimal_png(width: int = 8, height: int = 8, rgba: tuple[int, int, int, int] = (245, 158, 11, 255)) -> bytes:
    """Build a valid solid-color RGBA PNG without external dependencies."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    row = b"\x00" + bytes(rgba) * width
    raw = row * height
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, level=9))
        + chunk(b"IEND", b"")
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
    app: { name: "Projecthoney Desktop", version: "0.10.0-alpha", credits: "ARX", host: "127.0.0.1", port: 8787, open_gui_on_start: false, always_on_top: false, compact_mode: true, minimize_on_start: true, window_width: 720, window_height: 500 },
    window: { title_keywords: ["Roblox"], process_names: ["RobloxPlayerBeta.exe"], current_session_only: true },
    safety: { emergency_stop_hotkey: "F3", pause_hotkey: "F1", overlay_toggle_hotkey: "F2", pause_on_focus_loss: true, auto_resume_on_focus: true, disconnect_grace_sec: 15, auto_reconnect: true, shift_lock_guard: true, close_menus_before_travel: true },
    hotkeys: { start_pause: "F1", overlay_toggle: "F2", emergency_stop: "F3", toggle_hud_cal: "F4" },
    vision: { capture_source: "synthetic", capture_mode: "auto", target_fps: 20, model_path: "models/yolov8n_bss.onnx", confidence_threshold: 0.4, iou_threshold: 0.45, hybrid_cv_fallback: true, overlay_enabled: true, overlay_opacity: 0.85, hud_calibration_overlay: true, live_preview_enabled: true },
    automation: { field: "Pine Tree", pattern: "ai_gather", hive_color: "blue", hive_slot: 1, convert_return_mode: "cannon", gather_secs: 5, bee_count: 50, move_speed: 31.0, haste_compensation: true, gather_duration_sec: 480, max_bag_pct: 95, auto_convert_bag: true, auto_sprinkler: true, sprinkler_type: "auto", sprinkler_slot: 1, left_click_mode: "hold_reengage", drift_compensation: true, field_anchor: "center", max_drift_studs: 16, mouse_hold_gather: true, seek_detected_tokens: true, eco_mode: false, loot_priority: true, duped_token_priority: true, bubble_mark_chain: true, hazard_dodge: true, token_priorities: {}, hotbar_toys: [] },
    gameplay: {
      tools: {
        auto_buy_treats_enabled: false,
        auto_buy_treats_amount: 1000,
        auto_buy_treats_walk: true,
        auto_buy_treats_feed_after: false
      }
    },
    presets: { active: "blue_pine_meta", saved: { blue_pine_meta: { name: "Blue Pine Meta", hive_color: "blue", field: "Pine Tree", pattern: "ai_gather", move_speed: 31, bee_count: 50 }, red_scorch_precise: { name: "Red Scorch", hive_color: "red", field: "Pepper", pattern: "ai_gather", move_speed: 30, bee_count: 50 }, white_gummy_vector: { name: "White Gummy", hive_color: "white", field: "Spider", pattern: "ai_gather", move_speed: 31, bee_count: 50 }, mixed_progression: { name: "Mixed", hive_color: "mixed", field: "Mountain Top", pattern: "ai_gather", move_speed: 28, bee_count: 35 } } },
    updates: { channel: "alpha", check_on_startup: true, auto_wiki_sync: false },
    ui: {
      theme_preset: "obsidian_amber",
      animated_background: "none",
      bg_dim_opacity: 0.85,
      custom_accent: "#f59e0b",
      auto_theme_accent: true,
      font_vibe: "clean_sans",
      anim_speed: 1.0,
      anim_intensity: 1.0,
      card_opacity: 0.88,
      translucent_cards: true,
      glow_effects: true,
      eco_pause_on_focus: true
    },
    remote_dashboard: { enabled: false, bind_host: "127.0.0.1", port: 8790 },
    screen_regions: { active_capture: { enabled: true, x: 0, y: 0, w: 1, h: 1 } }
  };

  let state = {
    app: "Projecthoney Desktop",
    version: "0.10.0-alpha",
    credits: "ARX",
    state: "idle",
    state_reason: "Ready",
    emergency_stopped: false,
    hotkey_conflicts: [],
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
      current_version: "0.10.0-alpha",
      latest_version: "0.10.0-alpha",
      update_available: true,
      urgency: "game_patch",
      recommendation: "Recommended for BSS update.",
      summary: "Includes updated Beesmas checks.",
      staged_version: "0.10.0-alpha",
      can_rollback: true,
      asset_name: "Projecthoney-Desktop-Windows-x64.zip",
      checked_at: "2026-12-30T12:00:00Z",
      message: "Update v0.10.0-alpha available."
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
    input: { ticks_total: 10, queue_depth: 0, mouse_down: false, held_keys: [], active_step: "idle", last_target: "none", active_hive_mode: "blue", macro_phase: "idle", player_zone: "unknown", sprinkler_detected: false },
    detections: [{ label: "token_link", confidence: 0.91, nx: 0.25, ny: 0.35, nw: 0.08, nh: 0.1, px: 480, py: 378, pw: 153, ph: 108, region: "field_play_area", source: "onnx" }],
    logs: [{ ts: "2026-12-30T12:00:00Z", level: "info", msg: "Initialized" }],
    config_path: "config.json"
  };
  if (window.__phInitLocked) {
    state.auth_status.unlocked = false;
    state.auth_status.lock_on_startup = true;
  }

  let cfg = JSON.parse(JSON.stringify(defaultCfg));
  let bgUri = "";
  let sprites = [];
  window.__calls = [];

  const parseDataUriMeta = (uri) => {
    if (typeof uri !== "string" || !uri.startsWith("data:")) {
      return { has_media: false, mime: "", size: 0 };
    }
    const idx = uri.indexOf(";base64,");
    if (idx <= 5) return { has_media: false, mime: "", size: 0 };
    const mime = uri.slice(5, idx).trim().toLowerCase();
    const b64 = uri.slice(idx + 8);
    const pad = b64.endsWith("==") ? 2 : (b64.endsWith("=") ? 1 : 0);
    const size = Math.max(0, Math.floor((b64.length * 3) / 4) - pad);
    return { has_media: size > 0, mime, size };
  };

  window.__phSetMockStatus = (partial) => {
    if (partial && typeof partial === "object") {
      if (partial.window && typeof partial.window === "object") {
        state.window = Object.assign({}, state.window, partial.window);
      }
      if (partial.input && typeof partial.input === "object") {
        state.input = Object.assign({}, state.input, partial.input);
      }
      const rest = Object.assign({}, partial);
      delete rest.window;
      delete rest.input;
      Object.assign(state, rest);
    }
    const snap = JSON.parse(JSON.stringify(state));
    if (typeof window.__phReceiveStatus === "function") {
      window.__phReceiveStatus(snap);
    }
    return snap;
  };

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
      if (action === "start" || action === "resume" || action === "relaunch") { state.state = "running"; state.emergency_stopped = false; }
      else if (action === "pause") { state.state = "paused"; }
      else if (action === "toggle_pause") {
        if (state.emergency_stopped || state.state !== "running") { state.state = "running"; state.emergency_stopped = false; }
        else { state.state = "paused"; }
      }
      else if (action === "set_overlay") { state.overlay_active = Boolean(body.overlay_enabled); cfg.vision.overlay_enabled = state.overlay_active; }
      else if (action === "set_always_on_top") { state.always_on_top = Boolean(body.always_on_top); cfg.app.always_on_top = state.always_on_top; }
      return { ok: true, state: state.state, always_on_top: state.always_on_top, overlay_active: state.overlay_active, status: JSON.parse(JSON.stringify(state)) };
    }
    if (url === "/api/gameplay/action" && method === "POST") {
      const action = body?.action || "";
      const payload = body?.payload || {};
      if (action === "buy_treats") {
        return { ok: true, action: "buy_treats", result: { amount: payload.amount, ok: true } };
      }
      return { ok: true, action, result: { ok: true } };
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
      state.update_status.staged_version = "0.10.0-alpha";
      state.update_status.can_rollback = true;
      return { ok: true, version: "0.10.0-alpha", message: "Staged v0.10.0-alpha locally." };
    }
    if (url === "/api/updates/apply") {
      return { ok: true, version: state.update_status.staged_version || "0.10.0-alpha", message: "Applying update 0.10.0-alpha; app will restart automatically." };
    }
    if (url === "/api/updates/rollback") {
      return { ok: true, restored_files: 3, message: "Rolled back 3 files." };
    }
    if (url === "/api/wikisync/status" || url === "/api/wikisync/sync") {
      return JSON.parse(JSON.stringify(state.wiki_sync));
    }
    if (url === "/api/ui/background" && method === "GET") {
      const meta = parseDataUriMeta(bgUri);
      return { ok: true, has_media: meta.has_media, mime: meta.mime, size: meta.size, data_uri: bgUri };
    }
    if (url === "/api/ui/background" && method === "POST") {
      bgUri = typeof body?.data_uri === "string" ? body.data_uri : "";
      const meta = parseDataUriMeta(bgUri);
      return { ok: true, has_media: meta.has_media, mime: meta.mime, size: meta.size, data_uri: bgUri };
    }
    if (url === "/api/ui/sprites" && method === "GET") {
      return { ok: true, count: sprites.length, sprites: sprites.slice() };
    }
    if (url === "/api/ui/sprites" && method === "POST") {
      sprites = Array.isArray(body?.sprites) ? body.sprites.slice() : [];
      return { ok: true, count: sprites.length, sprites: sprites.slice() };
    }
    if (url === "/api/ui/open-url" && method === "POST") {
      return { ok: true };
    }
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
    if (url === "/api/diagnostics/bundle" && method === "GET") {
      return {
        ok: true,
        code: "PH-DIAG-v1-MOCKTEST",
        github_issue_url: "https://github.com/ArxLive1/Projecthoney/issues/new?title=test&body=PH-DIAG-v1-MOCKTEST",
        summary: "Mock bundle"
      };
    }
    if (url === "/api/diagnostics/decode" && method === "POST") {
      const code = typeof body?.code === "string" ? body.code : "";
      if (!code.startsWith("PH-DIAG-v1-")) {
        return { ok: false, error: "Invalid PH-DIAG code: expected PH-DIAG-v1- prefix." };
      }
      return { ok: true, decoded: { schema: "ph-diag-v1", version: "0.10.0-alpha" } };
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


def _assert_bg_layer_pointer_events_none(page: Any) -> None:
    """Assert #app-bg-layer and every media/overlay child never captures pointer events."""
    selectors = [
        "#app-bg-layer",
        "#app-bg-video",
        "#app-bg-img",
        "#app-bg-dim",
        "#app-bg-canvas",
    ]
    values = page.evaluate(
        """(sels) => sels.map((sel) => {
            const el = document.querySelector(sel);
            return { sel, exists: Boolean(el), pe: el ? getComputedStyle(el).pointerEvents : null };
        })""",
        selectors,
    )
    for row in values:
        assert row["exists"] is True, f"Missing background element {row['sel']}"
        assert row["pe"] == "none", f"Expected pointerEvents='none' on {row['sel']}, got {row['pe']!r}"


def _sample_canvas_stats(page: Any) -> dict[str, Any]:
    """Sample #app-bg-canvas pixels across the entire surface to assert non-empty, non-uniform output."""
    return page.evaluate(
        """() => {
            const c = document.querySelector('#app-bg-canvas');
            if (!c) return { ok: false, reason: 'missing canvas' };
            if (c.width <= 0 || c.height <= 0) return { ok: false, reason: 'zero size', w: c.width, h: c.height };
            const ctx = c.getContext('2d');
            if (!ctx) return { ok: false, reason: 'no 2d ctx' };
            const img = ctx.getImageData(0, 0, c.width, c.height).data;
            let nonTransparent = 0;
            const colors = new Set();
            const stride = Math.max(4, Math.floor((c.width * c.height) / 2500) * 4);
            for (let i = 0; i < img.length; i += stride) {
                const a = img[i + 3];
                if (a > 0) {
                    nonTransparent += 1;
                    // Bucket RGB slightly to guard against tiny dithering noise counting as variation
                    colors.add(`${img[i] >> 2},${img[i + 1] >> 2},${img[i + 2] >> 2},${a >> 4}`);
                }
            }
            return {
                ok: true,
                w: c.width,
                h: c.height,
                nonTransparent,
                distinctBuckets: colors.size,
                dataUrlLen: c.toDataURL().length,
            };
        }"""
    )


def _open_mock_page(
    browser: Any,
    html_file: Path,
    viewport: tuple[int, int],
    *,
    reduced_motion: str = "no-preference",
    skip_splash: bool = True,
    initial_locked: bool = False,
) -> tuple[Any, Any, list[str], list[str]]:
    width, height = viewport
    console_errors: list[str] = []
    page_errors: list[str] = []
    context = browser.new_context(
        viewport={"width": width, "height": height},
        reduced_motion=reduced_motion,
    )
    page = context.new_page()
    page.on(
        "console",
        lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
    )
    page.on("pageerror", lambda err: page_errors.append(str(err)))
    if initial_locked:
        page.add_init_script("window.__phInitLocked = true;")
    page.add_init_script(_MOCK_HANDLER_JS)
    page.add_init_script(
        "window.__phBridgeCall = async (url, method, bodyStr) => window.__phMockDispatch(url, method, bodyStr);"
    )
    page.goto(html_file.as_uri(), wait_until="domcontentloaded")
    page.wait_for_timeout(150)
    if skip_splash:
        splash = page.locator("#link-start-splash")
        splash.wait_for(state="visible", timeout=5000)
        page.locator("#btn-splash-skip").click()
        splash.wait_for(state="hidden", timeout=5000)
    return context, page, console_errors, page_errors


@pytest.mark.parametrize("viewport", [(720, 500), (560, 400)])
def test_ui_clicks_under_live_telemetry(tmp_path: Path, viewport: tuple[int, int]) -> None:
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(browser, html_file, viewport)
            try:
                page.evaluate("window.__phStartTicks()")
                page.wait_for_timeout(300)

                # Verify #app-bg-layer and its children never intercept pointer events
                _assert_bg_layer_pointer_events_none(page)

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

                # All 7 tabs
                for tab_sel in [
                    "#tab-btn-dashboard",
                    "#tab-btn-gather",
                    "#tab-btn-timers",
                    "#tab-btn-vision",
                    "#tab-btn-bss-tools",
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

                # Gather tab: Column 1 Fields, Column 2 Patterns, Behavior Presets & Save
                _assert_hit_and_click(page, "#tab-btn-gather")
                for field in ("Pine Tree", "Sunflower", "Pineapple", "Stump"):
                    _assert_hit_and_click(page, f'#gather-field-column .col-option-card[data-field="{field}"]')
                for pattern in ("ai_gather", "kettle", "e_lol"):
                    _assert_hit_and_click(page, f'#gather-pattern-column .col-option-card[data-pattern="{pattern}"]')
                for preset in ("balanced", "eco_calm"):
                    _assert_hit_and_click(page, f'#behavior-preset-grid .behavior-preset-btn[data-behavior-preset="{preset}"]')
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
                _assert_bg_layer_pointer_events_none(page)
                _assert_hit_and_click(page, "#btn-sync-wiki")
                _assert_hit_and_click(page, "#btn-stage-update")
                _assert_hit_and_click(page, "#btn-apply-update")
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
                assert "/api/updates/apply:POST" in calls
                assert "/api/updates/rollback:POST" in calls
                assert "/api/remote/toggle:POST" in calls
                assert "/api/diagnostics/run:GET" in calls
                assert "/api/diagnostics/autofix:POST" in calls

                assert console_errors == [], f"Console errors at {viewport}: {console_errors}"
                assert page_errors == [], f"Page errors at {viewport}: {page_errors}"
            finally:
                context.close()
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
            page.locator("#link-start-splash").wait_for(state="visible", timeout=5000)
            page.locator("#btn-splash-skip").click()
            page.locator("#link-start-splash").wait_for(state="hidden", timeout=5000)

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


@pytest.mark.parametrize("viewport", [(720, 500), (560, 400)])
def test_all_16_animated_backgrounds_render_and_click_safe(
    tmp_path: Path, viewport: tuple[int, int]
) -> None:
    """Verify all 16 canvas presets render non-empty, non-uniform frames and never intercept clicks."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_anims.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(
                browser, html_file, viewport, reduced_motion="no-preference"
            )
            try:
                # Confirm version string updated in rendered DOM
                assert page.locator("#app-version").text_content() == "0.10.0-alpha"

                _assert_hit_and_click(page, "#tab-btn-settings")
                options = page.evaluate(
                    "Array.from(document.querySelectorAll('#cfg-ui-anim-bg option')).map(o => o.value)"
                )
                assert options[0] == "none"
                assert tuple(options[1:]) == ALL_16_ANIM_PRESETS

                for preset in ALL_16_ANIM_PRESETS:
                    before_frames = page.evaluate("window.__phAnimDebug().frames")
                    page.select_option("#cfg-ui-anim-bg", preset)
                    page.wait_for_timeout(120)

                    dbg = page.evaluate("window.__phAnimDebug()")
                    assert dbg["anim"] == preset, f"Expected anim={preset}, got {dbg}"
                    assert dbg["cacheSize"] <= 4, f"Stamp cache overflow for {preset}: {dbg['cacheSize']}"
                    assert dbg["frames"] > before_frames, f"No frame rendered for {preset}: {dbg}"
                    assert dbg["active"] is True, f"rAF loop inactive for {preset}: {dbg}"

                    stats = _sample_canvas_stats(page)
                    assert stats["ok"] is True, f"Canvas sample failed for {preset}: {stats}"
                    assert stats["nonTransparent"] > 50, f"Canvas blank for {preset}: {stats}"
                    assert stats["distinctBuckets"] >= 3, f"Canvas uniform/flat for {preset}: {stats}"
                    assert stats["dataUrlLen"] > 500, f"Canvas PNG too small for {preset}: {stats}"

                    _assert_bg_layer_pointer_events_none(page)

                    # Verify real hit-test and click-through on primary tabs & Start button
                    _assert_hit_and_click(page, "#tab-btn-dashboard")
                    _assert_hit_and_click(page, "#btn-start")
                    # Reset status back to idle so Eco-Pause doesn't mask next preset's rAF check
                    page.evaluate('window.__phSetMockStatus({ state: "idle" })')
                    _assert_hit_and_click(page, "#tab-btn-settings")

                assert console_errors == [], f"Console errors at {viewport}: {console_errors}"
                assert page_errors == [], f"Page errors at {viewport}: {page_errors}"
            finally:
                context.close()
        finally:
            browser.close()


def test_motion_pause_reduced_motion_and_eco_pause(tmp_path: Path) -> None:
    """Verify Pause/Play Motion button (no aria-pressed), reduced-motion static frame, and Eco-Pause."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_motion.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            # 1) Motion Pause toggle & Eco-Pause under reduced_motion="no-preference"
            context, page, console_errors, page_errors = _open_mock_page(
                browser, html_file, (720, 500), reduced_motion="no-preference"
            )
            try:
                _assert_hit_and_click(page, "#tab-btn-settings")
                page.select_option("#cfg-ui-anim-bg", "honeycomb_pulse")
                page.wait_for_timeout(120)

                btn = page.locator("#btn-toggle-anim-motion")
                assert btn.text_content() == "Pause Motion"
                assert btn.get_attribute("aria-pressed") is None
                assert page.evaluate("document.documentElement.dataset.motionPaused") == "false"
                assert page.evaluate("window.__phAnimDebug().active") is True

                _assert_hit_and_click(page, "#btn-toggle-anim-motion")
                assert btn.text_content() == "Play Motion"
                assert btn.get_attribute("aria-pressed") is None
                assert page.evaluate("document.documentElement.dataset.motionPaused") == "true"
                dbg_paused = page.evaluate("window.__phAnimDebug()")
                assert dbg_paused["motionPaused"] is True
                assert dbg_paused["active"] is False

                _assert_hit_and_click(page, "#btn-toggle-anim-motion")
                assert btn.text_content() == "Pause Motion"
                assert btn.get_attribute("aria-pressed") is None
                assert page.evaluate("document.documentElement.dataset.motionPaused") == "false"
                assert page.evaluate("window.__phAnimDebug().active") is True

                # Eco-Pause: canonical Go field `window.is_focused`
                assert page.locator("#cfg-ui-eco-pause").is_checked()
                page.evaluate('window.__phSetMockStatus({ state: "running", window: { is_focused: true } })')
                page.wait_for_timeout(80)
                dbg_eco = page.evaluate("window.__phAnimDebug()")
                assert dbg_eco["ecoPaused"] is True, f"Expected ecoPaused=true when running+is_focused: {dbg_eco}"
                assert dbg_eco["active"] is False, f"Expected active=false when eco-paused: {dbg_eco}"

                # Losing Roblox focus resumes loop
                page.evaluate('window.__phSetMockStatus({ state: "running", window: { is_focused: false } })')
                page.wait_for_timeout(80)
                dbg_unfocused = page.evaluate("window.__phAnimDebug()")
                assert dbg_unfocused["ecoPaused"] is False
                assert dbg_unfocused["active"] is True

                # Refocus pauses again; pausing macro resumes loop
                page.evaluate('window.__phSetMockStatus({ state: "running", window: { is_focused: true } })')
                page.wait_for_timeout(60)
                assert page.evaluate("window.__phAnimDebug().ecoPaused") is True
                assert page.evaluate("window.__phAnimDebug().active") is False

                page.evaluate('window.__phSetMockStatus({ state: "paused", window: { is_focused: true } })')
                page.wait_for_timeout(80)
                dbg_macro_paused = page.evaluate("window.__phAnimDebug()")
                assert dbg_macro_paused["ecoPaused"] is False
                assert dbg_macro_paused["active"] is True

                # Turning Eco-Pause toggle OFF while running + focused also resumes loop
                page.evaluate('window.__phSetMockStatus({ state: "running", window: { is_focused: true } })')
                page.wait_for_timeout(60)
                assert page.evaluate("window.__phAnimDebug().ecoPaused") is True
                _assert_hit_and_click(page, "#cfg-ui-eco-pause")
                page.wait_for_timeout(80)
                dbg_eco_off = page.evaluate("window.__phAnimDebug()")
                assert dbg_eco_off["ecoPaused"] is False
                assert dbg_eco_off["active"] is True

                assert console_errors == [], f"Console errors (motion/eco): {console_errors}"
                assert page_errors == [], f"Page errors (motion/eco): {page_errors}"
            finally:
                context.close()

            # 2) OS prefers-reduced-motion: reduce -> static frame rendered, no continuous rAF
            rm_ctx, rm_page, rm_console, rm_errors = _open_mock_page(
                browser, html_file, (720, 500), reduced_motion="reduce"
            )
            try:
                _assert_hit_and_click(rm_page, "#tab-btn-settings")
                rm_page.select_option("#cfg-ui-anim-bg", "liquid_gold_silk")
                rm_page.wait_for_timeout(120)

                dbg_rm = rm_page.evaluate("window.__phAnimDebug()")
                assert dbg_rm["reducedMotion"] is True
                assert dbg_rm["frames"] >= 1, f"Reduced motion should still render a static frame: {dbg_rm}"
                assert dbg_rm["active"] is False, f"Reduced motion must stop continuous rAF: {dbg_rm}"

                stats_rm = _sample_canvas_stats(rm_page)
                assert stats_rm["ok"] is True and stats_rm["nonTransparent"] > 50 and stats_rm["distinctBuckets"] >= 3

                assert rm_console == [], f"Console errors (reduced motion): {rm_console}"
                assert rm_errors == [], f"Page errors (reduced motion): {rm_errors}"
            finally:
                rm_ctx.close()
        finally:
            browser.close()


def test_gif_background_and_custom_sprites_upload(tmp_path: Path) -> None:
    """Verify real 2-frame GIF preserves animation, stickers activate custom_sprites, and SVG is rejected."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_media.html"
    html_file.write_text(native_html, encoding="utf-8")

    gif_bytes = _make_minimal_2frame_gif()
    png_bytes = _make_minimal_png()
    svg_bytes = b'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><rect width="16" height="16" fill="red"/></svg>'

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(
                browser, html_file, (720, 500), reduced_motion="no-preference"
            )
            try:
                _assert_hit_and_click(page, "#tab-btn-settings")
                page.evaluate("window.__calls = []")

                # 1) SVG rejected cleanly for both backdrop and sticker inputs
                page.set_input_files(
                    "#cfg-ui-bg-upload",
                    {"name": "blocked.svg", "mimeType": "image/svg+xml", "buffer": svg_bytes},
                )
                page.wait_for_timeout(100)
                bg_fb = page.locator("#ui-bg-feedback").text_content() or ""
                assert "svg" in bg_fb.lower() or "unsupported" in bg_fb.lower(), bg_fb
                assert page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/ui/background' && c.method === 'POST').length"
                ) == 0

                page.set_input_files(
                    "#cfg-ui-sprite-upload",
                    {"name": "blocked.svg", "mimeType": "image/svg+xml", "buffer": svg_bytes},
                )
                page.wait_for_timeout(100)
                sp_fb = page.locator("#ui-sprite-feedback").text_content() or ""
                assert "svg" in sp_fb.lower() or "unsupported" in sp_fb.lower(), sp_fb
                assert page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/ui/sprites' && c.method === 'POST').length"
                ) == 0

                # 2) Valid 2-frame animated GIF preserved as data:image/gif;base64,... (not flattened to JPEG)
                page.set_input_files(
                    "#cfg-ui-bg-upload",
                    {"name": "loop.gif", "mimeType": "image/gif", "buffer": gif_bytes},
                )
                page.wait_for_timeout(200)

                bg_posts = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/ui/background' && c.method === 'POST')"
                )
                assert len(bg_posts) == 1
                posted_uri = bg_posts[0]["body"]["data_uri"]
                assert posted_uri.startswith("data:image/gif;base64,"), f"GIF was flattened: {posted_uri[:60]}"
                decoded_gif = base64.b64decode(posted_uri.split(",", 1)[1])
                assert decoded_gif == gif_bytes, "Uploaded animated GIF bytes were altered"

                assert page.locator("#app-bg-layer").get_attribute("data-has-img") == "true"
                assert page.locator("#app-bg-img").is_visible()
                img_src = page.locator("#app-bg-img").get_attribute("src") or ""
                assert img_src.startswith("blob:"), f"Expected blob: URL on #app-bg-img, got {img_src!r}"
                assert page.evaluate("document.querySelector('#app-bg-img').naturalWidth") > 0

                # Layering & click-safety with canvas preset enabled over animated GIF
                page.select_option("#cfg-ui-anim-bg", "golden_particles")
                page.wait_for_timeout(100)
                _assert_bg_layer_pointer_events_none(page)
                z_info = page.evaluate(
                    """() => ({
                        imgZ: Number(getComputedStyle(document.querySelector('#app-bg-img')).zIndex),
                        dimZ: Number(getComputedStyle(document.querySelector('#app-bg-dim')).zIndex),
                        canvasZ: Number(getComputedStyle(document.querySelector('#app-bg-canvas')).zIndex),
                    })"""
                )
                assert z_info["imgZ"] < z_info["canvasZ"] and z_info["dimZ"] <= z_info["canvasZ"]

                # Clear backdrop media
                _assert_hit_and_click(page, "#btn-ui-bg-clear")
                page.wait_for_timeout(150)
                assert page.locator("#app-bg-layer").get_attribute("data-has-img") == "false"
                assert not page.locator("#app-bg-img").is_visible()
                assert page.locator("#app-bg-img").get_attribute("src") is None
                last_bg_post = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/ui/background' && c.method === 'POST').at(-1)"
                )
                assert last_bg_post["body"]["data_uri"] == ""

                # 3) Custom PNG + GIF stickers upload auto-activates custom_sprites
                page.set_input_files(
                    "#cfg-ui-sprite-upload",
                    [
                        {"name": "bee.png", "mimeType": "image/png", "buffer": png_bytes},
                        {"name": "sparkle.gif", "mimeType": "image/gif", "buffer": gif_bytes},
                    ],
                )
                page.wait_for_timeout(200)

                sp_posts = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/ui/sprites' && c.method === 'POST')"
                )
                assert len(sp_posts) == 1
                assert len(sp_posts[0]["body"]["sprites"]) == 2
                assert sp_posts[0]["body"]["sprites"][0].startswith("data:image/png;base64,")
                assert sp_posts[0]["body"]["sprites"][1].startswith("data:image/gif;base64,")

                assert page.locator("#cfg-ui-anim-bg").input_value() == "custom_sprites"
                dbg_sp = page.evaluate("window.__phAnimDebug()")
                assert dbg_sp["anim"] == "custom_sprites"
                assert dbg_sp["spriteCount"] == 2

                # Clear stickers resets spriteCount to 0
                _assert_hit_and_click(page, "#btn-ui-sprite-clear")
                page.wait_for_timeout(150)
                assert page.evaluate("window.__phAnimDebug().spriteCount") == 0
                last_sp_post = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/ui/sprites' && c.method === 'POST').at(-1)"
                )
                assert last_sp_post["body"]["sprites"] == []

                assert console_errors == [], f"Console errors (media upload): {console_errors}"
                assert page_errors == [], f"Page errors (media upload): {page_errors}"
            finally:
                context.close()
        finally:
            browser.close()


def test_appearance_studio_controls(tmp_path: Path) -> None:
    """Verify font vibes, accent swatches, category pill filtering, and Next cycle button."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_studio.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(
                browser, html_file, (720, 500), reduced_motion="no-preference"
            )
            try:
                _assert_hit_and_click(page, "#tab-btn-settings")

                # Font vibe switcher
                for vibe in ("coder_mono", "hacker_term", "cyber_display", "playful_round", "retro_arcade", "clean_sans"):
                    page.select_option("#cfg-ui-font-vibe", vibe)
                    assert page.evaluate("document.documentElement.dataset.fontVibe") == vibe

                # Accent swatches disable auto_theme_accent and set customAccent
                assert page.locator("#cfg-ui-auto-accent").is_checked()
                assert page.evaluate("document.documentElement.dataset.customAccent") == "false"

                _assert_hit_and_click(page, '#ui-accent-swatches .accent-swatch[data-accent="#38bdf8"]')
                assert page.evaluate("document.documentElement.dataset.customAccent") == "true"
                assert not page.locator("#cfg-ui-auto-accent").is_checked()
                assert page.locator("#cfg-ui-custom-accent").input_value().lower() == "#38bdf8"
                assert (
                    page.locator('#ui-accent-swatches .accent-swatch[data-accent="#38bdf8"]').get_attribute("aria-pressed")
                    == "true"
                )

                # Category pills filter dropdown options & auto-select first preset in category
                for cat, first_preset in EXPECTED_CAT_FIRST.items():
                    _assert_hit_and_click(page, f'#anim-cat-pills .anim-pill[data-anim-cat="{cat}"]')
                    opt_state = page.evaluate(
                        """() => Array.from(document.querySelectorAll('#cfg-ui-anim-bg option')).map(o => ({
                            value: o.value,
                            cat: o.dataset.cat || '',
                            hidden: o.hidden,
                            disabled: o.disabled,
                        }))"""
                    )
                    visible = [o for o in opt_state if not o["hidden"] and not o["disabled"]]
                    assert visible[0]["value"] == "none"
                    assert all(o["cat"] == cat for o in visible[1:]), f"Unexpected options for {cat}: {visible}"
                    assert len(visible) >= 3, f"Expected >=2 presets in {cat}: {visible}"
                    assert page.locator("#cfg-ui-anim-bg").input_value() == first_preset
                    assert page.evaluate("window.__phAnimDebug().anim") == first_preset

                # Back to "all" shows none + all 16 presets
                _assert_hit_and_click(page, '#anim-cat-pills .anim-pill[data-anim-cat="all"]')
                all_visible = page.evaluate(
                    """() => Array.from(document.querySelectorAll('#cfg-ui-anim-bg option'))
                        .filter(o => !o.hidden && !o.disabled)
                        .map(o => o.value)"""
                )
                assert all_visible[0] == "none"
                assert tuple(all_visible[1:]) == ALL_16_ANIM_PRESETS

                # Next cycle button advances preset
                cur = page.locator("#cfg-ui-anim-bg").input_value()
                cur_idx = ALL_16_ANIM_PRESETS.index(cur)
                expected_next = ALL_16_ANIM_PRESETS[(cur_idx + 1) % len(ALL_16_ANIM_PRESETS)]
                _assert_hit_and_click(page, "#btn-cycle-anim-bg")
                assert page.locator("#cfg-ui-anim-bg").input_value() == expected_next
                assert page.evaluate("window.__phAnimDebug().anim") == expected_next

                _assert_bg_layer_pointer_events_none(page)
                assert console_errors == [], f"Console errors (studio controls): {console_errors}"
                assert page_errors == [], f"Page errors (studio controls): {page_errors}"
            finally:
                context.close()
        finally:
            browser.close()


@pytest.mark.parametrize("viewport", [(720, 500), (560, 400)])
def test_v082_hotkeys_and_relaunch_banner(tmp_path: Path, viewport: tuple[int, int]) -> None:
    """Verify F3 relaunch banner + button, F1 relaunch while E-stopped, and F2 overlay toggle."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_v082_hotkeys.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(browser, html_file, viewport)
            try:
                banner = page.locator("#estop-relaunch-banner")
                assert not banner.is_visible()

                # 1) F3 triggers emergency stop and reveals #estop-relaunch-banner
                page.evaluate("window.__calls = []")
                page.keyboard.press("F3")
                banner.wait_for(state="visible", timeout=5000)
                estop_calls = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/emergency-stop' && c.method === 'POST')"
                )
                assert len(estop_calls) >= 1

                # 2) Clicking #btn-relaunch-after-estop sends {"action": "relaunch"} and hides banner
                page.evaluate("window.__calls = []")
                _assert_hit_and_click(page, "#btn-relaunch-after-estop")
                banner.wait_for(state="hidden", timeout=5000)
                relaunch_calls = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/control' && c.method === 'POST' && c.body?.action === 'relaunch')"
                )
                assert len(relaunch_calls) == 1

                # 3) F3 again -> press F1 while E-stopped -> sends {"action": "relaunch"} and hides banner
                page.keyboard.press("F3")
                banner.wait_for(state="visible", timeout=5000)
                page.evaluate("window.__calls = []")
                page.keyboard.press("F1")
                banner.wait_for(state="hidden", timeout=5000)
                f1_relaunch_calls = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/control' && c.method === 'POST' && c.body?.action === 'relaunch')"
                )
                assert len(f1_relaunch_calls) == 1

                # 4) F2 toggles live overlay via set_overlay
                page.evaluate("window.__calls = []")
                page.keyboard.press("F2")
                page.wait_for_timeout(150)
                f2_calls = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/control' && c.method === 'POST' && c.body?.action === 'set_overlay')"
                )
                assert len(f2_calls) == 1
                assert f2_calls[0]["body"]["overlay_enabled"] is False

                assert console_errors == [], f"Console errors (v0.8.2 hotkeys) at {viewport}: {console_errors}"
                assert page_errors == [], f"Page errors (v0.8.2 hotkeys) at {viewport}: {page_errors}"
            finally:
                context.close()
        finally:
            browser.close()


@pytest.mark.parametrize("viewport", [(720, 500), (560, 400)])
def test_v082_ph_diag_troubleshoot_and_decode(tmp_path: Path, viewport: tuple[int, int]) -> None:
    """Verify PH-DIAG code copy, GitHub Issue open-url handoff, and local read-only decoder."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_v082_diag.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(browser, html_file, viewport)
            try:
                _assert_hit_and_click(page, "#tab-btn-troubleshooting")
                page.evaluate("window.__calls = []")

                # 1) Copy PH-DIAG code populates #troubleshoot-code-box
                _assert_hit_and_click(page, "#btn-copy-troubleshoot-code")
                page.wait_for_function(
                    "() => (document.querySelector('#troubleshoot-code-box')?.value || '').startsWith('PH-DIAG-v1-')",
                    timeout=5000,
                )
                code_val = page.locator("#troubleshoot-code-box").input_value()
                assert code_val == "PH-DIAG-v1-MOCKTEST"

                # 2) Send to ARX via GitHub Issue calls POST /api/ui/open-url with allowlisted issue URL
                _assert_hit_and_click(page, "#btn-send-github-issue")
                page.wait_for_function(
                    "() => window.__calls.some(c => c.url === '/api/ui/open-url' && c.method === 'POST')",
                    timeout=5000,
                )
                open_url_calls = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/ui/open-url' && c.method === 'POST')"
                )
                assert len(open_url_calls) == 1
                opened_url = open_url_calls[0]["body"]["url"]
                assert opened_url.startswith("https://github.com/ArxLive1/Projecthoney/issues/new?")
                assert "PH-DIAG-v1-MOCKTEST" in opened_url

                # 3) Expand decoder, decode valid PH-DIAG code, verify JSON output visible
                _assert_hit_and_click(page, "#decode-troubleshoot-details > summary")
                assert page.locator("#decode-troubleshoot-details").evaluate("el => el.open") is True
                page.fill("#troubleshoot-decode-input", code_val)
                _assert_hit_and_click(page, "#btn-decode-troubleshoot")
                out = page.locator("#troubleshoot-decode-output")
                out.wait_for(state="visible", timeout=5000)
                decoded_text = out.text_content() or ""
                assert '"schema": "ph-diag-v1"' in decoded_text
                assert '"version": "0.10.0-alpha"' in decoded_text

                # 4) Invalid code hides output and displays error banner cleanly
                page.fill("#troubleshoot-decode-input", "INVALID-CODE")
                _assert_hit_and_click(page, "#btn-decode-troubleshoot")
                out.wait_for(state="hidden", timeout=5000)

                assert console_errors == [], f"Console errors (v0.8.2 PH-DIAG) at {viewport}: {console_errors}"
                assert page_errors == [], f"Page errors (v0.8.2 PH-DIAG) at {viewport}: {page_errors}"
            finally:
                context.close()
        finally:
            browser.close()


@pytest.mark.parametrize("viewport", [(720, 500), (560, 400)])
def test_v082_autosave_conflicts_and_remote_guide(tmp_path: Path, viewport: tuple[int, int]) -> None:
    """Verify debounced auto-save, Minimize on Start, keybind conflicts, and 3-step remote link guide."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_v082_settings.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(browser, html_file, viewport)
            try:
                _assert_hit_and_click(page, "#tab-btn-settings")

                # 1) Minimize-on-Start defaults true and auto-saves without clicking Save
                min_switch = page.locator("#cfg-minimize-on-start")
                assert min_switch.is_checked()
                page.evaluate("window.__calls = []")
                _assert_hit_and_click(page, "#cfg-minimize-on-start")
                assert not min_switch.is_checked()
                page.wait_for_timeout(450)
                cfg_posts = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/config' && c.method === 'POST')"
                )
                assert len(cfg_posts) >= 1, f"Expected auto-save POST /api/config within 450ms: {cfg_posts}"
                assert cfg_posts[-1]["body"]["app"]["minimize_on_start"] is False

                # 2) Keybind conflict banner (Settings) & warn pill (Dashboard) appear on status hotkey_conflicts
                conflict_banner = page.locator("#keybind-conflict-banner")
                hdr_warn = page.locator("#hdr-keybind-warn")
                assert not conflict_banner.is_visible()
                assert hdr_warn.get_attribute("hidden") is not None

                page.evaluate('window.__phSetMockStatus({ hotkey_conflicts: ["F1 conflict"] })')
                conflict_banner.wait_for(state="visible", timeout=5000)
                assert "F1 conflict" in (conflict_banner.text_content() or "")
                assert hdr_warn.get_attribute("hidden") is None

                _assert_hit_and_click(page, "#tab-btn-dashboard")
                hdr_warn.wait_for(state="visible", timeout=5000)
                assert "1 Keybind Conflict" in (hdr_warn.text_content() or "")
                # Clicking the Dashboard pill jumps straight back to Settings Keybinds
                _assert_hit_and_click(page, "#hdr-keybind-warn")
                conflict_banner.wait_for(state="visible", timeout=5000)

                # Clearing conflicts hides both alerts again
                page.evaluate('window.__phSetMockStatus({ hotkey_conflicts: [] })')
                conflict_banner.wait_for(state="hidden", timeout=5000)
                assert hdr_warn.get_attribute("hidden") is not None

                # 3) 3-step Remote Dashboard guide and Copy Remote Link button work cleanly
                guide_text = page.locator(".remote-steps").text_content() or ""
                assert "Step 1:" in guide_text and "Step 2:" in guide_text and "Step 3:" in guide_text
                copy_btn = page.locator("#btn-copy-remote-url")
                assert copy_btn.is_visible()
                _assert_hit_and_click(page, "#btn-copy-remote-url")
                page.locator("#remote-dash-feedback").wait_for(state="visible", timeout=5000)

                # Enable remote dashboard, apply, and click Copy Remote Link cleanly
                _assert_hit_and_click(page, "#remote-dash-enabled")
                _assert_hit_and_click(page, "#btn-remote-dash-apply")
                page.wait_for_function(
                    "() => (document.querySelector('#remote-dash-url')?.textContent || '').startsWith('http://')",
                    timeout=5000,
                )
                _assert_hit_and_click(page, "#btn-copy-remote-url")
                page.wait_for_timeout(100)
                assert "http://127.0.0.1:8790" in (page.locator("#remote-dash-feedback").text_content() or "")

                assert console_errors == [], f"Console errors (v0.8.2 settings) at {viewport}: {console_errors}"
                assert page_errors == [], f"Page errors (v0.8.2 settings) at {viewport}: {page_errors}"
            finally:
                context.close()
        finally:
            browser.close()


@pytest.mark.parametrize("viewport", [(720, 500), (560, 400)])
def test_v082_revolution_controls_treats_and_font_vibes(tmp_path: Path, viewport: tuple[int, int]) -> None:
    """Verify Revolution cycle controls, custom Auto-Buy Treats action, and font vibe CSS/reset."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_v082_cycle.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(browser, html_file, viewport)
            try:
                # 1) Revolution cycle controls on Gather tab auto-save updated config values
                _assert_hit_and_click(page, "#tab-btn-gather")
                page.evaluate("window.__calls = []")

                page.select_option("#gather-hive-slot", "3")
                page.select_option("#gather-return-mode", "walk")
                page.fill("#gather-mins", "15")
                page.locator("#gather-mins").dispatch_event("change")
                page.select_option("#ai-sprinkler-type", "supreme")
                page.select_option("#cfg-left-click-mode", "rapid_click")
                page.wait_for_timeout(450)

                cfg_posts = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/config' && c.method === 'POST')"
                )
                assert len(cfg_posts) >= 1, "Expected auto-save POST /api/config after changing Revolution controls"
                auto_cfg = cfg_posts[-1]["body"]["automation"]
                assert auto_cfg["hive_slot"] == 3
                assert auto_cfg["convert_return_mode"] == "walk"
                assert auto_cfg["gather_secs"] == 15
                assert auto_cfg["sprinkler_type"] == "supreme"
                assert auto_cfg["left_click_mode"] == "rapid_click"

                # 2) Custom Auto-Buy Treats dispatches /api/gameplay/action buy_treats with amount 2500 and shorthand 1.25M
                page.evaluate("window.__calls = []")
                page.fill("#tool-buy-treats-amount", "2500")
                _assert_hit_and_click(page, "#btn-buy-treats-now")
                page.wait_for_function(
                    "() => window.__calls.some(c => c.url === '/api/gameplay/action' && c.method === 'POST')",
                    timeout=5000,
                )
                buy_calls = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/gameplay/action' && c.method === 'POST')"
                )
                assert len(buy_calls) == 1
                assert buy_calls[0]["body"]["action"] == "buy_treats"
                assert buy_calls[0]["body"]["payload"]["amount"] == 2500

                page.evaluate("window.__calls = []")
                page.fill("#tool-buy-treats-amount", "1.25M")
                _assert_hit_and_click(page, "#btn-buy-treats-now")
                page.wait_for_function(
                    "() => window.__calls.some(c => c.url === '/api/gameplay/action' && c.method === 'POST')",
                    timeout=5000,
                )
                shorthand_calls = page.evaluate(
                    "window.__calls.filter(c => c.url === '/api/gameplay/action' && c.method === 'POST')"
                )
                assert len(shorthand_calls) == 1
                assert shorthand_calls[0]["body"]["action"] == "buy_treats"
                assert shorthand_calls[0]["body"]["payload"]["amount"] == 1_250_000

                # 3) Font vibes apply non-Segoe UI stacks for playful_round and cyber_display, and Reset restores clean_sans
                _assert_hit_and_click(page, "#tab-btn-settings")
                for vibe in ("playful_round", "cyber_display"):
                    page.select_option("#cfg-ui-font-vibe", vibe)
                    font_info = page.evaluate(
                        """() => {
                            const cs = getComputedStyle(document.documentElement);
                            return {
                                attr: document.documentElement.dataset.fontVibe,
                                fontFamily: cs.fontFamily.trim(),
                                fontSans: cs.getPropertyValue('--font-sans').trim(),
                            };
                        }"""
                    )
                    assert font_info["attr"] == vibe
                    assert not font_info["fontFamily"].lstrip("\"'").startswith("Segoe UI"), font_info
                    assert not font_info["fontSans"].lstrip("\"'").startswith("Segoe UI"), font_info

                _assert_hit_and_click(page, "#btn-reset-font-vibe")
                assert page.evaluate("document.documentElement.dataset.fontVibe") == "clean_sans"
                assert page.locator("#cfg-ui-font-vibe").input_value() == "clean_sans"

                assert console_errors == [], f"Console errors (v0.8.2 cycle/fonts) at {viewport}: {console_errors}"
                assert page_errors == [], f"Page errors (v0.8.2 cycle/fonts) at {viewport}: {page_errors}"
            finally:
                context.close()
        finally:
            browser.close()


def test_minimalistic_gather_columns_presets_and_drag_priority_queue(tmp_path: Path) -> None:
    """Verify columnar Field/Pattern presets, Kettle locking, duration/backpack limits, and drag-and-drop Priority Queue."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_gather_cols.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(browser, html_file, (720, 500))
            try:
                _assert_hit_and_click(page, "#tab-btn-gather")

                # Sunflower auto-loads Kettle + 50% threshold and disables incompatible presets
                _assert_hit_and_click(page, '#gather-field-column .col-option-card[data-field="Sunflower"]')
                assert page.locator('#gather-pattern-column .col-option-card[data-pattern="kettle"]').get_attribute("aria-checked") == "true"
                assert page.locator("#ai-backpack-pct").input_value() == "50"
                assert page.locator("#gather-mins").input_value() == "1500"
                assert page.locator("#gather-duration-readout").text_content() == "25m"
                assert page.locator('#behavior-preset-grid button[data-behavior-preset="loot_priority"]').is_disabled()
                assert page.locator('#behavior-preset-grid button[data-behavior-preset="token_hunter"]').is_disabled()

                # Stump sets Unlimited duration
                _assert_hit_and_click(page, '#gather-field-column .col-option-card[data-field="Stump"]')
                assert page.locator("#gather-duration-readout").text_content() == "Unlimited"

                # E-Law re-enables Loop / Loot Priority & Token Hunter
                _assert_hit_and_click(page, '#gather-pattern-column .col-option-card[data-pattern="e_lol"]')
                assert not page.locator('#behavior-preset-grid button[data-behavior-preset="loot_priority"]').is_disabled()
                assert not page.locator('#behavior-preset-grid button[data-behavior-preset="token_hunter"]').is_disabled()

                # Pine Tree loads AI Gather + 25m + 80%
                _assert_hit_and_click(page, '#gather-field-column .col-option-card[data-field="Pine Tree"]')
                assert page.locator('#gather-pattern-column .col-option-card[data-pattern="ai_gather"]').get_attribute("aria-checked") == "true"
                assert page.locator("#gather-duration-readout").text_content() == "25m"
                assert page.locator("#ai-backpack-pct").input_value() == "80"

                # Pointer drag-and-drop reorder in #task-priority-list
                initial_order = page.evaluate(
                    "Array.from(document.querySelectorAll('#task-priority-list .priority-item')).map(n => n.dataset.taskId)"
                )
                assert len(initial_order) >= 2
                first_handle = page.locator("#task-priority-list .priority-item").nth(0).locator(".prio-drag-handle")
                second_item = page.locator("#task-priority-list .priority-item").nth(1)
                first_handle.scroll_into_view_if_needed()
                hb = first_handle.bounding_box()
                sb = second_item.bounding_box()
                assert hb and sb
                page.mouse.move(hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2)
                page.mouse.down()
                page.mouse.move(hb["x"] + hb["width"] / 2, sb["y"] + sb["height"] + 6, steps=8)
                page.mouse.up()
                page.wait_for_timeout(150)

                new_order = page.evaluate(
                    "Array.from(document.querySelectorAll('#task-priority-list .priority-item')).map(n => n.dataset.taskId)"
                )
                assert new_order[0] == initial_order[1] and new_order[1] == initial_order[0], (initial_order, new_order)

                # Per-task threshold & Deprio @ Full toggle work
                thresh = page.locator("#task-priority-list .priority-item").nth(0).locator(".prio-threshold-input")
                thresh.fill("75")
                thresh.dispatch_event("change")
                assert thresh.input_value() == "75"
                deprio = page.locator("#task-priority-list .priority-item").nth(0).locator(".prio-deprio-btn")
                before = deprio.get_attribute("aria-pressed")
                deprio.click()
                assert deprio.get_attribute("aria-pressed") != before

                assert console_errors == [], console_errors
                assert page_errors == [], page_errors
            finally:
                context.close()
        finally:
            browser.close()


def test_offline_fonts_and_dark_syntax_theme(tmp_path: Path) -> None:
    """Verify bundled base64 offline fonts (Fredoka + Fira Code) and dark syntax palette."""
    native_html = _build_exact_native_html(tmp_path)
    assert "data:font/woff2;base64," in native_html
    assert 'url("/fonts/' not in native_html
    html_file = tmp_path / "native_fonts_syntax.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(browser, html_file, (720, 500))
            try:
                info = page.evaluate(
                    """async () => {
                        await document.fonts.ready;
                        const loadedFamilies = Array.from(document.fonts)
                            .filter(f => f.status === 'loaded')
                            .map(f => f.family.replace(/['"]/g, ''));
                        const rootCs = getComputedStyle(document.documentElement);
                        const titleCs = getComputedStyle(document.querySelector('.brand-title'));
                        const logCs = getComputedStyle(document.querySelector('#log-list'));
                        return {
                            loadedFamilies,
                            fontSans: rootCs.getPropertyValue('--font-sans').trim(),
                            syntaxCyan: rootCs.getPropertyValue('--syntax-cyan').trim(),
                            syntaxLime: rootCs.getPropertyValue('--syntax-lime').trim(),
                            syntaxPurple: rootCs.getPropertyValue('--syntax-purple').trim(),
                            titleFont: titleCs.fontFamily,
                            logFont: logCs.fontFamily,
                        };
                    }"""
                )
                assert "Fredoka" in info["loadedFamilies"], info
                assert "Fira Code" in info["loadedFamilies"], info
                assert "Fredoka" in info["titleFont"], info
                assert "Fira Code" in info["logFont"], info
                assert not info["fontSans"].lstrip("\"'").startswith("Segoe UI"), info
                assert info["syntaxCyan"] and info["syntaxLime"] and info["syntaxPurple"], info
                assert console_errors == [], console_errors
                assert page_errors == [], page_errors
            finally:
                context.close()
        finally:
            browser.close()


def test_link_start_splash_sequence_and_password_handoff(tmp_path: Path) -> None:
    """Verify Link Start splash blocks lock dialog until dive+diagnostics finish, mute persists, and Esc skips."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_splash.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            # 1) Full sequence with locked local account handoff
            context, page, console_errors, page_errors = _open_mock_page(
                browser, html_file, (720, 500), skip_splash=False, initial_locked=True
            )
            try:
                page.locator("#link-start-splash").wait_for(state="visible", timeout=5000)
                page.wait_for_timeout(150)
                assert not page.locator("#local-auth-lock-dialog[open]").is_visible()

                mute_btn = page.locator("#btn-splash-mute")
                mute_btn.click()
                assert mute_btn.get_attribute("aria-pressed") == "true"
                assert page.evaluate("localStorage.getItem('ph_splash_sound_muted')") == "true"

                page.locator("#btn-link-start").click()
                page.locator("#link-start-splash").wait_for(state="hidden", timeout=8000)
                page.locator("#local-auth-lock-dialog[open]").wait_for(state="visible", timeout=5000)

                assert console_errors == [], console_errors
                assert page_errors == [], page_errors
            finally:
                context.close()

            # 2) Reduced motion + Escape skip
            rm_ctx, rm_page, rm_c_err, rm_p_err = _open_mock_page(
                browser, html_file, (720, 500), reduced_motion="reduce", skip_splash=False
            )
            try:
                rm_page.locator("#link-start-splash").wait_for(state="visible", timeout=5000)
                rm_page.keyboard.press("Escape")
                rm_page.locator("#link-start-splash").wait_for(state="hidden", timeout=5000)
                assert rm_c_err == [], rm_c_err
                assert rm_p_err == [], rm_p_err
            finally:
                rm_ctx.close()
        finally:
            browser.close()


def test_bss_tools_hive_builder_and_calculators(tmp_path: Path) -> None:
    """Verify offline BSS Tools Hive Builder, Bond & Treat math, Blender Recipes expansion, and link-out."""
    native_html = _build_exact_native_html(tmp_path)
    html_file = tmp_path / "native_bss_tools.html"
    html_file.write_text(native_html, encoding="utf-8")

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            context, page, console_errors, page_errors = _open_mock_page(browser, html_file, (720, 500))
            try:
                _assert_hit_and_click(page, "#tab-btn-bss-tools")
                assert page.locator("#btn-bss-open-external").get_attribute("href") == "https://bss-tools.com/"

                # Paint slot 1 with gifted Buoyant Bee (default brush)
                _assert_hit_and_click(page, '#bss-hive-grid .bss-hive-slot[data-slot-index="0"]')
                assert page.locator("#bss-stat-total").text_content() == "1 / 50"
                assert "Buoyant Bee" in (page.locator("#bss-gifted-bonuses").text_content() or "")

                # Load Blue Pine 50 template
                _assert_hit_and_click(page, 'button[data-hive-template="blue_pine_50"]')
                assert page.locator("#bss-stat-total").text_content() == "50 / 50"

                # Bond & Treat Calculator: Level 10 -> 12 = 3.20M bond, 320,000 treats, 3.20B honey
                _assert_hit_and_click(page, '#bss-subtabs button[data-bss-view="bond"]')
                assert page.locator("#bss-out-bond-needed").text_content() == "3.20M"
                assert page.locator("#bss-out-treats-needed").text_content() == "320,000"
                assert page.locator("#bss-out-honey-cost").text_content() == "3.20B"

                # Blender Recipes: Purple Potion expanded raw totals
                _assert_hit_and_click(page, '#bss-subtabs button[data-bss-view="recipes"]')
                raw_text = page.locator("#bss-recipe-raw").text_content() or ""
                for mat in ("Strawberry", "Blueberry", "Gumdrops", "Royal Jelly", "Neonberry"):
                    assert mat in raw_text, f"Missing {mat} in {raw_text}"
                assert page.locator("#bss-recipe-time").text_content() == "50m"

                assert console_errors == [], console_errors
                assert page_errors == [], page_errors
            finally:
                context.close()
        finally:
            browser.close()


