"""Dispenser & hourly Mondo Chick cooldown tracker."""

from __future__ import annotations

import time
from typing import Any

from revmacro.core.bss_data import DISPENSERS
from revmacro.core.models import DispenserConfig


class DispenserManager:
    """Tracks per-dispenser cooldowns and returns ready collections between cycles."""

    def __init__(self) -> None:
        now = time.time()
        self.next_ready_at: dict[str, float] = {
            did: (now - 5.0 if did in ("wealth_clock", "treat", "blueberry") else now + 600.0)
            for did in DISPENSERS
        }

    def get_ready(self, config: DispenserConfig, bee_count: int = 50, now: float | None = None) -> list[str]:
        if not config.enabled:
            return []
        ts = now if now is not None else time.time()
        ready: list[str] = []
        for did in config.enabled_dispensers:
            spec = DISPENSERS.get(did)
            if not spec or spec.min_bees > bee_count:
                continue
            if self.next_ready_at.get(did, 0.0) <= ts:
                ready.append(did)
        return ready

    def mark_claimed(self, dispenser_id: str, now: float | None = None) -> None:
        spec = DISPENSERS.get(dispenser_id)
        if spec:
            ts = now if now is not None else time.time()
            self.next_ready_at[dispenser_id] = ts + spec.cooldown_min * 60.0

    def export_state(self, config: DispenserConfig, now: float | None = None) -> list[dict[str, Any]]:
        ts = now if now is not None else time.time()
        rows: list[dict[str, Any]] = []
        for did, spec in DISPENSERS.items():
            rem = max(0.0, (self.next_ready_at.get(did, 0.0) - ts) / 60.0)
            rows.append({
                "id": did,
                "name": spec.name,
                "reward": spec.reward_label,
                "min_bees": spec.min_bees,
                "enabled": did in config.enabled_dispensers,
                "ready": rem <= 0.01,
                "cooldown_min": round(rem, 1),
            })
        return rows
