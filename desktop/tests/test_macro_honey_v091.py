"""Comprehensive unit tests for feat/macro-honey (Parts 1-3).

Credits: ARX
"""

from __future__ import annotations

import base64

import cv2
import numpy as np
import pytest

from desktop.vision.capture import (
    WindowRect,
    encode_preview_data_uri,
    is_browser_or_excluded_process,
    resolve_physical_client_bounds,
    select_best_roblox_window,
)
from desktop.vision.gameplay import (
    CANONICAL_FIELDS,
    AIGatherController,
    GameplayEngine,
    MacroCycleController,
    MAX_AUTO_BUY_AMOUNT,
    detect_backpack_full_fast,
    format_shorthand_amount,
    parse_shorthand_amount,
    plan_auto_buy_treats,
    plan_field_travel_legs,
    plan_return_to_hive_legs,
    read_backpack_status,
    read_hive_screen_state,
    reconcile_bee_count,
)
from desktop.vision.overlay import TransparentOverlay


# ---------------------------------------------------------------------------
# Part 1: Capture 0x0 fixes, DPI bounds, HUD+FPS, backpack/hive reading
# ---------------------------------------------------------------------------


def test_select_best_roblox_window_rejects_helpers_and_browsers() -> None:
    zero_helper = WindowRect(
        found=True,
        hwnd=0x101,
        title="Roblox",
        process_name="RobloxPlayerBeta.exe",
        client_w=0,
        client_h=0,
        is_focused=True,
        is_minimized=False,
    )
    browser_tab = WindowRect(
        found=True,
        hwnd=0x102,
        title="Roblox - Google Chrome",
        process_name="chrome.exe",
        client_w=1920,
        client_h=1080,
        is_focused=True,
        is_minimized=False,
    )
    edge_tab = WindowRect(
        found=True,
        hwnd=0x103,
        title="Roblox Home - Microsoft Edge",
        process_name="msedge.exe",
        client_w=1920,
        client_h=1080,
        is_focused=False,
        is_minimized=False,
    )
    real_roblox = WindowRect(
        found=True,
        hwnd=0x200,
        title="Roblox",
        process_name="RobloxPlayerBeta.exe",
        client_w=1920,
        client_h=1080,
        is_focused=False,
        is_minimized=False,
    )
    assert is_browser_or_excluded_process("chrome.exe") is True
    assert is_browser_or_excluded_process("msedge.exe") is True
    assert is_browser_or_excluded_process("RobloxPlayerBeta.exe") is False

    best = select_best_roblox_window([zero_helper, browser_tab, edge_tab, real_roblox])
    assert best is not None
    assert best.hwnd == 0x200

    # UWP ApplicationFrameHost titled "Roblox" is accepted when main exe absent.
    uwp = WindowRect(
        found=True,
        hwnd=0x300,
        title="Roblox",
        process_name="ApplicationFrameHost.exe",
        client_w=1280,
        client_h=720,
        is_focused=True,
        is_minimized=False,
    )
    uwp_best = select_best_roblox_window([zero_helper, uwp])
    assert uwp_best is not None and uwp_best.hwnd == 0x300


@pytest.mark.parametrize(
    ("dpi", "expected_scale"),
    [(96, 1.0), (120, 1.25), (144, 1.5), (192, 2.0)],
)
def test_resolve_physical_client_bounds_fallbacks_and_dpi(dpi: int, expected_scale: float) -> None:
    x, y, w, h, scale, src = resolve_physical_client_bounds(
        (0, 0, 0, 0),
        dwm_rect=(10, 20, 1920, 1080),
        window_rect=(0, 0, 1940, 1100),
        monitor_rect=(0, 0, 2560, 1440),
        dpi=dpi,
    )
    assert (x, y, w, h, src) == (10, 20, 1920, 1080, "dwm_extended")
    assert scale == pytest.approx(expected_scale)

    x2, y2, w2, h2, _s2, src2 = resolve_physical_client_bounds(
        None,
        dwm_rect=(0, 0, 0, 0),
        window_rect=(5, 6, 1280, 720),
        monitor_rect=(0, 0, 1920, 1080),
        dpi=dpi,
    )
    assert (x2, y2, w2, h2, src2) == (5, 6, 1280, 720, "window")

    x3, y3, w3, h3, _s3, src3 = resolve_physical_client_bounds(
        None,
        dwm_rect=None,
        window_rect=None,
        monitor_rect=(0, 0, 3840, 2160),
        dpi=dpi,
    )
    assert (x3, y3, w3, h3, src3) == (0, 0, 3840, 2160, "monitor")


