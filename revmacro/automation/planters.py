"""Fault-tolerant 3-slot Smart Planters+ & 5-Nectar optimizer."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from revmacro.core.bss_data import FIELDS, NECTAR_FIELDS, NECTAR_TYPES, PLANTERS, NectarType
from revmacro.core.models import PlanterConfig


@dataclass
class PlanterSlot:
    slot: int
    planter_id: str | None = None
    field_name: str | None = None
    planted_at: float = 0.0
    ready_at: float = 0.0
    status: str = "empty"  # empty | growing | ready | missing
    last_error: str | None = None


class PlanterManager:
    """Optimizes 3 active planter slots across 5 nectars with isolated missing-slot recovery."""

    def __init__(self) -> None:
        now = time.time()
        self.slots: list[PlanterSlot] = [
            PlanterSlot(0, "hydroponic", "Pine Tree", now - 3600 * 10, now + 3600 * 2, "growing"),
            PlanterSlot(1, "petal", "Pumpkin", now - 3600 * 14.1, now - 60, "ready"),
            PlanterSlot(2, "pesticide", "Spider", now - 3600 * 5, now + 3600 * 5, "growing"),
        ]
        self.nectars: dict[NectarType, float] = {
            "comforting": 78.0,
            "motivating": 54.0,
            "satisfying": 42.0,
            "refreshing": 61.0,
            "invigorating": 38.0,
        }
        self.field_degradation_until: dict[str, float] = {}

    def tick(self, now: float | None = None) -> None:
        ts = now if now is not None else time.time()
        for slot in self.slots:
            if slot.status == "growing" and slot.ready_at <= ts:
                slot.status = "ready"

    def mark_slot_missing(self, slot_idx: int, reason: str = "Planter not detected on field") -> None:
        """Isolate a missing planter without stalling harvest/replant of the other 2 slots."""
        if 0 <= slot_idx < len(self.slots):
            s = self.slots[slot_idx]
            s.status = "missing"
            s.last_error = reason

    def harvest_ready_slots(self, config: PlanterConfig, now: float | None = None) -> list[dict[str, Any]]:
        """Harvest only ready slots and recover any missing slots independently."""
        ts = now if now is not None else time.time()
        self.tick(ts)
        actions: list[dict[str, Any]] = []
        used_planters = {s.planter_id for s in self.slots if s.status == "growing" and s.planter_id}
        used_fields = {s.field_name for s in self.slots if s.status == "growing" and s.field_name}

        for slot in self.slots:
            if slot.status == "ready" and slot.field_name and slot.planter_id:
                field_info = FIELDS.get(slot.field_name)
                spec = PLANTERS.get(slot.planter_id)
                if field_info and spec:
                    gain = 22.0 * spec.nectar_mult
                    self.nectars[field_info.nectar] = min(100.0, round(self.nectars[field_info.nectar] + gain, 1))
                self.field_degradation_until[slot.field_name] = ts + config.degradation_cooldown_min * 60.0
                actions.append({
                    "action": "harvest",
                    "slot": slot.slot,
                    "planter_id": slot.planter_id,
                    "field_name": slot.field_name,
                })
                slot.status = "empty"
                slot.planter_id = None
                slot.field_name = None
                slot.last_error = None
            elif slot.status == "missing":
                # Recover independently without delaying ready/growing sibling slots
                actions.append({
                    "action": "recover_missing",
                    "slot": slot.slot,
                    "previous_field": slot.field_name,
                    "reason": slot.last_error or "missing",
                })
                slot.status = "empty"
                slot.planter_id = None
                slot.field_name = None
                slot.last_error = None

            if slot.status == "empty" and config.auto_replant:
                recs = self.recommend_placements(
                    config,
                    count=1,
                    exclude_planters=used_planters,
                    exclude_fields=used_fields,
                    now=ts,
                )
                if recs:
                    pick = recs[0]
                    spec = PLANTERS[pick["planter_id"]]
                    slot.planter_id = pick["planter_id"]
                    slot.field_name = pick["field_name"]
                    slot.planted_at = ts
                    slot.ready_at = ts + spec.growth_hours * 3600.0
                    slot.status = "growing"
                    used_planters.add(slot.planter_id)
                    used_fields.add(slot.field_name)
                    actions.append({
                        "action": "plant",
                        "slot": slot.slot,
                        "planter_id": slot.planter_id,
                        "field_name": slot.field_name,
                        "nectar": pick["nectar"],
                    })
        return actions

    def recommend_placements(
        self,
        config: PlanterConfig,
        count: int = 3,
        exclude_planters: set[str] | None = None,
        exclude_fields: set[str] | None = None,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Score (planter, field) pairs by deficit-weighted 5-nectar utility."""
        ts = now if now is not None else time.time()
        ex_p = set(exclude_planters or ())
        ex_f = set(exclude_fields or ())
        owned = [p for p in config.owned_planters if p in PLANTERS and p not in ex_p]
        if not owned:
            owned = [p for p in PLANTERS if p not in ex_p]

        candidates: list[dict[str, Any]] = []
        for pid in owned:
            pspec = PLANTERS[pid]
            for fname, finfo in FIELDS.items():
                if fname in ex_f:
                    continue
                target = float(config.target_nectars.get(finfo.nectar, 50))
                current = self.nectars.get(finfo.nectar, 0.0)
                deficit = max(0.0, target - current)
                bonus = 1.35 if finfo.nectar in pspec.bonus_nectars else 0.9
                degraded = self.field_degradation_until.get(fname, 0.0) > ts
                degrade_penalty = 0.35 if degraded else 1.0
                # Prefer faster growth slightly when deficits are urgent
                speed_factor = 1.0 + max(0.0, (10.0 - pspec.growth_hours) * 0.03)
                score = round((deficit + 12.0) * pspec.nectar_mult * bonus * degrade_penalty * speed_factor, 1)
                candidates.append({
                    "planter_id": pid,
                    "planter_name": pspec.name,
                    "field_name": fname,
                    "nectar": finfo.nectar,
                    "growth_hours": pspec.growth_hours,
                    "deficit": round(deficit, 1),
                    "degraded": degraded,
                    "score": score,
                })

        candidates.sort(key=lambda c: c["score"], reverse=True)
        picked: list[dict[str, Any]] = []
        used_p: set[str] = set()
        used_f: set[str] = set()
        for c in candidates:
            if c["planter_id"] in used_p or c["field_name"] in used_f:
                continue
            picked.append(c)
            used_p.add(c["planter_id"])
            used_f.add(c["field_name"])
            if len(picked) >= count:
                break
        return picked

    def export_state(self, now: float | None = None) -> dict[str, Any]:
        ts = now if now is not None else time.time()
        self.tick(ts)
        return {
            "slots": [
                {
                    "slot": s.slot,
                    "planter_id": s.planter_id,
                    "planter_name": PLANTERS[s.planter_id].name if s.planter_id in PLANTERS else None,
                    "field_name": s.field_name,
                    "nectar": FIELDS[s.field_name].nectar if s.field_name in FIELDS else None,
                    "status": s.status,
                    "remaining_min": round(max(0.0, (s.ready_at - ts) / 60.0), 1) if s.status == "growing" else 0.0,
                    "last_error": s.last_error,
                }
                for s in self.slots
            ],
            "nectars": dict(self.nectars),
            "nectar_types": list(NECTAR_TYPES),
            "nectar_fields": {k: list(v) for k, v in NECTAR_FIELDS.items()},
        }
