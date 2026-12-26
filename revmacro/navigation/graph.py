"""Weighted directed topological graph of Hive, 17 Fields, Cannons, Portals, Dispensers & Quests."""

from __future__ import annotations

import math
from dataclasses import dataclass

from revmacro.core.bss_data import BEESMAS_STATIONS, DISPENSERS, FIELDS, QUEST_GIVERS


@dataclass(frozen=True)
class MapNode:
    id: str
    label: str
    kind: str  # hive | field | cannon | portal | gate | dispenser | quest | beesmas
    x: float
    z: float
    min_bees: int = 0
    color: str = "#8a8a8a"


@dataclass(frozen=True)
class MapEdge:
    src: str
    dst: str
    travel_sec: float
    method: str  # walk | cannon_glide | portal | jump_ledge
    min_bees: int = 0
    instructions: str = ""


def build_bss_graph() -> tuple[dict[str, MapNode], list[MapEdge]]:
    nodes: dict[str, MapNode] = {
        "Hive": MapNode("Hive", "Hive Hub", "hive", 0, 82, 0, "#f2b134"),
        "Cannon:Red": MapNode("Cannon:Red", "Red Cannon", "cannon", -4, 48, 0, "#e04438"),
        "Cannon:Blue": MapNode("Cannon:Blue", "Blue Cannon", "cannon", 24, 10, 5, "#2f80ed"),
        "Cannon:Yellow": MapNode("Cannon:Yellow", "Yellow Cannon", "cannon", 86, -42, 10, "#eab308"),
        "Portal:MountainTop": MapNode("Portal:MountainTop", "Mountain Top Portal", "portal", 26, -124, 25, "#72b6f5"),
        "Gate:35Bee": MapNode("Gate:35Bee", "35 Bee Gate", "gate", 118, -108, 35, "#f59e0b"),
    }

    for fid, f in FIELDS.items():
        nodes[f"Field:{fid}"] = MapNode(
            f"Field:{fid}", f.name, "field", f.x, f.z, f.bee_zone, f.display_color
        )

    # Dispenser nodes positioned beside their canonical zones
    disp_offsets = {
        "wealth_clock": (-20, 62),
        "blueberry": (18, 22),
        "strawberry": (-84, -10),
        "treat": (12, 60),
        "royal_jelly": (-16, 44),
        "glue": (-56, -54),
        "coconut": (158, -74),
        "ant_pass": (64, 18),
    }
    for did, d in DISPENSERS.items():
        if did == "mondo_chick":
            continue
        dx, dz = disp_offsets.get(did, (0, 50))
        nodes[d.node_id] = MapNode(d.node_id, d.name, "dispenser", dx, dz, d.min_bees, "#5cc98f")

    quest_offsets = {
        "polar_bear": (-44, -92),
        "bucko_bee": (68, -28),
        "riley_bee": (-110, -40),
        "brown_bear": (48, 22),
        "black_bear": (-58, 56),
        "spirit_bear": (132, -96),
        "honey_bee": (48, 58),
        "bee_bear": (-26, 72),
    }
    for qid, q in QUEST_GIVERS.items():
        qx, qz = quest_offsets.get(qid, (0, 40))
        nodes[q.node_id] = MapNode(q.node_id, q.name, "quest", qx, qz, 35 if qid == "spirit_bear" else 0, "#d8a862")

    beesmas_offsets = {
        "stockings": (54, 18),
        "honey_wreath": (52, 54),
        "feast": (-48, -88),
        "gingerbread_house": (-52, 64),
        "snow_machine": (72, -32),
        "candles": (-114, -44),
        "samovar": (-72, 16),
        "lid_art": (28, -146),
        "gummy_beacon": (8, -44),
    }
    for sid, s in BEESMAS_STATIONS.items():
        bx, bz = beesmas_offsets.get(sid, (0, 64))
        nodes[s.node_id] = MapNode(s.node_id, s.name, "beesmas", bx, bz, s.min_bees, "#52d1a0")

    edges: list[MapEdge] = []

    def add_bi(a: str, b: str, sec: float | None = None, method: str = "walk", min_bees: int = 0, note: str = "") -> None:
        na, nb = nodes[a], nodes[b]
        t = sec if sec is not None else round(max(1.5, math.hypot(nb.x - na.x, nb.z - na.z) / 26.0), 2)
        gate = max(min_bees, na.min_bees, nb.min_bees)
        edges.append(MapEdge(a, b, t, method, gate, note or f"Walk {na.label} → {nb.label}"))
        edges.append(MapEdge(b, a, t, method, gate, note or f"Walk {nb.label} → {na.label}"))

    def add_uni(a: str, b: str, sec: float, method: str, min_bees: int = 0, note: str = "") -> None:
        edges.append(MapEdge(a, b, sec, method, min_bees, note or f"{method}: {a} → {b}"))

    # Hive & 0-bee hub connections
    add_bi("Hive", "Cannon:Red", 2.2)
    add_bi("Hive", "Dispenser:Treat", 2.0)
    add_bi("Hive", "Dispenser:WealthClock", 2.6)
    add_bi("Hive", "Quest:Black", 3.4)
    add_bi("Hive", "Quest:Honey", 3.2)
    add_bi("Hive", "Field:Sunflower", 4.5)
    add_bi("Hive", "Field:Dandelion", 4.2)
    add_bi("Hive", "Field:Mushroom", 3.0)
    add_bi("Hive", "Field:Blue Flower", 3.2)
    add_bi("Cannon:Red", "Field:Mushroom", 1.8)
    add_bi("Cannon:Red", "Field:Blue Flower", 1.9)
    add_bi("Cannon:Red", "Dispenser:RoyalJelly", 1.5)
    add_bi("Cannon:Red", "Field:Sunflower", 3.4)
    add_bi("Cannon:Red", "Field:Dandelion", 3.5)
    add_bi("Field:Dandelion", "Field:Clover", 2.6)
    add_bi("Field:Blue Flower", "Field:Clover", 2.6)
    add_bi("Field:Blue Flower", "Dispenser:Blueberry", 1.4)
    add_bi("Field:Blue Flower", "Cannon:Blue", 1.8)
    add_bi("Field:Clover", "Dispenser:AntPass", 1.8)
    add_bi("Field:Clover", "Quest:Brown", 1.6)
    add_bi("Field:Mushroom", "Field:Spider", 3.2, min_bees=5)
    add_bi("Field:Sunflower", "Field:Strawberry", 3.6, min_bees=5)

    # 5-bee & 10-bee mid-zones
    add_bi("Cannon:Blue", "Field:Bamboo", 2.8, min_bees=5)
    add_bi("Cannon:Blue", "Field:Spider", 2.9, min_bees=5)
    add_bi("Cannon:Blue", "Quest:Bucko", 1.6, min_bees=5)
    add_bi("Field:Spider", "Field:Strawberry", 3.0, min_bees=5)
    add_bi("Field:Strawberry", "Dispenser:Strawberry", 1.2, min_bees=5)
    add_bi("Field:Strawberry", "Quest:Riley", 1.5, min_bees=5)
    add_bi("Field:Bamboo", "Cannon:Yellow", 2.2, min_bees=10)
    add_bi("Field:Bamboo", "Field:Pineapple", 2.8, min_bees=10)
    add_bi("Field:Pineapple", "Field:Stump", 2.6, min_bees=10)
    add_bi("Field:Clover", "Field:Stump", 2.9, min_bees=10)

    # 15-bee zones
    add_bi("Field:Spider", "Field:Pumpkin", 2.8, min_bees=15)
    add_bi("Field:Strawberry", "Field:Cactus", 2.8, min_bees=15)
    add_bi("Field:Cactus", "Field:Pumpkin", 3.1, min_bees=15)
    add_bi("Field:Cactus", "Field:Pine Tree", 2.6, min_bees=15)
    add_bi("Field:Cactus", "Dispenser:Glue", 1.8, min_bees=15)
    add_bi("Field:Cactus", "Field:Rose", 2.9, min_bees=15)
    add_bi("Field:Pumpkin", "Quest:Polar", 1.8, min_bees=15)
    add_bi("Field:Pumpkin", "Field:Rose", 3.2, min_bees=15)
    add_bi("Field:Pine Tree", "Field:Rose", 3.4, min_bees=15)
    add_bi("Field:Pumpkin", "Field:Mountain Top", 3.4, min_bees=25)
    add_bi("Field:Rose", "Field:Mountain Top", 3.8, min_bees=25)

    # 25-bee Mountain Top & 35-bee zone
    add_bi("Field:Mountain Top", "Portal:MountainTop", 1.2, min_bees=25)
    add_bi("Field:Pineapple", "Gate:35Bee", 2.9, min_bees=35)
    add_bi("Field:Stump", "Gate:35Bee", 3.8, min_bees=35)
    add_bi("Gate:35Bee", "Quest:Spirit", 1.4, min_bees=35)
    add_bi("Gate:35Bee", "Field:Pepper", 2.1, min_bees=35)
    add_bi("Gate:35Bee", "Field:Coconut", 2.6, min_bees=35)
    add_bi("Field:Coconut", "Dispenser:Coconut", 1.3, min_bees=35)
    add_bi("Field:Pepper", "Field:Coconut", 2.8, min_bees=35)

    # Fast cannon-glide & portal shortcuts (huge no-reset time savings!)
    add_uni("Cannon:Red", "Field:Mountain Top", 4.1, "cannon_glide", 25, "Launch Red Cannon (E) + double-space glide to Mountain Top")
    add_uni("Cannon:Red", "Field:Pine Tree", 5.2, "cannon_glide", 15, "Launch Red Cannon + glide west past Pumpkin to Pine Tree")
    add_uni("Cannon:Red", "Field:Pumpkin", 4.3, "cannon_glide", 15, "Launch Red Cannon + glide to Pumpkin Patch")
    add_uni("Cannon:Red", "Field:Rose", 4.8, "cannon_glide", 15, "Launch Red Cannon + glide NW to Rose Field")
    add_uni("Cannon:Red", "Field:Pepper", 5.6, "cannon_glide", 35, "Launch Red Cannon + glide NE through 35-Bee Gate to Pepper")
    add_uni("Cannon:Red", "Field:Coconut", 5.8, "cannon_glide", 35, "Launch Red Cannon + glide east to Coconut Field")
    add_uni("Cannon:Red", "Field:Pineapple", 4.4, "cannon_glide", 10, "Launch Red Cannon + glide east to Pineapple Patch")
    add_uni("Cannon:Blue", "Field:Pine Tree", 4.8, "cannon_glide", 15, "Launch Blue Cannon + glide across to Pine Tree")
    add_uni("Cannon:Yellow", "Field:Pepper", 3.6, "cannon_glide", 35, "Launch Yellow Cannon + glide straight into Pepper Patch")
    add_uni("Cannon:Yellow", "Field:Coconut", 3.9, "cannon_glide", 35, "Launch Yellow Cannon + glide into Coconut Field")
    add_uni("Portal:MountainTop", "Field:Pepper", 3.2, "portal", 35, "Jump ledge east from Mountain Top → Pepper shortcut")
    add_uni("Field:Pepper", "Field:Mountain Top", 4.0, "jump_ledge", 35, "Climb ramp west to Mountain Top")
    add_uni("Field:Mountain Top", "Field:Pine Tree", 3.7, "jump_ledge", 25, "Parachute glide west off Mountain Top → Pine Tree")
    add_uni("Field:Mountain Top", "Field:Cactus", 3.3, "jump_ledge", 25, "Glide SW off Mountain Top → Cactus")
    add_uni("Field:Mountain Top", "Field:Rose", 3.0, "jump_ledge", 25, "Glide west off Mountain Top → Rose")
    add_uni("Field:Mountain Top", "Field:Spider", 3.4, "jump_ledge", 25, "Drop south off Mountain Top → Spider")
    add_uni("Field:Mountain Top", "Field:Pineapple", 3.8, "jump_ledge", 25, "Glide SE off Mountain Top → Pineapple")
    add_uni("Field:Pine Tree", "Field:Strawberry", 2.9, "jump_ledge", 15, "Drop south from Pine ledge → Strawberry")
    add_uni("Field:Rose", "Field:Strawberry", 3.2, "jump_ledge", 15, "Drop south past Red HQ → Strawberry")

    # Beesmas 2026 stations & Bee Bear quest giver
    add_bi("Hive", "Quest:BeeBear", 2.1)
    add_bi("Quest:BeeBear", "Field:Sunflower", 2.8)
    add_bi("Beesmas:Stockings", "Field:Clover", 1.5)
    add_bi("Beesmas:Stockings", "Quest:Brown", 1.1)
    add_bi("Beesmas:HoneyWreath", "Quest:Honey", 1.0)
    add_bi("Beesmas:HoneyWreath", "Hive", 2.8)
    add_bi("Beesmas:Feast", "Quest:Polar", 1.1, min_bees=15)
    add_bi("Beesmas:Feast", "Field:Pumpkin", 1.8, min_bees=15)
    add_bi("Beesmas:GingerbreadHouse", "Hive", 2.5)
    add_bi("Beesmas:GingerbreadHouse", "Field:Sunflower", 2.4)
    add_bi("Beesmas:SnowMachine", "Quest:Bucko", 1.2, min_bees=5)
    add_bi("Beesmas:SnowMachine", "Cannon:Blue", 1.8, min_bees=5)
    add_bi("Beesmas:HoneydayCandles", "Quest:Riley", 1.2, min_bees=5)
    add_bi("Beesmas:HoneydayCandles", "Field:Strawberry", 1.7, min_bees=5)
    add_bi("Beesmas:Samovar", "Field:Sunflower", 2.1, min_bees=10)
    add_bi("Beesmas:Samovar", "Field:Strawberry", 2.6, min_bees=10)
    add_bi("Beesmas:LidArt", "Field:Mountain Top", 1.6, min_bees=25)
    add_bi("Beesmas:LidArt", "Portal:MountainTop", 1.4, min_bees=25)
    add_bi("Beesmas:GummyBeacon", "Field:Spider", 2.4, min_bees=20)
    add_bi("Beesmas:GummyBeacon", "Cannon:Blue", 2.5, min_bees=20)

    return nodes, edges
