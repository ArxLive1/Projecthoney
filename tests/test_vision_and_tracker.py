"""Tests for simulator rendering, HybridCVDetector, TokenTracker, and HUDAnalyzer."""

from __future__ import annotations

import numpy as np

from revmacro.adapters.simulator import SimToken, SimulatedBSSAdapter
from revmacro.core.models import DetectedObject
from revmacro.vision.detector import HybridCVDetector
from revmacro.vision.hud import HUDAnalyzer
from revmacro.vision.tracker import TokenTracker, is_token_reachable


def test_cv_detector_finds_tokens_and_sprinkler():
    sim = SimulatedBSSAdapter(field_name="Pine Tree", hive_color="blue", seed=7)
    frame = sim.capture_frame()
    assert frame.shape == (380, 640, 3)

    det = HybridCVDetector()
    objs = det.detect(frame, field_name="Pine Tree")
    assert len(objs) >= 6
    sprink = det.detect_sprinkler_px(frame)
    assert sprink is not None


def test_tracker_persists_ids_decays_ttl_and_checks_reachability():
    tracker = TokenTracker()
    d1 = [DetectedObject(token_class="token_link", x=2.0, z=3.0, bbox=(10, 10, 24, 24), confidence=0.9)]
    t1 = tracker.update(d1, now=100.0)
    assert len(t1) == 1
    tid = t1[0].track_id
    initial_ttl = t1[0].estimated_ttl_sec

    d2 = [DetectedObject(token_class="token_link", x=2.5, z=3.2, bbox=(12, 11, 26, 25), confidence=0.92)]
    t2 = tracker.update(d2, now=100.4)
    assert len(t2) == 1
    assert t2[0].track_id == tid
    assert t2[0].estimated_ttl_sec < initial_ttl
    assert t2[0].vx > 0

    # Reachable close token vs unreachable expiring token
    assert is_token_reachable(t2[0], (0.0, 0.0), player_speed_studs_per_sec=30.0)
    far = t2[0].model_copy(update={"x": 80.0, "z": 80.0, "estimated_ttl_sec": 0.4})
    assert not is_token_reachable(far, (0.0, 0.0), player_speed_studs_per_sec=28.0)


def test_hud_analyzer_bag_fill_and_night_detection():
    sim = SimulatedBSSAdapter(field_name="Rose", hive_color="red", seed=11)
    sim.bag_pollen = sim.bag_capacity * 0.6
    hud = HUDAnalyzer()

    day_frame = sim.capture_frame()
    day_bag = hud.measure_bag_pct(day_frame)
    assert 50.0 <= day_bag <= 70.0
    assert hud.measure_ambient_luminance(day_frame) > 0.5
    assert hud.analyze(day_frame).is_night is False

    sim.trigger_night(spawn_vic=True)
    night_frame = sim.capture_frame()
    assert hud.measure_ambient_luminance(night_frame) < 0.20
    assert hud.analyze(night_frame).is_night is True


def test_simulator_collect_hazard_token_does_not_crash():
    sim = SimulatedBSSAdapter(field_name="Cactus", hive_color="mixed", seed=3)
    spike = SimToken(sim_id=999, token_class="vicious_spike", x=0.0, z=0.0, ttl_sec=5.0)
    sim._collect_single(spike)
    events = sim.drain_events()
    assert any(e["kind"] == "hazard_hit" for e in events)