def test_overlay_defaults_hud_calibration_and_tracks_fps() -> None:
    ov = TransparentOverlay(enabled=True, force_headless=True)
    try:
        assert ov.hud_calibration is True
        rect = WindowRect(found=True, client_x=0, client_y=0, client_w=1280, client_h=720, is_focused=True)
        ov.update([], rect, hive_mode="blue", macro_phase="gather", fps=29.8, state="running")
        assert ov.last_fps == pytest.approx(29.8)
    finally:
        ov.close()

    frame = np.full((360, 640, 3), (30, 50, 30), dtype=np.uint8)
    uri = encode_preview_data_uri(frame, fps=29.8)
    assert uri.startswith("data:image/jpeg;base64,")
    raw = base64.b64decode(uri.split(",", 1)[1])
    assert len(raw) > 500


def test_read_backpack_status_bridges_white_digits_excludes_hp_and_detects_crimson() -> None:
    w, h = 1280, 720
    frame = np.full((h, w, 3), (25, 35, 25), dtype=np.uint8)
    x1, x2 = int(round(w * 0.281)), int(round(w * 0.719))
    y1, y2 = int(round(h * 0.012)), int(round(h * 0.036))
    # Draw full golden pollen bar
    cv2.rectangle(frame, (x1, y1), (x2, y2), (20, 205, 245), -1)
    # Overlay white text cutting across the bar
    cv2.putText(
        frame,
        "450,000 / 450,000",
        (x1 + 120, y2 - 4),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        2,
    )
    # Draw green health bar beneath (must be excluded)
    cv2.rectangle(frame, (x1, int(round(h * 0.052))), (x2, int(round(h * 0.078))), (70, 210, 75), -1)

    status = read_backpack_status(frame, threshold_pct=95.0)
    assert status["vision_ok"] is True
    assert status["bar_detected"] is True
    assert status["fill_pct"] >= 95.0
    assert status["is_full"] is True
    assert detect_backpack_full_fast(frame, threshold_pct=95.0) is True

    # Crimson full bar
    red_frame = frame.copy()
    cv2.rectangle(red_frame, (x1, y1), (x2, y2), (20, 25, 235), -1)
    red_status = read_backpack_status(red_frame, threshold_pct=95.0)
    assert red_status["is_red_full_bar"] is True
    assert red_status["is_full"] is True
    assert red_status["fill_pct"] == pytest.approx(100.0)


def test_read_hive_screen_state_and_reconcile_bee_count() -> None:
    w, h = 640, 360
    hive_frame = np.full((h, w, 3), (95, 95, 100), dtype=np.uint8)
    # Draw 10 amber honeycomb cells in the mid play area
    for row in range(2):
        for col in range(5):
            cx = 160 + col * 72
            cy = 120 + row * 68
            cv2.circle(hive_frame, (cx, cy), 18, (25, 190, 235), -1)

    st = read_hive_screen_state(hive_frame, configured_bee_count=45, primary_field="Pine Tree")
    assert st["vision_ok"] is True
    assert st["zone"] == "hive_hub"
    assert st["hive_visible"] is True
    assert st["detected_bee_cells"] >= 5

    # Only adjusts after confirm_streak >= 3 in hive_hub
    kept, reason1 = reconcile_bee_count(45, 30, "hive_hub", "Pine Tree", confirm_streak=2)
    assert kept == 45 and reason1 == "configured"
    adj, reason2 = reconcile_bee_count(45, 30, "hive_hub", "Pine Tree", confirm_streak=3)
    assert adj == 30 and "adjusted" in reason2


