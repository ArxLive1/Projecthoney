"""Tests for v0.8.2-alpha screen-aware Revolution Macro cycle, sprinkler CV, overlay, and treats.

Credits: ARX
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from desktop.vision import __version__
from desktop.vision.capture import SyntheticRobloxCapture, WindowRect
from desktop.vision.detector import VisionDetector, compute_auto_screen_profile
from desktop.vision.gameplay import (
    AIGatherController,
    GameplayEngine,
    MacroCycleController,
    build_vision_health,
    detect_screen_location,
    detect_sprinkler_state,
    plan_auto_buy_treats,
    plan_field_travel_legs,
    plan_return_to_hive_legs,
)
from desktop.vision.overlay import _CLEARTYPE_QUALITY, TransparentOverlay, _Win32GDIOverlay
from desktop.vision.worker import VisionWorker


def _make_blank_frame(bgr: tuple[int, int, int] = (20, 20, 20), w: int = 640, h: int = 360) -> np.ndarray:
    return np.full((h, w, 3), bgr, dtype=np.uint8)


def _draw_e_prompt(frame: np.ndarray, bgr: tuple[int, int, int]) -> np.ndarray:
    out = frame.copy()
    h, w = out.shape[:2]
    cv2.rectangle(out, (int(w * 0.40), int(h * 0.08)), (int(w * 0.60), int(h * 0.19)), bgr, -1)
    cv2.rectangle(out, (int(w * 0.41), int(h * 0.10)), (int(w * 0.44), int(h * 0.17)), (248, 248, 248), -1)
    return out


def _make_field_frame(
    *,
    turf_bgr: tuple[int, int, int] = (45, 165, 50),
    flower_bgr: tuple[int, int, int] | None = (240, 120, 35),
    left_only: bool = False,
    water_mist: bool = False,
    hotbar_bgr: tuple[int, int, int] | None = None,
    slot: int = 1,
) -> np.ndarray:
    w, h = 640, 360
    frame = _make_blank_frame((35, 35, 35), w, h)
    # Fill field play area (x: 0.06..0.94, y: 0.14..0.88)
    fx1, fy1, fx2, fy2 = int(w * 0.06), int(h * 0.14), int(w * 0.94), int(h * 0.88)
    cv2.rectangle(frame, (fx1, fy1), (fx2, fy2), turf_bgr, -1)

    if flower_bgr is not None:
        max_x = (fx1 + fx2) // 2 - 12 if left_only else fx2 - 12
        for y in range(fy1 + 18, fy2 - 18, 28):
            for x in range(fx1 + 18, max_x, 30):
                cv2.circle(frame, (x, y), 7, flower_bgr, -1)

    if water_mist:
        cx, cy = (fx1 + fx2) // 2, fy1 + int((fy2 - fy1) * 0.68)
        cv2.ellipse(frame, (cx, cy), (38, 16), 0, 190, 350, (245, 240, 110), 4)
        cv2.circle(frame, (cx - 24, cy - 10), 5, (250, 245, 235), -1)
        cv2.circle(frame, (cx + 24, cy - 10), 5, (250, 245, 235), -1)

    if hotbar_bgr is not None:
        hx1, hy1, hx2, hy2 = int(w * 0.25), int(h * 0.89), int(w * 0.75), int(h * 0.99)
        cv2.rectangle(frame, (hx1, hy1), (hx2, hy2), (26, 30, 36), -1)
        slot_count = 6 if slot <= 6 else 7
        slot_w = (hx2 - hx1 - 14) // slot_count
        sx1 = hx1 + 7 + (slot - 1) * slot_w + 5
        sx2 = hx1 + 7 + slot * slot_w - 6
        cv2.rectangle(frame, (sx1, hy1 + 6), (sx2, hy2 - 6), hotbar_bgr, -1)

    return frame


def test_version_bumped_to_082_alpha() -> None:
    assert __version__ == "0.10.0-alpha"


def test_detect_screen_location_prompts_zones_balance_and_edge_cases() -> None:
    # None, tiny, and black frames return safe unknown defaults
    for bad in (None, np.zeros((20, 20, 3), dtype=np.uint8), np.zeros((360, 640, 3), dtype=np.uint8)):
        res = detect_screen_location(bad)
        assert res["zone"] == "unknown"
        assert res["e_prompt_kind"] == "none"
        assert res["e_prompt_visible"] is False
        assert res["field_turf_score"] == 0.0
        assert res["flower_balance"] == {"left": 0.0, "right": 0.0, "top": 0.0, "bottom": 0.0}

    # Synthetic capture must NOT falsely trigger [E] prompt on top HP bar
    cap = SyntheticRobloxCapture(width=640, height=360)
    synth, _ = cap.capture()
    sres = detect_screen_location(synth)
    assert sres["e_prompt_visible"] is False
    assert sres["e_prompt_kind"] == "none"
    assert sres["zone"] == "unknown"

    # All 4 [E] prompt kinds
    for kind, bgr in (
        ("make_honey", (25, 205, 250)),  # amber/gold
        ("claim_hive", (60, 215, 75)),   # emerald
        ("cannon", (30, 35, 240)),       # red
        ("shop", (240, 125, 30)),        # blue
    ):
        prompt_frame = _draw_e_prompt(_make_blank_frame((85, 85, 88)), bgr)
        pres = detect_screen_location(prompt_frame)
        assert pres["e_prompt_visible"] is True, kind
        assert pres["e_prompt_kind"] == kind, kind
        assert pres["zone"] == "hive_hub", kind

    # Hive hub slate/wood floor without prompt
    hub_res = detect_screen_location(_make_blank_frame((95, 95, 100)))
    assert hub_res["zone"] == "hive_hub"
    assert hub_res["e_prompt_visible"] is False

    # Balanced in-field frame
    bal_frame = _make_field_frame(left_only=False)
    bres = detect_screen_location(bal_frame, primary_field="Pine Tree")
    assert bres["zone"] == "in_field"
    assert bres["field_turf_score"] >= 0.5
    assert abs(bres["flower_balance"]["left"] - bres["flower_balance"]["right"]) < 0.15

    # Left-heavy unbalanced field frame
    unbal_frame = _make_field_frame(left_only=True)
    ures = detect_screen_location(unbal_frame, primary_field="Pine Tree")
    assert ures["zone"] == "in_field"
    assert ures["flower_balance"]["left"] > 0.85
    assert ures["flower_balance"]["right"] < 0.15


@pytest.mark.parametrize(
    ("tier", "bgr", "expected_count"),
    [
        ("supreme", (235, 235, 50), 1),
        ("diamond", (245, 110, 20), 4),
        ("golden", (25, 215, 245), 3),
        ("silver", (215, 215, 220), 2),
        ("basic", (60, 125, 205), 1),
    ],
)
def test_detect_sprinkler_state_all_five_tiers(
    tier: str, bgr: tuple[int, int, int], expected_count: int
) -> None:
    frame = _make_field_frame(hotbar_bgr=bgr, slot=1, water_mist=False)
    res = detect_sprinkler_state(frame, sprinkler_slot=1, configured_type="auto")
    assert res["detected_in_hotbar"] is True
    assert res["sprinkler_type"] == tier
    assert res["required_count"] == expected_count
    assert res["sprinkler_active_in_field"] is False
    assert res["slot"] == 1


def test_detect_sprinkler_state_override_and_water_mist() -> None:
    # Golden icon in hotbar overridden to explicit diamond -> count=4
    frame = _make_field_frame(hotbar_bgr=(25, 215, 245), slot=2, water_mist=True)
    res = detect_sprinkler_state(frame, sprinkler_slot=2, configured_type="diamond")
    assert res["detected_in_hotbar"] is True
    assert res["sprinkler_type"] == "diamond"
    assert res["required_count"] == 4
    assert res["sprinkler_active_in_field"] is True
    assert res["slot"] == 2

    # Slot 7 safe check & black frame explicit override
    black_override = detect_sprinkler_state(None, sprinkler_slot=7, configured_type="golden")
    assert black_override["detected_in_hotbar"] is False
    assert black_override["sprinkler_type"] == "golden"
    assert black_override["required_count"] == 3
    assert black_override["sprinkler_active_in_field"] is False
    assert black_override["slot"] == 7

    # Synthetic frame should not falsely report hotbar sprinkler or field mist
    synth, _ = SyntheticRobloxCapture(width=640, height=360).capture()
    sres = detect_sprinkler_state(synth, sprinkler_slot=1, configured_type="auto")
    assert sres["detected_in_hotbar"] is False
    assert sres["sprinkler_active_in_field"] is False


def test_plan_field_travel_legs_ground_and_cannon_glide() -> None:
    for ground_field in ("Mushroom", "Blue Flower", "Sunflower", "Dandelion", "Clover"):
        legs = plan_field_travel_legs(hive_slot=2, target_field=ground_field, effective_movespeed=28.0)
        assert len(legs) >= 3
        assert all(leg["mode"] == "walk" for leg in legs)
        assert legs[0]["move_keys"] == ["w"]

    # Cannon-glide scaling across hive_slot 1 vs 6 and speed 28 vs 56
    pine_s1 = plan_field_travel_legs(1, "Pine Tree", effective_movespeed=28.0)
    pine_s6 = plan_field_travel_legs(6, "Pine Tree", effective_movespeed=28.0)
    pine_fast = plan_field_travel_legs(6, "Pine Tree", effective_movespeed=56.0)
    assert any(leg["mode"] == "cannon" and {"key": "e", "ms": 90} in leg["tap_keys"] for leg in pine_s1)
    assert any(
        leg["mode"] == "glide" and len(leg["tap_keys"]) == 2 and leg["tap_keys"][0]["key"] == "Space"
        for leg in pine_s1
    )
    cannon_s1 = next(leg for leg in pine_s1 if leg["label"] == "walk_to_red_cannon")
    cannon_s6 = next(leg for leg in pine_s6 if leg["label"] == "walk_to_red_cannon")
    cannon_fast = next(leg for leg in pine_fast if leg["label"] == "walk_to_red_cannon")
    assert cannon_s1["duration_sec"] == pytest.approx(1.62, abs=0.01)
    assert cannon_s6["duration_sec"] == pytest.approx(4.22, abs=0.01)
    assert cannon_fast["duration_sec"] == pytest.approx(cannon_s6["duration_sec"] * 0.5, abs=0.02)

    pepper_legs = plan_field_travel_legs(3, "Pepper", effective_movespeed=28.0)
    glide_pepper = next(leg for leg in pepper_legs if leg["mode"] == "glide")
    assert "d" in glide_pepper["move_keys"]


def test_plan_return_to_hive_legs_reset_and_walk() -> None:
    coerced_legs = plan_return_to_hive_legs("Pine Tree", hive_slot=2, mode="reset", effective_movespeed=28.0)
    assert all(t["key"] not in ("Escape", "r", "Return") for leg in coerced_legs for t in leg["tap_keys"])
    assert any(leg["label"] == "walk_straight_back_from_pine_tree" for leg in coerced_legs)
    assert any(leg["label"] == "turn_around_180" and leg["mode"] == "turn" for leg in coerced_legs)
    assert any(leg["label"] == "use_cannon_return_to_hive" and leg["mode"] == "cannon" for leg in coerced_legs)

    walk_west = plan_return_to_hive_legs("Pine Tree", hive_slot=1, mode="walk", effective_movespeed=28.0)
    walk_east = plan_return_to_hive_legs("Pepper", hive_slot=6, mode="walk", effective_movespeed=28.0)
    assert all(t["key"] not in ("Escape", "r", "Return") for leg in walk_west + walk_east for t in leg["tap_keys"])
    assert any(leg["move_keys"] == ["d"] and leg["label"] == "return_east_to_hive_row" for leg in walk_west)
    assert any(leg["move_keys"] == ["a"] and leg["label"] == "return_west_to_hive_row" for leg in walk_east)
    assert any(leg["label"].startswith("scan_hive_pad") for leg in walk_west)


def test_macro_cycle_full_six_stage_loop_and_suppress_gating() -> None:
    ai = AIGatherController()
    ai.update_from_config(
        {
            "automation": {
                "hive_color": "blue",
                "auto_sprinkler": True,
                "sprinkler_slot": 1,
                "auto_convert_bag": True,
                "backpack_convert_pct": 95,
            }
        }
    )
    mc = MacroCycleController(ai)
    mc.update_from_config(
        {
            "automation": {
                "hive_slot": 1,
                "convert_return_mode": "reset",
                "gather_secs": 5,
                "sprinkler_type": "supreme",
            }
        }
    )
    assert mc.convert_return_mode == "cannon"

    hub_frame = _make_blank_frame((95, 95, 100))
    field_mist = _make_field_frame(water_mist=True, hotbar_bgr=(235, 235, 50), slot=1)
    honey_prompt = _draw_e_prompt(_make_blank_frame((95, 95, 100)), (25, 205, 250))

    # 1. Start at hive_hub -> orient transitions immediately to travel_to_field (clicks suppressed!)
    g = mc.step(hub_frame, [], state="running", bag_fill_pct=10.0, primary_field="Mushroom", now=0.0)
    assert g["macro_phase"] == "travel_to_field"
    assert g["player_zone"] == "hive_hub"
    assert g["suppress_gather_click"] is True

    # 2. Early arrival into field after min_launch (0.8s for Mushroom) + 2 consecutive in_field frames
    mc.step(field_mist, [], state="running", bag_fill_pct=15.0, primary_field="Mushroom", now=1.0)
    mc.step(field_mist, [], state="running", bag_fill_pct=15.0, primary_field="Mushroom", now=1.2)
    assert mc.phase == "place_sprinkler"

    # 3. Place sprinkler (supreme -> 1 tap) -> enters gather
    g_sp = mc.step(field_mist, [], state="running", bag_fill_pct=15.0, primary_field="Mushroom", now=1.4)
    assert g_sp["macro_phase"] == "place_sprinkler"
    assert g_sp["suppress_gather_click"] is False
    assert {"key": "Space", "ms": 70} in g_sp["tap_keys"]
    assert {"key": "1", "ms": 60} in g_sp["tap_keys"]
    assert mc.phase == "gather"

    # 4. Gather active seeking & clicks enabled
    det = [{"label": "pop_star_bubble", "confidence": 0.9, "nx": 0.75, "ny": 0.48, "nw": 0.05, "nh": 0.05}]
    g_g = mc.step(field_mist, det, state="running", bag_fill_pct=40.0, primary_field="Mushroom", now=2.0)
    assert g_g["macro_phase"] == "gather"
    assert g_g["suppress_gather_click"] is False
    assert g_g["locked_label"] == "pop_star_bubble"

    # 5. Bag full triggers no-reset return_to_hive (clicks suppressed!)
    g_ret0 = mc.step(field_mist, [], state="running", bag_fill_pct=96.0, primary_field="Mushroom", now=3.0)
    assert g_ret0["macro_phase"] == "return_to_hive"
    assert g_ret0["suppress_gather_click"] is True

    # Straight-back return sequence NEVER emits Escape/r/Return
    g_ret1 = mc.step(field_mist, [], state="running", bag_fill_pct=96.0, primary_field="Mushroom", now=3.2)
    assert g_ret1["action_step"] == "macro_return:walk_straight_back_from_mushroom"
    assert g_ret1["move_keys"] == ["s"]
    assert all(t["key"] not in ("Escape", "r", "Return") for t in g_ret1["tap_keys"])

    # Seeing [E] make_honey prompt jumps straight to make_honey
    g_mh0 = mc.step(honey_prompt, [], state="running", bag_fill_pct=96.0, primary_field="Mushroom", now=4.0)
    assert g_mh0["macro_phase"] == "make_honey"
    assert g_mh0["suppress_gather_click"] is True

    g_mh1 = mc.step(honey_prompt, [], state="running", bag_fill_pct=50.0, primary_field="Mushroom", now=5.0)
    assert {"key": "e", "ms": 80} in g_mh1["tap_keys"]

    # Bag <= 2% after >= 6s starts 4s linger, then loops back to travel_to_field
    g_mh2 = mc.step(honey_prompt, [], state="running", bag_fill_pct=0.0, primary_field="Mushroom", now=11.0)
    assert g_mh2["action_step"] == "macro_make_honey:linger"
    assert mc.phase == "make_honey"
    g_mh3 = mc.step(honey_prompt, [], state="running", bag_fill_pct=0.0, primary_field="Mushroom", now=15.5)
    assert g_mh3["macro_phase"] == "make_honey"
    assert mc.phase == "travel_to_field"


def test_macro_border_nudge_sprinkler_replace_diamond_and_unknown_fallback() -> None:
    # Unbalanced left-only field nudges player left during sweep + diamond places 4 spaced sprinklers
    ai = AIGatherController()
    ai.update_from_config({"automation": {"auto_sprinkler": True, "sprinkler_slot": 1, "auto_convert_bag": True}})
    mc = MacroCycleController(ai)
    mc.update_from_config({"automation": {"sprinkler_type": "diamond", "gather_secs": 120}})

    left_field_no_mist = _make_field_frame(left_only=True, water_mist=False, hotbar_bgr=(245, 110, 20), slot=1)
    t = 10.0
    taps_seen = 0
    for _ in range(10):
        g = mc.step(left_field_no_mist, [], state="running", bag_fill_pct=10.0, now=t)
        if g["macro_phase"] == "place_sprinkler" and any(tk["key"] == "1" for tk in g["tap_keys"]):
            taps_seen += 1
        t += 0.35
    assert taps_seen == 4
    assert mc.phase == "gather"

    # Border containment nudge pushes left toward rich flowers
    g_nudge = mc.step(left_field_no_mist, [], state="running", bag_fill_pct=10.0, now=t)
    assert g_nudge["macro_phase"] == "gather"
    assert g_nudge["action_step"] == "macro_border_nudge"
    assert "a" in g_nudge["move_keys"]

    # After 45s with live non-black frame showing no mist, re-enters place_sprinkler
    g_recheck = mc.step(left_field_no_mist, [], state="running", bag_fill_pct=10.0, now=t + 46.0)
    assert g_recheck["macro_phase"] == "place_sprinkler"
    assert g_recheck["action_step"] == "macro_place_sprinkler:replace"

    # Unknown/synthetic frame fallback goes directly to gather (no travel stall)
    ai2 = AIGatherController()
    ai2.update_from_config({"automation": {"auto_sprinkler": False}})
    mc2 = MacroCycleController(ai2)
    synth, _ = SyntheticRobloxCapture(width=640, height=360).capture()
    g_unk = mc2.step(synth, [], state="running", bag_fill_pct=0.0, now=1.0)
    assert g_unk["macro_phase"] == "gather"
    assert g_unk["player_zone"] == "unknown"


def test_auto_buy_treats_plan_and_one_shot_execution() -> None:
    bad = plan_auto_buy_treats(0)
    assert bad["ok"] is False
    over = plan_auto_buy_treats(1_000_000_000_000_001)
    assert over["ok"] is False

    trillion = plan_auto_buy_treats("1T", walk_from_hive=False, feed_after=False)
    assert trillion["ok"] is True
    assert trillion["amount"] == 1_000_000_000_000
    assert trillion["total_honey_cost"] == 1_000_000_000_000 * 10_000

    big = plan_auto_buy_treats(137500, walk_from_hive=False, feed_after=False)
    assert big["ok"] is True
    assert big["total_honey_cost"] == 137500 * 10000
    assert [t["key"] for t in big["tap_keys"]] == ["1", "3", "7", "5", "0", "0", "Escape"]
    assert big["travel_legs"] == []

    eng = GameplayEngine({"automation": {"hive_slot": 2, "auto_sprinkler": False}})
    res = eng.handle_action(
        "buy_treats",
        {"amount": 2500, "walk_from_hive": True, "feed_after": True, "run_now": True},
    )
    assert res["ok"] is True
    plan = res["result"]
    assert plan["queued"] is True
    assert plan["amount"] == 2500
    assert plan["total_honey_cost"] == 25_000_000
    assert len(plan["travel_legs"]) == 3
    assert len(plan["click_actions"]) == 2
    for click in plan["click_actions"]:
        assert {"nx", "ny", "button", "count"} <= set(click.keys())
        assert 0.0 <= click["nx"] <= 1.0 and 0.0 <= click["ny"] <= 1.0
    assert [t["key"] for t in plan["tap_keys"]] == ["2", "5", "0", "0", "Escape"]
    assert plan["feed_plan"] is not None
    assert plan["feed_plan"]["amount"] == 2500
    assert plan["feed_plan"]["close_bee_menu"] is True

    # Alias plan_auto_buy_treats works too
    alias = eng.handle_action("plan_auto_buy_treats", {"amount": 50000, "walk_from_hive": False})
    assert alias["ok"] is True and alias["result"]["total_honey_cost"] == 500_000_000

    # Re-queue 2500 and step through travel -> interact -> done confirming ONE-SHOT clicks
    eng.handle_action("buy_treats", {"amount": 2500, "walk_from_hive": True, "feed_after": True, "run_now": True})
    blank = _make_blank_frame((95, 95, 100))
    t = 0.0
    emitted_clicks: list[list[dict[str, Any]]] = []
    for _ in range(12):
        eng.process_frame(blank, detections=[], state="running", now=t, force=True)
        clicks = eng.last_ai_guidance["click_actions"]
        if clicks:
            emitted_clicks.append(clicks)
        t += 1.6
    assert len(emitted_clicks) == 1
    assert len(emitted_clicks[0]) == 2
    assert eng.snapshot()["macro_cycle"]["buy_treats_plan"]["amount"] == 2500


def test_worker_one_shot_clicks_health_fields_and_overlay_cleartype(tmp_path: Path) -> None:
    # Overlay ClearType font + macro_phase badge support
    assert _CLEARTYPE_QUALITY == 5
    create_src = inspect.getsource(_Win32GDIOverlay._create_window)
    assert "_CLEARTYPE_QUALITY" in create_src
    assert "Segoe UI" in create_src
    render_src = inspect.getsource(_Win32GDIOverlay._render_impl)
    assert "PROJECTHONEY · {hive_tag} · {phase_tag}" in render_src

    ov = TransparentOverlay(enabled=True, force_headless=True)
    rect = WindowRect(found=True, client_x=0, client_y=0, client_w=640, client_h=360, is_focused=True)
    ov.update([], rect, hive_mode="blue", macro_phase="gather", state="running")
    assert ov.macro_phase == "gather"
    ov.close()

    # build_vision_health includes new macro fields
    vh = build_vision_health(macro_phase="gather", player_zone="in_field", sprinkler_detected=True)
    assert vh["macro_phase"] == "gather"
    assert vh["player_zone"] == "in_field"
    assert vh["sprinkler_detected"] is True

    # Worker payload consumes click_actions once and exposes macro_cycle + health fields
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        json.dumps({"vision": {"capture_source": "synthetic"}, "automation": {"pattern": "ai_gather"}}),
        encoding="utf-8",
    )
    worker = VisionWorker(
        ws_url="ws://127.0.0.1:1/ws/vision",
        config_path=cfg_path,
        source_override="synthetic",
        no_overlay=True,
    )
    try:
        worker.gameplay.last_ai_guidance["click_actions"] = [
            {"nx": 0.5, "ny": 0.52, "button": "left", "count": 1}
        ]
        worker.gameplay.last_ai_guidance["macro_phase"] = "buy_treats"
        worker.gameplay.last_ai_guidance["player_zone"] = "hive_hub"
        worker.gameplay.last_ai_guidance["sprinkler_detected"] = True

        p1 = worker._build_detections_payload(rect=rect, objects=[], fps=30.0, infer_ms=1.0)
        assert len(p1["ai_guidance"]["click_actions"]) == 1
        assert p1["vision_health"]["macro_phase"] == "buy_treats"
        assert p1["vision_health"]["player_zone"] == "hive_hub"
        assert p1["vision_health"]["sprinkler_detected"] is True
        assert "auto-scale" in p1["vision_health"]["screen_profile"]
        assert "macro_cycle" in p1["gameplay"]

        p2 = worker._build_detections_payload(rect=rect, objects=[], fps=30.0, infer_ms=1.0)
        assert p2["ai_guidance"]["click_actions"] == []
    finally:
        worker.close()


@pytest.mark.parametrize(
    ("w", "h", "dpi", "expected_scale", "expected_res", "expected_kernel", "expected_label"),
    [
        (1366, 768, 96, 1.0, 0.7111, 3, "1366x768@100% (auto-scale 0.71x)"),
        (1920, 1080, 96, 1.0, 1.0, 3, "1920x1080@100% (auto-scale 1.00x)"),
        (2560, 1440, 120, 1.25, 1.3333, 5, "2560x1440@125% (auto-scale 1.33x)"),
        (3840, 2160, 192, 2.0, 2.0, 7, "3840x2160@200% (auto-scale 2.00x)"),
    ],
)
def test_compute_auto_screen_profile_matrix(
    w: int,
    h: int,
    dpi: int,
    expected_scale: float,
    expected_res: float,
    expected_kernel: int,
    expected_label: str,
) -> None:
    prof = compute_auto_screen_profile(w, h, dpi=dpi)
    assert prof["width"] == w
    assert prof["height"] == h
    assert prof["dpi"] == dpi
    assert prof["scale_factor"] == pytest.approx(expected_scale)
    assert prof["res_scale"] == pytest.approx(expected_res, abs=0.001)
    assert prof["area_scale"] == pytest.approx(expected_res * expected_res, abs=0.002)
    assert prof["kernel_size"] == expected_kernel
    assert prof["kernel_size"] % 2 == 1
    assert prof["label"] == expected_label


def test_detector_auto_scaling_and_worker_screen_profile(tmp_path: Path) -> None:
    # Verify VisionDetector scales HSV profile thresholds on 1440p and 4K
    vd = VisionDetector(model_path=tmp_path / "missing.onnx", config_dir=tmp_path, mode="hybrid_cv")
    assert vd.onnx_loaded is False

    frame_4k = np.full((2160, 3840, 3), (28, 42, 26), dtype=np.uint8)
    # Draw a small 18x18 px yellow blob (324 px) that would pass at 640x360 (>120)
    # but MUST be rejected at 4K where scaled min_area is ~2370 px.
    cv2.rectangle(frame_4k, (1000, 1000), (1018, 1018), (0, 235, 255), -1)
    assert vd.detect(frame_4k, dpi=192, track=False) == []
    assert vd.last_screen_profile["label"] == "3840x2160@200% (auto-scale 2.00x)"
    assert vd.cv_detector.last_screen_profile["kernel_size"] == 7

    # Draw a full-size 4K token (70x70 = 4900 px) -> detected cleanly!
    cv2.circle(frame_4k, (1600, 1000), 35, (0, 235, 255), -1)
    dets = vd.detect(frame_4k, dpi=192, track=False)
    assert any(d.label == "token_link" for d in dets)

    # build_vision_health includes screen_profile
    vh = build_vision_health(screen_profile="2560x1440@125% (auto-scale 1.33x)")
    assert vh["screen_profile"] == "2560x1440@125% (auto-scale 1.33x)"

    # Worker reports screen_profile based on captured WindowRect + DPI
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        json.dumps({"vision": {"capture_source": "synthetic", "overlay_enabled": True}}),
        encoding="utf-8",
    )
    worker = VisionWorker(
        ws_url="ws://127.0.0.1:1/ws/vision",
        config_path=cfg_path,
        source_override="synthetic",
        no_overlay=False,
    )
    try:
        rect_1440 = WindowRect(
            found=True, client_x=0, client_y=0, client_w=2560, client_h=1440, dpi=120, is_focused=True
        )
        worker._last_rect = rect_1440
        p = worker._build_detections_payload(rect=rect_1440, objects=[], fps=30.0, infer_ms=1.0)
        assert p["vision_health"]["screen_profile"] == "2560x1440@125% (auto-scale 1.33x)"
    finally:
        worker.close()


def test_worker_keeps_overlay_visible_when_idle_and_focused(tmp_path: Path) -> None:
    import asyncio  # noqa: PLC0415

    from desktop.vision.detector import Detection  # noqa: PLC0415

    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        json.dumps({"vision": {"capture_source": "synthetic", "overlay_enabled": True}}),
        encoding="utf-8",
    )
    worker = VisionWorker(
        ws_url="ws://127.0.0.1:1/ws/vision",
        config_path=cfg_path,
        source_override="synthetic",
        no_overlay=False,
    )
    try:
        rect = WindowRect(found=True, client_x=0, client_y=0, client_w=1280, client_h=720, is_focused=True)
        worker._last_rect = rect
        worker.overlay.update(
            [Detection("token_link", 0.9, 0.2, 0.2, 0.1, 0.1, 100, 100, 40, 40)],
            rect,
            state="running",
        )
        assert len(worker.overlay.last_drawn) == 1

        class _FakeWS:
            def __init__(self, msgs: list[str]) -> None:
                self._msgs = msgs

            def __aiter__(self):
                return self

            async def __anext__(self) -> str:
                if not self._msgs:
                    raise StopAsyncIteration
                return self._msgs.pop(0)

            async def send(self, _text: str) -> None:
                pass

        # Idle while Roblox focused keeps overlay intact.
        asyncio.run(
            worker._listener_loop(
                _FakeWS(
                    [
                        json.dumps({"type": "state_update", "state": "idle", "emergency_stopped": False}),
                        json.dumps({"type": "shutdown"}),
                    ]
                )
            )
        )
        assert len(worker.overlay.last_drawn) == 1

        # Emergency stop clears immediately even while focused.
        worker.stop_event.clear()
        asyncio.run(
            worker._listener_loop(
                _FakeWS(
                    [
                        json.dumps({"type": "state_update", "state": "emergency_stopped", "emergency_stopped": True}),
                        json.dumps({"type": "shutdown"}),
                    ]
                )
            )
        )
        assert worker.overlay.last_drawn == []
    finally:
        worker.close()

