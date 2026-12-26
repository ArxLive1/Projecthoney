"""Factory and JSON serialization for Blue, Red, White, and Mixed hive profiles."""

from __future__ import annotations

import json
import time
from pathlib import Path

from revmacro.core.bss_data import TOKENS
from revmacro.core.models import (
    BeesmasConfig,
    CurvePoint,
    CurveSpec,
    DispenserConfig,
    GatherRule,
    HiveProfile,
    PlanterConfig,
    QuestConfig,
    RuleCondition,
    VicHopConfig,
)


def _base_weights() -> dict[str, float]:
    return {tid: spec.default_priority for tid, spec in TOKENS.items() if not spec.is_hazard}


def _base_duped_weights(multiplier: float = 1.35) -> dict[str, float]:
    weights = {}
    for tid, spec in TOKENS.items():
        if spec.is_hazard:
            continue
        weights[tid] = round(spec.default_priority * multiplier, 1)
    weights["duped_ability"] = 128.0
    weights["token_link"] = 145.0
    return weights


def build_blue_pine_meta() -> HiveProfile:
    w = _base_weights()
    w.update({
        "token_link": 132.0,
        "inflate_balloons": 124.0,
        "summon_frog": 118.0,
        "golden_bubble": 126.0,
        "pop_star_bubble": 112.0,
        "tide_wave": 110.0,
        "blue_boost": 102.0,
        "blue_bomb": 84.0,
        "baby_love": 104.0,
        "melody": 96.0,
        "focus": 90.0,
        "haste": 76.0,
        "inspire": 108.0,
        "bear_morph": 92.0,
        "red_boost": 18.0,
        "red_bomb": 15.0,
        "white_boost": 48.0,
        "treat": 12.0,
        "royal_jelly": 25.0,
        "bloom": 106.0,
        "bloom_petal": 116.0,
        "shooting_star": 134.0,
        "festive_gift": 118.0,
        "gingerbread_bear": 144.0,
        "snowflake_token": 78.0,
    })
    return HiveProfile(
        id="blue_pine_meta",
        name="Blue Hive — Pine Tree Meta",
        description="Optimized for Tide Popper / Pop Star uptime, buoyant balloons, tadpole frogs, bubble chains, and Pine wall drift control.",
        hive_color="blue",
        primary_field="Pine Tree",
        rotation_fields=["Pine Tree"],
        pattern_name="pine_tide_drift",
        pattern_params={"size": 1.0, "reps": 3, "invert_lr": False, "corner_anchor": True},
        base_movespeed=31.0,
        bee_count=50,
        sprinkler_type="supreme",
        convert_bag_pct=98.0,
        convert_balloon_mins=12.0,
        token_weights=w,
        duped_weights=_base_duped_weights(1.30),
        distance_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=1.35),
                CurvePoint(x=10, y=1.18),
                CurvePoint(x=20, y=0.88),
                CurvePoint(x=32, y=0.52),
                CurvePoint(x=46, y=0.22),
            ],
        ),
        cluster_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=0.0),
                CurvePoint(x=1, y=8.0),
                CurvePoint(x=3, y=28.0),
                CurvePoint(x=6, y=52.0),
                CurvePoint(x=10, y=68.0),
            ],
        ),
        tether_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=0.0),
                CurvePoint(x=16, y=2.0),
                CurvePoint(x=24, y=22.0),
                CurvePoint(x=32, y=65.0),
                CurvePoint(x=44, y=140.0),
            ],
        ),
        ttl_urgency_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0.0, y=0.25),
                CurvePoint(x=0.8, y=1.42),
                CurvePoint(x=2.2, y=1.22),
                CurvePoint(x=5.0, y=1.0),
                CurvePoint(x=10.0, y=0.92),
            ],
        ),
        rules=[
            GatherRule(
                id="blue_pop_star_burst",
                name="Pop Star Bubble & Balloon Surge",
                conditions=[RuleCondition(metric="pop_star_active", op=">=", value=1)],
                effect_type="multiply",
                target_tokens=["pop_star_bubble", "golden_bubble", "inflate_balloons", "token_link", "tide_wave"],
                multiplier=2.4,
                description="Prioritize bubbles, balloons, and links aggressively while Pop Star is active.",
            ),
            GatherRule(
                id="blue_low_focus_boost",
                name="Maintain Focus & Melody Stacks",
                conditions=[RuleCondition(metric="focus_stacks", op="<", value=7)],
                effect_type="multiply",
                target_tokens=["focus", "melody"],
                multiplier=1.45,
                description="Pull Focus/Melody higher when crit stacks dip below 7.",
            ),
            GatherRule(
                id="blue_return_tether",
                name="Tight Tether Drift Guard",
                conditions=[RuleCondition(metric="dist_from_sprinkler", op=">", value=28)],
                effect_type="trigger_return",
                trigger_action="return_sprinkler",
                description="Snap back near the Supreme Saturator when drifting too far past Pine corner.",
            ),
        ],
        planter_config=PlanterConfig(
            enabled=True,
            owned_planters=["hydroponic", "petal", "pesticide", "blue_clay", "tacky", "planter_of_plenty"],
            target_nectars={"comforting": 100, "motivating": 95, "satisfying": 90, "refreshing": 90, "invigorating": 35},
        ),
        quest_config=QuestConfig(enabled=True, enabled_givers=["bucko_bee", "polar_bear"], enable_bug_runs=False),
        dispenser_config=DispenserConfig(enabled=True, enabled_dispensers=["wealth_clock", "blueberry", "glue", "coconut", "mondo_chick"]),
        vichop_config=VicHopConfig(enabled=True, mode="night_interrupt"),
        beesmas_config=BeesmasConfig(),
        updated_at=time.time(),
    )


