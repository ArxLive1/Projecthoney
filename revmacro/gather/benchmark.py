"""Offline 5-scenario benchmark comparing AI Utility Gather vs Blind Pattern-Only."""

from __future__ import annotations

import math
from typing import Any

from revmacro.adapters.simulator import SimulatedBSSAdapter
from revmacro.core.models import HiveProfile, TrackedToken
from revmacro.gather.scorer import AIGatherScorer


SCENARIOS: tuple[tuple[str, str, str], ...] = (
    ("early_field", "Early Field, Low Buffs", "Few tokens, low Focus/Melody, player near sprinkler."),
    ("mid_run_buffs", "Mid-Run Buffs Active", "Active Melody, high Focus/Haste, mixed cluster spawns."),
    ("star_boost_window", "Star Passive Burst Window", "Active Pop / Scorch / Gummy Star multiplying high-value tokens."),
    ("precise_and_marks", "Precise Targets & Marks", "Frequent Precise 3-target chains, Vector Marks, and Duped tokens."),
    ("far_from_sprinkler", "Far From Sprinkler Drift", "Player starts 30+ studs displaced; tests tether return control."),
)


def _sim_tokens_to_tracked(sim: SimulatedBSSAdapter) -> list[TrackedToken]:
    return [
        TrackedToken(
            track_id=t.sim_id,
            token_class=t.token_class,
            x=t.x,
            z=t.z,
            age_sec=t.age_sec,
            estimated_ttl_sec=max(0.0, t.ttl_sec),
            confidence=1.0,
            is_duped=t.is_duped,
            is_hazard=t.token_class == "vicious_spike",
            source="cv",
        )
        for t in sim.tokens
    ]


def _setup_scenario(sim: SimulatedBSSAdapter, scenario_id: str) -> None:
    if scenario_id == "early_field":
        sim.haste_stacks = 1
        sim.focus_stacks = 2
        sim.melody_timer = 0.0
        sim.baby_love_timer = 0.0
    elif scenario_id == "mid_run_buffs":
        sim.haste_stacks = 7
        sim.focus_stacks = 9
        sim.melody_timer = 26.0
        sim.baby_love_timer = 22.0
    elif scenario_id == "star_boost_window":
        sim.haste_stacks = 8
        sim.focus_stacks = 10
        sim.melody_timer = 30.0
        sim._star_active_remaining = 16.0
        for _ in range(4):
            sim._spawn_token("token_link" if sim.rng.random() < 0.35 else sim._choose_token_class())
    elif scenario_id == "precise_and_marks":
        sim.haste_stacks = 8
        sim.focus_stacks = 8
        sim._spawn_precise_targets()
        sim._spawn_token("pollen_mark")
        sim._spawn_token("triangulate")
        sim._spawn_token("duped_ability")
    elif scenario_id == "far_from_sprinkler":
        sim.player_x = sim.sprinkler_x + 22.0
        sim.player_z = sim.sprinkler_z + 19.0
        sim.haste_stacks = 5


