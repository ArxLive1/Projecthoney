"""High-fidelity 20Hz Bee Swarm Simulator physics & field simulator + RGB renderer."""

from __future__ import annotations

import math
import random
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from revmacro.adapters.base import MacroAdapter
from revmacro.adapters.desktop import compute_effective_movespeed
from revmacro.core.bss_data import FIELDS, TOKENS, FieldInfo, HiveColor
from revmacro.core.models import FieldMechanicState, HUDState

FRAME_W = 640
FRAME_H = 380
FIELD_MARGIN_X = 48
FIELD_TOP = 54
FIELD_BOTTOM = 326


@dataclass
class SimToken:
    sim_id: int
    token_class: str
    x: float
    z: float
    age_sec: float = 0.0
    ttl_sec: float = 7.5
    is_duped: bool = False


@dataclass
class SimMark:
    kind: str  # pollen_mark | honey_mark
    x: float
    z: float
    radius: float = 9.0
    ttl_sec: float = 9.0


@dataclass
class SimPreciseTarget:
    idx: int
    x: float
    z: float
    ttl_sec: float = 6.5
    hit: bool = False


@dataclass
class SimBalloon:
    x: float
    z: float
    pollen: float = 0.0
    ttl_sec: float = 28.0


@dataclass
class SimViciousBoss:
    x: float
    z: float
    hp: float = 100.0
    max_hp: float = 100.0
    spike_timer: float = 2.0


@dataclass
class SimBloom:
    bloom_id: int
    rarity: str
    level: int
    x: float
    z: float
    hp: float = 100.0
    max_hp: float = 100.0
    ttl_sec: float = 45.0


