"""Comprehensive tests for BSS Phases 1–3 gameplay engine, guards, models, and worker IPC.

Credits: ARX
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from desktop.vision.capture import (
    RobloxWindowCapture,
    SyntheticRobloxCapture,
    WindowRect,
    matches_process_session,
    mss_available,
)
from desktop.vision.detector import inspect_onnx_models
from desktop.vision.gameplay import (
    BEESMAS_STATIONS,
    BLOOM_SHAKER_COOLDOWN_SEC,
    BUILTIN_PRESET_IDS,
    CANONICAL_FIELDS,
    CANONICAL_PLANTERS,
    DISPENSERS,
    GATHER_PATTERNS,
    HIVE_PRESETS,
    NECTAR_TYPES,
    PINNED_HUD_BAG_GUARD,
    QUEST_GIVERS,
    VALID_TASKS,
    BeesmasTracker,
    GameplayEngine,
    PlanterTracker,
    QuestTracker,
    compile_custom_dsl,
    compile_gather_pattern,
    detect_buff_bar,
    evaluate_auto_jelly,
    evaluate_utility_curve,
    inspect_ui_guards,
    plan_auto_feed,
    plan_field_route,
    sanitize_task_priority,
    score_detections,
    solve_memory_match,
)
from desktop.vision.worker import VisionWorker

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def test_presets_and_zero_vic_hop_sanitization() -> None:
    assert set(BUILTIN_PRESET_IDS) == {
        "blue_pine_meta",
        "red_scorch_precise",
        "white_gummy_vector",
        "mixed_progression",
    }
    assert set(HIVE_PRESETS.keys()) == set(BUILTIN_PRESET_IDS)
    for pid, preset in HIVE_PRESETS.items():
        assert preset["pattern"] in (*GATHER_PATTERNS, "ai_gather"), pid
        assert preset["field"] in CANONICAL_FIELDS, pid
        assert "vic" not in json.dumps(preset).lower()

    cleaned = sanitize_task_priority(
        ["vic_hop", "planters", "vichop", "Vic Hop", "beesmas", "planters", "bogus", "gather"]
    )
    assert cleaned == ["planters", "beesmas", "gather"]
    assert sanitize_task_priority(["vic_hop", "vichop"]) == list(VALID_TASKS)
    assert sanitize_task_priority([]) == list(VALID_TASKS)

    import ast as _ast  # noqa: PLC0415

    src = (REPO_ROOT / "desktop" / "vision" / "gameplay.py").read_text(encoding="utf-8")
    tree = _ast.parse(src)
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Import):
            assert all(not alias.name.startswith("revmacro") for alias in node.names)
        elif isinstance(node, _ast.ImportFrom):
            assert not (node.module or "").startswith("revmacro")
    # Only the removal filter constant references the legacy task tokens.
    non_filter_lines = [
        line for line in src.splitlines() if "_REMOVED_TASK_TOKENS" not in line
    ]
    joined = "\n".join(non_filter_lines).lower()
    assert "vic hop" not in joined
    assert "vichop" not in joined
    assert "vic_hop" not in joined


def test_utility_curve_modes_and_clamping() -> None:
    pts = [(0.0, 1.0), (0.5, 0.5), (1.0, 0.0)]
    assert evaluate_utility_curve(-5.0, pts, kind="piecewise") == pytest.approx(1.0)
    assert evaluate_utility_curve(5.0, pts, kind="piecewise") == pytest.approx(0.0)
    assert evaluate_utility_curve(0.25, pts, kind="piecewise") == pytest.approx(0.75)
    assert evaluate_utility_curve(0.5, [(0.0, 0.0), (1.0, 10.0)], kind="linear") == pytest.approx(5.0)
    exp_mid = evaluate_utility_curve(0.5, [(0.0, 0.0), (0.5, 0.25), (1.0, 1.0)], kind="exponential")
    assert exp_mid == pytest.approx(0.25, abs=0.05)


def test_score_detections_prioritizes_targets_and_penalizes_hazards() -> None:
    dets = [
        {"label": "hazard", "confidence": 0.9, "nx": 0.5, "ny": 0.5, "nw": 0.05, "nh": 0.05},
        {"label": "pollen_bubble", "confidence": 0.85, "nx": 0.5, "ny": 0.5, "nw": 0.04, "nh": 0.04},
        {"label": "token_link", "confidence": 0.9, "nx": 0.51, "ny": 0.5, "nw": 0.04, "nh": 0.04},
        {"label": "rare_drop", "confidence": 0.88, "nx": 0.48, "ny": 0.49, "nw": 0.04, "nh": 0.04},
        {"label": "bloom", "confidence": 0.9, "nx": 0.52, "ny": 0.52, "nw": 0.04, "nh": 0.04},
        {"label": "beesmas_snowflake", "confidence": 0.8, "nx": 0.49, "ny": 0.52, "nw": 0.04, "nh": 0.04},
        {"label": "ability_token", "confidence": 0.82, "nx": 0.47, "ny": 0.51, "nw": 0.04, "nh": 0.04},
    ]
    ranked = score_detections(
        dets,
        priority_labels=["token_link", "bloom", "rare_drop", "beesmas_snowflake", "ability_token", "pollen_bubble"],
    )
    assert ranked[0]["label"] == "token_link"
    assert ranked[-1]["label"] == "hazard"
    assert ranked[-1]["score"] < 0
    assert ranked[-1]["avoid"] is True
    assert all(not item["avoid"] for item in ranked[:-1])


def test_haste_compensated_patterns_all_eight() -> None:
    expected_set = {
        "e_lol",
        "corner_x_snake",
        "super_cat",
        "fork",
        "kettle",
        "stationary",
        "lines",
        "slimline",
    }
    assert set(GATHER_PATTERNS) == expected_set

    for name in GATHER_PATTERNS:
        base = compile_gather_pattern(name, base_movespeed=28.0, effective_movespeed=28.0, pattern_width=5, haste_compensation=True)
        fast = compile_gather_pattern(name, base_movespeed=28.0, effective_movespeed=56.0, pattern_width=5, haste_compensation=True)
        wide = compile_gather_pattern(name, base_movespeed=28.0, effective_movespeed=28.0, pattern_width=10, haste_compensation=True)
        no_comp = compile_gather_pattern(name, base_movespeed=28.0, effective_movespeed=56.0, pattern_width=5, haste_compensation=False)

        assert base["scale_factor"] == pytest.approx(1.0)
        assert fast["scale_factor"] == pytest.approx(0.5)
        assert wide["scale_factor"] == pytest.approx(2.0)
        assert no_comp["scale_factor"] == pytest.approx(1.0)
        assert fast["total_duration_ms"] < base["total_duration_ms"]
        assert wide["total_duration_ms"] > base["total_duration_ms"]
        assert len(base["steps"]) >= 5

    floor_check = compile_gather_pattern("e_lol", base_movespeed=28.0, effective_movespeed=2.0, pattern_width=5, haste_compensation=True)
    assert floor_check["scale_factor"] == pytest.approx(28.0 / 10.0)


def test_compile_custom_dsl_valid_and_safety_blocks() -> None:
    ok = compile_custom_dsl(
        """