def _run_episode(profile: HiveProfile, scenario_id: str, use_ai: bool, seed: int, duration_sec: float = 60.0) -> dict[str, Any]:
    dt = 0.05
    steps = int(duration_sec / dt)
    sim = SimulatedBSSAdapter(
        field_name=profile.primary_field,
        hive_color=profile.hive_color,
        base_movespeed=profile.base_movespeed,
        seed=seed,
    )
    _setup_scenario(sim, scenario_id)
    scorer = AIGatherScorer()

    tokens_got = 0
    high_value_got = 0
    mech_hits = 0
    drift_sum = 0.0
    high_value_classes = {
        "token_link", "inspire", "baby_love", "melody", "precise_target", "triangulate",
        "duped_ability", "inflate_balloons", "golden_bubble", "gummy_morph", "flame_fuel",
        "bloom_petal", "shooting_star", "festive_gift", "gingerbread_bear",
    }

    for step in range(steps):
        t = step * dt
        # Blind rectangular pattern fallback (e.g., e_lol approximation)
        angle = t * 1.15
        pat_x = sim.sprinkler_x + math.sin(angle) * 14.0
        pat_z = sim.sprinkler_z + math.sin(angle * 2.0) * 10.0

        if use_ai:
            tracked = _sim_tokens_to_tracked(sim)
            decision = scorer.decide(
                profile=profile,
                tokens=tracked,
                player_pos=(sim.player_x, sim.player_z),
                sprinkler_pos=(sim.sprinkler_x, sim.sprinkler_z),
                hud=sim.get_hud_state(),
                mechanics=sim.get_mechanic_state(),
                pattern_fallback=(pat_x, pat_z),
            )
            tx, tz = decision.target_pos
        else:
            tx, tz = pat_x, pat_z

        dx = tx - sim.player_x
        dz = tz - sim.player_z
        dist = math.hypot(dx, dz)
        if dist > 0.25:
            sim.apply_movement(dx / dist, dz / dist, dt)
        else:
            sim.apply_movement(0.0, 0.0, dt)

        drift_sum += math.hypot(sim.player_x - sim.sprinkler_x, sim.player_z - sim.sprinkler_z)
        for ev in sim.drain_events():
            if ev["kind"] == "token":
                tokens_got += 1
                if ev["token_class"] in high_value_classes:
                    high_value_got += 1
            elif ev["kind"] in ("precise_super_crit", "precise_target_hit", "triangulate_hit"):
                mech_hits += 1

    return {
        "honey_total": round(sim.honey_total, 0),
        "tokens_got": tokens_got,
        "high_value_got": high_value_got,
        "mech_hits": mech_hits,
        "avg_drift": round(drift_sum / max(1, steps), 2),
    }


def run_benchmark(profile: HiveProfile, duration_sec: float = 60.0) -> dict[str, Any]:
    """Compare AI Utility Gather vs Blind Pattern-Only across all 5 scenarios."""
    results: list[dict[str, Any]] = []
    ai_honey_sum = 0.0
    pat_honey_sum = 0.0
    ai_hv_sum = 0
    pat_hv_sum = 0

    for idx, (sid, label, desc) in enumerate(SCENARIOS):
        seed = 1000 + idx * 37
        ai_res = _run_episode(profile, sid, use_ai=True, seed=seed, duration_sec=duration_sec)
        pat_res = _run_episode(profile, sid, use_ai=False, seed=seed, duration_sec=duration_sec)
        ai_honey_sum += ai_res["honey_total"]
        pat_honey_sum += max(1.0, pat_res["honey_total"])
        ai_hv_sum += ai_res["high_value_got"]
        pat_hv_sum += pat_res["high_value_got"]
        gain_pct = round((ai_res["honey_total"] - pat_res["honey_total"]) / max(1.0, pat_res["honey_total"]) * 100.0, 1)
        results.append({
            "id": sid,
            "label": label,
            "description": desc,
            "ai": ai_res,
            "pattern_only": pat_res,
            "honey_gain_pct": gain_pct,
        })

    overall_gain = round((ai_honey_sum - pat_honey_sum) / max(1.0, pat_honey_sum) * 100.0, 1)
    hv_gain = round((ai_hv_sum - pat_hv_sum) / max(1.0, pat_hv_sum) * 100.0, 1)
    return {
        "profile_id": profile.id,
        "profile_name": profile.name,
        "hive_color": profile.hive_color,
        "duration_sec": duration_sec,
        "overall_honey_gain_pct": overall_gain,
        "overall_high_value_gain_pct": hv_gain,
        "ai_avg_honey": round(ai_honey_sum / len(SCENARIOS), 0),
        "pattern_avg_honey": round(pat_honey_sum / len(SCENARIOS), 0),
        "scenarios": results,
    }
