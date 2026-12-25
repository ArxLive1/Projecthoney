"""AI Vicious Bee Hop controller: night preemption, 6-field scan, spike dodge, server hop."""

from __future__ import annotations

import math
import time
from typing import Any

from revmacro.core.models import FieldMechanicState, HUDState, VicHopConfig
from revmacro.navigation.pathfinder import NoResetPathfinder


class VicHopController:
    """Manages nighttime Vicious Bee preemption, patrol routing, and spike-dodge combat."""

    def __init__(self, pathfinder: NoResetPathfinder | None = None) -> None:
        self.pathfinder = pathfinder or NoResetPathfinder()
        self.state: str = "watching"  # watching | patrolling | fighting | server_hopping
        self.patrol_index: int = 0
        self.visited_servers: list[str] = []
        self.current_server_id: str = "sim-srv-101"
        self.stingers_logged: int = 0
        self.kills_logged: int = 0
        self.hop_backoff_sec: float = 1.0
        self._orbit_angle: float = 0.0
        self._patrol_timer: float = 0.0

    def should_preempt(self, config: VicHopConfig, hud: HUDState, mechanics: FieldMechanicState) -> bool:
        if not config.enabled:
            return False
        if mechanics.vicious_boss is not None:
            return True
        if config.mode == "dedicated_hop":
            return True
        return hud.is_night or hud.ambient_luminance <= (0.85 - config.min_night_luminance_drop)

    def combat_step(
        self,
        config: VicHopConfig,
        player_pos: tuple[float, float],
        mechanics: FieldMechanicState,
        dt: float,
    ) -> tuple[float, float]:
        """Compute circular spike-dodge strafing target around Vicious Bee boss."""
        self.state = "fighting"
        boss = mechanics.vicious_boss
        if boss is None:
            return player_pos
        self._orbit_angle += dt * 2.4
        r = max(5.0, min(14.0, config.dodge_radius_studs))
        tx = boss["x"] + math.cos(self._orbit_angle) * r
        tz = boss["z"] + math.sin(self._orbit_angle) * r
        return round(tx, 2), round(tz, 2)

    def patrol_step(self, config: VicHopConfig, current_field: str, bee_count: int, dt: float) -> dict[str, Any]:
        """Advance along the 6-field Vicious Bee patrol route using no-reset A*."""
        fields = [f for f in config.patrol_fields if f in ("Clover", "Spider", "Cactus", "Rose", "Mountain Top", "Pepper")]
        if not fields:
            fields = ["Clover", "Spider", "Cactus", "Rose", "Mountain Top", "Pepper"]
        self.state = "patrolling"
        self._patrol_timer += dt
        if self._patrol_timer >= 2.2:
            self._patrol_timer = 0.0
            self.patrol_index = (self.patrol_index + 1) % len(fields)
            if self.patrol_index == 0 and config.mode == "dedicated_hop":
                self.hop_server()
        target_field = fields[self.patrol_index % len(fields)]
        src_node = f"Field:{current_field}" if f"Field:{current_field}" in self.pathfinder.nodes else "Hive"
        route = self.pathfinder.find_route(src_node, f"Field:{target_field}", bee_count=bee_count)
        return {"target_field": target_field, "route": route}

    def hop_server(self) -> str:
        """Select a deduplicated next server ID (simulated pool; hooks Roblox Games API on live mode)."""
        self.state = "server_hopping"
        if self.current_server_id not in self.visited_servers:
            self.visited_servers.append(self.current_server_id)
        if len(self.visited_servers) > 50:
            self.visited_servers = self.visited_servers[-50:]
        next_num = 101 + len(self.visited_servers)
        self.current_server_id = f"sim-srv-{next_num}"
        self.hop_backoff_sec = min(16.0, self.hop_backoff_sec * 1.5)
        return self.current_server_id

    def export_status(self, config: VicHopConfig) -> dict[str, Any]:
        return {
            "enabled": config.enabled,
            "mode": config.mode,
            "state": self.state,
            "current_server": self.current_server_id,
            "servers_visited": len(self.visited_servers),
            "patrol_field": config.patrol_fields[self.patrol_index % max(1, len(config.patrol_fields))] if config.patrol_fields else None,
            "stingers_logged": self.stingers_logged,
            "kills_logged": self.kills_logged,
            "last_update": round(time.time(), 1),
        }