for i in range(2):
    step("w", 400, hold_mouse=True)
    step("d", 250)
turn("left", 2)
"""
    )
    assert ok["valid"] is True
    assert ok["error"] == ""
    assert len(ok["steps"]) == 5
    assert ok["steps"][-1] == {"type": "turn", "direction": "left", "count": 2}

    bad_sources = [
        "import os\nstep('w', 100)",
        "from sys import exit\nstep('w', 100)",
        "().__class__\nstep('w', 100)",
        "eval('1+1')",
        "exec('x=1')",
        "open('foo.txt')",
        "while True:\n    step('w', 100)",
        "for i in range(300):\n    step('w', 100)",
        "__import__('os')",
    ]
    for bad in bad_sources:
        res = compile_custom_dsl(bad)
        assert res["valid"] is False, f"Expected rejection for: {bad}"
        assert res["steps"] == []
        assert len(res["error"]) > 0


def test_no_reset_astar_pathfinder_reachable_and_gates() -> None:
    assert len(CANONICAL_FIELDS) == 17
    for field in CANONICAL_FIELDS:
        route = plan_field_route("Hive", field, bee_count=45)
        assert route["reachable"] is True, field
        assert route["total_cost"] > 0.0
        assert len(route["steps"]) >= 1

    for sid in ("stockings", "wreath", "feast", "gingerbread_house", "snow_machine", "candles", "samovar", "lid_art", "gummy_beacon"):
        route = plan_field_route("Hive", sid, bee_count=45)
        assert route["reachable"] is True, sid

    blocked_pepper = plan_field_route("Hive", "Pepper", bee_count=10)
    assert blocked_pepper["reachable"] is False
    assert blocked_pepper["steps"] == []
    assert "35" in blocked_pepper["reason"]
    assert "no-reset" in blocked_pepper["reason"].lower()

    blocked_pine = plan_field_route("Hive", "Pine Tree", bee_count=12)
    assert blocked_pine["reachable"] is False
    assert "15" in blocked_pine["reason"]

    unknown = plan_field_route("Hive", "NonExistentField", bee_count=50)
    assert unknown["reachable"] is False
    assert "unknown" in unknown["reason"].lower()


def test_detect_buff_bar_synthetic_and_variants() -> None:
    cap = SyntheticRobloxCapture(width=640, height=360)
    frame, _ = cap.capture()
    buffs = detect_buff_bar(frame, base_movespeed=28.0)
    assert buffs["haste_stacks"] == 3
    assert buffs["bear_morph"] is True
    assert buffs["oil"] is True
    assert buffs["super_smoothie"] is False
    assert buffs["star_passive"] == "pop_star"
    expected_spd = round((28.0 + 4.0) * 1.30 * 1.20, 2)
    assert buffs["effective_movespeed"] == pytest.approx(expected_spd)

    # Custom frame with super_smoothie + scorching_star
    custom = np.full((360, 640, 3), (28, 42, 26), dtype=np.uint8)
    cv2.rectangle(custom, (60, 38), (74, 48), (180, 75, 245), -1)  # super_smoothie
    cv2.rectangle(custom, (90, 38), (104, 48), (25, 40, 240), -1)  # scorching_star
    b2 = detect_buff_bar(custom, base_movespeed=28.0)
    assert b2["super_smoothie"] is True
    assert b2["star_passive"] == "scorching_star"
    assert b2["effective_movespeed"] == pytest.approx(28.0 * 1.25)

    # Custom frame with gummy_star
    gummy_frame = np.full((360, 640, 3), (28, 42, 26), dtype=np.uint8)
    cv2.rectangle(gummy_frame, (90, 38), (104, 48), (235, 80, 165), -1)
    assert detect_buff_bar(gummy_frame)["star_passive"] == "gummy_star"

    empty = detect_buff_bar(None, base_movespeed=30.0)
    assert empty["haste_stacks"] == 0
    assert empty["effective_movespeed"] == pytest.approx(30.0)


def test_planter_tracker_16_planters_and_isolation_diagnostics() -> None:
    assert len(CANONICAL_PLANTERS) == 16
    assert "Paper" in CANONICAL_PLANTERS
    assert "Ticket" in CANONICAL_PLANTERS
    assert len(NECTAR_TYPES) == 5

    tracker = PlanterTracker(loot_mode="full_grown")
    t0 = 1_000_000.0
    p0 = tracker.place_planter(0, "Paper", "Sunflower", placed_at=t0)
    assert p0["ok"] is True

    # Missing planter in slot 1 writes diagnostic and does NOT affect slot 0
    p1 = tracker.place_planter(1, "Ticket", "Clover", available=False)
    assert p1["ok"] is False
    assert "missing" in p1["diagnostic"].lower()

    # Inventory open failure in slot 2 writes diagnostic and leaves slot 0 growing
    p2 = tracker.place_planter(2, "Plastic", "Bamboo", inventory_open_ok=False)
    assert p2["ok"] is False
    assert "inventory" in p2["diagnostic"].lower()

    state = tracker.export_state(now=t0 + 1800.0)
    assert state["slots"][0]["status"] == "growing"
    assert state["slots"][0]["planter"] == "Paper"
    assert state["slots"][0]["progress_pct"] == pytest.approx(50.0)
    assert state["slots"][1]["status"] == "diagnostic"
    assert state["slots"][2]["status"] == "diagnostic"

    # Not ready yet
    assert tracker.harvest_planter(0, now=t0 + 1800.0)["ok"] is False
    # Ready after 1h
    done = tracker.harvest_planter(0, now=t0 + 3600.0)
    assert done["ok"] is True
    assert done["harvested"] == "Paper"

    # Timed interval mode
    t_timed = PlanterTracker(loot_mode="timed_interval")
    t_timed.place_planter(0, "Petal", "Pine Tree", placed_at=t0, timed_interval_sec=600.0)
    assert t_timed.harvest_planter(0, now=t0 + 601.0)["ok"] is True


def test_quest_tracker_strict_100_percent_and_sticker_guard() -> None:
    assert len(QUEST_GIVERS) == 7
    assert "Bee Bear" in QUEST_GIVERS
    assert "Spirit Bear" in QUEST_GIVERS

    qt = QuestTracker(skip_givers=["Brown Bear"])
    assert qt.evaluate_quest_turnin("Brown Bear", 100, 100)["can_turn_in"] is False
    assert qt.evaluate_quest_turnin("Brown Bear", 100, 100)["status"] == "skipped"

    almost = qt.evaluate_quest_turnin("Polar Bear", 99, 100)
    assert almost["can_turn_in"] is False
    assert almost["status"] == "incomplete"
    assert almost["progress_pct"] == pytest.approx(99.0)

    almost_float = qt.evaluate_quest_turnin("Black Bear", 0.9999, 1.0)
    assert almost_float["can_turn_in"] is False
    assert almost_float["progress_pct"] < 100.0

    sticker_blocked = qt.evaluate_quest_turnin("Bee Bear", 100, 100, requires_sticker=True)
    assert sticker_blocked["can_turn_in"] is False
    assert sticker_blocked["status"] == "blocked_sticker"
    assert "sticker" in sticker_blocked["reason"].lower()

    ready = qt.evaluate_quest_turnin("Bucko Bee", 100, 100, requires_sticker=False)
    assert ready["can_turn_in"] is True
    assert ready["status"] == "ready_to_turn_in"
    assert ready["progress_pct"] == pytest.approx(100.0)


def test_beesmas_stations_pinned_hud_guard_and_dispensers() -> None:
    expected_cooldowns = {
        "stockings": 60,
        "wreath": 30,
        "feast": 90,
        "gingerbread_house": 120,
        "snow_machine": 120,
        "candles": 240,
        "samovar": 360,
        "lid_art": 240,
        "gummy_beacon": 240,
    }
    assert {sid: meta["cooldown_min"] for sid, meta in BEESMAS_STATIONS.items()} == expected_cooldowns
    assert set(DISPENSERS.keys()) == {
        "wealth_clock",
        "blueberry",
        "strawberry",
        "coconut",
        "royal_jelly",
        "treat",
        "glue",
    }
    assert PINNED_HUD_BAG_GUARD == {"x_min": 0.281, "x_max": 0.719}
    assert BLOOM_SHAKER_COOLDOWN_SEC == 180.0

    bt = BeesmasTracker(menu_layout_mode="grid_view", pinned_quests_hud=True)
    assert bt.is_in_bag_fill_guard(0.50) is True
    assert bt.is_in_bag_fill_guard(0.281) is True
    assert bt.is_in_bag_fill_guard(0.10) is False
    assert bt.is_in_bag_fill_guard(0.85) is False

    now = 2_000_000.0
    assert bt.claim_station("stockings", now=now)["ok"] is True
    assert bt.claim_station("stockings", now=now + 60.0)["ok"] is False
    assert bt.claim_station("stockings", now=now + 3600.0)["ok"] is True

    assert bt.claim_station("bloom_shaker", now=now)["ok"] is True
    assert bt.claim_station("bloom_shaker", now=now + 120.0)["ok"] is False
    assert bt.claim_station("bloom_shaker", now=now + 180.0)["ok"] is True

    assert bt.claim_station("wealth_clock", now=now)["ok"] is True
    bt.reset_timers()
    assert bt.claim_station("wealth_clock", now=now + 1.0)["ok"] is True
    assert bt.export_beesmas(now=now)["menu_layout_mode"] == "grid_view"


def test_ui_guards_shift_lock_menu_disconnect_and_grace() -> None:
    cap = SyntheticRobloxCapture(width=640, height=360)
    synth_frame, _ = cap.capture()
    ok_g = inspect_ui_guards(synth_frame, loading_sec=0.0, disconnect_grace_sec=15)
    assert ok_g["client_health"] == "ok"
    assert ok_g["menu_open"] is False
    assert ok_g["shift_lock_stuck"] is False
    assert ok_g["update_grace_sec"] == 60  # enforced minimum 60s

    assert inspect_ui_guards(synth_frame, loading_sec=30.0, disconnect_grace_sec=90)["client_health"] == "updating"
    assert inspect_ui_guards(synth_frame, loading_sec=95.0, disconnect_grace_sec=90)["client_health"] == "stuck_loading"

    # Shift-Lock stuck reticle at center
    sl = np.full((360, 640, 3), (30, 45, 30), dtype=np.uint8)
    cv2.rectangle(sl, (305, 165), (335, 195), (255, 160, 20), -1)
    assert inspect_ui_guards(sl)["shift_lock_stuck"] is True

    # Grid-view menu open
    grid = np.full((360, 640, 3), (45, 45, 48), dtype=np.uint8)
    for x in (180, 260, 340, 420, 480):
        cv2.line(grid, (x, 70), (x, 290), (190, 190, 195), 2)
    for y in (90, 150, 210, 270):
        cv2.line(grid, (140, y), (500, y), (190, 190, 195), 2)
    g_res = inspect_ui_guards(grid)
    assert g_res["menu_open"] is True
    assert g_res["menu_layout"] == "grid_view"

    # Classic list menu open (horizontal dividers only)
    lst = np.full((360, 640, 3), (45, 45, 48), dtype=np.uint8)
    for y in (90, 130, 170, 210, 250):
        cv2.line(lst, (140, y), (500, y), (190, 190, 195), 2)
    l_res = inspect_ui_guards(lst)
    assert l_res["menu_open"] is True
    assert l_res["menu_layout"] == "classic_list"

    # Disconnect dialog modal (dark slate center card + white text strip + blue button)
    disc = np.full((360, 640, 3), (22, 24, 26), dtype=np.uint8)
    cv2.rectangle(disc, (190, 100), (450, 260), (58, 58, 60), -1)
    cv2.rectangle(disc, (220, 125), (420, 145), (240, 240, 240), -1)
    cv2.rectangle(disc, (235, 205), (405, 240), (235, 130, 40), -1)
    d_res = inspect_ui_guards(disc)
    assert d_res["client_health"] == "disconnected"
    assert d_res["disconnect_reason"] != ""


def test_auto_jelly_and_auto_feed_plans() -> None:
    paused = evaluate_auto_jelly(
        "Rare Bee",
        "Mythic",
        pause_on_hive_combo=True,
        hive_combo_warning_detected=True,
    )
    assert paused["paused"] is True
    assert paused["action"] == "pause"
    assert "combo" in paused["reason"].lower()

    matched = evaluate_auto_jelly("Mythic Tadpole Bee", "Mythic", hive_combo_warning_detected=False)
    assert matched["matched"] is True
    assert matched["action"] == "stop_matched"

    cont = evaluate_auto_jelly("Epic Frosty Bee", "Mythic")
    assert cont["matched"] is False
    assert cont["action"] == "continue"

    feed_plan = plan_auto_feed("Blueberry", 250, grid_view=True)
    assert feed_plan["grid_view"] is True
    assert feed_plan["close_bee_menu"] is True
    assert feed_plan["steps"][0]["layout"] == "grid_view"
    assert feed_plan["steps"][-1]["step"] == "close_bee_menu"
    assert feed_plan["steps"][-1]["required"] is True


def test_solve_memory_match_pairs_and_color_separation() -> None:
    rng = np.random.default_rng(7)
    base_tiles: list[np.ndarray] = []
    # 8 distinct patterned tiles (with distinct hues and diagonal/circle shapes)
    for idx in range(8):
        tile = np.full((32, 32, 3), (idx * 30 % 220, (idx * 65 + 40) % 220, (idx * 95 + 20) % 220), dtype=np.uint8)
        cv2.circle(tile, (8 + (idx % 4) * 5, 8 + (idx // 4) * 14), 6, (250, 250, 250), -1)
        cv2.line(tile, (0, idx * 3), (31, 31 - idx * 3), (20, 20, 20), 2)
        base_tiles.append(tile)

    ordered = base_tiles + [t.copy() for t in base_tiles]
    # Add tiny sensor noise to duplicate tiles
    for idx in range(8, 16):
        noisy = ordered[idx].astype(np.int16) + rng.integers(-2, 3, size=ordered[idx].shape)
        ordered[idx] = np.clip(noisy, 0, 255).astype(np.uint8)

    sol = solve_memory_match(ordered, grid_shape=(4, 4))
    assert sol["tile_count"] == 16
    assert len(sol["pairs"]) == 8
    found_sets = {frozenset(p["indices"]) for p in sol["pairs"]}
    for i in range(8):
        assert frozenset((i, i + 8)) in found_sets

    # Also test full 4x4 board frame slicing and distinct solid color separation
    board = np.zeros((128, 128, 3), dtype=np.uint8)
    colors = [(20, 20, 220), (20, 220, 20), (220, 20, 20), (220, 220, 20)]
    for idx, color in enumerate(colors):
        r, c = divmod(idx, 2)
        board[r * 64 : (r + 1) * 64, c * 64 : (c + 1) * 64] = color
    solid_sol = solve_memory_match(board, grid_shape=(2, 2))
    assert solid_sol["pairs"] == []


def test_session_id_guard_and_capture_mode_fallback() -> None:
    assert matches_process_session(1, 1, enforce=True) is True
    assert matches_process_session(0, 0, enforce=True) is True
    assert matches_process_session(1, 2, enforce=True) is False
    assert matches_process_session(1, 2, enforce=False) is True
    assert matches_process_session(None, 2, enforce=True) is True
    assert matches_process_session(1, None, enforce=True) is True

    wr = WindowRect(found=True, hwnd=0xABCD, session_id=2)
    assert wr.to_dict()["session_id"] == 2

    cap = RobloxWindowCapture(current_session_only=True, capture_mode="wgc_dxgi")
    try:
        assert cap.current_session_only is True
        assert cap.capture_mode == "wgc_dxgi"
        expected_backend = "mss" if mss_available() else "unavailable"
        assert cap.active_capture_backend == expected_backend
    finally:
        cap.close()


def test_inspect_onnx_models_discovery_and_sha256(tmp_path: Path) -> None:
    models_dir = tmp_path / "models"
    cfg_dir = tmp_path / "desktop"
    models_dir.mkdir()
    cfg_dir.mkdir()

    active_file = models_dir / "yolov8n_bss.onnx"
    extra_file = models_dir / "custom_v2.onnx"
    payload_a = b"FAKE_ONNX_MODEL_ALPHA_123456"
    payload_b = b"FAKE_ONNX_MODEL_BETA_987654"
    active_file.write_bytes(payload_a)
    extra_file.write_bytes(payload_b)

    found = inspect_onnx_models(cfg_dir, "../models/yolov8n_bss.onnx")
    assert len(found) == 2
    by_name = {m["name"]: m for m in found}
    assert by_name["yolov8n_bss.onnx"]["active"] is True
    assert by_name["yolov8n_bss.onnx"]["exists"] is True
    assert by_name["yolov8n_bss.onnx"]["sha256_short"] == hashlib.sha256(payload_a).hexdigest()[:12]
    assert by_name["yolov8n_bss.onnx"]["size_kb"] > 0
    assert by_name["custom_v2.onnx"]["active"] is False
    assert by_name["custom_v2.onnx"]["sha256_short"] == hashlib.sha256(payload_b).hexdigest()[:12]
    for entry in found:
        assert {"name", "path", "exists", "size_kb", "sha256_short", "active", "backend"} <= set(entry.keys())


def test_gameplay_engine_snapshot_and_all_actions() -> None:
    eng = GameplayEngine(
        {
            "presets": {"active": "blue_pine_meta"},
            "automation": {"field": "Pine Tree", "bee_count": 50, "pattern": "corner_x_snake", "move_speed": 31.0},
            "gameplay": {"task_priority": ["vic_hop", "planters", "beesmas", "gather"]},
        },
        model_inspector=lambda: [{"name": "test.onnx", "exists": True, "active": True}],
    )
    snap = eng.snapshot()
    expected_keys = {
        "active_preset",
        "active_task",
        "task_priority",
        "effective_movespeed",
        "buffs",
        "planters",
        "quests",
        "beesmas",
        "dispensers",
        "ui_guards",
        "route_preview",
        "pattern_preview",
        "tools",
    }
    assert expected_keys <= set(snap.keys())
    assert snap["task_priority"] == ["planters", "beesmas", "gather"]

    assert eng.handle_action("plan_route", {"start": "Hive", "target_field": "Pepper", "bee_count": 10})["ok"] is False
    assert eng.handle_action("compile_pattern", {"dsl": 'step("w", 200)'})["ok"] is True
    assert eng.handle_action("place_planter", {"slot": 0, "planter": "Paper", "field": "Sunflower", "placed_at": 100.0})["ok"] is True
    assert eng.handle_action("harvest_planter", {"slot": 0, "now": 3800.0})["ok"] is True
    assert eng.handle_action("claim_station", {"station_id": "wreath", "now": 5000.0})["ok"] is True
    assert eng.handle_action("reset_timers", {})["ok"] is True
    assert eng.handle_action("inspect_models", {})["result"][0]["name"] == "test.onnx"
    assert eng.handle_action("check_auto_jelly", {"roll_result": "Rare", "target": "Mythic", "hive_combo_warning_detected": True})["result"]["paused"] is True
    assert eng.handle_action("plan_auto_feed", {"treat_name": "Treat", "amount": 25})["result"]["close_bee_menu"] is True
    tile = np.full((16, 16, 3), (40, 180, 90), dtype=np.uint8)
    mm = eng.handle_action("solve_memory_match", {"tiles": [tile, tile.copy()], "grid_shape": [1, 2]})
    assert mm["ok"] is True and len(mm["result"]["pairs"]) == 1


class _FakeWS:
    def __init__(self, messages: list[str]) -> None:
        self._messages = list(messages)
        self.sent: list[dict[str, Any]] = []

    def __aiter__(self):
        return self

    async def __anext__(self) -> str:
        if not self._messages:
            raise StopAsyncIteration
        return self._messages.pop(0)

    async def send(self, text: str) -> None:
        self.sent.append(json.loads(text))


def test_worker_hello_models_and_gameplay_action_roundtrip(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        json.dumps(
            {
                "vision": {
                    "capture_source": "synthetic",
                    "capture_mode": "wgc_dxgi",
                    "model_path": str(tmp_path / "models" / "missing.onnx"),
                },
                "safety": {"current_session_only": True},
                "automation": {"field": "Pine Tree", "bee_count": 45, "pattern": "e_lol", "move_speed": 28.0},
                "gameplay": {"task_priority": ["vic_hop", "planters", "gather"]},
            }
        ),
        encoding="utf-8",
    )
    worker = VisionWorker(
        ws_url="ws://127.0.0.1:1/ws/vision",
        config_path=cfg_path,
        source_override="synthetic",
        no_overlay=True,
    )
    try:
        hello = worker._hello_payload()
        assert hello["version"] == "0.10.0-alpha"
        assert isinstance(hello["models"], list)
        assert hello["models"][0]["name"] == "missing.onnx"
        assert hello["models"][0]["exists"] is False

        import time as _time  # noqa: PLC0415

        ws = _FakeWS(
            [
                json.dumps(
                    {
                        "type": "gameplay_action",
                        "action": "claim_station",
                        "payload": {"station_id": "stockings", "now": _time.time()},
                    }
                ),
                json.dumps({"type": "shutdown"}),
            ]
        )
        asyncio.run(worker._listener_loop(ws))
        assert len(ws.sent) == 1
        msg = ws.sent[0]
        assert msg["type"] == "detections"
        assert msg["action_result"]["ok"] is True
        assert msg["gameplay"]["task_priority"] == ["planters", "gather"]
        assert msg["gameplay"]["beesmas"]["stations"]["stockings"]["ready"] is False
    finally:
        worker.close()


def test_planter_nectar_threshold_and_disabled_paper_ticket() -> None:
    tracker = PlanterTracker(
        max_slots=2,
        loot_mode="nectar_threshold",
        allow_paper=False,
        allow_ticket=False,
    )
    paper_res = tracker.place_planter(0, "Paper", "Sunflower")
    assert paper_res["ok"] is False
    assert "disabled" in paper_res["diagnostic"].lower()

    ticket_res = tracker.place_planter(1, "Ticket", "Clover")
    assert ticket_res["ok"] is False
    assert "disabled" in ticket_res["diagnostic"].lower()

    # Slot index >= max_slots is rejected cleanly
    assert tracker.place_planter(2, "Plastic", "Bamboo")["ok"] is False

    # Nectar threshold mode triggers ready once threshold met
    t_ok = PlanterTracker(loot_mode="nectar_threshold")
    t0 = 5000.0
    assert t_ok.place_planter(0, "Plastic", "Bamboo", placed_at=t0, nectar_threshold_pct=50.0)["ok"] is True
    assert t_ok.harvest_planter(0, now=t0 + 1800.0)["ok"] is False  # 25% < 50%
    assert t_ok.harvest_planter(0, now=t0 + 3600.0)["ok"] is True   # 50% >= 50%


def test_quest_tracker_export_and_invalid_goal() -> None:
    qt = QuestTracker(skip_givers=["Riley Bee"], pause_on_sticker_prompt=True)
    bad_goal = qt.evaluate_quest_turnin("Polar Bear", 10, 0)
    assert bad_goal["can_turn_in"] is False
    assert bad_goal["status"] == "invalid_goal"

    exported = qt.export_state()
    assert len(exported["givers"]) == 7
    assert exported["skip_givers"] == ["Riley Bee"]
    assert exported["strict_100_percent"] is True
    assert exported["pause_on_sticker_prompt"] is True


def test_beesmas_bug_runs_and_dispenser_cooldowns() -> None:
    bt = BeesmasTracker(bug_runs_enabled=True)
    now = 3_000_000.0
    assert bt.claim_station("ladybug", now=now)["ok"] is True
    assert bt.claim_station("ladybug", now=now + 60.0)["ok"] is False
    assert bt.claim_station("ladybug", now=now + 300.0)["ok"] is True

    assert bt.claim_station("honey_wreath", now=now)["ok"] is True  # alias -> wreath (30m)
    assert bt.claim_station("wreath", now=now + 100.0)["ok"] is False
    assert bt.claim_station("wreath", now=now + 1800.0)["ok"] is True

    assert bt.claim_station("nonexistent_station", now=now)["ok"] is False
    disp = bt.export_dispensers(now=now + 100.0)
    assert disp["bug_runs_enabled"] is True
    assert disp["bug_runs"]["ladybug"]["ready"] is False
    assert disp["items"]["glue"]["cooldown_min"] == 1320


def test_gameplay_engine_cv_throttle_and_haste_recompile() -> None:
    eng = GameplayEngine({"automation": {"move_speed": 28.0, "pattern": "e_lol", "haste_compensation": True}})
    cap = SyntheticRobloxCapture(width=640, height=360)
    frame, _ = cap.capture()

    base_dur = eng.pattern_preview["total_duration_ms"]
    eng.process_frame(frame, now=10.0)
    assert eng.last_buffs["haste_stacks"] == 3
    assert eng.effective_movespeed > 28.0
    assert eng.pattern_preview["total_duration_ms"] < base_dur

    # Throttled call within 0.25s keeps previous buffs without recomputing
    blank = np.zeros_like(frame)
    eng.process_frame(blank, now=10.10)
    assert eng.last_buffs["haste_stacks"] == 3

    # After throttle window passes, CV updates cleanly
    eng.process_frame(blank, now=10.50)
    assert eng.last_buffs["haste_stacks"] == 0
    assert eng.effective_movespeed == pytest.approx(28.0)


def test_worker_config_update_updates_capture_opts_and_gameplay(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        json.dumps(
            {
                "vision": {"capture_source": "synthetic", "capture_mode": "mss"},
                "safety": {"current_session_only": True},
                "automation": {"field": "Pine Tree", "bee_count": 45, "pattern": "e_lol", "move_speed": 28.0},
            }
        ),
        encoding="utf-8",
    )
    worker = VisionWorker(
        ws_url="ws://127.0.0.1:1/ws/vision",
        config_path=cfg_path,
        source_override="roblox",
        no_overlay=True,
    )
    try:
        assert isinstance(worker._capture, RobloxWindowCapture)
        assert worker._capture.capture_mode == "mss"
        assert worker._capture.current_session_only is True

        worker.apply_config_update(
            {
                "vision": {"capture_source": "roblox", "capture_mode": "wgc_dxgi"},
                "safety": {"current_session_only": False},
                "automation": {"field": "Pepper", "bee_count": 10, "pattern": "stationary", "move_speed": 33.0},
                "gameplay": {"task_priority": ["vichop", "quests", "gather"]},
            }
        )
        assert isinstance(worker._capture, RobloxWindowCapture)
        assert worker._capture.capture_mode == "wgc_dxgi"
        assert worker._capture.current_session_only is False
        assert worker.gameplay.task_priority == ["quests", "gather"]
        assert worker.gameplay.route_preview["reachable"] is False
    finally:
        worker.close()

