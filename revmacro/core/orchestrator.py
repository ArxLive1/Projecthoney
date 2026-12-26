"""Master async priority orchestrator driving adapters, vision, AI gather, nav & tasks."""

from __future__ import annotations

import asyncio
import math
import time
from typing import Any, Callable

from revmacro.adapters.desktop import DesktopHardwareAdapter
from revmacro.adapters.simulator import SimulatedBSSAdapter
from revmacro.automation.beesmas import BeesmasManager
from revmacro.automation.dispensers import DispenserManager
from revmacro.automation.planters import PlanterManager
from revmacro.automation.quests import QuestManager
from revmacro.automation.vichop import VicHopController
from revmacro.core.bss_data import FIELDS
from revmacro.core.config import ProfileStore
from revmacro.core.models import (
    GatherDecision,
    HiveProfile,
    MacroMode,
    TaskKind,
    TelemetrySnapshot,
)
from revmacro.core.webhooks import SessionTracker
from revmacro.gather.scorer import AIGatherScorer
from revmacro.navigation.pathfinder import NoResetPathfinder
from revmacro.patterns.engine import PatternEngine
from revmacro.vision.detector import HybridCVDetector
from revmacro.vision.hud import HUDAnalyzer
from revmacro.vision.tracker import TokenTracker


