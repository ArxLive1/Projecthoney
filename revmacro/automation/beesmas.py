"""Beesmas 2026 station cooldowns, Bloom Shaker & holiday activity tracker."""

from __future__ import annotations

import time
from typing import Any

from revmacro.core.bss_data import BEESMAS_STATIONS
from revmacro.core.models import BeesmasConfig

BLOOM_SHAKER_COOLDOWN_SEC = 180.0
_INITIAL_READY_STATIONS = frozenset({"stockings", "honey_wreath", "gingerbread_house"})


class BeesmasManager:
    """Tracks Beesmas 2026 stations, Bloom Shaker cooldown, and holiday counters."""

    def __init__(self) -> None:
        now = time.time()
        self.next_ready_at: dict[str, float] = {
            sid: (now - 5.0 if sid in _INITIAL_READY_STATIONS else now + 900.0)
            for sid in BEESMAS_STATIONS
        }
        self.bloom_shaker_ready_at: float = 0.0
        self.stations_claimed: int = 0
        self.gingerbread_claimed: int = 0
        self.snowflakes_collected: int = 0
        self.blooms_popped: int = 0
        self.samovar_uses: int = 0

    def get_ready_stations(
        self,
        config: BeesmasConfig,
        bee_count: int = 50,
        now: float | None = None,
    ) -> list[str]:
        if not config.enabled:
            return []
        ts = now if now is not None else time.time()
        ready: list[str] = []
        for sid in config.enabled_stations:
            spec = BEESMAS_STATIONS.get(sid)
            if not spec or spec.min_bees > bee_count:
                continue
            if self.next_ready_at.get(sid, 0.0) <= ts:
                ready.append(sid)
        return ready

    def claim_station(self, station_id: str, now: float | None = None) -> dict[str, Any]:
        spec = BEESMAS_STATIONS.get(station_id)
        if not spec:
            return {"claimed": False, "id": station_id, "error": "unknown_station"}
        ts = now if now is not None else time.time()
        next_at = ts + spec.cooldown_min * 60.0
        self.next_ready_at[station_id] = next_at
        self.stations_claimed += 1
        if station_id in ("gingerbread_house", "stockings"):
            self.gingerbread_claimed += 1
        if station_id in ("snow_machine", "stockings"):
            self.snowflakes_collected += 1
        if station_id == "samovar":
            self.samovar_uses += 1
        return {
            "claimed": True,
            "id": spec.id,
            "name": spec.name,
            "host_npc": spec.host_npc,
            "reward": spec.reward_label,
            "node_id": spec.node_id,
            "cooldown_min": spec.cooldown_min,
            "next_ready_at": next_at,
        }

    def claim_all_ready(
        self,
        config: BeesmasConfig,
        bee_count: int = 50,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        ts = now if now is not None else time.time()
        ready_ids = self.get_ready_stations(config, bee_count=bee_count, now=ts)
        return [self.claim_station(sid, now=ts) for sid in ready_ids]

    def can_use_bloom_shaker(self, config: BeesmasConfig, now: float | None = None) -> bool:
        ts = now if now is not None else time.time()
        return bool(config.enabled and config.auto_bloom_shaker and ts >= self.bloom_shaker_ready_at)

    def trigger_bloom_shaker(self, config: BeesmasConfig, now: float | None = None) -> dict[str, Any]:
        ts = now if now is not None else time.time()
        self.bloom_shaker_ready_at = ts + BLOOM_SHAKER_COOLDOWN_SEC
        return {
            "triggered": True,
            "slot": config.bloom_shaker_slot,
            "cooldown_sec": BLOOM_SHAKER_COOLDOWN_SEC,
            "ready_at": self.bloom_shaker_ready_at,
        }

    def export_state(
        self,
        config: BeesmasConfig,
        bee_count: int = 50,
        now: float | None = None,
    ) -> dict[str, Any]:
        ts = now if now is not None else time.time()
        shaker_rem = max(0.0, self.bloom_shaker_ready_at - ts)
        stations: list[dict[str, Any]] = []
        for sid, spec in BEESMAS_STATIONS.items():
            rem = max(0.0, (self.next_ready_at.get(sid, 0.0) - ts) / 60.0)
            stations.append({
                "id": sid,
                "name": spec.name,
                "host_npc": spec.host_npc,
                "reward": spec.reward_label,
                "node_id": spec.node_id,
                "min_bees": spec.min_bees,
                "enabled": sid in config.enabled_stations,
                "ready": rem <= 0.01 and spec.min_bees <= bee_count,
                "cooldown_min": round(rem, 1),
            })
        return {
            "enabled": config.enabled,
            "menu_layout_mode": config.menu_layout_mode,
            "pinned_quests_hud": config.pinned_quests_hud,
            "prioritize_blooms": config.prioritize_blooms,
            "auto_bloom_shaker": config.auto_bloom_shaker,
            "bloom_shaker_slot": config.bloom_shaker_slot,
            "bloom_shaker_ready": shaker_rem <= 0.01,
            "bloom_shaker_cooldown_sec": round(shaker_rem, 1),
            "bee_bear_quests": config.bee_bear_quests,
            "festive_gift_priority": config.festive_gift_priority,
            "snowbear_assist": config.snowbear_assist,
            "auto_snowflake_buff": config.auto_snowflake_buff,
            "counters": {
                "stations_claimed": self.stations_claimed,
                "gingerbread_claimed": self.gingerbread_claimed,
                "snowflakes_collected": self.snowflakes_collected,
                "blooms_popped": self.blooms_popped,
                "samovar_uses": self.samovar_uses,
            },
            "stations": stations,
        }
