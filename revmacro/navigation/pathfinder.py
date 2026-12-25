"""A* shortest-time no-reset pathfinder respecting bee-count gates and cannons."""

from __future__ import annotations

import heapq
import math
from typing import Any

from revmacro.navigation.graph import MapEdge, MapNode, build_bss_graph


class NoResetPathfinder:
    """Computes fastest direct routes between BSS tasks without resetting to Hive."""

    def __init__(self) -> None:
        self.nodes, self.edges = build_bss_graph()
        self._adj: dict[str, list[MapEdge]] = {nid: [] for nid in self.nodes}
        for edge in self.edges:
            if edge.src in self._adj:
                self._adj[edge.src].append(edge)

    def _heuristic(self, a: str, b: str) -> float:
        na, nb = self.nodes[a], self.nodes[b]
        # Optimistic glide speed ~45 studs/sec keeps heuristic admissible
        return math.hypot(nb.x - na.x, nb.z - na.z) / 55.0

    def find_route(
        self,
        start_node: str,
        goal_node: str,
        bee_count: int = 50,
        allow_cannons: bool = True,
    ) -> dict[str, Any]:
        if start_node not in self.nodes:
            raise KeyError(f"Unknown start node '{start_node}'")
        if goal_node not in self.nodes:
            raise KeyError(f"Unknown goal node '{goal_node}'")

        if start_node == goal_node:
            return {
                "found": True,
                "start": start_node,
                "goal": goal_node,
                "nodes": [start_node],
                "steps": [],
                "total_sec": 0.0,
                "uses_reset": False,
                "reset_baseline_sec": 0.0,
                "time_saved_sec": 0.0,
                "reason": "Already at destination.",
            }

        open_heap: list[tuple[float, float, str]] = [(self._heuristic(start_node, goal_node), 0.0, start_node)]
        g_score: dict[str, float] = {start_node: 0.0}
        came_from: dict[str, tuple[str, MapEdge]] = {}

        while open_heap:
            _, cost, current = heapq.heappop(open_heap)
            if current == goal_node:
                break
            if cost > g_score.get(current, float("inf")) + 1e-6:
                continue
            for edge in self._adj.get(current, []):
                if edge.min_bees > bee_count:
                    continue
                if not allow_cannons and edge.method == "cannon_glide":
                    continue
                tentative = cost + edge.travel_sec
                if tentative < g_score.get(edge.dst, float("inf")):
                    g_score[edge.dst] = tentative
                    came_from[edge.dst] = (current, edge)
                    f = tentative + self._heuristic(edge.dst, goal_node)
                    heapq.heappush(open_heap, (f, tentative, edge.dst))

        if goal_node not in g_score:
            return {
                "found": False,
                "start": start_node,
                "goal": goal_node,
                "nodes": [],
                "steps": [],
                "total_sec": None,
                "uses_reset": False,
                "reason": f"No accessible route for {bee_count} bees (gate locked).",
            }

        # Reconstruct path
        path_nodes = [goal_node]
        steps: list[dict[str, Any]] = []
        cur = goal_node
        while cur in came_from:
            prev, edge = came_from[cur]
            steps.append({
                "src": prev,
                "dst": edge.dst,
                "method": edge.method,
                "travel_sec": edge.travel_sec,
                "instructions": edge.instructions,
            })
            path_nodes.append(prev)
            cur = prev
        path_nodes.reverse()
        steps.reverse()
        total_sec = round(g_score[goal_node], 2)

        # Estimate reset baseline (5.0s character reset respawn + travel from Hive)
        reset_baseline = total_sec
        if start_node != "Hive":
            hive_route = self.find_route("Hive", goal_node, bee_count=bee_count, allow_cannons=allow_cannons)
            if hive_route["found"] and hive_route["total_sec"] is not None:
                reset_baseline = round(5.5 + float(hive_route["total_sec"]), 2)

        return {
            "found": True,
            "start": start_node,
            "goal": goal_node,
            "nodes": path_nodes,
            "steps": steps,
            "total_sec": total_sec,
            "uses_reset": False,
            "reset_baseline_sec": reset_baseline,
            "time_saved_sec": round(max(0.0, reset_baseline - total_sec), 2),
            "preserves_buffs": True,
            "reason": "Direct no-reset A* path preserving balloons, flames, and marks.",
        }

    def export_map(self) -> dict[str, Any]:
        return {
            "nodes": [
                {
                    "id": n.id,
                    "label": n.label,
                    "kind": n.kind,
                    "x": n.x,
                    "z": n.z,
                    "min_bees": n.min_bees,
                    "color": n.color,
                }
                for n in self.nodes.values()
            ],
            "edges": [
                {
                    "src": e.src,
                    "dst": e.dst,
                    "travel_sec": e.travel_sec,
                    "method": e.method,
                    "min_bees": e.min_bees,
                }
                for e in self.edges
            ],
        }