def build_red_scorch_precise() -> HiveProfile:
    w = _base_weights()
    w.update({
        "precise_target": 158.0,
        "target_practice": 130.0,
        "token_link": 134.0,
        "flame_fuel": 122.0,
        "inferno": 116.0,
        "scorch_flame_ring": 108.0,
        "red_boost": 104.0,
        "mark_surge": 106.0,
        "pollen_mark": 94.0,
        "honey_mark": 86.0,
        "melody": 104.0,
        "focus": 98.0,
        "baby_love": 102.0,
        "inspire": 112.0,
        "haste": 82.0,
        "red_bomb": 76.0,
        "blue_boost": 16.0,
        "blue_bomb": 12.0,
        "inflate_balloons": 20.0,
        "summon_frog": 18.0,
        "treat": 10.0,
        "bloom": 108.0,
        "bloom_petal": 118.0,
        "shooting_star": 136.0,
        "festive_gift": 116.0,
        "gingerbread_bear": 142.0,
        "snowflake_token": 74.0,
    })
    return HiveProfile(
        id="red_scorch_precise",
        name="Red Hive — Scorch-Saw & Precise Meta",
        description="Built for Pepper/Rose/Strawberry boosting: 3-target Precise sniper sequencing, Scorch Star flame stacking, and tight mark positioning.",
        hive_color="red",
        primary_field="Pepper",
        rotation_fields=["Pepper", "Rose", "Strawberry"],
        pattern_name="stationary_mark",
        pattern_params={"size": 0.72, "reps": 4, "invert_lr": False},
        base_movespeed=33.0,
        bee_count=50,
        sprinkler_type="supreme",
        convert_bag_pct=92.0,
        convert_balloon_mins=20.0,
        token_weights=w,
        duped_weights=_base_duped_weights(1.40),
        distance_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=1.30),
                CurvePoint(x=12, y=1.15),
                CurvePoint(x=24, y=0.85),
                CurvePoint(x=38, y=0.45),
                CurvePoint(x=52, y=0.18),
            ],
        ),
        cluster_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=0.0),
                CurvePoint(x=2, y=14.0),
                CurvePoint(x=5, y=38.0),
                CurvePoint(x=8, y=58.0),
            ],
        ),
        tether_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=0.0),
                CurvePoint(x=18, y=4.0),
                CurvePoint(x=28, y=30.0),
                CurvePoint(x=40, y=85.0),
            ],
        ),
        ttl_urgency_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0.0, y=0.20),
                CurvePoint(x=1.0, y=1.60),
                CurvePoint(x=2.5, y=1.28),
                CurvePoint(x=5.0, y=1.0),
                CurvePoint(x=10.0, y=0.90),
            ],
        ),
        rules=[
            GatherRule(
                id="red_scorch_window",
                name="Scorch Star Flame Overdrive",
                conditions=[RuleCondition(metric="scorch_star_active", op=">=", value=1)],
                effect_type="multiply",
                target_tokens=["flame_fuel", "scorch_flame_ring", "red_boost", "inferno", "token_link", "precise_target"],
                multiplier=2.8,
                description="Max out flame rings, red boosts, and links during Scorch Star.",
            ),
            GatherRule(
                id="red_precise_urgency",
                name="Precise Target Sniper Priority",
                conditions=[RuleCondition(metric="active_precise_targets", op=">=", value=1)],
                effect_type="preempt_priority",
                target_tokens=["precise_target"],
                additive=95.0,
                description="Preempt routine boosts to finish all 3 Precise targets for Super-Crit!",
            ),
            GatherRule(
                id="red_melody_keep",
                name="Refresh Melody Before Burn",
                conditions=[RuleCondition(metric="melody_active", op="==", value=0)],
                effect_type="multiply",
                target_tokens=["melody"],
                multiplier=1.65,
                description="Keep +100% crit power active for Red Super-Crits.",
            ),
        ],
        planter_config=PlanterConfig(
            enabled=True,
            owned_planters=["heat_treated", "pesticide", "petal", "red_clay", "tacky", "planter_of_plenty"],
            target_nectars={"invigorating": 100, "refreshing": 95, "motivating": 95, "satisfying": 65, "comforting": 40},
        ),
        quest_config=QuestConfig(enabled=True, enabled_givers=["riley_bee", "polar_bear"], enable_bug_runs=False),
        dispenser_config=DispenserConfig(enabled=True, enabled_dispensers=["wealth_clock", "strawberry", "glue", "coconut", "ant_pass", "mondo_chick"]),
        vichop_config=VicHopConfig(enabled=True, mode="night_interrupt"),
        beesmas_config=BeesmasConfig(),
        updated_at=time.time(),
    )


