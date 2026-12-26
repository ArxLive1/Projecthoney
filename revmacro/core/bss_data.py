"""Canonical Bee Swarm Simulator domain knowledge base.

Covers all 17 fields, ~35 tokens & field mechanics, 14 planters, 5 nectars,
dispensers, quest givers, and Vicious Bee spawn locations.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

HiveColor = Literal["blue", "red", "white", "mixed"]
NectarType = Literal["comforting", "motivating", "satisfying", "refreshing", "invigorating"]
TokenCategory = Literal[
    "link",
    "boost",
    "crit_haste",
    "blue_meta",
    "red_meta",
    "white_meta",
    "bomb",
    "loot",
    "hazard",
    "beesmas",
]


@dataclass(frozen=True)
class FieldInfo:
    id: str
    name: str
    x: float
    z: float
    width_studs: float
    depth_studs: float
    bee_zone: int
    blue_ratio: float
    red_ratio: float
    white_ratio: float
    recommended_anchor: str
    nectar: NectarType
    mobs: tuple[str, ...]
    vic_spawn: bool = False
    base_honey_rate: float = 1.0
    display_color: str = "#4f7a44"


@dataclass(frozen=True)
class TokenSpec:
    id: str
    label: str
    category: TokenCategory
    rgb: tuple[int, int, int]
    base_ttl_sec: float
    default_priority: float
    pollen_bonus: float
    is_hazard: bool = False
    shape: str = "circle"
    description: str = ""


@dataclass(frozen=True)
class PlanterSpec:
    id: str
    name: str
    growth_hours: float
    bonus_nectars: tuple[NectarType, ...]
    nectar_mult: float
    tier: str


@dataclass(frozen=True)
class DispenserSpec:
    id: str
    name: str
    cooldown_min: float
    min_bees: int
    node_id: str
    reward_label: str


@dataclass(frozen=True)
class BeesmasStationSpec:
    id: str
    name: str
    cooldown_min: float
    min_bees: int
    node_id: str
    reward_label: str
    host_npc: str


@dataclass(frozen=True)
class QuestGiverSpec:
    id: str
    name: str
    node_id: str
    focus: str
    default_fields: tuple[str, ...]
    default_mobs: tuple[str, ...]


# Map coordinates are laid out in a clean top-down BSS-inspired topology
# (Hive at center-south, 0-bee south, 5-15 bee middle/west/east, Mountain Top north,
# Pepper far east/north-east, Coconut far east-south).
FIELDS: dict[str, FieldInfo] = {
    "Sunflower": FieldInfo(
        "Sunflower", "Sunflower Field", -82, 42, 46, 56, 0, 0.25, 0.25, 0.50,
        "center", "satisfying", (), False, 1.0, "#d8b449",
    ),
    "Dandelion": FieldInfo(
        "Dandelion", "Dandelion Field", 68, 42, 52, 44, 0, 0.15, 0.15, 0.70,
        "center", "comforting", (), False, 1.0, "#cfd4c7",
    ),
    "Mushroom": FieldInfo(
        "Mushroom", "Mushroom Field", -30, 38, 46, 46, 0, 0.05, 0.85, 0.10,
        "center", "motivating", ("ladybug",), False, 1.05, "#c24f4a",
    ),
    "Blue Flower": FieldInfo(
        "Blue Flower", "Blue Flower Field", 32, 34, 48, 44, 0, 0.85, 0.05, 0.10,
        "center", "refreshing", ("rhino_beetle",), False, 1.05, "#4277c7",
    ),
    "Clover": FieldInfo(
        "Clover", "Clover Field", 78, -6, 50, 48, 0, 0.35, 0.35, 0.30,
        "center", "invigorating", ("ladybug", "rhino_beetle"), True, 1.25, "#4a8a55",
    ),
    "Spider": FieldInfo(
        "Spider", "Spider Field", -34, -22, 54, 48, 5, 0.0, 0.0, 1.0,
        "center", "motivating", ("spider",), True, 1.85, "#e0e0da",
    ),
    "Strawberry": FieldInfo(
        "Strawberry", "Strawberry Field", -96, -24, 48, 48, 5, 0.0, 0.85, 0.15,
        "center", "refreshing", ("ladybug",), False, 1.65, "#cf3e50",
    ),
    "Bamboo": FieldInfo(
        "Bamboo", "Bamboo Field", 56, -46, 54, 42, 5, 0.85, 0.0, 0.15,
        "center", "comforting", ("rhino_beetle",), False, 1.65, "#4f9b78",
    ),
    "Pineapple": FieldInfo(
        "Pineapple", "Pineapple Patch", 118, -56, 58, 50, 10, 0.15, 0.15, 0.70,
        "center", "satisfying", ("mantis", "rhino_beetle"), False, 2.05, "#c9b355",
    ),
    "Stump": FieldInfo(
        "Stump", "Stump Field", 136, -6, 44, 44, 10, 0.70, 0.15, 0.15,
        "center", "motivating", ("stump_snail",), False, 1.9, "#5e83a8",
    ),
    "Cactus": FieldInfo(
        "Cactus", "Cactus Field", -82, -74, 52, 46, 15, 0.45, 0.45, 0.10,
        "center", "invigorating", ("werewolf",), True, 2.25, "#609662",
    ),
    "Pumpkin": FieldInfo(
        "Pumpkin", "Pumpkin Patch", -12, -78, 56, 48, 15, 0.15, 0.15, 0.70,
        "center", "satisfying", ("werewolf",), False, 2.35, "#cc8641",
    ),
    "Pine Tree": FieldInfo(
        "Pine Tree", "Pine Tree Forest", -134, -84, 54, 62, 15, 0.85, 0.0, 0.15,
        "tide_wall", "comforting", ("mantis", "werewolf"), False, 3.15, "#2f6d9e",
    ),
    "Rose": FieldInfo(
        "Rose", "Rose Field", -66, -124, 54, 46, 15, 0.05, 0.85, 0.10,
        "center", "motivating", ("scorpion",), True, 2.85, "#b53652",
    ),
    "Mountain Top": FieldInfo(
        "Mountain Top", "Mountain Top Field", 12, -138, 60, 52, 25, 0.45, 0.45, 0.10,
        "center", "invigorating", ("mondo_chick",), True, 3.05, "#7162a3",
    ),
    "Pepper": FieldInfo(
        "Pepper", "Pepper Patch", 136, -136, 56, 52, 35, 0.0, 0.90, 0.10,
        "center", "invigorating", (), True, 3.45, "#cc3d2e",
    ),
    "Coconut": FieldInfo(
        "Coconut", "Coconut Field", 174, -88, 56, 48, 35, 0.15, 0.15, 0.70,
        "center", "refreshing", ("coconut_crab",), False, 3.30, "#d9ccb4",
    ),
}

FIELD_ORDER: tuple[str, ...] = tuple(FIELDS.keys())

# Distinct RGB colors chosen so HybridCVDetector can cleanly classify every token
# directly from rendered simulator RGB frames while looking faithful to BSS visuals.
TOKENS: dict[str, TokenSpec] = {
    # Core link / utility / buff
    "token_link": TokenSpec(
        "token_link", "Token Link", "link", (245, 248, 252), 8.0, 95.0, 12.0,
        shape="diamond", description="Collects all active tokens on the field immediately.",
    ),
    "inspire": TokenSpec(
        "inspire", "Inspire", "boost", (245, 200, 66), 7.5, 92.0, 15.0,
        shape="star", description="Gifted bee +100% pollen buff for 5s.",
    ),
    "haste": TokenSpec(
        "haste", "Haste", "crit_haste", (224, 224, 232), 7.0, 68.0, 2.0,
        shape="chevron", description="+10% player movespeed stack (max 10).",
    ),
    "focus": TokenSpec(
        "focus", "Focus", "crit_haste", (130, 212, 114), 7.5, 78.0, 4.0,
        shape="circle", description="+3% critical chance stack (max 10).",
    ),
    "melody": TokenSpec(
        "melody", "Melody", "crit_haste", (220, 120, 205), 7.0, 86.0, 8.0,
        shape="note", description="+100% critical power for 30s.",
    ),
    "baby_love": TokenSpec(
        "baby_love", "Baby Love", "boost", (255, 164, 198), 8.0, 88.0, 14.0,
        shape="heart", description="x2 pollen & +50% bee loot luck for 30s.",
    ),
    "treat": TokenSpec(
        "treat", "Treat", "loot", (196, 134, 78), 10.0, 22.0, 1.0,
        shape="circle", description="Bonus treat drop.",
    ),
    "royal_jelly": TokenSpec(
        "royal_jelly", "Royal Jelly", "loot", (236, 178, 42), 12.0, 40.0, 1.0,
        shape="circle", description="Bonus Royal Jelly drop.",
    ),
    # Blue Hive meta
    "blue_boost": TokenSpec(
        "blue_boost", "Blue Boost", "blue_meta", (44, 132, 245), 7.5, 76.0, 10.0,
        shape="drop", description="+20% blue pollen stack (max 10).",
    ),
    "inflate_balloons": TokenSpec(
        "inflate_balloons", "Inflate Balloons", "blue_meta", (70, 204, 240), 7.5, 90.0, 18.0,
        shape="balloon", description="Spawns buoyant field balloon for Blue hives.",
    ),
    "summon_frog": TokenSpec(
        "summon_frog", "Summon Frog", "blue_meta", (42, 184, 150), 8.0, 88.0, 14.0,
        shape="circle", description="Spawns Tadpole frog that generates bubbles & tokens.",
    ),
    "pop_star_bubble": TokenSpec(
        "pop_star_bubble", "Pop Star Bubble", "blue_meta", (102, 226, 255), 5.0, 74.0, 24.0,
        shape="ring", description="Blue field bubble; feeds Pop Star growth.",
    ),
    "golden_bubble": TokenSpec(
        "golden_bubble", "Golden Bubble", "blue_meta", (255, 226, 92), 6.0, 84.0, 42.0,
        shape="ring", description="High-value golden bubble spawned during Tide/Pop.",
    ),
    "tide_wave": TokenSpec(
        "tide_wave", "Tide Wave", "blue_meta", (24, 96, 214), 6.5, 80.0, 20.0,
        shape="chevron", description="Tide Popper surge multiplying bubbles.",
    ),
    # Red Hive meta
    "red_boost": TokenSpec(
        "red_boost", "Red Boost", "red_meta", (235, 58, 52), 7.5, 76.0, 10.0,
        shape="flame", description="+20% red pollen stack (max 10).",
    ),
    "target_practice": TokenSpec(
        "target_practice", "Target Practice", "red_meta", (255, 94, 42), 7.5, 86.0, 12.0,
        shape="target", description="Spawns 3 Precise Bee shooting targets.",
    ),
    "precise_target": TokenSpec(
        "precise_target", "Precise Target", "red_meta", (255, 56, 118), 6.0, 115.0, 38.0,
        shape="crosshair", description="Standing in all 3 targets triggers Super-Crit & Mark!",
    ),
    "flame_fuel": TokenSpec(
        "flame_fuel", "Flame Fuel", "red_meta", (255, 136, 24), 7.0, 89.0, 18.0,
        shape="flame", description="Supercharges Scorch Star flame conversion & pollen.",
    ),
    "inferno": TokenSpec(
        "inferno", "Inferno", "red_meta", (210, 48, 28), 7.0, 85.0, 16.0,
        shape="flame", description="Spicy Bee flame ring summoning.",
    ),
    "scorch_flame_ring": TokenSpec(
        "scorch_flame_ring", "Scorch Flame", "red_meta", (255, 102, 18), 5.0, 72.0, 26.0,
        shape="ring", description="Active flame patch powering Scorch Star multiplier.",
    ),
    # White Hive meta
    "white_boost": TokenSpec(
        "white_boost", "White Boost", "white_meta", (222, 214, 194), 7.5, 74.0, 10.0,
        shape="circle", description="+20% white pollen stack (max 10).",
    ),
    "triangulate": TokenSpec(
        "triangulate", "Triangulate", "white_meta", (184, 245, 224), 7.0, 106.0, 34.0,
        shape="triangle", description="Vector Bee triangle sweep multiplying overlapping Marks.",
    ),
    "pollen_mark": TokenSpec(
        "pollen_mark", "Pollen Mark", "white_meta", (245, 232, 110), 8.0, 82.0, 14.0,
        shape="mark", description="Drops a Pollen Mark aura boosting pollen inside.",
    ),
    "honey_mark": TokenSpec(
        "honey_mark", "Honey Mark", "white_meta", (250, 178, 52), 8.0, 80.0, 12.0,
        shape="mark", description="Drops a Honey Mark aura converting pollen to honey.",
    ),
    "mark_surge": TokenSpec(
        "mark_surge", "Mark Surge", "white_meta", (142, 240, 210), 7.0, 94.0, 24.0,
        shape="triangle", description="Extends and pulses all active marks in the field.",
    ),
    "gummy_morph": TokenSpec(
        "gummy_morph", "Gummy Morph", "white_meta", (240, 112, 222), 8.0, 96.0, 22.0,
        shape="star", description="Blankets the field in goo & boosts Gummy Star.",
    ),
    "coconut_drop": TokenSpec(
        "coconut_drop", "Coconut Drop", "white_meta", (166, 122, 74), 4.5, 92.0, 48.0,
        shape="ring", description="Incoming Coconut catch target with massive instant convert.",
    ),
    # Shared / Bomb / Duped / Hazard
    "duped_ability": TokenSpec(
        "duped_ability", "Duped Ability Token", "white_meta", (168, 255, 255), 6.5, 98.0, 30.0,
        shape="diamond", description="Elevated Digital Bee duped token (+extra stack & corruption).",
    ),
    "fuzz_bomb": TokenSpec(
        "fuzz_bomb", "Fuzz Bomb", "bomb", (174, 152, 198), 7.0, 72.0, 14.0,
        shape="circle", description="Pollinates flowers around the field.",
    ),
    "bomb_plus": TokenSpec(
        "bomb_plus", "Bomb+", "bomb", (96, 98, 112), 6.5, 58.0, 12.0,
        shape="circle", description="Burst pollen collection around player.",
    ),
    "vicious_spike": TokenSpec(
        "vicious_spike", "Vicious Spike", "hazard", (178, 30, 220), 3.0, -140.0, 0.0,
        is_hazard=True, shape="spike", description="Danger: Vicious Bee thorn spike — dodge!",
    ),
    "stinger": TokenSpec(
        "stinger", "Stinger", "loot", (196, 62, 240), 12.0, 110.0, 15.0,
        shape="diamond", description="Rare Stinger drop from Vicious Bee.",
    ),
    "blue_bomb": TokenSpec(
        "blue_bomb", "Blue Bomb", "blue_meta", (56, 108, 208), 6.5, 56.0, 11.0,
        shape="circle", description="Blue pollen burst.",
    ),
    "red_bomb": TokenSpec(
        "red_bomb", "Red Bomb", "red_meta", (202, 68, 68), 6.5, 56.0, 11.0,
        shape="circle", description="Red pollen burst.",
    ),
    "bear_morph": TokenSpec(
        "bear_morph", "Bear Morph", "boost", (156, 110, 68), 8.0, 84.0, 16.0,
        shape="circle", description="x2 pollen & +4 movespeed for 30s.",
    ),
    # Beesmas 2026 & Blooms
    "bloom": TokenSpec(
        "bloom", "Bloom Flower", "beesmas", (64, 242, 96), 12.0, 126.0, 36.0,
        shape="flower", description="Beesmas Bloom flower target — pop to drop Bloom Petals & Shooting Stars.",
    ),
    "bloom_petal": TokenSpec(
        "bloom_petal", "Bloom Petal", "beesmas", (255, 86, 176), 7.5, 132.0, 44.0,
        shape="petal", description="x2 color pollen, +40-60% unique instant conversion & +1% crit chance.",
    ),
    "shooting_star": TokenSpec(
        "shooting_star", "Shooting Star", "beesmas", (148, 255, 68), 6.5, 138.0, 52.0,
        shape="star", description="High-level Bloom Shooting Star burst granting massive pollen & inspire.",
    ),
    "festive_gift": TokenSpec(
        "festive_gift", "Festive Gift", "beesmas", (28, 196, 78), 8.5, 120.0, 30.0,
        shape="gift", description="Festive Bee / Honey Wreath gift token dropping treats, buffs & Gingerbread Bears.",
    ),
    "snowflake_token": TokenSpec(
        "snowflake_token", "Snowflake", "beesmas", (192, 224, 255), 9.0, 96.0, 16.0,
        shape="snowflake", description="Beesmas Snowflake currency & Cool Breeze buff token.",
    ),
    "gingerbread_bear": TokenSpec(
        "gingerbread_bear", "Gingerbread Bear", "beesmas", (182, 92, 32), 14.0, 148.0, 28.0,
        shape="bear", description="Rare Beesmas Gingerbread Bear (+1% gifted chance & holiday catalog currency).",
    ),
}

NECTAR_TYPES: tuple[NectarType, ...] = (
    "comforting",
    "motivating",
    "satisfying",
    "refreshing",
    "invigorating",
)

NECTAR_FIELDS: dict[NectarType, tuple[str, ...]] = {
    "comforting": ("Pine Tree", "Bamboo", "Dandelion"),
    "motivating": ("Rose", "Spider", "Stump", "Mushroom"),
    "satisfying": ("Pumpkin", "Pineapple", "Sunflower"),
    "refreshing": ("Coconut", "Strawberry", "Blue Flower"),
    "invigorating": ("Pepper", "Mountain Top", "Cactus", "Clover"),
}

PLANTERS: dict[str, PlanterSpec] = {
    "paper": PlanterSpec("paper", "Paper Planter", 1.0, ("satisfying", "comforting"), 1.0, "basic"),
    "ticket": PlanterSpec("ticket", "Ticket Planter", 2.0, ("invigorating", "refreshing"), 1.15, "basic"),
    "plastic": PlanterSpec("plastic", "Plastic Planter", 2.0, ("comforting", "motivating"), 1.1, "early"),
    "candy": PlanterSpec("candy", "Candy Planter", 4.0, ("satisfying", "refreshing"), 1.25, "mid"),
    "blue_clay": PlanterSpec("blue_clay", "Blue Clay Planter", 6.0, ("comforting", "refreshing"), 1.4, "mid"),
    "red_clay": PlanterSpec("red_clay", "Red Clay Planter", 6.0, ("invigorating", "motivating"), 1.4, "mid"),
    "tacky": PlanterSpec("tacky", "Tacky Planter", 8.0, ("satisfying", "motivating"), 1.5, "mid"),
    "pesticide": PlanterSpec("pesticide", "Pesticide Planter", 10.0, ("motivating", "satisfying"), 1.65, "late"),
    "heat_treated": PlanterSpec("heat_treated", "Heat-Treated Planter", 12.0, ("invigorating", "motivating"), 1.85, "endgame"),
    "hydroponic": PlanterSpec("hydroponic", "Hydroponic Planter", 12.0, ("refreshing", "comforting"), 1.85, "endgame"),
    "petal": PlanterSpec("petal", "Petal Planter", 14.0, ("satisfying", "comforting"), 1.9, "endgame"),
    "planter_of_plenty": PlanterSpec("planter_of_plenty", "Planter of Plenty", 16.0, ("comforting", "motivating", "satisfying", "refreshing", "invigorating"), 2.15, "mythic"),
    "festive": PlanterSpec("festive", "Festive Planter", 4.0, ("satisfying", "invigorating"), 1.55, "event"),
    "sticker": PlanterSpec("sticker", "Sticker Planter", 3.0, ("comforting", "refreshing"), 1.2, "event"),
}

DISPENSERS: dict[str, DispenserSpec] = {
    "wealth_clock": DispenserSpec("wealth_clock", "Wealth Clock", 60.0, 0, "Dispenser:WealthClock", "+1x Wealth Clock Buff & Tickets"),
    "blueberry": DispenserSpec("blueberry", "Blueberry Dispenser", 240.0, 0, "Dispenser:Blueberry", "Free Blueberries"),
    "strawberry": DispenserSpec("strawberry", "Strawberry Dispenser", 240.0, 0, "Dispenser:Strawberry", "Free Strawberries"),
    "treat": DispenserSpec("treat", "Treat Dispenser", 60.0, 0, "Dispenser:Treat", "Free Treats"),
    "royal_jelly": DispenserSpec("royal_jelly", "Royal Jelly Dispenser", 1320.0, 0, "Dispenser:RoyalJelly", "Daily Royal Jelly"),
    "glue": DispenserSpec("glue", "Glue Dispenser", 1320.0, 15, "Dispenser:Glue", "Daily Glue"),
    "coconut": DispenserSpec("coconut", "Coconut Dispenser", 240.0, 35, "Dispenser:Coconut", "Free Coconuts"),
    "ant_pass": DispenserSpec("ant_pass", "Ant Pass Dispenser", 120.0, 20, "Dispenser:AntPass", "Free Ant Pass"),
    "mondo_chick": DispenserSpec("mondo_chick", "Mondo Chick", 60.0, 25, "Field:Mountain Top", "Hourly Mondo Loot & Blessing"),
}

BEESMAS_STATIONS: dict[str, BeesmasStationSpec] = {
    "stockings": BeesmasStationSpec("stockings", "Brown Bear's Stockings", 60.0, 0, "Beesmas:Stockings", "Hourly Gingerbread, Snowflakes & Treats", "Brown Bear"),
    "honey_wreath": BeesmasStationSpec("honey_wreath", "Honey Bee's Honey Wreath", 30.0, 0, "Beesmas:HoneyWreath", "Converts Bag Pollen into Honey Gift Tokens", "Honey Bee"),
    "feast": BeesmasStationSpec("feast", "Polar Bear's Beesmas Feast", 90.0, 15, "Beesmas:Feast", "Beesmas Feast Buff & Holiday Loot", "Polar Bear"),
    "gingerbread_house": BeesmasStationSpec("gingerbread_house", "Mother Bear's Gingerbread House", 120.0, 0, "Beesmas:GingerbreadHouse", "+1 Gingerbread Bear per 2h Playtime", "Mother Bear"),
    "snow_machine": BeesmasStationSpec("snow_machine", "Blue HQ Snow Machine", 120.0, 5, "Beesmas:SnowMachine", "Summons Server Snowfall & Snowflakes", "Bucko Bee"),
    "candles": BeesmasStationSpec("candles", "Riley Bee's Honeyday Candles", 240.0, 5, "Beesmas:HoneydayCandles", "3 Flame Bees + Soft/Hard Wax", "Riley Bee"),
    "samovar": BeesmasStationSpec("samovar", "Dapper Bear's Samovar", 360.0, 10, "Beesmas:Samovar", "Nectar Vial + Turpentine/Wax Progress", "Dapper Bear"),
    "lid_art": BeesmasStationSpec("lid_art", "Onett's Lid Art", 240.0, 25, "Beesmas:LidArt", "Summons Gifted Mythic Helpers & Loot", "Onett"),
    "gummy_beacon": BeesmasStationSpec("gummy_beacon", "Gummy Bear's Gummy Beacon", 240.0, 20, "Beesmas:GummyBeacon", "Field Goo Blanket & Gumdrops", "Gummy Bear"),
}

QUEST_GIVERS: dict[str, QuestGiverSpec] = {
    "polar_bear": QuestGiverSpec("polar_bear", "Polar Bear", "Quest:Polar", "Polar Power (+Bee Energy)", ("Pumpkin", "Cactus", "Pine Tree"), ("werewolf", "scorpion", "mantis")),
    "bucko_bee": QuestGiverSpec("bucko_bee", "Bucko Bee", "Quest:Bucko", "Blue Extracts & Tide Prep", ("Pine Tree", "Bamboo", "Blue Flower"), ("rhino_beetle", "mantis")),
    "riley_bee": QuestGiverSpec("riley_bee", "Riley Bee", "Quest:Riley", "Red Extracts & Dark Scythe Prep", ("Pepper", "Rose", "Strawberry"), ("ladybug", "scorpion")),
    "brown_bear": QuestGiverSpec("brown_bear", "Brown Bear", "Quest:Brown", "Honey & Royal Jelly Progression", ("Clover", "Spider", "Pineapple"), ()),
    "black_bear": QuestGiverSpec("black_bear", "Black Bear", "Quest:Black", "Mythic Egg & Star Jelly Line", ("Sunflower", "Dandelion", "Stump"), ()),
    "spirit_bear": QuestGiverSpec("spirit_bear", "Spirit Bear", "Quest:Spirit", "Spirit Petals & Wind Shrine", ("Coconut", "Mountain Top", "Pumpkin"), ()),
    "honey_bee": QuestGiverSpec("honey_bee", "Honey Bee", "Quest:Honey", "Honey Wreath & Conversion", ("Dandelion", "Clover"), ()),
    "bee_bear": QuestGiverSpec("bee_bear", "Bee Bear (Beesmas)", "Quest:BeeBear", "Festive Wreath, Doodle Cub & Catalog Quests", ("Pine Tree", "Sunflower", "Pepper", "Spider"), ("ladybug", "mantis", "werewolf")),
}

VIC_PATROL_FIELDS: tuple[str, ...] = (
    "Clover",
    "Spider",
    "Cactus",
    "Rose",
    "Mountain Top",
    "Pepper",
)

MOB_RESPAWN_MIN: dict[str, float] = {
    "ladybug": 5.0,
    "rhino_beetle": 5.0,
    "mantis": 20.0,
    "scorpion": 20.0,
    "spider": 30.0,
    "werewolf": 60.0,
    "mondo_chick": 60.0,
}

MOB_FIELDS: dict[str, tuple[str, ...]] = {
    "ladybug": ("Mushroom", "Strawberry", "Clover"),
    "rhino_beetle": ("Blue Flower", "Bamboo", "Pineapple", "Clover"),
    "mantis": ("Pineapple", "Pine Tree"),
    "scorpion": ("Rose",),
    "spider": ("Spider",),
    "werewolf": ("Cactus", "Pumpkin", "Pine Tree"),
    "mondo_chick": ("Mountain Top",),
}