def test_handle_vision_lost_holds_zero_motion_and_rate_limits_logs() -> None:
    eng = GameplayEngine({"automation": {"field": "Pine Tree"}})
    g1 = eng.handle_vision_lost("capture_0x0", state="running", now=10.0)
    assert g1["action_step"] == "macro_vision_lost"
    assert g1["move_keys"] == []
    assert g1["tap_keys"] == []
    assert g1["click_actions"] == []
    assert g1["suppress_gather_click"] is True

    g2 = eng.handle_vision_lost("capture_0x0", state="running", now=11.0)
    assert g2["move_keys"] == []
    logs1 = eng.pop_pending_logs()
    assert len(logs1) == 1
    assert "capture_0x0" in logs1[0]

    # After 5s, emits a new rate-limited log
    eng.handle_vision_lost("capture_0x0", state="running", now=16.0)
    logs2 = eng.pop_pending_logs()
    assert len(logs2) == 1


# ---------------------------------------------------------------------------
# Part 2: Nacho-style pathing, calibration pause/resume, strict no-reset
# ---------------------------------------------------------------------------


def test_nacho_style_pine_tree_travel_and_zero_reset_all_17_fields() -> None:
    pine_legs = plan_field_travel_legs(1, "Pine Tree", effective_movespeed=28.0)
    assert len(pine_legs) == 6
    labels = [leg["label"] for leg in pine_legs]
    assert labels == [
        "step_off_hive_pad",
        "walk_to_red_cannon",
        "align_red_cannon_pad",
        "fire_red_cannon_pine_tree",
        "glide_to_pine_tree",
        "land_in_pine_tree",
    ]

    # CRITICAL INVARIANT: NEVER emit Escape, r, or Return across ALL 17 fields & ALL modes
    for field_name in CANONICAL_FIELDS:
        for mode in ("cannon", "walk", "reset"):
            ret_legs = plan_return_to_hive_legs(field_name, hive_slot=2, mode=mode, effective_movespeed=28.0)
            assert len(ret_legs) >= 4
            assert ret_legs[0]["label"].startswith("walk_straight_back_from_")
            assert any(leg["label"] == "turn_around_180" for leg in ret_legs)
            if mode in ("cannon", "reset"):
                assert any(leg["label"] == "use_cannon_return_to_hive" for leg in ret_legs)
            for leg in ret_legs:
                assert leg["mode"] != "reset"
                for tap in leg["tap_keys"]:
                    assert tap["key"] not in ("Escape", "r", "Return"), f"Reset key emitted for {field_name} ({mode})"


def test_macro_pause_suspends_in_place_and_resumes_without_restarting_calibration() -> None:
    ai = AIGatherController()
    ai.update_from_config({"automation": {"auto_sprinkler": False, "auto_convert_bag": True}})
    mc = MacroCycleController(ai)
    mc.update_from_config({"automation": {"gather_secs": 5, "convert_return_mode": "cannon"}})

    field_frame = np.full((360, 640, 3), (45, 165, 50), dtype=np.uint8)
    mc.step(field_frame, [], state="running", bag_fill_pct=10.0, primary_field="Pine Tree", now=10.0)
    assert mc.phase == "gather"

    # Gather for 2.5s then Alt-Tab (paused_focus_loss) for 20s
    mc.step(field_frame, [], state="running", bag_fill_pct=20.0, primary_field="Pine Tree", now=12.5)
    assert mc._gather_elapsed_sec == pytest.approx(2.5)

    g_pause = mc.step(field_frame, [], state="paused_focus_loss", bag_fill_pct=20.0, primary_field="Pine Tree", now=13.0)
    assert g_pause["macro_phase"] == "gather"
    assert g_pause["suppress_gather_click"] is True

    # Resume at t=33.0: elapsed counts running time 10.0..13.0 (~3.0s), excluding the 20s pause!
    g_resume = mc.step(field_frame, [], state="running", bag_fill_pct=20.0, primary_field="Pine Tree", now=33.0)
    assert g_resume["macro_phase"] == "gather"
    assert mc._gather_elapsed_sec == pytest.approx(3.0, abs=0.1)