def build_white_gummy_vector() -> HiveProfile:
    w = _base_weights()
    w.update({
        "triangulate": 146.0,
        "mark_surge": 128.0,
        "gummy_morph": 134.0,
        "duped_ability": 138.0,
        "coconut_drop": 124.0,
        "token_link": 136.0,
        "pollen_mark": 116.0,
        "honey_mark": 112.0,
        "white_boost": 100.0,
        "baby_love": 108.0,
        "inspire": 114.0,
        "melody": 100.0,
        "focus": 94.0,
        "haste": 80.0,
        "fuzz_bomb": 90.0,
        "bomb_plus": 64.0,
        "blue_boost": 24.0,
        "red_boost": 24.0,
        "inflate_balloons": 24.0,
        "bloom": 108.0,
        "bloom_petal": 120.0,
        "shooting_star": 138.0,
        "festive_gift": 118.0,
        "gingerbread_bear": 144.0,
        "snowflake_token": 76.0,
    })
    return HiveProfile(
        id="white_gummy_vector",
        name="White Hive — Gummyballer & Vector Meta",
        description="Engineered for Spider/Pineapple/Coconut: Mark overlap centroid tracking, Triangulate triangle alignment, Duped ability priority, and Gummy Star bursts.",
        hive_color="white",
        primary_field="Spider",
        rotation_fields=["Spider", "Pineapple", "Coconut"],
        pattern_name="super_cat",
        pattern_params={"size": 0.9, "reps": 3, "invert_lr": False},
        base_movespeed=32.0,
        bee_count=50,
        sprinkler_type="supreme",
        convert_bag_pct=96.0,
        convert_balloon_mins=25.0,
        token_weights=w,
        duped_weights=_base_duped_weights(1.55),
        distance_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=1.32),
                CurvePoint(x=12, y=1.18),
                CurvePoint(x=24, y=0.90),
                CurvePoint(x=38, y=0.50),
                CurvePoint(x=54, y=0.22),
            ],
        ),
        cluster_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=0.0),
                CurvePoint(x=2, y=18.0),
                CurvePoint(x=4, y=42.0),
                CurvePoint(x=7, y=72.0),
            ],
        ),
        tether_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=0.0),
                CurvePoint(x=17, y=3.0),
                CurvePoint(x=26, y=26.0),
                CurvePoint(x=38, y=78.0),
            ],
        ),
        ttl_urgency_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0.0, y=0.20),
                CurvePoint(x=0.9, y=1.48),
                CurvePoint(x=2.4, y=1.22),
                CurvePoint(x=5.0, y=1.0),
                CurvePoint(x=10.0, y=0.92),
            ],
        ),
        rules=[
            GatherRule(
                id="white_gummy_star_burst",
                name="Gummy Star Goo & Mark Overdrive",
                conditions=[RuleCondition(metric="gummy_star_active", op=">=", value=1)],
                effect_type="multiply",
                target_tokens=["gummy_morph", "triangulate", "mark_surge", "pollen_mark", "honey_mark", "duped_ability", "coconut_drop", "token_link"],
                multiplier=2.6,
                description="Amplify Triangulate, marks, duped tokens, and goo drops during Gummy Star.",
            ),
            GatherRule(
                id="white_duped_boost",
                name="Digital Bee Duped Token Hunter",
                conditions=[RuleCondition(metric="is_duped", op=">=", value=1)],
                effect_type="add",
                additive=65.0,
                description="Favor elevated Duped tokens for stacked Mark/Gummy multipliers.",
            ),
            GatherRule(
                id="white_mark_cluster",
                name="Dense Mark Intersection Bonus",
                conditions=[RuleCondition(metric="active_marks", op=">=", value=2)],
                effect_type="multiply",
                target_tokens=["triangulate", "mark_surge"],
                multiplier=1.6,
                description="Prioritize Triangulate & Mark Surge whenever 2+ marks overlap.",
            ),
        ],
        planter_config=PlanterConfig(
            enabled=True,
            owned_planters=["petal", "planter_of_plenty", "pesticide", "hydroponic", "heat_treated", "tacky"],
            target_nectars={"satisfying": 100, "motivating": 95, "refreshing": 90, "comforting": 85, "invigorating": 80},
        ),
        quest_config=QuestConfig(enabled=True, enabled_givers=["spirit_bear", "polar_bear"], enable_bug_runs=False),
        dispenser_config=DispenserConfig(enabled=True, enabled_dispensers=["wealth_clock", "glue", "coconut", "royal_jelly", "mondo_chick"]),
        vichop_config=VicHopConfig(enabled=True, mode="night_interrupt"),
        beesmas_config=BeesmasConfig(),
        updated_at=time.time(),
    )


