"""Tests for Beesmas 2026 & Blooms tokens, routing, HUD modes, simulator, scorer, manager, and API."""

from __future__ import annotations

import copy
import time
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from revmacro.adapters.simulator import FRAME_H, FRAME_W, SimulatedBSSAdapter
from revmacro.automation.beesmas import BeesmasManager
from revmacro.core.bss_data import BEESMAS_STATIONS, QUEST_GIVERS, TOKENS
from revmacro.core.models import (
    BeesmasConfig,
    FieldMechanicState,
    HiveProfile,
    HUDState,
    TrackedToken,
)
from revmacro.gather.presets import build_blue_pine_meta
from revmacro.gather.scorer import AIGatherScorer
from revmacro.navigation.pathfinder import NoResetPathfinder
from revmacro.vision.detector import HybridCVDetector
from revmacro.vision.hud import HUDAnalyzer

REPO_ROOT = Path(__file__).resolve().parent.parent

BEESMAS_TOKEN_IDS = (
    "bloom",
    "bloom_petal",
    "shooting_star",
    "festive_gift",
    "snowflake_token",
    "gingerbread_bear",
)

EXPECTED_BEESMAS_NODES = (
    "Beesmas:Stockings",
    "Beesmas:HoneyWreath",
    "Beesmas:Feast",
    "Beesmas:GingerbreadHouse",
    "Beesmas:SnowMachine",
    "Beesmas:HoneydayCandles",
    "Beesmas:Samovar",
    "Beesmas:LidArt",
    "Beesmas:GummyBeacon",
)

SPRINKLER_RGB = (16, 224, 212)