# ---------------------------------------------------------------------------
# Part 3: Seconds timer (default 5s) and trillion shorthand parser matrix
# ---------------------------------------------------------------------------


def test_gather_secs_default_5s_and_legacy_gather_mins_migration() -> None:
    ai = AIGatherController()
    ai.update_from_config({"automation": {"auto_sprinkler": False, "auto_convert_bag": True}})
    mc = MacroCycleController(ai)
    assert mc.gather_secs == 5
    assert mc.convert_return_mode == "cannon"

    field_frame = np.full((360, 640, 3), (45, 165, 50), dtype=np.uint8)
    mc.step(field_frame, [], state="running", bag_fill_pct=10.0, primary_field="Pine Tree", now=0.0)
    assert mc.phase == "gather"
    # At 4.9s still gathering
    mc.step(field_frame, [], state="running", bag_fill_pct=10.0, primary_field="Pine Tree", now=4.9)
    assert mc.phase == "gather"
    # At 5.0s triggers no-reset cannon return!
    g_ret = mc.step(field_frame, [], state="running", bag_fill_pct=10.0, primary_field="Pine Tree", now=5.0)
    assert g_ret["macro_phase"] == "return_to_hive"

    # Legacy gather_mins migrates cleanly when gather_secs is omitted
    mc2 = MacroCycleController(AIGatherController())
    mc2.update_from_config({"automation": {"gather_mins": 2}})
    assert mc2.gather_secs == 120


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1", 1),
        ("1k", 1_000),
        ("1.25M", 1_250_000),
        ("2.5B", 2_500_000_000),
        ("1T", 1_000_000_000_000),
        ("1t", 1_000_000_000_000),
        ("25.5T", 25_500_000_000_000),
        ("100T", 100_000_000_000_000),
        ("1,000T", 1_000_000_000_000_000),
        ("1Qa", 1_000_000_000_000_000),
        ("1,250,000", 1_250_000),
        ("1_000_000", 1_000_000),
        ("1e12", 1_000_000_000_000),
        ("+500k", 500_000),
    ],
)
def test_parse_shorthand_amount_valid(raw: str, expected: int) -> None:
    assert parse_shorthand_amount(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        None,
        True,
        False,
        0,
        -1,
        "-5T",
        "0.5",
        "1.2345k",
        "NaN",
        "Inf",
        "1,000.5T",
        "1001T",
        "2Qa",
        "abc",
        "1.2.3M",
        "12x",
        "1,2",
    ],
)
def test_parse_shorthand_amount_invalid(raw: object) -> None:
    with pytest.raises(ValueError):
        parse_shorthand_amount(raw)


def test_plan_auto_buy_treats_trillion_scale() -> None:
    p1 = plan_auto_buy_treats("1T", walk_from_hive=False, feed_after=False)
    assert p1["ok"] is True
    assert p1["amount"] == 1_000_000_000_000
    assert p1["amount_formatted"] == "1T"
    assert p1["total_honey_cost"] == 10_000_000_000_000_000
    assert len(p1["tap_keys"]) == 14  # 13 digits + Escape
    assert p1["tap_keys"][-1]["key"] == "Escape"

    p2 = plan_auto_buy_treats("25.5T", walk_from_hive=False, feed_after=False)
    assert p2["ok"] is True
    assert p2["amount"] == 25_500_000_000_000
    assert p2["amount_formatted"] == "25.5T"
    assert format_shorthand_amount(MAX_AUTO_BUY_AMOUNT) == "1Qa"
