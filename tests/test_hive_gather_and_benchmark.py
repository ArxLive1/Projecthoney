"""Tests for Blue/Red/White/Mixed hive presets, utility scorer, and 5-scenario benchmark."""

from __future__ import annotations

from revmacro.core.models import FieldMechanicState, HUDState, TrackedToken
from revmacro.gather.benchmark import run_benchmark
from revmacro.gather.presets import (
    build_blue_pine_meta,
    build_mixed_progression,
    build_red_scorch_precise,
    build_white_gummy_vector,
    default_profiles,
)
from revmacro.gather.scorer import AIGatherScorer


def test_all_four_hive_presets_valid():
    presets = default_profiles()
    assert set(presets.keys()) == {
        "blue_pine_meta",
        "red_scorch_precise",
        "white_gummy_vector",
        "mixed_progression",
    }
    assert presets["blue_pine_meta"].primary_field == "Pine Tree"
    assert presets["red_scorch_precise"].primary_field == "Pepper"
    assert presets["white_gummy_vector"].primary_field == "Spider"
    assert len(presets["mixed_progression"].rotation_fields) >= 4


def test_red_solver_prioritizes_precise_targets():
    profile = build_red_scorch_precise()
    scorer = AIGatherScorer()
    hud = HUDState(effective_movespeed=34.0)
    mech = FieldMechanicState(
        precise_targets=[
            {"idx": 0, "x": 10.0, "z": 0.0, "ttl_sec": 5.0},
            {"idx": 1, "x": -8.0, "z": 6.0, "ttl_sec": 4.0},
        ]
    )
    tokens = [TrackedToken(track_id=1, token_class="red_boost", x=3.0, z=2.0, estimated_ttl_sec=6.0)]
    dec = scorer.decide(profile, tokens, (0.0, 0.0), (0.0, 0.0), hud, mech)
    assert dec.action == "align_precise"
    # Equidistant (10 studs from origin); solver rightly picks earlier-expiring target idx 1
    assert dec.target_pos == (-8.0, 6.0)


def test_white_solver_steers_triangulate_across_marks():
    profile = build_white_gummy_vector()
    scorer = AIGatherScorer()
    hud = HUDState(effective_movespeed=34.0)
    mech = FieldMechanicState(
        marks=[
            {"kind": "pollen_mark", "x": 8.0, "z": 4.0, "radius": 9.5},
            {"kind": "honey_mark", "x": 12.0, "z": 8.0, "radius": 9.5},
        ],
        triangulate_vertices=[(0.0, 0.0), (10.0, 0.0), (5.0, 10.0)],
    )
    dec = scorer.decide(profile, [], (0.0, 0.0), (0.0, 0.0), hud, mech)
    assert dec.action == "align_triangulate"
    assert dec.target_pos[0] > 7.0 and dec.target_pos[1] > 4.0


def test_blue_pop_star_amplifies_bubbles():
    profile = build_blue_pine_meta()
    scorer = AIGatherScorer()
    hud = HUDState(effective_movespeed=35.0, focus_stacks=8, melody_active=True)
    tok = [TrackedToken(track_id=1, token_class="pop_star_bubble", x=6.0, z=0.0, estimated_ttl_sec=4.5)]
    off = scorer.decide(profile, tok, (0.0, 0.0), (0.0, 0.0), hud, FieldMechanicState(pop_star_active=False))
    on = scorer.decide(profile, tok, (0.0, 0.0), (0.0, 0.0), hud, FieldMechanicState(pop_star_active=True))
    assert on.winning_token is not None and off.winning_token is not None
    assert on.winning_token.total_score > off.winning_token.total_score * 2.0


def test_scenario_benchmark_runs_and_beats_blind_pattern():
    profile = build_mixed_progression()
    res = run_benchmark(profile, duration_sec=20.0)
    assert len(res["scenarios"]) == 5
    assert res["ai_avg_honey"] > res["pattern_avg_honey"]
    assert res["overall_honey_gain_pct"] > 0
