"""Built-in Bee Swarm Simulator parametric gather patterns."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PatternStep:
    keys: tuple[str, ...]
    base_duration: float
    camera_turn: int = 0
    drift_anchor_check: bool = False


def _flip(keys: tuple[str, ...], invert_lr: bool) -> tuple[str, ...]:
    if not invert_lr:
        return keys
    mapping = {"a": "d", "d": "a"}
    return tuple(mapping.get(k, k) for k in keys)


def _scale_steps(raw: list[PatternStep], size: float, reps: int, invert_lr: bool) -> list[PatternStep]:
    s = max(0.35, min(2.0, size))
    r = max(1, min(6, reps))
    out: list[PatternStep] = []
    for _ in range(r):
        for st in raw:
            out.append(PatternStep(
                keys=_flip(st.keys, invert_lr),
                base_duration=round(st.base_duration * s, 3),
                camera_turn=st.camera_turn,
                drift_anchor_check=st.drift_anchor_check,
            ))
    return out


def pattern_e_lol(size: float = 1.0, reps: int = 2, invert_lr: bool = False) -> list[PatternStep]:
    base = [
        PatternStep(("d",), 0.55),
        PatternStep(("w",), 0.62),
        PatternStep(("a",), 0.30),
        PatternStep(("s",), 0.62),
        PatternStep(("a",), 0.30),
        PatternStep(("w",), 0.62),
        PatternStep(("a",), 0.30),
        PatternStep(("s",), 0.62),
        PatternStep(("d",), 0.35, drift_anchor_check=True),
    ]
    return _scale_steps(base, size, reps, invert_lr)


def pattern_corner_x_snake(size: float = 1.0, reps: int = 2, invert_lr: bool = False) -> list[PatternStep]:
    base = [
        PatternStep(("w", "a"), 0.52, drift_anchor_check=True),
        PatternStep(("d",), 0.72),
        PatternStep(("s", "a"), 0.64),
        PatternStep(("d",), 0.72),
        PatternStep(("w", "a"), 0.64),
        PatternStep(("s",), 0.38),
        PatternStep(("a",), 0.25),
    ]
    return _scale_steps(base, size, reps, invert_lr)


def pattern_super_cat(size: float = 1.0, reps: int = 2, invert_lr: bool = False) -> list[PatternStep]:
    base = [
        PatternStep(("w",), 0.50),
        PatternStep(("d",), 0.42),
        PatternStep(("s",), 0.50),
        PatternStep(("d",), 0.26),
        PatternStep(("w",), 0.50),
        PatternStep(("a",), 0.68),
        PatternStep(("s",), 0.50),
        PatternStep(("a",), 0.26, drift_anchor_check=True),
        PatternStep(("d",), 0.26),
    ]
    return _scale_steps(base, size, reps, invert_lr)


def pattern_stationary_mark(size: float = 1.0, reps: int = 3, invert_lr: bool = False) -> list[PatternStep]:
    base = [
        PatternStep(("w",), 0.20),
        PatternStep(("d",), 0.20),
        PatternStep(("s",), 0.20),
        PatternStep(("a",), 0.20, drift_anchor_check=True),
        PatternStep((), 0.16),
    ]
    return _scale_steps(base, size, reps, invert_lr)


def pattern_diamonds(size: float = 1.0, reps: int = 2, invert_lr: bool = False) -> list[PatternStep]:
    base = [
        PatternStep(("w", "d"), 0.52),
        PatternStep(("s", "d"), 0.52),
        PatternStep(("s", "a"), 0.52),
        PatternStep(("w", "a"), 0.52, drift_anchor_check=True),
    ]
    return _scale_steps(base, size, reps, invert_lr)


def pattern_kettle(size: float = 1.0, reps: int = 2, invert_lr: bool = False) -> list[PatternStep]:
    base = [
        PatternStep(("w",), 0.56),
        PatternStep(("d",), 0.44),
        PatternStep(("s",), 0.28),
        PatternStep(("d",), 0.24),
        PatternStep(("s",), 0.28),
        PatternStep(("a",), 0.68),
        PatternStep(("w",), 0.22, drift_anchor_check=True),
        PatternStep(("s",), 0.22),
    ]
    return _scale_steps(base, size, reps, invert_lr)


def pattern_pine_tide_drift(size: float = 1.0, reps: int = 2, invert_lr: bool = False) -> list[PatternStep]:
    # Pine Tree corner drift-cancel sweep keeping player anchored near Supreme Saturator
    base = [
        PatternStep(("w", "a"), 0.40, drift_anchor_check=True),
        PatternStep(("d",), 0.56),
        PatternStep(("s",), 0.52),
        PatternStep(("a",), 0.30),
        PatternStep(("w",), 0.46),
        PatternStep(("a",), 0.28),
        PatternStep(("s",), 0.48),
        PatternStep(("d",), 0.32),
    ]
    return _scale_steps(base, size, reps, invert_lr)


def pattern_figure_eight(size: float = 1.0, reps: int = 2, invert_lr: bool = False) -> list[PatternStep]:
    base = [
        PatternStep(("w", "d"), 0.44),
        PatternStep(("w", "a"), 0.44),
        PatternStep(("s", "a"), 0.44),
        PatternStep(("s", "d"), 0.44, drift_anchor_check=True),
        PatternStep(("s", "d"), 0.44),
        PatternStep(("s", "a"), 0.44),
        PatternStep(("w", "a"), 0.44),
        PatternStep(("w", "d"), 0.44),
    ]
    return _scale_steps(base, size, reps, invert_lr)


PATTERN_REGISTRY: dict[str, dict[str, Any]] = {
    "e_lol": {"label": "e_lol (Classic Balanced)", "fn": pattern_e_lol, "best_for": "Mixed / Mountain Top / Rose", "desc": "Iconic balanced sweeping pattern with high field coverage."},
    "pine_tide_drift": {"label": "Pine Tide Drift", "fn": pattern_pine_tide_drift, "best_for": "Blue Hive (Pine Tree)", "desc": "Wall-anchored corner drift compensation keeping frogs under balloons."},
    "stationary_mark": {"label": "Stationary Mark", "fn": pattern_stationary_mark, "best_for": "Red Hive (Pepper / Scorch)", "desc": "Tight micro-step hold preserving Scorch rings and Vector marks."},
    "super_cat": {"label": "Super Cat", "fn": pattern_super_cat, "best_for": "White Hive (Spider / Vector)", "desc": "Crisp wide-band traversal aligned for Triangulate & Mark Surge."},
    "corner_x_snake": {"label": "Corner X Snake", "fn": pattern_corner_x_snake, "best_for": "Pine / Pumpkin / Coconut", "desc": "Diagonal corner-reset snake minimizing boundary drift."},
    "diamonds": {"label": "Diamonds", "fn": pattern_diamonds, "best_for": "All-purpose / Clover", "desc": "Diagonal 4-leg diamond cycling around the sprinkler center."},
    "kettle": {"label": "Kettle", "fn": pattern_kettle, "best_for": "Blue / Bamboo / Pine", "desc": "Compact asymmetric loop ideal for dense bubble fields."},
    "figure_eight": {"label": "Figure Eight", "fn": pattern_figure_eight, "best_for": "Mixed / Sunflower / Cactus", "desc": "Symmetrical dual-lobe crossing through sprinkler hub."},
}


def build_pattern_steps(name: str, params: dict[str, Any] | None = None) -> list[PatternStep]:
    params = params or {}
    entry = PATTERN_REGISTRY.get(name, PATTERN_REGISTRY["e_lol"])
    return entry["fn"](
        size=float(params.get("size", 1.0)),
        reps=int(params.get("reps", 2)),
        invert_lr=bool(params.get("invert_lr", False)),
    )
