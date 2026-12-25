"""Quest & mob bug-run scheduler."""

from __future__ import annotations

import time
from typing import Any

from revmacro.core.bss_data import MOB_FIELDS, MOB_RESPAWN_MIN, QUEST_GIVERS
from revmacro.core.models import QuestConfig


class QuestManager:
    """Tracks bear quests and schedules mob bug-runs along no-reset field routes."""

    def __init__(self) -> None:
        now = time.time()
        self.active_quests: dict[str, dict[str, Any]] = {
            "polar_bear": {"title": "Pumpkin Pie Prep", "field": "Pumpkin", "progress": 64, "goal": 100, "mob": "werewolf"},
            "bucko_bee": {"title": "Tidal Drift Sample", "field": "Pine Tree", "progress": 42, "goal": 100, "mob": "mantis"},
            "riley_bee": {"title": "Scythe Pollen Run", "field": "Rose", "progress": 25, "goal": 100, "mob": "scorpion"},
        }
        self.mob_ready_at: dict[str, float] = {
            mob: (now - 10.0 if mob in ("ladybug", "rhino_beetle") else now + 180.0)
            for mob in MOB_RESPAWN_MIN
        }

    def ready_mobs(self, config: QuestConfig, now: float | None = None) -> list[dict[str, Any]]:
        if not config.enabled or not config.enable_bug_runs:
            return []
        ts = now if now is not None else time.time()
        out: list[dict[str, Any]] = []
        for mob in config.bug_run_mobs:
            if mob not in MOB_RESPAWN_MIN:
                continue
            if self.mob_ready_at.get(mob, 0.0) <= ts:
                out.append({"mob": mob, "fields": list(MOB_FIELDS.get(mob, ()))})
        return out

    def mark_mob_killed(self, mob: str, now: float | None = None) -> None:
        ts = now if now is not None else time.time()
        if mob in MOB_RESPAWN_MIN:
            self.mob_ready_at[mob] = ts + MOB_RESPAWN_MIN[mob] * 60.0

    def export_state(self, config: QuestConfig, now: float | None = None) -> dict[str, Any]:
        ts = now if now is not None else time.time()
        givers = [
            {
                "id": gid,
                "name": spec.name,
                "focus": spec.focus,
                "enabled": gid in config.enabled_givers,
                "active_quest": self.active_quests.get(gid),
            }
            for gid, spec in QUEST_GIVERS.items()
        ]
        mobs = [
            {
                "mob": mob,
                "ready": self.mob_ready_at.get(mob, 0.0) <= ts,
                "cooldown_min": round(max(0.0, (self.mob_ready_at.get(mob, 0.0) - ts) / 60.0), 1),
                "fields": list(MOB_FIELDS.get(mob, ())),
            }
            for mob in MOB_RESPAWN_MIN
        ]
        return {"givers": givers, "mobs": mobs, "bug_runs_enabled": config.enable_bug_runs}