class SimulatedBSSAdapter(MacroAdapter):
    """Physics simulator + RGB frame generator for headless dev, UI Studio & benchmarks."""

    name = "simulator"

    def __init__(
        self,
        field_name: str = "Pine Tree",
        hive_color: HiveColor = "blue",
        base_movespeed: float = 31.0,
        seed: int | None = None,
    ) -> None:
        self.rng = random.Random(seed)
        self.field_name = field_name if field_name in FIELDS else "Pine Tree"
        self.hive_color: HiveColor = hive_color
        self.base_movespeed = base_movespeed

        self.player_x: float = 0.0
        self.player_z: float = 0.0
        self.sprinkler_x: float = 0.0
        self.sprinkler_z: float = 0.0
        self.trail: deque[tuple[float, float]] = deque(maxlen=65)

        self.sim_time: float = 0.0
        self._next_id: int = 1
        self._spawn_accum: float = 0.0
        self._mechanic_accum: float = 0.0
        self._bloom_accum: float = 0.0
        self._star_timer: float = 14.0
        self._star_active_remaining: float = 0.0

        self.bag_pollen: float = 0.0
        self.bag_capacity: float = 18_000_000.0
        self.honey_total: float = 0.0
        self.balloon_blessing: int = 24 if hive_color == "blue" else 6

        self.haste_stacks: int = 4
        self.haste_timer: float = 20.0
        self.focus_stacks: int = 6
        self.focus_timer: float = 20.0
        self.melody_timer: float = 18.0
        self.baby_love_timer: float = 14.0
        self.bear_morph_timer: float = 0.0
        self.bloom_petal_timer: float = 0.0
        self.oil_active: bool = True

        self.is_night: bool = False
        self.night_remaining: float = 0.0
        self.ambient_luminance: float = 0.88

        self.beesmas_enabled: bool = True
        self.tokens: list[SimToken] = []
        self.marks: list[SimMark] = []
        self.precise_targets: list[SimPreciseTarget] = []
        self.balloons: list[SimBalloon] = []
        self.blooms: list[SimBloom] = []
        self.triangulate_phase: float = 0.0
        self.triangulate_active_sec: float = 0.0
        self.triangulate_origin: tuple[float, float] = (0.0, 0.0)
        self.vicious_boss: SimViciousBoss | None = None

        # Per-tick events drained by orchestrator / benchmark
        self.collected_events: list[dict[str, Any]] = []
        self._honey_window: deque[tuple[float, float]] = deque(maxlen=240)
        self._recompute_field_setup()
        self._seed_initial_tokens()

    @property
    def field_info(self) -> FieldInfo:
        return FIELDS[self.field_name]

    def _recompute_field_setup(self) -> None:
        info = self.field_info
        if info.recommended_anchor == "tide_wall":
            self.sprinkler_x = -info.width_studs * 0.16
            self.sprinkler_z = -info.depth_studs * 0.12
        else:
            self.sprinkler_x = 0.0
            self.sprinkler_z = 0.0
        self.player_x = self.sprinkler_x
        self.player_z = self.sprinkler_z
        self.trail.clear()

    def configure(self, field_name: str, hive_color: HiveColor, base_movespeed: float) -> None:
        changed = field_name != self.field_name or hive_color != self.hive_color
        self.field_name = field_name if field_name in FIELDS else self.field_name
        self.hive_color = hive_color
        self.base_movespeed = base_movespeed
        if changed:
            self.tokens.clear()
            self.marks.clear()
            self.precise_targets.clear()
            self.balloons.clear()
            self.blooms.clear()
            self.bloom_petal_timer = 0.0
            self._bloom_accum = 0.0
            self.vicious_boss = None
            self.triangulate_active_sec = 0.0
            self._recompute_field_setup()
            self._seed_initial_tokens()

    def spawn_blooms(self, count: int = 1) -> list[SimBloom]:
        """Spawn Beesmas field Blooms inside the playable field bounds."""
        info = self.field_info
        hw = info.width_studs * 0.40
        hd = info.depth_studs * 0.40
        rarity_table = [
            ("Common", 1, 30),
            ("Rare", 2, 28),
            ("Epic", 3, 22),
            ("Legendary", 4, 14),
            ("Supreme", 5, 6),
        ]
        names, levels, weights = zip(*rarity_table)
        created: list[SimBloom] = []
        for _ in range(max(0, count)):
            idx = self.rng.choices(range(len(names)), weights=weights, k=1)[0]
            rarity = names[idx]
            level = levels[idx]
            x = self.rng.uniform(-hw, hw)
            z = self.rng.uniform(-hd, hd)
            max_hp = 100.0
            bloom = SimBloom(
                bloom_id=self._next_id,
                rarity=rarity,
                level=level,
                x=round(x, 2),
                z=round(z, 2),
                hp=max_hp,
                max_hp=max_hp,
                ttl_sec=45.0,
            )
            self._next_id += 1
            self.blooms.append(bloom)
            created.append(bloom)
        return created

    def _seed_initial_tokens(self) -> None:
        for _ in range(9):
            self._spawn_token()
        if self.beesmas_enabled:
            self.spawn_blooms(1)
        if self.hive_color == "blue":
            self.balloons.append(SimBalloon(self.sprinkler_x - 3, self.sprinkler_z - 2, 1_500_000.0, 35.0))
        elif self.hive_color == "red":
            self._spawn_precise_targets()
        elif self.hive_color == "white":
            self.marks.append(SimMark("pollen_mark", -4.0, -2.0, 9.5, 14.0))
            self.marks.append(SimMark("honey_mark", 5.0, 2.0, 9.5, 14.0))
            self.triangulate_active_sec = 8.0
            self.triangulate_origin = (0.0, 0.0)

    def _choose_token_class(self) -> str:
        if self.hive_color == "blue":
            pool = [
                ("token_link", 11), ("blue_boost", 18), ("inflate_balloons", 12),
                ("summon_frog", 10), ("pop_star_bubble", 16), ("golden_bubble", 5),
                ("tide_wave", 7), ("focus", 8), ("melody", 7), ("haste", 7),
                ("baby_love", 6), ("inspire", 5), ("blue_bomb", 8), ("duped_ability", 4),
                ("treat", 4),
            ]
        elif self.hive_color == "red":
            pool = [
                ("token_link", 11), ("red_boost", 18), ("target_practice", 12),
                ("flame_fuel", 14), ("inferno", 10), ("scorch_flame_ring", 14),
                ("focus", 9), ("melody", 9), ("haste", 8), ("baby_love", 6),
                ("inspire", 6), ("mark_surge", 7), ("pollen_mark", 7), ("red_bomb", 8),
                ("duped_ability", 4), ("treat", 3),
            ]
        elif self.hive_color == "white":
            pool = [
                ("token_link", 12), ("white_boost", 16), ("triangulate", 13),
                ("mark_surge", 11), ("pollen_mark", 11), ("honey_mark", 9),
                ("gummy_morph", 9), ("coconut_drop", 8), ("duped_ability", 9),
                ("focus", 8), ("melody", 8), ("haste", 7), ("baby_love", 7),
                ("inspire", 6), ("fuzz_bomb", 9), ("bomb_plus", 6),
            ]
        else:
            pool = [
                ("token_link", 11), ("blue_boost", 10), ("red_boost", 10),
                ("white_boost", 10), ("focus", 10), ("melody", 9), ("haste", 10),
                ("baby_love", 7), ("inspire", 7), ("fuzz_bomb", 9), ("bomb_plus", 8),
                ("bear_morph", 5), ("inflate_balloons", 5), ("target_practice", 4),
                ("triangulate", 4), ("royal_jelly", 4), ("treat", 5),
            ]
        if self.beesmas_enabled:
            pool.extend([
                ("festive_gift", 3),
                ("snowflake_token", 4),
                ("bloom_petal", 3),
            ])
        classes, weights = zip(*pool)
        return self.rng.choices(classes, weights=weights, k=1)[0]

    def _spawn_token(self, token_class: str | None = None, near: tuple[float, float] | None = None) -> SimToken:
        info = self.field_info
        tc = token_class or self._choose_token_class()
        spec = TOKENS[tc]
        hw = info.width_studs * 0.44
        hd = info.depth_studs * 0.44
        if near is not None:
            x = max(-hw, min(hw, near[0] + self.rng.uniform(-10, 10)))
            z = max(-hd, min(hd, near[1] + self.rng.uniform(-10, 10)))
        else:
            x = self.rng.uniform(-hw, hw)
            z = self.rng.uniform(-hd, hd)
        is_duped = (tc == "duped_ability") or (self.rng.random() < (0.14 if self.hive_color == "white" else 0.05))
        tok = SimToken(
            sim_id=self._next_id,
            token_class=tc,
            x=round(x, 2),
            z=round(z, 2),
            ttl_sec=spec.base_ttl_sec,
            is_duped=is_duped,
        )
        self._next_id += 1
        self.tokens.append(tok)
        return tok

    def _spawn_precise_targets(self) -> None:
        info = self.field_info
        hw = info.width_studs * 0.36
        hd = info.depth_studs * 0.36
        base_angle = self.rng.uniform(0, math.tau)
        self.precise_targets.clear()
        for idx in range(3):
            ang = base_angle + idx * (math.tau / 3.0) + self.rng.uniform(-0.22, 0.22)
            rad = self.rng.uniform(10.0, min(hw, hd) * 0.85)
            x = max(-hw, min(hw, self.sprinkler_x + math.cos(ang) * rad))
            z = max(-hd, min(hd, self.sprinkler_z + math.sin(ang) * rad))
            self.precise_targets.append(SimPreciseTarget(idx=idx, x=round(x, 2), z=round(z, 2), ttl_sec=6.8))

    def trigger_night(self, spawn_vic: bool = True, duration_sec: float = 28.0) -> None:
        """Manually induce dusk/night & optional Vicious Bee encounter for testing Vic Hop."""
        self.is_night = True
        self.night_remaining = duration_sec
        self.ambient_luminance = 0.26
        if spawn_vic and self.vicious_boss is None:
            self.vicious_boss = SimViciousBoss(x=8.0, z=-5.0, hp=100.0, max_hp=100.0, spike_timer=1.2)
            self._spawn_token("vicious_spike", near=(self.player_x, self.player_z))

    def effective_movespeed(self) -> float:
        return compute_effective_movespeed(
            self.base_movespeed,
            self.haste_stacks,
            bear_morph=self.bear_morph_timer > 0,
            oil_active=self.oil_active,
        )

    def _pollen_multiplier(self) -> float:
        mult = self.field_info.base_honey_rate
        mult *= 1.0 + 0.08 * self.focus_stacks
        if self.melody_timer > 0:
            mult *= 1.35
        if self.baby_love_timer > 0:
            mult *= 1.65
        if self.bear_morph_timer > 0:
            mult *= 1.5
        if self._star_active_remaining > 0:
            mult *= 2.8
        # Inside overlapping Vector Marks
        inside_marks = sum(1 for m in self.marks if math.hypot(self.player_x - m.x, self.player_z - m.z) <= m.radius)
        if inside_marks > 0:
            mult *= 1.0 + 0.45 * inside_marks
        if self.balloons:
            mult *= 1.0 + min(0.8, 0.22 * len(self.balloons))
        if self.bloom_petal_timer > 0:
            mult *= 1.45
        return mult

    def _award_pollen(self, base_amount: float) -> None:
        gain = base_amount * self._pollen_multiplier()
        self.bag_pollen = min(self.bag_capacity, self.bag_pollen + gain)
        instant_convert = 0.48 if self.hive_color == "red" else (0.42 if self.hive_color == "white" else 0.34)
        if self.bloom_petal_timer > 0:
            instant_convert = min(1.0, instant_convert + 0.18)
        converted = gain * instant_convert
        self.honey_total += converted
        if self.balloons:
            self.balloons[0].pollen += gain * 0.28

    def convert_at_hive(self) -> float:
        """Convert bag pollen and field balloon pollen into honey."""
        balloon_sum = sum(b.pollen for b in self.balloons)
        blessing_bonus = 1.0 + 0.02 * self.balloon_blessing
        converted = (self.bag_pollen + balloon_sum) * blessing_bonus
        self.honey_total += converted
        self.bag_pollen = 0.0
        had_balloon = bool(self.balloons)
        if had_balloon:
            self.balloon_blessing = min(60, self.balloon_blessing + len(self.balloons) * 2)
        self.balloons.clear()
        self.collected_events.append({"kind": "convert", "amount": converted, "had_balloon": had_balloon})
        return converted

    def _collect_single(self, tok: SimToken) -> None:
        spec = TOKENS[tok.token_class]
        duped_mult = 1.65 if tok.is_duped else 1.0
        if spec.is_hazard or tok.token_class == "vicious_spike":
            # Mild knockback penalty when stepping into a thorn spike
            self.collected_events.append({"kind": "hazard_hit", "token_class": tok.token_class})
            return
        self._award_pollen(spec.pollen_bonus * 16_000.0 * duped_mult)
        self.collected_events.append({"kind": "token", "token_class": tok.token_class, "category": spec.category})

        if tok.token_class == "haste":
            self.haste_stacks = min(10, self.haste_stacks + 1)
            self.haste_timer = 20.0
        elif tok.token_class == "focus":
            self.focus_stacks = min(10, self.focus_stacks + 1)
            self.focus_timer = 20.0
        elif tok.token_class == "melody":
            self.melody_timer = 30.0
        elif tok.token_class == "baby_love":
            self.baby_love_timer = 30.0
        elif tok.token_class == "bear_morph":
            self.bear_morph_timer = 30.0
        elif tok.token_class == "bloom":
            self._award_pollen(250_000.0)
            self.bloom_petal_timer = max(self.bloom_petal_timer, 12.0)
        elif tok.token_class == "bloom_petal":
            self.bloom_petal_timer = 20.0
        elif tok.token_class == "shooting_star":
            self._award_pollen(420_000.0)
        elif tok.token_class == "festive_gift":
            self.baby_love_timer = max(self.baby_love_timer, 18.0)
            if self.rng.random() < 0.25:
                self._spawn_token("gingerbread_bear", near=(tok.x, tok.z))
        elif tok.token_class == "snowflake_token":
            self._award_pollen(120_000.0)
        elif tok.token_class == "gingerbread_bear":
            self._award_pollen(180_000.0)
        elif tok.token_class == "inflate_balloons":
            if len(self.balloons) < 4:
                self.balloons.append(SimBalloon(tok.x, tok.z, 250_000.0, 32.0))
        elif tok.token_class == "target_practice":
            self._spawn_precise_targets()
        elif tok.token_class == "pollen_mark":
            self.marks.append(SimMark("pollen_mark", tok.x, tok.z, 9.5, 11.0))
        elif tok.token_class == "honey_mark":
            self.marks.append(SimMark("honey_mark", tok.x, tok.z, 9.5, 11.0))
            self.bag_pollen = max(0.0, self.bag_pollen - self.bag_capacity * 0.08)
            self.honey_total += self.bag_capacity * 0.06
        elif tok.token_class == "mark_surge":
            for m in self.marks:
                m.ttl_sec += 4.0
        elif tok.token_class == "triangulate":
            self.triangulate_active_sec = 7.5
            self.triangulate_origin = (self.player_x, self.player_z)
            overlap_bonus = 1 + sum(
                1 for m in self.marks if math.hypot(self.player_x - m.x, self.player_z - m.z) <= m.radius + 3.0
            )
            self._award_pollen(240_000.0 * overlap_bonus)
            self.collected_events.append({"kind": "triangulate_hit", "overlap": overlap_bonus})
        elif tok.token_class == "token_link":
            # Sweep remaining non-hazard tokens instantly
            swept = [t for t in self.tokens if t.sim_id != tok.sim_id and not TOKENS[t.token_class].is_hazard]
            self.tokens = [t for t in self.tokens if t.sim_id == tok.sim_id or TOKENS[t.token_class].is_hazard]
            for st in swept:
                st_spec = TOKENS[st.token_class]
                self._award_pollen(st_spec.pollen_bonus * 13_500.0 * (1.5 if st.is_duped else 1.0))
                self.collected_events.append({"kind": "token", "token_class": st.token_class, "category": st_spec.category})

    def apply_movement(self, dx: float, dz: float, dt: float, jump: bool = False) -> None:
        mag = math.hypot(dx, dz)
        if mag > 1e-4:
            ndx, ndz = dx / mag, dz / mag
            speed = self.effective_movespeed()
            self.player_x += ndx * speed * min(mag, 1.0) * dt
            self.player_z += ndz * speed * min(mag, 1.0) * dt
        hw = self.field_info.width_studs * 0.47
        hd = self.field_info.depth_studs * 0.47
        self.player_x = max(-hw, min(hw, self.player_x))
        self.player_z = max(-hd, min(hd, self.player_z))
        self.trail.append((round(self.player_x, 2), round(self.player_z, 2)))
        self.step_physics(dt)

    def step_physics(self, dt: float) -> None:
        self.sim_time += dt
        # Passive gathering under feet
        self._award_pollen(11_000.0 * dt)

        # Buff timers
        self.haste_timer -= dt
        if self.haste_timer <= 0 and self.haste_stacks > 0:
            self.haste_stacks -= 1
            self.haste_timer = 10.0
        self.focus_timer -= dt
        if self.focus_timer <= 0 and self.focus_stacks > 0:
            self.focus_stacks -= 1
            self.focus_timer = 10.0
        self.melody_timer = max(0.0, self.melody_timer - dt)
        self.baby_love_timer = max(0.0, self.baby_love_timer - dt)
        self.bear_morph_timer = max(0.0, self.bear_morph_timer - dt)
        self.bloom_petal_timer = max(0.0, self.bloom_petal_timer - dt)

        # Star Passive cycle (Pop Star / Scorch Star / Gummy Star)
        if self._star_active_remaining > 0:
            self._star_active_remaining = max(0.0, self._star_active_remaining - dt)
        else:
            self._star_timer -= dt
            if self._star_timer <= 0:
                self._star_active_remaining = 9.0
                self._star_timer = 18.0
                self.collected_events.append({"kind": "star_activated", "hive_color": self.hive_color})

        # Night transition decay
        if self.is_night:
            self.night_remaining -= dt
            self.ambient_luminance = 0.26
            if self.night_remaining <= 0 and self.vicious_boss is None:
                self.is_night = False
                self.ambient_luminance = 0.88
        else:
            self.ambient_luminance = 0.88

        # Spawn tokens
        self._spawn_accum += dt
        if self._spawn_accum >= 0.75 and len(self.tokens) < 16:
            self._spawn_accum = 0.0
            self._spawn_token()

        # Spawn Beesmas Blooms periodically
        if self.beesmas_enabled:
            self._bloom_accum += dt
            if self._bloom_accum >= 9.0:
                self._bloom_accum = 0.0
                if len(self.blooms) < 2:
                    self.spawn_blooms(1)

        # Spawn hive mechanics periodically
        self._mechanic_accum += dt
        if self._mechanic_accum >= 6.5:
            self._mechanic_accum = 0.0
            if self.hive_color == "red" and not self.precise_targets:
                self._spawn_precise_targets()
            elif self.hive_color == "white":
                if len(self.marks) < 3:
                    kind = "pollen_mark" if self.rng.random() < 0.6 else "honey_mark"
                    self.marks.append(SimMark(kind, self.rng.uniform(-12, 12), self.rng.uniform(-10, 10), 9.5, 11.5))
                if self.triangulate_active_sec <= 0:
                    self.triangulate_active_sec = 7.0
                    self.triangulate_origin = (self.player_x, self.player_z)
            elif self.hive_color == "blue" and len(self.balloons) < 2:
                self.balloons.append(SimBalloon(self.sprinkler_x + self.rng.uniform(-6, 6), self.sprinkler_z + self.rng.uniform(-6, 6), 300_000.0, 30.0))

        # Update token lifetimes and pickup radius
        pickup_r = 3.2
        remaining: list[SimToken] = []
        to_collect: list[SimToken] = []
        for tok in self.tokens:
            tok.age_sec += dt
            tok.ttl_sec -= dt
            if tok.ttl_sec <= 0:
                continue
            if math.hypot(self.player_x - tok.x, self.player_z - tok.z) <= pickup_r:
                to_collect.append(tok)
            else:
                remaining.append(tok)
        self.tokens = remaining
        for tok in to_collect:
            self._collect_single(tok)

        # Update active Beesmas Blooms
        if self.blooms:
            active_blooms: list[SimBloom] = []
            for b in self.blooms:
                b.ttl_sec -= dt
                if math.hypot(self.player_x - b.x, self.player_z - b.z) <= 6.5:
                    b.hp -= 60.0 * dt
                if b.hp <= 0:
                    self.collected_events.append({"kind": "bloom_popped", "rarity": b.rarity, "level": b.level})
                    self._spawn_token("bloom_petal", near=(b.x, b.z))
                    if b.level >= 3:
                        self._spawn_token("shooting_star", near=(b.x, b.z))
                        if self.rng.random() < 0.20:
                            self._spawn_token("gingerbread_bear", near=(b.x, b.z))
                elif b.ttl_sec > 0:
                    active_blooms.append(b)
            self.blooms = active_blooms

        # Update Precise Bee 3-target mechanic
        if self.precise_targets:
            for pt in self.precise_targets:
                pt.ttl_sec -= dt
                if not pt.hit and math.hypot(self.player_x - pt.x, self.player_z - pt.z) <= 3.6:
                    pt.hit = True
                    self._award_pollen(220_000.0)
                    self.collected_events.append({"kind": "precise_target_hit", "idx": pt.idx})
            if all(p.hit for p in self.precise_targets):
                self._award_pollen(950_000.0)
                self.marks.append(SimMark("pollen_mark", self.player_x, self.player_z, 10.0, 12.0))
                self.collected_events.append({"kind": "precise_super_crit"})
                self.precise_targets.clear()
            elif any(p.ttl_sec <= 0 for p in self.precise_targets):
                self.precise_targets.clear()

        # Update marks, balloons, triangulate sweep
        self.marks = [m for m in self.marks if (setattr(m, "ttl_sec", m.ttl_sec - dt) or m.ttl_sec > 0)]
        self.balloons = [b for b in self.balloons if (setattr(b, "ttl_sec", b.ttl_sec - dt) or b.ttl_sec > 0)]
        if self.triangulate_active_sec > 0:
            self.triangulate_active_sec = max(0.0, self.triangulate_active_sec - dt)
            self.triangulate_phase += dt * 1.4

        # Vicious Bee combat simulation
        if self.vicious_boss is not None:
            boss = self.vicious_boss
            boss.spike_timer -= dt
            dist_to_boss = math.hypot(self.player_x - boss.x, self.player_z - boss.z)
            if dist_to_boss <= 15.0:
                boss.hp -= 16.0 * dt
            if boss.spike_timer <= 0:
                boss.spike_timer = 1.9
                self._spawn_token("vicious_spike", near=(self.player_x, self.player_z))
            if boss.hp <= 0:
                self.vicious_boss = None
                self.collected_events.append({"kind": "vic_killed"})
                for _ in range(3):
                    self._spawn_token("stinger", near=(boss.x, boss.z))

        # Rolling honey/hr calculation
        self._honey_window.append((self.sim_time, self.honey_total))

    def honey_per_hour(self) -> float:
        if len(self._honey_window) < 2:
            return 0.0
        t0, h0 = self._honey_window[0]
        t1, h1 = self._honey_window[-1]
        span = max(1e-3, t1 - t0)
        return round(max(0.0, (h1 - h0) / span * 3600.0), 0)

    def _triangulate_vertices(self) -> list[tuple[float, float]]:
        if self.triangulate_active_sec <= 0:
            return []
        ox, oz = self.triangulate_origin
        r = 12.0
        return [
            (round(ox + math.cos(self.triangulate_phase + i * math.tau / 3.0) * r, 2),
             round(oz + math.sin(self.triangulate_phase + i * math.tau / 3.0) * r, 2))
            for i in range(3)
        ]

    def get_hud_state(self) -> HUDState:
        return HUDState(
            bag_pct=round(self.bag_pollen / self.bag_capacity * 100.0, 1),
            bag_pollen=round(self.bag_pollen, 0),
            bag_capacity=self.bag_capacity,
            honey_total=round(self.honey_total, 0),
            honey_per_hour=self.honey_per_hour(),
            ambient_luminance=round(self.ambient_luminance, 2),
            is_night=self.is_night,
            haste_stacks=self.haste_stacks,
            focus_stacks=self.focus_stacks,
            melody_active=self.melody_timer > 0,
            baby_love_active=self.baby_love_timer > 0,
            bear_morph_active=self.bear_morph_timer > 0,
            oil_active=self.oil_active,
            effective_movespeed=self.effective_movespeed(),
        )

    def get_mechanic_state(self) -> FieldMechanicState:
        boss_dict = None
        if self.vicious_boss is not None:
            boss_dict = {
                "x": round(self.vicious_boss.x, 2),
                "z": round(self.vicious_boss.z, 2),
                "hp": round(max(0.0, self.vicious_boss.hp), 1),
                "max_hp": self.vicious_boss.max_hp,
            }
        return FieldMechanicState(
            precise_targets=[{"idx": p.idx, "x": p.x, "z": p.z, "ttl_sec": round(p.ttl_sec, 1), "hit": float(p.hit)} for p in self.precise_targets if not p.hit],
            marks=[{"kind": m.kind, "x": round(m.x, 2), "z": round(m.z, 2), "radius": m.radius, "ttl_sec": round(m.ttl_sec, 1)} for m in self.marks],
            triangulate_vertices=self._triangulate_vertices(),
            balloons=[{"x": round(b.x, 2), "z": round(b.z, 2), "pollen": round(b.pollen, 0)} for b in self.balloons],
            balloon_blessing=self.balloon_blessing,
            pop_star_active=self.hive_color == "blue" and self._star_active_remaining > 0,
            pop_star_count=int(self._star_active_remaining * 3) if self.hive_color == "blue" and self._star_active_remaining > 0 else 0,
            scorch_star_active=self.hive_color == "red" and self._star_active_remaining > 0,
            scorch_star_count=int(self._star_active_remaining * 4) if self.hive_color == "red" and self._star_active_remaining > 0 else 0,
            gummy_star_active=self.hive_color == "white" and self._star_active_remaining > 0,
            gummy_star_count=int(self._star_active_remaining * 5) if self.hive_color == "white" and self._star_active_remaining > 0 else 0,
            vicious_boss=boss_dict,
            blooms=[
                {
                    "id": b.bloom_id,
                    "rarity": b.rarity,
                    "level": b.level,
                    "x": round(b.x, 2),
                    "z": round(b.z, 2),
                    "hp": round(max(0.0, b.hp), 1),
                    "max_hp": b.max_hp,
                    "ttl_sec": round(b.ttl_sec, 1),
                }
                for b in self.blooms
            ],
            bloom_petal_buff_active=self.bloom_petal_timer > 0,
        )

    def world_to_px(self, x: float, z: float) -> tuple[int, int]:
        info = self.field_info
        usable_w = FRAME_W - FIELD_MARGIN_X * 2
        usable_h = FIELD_BOTTOM - FIELD_TOP
        px = FIELD_MARGIN_X + (x / info.width_studs + 0.5) * usable_w
        py = FIELD_TOP + (z / info.depth_studs + 0.5) * usable_h
        return int(round(px)), int(round(py))

    def px_to_world(self, px: float, py: float) -> tuple[float, float]:
        info = self.field_info
        usable_w = FRAME_W - FIELD_MARGIN_X * 2
        usable_h = FIELD_BOTTOM - FIELD_TOP
        x = ((px - FIELD_MARGIN_X) / usable_w - 0.5) * info.width_studs
        z = ((py - FIELD_TOP) / usable_h - 0.5) * info.depth_studs
        return round(x, 2), round(z, 2)

    def capture_frame(self) -> np.ndarray:
        """Render a crisp 640x380 RGB viewport suitable for HybridCVDetector."""
        bg_color = (20, 24, 38) if self.is_night else (148, 178, 206)
        img = Image.new("RGB", (FRAME_W, FRAME_H), bg_color)
        draw = ImageDraw.Draw(img)

        # Field surface tinted slightly by biome without washing out token RGB signatures
        info = self.field_info
        base_field = (
            int(26 + 18 * info.red_ratio),
            int(58 if not self.is_night else 34),
            int(32 + 22 * info.blue_ratio),
        )
        draw.rectangle([FIELD_MARGIN_X, FIELD_TOP, FRAME_W - FIELD_MARGIN_X, FIELD_BOTTOM], fill=base_field)

        # Marks (subtle outer rings)
        for m in self.marks:
            cx, cy = self.world_to_px(m.x, m.z)
            r = int(m.radius * 5.2)
            col = (145, 138, 65) if m.kind == "pollen_mark" else (150, 112, 46)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=2)

        # Triangulate sweep
        tri = self._triangulate_vertices()
        if len(tri) == 3:
            pts = [self.world_to_px(x, z) for x, z in tri]
            draw.polygon(pts, outline=(120, 210, 180), width=2)

        # Sprinkler hub marker (distinct teal-silver anchor square)
        sx, sy = self.world_to_px(self.sprinkler_x, self.sprinkler_z)
        draw.rectangle([sx - 6, sy - 6, sx + 6, sy + 6], fill=(16, 224, 212))

        # Active tokens drawn as clean solid circles/markers matching TOKENS[cls].rgb
        # Note: exact solid token RGB cores make HybridCVDetector deterministic and fast!
        for tok in self.tokens:
            px, py = self.world_to_px(tok.x, tok.z)
            spec = TOKENS[tok.token_class]
            r = 8 if tok.token_class in ("precise_target", "vicious_spike") else 7
            if spec.is_hazard:
                draw.polygon([(px, py - r - 2), (px - r, py + r), (px + r, py + r)], fill=spec.rgb)
            else:
                draw.ellipse([px - r, py - r, px + r, py + r], fill=spec.rgb)

        # Active Beesmas Blooms rendered inside playable field bounds (never y < 12 or y >= FRAME_H - 12)
        bloom_rgb = TOKENS["bloom"].rgb
        for bl in self.blooms:
            bx, by = self.world_to_px(bl.x, bl.z)
            br = 9
            bx = max(FIELD_MARGIN_X + br, min(FRAME_W - FIELD_MARGIN_X - br, bx))
            by = max(FIELD_TOP + br, min(FIELD_BOTTOM - br, by))
            draw.ellipse([bx - br, by - br, bx + br, by + br], fill=bloom_rgb)

        # Precise targets rendered as bright crosshair discs
        for pt in self.precise_targets:
            if not pt.hit:
                px, py = self.world_to_px(pt.x, pt.z)
                draw.ellipse([px - 9, py - 9, px + 9, py + 9], fill=TOKENS["precise_target"].rgb)

        # Balloons
        for b in self.balloons:
            bx, by = self.world_to_px(b.x, b.z)
            draw.ellipse([bx - 10, by - 12, bx + 10, by + 6], outline=(98, 218, 255), width=2)

        # Vicious Bee boss marker
        if self.vicious_boss is not None:
            vx, vy = self.world_to_px(self.vicious_boss.x, self.vicious_boss.z)
            draw.rectangle([vx - 8, vy - 8, vx + 8, vy + 8], fill=(140, 20, 180))

        # Player marker (dark charcoal with amber dot)
        plx, ply = self.world_to_px(self.player_x, self.player_z)
        draw.ellipse([plx - 5, ply - 5, plx + 5, ply + 5], fill=(24, 24, 24), outline=(255, 255, 255))

        # Top HUD pollen bar (used by HUDAnalyzer pixel extraction!)
        bar_x0, bar_y0, bar_x1, bar_y1 = 180, 14, 460, 34
        draw.rectangle([bar_x0, bar_y0, bar_x1, bar_y1], fill=(32, 32, 36))
        fill_frac = max(0.0, min(1.0, self.bag_pollen / self.bag_capacity))
        fill_x1 = int(bar_x0 + (bar_x1 - bar_x0) * fill_frac)
        if fill_x1 > bar_x0:
            bar_color = (232, 72, 58) if fill_frac > 0.9 else (240, 188, 52)
            draw.rectangle([bar_x0, bar_y0, fill_x1, bar_y1], fill=bar_color)

        return np.asarray(img, dtype=np.uint8)

    def drain_events(self) -> list[dict[str, Any]]:
        events = list(self.collected_events)
        self.collected_events.clear()
        return events

    def press_key(self, key: str, hold: float = 0.05) -> None:
        if key.lower() == "e":
            # Interact action simulation
            self.step_physics(hold)

    def rotate_camera(self, steps: int) -> None:
        pass

    def emergency_stop(self) -> None:
        pass

    def get_capabilities(self) -> dict[str, Any]:
        return {
            "adapter": self.name,
            "os": "simulated",
            "frame_size": [FRAME_W, FRAME_H],
            "field": self.field_name,
            "hive_color": self.hive_color,
            "display_ready": True,
        }