def build_mixed_progression() -> HiveProfile:
    w = _base_weights()
    w.update({
        "token_link": 122.0,
        "inspire": 108.0,
        "baby_love": 106.0,
        "melody": 98.0,
        "focus": 92.0,
        "haste": 86.0,
        "fuzz_bomb": 84.0,
        "bomb_plus": 74.0,
        "blue_boost": 78.0,
        "red_boost": 78.0,
        "white_boost": 76.0,
        "bear_morph": 96.0,
        "precise_target": 118.0,
        "triangulate": 108.0,
        "inflate_balloons": 94.0,
        "royal_jelly": 60.0,
        "treat": 36.0,
        "stinger": 135.0,
        "bloom": 104.0,
        "bloom_petal": 114.0,
        "shooting_star": 132.0,
        "festive_gift": 116.0,
        "gingerbread_bear": 140.0,
        "snowflake_token": 84.0,
    })
    return HiveProfile(
        id="mixed_progression",
        name="Mixed Hive — All-Round Progression",
        description="Balanced early-to-midgame macro rotating across key fields with quests, mob bug runs, Smart Planters+, dispensers, and Night Vic Hop enabled.",
        hive_color="mixed",
        primary_field="Mountain Top",
        rotation_fields=["Mountain Top", "Pine Tree", "Pepper", "Coconut", "Rose", "Spider"],
        pattern_name="e_lol",
        pattern_params={"size": 1.0, "reps": 3, "invert_lr": False},
        base_movespeed=28.0,
        bee_count=35,
        sprinkler_type="diamond",
        convert_bag_pct=90.0,
        convert_balloon_mins=15.0,
        token_weights=w,
        duped_weights=_base_duped_weights(1.30),
        distance_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=1.25),
                CurvePoint(x=12, y=1.10),
                CurvePoint(x=24, y=0.80),
                CurvePoint(x=38, y=0.45),
                CurvePoint(x=54, y=0.20),
            ],
        ),
        cluster_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=0.0),
                CurvePoint(x=2, y=12.0),
                CurvePoint(x=5, y=32.0),
                CurvePoint(x=9, y=50.0),
            ],
        ),
        tether_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0, y=0.0),
                CurvePoint(x=20, y=3.0),
                CurvePoint(x=32, y=28.0),
                CurvePoint(x=44, y=75.0),
            ],
        ),
        ttl_urgency_curve=CurveSpec(
            kind="piecewise",
            points=[
                CurvePoint(x=0.0, y=0.25),
                CurvePoint(x=1.0, y=1.35),
                CurvePoint(x=3.0, y=1.15),
                CurvePoint(x=6.0, y=1.0),
            ],
        ),
        rules=[
            GatherRule(
                id="mixed_haste_keep",
                name="Build Early Haste Momentum",
                conditions=[RuleCondition(metric="haste_stacks", op="<", value=5)],
                effect_type="multiply",
                target_tokens=["haste"],
                multiplier=1.55,
                description="Prioritize Haste tokens until reaching 5+ stacks for faster coverage.",
            ),
            GatherRule(
                id="mixed_bag_link",
                name="Grab Token Links Before Full Bag",
                conditions=[RuleCondition(metric="bag_pct", op=">=", value=75)],
                effect_type="multiply",
                target_tokens=["token_link", "honey_mark"],
                multiplier=1.5,
                description="Sweep remaining tokens & convert on Honey Marks as bag fills.",
            ),
        ],
        planter_config=PlanterConfig(
            enabled=True,
            owned_planters=["plastic", "candy", "blue_clay", "red_clay", "tacky", "pesticide"],
            target_nectars={"comforting": 85, "motivating": 85, "satisfying": 85, "refreshing": 85, "invigorating": 85},
        ),
        quest_config=QuestConfig(enabled=True, enabled_givers=["polar_bear", "bucko_bee", "riley_bee", "black_bear", "brown_bear"], enable_bug_runs=True),
        dispenser_config=DispenserConfig(enabled=True, enabled_dispensers=["wealth_clock", "blueberry", "strawberry", "treat", "glue", "royal_jelly", "coconut", "mondo_chick"]),
        vichop_config=VicHopConfig(enabled=True, mode="night_interrupt"),
        beesmas_config=BeesmasConfig(),
        updated_at=time.time(),
    )


def default_profiles() -> dict[str, HiveProfile]:
    return {
        p.id: p
        for p in (
            build_blue_pine_meta(),
            build_red_scorch_precise(),
            build_white_gummy_vector(),
            build_mixed_progression(),
        )
    }


def ensure_default_profile_files(profiles_dir: Path) -> None:
    """Write the 4 built-in preset JSON files if missing."""
    profiles_dir.mkdir(parents=True, exist_ok=True)
    for pid, profile in default_profiles().items():
        path = profiles_dir / f"{pid}.json"
        if not path.exists():
            path.write_text(json.dumps(profile.model_dump(), indent=2), encoding="utf-8")