class MacroOrchestrator:
    """Coordinates the 20Hz capture→detect→track→score→act loop with priority preemption."""

    def __init__(self, store: ProfileStore | None = None) -> None:
        self.store = store or ProfileStore()
        profile = self.store.get_active()

        self.mode: MacroMode = "idle"
        self.active_task: TaskKind = "gather"
        self.task_detail: str = f"Ready in {profile.primary_field}"

        self.sim = SimulatedBSSAdapter(
            field_name=profile.primary_field,
            hive_color=profile.hive_color,
            base_movespeed=profile.base_movespeed,
            seed=42,
        )
        self.sim.beesmas_enabled = profile.beesmas_config.enabled
        self.desktop = DesktopHardwareAdapter(
            on_toggle_pause=self._hotkey_toggle,
            on_emergency_stop=self.emergency_stop,
        )
        self.adapter_name: str = "simulator"

        self.detector = HybridCVDetector()
        self.tracker = TokenTracker()
        self.hud_analyzer = HUDAnalyzer()
        self.scorer = AIGatherScorer()
        self.pattern_engine = PatternEngine(profile.pattern_name, profile.pattern_params)
        self.pathfinder = NoResetPathfinder()

        self.planters = PlanterManager()
        self.quests = QuestManager()
        self.dispensers = DispenserManager()
        self.beesmas = BeesmasManager()
        self.vichop = VicHopController(self.pathfinder)
        self.session = SessionTracker()

        self._last_decision: GatherDecision | None = None
        self._last_tokens = []
        self._subscribers: set[Callable[[TelemetrySnapshot], Any]] = set()
        self._loop_task: asyncio.Task[None] | None = None
        self._dt = 0.05
        self._last_broadcast = 0.0
        self._balloon_elapsed_sec = 0.0

        self.session.log(f"Initialized Open Revolution Macro (Credits: ARX) with preset '{profile.name}'", category="system")

    def _hotkey_toggle(self) -> None:
        if self.mode == "running":
            self.pause()
        else:
            self.start()

    def active_profile(self) -> HiveProfile:
        return self.store.get_active()

    def switch_profile(self, profile_id: str) -> HiveProfile:
        profile = self.store.set_active(profile_id)
        self.sim.beesmas_enabled = profile.beesmas_config.enabled
        self.sim.configure(profile.primary_field, profile.hive_color, profile.base_movespeed)
        self.pattern_engine.clear_custom()
        self.pattern_engine.configure(profile.pattern_name, profile.pattern_params)
        self.tracker.reset()
        self._balloon_elapsed_sec = 0.0
        self.task_detail = f"Switched to {profile.name} ({profile.primary_field})"
        self.session.log(f"Loaded hive profile: {profile.name}", category="profile", level="success")
        return profile

    def execute_custom_pattern(self, script: str, start_macro: bool = False) -> dict[str, Any]:
        count = self.pattern_engine.load_custom_script(script, label="live_executor")
        if start_macro and self.mode != "running":
            self.start()
        self.task_detail = f"Executing custom macro script ({count} steps)"
        self.session.log(f"Executing custom macro script ({count} steps)", category="executor", level="success")
        return {"executed": True, "step_count": count, "mode": self.mode, "custom_active": True}

    def clear_custom_pattern(self) -> dict[str, Any]:
        profile = self.active_profile()
        self.pattern_engine.clear_custom()
        self.pattern_engine.configure(profile.pattern_name, profile.pattern_params)
        self.task_detail = f"Reverted to built-in pattern '{profile.pattern_name}'"
        self.session.log(f"Reverted to built-in pattern '{profile.pattern_name}'", category="executor", level="info")
        return {"custom_active": False, "pattern_name": profile.pattern_name}

    def switch_adapter(self, target: str) -> dict[str, Any]:
        if target not in ("simulator", "desktop"):
            raise ValueError("Adapter must be 'simulator' or 'desktop'")
        self.adapter_name = target
        if target == "desktop":
            self.desktop.start_hotkeys()
            diag = self.desktop.diagnostics()
            self.session.log("Switched adapter to Desktop Hardware (mss + pynput)", category="adapter", level="warn")
            return diag
        self.session.log("Switched adapter to Live BSS Physics Simulator", category="adapter", level="info")
        return self.sim.get_capabilities()

    def start(self) -> None:
        self.mode = "running"
        self.session.log("Macro started", category="control", level="success")

    def pause(self) -> None:
        if self.mode == "running":
            self.mode = "paused"
            self.desktop.emergency_stop()
            self.session.log("Macro paused", category="control", level="warn")

    def resume(self) -> None:
        if self.mode in ("paused", "idle", "emergency_stopped"):
            self.mode = "running"
            self.session.log("Macro resumed", category="control", level="success")

    def stop(self) -> None:
        self.mode = "idle"
        self.desktop.emergency_stop()
        self.session.log("Macro stopped", category="control", level="info")

    def emergency_stop(self) -> None:
        self.mode = "emergency_stopped"
        self.desktop.emergency_stop()
        self.session.log("EMERGENCY STOP triggered — all held keys released", category="safety", level="error")

    def trigger_night_test(self) -> None:
        self.sim.trigger_night(spawn_vic=True, duration_sec=28.0)
        self.session.log("Nightfall detected! Preempting for AI Vicious Bee Hop", category="vichop", level="warn")

    def trigger_bloom_test(self) -> list[dict[str, Any]]:
        """Spawn 2 test Beesmas Blooms in the simulator field."""
        spawned = self.sim.spawn_blooms(2)
        summary = ", ".join(f"Lv.{b.level} {b.rarity}" for b in spawned)
        self.session.log(f"Spawned {len(spawned)} test Blooms ({summary})", category="beesmas", level="info")
        return [
            {
                "id": b.bloom_id,
                "rarity": b.rarity,
                "level": b.level,
                "x": round(b.x, 2),
                "z": round(b.z, 2),
                "hp": round(b.hp, 1),
                "max_hp": b.max_hp,
                "ttl_sec": round(b.ttl_sec, 1),
            }
            for b in spawned
        ]

    def step_once(self, dt: float = 0.05) -> TelemetrySnapshot:
        """Execute one full capture → detect → track → score → act tick."""
        profile = self.active_profile()
        self.sim.beesmas_enabled = profile.beesmas_config.enabled
        self.pattern_engine.configure(profile.pattern_name, profile.pattern_params)
        self.session.ticks += 1
        now = time.time()

        if self.adapter_name == "simulator":
            if self.beesmas.can_use_bloom_shaker(profile.beesmas_config, now=now) and len(self.sim.blooms) == 0:
                shaker = self.beesmas.trigger_bloom_shaker(profile.beesmas_config, now=now)
                self.sim.spawn_blooms(3)
                self.session.log(
                    f"Auto-triggered Bloom Shaker (slot {shaker['slot']}) — spawned 3 Blooms",
                    category="beesmas",
                    level="success",
                )
            frame = self.sim.capture_frame()
            base_hud = self.sim.get_hud_state()
            hud = self.hud_analyzer.analyze(
                frame,
                base_hud=base_hud,
                menu_layout_mode=profile.beesmas_config.menu_layout_mode,
                pinned_quests_hud=profile.beesmas_config.pinned_quests_hud,
            )
            mechanics = self.sim.get_mechanic_state()
            player_pos = (self.sim.player_x, self.sim.player_z)
            sprinkler_pos = (self.sim.sprinkler_x, self.sim.sprinkler_z)
        else:
            frame = self.desktop.capture_frame()
            hud = self.hud_analyzer.analyze(
                frame,
                menu_layout_mode=profile.beesmas_config.menu_layout_mode,
                pinned_quests_hud=profile.beesmas_config.pinned_quests_hud,
            )
            mechanics = self.sim.get_mechanic_state()
            player_pos = (0.0, 0.0)
            sprinkler_pos = (0.0, 0.0)

        # Vision + Temporal Tracker
        detections = self.detector.detect(frame, field_name=self.sim.field_name)
        tracked = self.tracker.update(detections, now=now)
        self._last_tokens = tracked

        # Priority state machine:
        # 1. Vic Hop Night Interrupt > 2. Hive/Balloon Convert > 3. Ready Planter/Dispenser > 4. AI Gather
        if self.vichop.should_preempt(profile.vichop_config, hud, mechanics):
            self.active_task = "vichop"
            if mechanics.vicious_boss is not None:
                tx, tz = self.vichop.combat_step(profile.vichop_config, player_pos, mechanics, dt)
                self.task_detail = f"Fighting Vicious Bee (HP {mechanics.vicious_boss['hp']:.0f}%)"
                decision = GatherDecision(action="dodge_hazard", target_pos=(tx, tz), reason="Spike-dodge combat orbit around Vicious Bee")
            else:
                pat = self.vichop.patrol_step(profile.vichop_config, self.sim.field_name, profile.bee_count, dt)
                self.task_detail = f"Vic Hop patrol → {pat['target_field']}"
                decision = self.scorer.decide(profile, tracked, player_pos, sprinkler_pos, hud, mechanics)
        elif hud.bag_pct >= profile.convert_bag_pct or (
            self._balloon_elapsed_sec >= profile.convert_balloon_mins * 60.0 and self.adapter_name == "simulator"
        ):
            self.active_task = "convert"
            converted = self.sim.convert_at_hive()
            self._balloon_elapsed_sec = 0.0
            self.session.balloons_converted += 1
            self.task_detail = f"Converted {converted:,.0f} pollen at Hive"
            self.session.log(f"Hive convert complete (+{converted:,.0f} honey, blessing x{self.sim.balloon_blessing})", category="convert", level="success")
            decision = GatherDecision(action="return_sprinkler", target_pos=sprinkler_pos, reason="Returning to field after Hive conversion")
        else:
            self.active_task = "gather"
            self.vichop.state = "watching"
            self._balloon_elapsed_sec += dt
            pat_target = self.pattern_engine.next_target(sprinkler_pos, hud.effective_movespeed, dt)
            decision = self.scorer.decide(
                profile=profile,
                tokens=tracked,
                player_pos=player_pos,
                sprinkler_pos=sprinkler_pos,
                hud=hud,
                mechanics=mechanics,
                pattern_fallback=pat_target,
            )
            self.task_detail = decision.reason

        self._last_decision = decision

        # Actuate movement
        tx, tz = decision.target_pos
        dx = tx - player_pos[0]
        dz = tz - player_pos[1]
        dist = math.hypot(dx, dz)
        if self.adapter_name == "simulator":
            if dist > 0.25:
                self.sim.apply_movement(dx / dist, dz / dist, dt)
            else:
                self.sim.apply_movement(0.0, 0.0, dt)
            for ev in self.sim.drain_events():
                if ev["kind"] == "token":
                    self.session.record_token(ev["token_class"], ev["category"])
                    if ev["token_class"] == "gingerbread_bear":
                        self.beesmas.gingerbread_claimed += 1
                    elif ev["token_class"] == "snowflake_token":
                        self.beesmas.snowflakes_collected += 1
                elif ev["kind"] == "bloom_popped":
                    self.session.blooms_popped += 1
                    self.beesmas.blooms_popped += 1
                    self.session.log(
                        f"Popped Lv.{ev['level']} {ev['rarity']} Bloom!",
                        category="beesmas",
                        level="success",
                    )
                elif ev["kind"] == "precise_super_crit":
                    self.session.precise_super_crits += 1
                    self.session.log("Precise Bee 3/3 Super-Crit triggered!", category="gather", level="success")
                elif ev["kind"] == "triangulate_hit":
                    self.session.triangulate_hits += 1
                    self.session.log(f"Triangulate hit ({ev['overlap']}x mark overlap)", category="gather", level="success")
                elif ev["kind"] == "star_activated":
                    self.session.log(f"{ev['hive_color'].title()} Star Passive activated!", category="buff", level="success")
                elif ev["kind"] == "vic_killed":
                    self.session.vic_kills += 1
                    self.vichop.kills_logged += 1
                    self.session.log("Defeated Vicious Bee! Collecting Stingers", category="vichop", level="success")
        else:
            if dist > 0.25:
                self.desktop.apply_movement(dx / dist, dz / dist, dt)

        # Record honey curve every ~1s
        self.session.record_honey_sample(self.sim.honey_total, self.sim.honey_per_hour(), now=now)
        return self.snapshot()

    def snapshot(self) -> TelemetrySnapshot:
        profile = self.active_profile()
        finfo = FIELDS.get(self.sim.field_name, FIELDS["Pine Tree"])
        hud = self.sim.get_hud_state()
        p_state = self.planters.export_state()
        return TelemetrySnapshot(
            ts=time.time(),
            mode=self.mode,
            adapter_name=self.adapter_name,
            active_task=self.active_task,
            task_detail=self.task_detail,
            active_profile_id=profile.id,
            active_field=self.sim.field_name,
            field_width=finfo.width_studs,
            field_depth=finfo.depth_studs,
            player_pos=(round(self.sim.player_x, 2), round(self.sim.player_z, 2)),
            sprinkler_pos=(round(self.sim.sprinkler_x, 2), round(self.sim.sprinkler_z, 2)),
            trail=list(self.sim.trail),
            hud=hud,
            mechanics=self.sim.get_mechanic_state(),
            tokens=self._last_tokens,
            decision=self._last_decision,
            vision_backend=self.detector.backend_name,
            vision_count=len(self._last_tokens),
            onnx_models_loaded=self.detector.onnx.loaded_models,
            session_kpis=self.session.summary(hud.honey_total, hud.honey_per_hour),
            honey_history=self.session.honey_history(),
            planters=p_state["slots"],
            nectars=p_state["nectars"],
            vichop_status=self.vichop.export_status(profile.vichop_config),
            beesmas_status=self.beesmas.export_state(profile.beesmas_config, profile.bee_count),
            recent_logs=self.session.recent_logs(40),
        )

    def subscribe(self, cb: Callable[[TelemetrySnapshot], Any]) -> None:
        self._subscribers.add(cb)

    def unsubscribe(self, cb: Callable[[TelemetrySnapshot], Any]) -> None:
        self._subscribers.discard(cb)

    async def start_background_loop(self) -> None:
        if self._loop_task is not None and not self._loop_task.done():
            return
        # Seed one initial tick so UI renders immediately even before pressing Start
        self.step_once(dt=0.05)
        self._loop_task = asyncio.create_task(self._run_loop())

    async def stop_background_loop(self) -> None:
        if self._loop_task is not None:
            self._loop_task.cancel()
            try:
                await self._loop_task
            except asyncio.CancelledError:
                pass
            self._loop_task = None
        self.desktop.emergency_stop()

    async def _run_loop(self) -> None:
        while True:
            t0 = time.perf_counter()
            if self.mode == "running":
                snap = self.step_once(dt=self._dt)
            else:
                snap = self.snapshot()

            now = time.time()
            if self._subscribers and (now - self._last_broadcast >= 0.065):
                self._last_broadcast = now
                for cb in list(self._subscribers):
                    try:
                        res = cb(snap)
                        if asyncio.iscoroutine(res):
                            await res
                    except Exception:
                        pass

            elapsed = time.perf_counter() - t0
            await asyncio.sleep(max(0.01, self._dt - elapsed))