def _l1_rgb(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def _make_bar_frame(fill_pct: float, y_range: tuple[int, int], *, night: bool = False) -> np.ndarray:
    """Create a synthetic 640x380 RGB frame with a pollen bar only in y_range."""
    bg = (20, 24, 38) if night else (148, 178, 206)
    frame = np.empty((FRAME_H, FRAME_W, 3), dtype=np.uint8)
    frame[:, :] = bg
    x0, x1 = 180, 460
    y0, y1 = y_range
    frame[y0:y1, x0:x1] = (32, 32, 36)
    fill_x1 = int(x0 + (x1 - x0) * (fill_pct / 100.0))
    if fill_x1 > x0:
        bar_color = (232, 72, 58) if fill_pct > 90.0 else (240, 188, 52)
        frame[y0:y1, x0:fill_x1] = bar_color
    return frame


def test_pairwise_l1_rgb_separation_includes_beesmas_and_sprinkler() -> None:
    for tid in BEESMAS_TOKEN_IDS:
        assert tid in TOKENS, f"Missing Beesmas token '{tid}'"
        assert TOKENS[tid].category == "beesmas"

    entries: list[tuple[str, tuple[int, int, int]]] = [
        (tid, spec.rgb) for tid, spec in TOKENS.items()
    ]
    entries.append(("__sprinkler__", SPRINKLER_RGB))

    collisions: list[tuple[str, str, int]] = []
    for i in range(len(entries)):
        name_a, rgb_a = entries[i]
        for j in range(i + 1, len(entries)):
            name_b, rgb_b = entries[j]
            if name_a not in BEESMAS_TOKEN_IDS and name_b not in BEESMAS_TOKEN_IDS:
                continue
            dist = _l1_rgb(rgb_a, rgb_b)
            if dist <= 50:
                collisions.append((name_a, name_b, dist))

    assert not collisions, f"Beesmas RGB L1 separation <= 50 found: {collisions}"


def test_pathfinder_routes_to_all_beesmas_stations_and_bee_bear() -> None:
    assert "bee_bear" in QUEST_GIVERS
    assert QUEST_GIVERS["bee_bear"].node_id == "Quest:BeeBear"
    assert len(BEESMAS_STATIONS) == 9
    assert {s.node_id for s in BEESMAS_STATIONS.values()} == set(EXPECTED_BEESMAS_NODES)

    pf = NoResetPathfinder()
    targets = (*EXPECTED_BEESMAS_NODES, "Quest:BeeBear")
    for start in ("Hive", "Field:Pine Tree"):
        for goal in targets:
            route = pf.find_route(start, goal, bee_count=50, allow_cannons=True)
            assert route["found"] is True, f"No route from {start} to {goal}"
            assert route["uses_reset"] is False, f"Route from {start} to {goal} used reset"


def test_legacy_profile_without_beesmas_config_loads_defaults() -> None:
    profile = build_blue_pine_meta()
    legacy_payload = copy.deepcopy(profile.model_dump())
    legacy_payload.pop("beesmas_config", None)
    assert "beesmas_config" not in legacy_payload

    loaded = HiveProfile.model_validate(legacy_payload)
    assert isinstance(loaded.beesmas_config, BeesmasConfig)
    assert loaded.beesmas_config.enabled is True
    assert loaded.beesmas_config.menu_layout_mode == "auto"
    assert loaded.beesmas_config.pinned_quests_hud is True
    assert loaded.beesmas_config.prioritize_blooms is True
    assert loaded.beesmas_config.bloom_shaker_slot == 4


def test_hud_analyzer_layout_modes_night_border_and_modal_detection() -> None:
    hud = HUDAnalyzer()

    classic_frame = _make_bar_frame(60.0, (22, 26))
    shifted_frame = _make_bar_frame(60.0, (28, 32))

    assert 55.0 <= hud.measure_bag_pct(classic_frame, menu_layout_mode="classic_list") <= 65.0
    assert 55.0 <= hud.measure_bag_pct(classic_frame, menu_layout_mode="auto") <= 65.0
    assert hud.measure_bag_pct(classic_frame, menu_layout_mode="grid_view") < 5.0

    assert 55.0 <= hud.measure_bag_pct(shifted_frame, menu_layout_mode="grid_view") <= 65.0
    assert 55.0 <= hud.measure_bag_pct(shifted_frame, menu_layout_mode="auto") <= 65.0
    assert hud.measure_bag_pct(shifted_frame, menu_layout_mode="classic_list") < 5.0

    # Normal simulated frame: modal must be False and outer sky border stays untouched
    sim = SimulatedBSSAdapter(field_name="Pine Tree", hive_color="blue", seed=17)
    sim.spawn_blooms(2)
    sim.bag_pollen = sim.bag_capacity * 0.5
    day_frame = sim.capture_frame()
    assert hud.detect_grid_view_modal(day_frame) is False
    assert 45.0 <= hud.measure_bag_pct(day_frame, menu_layout_mode="auto") <= 55.0
    assert np.all(day_frame[:12, :, :] == np.array([148, 178, 206], dtype=np.uint8))
    assert np.all(day_frame[368:, :, :] == np.array([148, 178, 206], dtype=np.uint8))

    # Night frame with Blooms active must preserve border luminance < 0.20
    sim.trigger_night(spawn_vic=True)
    night_frame = sim.capture_frame()
    assert np.all(night_frame[:12, :, :] == np.array([20, 24, 38], dtype=np.uint8))
    assert np.all(night_frame[368:, :, :] == np.array([20, 24, 38], dtype=np.uint8))
    assert hud.measure_ambient_luminance(night_frame) < 0.20
    assert hud.analyze(night_frame, menu_layout_mode="auto").is_night is True

    # Synthetic opaque Grid View modal covering [90:290, 140:500]
    modal_frame = day_frame.copy()
    modal_frame[90:290, 140:500] = (118, 120, 124)
    assert hud.detect_grid_view_modal(modal_frame) is True


def test_simulator_blooms_cv_detection_pop_drops_and_scorer_bonuses() -> None:
    sim = SimulatedBSSAdapter(field_name="Pine Tree", hive_color="blue", seed=23)
    sim.beesmas_enabled = True
    sim.tokens.clear()
    sim.blooms.clear()

    spawned = sim.spawn_blooms(1)
    assert len(spawned) == 1
    bloom = spawned[0]
    bloom.x, bloom.z = 12.0, 8.0
    sim.player_x, sim.player_z = -12.0, -8.0
    sim.sprinkler_x, sim.sprinkler_z = -10.0, 10.0

    frame = sim.capture_frame()
    det = HybridCVDetector()
    objs = det.detect(frame, field_name="Pine Tree")
    assert any(d.token_class == "bloom" for d in objs), (
        f"Expected CV detector to find 'bloom', got {[d.token_class for d in objs]}"
    )

    # Pop a level >= 3 bloom and verify bloom_petal + shooting_star spawn (or are immediately collected)
    bloom.level = 3
    bloom.hp = 1.0
    sim.player_x, sim.player_z = bloom.x, bloom.z
    sim.drain_events()
    sim.step_physics(0.1)

    events = sim.drain_events()
    assert any(e.get("kind") == "bloom_popped" for e in events)
    seen_classes = {t.token_class for t in sim.tokens} | {
        str(e.get("token_class")) for e in events if e.get("kind") == "token"
    }
    assert "bloom_petal" in seen_classes
    assert "shooting_star" in seen_classes

    # Verify AIGatherScorer priority bonuses for Blooms and Festive Gifts / Gingerbread
    scorer = AIGatherScorer()
    hud = HUDState(effective_movespeed=34.0)
    mech = FieldMechanicState()

    for tc in ("bloom", "bloom_petal", "shooting_star"):
        tok = [TrackedToken(track_id=1, token_class=tc, x=6.0, z=0.0, estimated_ttl_sec=6.0)]
        p_on = build_blue_pine_meta()
        p_on.beesmas_config.enabled = True
        p_on.beesmas_config.prioritize_blooms = True
        p_off = build_blue_pine_meta()
        p_off.beesmas_config.enabled = True
        p_off.beesmas_config.prioritize_blooms = False
        dec_on = scorer.decide(p_on, tok, (0.0, 0.0), (0.0, 0.0), hud, mech)
        dec_off = scorer.decide(p_off, tok, (0.0, 0.0), (0.0, 0.0), hud, mech)
        assert dec_on.winning_token is not None and dec_off.winning_token is not None
        assert dec_on.winning_token.total_score > dec_off.winning_token.total_score, f"No boost for {tc}"

    for tc in ("festive_gift", "gingerbread_bear"):
        tok = [TrackedToken(track_id=2, token_class=tc, x=6.0, z=0.0, estimated_ttl_sec=6.0)]
        p_on = build_blue_pine_meta()
        p_on.beesmas_config.enabled = True
        p_on.beesmas_config.festive_gift_priority = True
        p_off = build_blue_pine_meta()
        p_off.beesmas_config.enabled = True
        p_off.beesmas_config.festive_gift_priority = False
        dec_on = scorer.decide(p_on, tok, (0.0, 0.0), (0.0, 0.0), hud, mech)
        dec_off = scorer.decide(p_off, tok, (0.0, 0.0), (0.0, 0.0), hud, mech)
        assert dec_on.winning_token is not None and dec_off.winning_token is not None
        assert dec_on.winning_token.total_score > dec_off.winning_token.total_score, f"No boost for {tc}"


def test_beesmas_manager_cooldowns_claim_all_and_bloom_shaker() -> None:
    mgr = BeesmasManager()
    now = time.time()
    cfg = BeesmasConfig(enabled=True, auto_bloom_shaker=True, bloom_shaker_slot=4)

    ready = mgr.get_ready_stations(cfg, bee_count=50, now=now)
    assert set(ready) == {"stockings", "honey_wreath", "gingerbread_house"}

    claimed = mgr.claim_all_ready(cfg, bee_count=50, now=now)
    assert len(claimed) == 3
    assert mgr.stations_claimed == 3
    assert mgr.gingerbread_claimed >= 2
    assert mgr.snowflakes_collected >= 1
    assert mgr.get_ready_stations(cfg, bee_count=50, now=now) == []

    # After 30+ min (1801s), honey_wreath (30m) and initial +900s stations become ready
    later_ready = mgr.get_ready_stations(cfg, bee_count=50, now=now + 1801.0)
    assert "honey_wreath" in later_ready
    assert "samovar" in later_ready

    # Bloom Shaker 180s cooldown
    assert mgr.can_use_bloom_shaker(cfg, now=now) is True
    shaker = mgr.trigger_bloom_shaker(cfg, now=now)
    assert shaker["triggered"] is True
    assert shaker["slot"] == 4
    assert shaker["cooldown_sec"] == 180.0
    assert mgr.can_use_bloom_shaker(cfg, now=now + 10.0) is False
    assert mgr.can_use_bloom_shaker(cfg, now=now + 179.9) is False
    assert mgr.can_use_bloom_shaker(cfg, now=now + 180.0) is True

    exported = mgr.export_state(cfg, bee_count=50, now=now + 60.0)
    assert len(exported["stations"]) == 9
    assert exported["bloom_shaker_ready"] is False
    assert exported["bloom_shaker_cooldown_sec"] > 0


def test_beesmas_fastapi_endpoints() -> None:
    from revmacro.server import app, orchestrator  # noqa: PLC0415

    active_id = orchestrator.store.active_profile_id
    profile_path = orchestrator.store.profiles_dir / f"{active_id}.json"
    orig_bytes = profile_path.read_bytes() if profile_path.is_file() else None
    orig_cfg = orchestrator.active_profile().beesmas_config.model_copy(deep=True)
    orig_sim_enabled = orchestrator.sim.beesmas_enabled
    orig_next_ready = dict(orchestrator.beesmas.next_ready_at)
    orig_shaker_ready = orchestrator.beesmas.bloom_shaker_ready_at
    orig_counters = (
        orchestrator.beesmas.stations_claimed,
        orchestrator.beesmas.gingerbread_claimed,
        orchestrator.beesmas.snowflakes_collected,
        orchestrator.beesmas.blooms_popped,
        orchestrator.beesmas.samovar_uses,
    )

    try:
        with TestClient(app) as client:
            r_meta = client.get("/api/meta")
            assert r_meta.status_code == 200
            meta = r_meta.json()
            assert meta["credits"] == "ARX"
            assert len(meta["fields"]) == 17
            assert len(meta["planters"]) == 14
            assert len(meta["beesmas_stations"]) == 9

            r_ctrl = client.post("/api/control", json={"action": "trigger_blooms"})
            assert r_ctrl.status_code == 200
            ctrl = r_ctrl.json()
            assert len(ctrl["mechanics"]["blooms"]) >= 1

            r_auto = client.get("/api/automation")
            assert r_auto.status_code == 200
            auto = r_auto.json()
            assert "beesmas" in auto
            assert "beesmas_config" in auto
            assert len(auto["beesmas"]["stations"]) == 9

            r_mode = client.post(
                "/api/automation/toggle",
                json={"section": "beesmas", "menu_layout_mode": "grid_view"},
            )
            assert r_mode.status_code == 200
            assert r_mode.json()["beesmas_config"]["menu_layout_mode"] == "grid_view"

            r_claim = client.post(
                "/api/automation/toggle",
                json={"section": "beesmas", "action": "claim_ready"},
            )
            assert r_claim.status_code == 200
            assert r_claim.json()["beesmas"]["counters"]["stations_claimed"] >= 1

            r_shaker = client.post(
                "/api/automation/toggle",
                json={"section": "beesmas", "action": "use_bloom_shaker"},
            )
            assert r_shaker.status_code == 200
            shaker_data = r_shaker.json()
            assert shaker_data["beesmas"]["bloom_shaker_cooldown_sec"] > 0
            assert any(e.get("triggered") is True for e in shaker_data["events"])

            before_enabled = "gummy_beacon" in shaker_data["beesmas_config"]["enabled_stations"]
            r_tog = client.post(
                "/api/automation/toggle",
                json={"section": "beesmas", "action": "toggle_station", "station_id": "gummy_beacon"},
            )
            assert r_tog.status_code == 200
            after_enabled = "gummy_beacon" in r_tog.json()["beesmas_config"]["enabled_stations"]
            assert after_enabled != before_enabled
    finally:
        profile = orchestrator.active_profile()
        profile.beesmas_config = orig_cfg
        orchestrator.sim.beesmas_enabled = orig_sim_enabled
        orchestrator.beesmas.next_ready_at = orig_next_ready
        orchestrator.beesmas.bloom_shaker_ready_at = orig_shaker_ready
        (
            orchestrator.beesmas.stations_claimed,
            orchestrator.beesmas.gingerbread_claimed,
            orchestrator.beesmas.snowflakes_collected,
            orchestrator.beesmas.blooms_popped,
            orchestrator.beesmas.samovar_uses,
        ) = orig_counters
        if orig_bytes is not None:
            profile_path.write_bytes(orig_bytes)
            orchestrator.store._profiles[active_id] = HiveProfile.model_validate_json(
                orig_bytes.decode("utf-8")
            )
