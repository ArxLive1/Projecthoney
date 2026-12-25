"""Tests for haste-compensated pattern engine, AST sandbox, and no-reset A* pathfinder."""

from __future__ import annotations

import pytest

from revmacro.navigation.pathfinder import NoResetPathfinder
from revmacro.patterns.engine import (
    REFERENCE_SPEED,
    PatternEngine,
    compile_custom_python_pattern,
    preview_pattern_path,
    scale_duration_for_speed,
    validate_safe_pattern_script,
)


def test_haste_duration_scaling_preserves_stud_distance():
    base_dur = 0.8
    ref_dist = REFERENCE_SPEED * base_dur
    for eff_speed in (28.0, 39.2, 56.0, 62.4):
        scaled = scale_duration_for_speed(base_dur, eff_speed)
        assert abs(eff_speed * scaled - ref_dist) < 0.1


def test_preview_pattern_compensated_matches_reference_geometry():
    res = preview_pattern_path("e_lol", {"size": 1.0, "reps": 1}, base_movespeed=28.0, haste_stacks=10)
    assert res["compensated_time_sec"] < res["base_time_sec"]
    assert abs(res["base_path"][-1]["x"] - res["compensated_path"][-1]["x"]) < 0.25
    assert abs(res["base_path"][-1]["z"] - res["compensated_path"][-1]["z"]) < 0.25


def test_ast_sandbox_rejects_unsafe_python_and_allows_safe_dsl():
    ok_imp, _ = validate_safe_pattern_script("import os\nmove('w', 10)")
    assert not ok_imp

    ok_dunder, _ = validate_safe_pattern_script("x = ().__class__.__bases__\nmove('w', 5)")
    assert not ok_dunder

    ok_attr, _ = validate_safe_pattern_script("move.evil('w', 5)")
    assert not ok_attr

    safe_src = "for i in range(2):\n    move('d', 10)\n    move('w', 8)\n    anchor()"
    ok_safe, _ = validate_safe_pattern_script(safe_src)
    assert ok_safe
    steps = compile_custom_python_pattern(safe_src)
    assert len(steps) == 6
    assert steps[2].drift_anchor_check is True

    with pytest.raises(ValueError):
        compile_custom_python_pattern("import subprocess")


def test_pathfinder_routes_no_reset_and_enforces_bee_gates():
    pf = NoResetPathfinder()
    r_full = pf.find_route("Hive", "Field:Pepper", bee_count=50, allow_cannons=True)
    assert r_full["found"] is True
    assert r_full["uses_reset"] is False
    assert any(s["method"] == "cannon_glide" for s in r_full["steps"])

    r_direct = pf.find_route("Field:Pine Tree", "Field:Pepper", bee_count=50)
    assert r_direct["found"] is True
    assert r_direct["time_saved_sec"] > 0

    r_locked = pf.find_route("Hive", "Field:Pepper", bee_count=15)
    assert r_locked["found"] is False


def test_pattern_engine_custom_script_guard_and_revert():
    eng = PatternEngine("e_lol", {"size": 1.0, "reps": 1})
    orig_len = len(eng.steps)
    count = eng.load_custom_script("move('w', 10)\nmove('d', 10)\nanchor()", label="custom")
    assert count == 3
    assert eng.custom_active is True
    # configure() must not clobber active custom script
    eng.configure("super_cat", {"size": 1.2, "reps": 2})
    assert eng.custom_active is True
    assert len(eng.steps) == 3
    # clear_custom() restores built-in pattern
    eng.clear_custom()
    assert eng.custom_active is False
    assert len(eng.steps) == orig_len
