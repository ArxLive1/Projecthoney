"""Tests for Smart Planters+ fault isolation, Dispensers, Vic Hop, and MacroOrchestrator."""

from __future__ import annotations

import time

from revmacro.automation.dispensers import DispenserManager
from revmacro.automation.planters import PlanterManager
from revmacro.automation.vichop import VicHopController
from revmacro.core.models import DispenserConfig, FieldMechanicState, HUDState, PlanterConfig, VicHopConfig
from revmacro.core.orchestrator import MacroOrchestrator


def test_planter_missing_slot_does_not_stall_other_slots():
    pm = PlanterManager()
    now = time.time()
    pm.mark_slot_missing(0, "Planter disappeared")
    pm.slots[1].status = "ready"
    pm.slots[2].status = "growing"
    pm.slots[2].ready_at = now + 3600

    cfg = PlanterConfig(auto_replant=True)
    actions = pm.harvest_ready_slots(cfg, now=now)
    kinds = {(a["slot"], a["action"]) for a in actions}
    assert (0, "recover_missing") in kinds
    assert (1, "harvest") in kinds
    assert (1, "plant") in kinds
    # Slot 2 remained untouched and growing
    assert pm.slots[2].status == "growing"


def test_planter_recommendations_respect_nectar_deficits():
    pm = PlanterManager()
    pm.nectars["invigorating"] = 10.0
    pm.nectars["comforting"] = 95.0
    cfg = PlanterConfig(
        target_nectars={
            "comforting": 100,
            "motivating": 50,
            "satisfying": 50,
            "refreshing": 50,
            "invigorating": 100,
        }
    )
    recs = pm.recommend_placements(cfg, count=3)
    assert len(recs) == 3
    assert recs[0]["nectar"] == "invigorating"


def test_dispenser_cooldown_tracking():
    dm = DispenserManager()
    cfg = DispenserConfig(enabled=True, enabled_dispensers=["wealth_clock", "coconut"])
    ready = dm.get_ready(cfg, bee_count=40)
    assert "wealth_clock" in ready
    dm.mark_claimed("wealth_clock")
    assert "wealth_clock" not in dm.get_ready(cfg, bee_count=40)


def test_vichop_preempts_on_night_and_deduplicates_servers():
    vh = VicHopController()
    cfg = VicHopConfig(enabled=True, mode="night_interrupt")
    assert not vh.should_preempt(cfg, HUDState(is_night=False, ambient_luminance=0.88), FieldMechanicState())
    assert vh.should_preempt(cfg, HUDState(is_night=True, ambient_luminance=0.25), FieldMechanicState())

    s1 = vh.hop_server()
    s2 = vh.hop_server()
    assert s1 != s2
    assert len(vh.visited_servers) == 2


def test_orchestrator_step_night_preempt_and_emergency_stop():
    orch = MacroOrchestrator()
    orch.start()
    snap1 = orch.step_once(dt=0.05)
    assert snap1.mode == "running"
    assert snap1.vision_count >= 1

    orch.trigger_night_test()
    snap_night = orch.step_once(dt=0.05)
    assert snap_night.active_task == "vichop"

    orch.emergency_stop()
    assert orch.mode == "emergency_stopped"
