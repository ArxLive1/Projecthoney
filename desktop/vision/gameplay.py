"""Self-contained Bee Swarm Simulator Phases 1–3 gameplay intelligence engine.

Credits: ARX
Zero `revmacro` runtime imports so PyInstaller builds stay minimal.
Operates purely on external frame arrays, config dictionaries, and pure state.
"""

from __future__ import annotations

import ast
import copy
from decimal import Decimal, InvalidOperation
import heapq
import math
import re
import time
from typing import Any, Callable, Mapping, Sequence

import cv2
import numpy as np

from desktop.vision.detector import compute_auto_screen_profile

__credits__ = "ARX"

# ---------------------------------------------------------------------------
# Constants, Hive Presets & Task Priority Sanitization
# ---------------------------------------------------------------------------

VALID_TASKS: tuple[str, ...] = (
    "planters",
    "beesmas",
    "quests",
    "dispensers",
    "bug_runs",
    "gather",
)

_REMOVED_TASK_TOKENS: frozenset[str] = frozenset({"vic_hop", "vichop"})

BUILTIN_PRESET_IDS: tuple[str, ...] = (
    "blue_pine_meta",
    "red_scorch_precise",
    "white_gummy_vector",
    "mixed_progression",
)

HIVE_PRESETS: dict[str, dict[str, Any]] = {
    "blue_pine_meta": {
        "id": "blue_pine_meta",
        "name": "Blue Hive — Pine Tree Meta",
        "hive_color": "blue",
        "field": "Pine Tree",
        "pattern": "ai_gather",
        "pattern_width": 5,
        "move_speed": 31.0,
        "bee_count": 50,
        "star_passive": "pop_star",
        "priority_labels": [
            "token_link",
            "pop_star_bubble",
            "golden_bubble",
            "pollen_bubble",
            "tide_wave",
            "blue_boost",
            "inflate_balloons",
            "summon_frog",
            "bloom",
            "beesmas_snowflake",
            "rare_drop",
            "ability_token",
        ],
    },
    "red_scorch_precise": {
        "id": "red_scorch_precise",
        "name": "Red Hive — Scorch-Saw & Precise Meta",
        "hive_color": "red",
        "field": "Pepper",
        "pattern": "ai_gather",
        "pattern_width": 4,
        "move_speed": 33.0,
        "bee_count": 50,
        "star_passive": "scorching_star",
        "priority_labels": [
            "precise_target",
            "target_practice",
            "token_link",
            "flame_fuel",
            "scorch_flame_ring",
            "inferno",
            "red_boost",
            "rare_drop",
            "ability_token",
            "bloom",
            "beesmas_snowflake",
        ],
    },
    "white_gummy_vector": {
        "id": "white_gummy_vector",
        "name": "White Hive — Gummyballer & Vector Meta",
        "hive_color": "white",
        "field": "Spider",
        "pattern": "ai_gather",
        "pattern_width": 5,
        "move_speed": 32.0,
        "bee_count": 50,
        "star_passive": "gummy_star",
        "priority_labels": [
            "triangulate",
            "mark_surge",
            "token_link",
            "pollen_mark",
            "honey_mark",
            "gummy_morph",
            "white_boost",
            "rare_drop",
            "ability_token",
            "bloom",
            "beesmas_snowflake",
        ],
    },
    "mixed_progression": {
        "id": "mixed_progression",
        "name": "Mixed Hive — All-Round Progression",
        "hive_color": "mixed",
        "field": "Mountain Top",
        "pattern": "ai_gather",
        "pattern_width": 5,
        "move_speed": 28.0,
        "bee_count": 35,
        "star_passive": "none",
        "priority_labels": [
            "token_link",
            "ability_token",
            "haste",
            "focus",
            "melody",
            "rare_drop",
            "beesmas_snowflake",
            "pollen_bubble",
            "golden_bubble",
            "bloom",
            "precise_target",
            "triangulate",
        ],
    },
}


def sanitize_task_priority(tasks: Sequence[str] | None) -> list[str]:
    """Remove disallowed legacy entries, deduplicate, and keep valid tasks."""
    if not tasks:
        return list(VALID_TASKS)
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in tasks:
        norm = str(raw or "").strip().lower().replace("-", "_").replace(" ", "_")
        if not norm or norm in _REMOVED_TASK_TOKENS:
            continue
        if norm in VALID_TASKS and norm not in seen:
            seen.add(norm)
            cleaned.append(norm)
    return cleaned if cleaned else list(VALID_TASKS)


# ---------------------------------------------------------------------------
# Phase 1: Utility Curves & Detection Scoring
# ---------------------------------------------------------------------------

DEFAULT_DISTANCE_CURVE: tuple[tuple[float, float], ...] = (
    (0.0, 1.35),
    (0.25, 1.05),
    (0.55, 0.65),
    (1.0, 0.30),
)

_BASE_LABEL_WEIGHTS: dict[str, float] = {
    "token_link": 135.0,
    "duped_ability": 132.0,
    "bloom": 128.0,
    "rare_drop": 120.0,
    "precise_target": 118.0,
    "target_practice": 114.0,
    "triangulate": 116.0,
    "mark_surge": 112.0,
    "pop_star_bubble": 108.0,
    "golden_bubble": 110.0,
    "tide_wave": 104.0,
    "flame_fuel": 105.0,
    "inferno": 102.0,
    "scorch_flame_ring": 106.0,
    "gummy_morph": 112.0,
    "beesmas_snowflake": 96.0,
    "ability_token": 90.0,
    "haste": 94.0,
    "focus": 92.0,
    "melody": 95.0,
    "baby_love": 93.0,
    "pollen_mark": 92.0,
    "honey_mark": 90.0,
    "blue_boost": 88.0,
    "red_boost": 88.0,
    "white_boost": 88.0,
    "inflate_balloons": 98.0,
    "summon_frog": 100.0,
    "pollen_bubble": 82.0,
    "hazard": -150.0,
    "vicious_spike": -150.0,
}

_HAZARD_LABELS: frozenset[str] = frozenset({"hazard", "vicious_spike"})


def evaluate_utility_curve(
    x: float,
    points: Sequence[tuple[float, float]] | None = None,
    kind: str = "piecewise",
) -> float:
    """Evaluate a linear, exponential, or piecewise-linear utility curve at x."""
    pts = sorted(
        [(float(px), float(py)) for px, py in (points or DEFAULT_DISTANCE_CURVE)],
        key=lambda item: item[0],
    )
    if not pts:
        return 1.0
    if len(pts) == 1:
        return pts[0][1]

    val = float(x)
    if not math.isfinite(val):
        return pts[-1][1]
    if val <= pts[0][0]:
        return pts[0][1]
    if val >= pts[-1][0]:
        return pts[-1][1]

    mode = str(kind or "piecewise").strip().lower()
    if mode == "linear":
        p0, p1 = pts[0], pts[-1]
        dx = p1[0] - p0[0]
        if dx <= 1e-9:
            return p1[1]
        t = (val - p0[0]) / dx
        return p0[1] + t * (p1[1] - p0[1])

    if mode == "exponential":
        p0, p1 = pts[0], pts[-1]
        dx = p1[0] - p0[0]
        if dx <= 1e-9:
            return p1[1]
        t = max(0.0, min(1.0, (val - p0[0]) / dx))
        if len(pts) >= 3 and abs(p1[1] - p0[1]) > 1e-6:
            mid = pts[len(pts) // 2]
            tm = max(0.05, min(0.95, (mid[0] - p0[0]) / dx))
            ym = max(0.02, min(0.98, (mid[1] - p0[1]) / (p1[1] - p0[1])))
            exponent = max(0.25, min(4.0, math.log(ym) / math.log(tm)))
        else:
            exponent = 1.8
        return p0[1] + (p1[1] - p0[1]) * (t**exponent)

    for idx in range(len(pts) - 1):
        a, b = pts[idx], pts[idx + 1]
        if a[0] <= val <= b[0]:
            dx = b[0] - a[0]
            if dx <= 1e-9:
                return b[1]
            t = (val - a[0]) / dx
            return a[1] + t * (b[1] - a[1])
    return pts[-1][1]


def _extract_det_fields(det: Any) -> dict[str, Any]:
    if isinstance(det, Mapping):
        label = str(det.get("label", ""))
        conf = float(det.get("confidence", 0.5))
        nx = float(det.get("nx", 0.5))
        ny = float(det.get("ny", 0.5))
        nw = float(det.get("nw", 0.0))
        nh = float(det.get("nh", 0.0))
        out = dict(det)
    else:
        label = str(getattr(det, "label", ""))
        conf = float(getattr(det, "confidence", 0.5))
        nx = float(getattr(det, "nx", 0.5))
        ny = float(getattr(det, "ny", 0.5))
        nw = float(getattr(det, "nw", 0.0))
        nh = float(getattr(det, "nh", 0.0))
        out = {
            "label": label,
            "confidence": conf,
            "nx": nx,
            "ny": ny,
            "nw": nw,
            "nh": nh,
        }
    out.update(
        {
            "label": label,
            "confidence": conf,
            "_cx": nx + nw * 0.5,
            "_cy": ny + nh * 0.5,
        }
    )
    return out


def score_detections(
    detections: Sequence[Any],
    priority_labels: Sequence[str] | None = None,
    *,
    player_xy: tuple[float, float] = (0.5, 0.5),
    tether_xy: tuple[float, float] = (0.5, 0.5),
    distance_curve: Sequence[tuple[float, float]] | None = None,
) -> list[dict[str, Any]]:
    """Rank detected objects with utility-curve weighting and hazard penalties."""
    if not detections:
        return []

    prio_list = [str(lbl).strip().lower() for lbl in (priority_labels or ())]
    prio_rank = {lbl: idx for idx, lbl in enumerate(prio_list)}
    extracted = [_extract_det_fields(d) for d in detections]

    non_hazard_centers = [
        (item["_cx"], item["_cy"])
        for item in extracted
        if item["label"].strip().lower() not in _HAZARD_LABELS
    ]
    hazard_centers = [
        (item["_cx"], item["_cy"])
        for item in extracted
        if item["label"].strip().lower() in _HAZARD_LABELS
    ]

    px, py = float(player_xy[0]), float(player_xy[1])
    tx, ty = float(tether_xy[0]), float(tether_xy[1])

    scored: list[dict[str, Any]] = []
    for item in extracted:
        lbl = item["label"].strip().lower()
        conf = max(0.0, min(1.0, float(item["confidence"])))
        cx = item.pop("_cx")
        cy = item.pop("_cy")
        dist = math.hypot(cx - px, cy - py)
        tether_dist = math.hypot(cx - tx, cy - ty)

        if lbl in _HAZARD_LABELS:
            penalty = -150.0 * (0.65 + 0.35 * conf) * evaluate_utility_curve(dist, distance_curve)
            item["score"] = round(min(-50.0, penalty), 2)
            item["avoid"] = True
            scored.append(item)
            continue

        base = _BASE_LABEL_WEIGHTS.get(lbl, 60.0)
        if lbl in prio_rank and prio_list:
            bonus_mult = 1.0 + 0.08 * float(len(prio_list) - prio_rank[lbl])
        else:
            bonus_mult = 1.0

        dist_mult = evaluate_utility_curve(dist, distance_curve)
        cluster_neighbors = sum(
            1 for nx, ny in non_hazard_centers if 1e-6 < math.hypot(nx - cx, ny - cy) <= 0.18
        )
        cluster_bonus = min(36.0, float(cluster_neighbors) * 12.0)
        tether_penalty = max(0.0, (tether_dist - 0.35) * 45.0)
        near_hazard_penalty = sum(
            28.0 for hx, hy in hazard_centers if math.hypot(hx - cx, hy - cy) <= 0.14
        )
        conf_mult = 0.5 + 0.5 * conf

        score = (base * bonus_mult * dist_mult + cluster_bonus) * conf_mult - tether_penalty - near_hazard_penalty
        item["score"] = round(score, 2)
        item["avoid"] = False
        scored.append(item)

    scored.sort(key=lambda d: float(d["score"]), reverse=True)
    return scored


# ---------------------------------------------------------------------------
# Phase 1: 8 Haste-Compensated Gather Patterns & Safe AST DSL Compiler
# ---------------------------------------------------------------------------

GATHER_PATTERN_DEFS: dict[str, list[dict[str, Any]]] = {
    "e_lol": [
        {"key": "d", "duration_ms": 550, "hold_mouse": True},
        {"key": "w", "duration_ms": 620, "hold_mouse": True},
        {"key": "a", "duration_ms": 300, "hold_mouse": True},
        {"key": "s", "duration_ms": 620, "hold_mouse": True},
        {"key": "a", "duration_ms": 300, "hold_mouse": True},
        {"key": "w", "duration_ms": 620, "hold_mouse": True},
        {"key": "a", "duration_ms": 300, "hold_mouse": True},
        {"key": "s", "duration_ms": 620, "hold_mouse": True},
        {"key": "d", "duration_ms": 350, "hold_mouse": True},
    ],
    "corner_x_snake": [
        {"key": "wa", "duration_ms": 520, "hold_mouse": True},
        {"key": "d", "duration_ms": 720, "hold_mouse": True},
        {"key": "sa", "duration_ms": 640, "hold_mouse": True},
        {"key": "d", "duration_ms": 720, "hold_mouse": True},
        {"key": "wa", "duration_ms": 640, "hold_mouse": True},
        {"key": "s", "duration_ms": 380, "hold_mouse": True},
        {"key": "a", "duration_ms": 250, "hold_mouse": True},
    ],
    "super_cat": [
        {"key": "w", "duration_ms": 500, "hold_mouse": True},
        {"key": "d", "duration_ms": 420, "hold_mouse": True},
        {"key": "s", "duration_ms": 500, "hold_mouse": True},
        {"key": "d", "duration_ms": 260, "hold_mouse": True},
        {"key": "w", "duration_ms": 500, "hold_mouse": True},
        {"key": "a", "duration_ms": 680, "hold_mouse": True},
        {"key": "s", "duration_ms": 500, "hold_mouse": True},
        {"key": "a", "duration_ms": 260, "hold_mouse": True},
        {"key": "d", "duration_ms": 260, "hold_mouse": True},
    ],
    "fork": [
        {"key": "w", "duration_ms": 540, "hold_mouse": True},
        {"key": "d", "duration_ms": 220, "hold_mouse": True},
        {"key": "s", "duration_ms": 540, "hold_mouse": True},
        {"key": "d", "duration_ms": 220, "hold_mouse": True},
        {"key": "w", "duration_ms": 540, "hold_mouse": True},
        {"key": "a", "duration_ms": 440, "hold_mouse": True},
        {"key": "s", "duration_ms": 540, "hold_mouse": True},
    ],
    "kettle": [
        {"key": "w", "duration_ms": 560, "hold_mouse": True},
        {"key": "d", "duration_ms": 440, "hold_mouse": True},
        {"key": "s", "duration_ms": 280, "hold_mouse": True},
        {"key": "d", "duration_ms": 240, "hold_mouse": True},
        {"key": "s", "duration_ms": 280, "hold_mouse": True},
        {"key": "a", "duration_ms": 680, "hold_mouse": True},
        {"key": "w", "duration_ms": 220, "hold_mouse": True},
        {"key": "s", "duration_ms": 220, "hold_mouse": True},
    ],
    "stationary": [
        {"key": "w", "duration_ms": 180, "hold_mouse": True},
        {"key": "d", "duration_ms": 180, "hold_mouse": True},
        {"key": "s", "duration_ms": 180, "hold_mouse": True},
        {"key": "a", "duration_ms": 180, "hold_mouse": True},
        {"key": "wait", "duration_ms": 200, "hold_mouse": True},
    ],
    "lines": [
        {"key": "w", "duration_ms": 680, "hold_mouse": True},
        {"key": "s", "duration_ms": 680, "hold_mouse": True},
        {"key": "d", "duration_ms": 240, "hold_mouse": True},
        {"key": "w", "duration_ms": 680, "hold_mouse": True},
        {"key": "s", "duration_ms": 680, "hold_mouse": True},
        {"key": "a", "duration_ms": 240, "hold_mouse": True},
    ],
    "slimline": [
        {"key": "w", "duration_ms": 640, "hold_mouse": True},
        {"key": "d", "duration_ms": 140, "hold_mouse": True},
        {"key": "s", "duration_ms": 640, "hold_mouse": True},
        {"key": "d", "duration_ms": 140, "hold_mouse": True},
        {"key": "w", "duration_ms": 640, "hold_mouse": True},
        {"key": "a", "duration_ms": 280, "hold_mouse": True},
        {"key": "s", "duration_ms": 640, "hold_mouse": True},
    ],
}

GATHER_PATTERNS: tuple[str, ...] = tuple(GATHER_PATTERN_DEFS.keys())


def compile_gather_pattern(
    name: str,
    base_movespeed: float = 28.0,
    effective_movespeed: float = 28.0,
    pattern_width: float = 5.0,
    haste_compensation: bool = True,
) -> dict[str, Any]:
    """Compile one of the 8 canonical patterns with optional Haste scaling."""
    norm_name = str(name or "e_lol").strip().lower()
    resolved = norm_name if norm_name in GATHER_PATTERN_DEFS else "e_lol"
    base_spd = max(10.0, float(base_movespeed))
    eff_spd = max(10.0, float(effective_movespeed))
    width = max(1.0, min(12.0, float(pattern_width)))
    speed_divisor = eff_spd if haste_compensation else base_spd
    scale = (28.0 / max(10.0, speed_divisor)) * (width / 5.0)

    steps: list[dict[str, Any]] = []
    total_ms = 0
    for raw in GATHER_PATTERN_DEFS[resolved]:
        dur = max(30, int(round(float(raw["duration_ms"]) * scale)))
        total_ms += dur
        steps.append(
            {
                "type": "step",
                "key": raw["key"],
                "duration_ms": dur,
                "hold_mouse": bool(raw.get("hold_mouse", True)),
            }
        )

    return {
        "name": resolved,
        "base_movespeed": round(base_spd, 2),
        "effective_movespeed": round(eff_spd, 2),
        "pattern_width": round(width, 2),
        "haste_compensation": bool(haste_compensation),
        "scale_factor": round(scale, 4),
        "total_duration_ms": total_ms,
        "steps": steps,
    }


_MAX_DSL_SOURCE_BYTES = 16 * 1024
_MAX_DSL_STEPS = 256
_MAX_DSL_LOOP_DEPTH = 3
_ALLOWED_DSL_KEYS: frozenset[str] = frozenset(
    {"", "wait", "none", "w", "a", "s", "d", "wa", "wd", "sa", "sd", "aw", "dw", "as", "ds", "space", "e"}
)
_ALLOWED_TURN_DIRS: frozenset[str] = frozenset({"left", "right", ",", "."})
_ALLOWED_AST_NODES: tuple[type[ast.AST], ...] = (
    ast.Module,
    ast.For,
    ast.Expr,
    ast.Call,
    ast.Name,
    ast.Constant,
    ast.UnaryOp,
    ast.USub,
    ast.UAdd,
    ast.BinOp,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.FloorDiv,
    ast.Load,
    ast.Store,
    ast.keyword,
)


def _eval_int_expr(node: ast.AST) -> int:
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return int(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        operand = _eval_int_expr(node.operand)
        return -operand if isinstance(node.op, ast.USub) else operand
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv)):
        left = _eval_int_expr(node.left)
        right = _eval_int_expr(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if right == 0:
            raise ValueError("Division by zero in DSL expression")
        return left // right
    raise ValueError("Only constant integer expressions are allowed in DSL range/numeric args")


def _eval_const_arg(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (str, int, float, bool)):
            return node.value
        raise ValueError(f"Unsupported constant type in DSL: {type(node.value).__name__}")
    return _eval_int_expr(node)


def compile_custom_dsl(source: str) -> dict[str, Any]:
    """Safely compile AST-whitelisted Python gather DSL into step dicts."""
    if not isinstance(source, str):
        return {"valid": False, "error": "DSL source must be a string", "steps": []}
    if not source.strip():
        return {"valid": False, "error": "DSL source is empty", "steps": []}
    if len(source.encode("utf-8")) > _MAX_DSL_SOURCE_BYTES:
        return {"valid": False, "error": "DSL source exceeds 16 KiB limit", "steps": []}

    try:
        tree = ast.parse(source, filename="<pattern_dsl>", mode="exec")
    except SyntaxError as exc:
        return {"valid": False, "error": f"Syntax error on line {exc.lineno}: {exc.msg}", "steps": []}

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return {"valid": False, "error": "Imports are blocked in custom pattern DSL", "steps": []}
        if isinstance(node, ast.Attribute):
            return {"valid": False, "error": "Attribute access is blocked in custom pattern DSL", "steps": []}
        if isinstance(node, ast.While):
            return {"valid": False, "error": "while loops are blocked in custom pattern DSL", "steps": []}
        if not isinstance(node, _ALLOWED_AST_NODES):
            return {
                "valid": False,
                "error": f"Disallowed syntax node '{type(node).__name__}' in custom pattern DSL",
                "steps": [],
            }
        if isinstance(node, ast.Name) and (node.id.startswith("__") or node.id.endswith("__")):
            return {"valid": False, "error": f"Dunder identifier '{node.id}' is blocked", "steps": []}

    steps: list[dict[str, Any]] = []

    def _emit_step(call: ast.Call) -> None:
        if len(call.args) + len(call.keywords) > 3:
            raise ValueError("step() accepts at most 3 arguments: (key, duration_ms, hold_mouse=True)")
        args = [_eval_const_arg(a) for a in call.args]
        kwargs: dict[str, Any] = {}
        for kw in call.keywords:
            if kw.arg is None or kw.arg not in ("key", "duration_ms", "hold_mouse"):
                raise ValueError(f"Unsupported keyword argument '{kw.arg}' in step()")
            kwargs[kw.arg] = _eval_const_arg(kw.value)

        key_val = kwargs.get("key", args[0] if len(args) >= 1 else None)
        dur_val = kwargs.get("duration_ms", args[1] if len(args) >= 2 else None)
        hold_val = kwargs.get("hold_mouse", args[2] if len(args) >= 3 else True)

        if not isinstance(key_val, str):
            raise ValueError("step() key must be a string literal")
        key_norm = key_val.strip().lower()
        if key_norm not in _ALLOWED_DSL_KEYS:
            raise ValueError(f"Unsupported key '{key_val}' in step()")
        if isinstance(dur_val, bool) or not isinstance(dur_val, (int, float)):
            raise ValueError("step() duration_ms must be a number")
        dur_ms = int(round(float(dur_val)))
        if dur_ms < 10 or dur_ms > 10000:
            raise ValueError("step() duration_ms must be between 10 and 10000")
        if not isinstance(hold_val, bool):
            raise ValueError("step() hold_mouse must be a boolean")

        if len(steps) >= _MAX_DSL_STEPS:
            raise ValueError(f"DSL exceeded maximum of {_MAX_DSL_STEPS} total steps")
        steps.append(
            {
                "type": "step",
                "key": key_norm,
                "duration_ms": dur_ms,
                "hold_mouse": hold_val,
            }
        )

    def _emit_turn(call: ast.Call) -> None:
        if len(call.args) + len(call.keywords) > 2:
            raise ValueError("turn() accepts at most 2 arguments: (direction, count=1)")
        args = [_eval_const_arg(a) for a in call.args]
        kwargs: dict[str, Any] = {}
        for kw in call.keywords:
            if kw.arg is None or kw.arg not in ("direction", "count"):
                raise ValueError(f"Unsupported keyword argument '{kw.arg}' in turn()")
            kwargs[kw.arg] = _eval_const_arg(kw.value)

        dir_val = kwargs.get("direction", args[0] if len(args) >= 1 else None)
        cnt_val = kwargs.get("count", args[1] if len(args) >= 2 else 1)

        if not isinstance(dir_val, str):
            raise ValueError("turn() direction must be a string literal")
        dir_norm = dir_val.strip().lower()
        if dir_norm not in _ALLOWED_TURN_DIRS:
            raise ValueError(f"Unsupported turn direction '{dir_val}'")
        if dir_norm == ",":
            dir_norm = "left"
        elif dir_norm == ".":
            dir_norm = "right"
        if isinstance(cnt_val, bool) or not isinstance(cnt_val, int):
            raise ValueError("turn() count must be an integer")
        if cnt_val < 1 or cnt_val > 16:
            raise ValueError("turn() count must be between 1 and 16")

        if len(steps) >= _MAX_DSL_STEPS:
            raise ValueError(f"DSL exceeded maximum of {_MAX_DSL_STEPS} total steps")
        steps.append({"type": "turn", "direction": dir_norm, "count": cnt_val})

    def _exec_body(stmts: Sequence[ast.stmt], depth: int) -> None:
        for stmt in stmts:
            if isinstance(stmt, ast.For):
                if depth >= _MAX_DSL_LOOP_DEPTH:
                    raise ValueError(f"DSL loop nesting exceeds max depth {_MAX_DSL_LOOP_DEPTH}")
                if stmt.orelse:
                    raise ValueError("for-else clauses are not allowed in custom pattern DSL")
                if not isinstance(stmt.target, ast.Name) or stmt.target.id.startswith("_"):
                    raise ValueError("for loop target must be a simple variable name")
                if (
                    not isinstance(stmt.iter, ast.Call)
                    or not isinstance(stmt.iter.func, ast.Name)
                    or stmt.iter.func.id != "range"
                    or stmt.iter.keywords
                    or not (1 <= len(stmt.iter.args) <= 3)
                ):
                    raise ValueError("Only simple for-range(...) loops are allowed in custom pattern DSL")
                range_args = [_eval_int_expr(a) for a in stmt.iter.args]
                rng = range(*range_args)
                if len(rng) > _MAX_DSL_STEPS:
                    raise ValueError(f"Loop iteration count exceeds maximum of {_MAX_DSL_STEPS}")
                for _ in rng:
                    _exec_body(stmt.body, depth + 1)
            elif isinstance(stmt, ast.Expr):
                call = stmt.value
                if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
                    raise ValueError("Only direct step() and turn() calls are allowed")
                fn = call.func.id
                if fn == "step":
                    _emit_step(call)
                elif fn == "turn":
                    _emit_turn(call)
                else:
                    raise ValueError(f"Blocked or unknown call '{fn}()' in custom pattern DSL")
            else:
                raise ValueError(f"Disallowed statement '{type(stmt).__name__}' in custom pattern DSL")

    try:
        _exec_body(tree.body, 0)
    except ValueError as exc:
        return {"valid": False, "error": str(exc), "steps": []}

    return {"valid": True, "error": "", "steps": steps}


# ---------------------------------------------------------------------------
# Phase 1: No-Reset A* Pathfinder (17 Fields, Hive, 3 Cannons, 9 Beesmas)
# ---------------------------------------------------------------------------

_MAP_NODES: dict[str, tuple[float, float, int]] = {
    "Hive": (0.0, 82.0, 0),
    "Cannon:Red": (-4.0, 48.0, 0),
    "Cannon:Blue": (24.0, 10.0, 5),
    "Cannon:Yellow": (86.0, -42.0, 10),
    "Portal:MountainTop": (26.0, -124.0, 25),
    "Gate:35Bee": (118.0, -108.0, 35),
    # 17 canonical BSS fields
    "Sunflower": (-82.0, 42.0, 0),
    "Dandelion": (68.0, 42.0, 0),
    "Mushroom": (-30.0, 38.0, 0),
    "Blue Flower": (32.0, 34.0, 0),
    "Clover": (78.0, -6.0, 0),
    "Spider": (-34.0, -22.0, 5),
    "Strawberry": (-96.0, -24.0, 5),
    "Bamboo": (56.0, -46.0, 5),
    "Pineapple": (118.0, -56.0, 10),
    "Stump": (136.0, -6.0, 10),
    "Cactus": (-82.0, -74.0, 15),
    "Pumpkin": (-12.0, -78.0, 15),
    "Pine Tree": (-134.0, -84.0, 15),
    "Rose": (-66.0, -124.0, 15),
    "Mountain Top": (12.0, -138.0, 25),
    "Pepper": (136.0, -136.0, 35),
    "Coconut": (174.0, -88.0, 35),
    # 9 Beesmas holiday stations
    "Beesmas:Stockings": (54.0, 18.0, 0),
    "Beesmas:HoneyWreath": (52.0, 54.0, 0),
    "Beesmas:Feast": (-48.0, -88.0, 15),
    "Beesmas:GingerbreadHouse": (-52.0, 64.0, 0),
    "Beesmas:SnowMachine": (72.0, -32.0, 5),
    "Beesmas:HoneydayCandles": (-114.0, -44.0, 5),
    "Beesmas:Samovar": (-72.0, 16.0, 10),
    "Beesmas:LidArt": (28.0, -146.0, 25),
    "Beesmas:GummyBeacon": (8.0, -44.0, 20),
}

CANONICAL_FIELDS: tuple[str, ...] = (
    "Sunflower",
    "Dandelion",
    "Mushroom",
    "Blue Flower",
    "Clover",
    "Spider",
    "Strawberry",
    "Bamboo",
    "Pineapple",
    "Stump",
    "Cactus",
    "Pumpkin",
    "Pine Tree",
    "Rose",
    "Mountain Top",
    "Pepper",
    "Coconut",
)

_NODE_ALIASES: dict[str, str] = {}
for _nid in _MAP_NODES:
    _NODE_ALIASES[_nid.lower()] = _nid
    _NODE_ALIASES[_nid.lower().replace(" ", "_")] = _nid
    if _nid in CANONICAL_FIELDS:
        _NODE_ALIASES[f"field:{_nid}".lower()] = _nid
        _NODE_ALIASES[f"field:{_nid}".lower().replace(" ", "_")] = _nid

_NODE_ALIASES.update(
    {
        "stockings": "Beesmas:Stockings",
        "wreath": "Beesmas:HoneyWreath",
        "honey_wreath": "Beesmas:HoneyWreath",
        "feast": "Beesmas:Feast",
        "gingerbread_house": "Beesmas:GingerbreadHouse",
        "snow_machine": "Beesmas:SnowMachine",
        "candles": "Beesmas:HoneydayCandles",
        "samovar": "Beesmas:Samovar",
        "lid_art": "Beesmas:LidArt",
        "gummy_beacon": "Beesmas:GummyBeacon",
        "red_cannon": "Cannon:Red",
        "blue_cannon": "Cannon:Blue",
        "yellow_cannon": "Cannon:Yellow",
    }
)


def _build_adj_graph() -> dict[str, list[tuple[str, float, str, int, str]]]:
    adj: dict[str, list[tuple[str, float, str, int, str]]] = {k: [] for k in _MAP_NODES}

    def add_bi(a: str, b: str, cost: float, method: str = "walk", min_bees: int = 0) -> None:
        gate = max(min_bees, _MAP_NODES[a][2], _MAP_NODES[b][2])
        adj[a].append((b, cost, method, gate, f"{method}: {a} -> {b}"))
        adj[b].append((a, cost, method, gate, f"{method}: {b} -> {a}"))

    def add_uni(a: str, b: str, cost: float, method: str, min_bees: int = 0, note: str = "") -> None:
        gate = max(min_bees, _MAP_NODES[b][2])
        adj[a].append((b, cost, method, gate, note or f"{method}: {a} -> {b}"))

    # Hive & 0-bee zone
    add_bi("Hive", "Cannon:Red", 2.2)
    add_bi("Hive", "Sunflower", 4.5)
    add_bi("Hive", "Dandelion", 4.2)
    add_bi("Hive", "Mushroom", 3.0)
    add_bi("Hive", "Blue Flower", 3.2)
    add_bi("Cannon:Red", "Mushroom", 1.8)
    add_bi("Cannon:Red", "Blue Flower", 1.9)
    add_bi("Cannon:Red", "Sunflower", 3.4)
    add_bi("Cannon:Red", "Dandelion", 3.5)
    add_bi("Dandelion", "Clover", 2.6)
    add_bi("Blue Flower", "Clover", 2.6)
    add_bi("Blue Flower", "Cannon:Blue", 1.8)

    # 5-bee & 10-bee mid-zones
    add_bi("Mushroom", "Spider", 3.2, min_bees=5)
    add_bi("Sunflower", "Strawberry", 3.6, min_bees=5)
    add_bi("Cannon:Blue", "Bamboo", 2.8, min_bees=5)
    add_bi("Cannon:Blue", "Spider", 2.9, min_bees=5)
    add_bi("Spider", "Strawberry", 3.0, min_bees=5)
    add_bi("Bamboo", "Cannon:Yellow", 2.2, min_bees=10)
    add_bi("Bamboo", "Pineapple", 2.8, min_bees=10)
    add_bi("Pineapple", "Stump", 2.6, min_bees=10)
    add_bi("Clover", "Stump", 2.9, min_bees=10)

    # 15-bee zone
    add_bi("Spider", "Pumpkin", 2.8, min_bees=15)
    add_bi("Strawberry", "Cactus", 2.8, min_bees=15)
    add_bi("Cactus", "Pumpkin", 3.1, min_bees=15)
    add_bi("Cactus", "Pine Tree", 2.6, min_bees=15)
    add_bi("Cactus", "Rose", 2.9, min_bees=15)
    add_bi("Pumpkin", "Rose", 3.2, min_bees=15)
    add_bi("Pine Tree", "Rose", 3.4, min_bees=15)

    # 25-bee Mountain Top & 35-bee zone
    add_bi("Pumpkin", "Mountain Top", 3.4, min_bees=25)
    add_bi("Rose", "Mountain Top", 3.8, min_bees=25)
    add_bi("Mountain Top", "Portal:MountainTop", 1.2, min_bees=25)
    add_bi("Pineapple", "Gate:35Bee", 2.9, min_bees=35)
    add_bi("Stump", "Gate:35Bee", 3.8, min_bees=35)
    add_bi("Gate:35Bee", "Pepper", 2.1, min_bees=35)
    add_bi("Gate:35Bee", "Coconut", 2.6, min_bees=35)
    add_bi("Pepper", "Coconut", 2.8, min_bees=35)

    # Cannon-glide & ledge shortcuts (no-reset fast travel)
    add_uni("Cannon:Red", "Mountain Top", 4.1, "cannon_glide", 25, "Launch Red Cannon + glide to Mountain Top")
    add_uni("Cannon:Red", "Pine Tree", 5.2, "cannon_glide", 15, "Launch Red Cannon + glide west to Pine Tree")
    add_uni("Cannon:Red", "Pumpkin", 4.3, "cannon_glide", 15, "Launch Red Cannon + glide to Pumpkin")
    add_uni("Cannon:Red", "Rose", 4.8, "cannon_glide", 15, "Launch Red Cannon + glide NW to Rose")
    add_uni("Cannon:Red", "Pepper", 5.6, "cannon_glide", 35, "Launch Red Cannon + glide to Pepper")
    add_uni("Cannon:Red", "Coconut", 5.8, "cannon_glide", 35, "Launch Red Cannon + glide east to Coconut")
    add_uni("Cannon:Red", "Pineapple", 4.4, "cannon_glide", 10, "Launch Red Cannon + glide east to Pineapple")
    add_uni("Cannon:Blue", "Pine Tree", 4.8, "cannon_glide", 15, "Launch Blue Cannon + glide across to Pine Tree")
    add_uni("Cannon:Yellow", "Pepper", 3.6, "cannon_glide", 35, "Launch Yellow Cannon + glide straight into Pepper")
    add_uni("Cannon:Yellow", "Coconut", 3.9, "cannon_glide", 35, "Launch Yellow Cannon + glide into Coconut")
    add_uni("Portal:MountainTop", "Pepper", 3.2, "portal", 35, "Use Mountain Top shortcut east to Pepper")
    add_uni("Pepper", "Mountain Top", 4.0, "jump_ledge", 35, "Climb ramp west to Mountain Top")
    add_uni("Mountain Top", "Pine Tree", 3.7, "jump_ledge", 25, "Glide west off Mountain Top to Pine Tree")
    add_uni("Mountain Top", "Cactus", 3.3, "jump_ledge", 25, "Glide SW off Mountain Top to Cactus")
    add_uni("Mountain Top", "Rose", 3.0, "jump_ledge", 25, "Glide west off Mountain Top to Rose")
    add_uni("Mountain Top", "Spider", 3.4, "jump_ledge", 25, "Drop south off Mountain Top to Spider")
    add_uni("Mountain Top", "Pineapple", 3.8, "jump_ledge", 25, "Glide SE off Mountain Top to Pineapple")
    add_uni("Pine Tree", "Strawberry", 2.9, "jump_ledge", 15, "Drop south from Pine ledge to Strawberry")
    add_uni("Rose", "Strawberry", 3.2, "jump_ledge", 15, "Drop south past Red HQ to Strawberry")

    # 9 Beesmas holiday stations
    add_bi("Beesmas:Stockings", "Clover", 1.5)
    add_bi("Beesmas:HoneyWreath", "Hive", 2.8)
    add_bi("Beesmas:Feast", "Pumpkin", 1.8, min_bees=15)
    add_bi("Beesmas:GingerbreadHouse", "Hive", 2.5)
    add_bi("Beesmas:GingerbreadHouse", "Sunflower", 2.4)
    add_bi("Beesmas:SnowMachine", "Cannon:Blue", 1.8, min_bees=5)
    add_bi("Beesmas:HoneydayCandles", "Strawberry", 1.7, min_bees=5)
    add_bi("Beesmas:Samovar", "Sunflower", 2.1, min_bees=10)
    add_bi("Beesmas:Samovar", "Strawberry", 2.6, min_bees=10)
    add_bi("Beesmas:LidArt", "Mountain Top", 1.6, min_bees=25)
    add_bi("Beesmas:LidArt", "Portal:MountainTop", 1.4, min_bees=25)
    add_bi("Beesmas:GummyBeacon", "Spider", 2.4, min_bees=20)
    add_bi("Beesmas:GummyBeacon", "Cannon:Blue", 2.5, min_bees=20)

    return adj


_ADJ_GRAPH = _build_adj_graph()


def _resolve_node_id(name: str) -> str | None:
    raw = str(name or "").strip().lower()
    if raw in _NODE_ALIASES:
        return _NODE_ALIASES[raw]
    norm = raw.replace(" ", "_")
    return _NODE_ALIASES.get(norm)


def plan_field_route(
    start: str,
    target_field: str,
    bee_count: int = 45,
) -> dict[str, Any]:
    """Compute a no-reset A* route; pause cleanly when blocked by a bee gate."""
    bees = max(0, int(bee_count))
    start_id = _resolve_node_id(start)
    goal_id = _resolve_node_id(target_field)

    if start_id is None:
        return {
            "reachable": False,
            "target_field": str(target_field),
            "bee_count": bees,
            "reason": f"Travel paused (no-reset guard): unknown start node '{start}'.",
            "steps": [],
            "total_cost": 0.0,
        }
    if goal_id is None:
        return {
            "reachable": False,
            "target_field": str(target_field),
            "bee_count": bees,
            "reason": f"Travel paused (no-reset guard): unknown destination '{target_field}'.",
            "steps": [],
            "total_cost": 0.0,
        }

    goal_gate = _MAP_NODES[goal_id][2]
    if bees < goal_gate:
        return {
            "reachable": False,
            "target_field": goal_id,
            "bee_count": bees,
            "reason": (
                f"Travel paused (no-reset guard): '{goal_id}' requires {goal_gate} bees, "
                f"but current hive has {bees} bees."
            ),
            "steps": [],
            "total_cost": 0.0,
        }

    if start_id == goal_id:
        return {
            "reachable": True,
            "target_field": goal_id,
            "bee_count": bees,
            "reason": f"Already at '{goal_id}'.",
            "steps": [],
            "total_cost": 0.0,
        }

    gx, gz, _ = _MAP_NODES[goal_id]

    def _heuristic(nid: str) -> float:
        x, z, _ = _MAP_NODES[nid]
        return math.hypot(gx - x, gz - z) / 80.0

    heap: list[tuple[float, float, str]] = [(_heuristic(start_id), 0.0, start_id)]
    best_g: dict[str, float] = {start_id: 0.0}
    came_from: dict[str, tuple[str, dict[str, Any]]] = {}

    while heap:
        _, g_cost, cur = heapq.heappop(heap)
        if g_cost > best_g.get(cur, float("inf")) + 1e-9:
            continue
        if cur == goal_id:
            steps: list[dict[str, Any]] = []
            node = goal_id
            while node in came_from:
                prev, edge_info = came_from[node]
                steps.append(edge_info)
                node = prev
            steps.reverse()
            return {
                "reachable": True,
                "target_field": goal_id,
                "bee_count": bees,
                "reason": f"No-reset A* route ready ({len(steps)} leg(s), cost {g_cost:.2f}s).",
                "steps": steps,
                "total_cost": round(g_cost, 2),
            }

        for nxt, cost, method, edge_gate, instruction in _ADJ_GRAPH.get(cur, ()):
            if bees < edge_gate or bees < _MAP_NODES[nxt][2]:
                continue
            ng = g_cost + cost
            if ng + 1e-9 < best_g.get(nxt, float("inf")):
                best_g[nxt] = ng
                came_from[nxt] = (
                    cur,
                    {
                        "from": cur,
                        "to": nxt,
                        "method": method,
                        "cost": round(cost, 2),
                        "min_bees": edge_gate,
                        "instruction": instruction,
                    },
                )
                heapq.heappush(heap, (ng + _heuristic(nxt), ng, nxt))

    return {
        "reachable": False,
        "target_field": goal_id,
        "bee_count": bees,
        "reason": (
            f"Travel paused (no-reset guard): no unlocked path from '{start_id}' to '{goal_id}' "
            f"with {bees} bees."
        ),
        "steps": [],
        "total_cost": 0.0,
    }


# ---------------------------------------------------------------------------
# Phase 1: Buff Bar Detection (Top Strip x:0.02..0.75, y:0.09..0.16)
# ---------------------------------------------------------------------------


def _has_badge_blob(mask: np.ndarray, min_area: int = 28) -> bool:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in contours:
        area = float(cv2.contourArea(cnt))
        if area < min_area:
            continue
        _, _, bw, bh = cv2.boundingRect(cnt)
        if bw >= 5 and bh >= 4:
            aspect = float(bw) / float(max(1, bh))
            if 0.35 <= aspect <= 3.0:
                return True
    return False


def _count_badge_blobs(mask: np.ndarray, min_area: int = 28, max_count: int = 10) -> int:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    count = 0
    for cnt in contours:
        area = float(cv2.contourArea(cnt))
        if area < min_area:
            continue
        _, _, bw, bh = cv2.boundingRect(cnt)
        if bw >= 5 and bh >= 4:
            aspect = float(bw) / float(max(1, bh))
            if 0.35 <= aspect <= 3.0:
                count += 1
    return min(max_count, count)


def detect_buff_bar(
    frame: np.ndarray | None,
    base_movespeed: float = 28.0,
) -> dict[str, Any]:
    """Analyze the top buff strip (x:0.02..0.75, y:0.09..0.16) in HSV space."""
    base_spd = max(10.0, float(base_movespeed))
    default = {
        "haste_stacks": 0,
        "bear_morph": False,
        "oil": False,
        "super_smoothie": False,
        "star_passive": "none",
        "effective_movespeed": round(base_spd, 2),
    }
    if frame is None or not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] != 3:
        return default

    h, w = frame.shape[:2]
    if h < 40 or w < 80:
        return default

    x1 = max(0, int(round(w * 0.02)))
    x2 = min(w, int(round(w * 0.75)))
    y1 = max(0, int(round(h * 0.09)))
    y2 = min(h, int(round(h * 0.16)))
    if x2 <= x1 + 4 or y2 <= y1 + 4:
        return default

    strip = frame[y1:y2, x1:x2]
    hsv = cv2.cvtColor(strip, cv2.COLOR_BGR2HSV)
    prof = compute_auto_screen_profile(w, h)
    area_rel = max(1.0, float(prof["area_scale"]) / 0.2025)
    min_haste_area = max(12, int(round(24 * area_rel)))
    min_badge_area = max(14, int(round(28 * area_rel)))

    # Haste: crisp silver-white badges (low saturation, high brightness)
    haste_mask = cv2.inRange(hsv, np.array((0, 0, 205), np.uint8), np.array((180, 35, 255), np.uint8))
    haste_stacks = _count_badge_blobs(haste_mask, min_area=min_haste_area, max_count=10)

    # Bear Morph: warm tan-brown badge
    bear_mask = cv2.inRange(hsv, np.array((8, 120, 110), np.uint8), np.array((20, 255, 235), np.uint8))
    bear_morph = _has_badge_blob(bear_mask, min_area=min_badge_area)

    # Oil: bright amber-gold badge
    oil_mask = cv2.inRange(hsv, np.array((21, 150, 150), np.uint8), np.array((34, 255, 255), np.uint8))
    oil = _has_badge_blob(oil_mask, min_area=min_badge_area)

    # Super Smoothie: vivid magenta/pink badge
    smoothie_mask = cv2.inRange(hsv, np.array((148, 130, 150), np.uint8), np.array((172, 255, 255), np.uint8))
    super_smoothie = _has_badge_blob(smoothie_mask, min_area=min_badge_area)

    # Star passive badge
    pop_mask = cv2.inRange(hsv, np.array((98, 150, 150), np.uint8), np.array((122, 255, 255), np.uint8))
    scorch_a = cv2.inRange(hsv, np.array((0, 150, 150), np.uint8), np.array((7, 255, 255), np.uint8))
    scorch_b = cv2.inRange(hsv, np.array((173, 150, 150), np.uint8), np.array((180, 255, 255), np.uint8))
    scorch_mask = cv2.bitwise_or(scorch_a, scorch_b)
    gummy_mask = cv2.inRange(hsv, np.array((126, 130, 150), np.uint8), np.array((146, 255, 255), np.uint8))

    if _has_badge_blob(pop_mask, min_area=min_badge_area):
        star_passive = "pop_star"
    elif _has_badge_blob(scorch_mask, min_area=min_badge_area):
        star_passive = "scorching_star"
    elif _has_badge_blob(gummy_mask, min_area=min_badge_area):
        star_passive = "gummy_star"
    else:
        star_passive = "none"

    eff = base_spd + (4.0 if bear_morph else 0.0)
    eff *= 1.0 + 0.10 * float(haste_stacks)
    if oil:
        eff *= 1.20
    if super_smoothie:
        eff *= 1.25

    return {
        "haste_stacks": haste_stacks,
        "bear_morph": bear_morph,
        "oil": oil,
        "super_smoothie": super_smoothie,
        "star_passive": star_passive,
        "effective_movespeed": round(eff, 2),
    }


# ---------------------------------------------------------------------------
# Phase 2: Smart Planters (16 Canonical incl. Paper & Ticket), Quests, Beesmas
# ---------------------------------------------------------------------------

CANONICAL_PLANTERS: tuple[str, ...] = (
    "Paper",
    "Ticket",
    "Plastic",
    "Candy",
    "Red Clay",
    "Blue Clay",
    "Tacky",
    "Pesticide",
    "Heat-Treated",
    "Hydroponic",
    "Petal",
    "Planter of Plenty",
    "Festive",
    "Sticker",
    "Gummy",
    "Classic",
)

PLANTER_GROWTH_HOURS: dict[str, float] = {
    "Paper": 1.0,
    "Ticket": 2.0,
    "Plastic": 2.0,
    "Candy": 4.0,
    "Red Clay": 6.0,
    "Blue Clay": 6.0,
    "Tacky": 8.0,
    "Pesticide": 10.0,
    "Heat-Treated": 12.0,
    "Hydroponic": 12.0,
    "Petal": 14.0,
    "Planter of Plenty": 16.0,
    "Festive": 4.0,
    "Sticker": 3.0,
    "Gummy": 8.0,
    "Classic": 4.0,
}

_PLANTER_LOOKUP: dict[str, str] = {
    name.lower(): name for name in CANONICAL_PLANTERS
}
_PLANTER_LOOKUP.update({name.lower().replace(" ", "_").replace("-", "_"): name for name in CANONICAL_PLANTERS})

NECTAR_TYPES: tuple[str, ...] = (
    "comforting",
    "motivating",
    "satisfying",
    "refreshing",
    "invigorating",
)

PLANTER_LOOT_MODES: tuple[str, ...] = (
    "full_grown",
    "timed_interval",
    "nectar_threshold",
)


class PlanterTracker:
    """Tracks 3 isolated planter slots across all 16 canonical BSS planters."""

    def __init__(
        self,
        *,
        max_slots: int = 3,
        loot_mode: str = "full_grown",
        allow_paper: bool = True,
        allow_ticket: bool = True,
        nectar_priority: Sequence[str] | None = None,
    ) -> None:
        self.max_slots = max(1, min(3, int(max_slots)))
        self.loot_mode = loot_mode if loot_mode in PLANTER_LOOT_MODES else "full_grown"
        self.allow_paper = bool(allow_paper)
        self.allow_ticket = bool(allow_ticket)
        self.nectar_priority = [
            n for n in (nectar_priority or NECTAR_TYPES) if n in NECTAR_TYPES
        ] or list(NECTAR_TYPES)
        self.slots: list[dict[str, Any]] = [
            {
                "slot": idx,
                "planter": "",
                "field": "",
                "status": "empty",
                "placed_at": 0.0,
                "growth_hours": 0.0,
                "timed_interval_sec": 3600.0,
                "nectar_threshold_pct": 80.0,
                "nectar_pct": 0.0,
                "diagnostic": "",
            }
            for idx in range(3)
        ]

    def _resolve_planter(self, name: str) -> str | None:
        key = str(name or "").strip().lower()
        return _PLANTER_LOOKUP.get(key) or _PLANTER_LOOKUP.get(key.replace(" ", "_").replace("-", "_"))

    def set_slot_diagnostic(self, slot: int, message: str) -> dict[str, Any]:
        if not (0 <= slot < len(self.slots)):
            return {"ok": False, "error": f"Invalid planter slot {slot}"}
        entry = self.slots[slot]
        entry["status"] = "diagnostic"
        entry["diagnostic"] = str(message)
        return {"ok": True, "slot": slot, "diagnostic": entry["diagnostic"]}

    def place_planter(
        self,
        slot: int,
        planter_name: str,
        field: str,
        *,
        available: bool = True,
        inventory_open_ok: bool = True,
        placed_at: float | None = None,
        timed_interval_sec: float = 3600.0,
        nectar_threshold_pct: float = 80.0,
    ) -> dict[str, Any]:
        if not (0 <= slot < self.max_slots):
            return {"ok": False, "diagnostic": f"Planter slot {slot + 1} is outside active max_slots ({self.max_slots})."}

        canonical = self._resolve_planter(planter_name)
        entry = self.slots[slot]
        if canonical is None:
            msg = f"Planter '{planter_name}' is not a recognized canonical planter (slot {slot + 1} paused)."
            entry["status"] = "diagnostic"
            entry["diagnostic"] = msg
            return {"ok": False, "slot": slot, "diagnostic": msg}

        if canonical == "Paper" and not self.allow_paper:
            msg = f"Paper Planter is disabled in settings (slot {slot + 1} paused)."
            entry["status"] = "diagnostic"
            entry["diagnostic"] = msg
            return {"ok": False, "slot": slot, "diagnostic": msg}

        if canonical == "Ticket" and not self.allow_ticket:
            msg = f"Ticket Planter is disabled in settings (slot {slot + 1} paused)."
            entry["status"] = "diagnostic"
            entry["diagnostic"] = msg
            return {"ok": False, "slot": slot, "diagnostic": msg}

        if not inventory_open_ok:
            msg = (
                f"Inventory could not open for slot {slot + 1}; close obstructing menus "
                f"and verify Grid View layout. Sibling slots remain active."
            )
            entry["status"] = "diagnostic"
            entry["diagnostic"] = msg
            return {"ok": False, "slot": slot, "diagnostic": msg}

        if not available:
            msg = (
                f"Planter '{canonical}' is missing from inventory for slot {slot + 1}; "
                f"slot paused without affecting other slots."
            )
            entry["status"] = "diagnostic"
            entry["diagnostic"] = msg
            return {"ok": False, "slot": slot, "diagnostic": msg}

        now = time.time() if placed_at is None else float(placed_at)
        entry.update(
            {
                "planter": canonical,
                "field": str(field or "Pine Tree"),
                "status": "growing",
                "placed_at": now,
                "growth_hours": PLANTER_GROWTH_HOURS[canonical],
                "timed_interval_sec": max(60.0, float(timed_interval_sec)),
                "nectar_threshold_pct": max(1.0, min(100.0, float(nectar_threshold_pct))),
                "nectar_pct": 0.0,
                "diagnostic": "",
            }
        )
        return {"ok": True, "slot": slot, "planter": canonical, "field": entry["field"], "diagnostic": ""}

    def _slot_progress_and_ready(self, entry: Mapping[str, Any], now: float) -> tuple[float, bool]:
        if entry["status"] != "growing" or not entry["planter"]:
            return 0.0, False
        elapsed = max(0.0, now - float(entry["placed_at"]))
        total_sec = max(1.0, float(entry["growth_hours"]) * 3600.0)
        progress_pct = min(100.0, (elapsed / total_sec) * 100.0)

        if self.loot_mode == "timed_interval":
            ready = elapsed >= float(entry["timed_interval_sec"])
        elif self.loot_mode == "nectar_threshold":
            nectar = max(float(entry.get("nectar_pct", 0.0)), progress_pct)
            ready = nectar >= float(entry["nectar_threshold_pct"])
        else:
            ready = progress_pct >= 100.0
        return round(progress_pct, 2), ready

    def harvest_planter(
        self,
        slot: int,
        *,
        now: float | None = None,
        force: bool = False,
    ) -> dict[str, Any]:
        if not (0 <= slot < len(self.slots)):
            return {"ok": False, "error": f"Invalid planter slot {slot}"}
        entry = self.slots[slot]
        if not entry["planter"] or entry["status"] == "empty":
            return {"ok": False, "slot": slot, "error": f"Slot {slot + 1} is empty"}
        if entry["status"] == "diagnostic" and not force:
            return {"ok": False, "slot": slot, "error": entry["diagnostic"]}

        ts = time.time() if now is None else float(now)
        progress_pct, ready = self._slot_progress_and_ready(entry, ts)
        if not ready and not force:
            return {
                "ok": False,
                "slot": slot,
                "planter": entry["planter"],
                "progress_pct": progress_pct,
                "error": f"Planter '{entry['planter']}' is not ready ({progress_pct:.1f}% under mode '{self.loot_mode}').",
            }

        harvested = entry["planter"]
        field = entry["field"]
        entry.update(
            {
                "planter": "",
                "field": "",
                "status": "empty",
                "placed_at": 0.0,
                "growth_hours": 0.0,
                "nectar_pct": 0.0,
                "diagnostic": "",
            }
        )
        return {"ok": True, "slot": slot, "harvested": harvested, "field": field, "progress_pct": progress_pct}

    def export_state(self, now: float | None = None) -> dict[str, Any]:
        ts = time.time() if now is None else float(now)
        exported_slots: list[dict[str, Any]] = []
        for entry in self.slots:
            pct, ready = self._slot_progress_and_ready(entry, ts)
            exported_slots.append(
                {
                    "slot": entry["slot"],
                    "planter": entry["planter"],
                    "field": entry["field"],
                    "status": "ready" if ready else entry["status"],
                    "progress_pct": pct,
                    "ready": ready,
                    "growth_hours": entry["growth_hours"],
                    "diagnostic": entry["diagnostic"],
                }
            )
        return {
            "catalog": list(CANONICAL_PLANTERS),
            "nectars": list(NECTAR_TYPES),
            "nectar_priority": list(self.nectar_priority),
            "loot_mode": self.loot_mode,
            "max_slots": self.max_slots,
            "allow_paper": self.allow_paper,
            "allow_ticket": self.allow_ticket,
            "slots": exported_slots,
        }


QUEST_GIVERS: tuple[str, ...] = (
    "Polar Bear",
    "Black Bear",
    "Bucko Bee",
    "Riley Bee",
    "Brown Bear",
    "Spirit Bear",
    "Bee Bear",
)


class QuestTracker:
    """Tracks the 7 canonical quest givers with strict 100% completion and sticker guards."""

    def __init__(
        self,
        *,
        skip_givers: Sequence[str] | None = None,
        strict_100_percent: bool = True,
        pause_on_sticker_prompt: bool = True,
    ) -> None:
        self.skip_givers: set[str] = {str(g).strip() for g in (skip_givers or ()) if str(g).strip()}
        self.strict_100_percent = bool(strict_100_percent)
        self.pause_on_sticker_prompt = bool(pause_on_sticker_prompt)
        self.progress: dict[str, dict[str, Any]] = {
            giver: {"progress": 0.0, "goal": 1.0, "requires_sticker": False, "last_status": "idle"}
            for giver in QUEST_GIVERS
        }

    def set_skip_givers(self, givers: Sequence[str]) -> None:
        self.skip_givers = {str(g).strip() for g in givers if str(g).strip()}

    def evaluate_quest_turnin(
        self,
        giver: str,
        progress: float,
        goal: float,
        requires_sticker: bool = False,
    ) -> dict[str, Any]:
        giver_name = str(giver or "").strip()
        prog = float(progress)
        target = float(goal)

        if giver_name in self.skip_givers or giver_name.lower() in {g.lower() for g in self.skip_givers}:
            res = {
                "giver": giver_name,
                "can_turn_in": False,
                "status": "skipped",
                "progress_pct": 0.0 if target <= 0 else min(100.0, round((prog / target) * 100.0, 2)),
                "requires_sticker": bool(requires_sticker),
                "reason": f"Quest giver '{giver_name}' is on the skip list.",
            }
            if giver_name in self.progress:
                self.progress[giver_name]["last_status"] = "skipped"
            return res

        if target <= 0.0:
            return {
                "giver": giver_name,
                "can_turn_in": False,
                "status": "invalid_goal",
                "progress_pct": 0.0,
                "requires_sticker": bool(requires_sticker),
                "reason": f"Invalid quest goal ({goal}) for '{giver_name}'.",
            }

        ratio = prog / target
        if prog < target:
            pct = min(99.99, round(max(0.0, ratio) * 100.0, 2))
            res = {
                "giver": giver_name,
                "can_turn_in": False,
                "status": "incomplete",
                "progress_pct": pct,
                "requires_sticker": bool(requires_sticker),
                "reason": (
                    f"Quest not 100% complete for '{giver_name}' ({prog:g}/{target:g}, {pct:.2f}%); "
                    f"strict check rejects almost-finished turn-in loops."
                ),
            }
            if giver_name in self.progress:
                self.progress[giver_name].update(
                    {"progress": prog, "goal": target, "requires_sticker": bool(requires_sticker), "last_status": "incomplete"}
                )
            return res

        if requires_sticker and self.pause_on_sticker_prompt:
            res = {
                "giver": giver_name,
                "can_turn_in": False,
                "status": "blocked_sticker",
                "progress_pct": 100.0,
                "requires_sticker": True,
                "reason": (
                    f"Turn-in blocked for '{giver_name}': sticker requirement prompt detected. "
                    f"Supply or confirm the required sticker manually before turning in."
                ),
            }
            if giver_name in self.progress:
                self.progress[giver_name].update(
                    {"progress": prog, "goal": target, "requires_sticker": True, "last_status": "blocked_sticker"}
                )
            return res

        res = {
            "giver": giver_name,
            "can_turn_in": True,
            "status": "ready_to_turn_in",
            "progress_pct": 100.0,
            "requires_sticker": bool(requires_sticker),
            "reason": f"Quest 100% complete for '{giver_name}'; ready to turn in.",
        }
        if giver_name in self.progress:
            self.progress[giver_name].update(
                {"progress": prog, "goal": target, "requires_sticker": bool(requires_sticker), "last_status": "ready_to_turn_in"}
            )
        return res

    def export_state(self) -> dict[str, Any]:
        return {
            "givers": list(QUEST_GIVERS),
            "skip_givers": sorted(self.skip_givers),
            "strict_100_percent": self.strict_100_percent,
            "pause_on_sticker_prompt": self.pause_on_sticker_prompt,
            "progress": copy.deepcopy(self.progress),
        }


MENU_LAYOUT_MODES: tuple[str, ...] = ("auto", "grid_view", "classic_list")
PINNED_HUD_BAG_GUARD: dict[str, float] = {"x_min": 0.281, "x_max": 0.719}
BLOOM_SHAKER_COOLDOWN_SEC = 180.0

BEESMAS_STATIONS: dict[str, dict[str, Any]] = {
    "stockings": {"name": "Stockings", "cooldown_min": 60, "min_bees": 0},
    "wreath": {"name": "Honey Wreath", "cooldown_min": 30, "min_bees": 0},
    "feast": {"name": "Beesmas Feast", "cooldown_min": 90, "min_bees": 15},
    "gingerbread_house": {"name": "Gingerbread House", "cooldown_min": 120, "min_bees": 0},
    "snow_machine": {"name": "Snow Machine", "cooldown_min": 120, "min_bees": 5},
    "candles": {"name": "Honeyday Candles", "cooldown_min": 240, "min_bees": 5},
    "samovar": {"name": "Samovar", "cooldown_min": 360, "min_bees": 10},
    "lid_art": {"name": "Onett's Lid Art", "cooldown_min": 240, "min_bees": 25},
    "gummy_beacon": {"name": "Gummy Beacon", "cooldown_min": 240, "min_bees": 20},
}

DISPENSERS: dict[str, dict[str, Any]] = {
    "wealth_clock": {"name": "Wealth Clock", "cooldown_min": 60, "min_bees": 0},
    "blueberry": {"name": "Blueberry Dispenser", "cooldown_min": 240, "min_bees": 0},
    "strawberry": {"name": "Strawberry Dispenser", "cooldown_min": 240, "min_bees": 0},
    "coconut": {"name": "Coconut Dispenser", "cooldown_min": 240, "min_bees": 35},
    "royal_jelly": {"name": "Royal Jelly Dispenser", "cooldown_min": 1320, "min_bees": 0},
    "treat": {"name": "Treat Dispenser", "cooldown_min": 60, "min_bees": 0},
    "glue": {"name": "Glue Dispenser", "cooldown_min": 1320, "min_bees": 15},
}

BUG_RUN_TIMERS_MIN: dict[str, int] = {
    "ladybug": 5,
    "rhino_beetle": 5,
    "mantis": 20,
    "scorpion": 20,
    "spider": 30,
    "werewolf": 60,
}


class BeesmasTracker:
    """Tracks Beesmas 2026 stations, Field Blooms, Auto-Bloom Shaker, Dispensers & Bug Runs."""

    def __init__(
        self,
        *,
        menu_layout_mode: str = "auto",
        pinned_quests_hud: bool = True,
        blooms_enabled: bool = True,
        auto_bloom_shaker: bool = True,
        shaker_slot: int = 2,
        bug_runs_enabled: bool = False,
    ) -> None:
        self.menu_layout_mode = menu_layout_mode if menu_layout_mode in MENU_LAYOUT_MODES else "auto"
        self.pinned_quests_hud = bool(pinned_quests_hud)
        self.blooms_enabled = bool(blooms_enabled)
        self.auto_bloom_shaker = bool(auto_bloom_shaker)
        self.shaker_slot = max(1, min(7, int(shaker_slot)))
        self.bug_runs_enabled = bool(bug_runs_enabled)
        self.station_last_claimed: dict[str, float] = {sid: 0.0 for sid in BEESMAS_STATIONS}
        self.dispenser_last_claimed: dict[str, float] = {did: 0.0 for did in DISPENSERS}
        self.bug_last_run: dict[str, float] = {bid: 0.0 for bid in BUG_RUN_TIMERS_MIN}
        self.bloom_shaker_last_used: float = 0.0

    @staticmethod
    def is_in_bag_fill_guard(nx: float) -> bool:
        """Return True if normalized x sits in the pinned-HUD bag-fill center band."""
        val = float(nx)
        return PINNED_HUD_BAG_GUARD["x_min"] <= val <= PINNED_HUD_BAG_GUARD["x_max"]

    def bloom_shaker_remaining_sec(self, now: float | None = None) -> float:
        if self.bloom_shaker_last_used <= 0.0:
            return 0.0
        ts = time.time() if now is None else float(now)
        return max(0.0, BLOOM_SHAKER_COOLDOWN_SEC - (ts - self.bloom_shaker_last_used))

    def claim_station(self, station_id: str, now: float | None = None) -> dict[str, Any]:
        sid = str(station_id or "").strip().lower()
        if sid == "honey_wreath":
            sid = "wreath"
        ts = time.time() if now is None else float(now)

        if sid == "bloom_shaker":
            rem = self.bloom_shaker_remaining_sec(ts)
            if rem > 0.0:
                return {"ok": False, "station_id": sid, "remaining_sec": round(rem, 1), "reason": f"Auto-Bloom Shaker on cooldown ({rem:.0f}s left)."}
            self.bloom_shaker_last_used = ts
            return {"ok": True, "station_id": sid, "slot": self.shaker_slot, "cooldown_sec": BLOOM_SHAKER_COOLDOWN_SEC}

        if sid in BEESMAS_STATIONS:
            meta = BEESMAS_STATIONS[sid]
            cd_sec = float(meta["cooldown_min"]) * 60.0
            last = self.station_last_claimed.get(sid, 0.0)
            rem = max(0.0, cd_sec - (ts - last)) if last > 0.0 else 0.0
            if rem > 0.0:
                return {"ok": False, "station_id": sid, "remaining_sec": round(rem, 1), "reason": f"{meta['name']} on cooldown ({rem:.0f}s left)."}
            self.station_last_claimed[sid] = ts
            return {"ok": True, "station_id": sid, "cooldown_min": meta["cooldown_min"], "next_ready_at": ts + cd_sec}

        if sid in DISPENSERS:
            meta = DISPENSERS[sid]
            cd_sec = float(meta["cooldown_min"]) * 60.0
            last = self.dispenser_last_claimed.get(sid, 0.0)
            rem = max(0.0, cd_sec - (ts - last)) if last > 0.0 else 0.0
            if rem > 0.0:
                return {"ok": False, "station_id": sid, "remaining_sec": round(rem, 1), "reason": f"{meta['name']} on cooldown ({rem:.0f}s left)."}
            self.dispenser_last_claimed[sid] = ts
            return {"ok": True, "station_id": sid, "cooldown_min": meta["cooldown_min"], "next_ready_at": ts + cd_sec}

        if sid in BUG_RUN_TIMERS_MIN:
            cd_sec = float(BUG_RUN_TIMERS_MIN[sid]) * 60.0
            last = self.bug_last_run.get(sid, 0.0)
            rem = max(0.0, cd_sec - (ts - last)) if last > 0.0 else 0.0
            if rem > 0.0:
                return {"ok": False, "station_id": sid, "remaining_sec": round(rem, 1), "reason": f"{sid} respawning ({rem:.0f}s left)."}
            self.bug_last_run[sid] = ts
            return {"ok": True, "station_id": sid, "cooldown_min": BUG_RUN_TIMERS_MIN[sid], "next_ready_at": ts + cd_sec}

        return {"ok": False, "station_id": sid, "reason": f"Unknown station/dispenser '{station_id}'."}

    def reset_timers(self) -> None:
        self.station_last_claimed = {sid: 0.0 for sid in BEESMAS_STATIONS}
        self.dispenser_last_claimed = {did: 0.0 for did in DISPENSERS}
        self.bug_last_run = {bid: 0.0 for bid in BUG_RUN_TIMERS_MIN}
        self.bloom_shaker_last_used = 0.0

    def export_beesmas(self, now: float | None = None) -> dict[str, Any]:
        ts = time.time() if now is None else float(now)
        stations: dict[str, dict[str, Any]] = {}
        for sid, meta in BEESMAS_STATIONS.items():
            cd_sec = float(meta["cooldown_min"]) * 60.0
            last = self.station_last_claimed.get(sid, 0.0)
            rem = max(0.0, cd_sec - (ts - last)) if last > 0.0 else 0.0
            stations[sid] = {
                "id": sid,
                "name": meta["name"],
                "cooldown_min": meta["cooldown_min"],
                "min_bees": meta["min_bees"],
                "ready": rem <= 0.0,
                "remaining_sec": round(rem, 1),
            }
        return {
            "menu_layout_mode": self.menu_layout_mode,
            "pinned_quests_hud": self.pinned_quests_hud,
            "bag_fill_guard": dict(PINNED_HUD_BAG_GUARD),
            "blooms_enabled": self.blooms_enabled,
            "auto_bloom_shaker": self.auto_bloom_shaker,
            "shaker_slot": self.shaker_slot,
            "bloom_shaker_cooldown_sec": BLOOM_SHAKER_COOLDOWN_SEC,
            "bloom_shaker_remaining_sec": round(self.bloom_shaker_remaining_sec(ts), 1),
            "stations": stations,
        }

    def export_dispensers(self, now: float | None = None) -> dict[str, Any]:
        ts = time.time() if now is None else float(now)
        items: dict[str, dict[str, Any]] = {}
        for did, meta in DISPENSERS.items():
            cd_sec = float(meta["cooldown_min"]) * 60.0
            last = self.dispenser_last_claimed.get(did, 0.0)
            rem = max(0.0, cd_sec - (ts - last)) if last > 0.0 else 0.0
            items[did] = {
                "id": did,
                "name": meta["name"],
                "cooldown_min": meta["cooldown_min"],
                "min_bees": meta["min_bees"],
                "ready": rem <= 0.0,
                "remaining_sec": round(rem, 1),
            }
        bug_runs: dict[str, dict[str, Any]] = {}
        for bid, mins in BUG_RUN_TIMERS_MIN.items():
            cd_sec = float(mins) * 60.0
            last = self.bug_last_run.get(bid, 0.0)
            rem = max(0.0, cd_sec - (ts - last)) if last > 0.0 else 0.0
            bug_runs[bid] = {
                "id": bid,
                "cooldown_min": mins,
                "ready": rem <= 0.0,
                "remaining_sec": round(rem, 1),
            }
        return {"items": items, "bug_runs_enabled": self.bug_runs_enabled, "bug_runs": bug_runs}


# ---------------------------------------------------------------------------
# Phase 2: UI Guards & Client Health
# ---------------------------------------------------------------------------


def inspect_ui_guards(
    frame: np.ndarray | None,
    loading_sec: float = 0.0,
    disconnect_grace_sec: int = 90,
) -> dict[str, Any]:
    """Inspect frame for Shift-Lock stuck reticle, open menus, and client health."""
    grace = max(60, int(disconnect_grace_sec))
    load_s = max(0.0, float(loading_sec))

    if frame is None or not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] != 3:
        health = "stuck_loading" if load_s >= grace else ("updating" if load_s > 0.0 else "ok")
        reason = "Loading screen exceeded update grace period." if health == "stuck_loading" else ""
        return {
            "shift_lock_stuck": False,
            "menu_open": False,
            "menu_layout": "none",
            "client_health": health,
            "disconnect_reason": reason,
            "loading_sec": round(load_s, 2),
            "update_grace_sec": grace,
        }

    h, w = frame.shape[:2]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 1. Shift-Lock stuck reticle heuristic: bright cyan-blue lock square right at center
    cx1, cx2 = max(0, int(w * 0.47)), min(w, int(w * 0.53))
    cy1, cy2 = max(0, int(h * 0.47)), min(h, int(h * 0.53))
    center_hsv = hsv[cy1:cy2, cx1:cx2]
    shift_mask = cv2.inRange(
        center_hsv,
        np.array((92, 160, 190), np.uint8),
        np.array((125, 255, 255), np.uint8),
    )
    shift_frac = float(np.count_nonzero(shift_mask)) / float(max(1, shift_mask.size))
    outer_mean = float(np.mean(gray))
    shift_lock_stuck = bool(shift_frac >= 0.25 and outer_mean < 230.0)

    # 2. Disconnected modal heuristic: centered dark-slate card + bright button strip inside dark backdrop
    card = frame[int(h * 0.30) : int(h * 0.70), int(w * 0.30) : int(w * 0.70)]
    card_hsv = hsv[int(h * 0.30) : int(h * 0.70), int(w * 0.30) : int(w * 0.70)]
    card_gray = gray[int(h * 0.30) : int(h * 0.70), int(w * 0.30) : int(w * 0.70)]
    dark_card_mask = (card_hsv[:, :, 1] < 35) & (card_gray >= 35) & (card_gray <= 95)
    dark_card_frac = float(np.count_nonzero(dark_card_mask)) / float(max(1, card_gray.size))
    white_text_frac = float(np.count_nonzero(card_gray >= 210)) / float(max(1, card_gray.size))
    button_band = card_hsv[int(card.shape[0] * 0.60) :, :, :]
    blue_btn_mask = cv2.inRange(
        button_band,
        np.array((95, 110, 140), np.uint8),
        np.array((125, 255, 255), np.uint8),
    )
    blue_btn_frac = float(np.count_nonzero(blue_btn_mask)) / float(max(1, blue_btn_mask.size))
    disconnected = bool(dark_card_frac >= 0.55 and (white_text_frac >= 0.04 or blue_btn_frac >= 0.08))

    # 3. Open menu + layout detection (Grid View vs Classic List)
    roi = gray[int(h * 0.20) : int(h * 0.80), int(w * 0.20) : int(w * 0.80)]
    roi_hsv = hsv[int(h * 0.20) : int(h * 0.80), int(w * 0.20) : int(w * 0.80)]
    low_sat_frac = float(np.count_nonzero(roi_hsv[:, :, 1] < 45)) / float(max(1, roi_hsv[:, :, 1].size))
    edges = cv2.Canny(roi, 60, 160)
    row_density = np.mean(edges > 0, axis=1)
    col_density = np.mean(edges > 0, axis=0)
    h_lines = int(np.sum(row_density > 0.35))
    v_lines = int(np.sum(col_density > 0.35))

    menu_open = False
    menu_layout = "none"
    if not disconnected and low_sat_frac >= 0.65 and (h_lines >= 3 or v_lines >= 3):
        menu_open = True
        menu_layout = "grid_view" if v_lines >= 3 else "classic_list"

    if disconnected:
        client_health = "disconnected"
        disconnect_reason = "Roblox disconnect dialog detected in center viewport."
    elif load_s >= grace:
        client_health = "stuck_loading"
        disconnect_reason = f"Loading screen persisted for {load_s:.0f}s (grace {grace}s)."
    elif load_s > 0.0:
        client_health = "updating"
        disconnect_reason = ""
    else:
        client_health = "ok"
        disconnect_reason = ""

    return {
        "shift_lock_stuck": shift_lock_stuck,
        "menu_open": menu_open,
        "menu_layout": menu_layout,
        "client_health": client_health,
        "disconnect_reason": disconnect_reason,
        "loading_sec": round(load_s, 2),
        "update_grace_sec": grace,
    }


# ---------------------------------------------------------------------------
# Phase 3: Auto-Jelly, Auto Feed Bee & Fast Memory Match Solver
# ---------------------------------------------------------------------------


def evaluate_auto_jelly(
    roll_result: str,
    target: str,
    *,
    pause_on_hive_combo: bool = True,
    hive_combo_warning_detected: bool = False,
) -> dict[str, Any]:
    """Evaluate a Royal Jelly roll and pause immediately on Hive Combo warning."""
    if pause_on_hive_combo and hive_combo_warning_detected:
        return {
            "action": "pause",
            "paused": True,
            "matched": False,
            "hive_combo_warning_detected": True,
            "roll_result": str(roll_result),
            "target": str(target),
            "reason": "Auto-Jelly paused: Hive Combo warning detected; manual confirmation required.",
        }

    rolled = str(roll_result or "").strip()
    tgt = str(target or "").strip()
    matched = bool(tgt and tgt.lower() in rolled.lower())
    return {
        "action": "stop_matched" if matched else "continue",
        "paused": False,
        "matched": matched,
        "hive_combo_warning_detected": bool(hive_combo_warning_detected),
        "roll_result": rolled,
        "target": tgt,
        "reason": (
            f"Target '{tgt}' matched roll '{rolled}'."
            if matched
            else f"Rolled '{rolled}'; continuing toward '{tgt}'."
        ),
    }


def plan_auto_feed(
    treat_name: str,
    amount: int,
    grid_view: bool = True,
) -> dict[str, Any]:
    """Build an Auto Feed Bee action plan including the mandatory close-bee-menu post-step."""
    treat = str(treat_name or "Treat").strip() or "Treat"
    qty = max(1, min(10000, int(amount)))
    steps = [
        {
            "step": "open_inventory",
            "layout": "grid_view" if grid_view else "classic_list",
            "description": (
                f"Open Inventory in Grid View and select '{treat}' slot."
                if grid_view
                else f"Open Inventory classic list and scroll to '{treat}'."
            ),
        },
        {
            "step": "drag_treat_to_bee",
            "treat_name": treat,
            "amount": qty,
            "description": f"Drag '{treat}' onto target bee slot and enter quantity {qty}.",
        },
        {
            "step": "confirm_feed",
            "amount": qty,
            "description": f"Confirm feeding {qty}x '{treat}'.",
        },
        {
            "step": "close_bee_menu",
            "action": "close_menu",
            "required": True,
            "description": "Mandatory post-step: close bee menu before resuming gather or travel.",
        },
    ]
    return {
        "treat_name": treat,
        "amount": qty,
        "grid_view": bool(grid_view),
        "close_bee_menu": True,
        "steps": steps,
    }


def _tile_signature(tile: np.ndarray) -> tuple[int, np.ndarray, np.ndarray]:
    if tile.ndim == 3:
        gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
        mean_bgr = np.mean(tile.reshape(-1, 3), axis=0).astype(np.float32)
    else:
        gray = tile
        mean_val = float(np.mean(gray))
        mean_bgr = np.array([mean_val, mean_val, mean_val], dtype=np.float32)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    small = cv2.resize(blurred, (9, 8), interpolation=cv2.INTER_AREA).astype(np.int16)
    diff = (small[:, 1:] - small[:, :-1]) > 3
    bits = 0
    for val in diff.flat:
        bits = (bits << 1) | int(bool(val))
    patch = cv2.resize(blurred, (8, 8), interpolation=cv2.INTER_AREA).astype(np.float32)
    return bits, mean_bgr, patch


def _hamming_distance(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def solve_memory_match(
    tiles_or_frame: np.ndarray | Sequence[np.ndarray],
    grid_shape: tuple[int, int] = (4, 4),
) -> dict[str, Any]:
    """Match Memory Match tiles using 8x8 perceptual dHash + mean BGR tie-breaking."""
    rows = max(1, int(grid_shape[0]))
    cols = max(1, int(grid_shape[1]))

    tiles: list[np.ndarray] = []
    if isinstance(tiles_or_frame, np.ndarray):
        fh, fw = tiles_or_frame.shape[:2]
        cell_h = max(1, fh // rows)
        cell_w = max(1, fw // cols)
        for r in range(rows):
            for c in range(cols):
                y1, x1 = r * cell_h, c * cell_w
                y2 = fh if r == rows - 1 else (r + 1) * cell_h
                x2 = fw if c == cols - 1 else (c + 1) * cell_w
                tiles.append(tiles_or_frame[y1:y2, x1:x2])
    else:
        tiles = [np.asarray(t) for t in tiles_or_frame]

    signatures = [_tile_signature(t) for t in tiles]
    hex_hashes = [f"{sig[0]:016x}" for sig in signatures]

    candidates: list[tuple[float, int, int]] = []
    n = len(signatures)
    for i in range(n):
        hi, ci, pi = signatures[i]
        for j in range(i + 1, n):
            hj, cj, pj = signatures[j]
            hd = _hamming_distance(hi, hj)
            color_dist = float(np.mean(np.abs(ci - cj)))
            patch_mad = float(np.mean(np.abs(pi - pj)))
            if hd <= 6 and color_dist <= 18.0 and patch_mad <= 12.0:
                score = float(hd) * 2.0 + color_dist * 0.25 + patch_mad * 0.35
                candidates.append((score, i, j))

    candidates.sort(key=lambda item: item[0])
    used: set[int] = set()
    pairs: list[dict[str, Any]] = []
    for score, i, j in candidates:
        if i in used or j in used:
            continue
        used.add(i)
        used.add(j)
        confidence = max(0.0, min(1.0, 1.0 - (score / 20.0)))
        pairs.append(
            {
                "indices": [i, j],
                "hash": hex_hashes[i],
                "confidence": round(confidence, 3),
            }
        )

    return {
        "grid_shape": [rows, cols],
        "tile_count": n,
        "pairs": pairs,
        "hashes": hex_hashes,
    }


# ---------------------------------------------------------------------------
# Revolution-Style AI Gather Controller, Bag Fill Meter & Vision Health
# ---------------------------------------------------------------------------

DEFAULT_TOKEN_CATEGORY_TOGGLES: dict[str, bool] = {
    "token_link": True,
    "bubbles": True,
    "precise_targets": True,
    "flames": True,
    "marks": True,
    "abilities": True,
    "blooms_snowflakes": True,
    "rare_loot": True,
}

DEFAULT_HOTBAR_TOYS: dict[str, dict[str, Any]] = {
    "snowflake": {"enabled": False, "slot": 2, "interval_sec": 30},
    "micro_converter": {"enabled": False, "slot": 3, "interval_sec": 60},
    "coconut": {"enabled": False, "slot": 4, "interval_sec": 45},
    "gumdrops": {"enabled": False, "slot": 5, "interval_sec": 25},
    "whirligig": {"enabled": False, "slot": 6, "interval_sec": 90},
}

FIELD_ANCHOR_OFFSETS: dict[str, tuple[float, float]] = {
    "center": (0.0, 0.0),
    "top_left": (-6.0, -6.0),
    "top_right": (6.0, -6.0),
    "bottom_left": (-6.0, 6.0),
    "bottom_right": (6.0, 6.0),
}

_LABEL_TO_CATEGORY: dict[str, str] = {
    "token_link": "token_link",
    "pop_star_bubble": "bubbles",
    "golden_bubble": "bubbles",
    "pollen_bubble": "bubbles",
    "blue_boost": "bubbles",
    "inflate_balloons": "bubbles",
    "summon_frog": "bubbles",
    "tide_wave": "bubbles",
    "precise_target": "precise_targets",
    "target_practice": "precise_targets",
    "flame_fuel": "flames",
    "inferno": "flames",
    "scorch_flame_ring": "flames",
    "red_boost": "flames",
    "triangulate": "marks",
    "pollen_mark": "marks",
    "honey_mark": "marks",
    "mark_surge": "marks",
    "gummy_morph": "marks",
    "white_boost": "marks",
    "ability_token": "abilities",
    "haste": "abilities",
    "focus": "abilities",
    "melody": "abilities",
    "baby_love": "abilities",
    "duped_ability": "abilities",
    "bomb_plus": "abilities",
    "fuzz_bomb": "abilities",
    "coconut_drop": "abilities",
    "inspire": "abilities",
    "bloom": "blooms_snowflakes",
    "beesmas_snowflake": "blooms_snowflakes",
    "rare_drop": "rare_loot",
    "royal_jelly": "rare_loot",
    "treat": "rare_loot",
    "stinger": "rare_loot",
}

_HIVE_BOOST_MULTIPLIERS: dict[str, dict[str, float]] = {
    "blue": {
        "pop_star_bubble": 1.65,
        "golden_bubble": 1.60,
        "pollen_bubble": 1.55,
        "tide_wave": 1.50,
        "blue_boost": 1.45,
        "inflate_balloons": 1.45,
        "summon_frog": 1.50,
        "token_link": 1.35,
    },
    "red": {
        "precise_target": 1.85,
        "target_practice": 1.75,
        "flame_fuel": 1.55,
        "scorch_flame_ring": 1.60,
        "inferno": 1.50,
        "red_boost": 1.40,
        "token_link": 1.35,
    },
    "white": {
        "triangulate": 1.80,
        "mark_surge": 1.65,
        "pollen_mark": 1.55,
        "honey_mark": 1.50,
        "gummy_morph": 1.60,
        "white_boost": 1.45,
        "token_link": 1.35,
    },
    "mixed": {
        "token_link": 1.35,
        "ability_token": 1.25,
        "haste": 1.25,
        "focus": 1.25,
        "melody": 1.25,
        "bloom": 1.20,
        "beesmas_snowflake": 1.20,
        "rare_drop": 1.25,
        "golden_bubble": 1.20,
        "precise_target": 1.20,
        "triangulate": 1.20,
    },
}

_LOOT_LABELS: frozenset[str] = frozenset(
    {"rare_drop", "beesmas_snowflake", "bloom", "royal_jelly", "treat", "stinger"}
)
_PRECISE_LABELS: frozenset[str] = frozenset({"precise_target", "target_practice"})
_CHAIN_LABELS: frozenset[str] = frozenset(
    {"pop_star_bubble", "golden_bubble", "pollen_bubble", "triangulate", "pollen_mark", "honey_mark", "mark_surge"}
)


MIN_AUTO_BUY_AMOUNT = 1
MAX_AUTO_BUY_AMOUNT = 1_000_000_000_000_000  # 1,000T (1Qa)

_SHORTHAND_SUFFIXES: dict[str, int] = {
    "": 1,
    "k": 1_000,
    "thousand": 1_000,
    "m": 1_000_000,
    "mil": 1_000_000,
    "million": 1_000_000,
    "b": 1_000_000_000,
    "bil": 1_000_000_000,
    "billion": 1_000_000_000,
    "t": 1_000_000_000_000,
    "tril": 1_000_000_000_000,
    "trillion": 1_000_000_000_000,
    "qa": 1_000_000_000_000_000,
    "q": 1_000_000_000_000_000,
    "quad": 1_000_000_000_000_000,
    "quadrillion": 1_000_000_000_000_000,
}

_COMMA_GROUP_RE = re.compile(r"^\d{1,3}(?:,\d{3})+(?:\.\d+)?$")
_PLAIN_NUM_RE = re.compile(r"^(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
_AMOUNT_SPLIT_RE = re.compile(
    r"^\s*([+-]?(?:\d{1,3}(?:,\d{3})+|\d+(?:_\d+)*)(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)\s*([a-zA-Z]*)\s*$"
)


def parse_shorthand_amount(
    raw: Any,
    *,
    min_value: int = MIN_AUTO_BUY_AMOUNT,
    max_value: int = MAX_AUTO_BUY_AMOUNT,
) -> int:
    """Parse exact positive integer amounts including shorthand suffixes (e.g. '1T', '1.25M')."""
    if isinstance(raw, bool) or raw is None:
        raise ValueError(f"Invalid treat amount: {raw!r}")
    if isinstance(raw, int):
        val = raw
        if val < min_value or val > max_value:
            raise ValueError(f"Amount {val} out of range [{min_value}, {max_value}].")
        return val
    if isinstance(raw, float):
        if not math.isfinite(raw):
            raise ValueError(f"Non-finite amount: {raw!r}")
        dec = Decimal(str(raw))
        if dec != dec.to_integral_value():
            raise ValueError(f"Amount must be a whole number, got {raw!r}")
        val = int(dec)
        if val < min_value or val > max_value:
            raise ValueError(f"Amount {val} out of range [{min_value}, {max_value}].")
        return val

    text = str(raw).strip()
    if not text:
        raise ValueError("Amount must not be empty.")
    if text.startswith("-"):
        raise ValueError(f"Amount must be positive, got {raw!r}")

    match = _AMOUNT_SPLIT_RE.match(text)
    if not match:
        raise ValueError(f"Invalid shorthand amount format: {raw!r}")
    num_str, suffix_raw = match.group(1), match.group(2)
    if num_str.startswith("+"):
        num_str = num_str[1:]
    if "," in num_str and not _COMMA_GROUP_RE.match(num_str):
        raise ValueError(f"Invalid comma grouping in amount: {raw!r}")
    cleaned = num_str.replace(",", "").replace("_", "")
    if not _PLAIN_NUM_RE.match(cleaned):
        raise ValueError(f"Invalid numeric amount: {raw!r}")

    suffix = suffix_raw.strip().lower()
    if suffix not in _SHORTHAND_SUFFIXES:
        raise ValueError(f"Unsupported amount suffix '{suffix_raw}' in {raw!r}")

    try:
        dec_val = Decimal(cleaned) * Decimal(_SHORTHAND_SUFFIXES[suffix])
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric amount: {raw!r}") from exc
    if not dec_val.is_finite():
        raise ValueError(f"Amount must be finite, got {raw!r}")
    if dec_val != dec_val.to_integral_value():
        raise ValueError(f"Amount must resolve to a whole number, got {raw!r}")
    val = int(dec_val)
    if val < min_value or val > max_value:
        raise ValueError(f"Amount {val:,} out of range [{min_value:,}, {max_value:,}].")
    return val


def format_shorthand_amount(value: int) -> str:
    """Format an integer amount concisely (e.g. 1_000_000_000_000 -> '1T')."""
    v = int(value)
    for unit, scale in (("Qa", 10**15), ("T", 10**12), ("B", 10**9), ("M", 10**6), ("k", 10**3)):
        if v >= scale:
            if v % scale == 0:
                return f"{v // scale}{unit}"
            scaled = Decimal(v) / Decimal(scale)
            formatted = f"{scaled:.2f}".rstrip("0").rstrip(".")
            if Decimal(formatted) * Decimal(scale) == Decimal(v):
                return f"{formatted}{unit}"
    return f"{v:,}"


def read_backpack_status(frame: np.ndarray | None, threshold_pct: float = 95.0) -> dict[str, Any]:
    """Read backpack pollen fill % and crimson-full bar state across DPI scales.

    Bridges white digit text (e.g. '450,000 / 450,000') with horizontal MORPH_CLOSE
    and ignores green health bar rows inside the top HUD region.
    """
    if frame is None or not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] != 3:
        return {
            "fill_pct": 0.0,
            "is_full": False,
            "is_red_full_bar": False,
            "bar_detected": False,
            "vision_ok": False,
        }
    h, w = frame.shape[:2]
    if h < 40 or w < 80:
        return {
            "fill_pct": 0.0,
            "is_full": False,
            "is_red_full_bar": False,
            "bar_detected": False,
            "vision_ok": False,
        }

    x1 = max(0, int(round(w * 0.24)))
    x2 = min(w, int(round(w * 0.76)))
    y1 = max(0, int(round(h * 0.008)))
    y2 = min(h, int(round(h * 0.090)))
    if x2 <= x1 + 8 or y2 <= y1 + 4:
        return {
            "fill_pct": 0.0,
            "is_full": False,
            "is_red_full_bar": False,
            "bar_detected": False,
            "vision_ok": False,
        }

    strip = frame[y1:y2, x1:x2]
    hsv = cv2.cvtColor(strip, cv2.COLOR_BGR2HSV)

    # Mask out green health bar rows so only the pollen meter is measured.
    green_hp = cv2.inRange(hsv, np.array((40, 80, 80), np.uint8), np.array((88, 255, 255), np.uint8))
    green_row_frac = np.mean(green_hp > 0, axis=1)
    pollen_rows = np.where(green_row_frac < 0.20)[0]
    if pollen_rows.size < 2:
        pollen_rows = np.arange(strip.shape[0])
    # Restrict to the upper pollen band if separated from HP row.
    top_end = int(pollen_rows[-1]) + 1
    pollen_hsv = hsv[pollen_rows[: max(2, min(len(pollen_rows), max(4, top_end // 2 + 2)))], :, :]

    warm_a = cv2.inRange(pollen_hsv, np.array((0, 90, 120), np.uint8), np.array((38, 255, 255), np.uint8))
    warm_b = cv2.inRange(pollen_hsv, np.array((165, 90, 120), np.uint8), np.array((180, 255, 255), np.uint8))
    warm_mask = cv2.bitwise_or(warm_a, warm_b)

    red_a = cv2.inRange(pollen_hsv, np.array((0, 130, 120), np.uint8), np.array((14, 255, 255), np.uint8))
    red_b = cv2.inRange(pollen_hsv, np.array((166, 130, 120), np.uint8), np.array((180, 255, 255), np.uint8))
    red_mask = cv2.bitwise_or(red_a, red_b)

    # Bridge white overlaid digit text horizontally so numerals do not puncture fill%.
    kw = max(5, min(21, int(round(warm_mask.shape[1] * 0.04)) | 1))
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kw, 1))
    bridged = cv2.morphologyEx(warm_mask, cv2.MORPH_CLOSE, kernel)

    col_frac = np.mean(bridged > 0, axis=0)
    # Trim empty side margins inside the wider 0.24..0.76 search ROI when bar edges are visible.
    active_cols = np.where(col_frac >= 0.25)[0]
    inner_x1 = max(0, int(round(w * PINNED_HUD_BAG_GUARD["x_min"])) - x1)
    inner_x2 = min(strip.shape[1], int(round(w * PINNED_HUD_BAG_GUARD["x_max"])) - x1)
    bar_span = max(1, inner_x2 - inner_x1)

    inner_col_frac = col_frac[inner_x1:inner_x2] if inner_x2 > inner_x1 else col_frac
    filled_cols = int(np.count_nonzero(inner_col_frac >= 0.25))
    fill_pct = round(max(0.0, min(100.0, (float(filled_cols) / float(bar_span)) * 100.0)), 1)

    # If the bar starts/ends outside the inner pinned guard (non-16:9), use outer span.
    if active_cols.size > 0 and fill_pct >= 98.0:
        outer_pct = (float(active_cols.size) / float(max(1, strip.shape[1]))) * 100.0
        fill_pct = max(fill_pct, round(min(100.0, outer_pct), 1))

    red_col_frac = np.mean(red_mask[:, inner_x1:inner_x2] > 0, axis=0) if inner_x2 > inner_x1 else np.mean(red_mask > 0, axis=0)
    red_frac = float(np.mean(red_col_frac >= 0.25)) if red_col_frac.size > 0 else 0.0
    is_red_full = red_frac >= 0.72
    if is_red_full:
        fill_pct = max(fill_pct, 100.0)

    bar_detected = bool(filled_cols >= max(4, int(bar_span * 0.03)) or is_red_full)
    thresh = max(1.0, min(100.0, float(threshold_pct)))
    is_full = bool(is_red_full or fill_pct >= thresh)
    return {
        "fill_pct": fill_pct,
        "is_full": is_full,
        "is_red_full_bar": is_red_full,
        "bar_detected": bar_detected,
        "vision_ok": True,
    }


def detect_backpack_full_fast(frame: np.ndarray | None, threshold_pct: float = 95.0) -> bool:
    """Fast backpack-full check returning True when pollen fill >= threshold or crimson bar is visible."""
    return bool(read_backpack_status(frame, threshold_pct=threshold_pct)["is_full"])


def estimate_bag_fill_pct(frame: np.ndarray | None) -> float:
    """Estimate pollen bag fill % (0..100) from the top HUD strip."""
    return float(read_backpack_status(frame)["fill_pct"])


def read_hive_screen_state(
    frame: np.ndarray | None,
    configured_bee_count: int = 45,
    primary_field: str = "Pine Tree",
) -> dict[str, Any]:
    """Inspect frame for visible hive honeycomb cell grid and bee count estimate."""
    cfg_bees = max(0, min(50, int(configured_bee_count)))
    if frame is None or not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] != 3:
        return {
            "hive_visible": False,
            "detected_bee_cells": 0,
            "confidence": 0.0,
            "vision_ok": False,
            "zone": "unknown",
            "suggested_bee_count": cfg_bees,
        }
    h, w = frame.shape[:2]
    if h < 80 or w < 120:
        return {
            "hive_visible": False,
            "detected_bee_cells": 0,
            "confidence": 0.0,
            "vision_ok": False,
            "zone": "unknown",
            "suggested_bee_count": cfg_bees,
        }

    loc = detect_screen_location(frame, primary_field=primary_field)
    zone = str(loc.get("zone", "unknown"))

    rx1, rx2 = int(round(w * 0.15)), int(round(w * 0.85))
    ry1, ry2 = int(round(h * 0.18)), int(round(h * 0.78))
    roi = frame[ry1:ry2, rx1:rx2]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    # Honeycomb amber/gold cell mask (rejecting pale field flowers).
    amber = cv2.inRange(hsv, np.array((16, 125, 130), np.uint8), np.array((32, 255, 255), np.uint8))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    cleaned = cv2.morphologyEx(amber, cv2.MORPH_OPEN, kernel)
    contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    roi_area = float(max(1, roi.shape[0] * roi.shape[1]))
    min_cell = roi_area * 0.0012
    max_cell = roi_area * 0.045
    cells = 0
    for cnt in contours:
        area = float(cv2.contourArea(cnt))
        if area < min_cell or area > max_cell:
            continue
        _x, _y, cw, ch = cv2.boundingRect(cnt)
        if ch <= 0:
            continue
        aspect = float(cw) / float(ch)
        if 0.60 <= aspect <= 1.55:
            cells += 1

    hive_visible = bool(zone == "hive_hub" and cells >= 5)
    confidence = round(min(1.0, float(cells) / 25.0), 2) if hive_visible else 0.0
    suggested = min(50, max(5, cells)) if hive_visible else cfg_bees
    return {
        "hive_visible": hive_visible,
        "detected_bee_cells": min(50, cells),
        "confidence": confidence,
        "vision_ok": True,
        "zone": zone,
        "suggested_bee_count": suggested,
    }


def reconcile_bee_count(
    configured_bee_count: int,
    detected_cells: int,
    zone: str,
    primary_field: str = "Pine Tree",
    confirm_streak: int = 0,
) -> tuple[int, str]:
    """Adjust effective bee count only after stable hive-screen confirmation."""
    del primary_field
    cfg_bees = max(0, min(50, int(configured_bee_count)))
    det = max(0, min(50, int(detected_cells)))
    if str(zone or "").strip().lower() == "hive_hub" and confirm_streak >= 3 and 5 <= det <= 50:
        if det != cfg_bees:
            return det, f"hive_screen_adjusted:{cfg_bees}->{det}"
        return cfg_bees, "hive_screen_confirmed"
    return cfg_bees, "configured"



def build_vision_health(
    *,
    onnx_loaded: bool = False,
    loaded_models: Sequence[str] = (),
    capture_backend: str = "unavailable",
    frame_brightness: float = 0.0,
    is_black_frame: bool = False,
    resolution_ok: bool = False,
    resolution_label: str = "0x0",
    overlay_active: bool = False,
    overlay_backend: str = "headless",
    detections_count: int = 0,
    ai_gather_active: bool = False,
    active_hive_mode: str = "blue",
    capture_hint: str = "",
    macro_phase: str = "idle",
    player_zone: str = "unknown",
    sprinkler_detected: bool = False,
    screen_profile: str = "",
) -> dict[str, Any]:
    """Construct the canonical vision_health dict streamed to Go Auto-Doctor & UI."""
    return {
        "onnx_loaded": bool(onnx_loaded),
        "loaded_models": list(loaded_models),
        "capture_backend": str(capture_backend),
        "frame_brightness": round(max(0.0, min(255.0, float(frame_brightness))), 2),
        "is_black_frame": bool(is_black_frame),
        "resolution_ok": bool(resolution_ok),
        "resolution_label": str(resolution_label),
        "overlay_active": bool(overlay_active),
        "overlay_backend": str(overlay_backend),
        "detections_count": max(0, int(detections_count)),
        "ai_gather_active": bool(ai_gather_active),
        "active_hive_mode": str(active_hive_mode or "blue").lower(),
        "capture_hint": str(capture_hint or ""),
        "macro_phase": str(macro_phase or "idle").lower(),
        "player_zone": str(player_zone or "unknown").lower(),
        "sprinkler_detected": bool(sprinkler_detected),
        "screen_profile": str(screen_profile or ""),
    }


def _vector_to_move_keys(dx: float, dy: float, deadzone: float = 0.055) -> list[str]:
    keys: list[str] = []
    if dy < -deadzone:
        keys.append("w")
    elif dy > deadzone:
        keys.append("s")
    if dx < -deadzone:
        keys.append("a")
    elif dx > deadzone:
        keys.append("d")
    return keys


class AIGatherController:
    """Revolution-style token-seeking AI gather planner with hive specializations."""

    def __init__(self) -> None:
        self.mode: str = "ai_gather"
        self.hive_color: str = "blue"
        self.eco_mode: bool = False
        self.loot_mode: bool = False
        self.duped_token_priority: bool = True
        self.precise_target_hold: bool = True
        self.bubble_mark_chain: bool = True
        self.hazard_dodge: bool = True
        self.auto_sprinkler: bool = True
        self.sprinkler_slot: int = 1
        self.drift_compensation: bool = True
        self.field_anchor: str = "center"
        self.max_drift_studs: int = 18
        self.auto_convert_bag: bool = True
        self.backpack_convert_pct: int = 95
        self.token_category_toggles: dict[str, bool] = dict(DEFAULT_TOKEN_CATEGORY_TOGGLES)
        self.hotbar_toys: dict[str, dict[str, Any]] = copy.deepcopy(DEFAULT_HOTBAR_TOYS)

        self._locked_label: str = ""
        self._locked_center: tuple[float, float] | None = None
        self._locked_score: float = 0.0
        self.sprinkler_placed: bool = False
        self.drift_x: float = 0.0
        self.drift_y: float = 0.0
        self._prev_state: str = "idle"
        self._last_step_ts: float = 0.0
        self._toy_last_used: dict[str, float] = {}
        self.last_guidance: dict[str, Any] = self._empty_guidance(0.0, 1.0)

    def _empty_guidance(self, bag_fill_pct: float, speed_scale: float) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "hive_color": self.hive_color,
            "locked_label": "",
            "locked_target": None,
            "action_step": "idle",
            "move_keys": [],
            "tap_keys": [],
            "speed_scale": round(speed_scale, 4),
            "bag_fill_pct": round(bag_fill_pct, 1),
            "drift_x": round(self.drift_x, 2),
            "drift_y": round(self.drift_y, 2),
            "macro_phase": "idle",
            "player_zone": "unknown",
            "sprinkler_detected": False,
            "suppress_gather_click": False,
            "click_actions": [],
        }

    def update_from_config(self, cfg: Mapping[str, Any]) -> None:
        automation = cfg.get("automation") if isinstance(cfg.get("automation"), Mapping) else {}
        presets = cfg.get("presets") if isinstance(cfg.get("presets"), Mapping) else {}
        active_p = str(presets.get("active", "blue_pine_meta") or "blue_pine_meta")
        preset_meta = HIVE_PRESETS.get(active_p, {})

        self.mode = str(automation.get("pattern", self.mode) or "ai_gather").strip().lower()
        if isinstance(automation, Mapping) and "hive_color" in automation:
            hive = str(automation.get("hive_color") or "blue").strip().lower()
            self.hive_color = hive if hive in ("blue", "red", "white", "mixed") else "blue"
        elif isinstance(presets, Mapping) and "active" in presets:
            hive = str(preset_meta.get("hive_color", self.hive_color) or "blue").strip().lower()
            self.hive_color = hive if hive in ("blue", "red", "white", "mixed") else "blue"

        self.eco_mode = bool(automation.get("eco_mode", self.eco_mode))
        self.loot_mode = bool(automation.get("loot_mode", self.loot_mode))
        self.duped_token_priority = bool(automation.get("duped_token_priority", self.duped_token_priority))
        self.precise_target_hold = bool(automation.get("precise_target_hold", self.precise_target_hold))
        self.bubble_mark_chain = bool(automation.get("bubble_mark_chain", self.bubble_mark_chain))
        self.hazard_dodge = bool(automation.get("hazard_dodge", self.hazard_dodge))
        self.auto_sprinkler = bool(automation.get("auto_sprinkler", self.auto_sprinkler))
        self.sprinkler_slot = max(1, min(7, int(automation.get("sprinkler_slot", self.sprinkler_slot))))
        self.drift_compensation = bool(automation.get("drift_compensation", self.drift_compensation))

        anchor = str(automation.get("field_anchor", self.field_anchor) or "center").strip().lower()
        self.field_anchor = anchor if anchor in FIELD_ANCHOR_OFFSETS else "center"
        self.max_drift_studs = max(4, min(60, int(automation.get("max_drift_studs", self.max_drift_studs))))
        self.auto_convert_bag = bool(automation.get("auto_convert_bag", self.auto_convert_bag))
        self.backpack_convert_pct = max(
            50, min(100, int(automation.get("backpack_convert_pct", self.backpack_convert_pct)))
        )

        raw_cats = automation.get("token_category_toggles")
        if isinstance(raw_cats, Mapping):
            for key in DEFAULT_TOKEN_CATEGORY_TOGGLES:
                if key in raw_cats:
                    self.token_category_toggles[key] = bool(raw_cats[key])

        raw_toys = automation.get("hotbar_toys")
        if isinstance(raw_toys, Mapping):
            for toy_name, defaults in DEFAULT_HOTBAR_TOYS.items():
                entry = raw_toys.get(toy_name)
                if isinstance(entry, Mapping):
                    self.hotbar_toys[toy_name] = {
                        "enabled": bool(entry.get("enabled", defaults["enabled"])),
                        "slot": max(1, min(7, int(entry.get("slot", defaults["slot"])))),
                        "interval_sec": max(5, min(3600, int(entry.get("interval_sec", defaults["interval_sec"])))),
                    }

    def notify_state(self, state: str) -> None:
        norm = str(state or "idle").strip().lower()
        if norm != "running" and self._prev_state == "running":
            self.sprinkler_placed = False
            self._locked_label = ""
            self._locked_center = None
            self._locked_score = 0.0
        if norm in ("idle", "emergency_stopped"):
            self.sprinkler_placed = False
        self._prev_state = norm

    def reset_drift(self) -> None:
        self.drift_x = 0.0
        self.drift_y = 0.0

    def _is_category_enabled(self, label: str) -> bool:
        lbl = label.strip().lower()
        if lbl in _HAZARD_LABELS:
            return True
        cat = _LABEL_TO_CATEGORY.get(lbl)
        if cat is None:
            return True
        return bool(self.token_category_toggles.get(cat, True))

    def _score_for_hive(
        self,
        detections: Sequence[Any],
        priority_labels: Sequence[str] | None = None,
    ) -> list[dict[str, Any]]:
        if not detections:
            return []
        hive_preset = {
            "blue": HIVE_PRESETS["blue_pine_meta"]["priority_labels"],
            "red": HIVE_PRESETS["red_scorch_precise"]["priority_labels"],
            "white": HIVE_PRESETS["white_gummy_vector"]["priority_labels"],
            "mixed": HIVE_PRESETS["mixed_progression"]["priority_labels"],
        }.get(self.hive_color, HIVE_PRESETS["blue_pine_meta"]["priority_labels"])

        merged_prio = list(priority_labels) if priority_labels else list(hive_preset)
        base_scored = score_detections(detections, priority_labels=merged_prio)
        hive_mults = _HIVE_BOOST_MULTIPLIERS.get(self.hive_color, {})
        chain_centers = [
            (
                float(item.get("nx", 0.5)) + float(item.get("nw", 0.0)) * 0.5,
                float(item.get("ny", 0.5)) + float(item.get("nh", 0.0)) * 0.5,
            )
            for item in base_scored
            if str(item.get("label", "")).strip().lower() in _CHAIN_LABELS
        ]

        out: list[dict[str, Any]] = []
        for item in base_scored:
            lbl = str(item.get("label", "")).strip().lower()
            if lbl not in _HAZARD_LABELS and not self._is_category_enabled(lbl):
                continue
            sc = float(item.get("score", 0.0))
            if lbl not in _HAZARD_LABELS:
                sc *= hive_mults.get(lbl, 1.0)
                if self.loot_mode and lbl in _LOOT_LABELS:
                    sc *= 2.2
                if self.duped_token_priority and lbl == "duped_ability":
                    sc *= 1.8
                if self.bubble_mark_chain and lbl in _CHAIN_LABELS:
                    cx = float(item.get("nx", 0.5)) + float(item.get("nw", 0.0)) * 0.5
                    cy = float(item.get("ny", 0.5)) + float(item.get("nh", 0.0)) * 0.5
                    neighbors = sum(
                        1 for bx, by in chain_centers if 1e-6 < math.hypot(bx - cx, by - cy) <= 0.20
                    )
                    sc += min(40.0, neighbors * 18.0)
            item = dict(item)
            item["score"] = round(sc, 2)
            out.append(item)

        out.sort(key=lambda d: float(d.get("score", 0.0)), reverse=True)
        return out

    def step(
        self,
        detections: Sequence[Any],
        *,
        state: str = "idle",
        bag_fill_pct: float = 0.0,
        base_movespeed: float = 28.0,
        effective_movespeed: float = 28.0,
        now: float | None = None,
        priority_labels: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        ts = time.monotonic() if now is None else float(now)
        dt = 0.0 if self._last_step_ts <= 0.0 else max(0.0, min(0.5, ts - self._last_step_ts))
        self._last_step_ts = ts

        norm_state = str(state or "idle").strip().lower()
        entering_running = norm_state == "running" and self._prev_state != "running"
        self.notify_state(norm_state)

        spd_scale = max(0.35, min(2.0, float(base_movespeed) / max(10.0, float(effective_movespeed))))
        if self.eco_mode:
            spd_scale = round(min(2.0, spd_scale * 1.15), 4)

        tap_keys: list[dict[str, Any]] = []
        move_keys: list[str] = []
        action_step = "idle"
        locked_label = ""
        locked_target: dict[str, Any] | None = None

        # 1. Auto-sprinkler placement once upon entering running state
        sprinkler_just_emitted = False
        if (norm_state == "running" or entering_running) and self.auto_sprinkler and not self.sprinkler_placed:
            tap_keys.extend([
                {"key": "Space", "ms": 70},
                {"key": str(self.sprinkler_slot), "ms": 60},
            ])
            self.sprinkler_placed = True
            sprinkler_just_emitted = True
            action_step = "ai_place_sprinkler"

        # 2. Hotbar toy taps while running
        if norm_state == "running":
            for toy_name, tcfg in self.hotbar_toys.items():
                if not tcfg.get("enabled", False):
                    continue
                interval = max(5.0, float(tcfg.get("interval_sec", 30)))
                last_used = self._toy_last_used.get(toy_name, -1e9)
                if (ts - last_used) >= interval:
                    tap_keys.append({"key": str(tcfg.get("slot", 2)), "ms": 60})
                    self._toy_last_used[toy_name] = ts

        # 3. Bag full conversion guard
        bag_pct = max(0.0, min(100.0, float(bag_fill_pct)))
        if self.auto_convert_bag and bag_pct >= float(self.backpack_convert_pct):
            action_step = "ai_convert_bag"
            self._locked_label = ""
            self._locked_center = None
            mc = self.hotbar_toys.get("micro_converter", {})
            if mc.get("enabled", False):
                tap_keys.append({"key": str(mc.get("slot", 3)), "ms": 60})
            guidance = {
                "mode": self.mode,
                "hive_color": self.hive_color,
                "locked_label": "",
                "locked_target": None,
                "action_step": action_step,
                "move_keys": [],
                "tap_keys": tap_keys,
                "speed_scale": round(spd_scale, 4),
                "bag_fill_pct": round(bag_pct, 1),
                "drift_x": round(self.drift_x, 2),
                "drift_y": round(self.drift_y, 2),
                "macro_phase": "gather" if norm_state == "running" else "idle",
                "player_zone": "unknown",
                "sprinkler_detected": self.sprinkler_placed,
                "suppress_gather_click": False,
                "click_actions": [],
            }
            self.last_guidance = guidance
            return guidance

        # 4. Score tokens with hive multipliers, category toggles & loot/duped bonuses
        scored = self._score_for_hive(detections, priority_labels=priority_labels)
        hazards = [d for d in scored if str(d.get("label", "")).strip().lower() in _HAZARD_LABELS]
        candidates = [d for d in scored if not d.get("avoid", False) and float(d.get("score", 0.0)) > 0.0]

        # 5. Select target with hysteresis (keeps lock if near & competitive)
        chosen: dict[str, Any] | None = None
        if candidates:
            best = candidates[0]
            best_score = float(best.get("score", 0.0))
            if self._locked_center is not None and self._locked_label:
                lx, ly = self._locked_center
                for cand in candidates:
                    if str(cand.get("label", "")).strip().lower() != self._locked_label:
                        continue
                    ccx = float(cand.get("nx", 0.5)) + float(cand.get("nw", 0.0)) * 0.5
                    ccy = float(cand.get("ny", 0.5)) + float(cand.get("nh", 0.0)) * 0.5
                    if math.hypot(ccx - lx, ccy - ly) <= 0.14 and float(cand.get("score", 0.0)) >= best_score * 0.78:
                        chosen = cand
                        break
            if chosen is None:
                chosen = best

        if chosen is not None:
            cx = float(chosen.get("nx", 0.5)) + float(chosen.get("nw", 0.0)) * 0.5
            cy = float(chosen.get("ny", 0.5)) + float(chosen.get("nh", 0.0)) * 0.5
            locked_label = str(chosen.get("label", "")).strip().lower()
            self._locked_label = locked_label
            self._locked_center = (cx, cy)
            self._locked_score = float(chosen.get("score", 0.0))
            locked_target = {
                "label": locked_label,
                "confidence": round(float(chosen.get("confidence", 0.0)), 4),
                "score": round(float(chosen.get("score", 0.0)), 2),
                "cx": round(cx, 5),
                "cy": round(cy, 5),
                "nx": float(chosen.get("nx", 0.0)),
                "ny": float(chosen.get("ny", 0.0)),
                "nw": float(chosen.get("nw", 0.0)),
                "nh": float(chosen.get("nh", 0.0)),
            }
        else:
            self._locked_label = ""
            self._locked_center = None
            self._locked_score = 0.0

        # 6. Drift return overrides non-urgent seeking when beyond max_drift_studs
        ax, ay = FIELD_ANCHOR_OFFSETS.get(self.field_anchor, (0.0, 0.0))
        drift_dist = math.hypot(self.drift_x - ax, self.drift_y - ay)
        if self.drift_compensation and drift_dist > float(self.max_drift_studs):
            move_keys = _vector_to_move_keys(ax - self.drift_x, ay - self.drift_y, deadzone=0.5)
            action_step = "ai_drift_return"
        else:
            # 7. Hazard spike dodge when too close to player center
            dodge_hit: tuple[float, float, str] | None = None
            if self.hazard_dodge:
                for hz in hazards:
                    hx = float(hz.get("nx", 0.5)) + float(hz.get("nw", 0.0)) * 0.5
                    hy = float(hz.get("ny", 0.5)) + float(hz.get("nh", 0.0)) * 0.5
                    dist = math.hypot(hx - 0.5, hy - 0.5)
                    if dist <= 0.20:
                        dodge_hit = (0.5 - hx, 0.5 - hy, str(hz.get("label", "hazard")).strip().lower())
                        break

            if dodge_hit is not None:
                rx, ry, hlabel = dodge_hit
                if abs(rx) < 0.02 and abs(ry) < 0.02:
                    rx = 0.2
                move_keys = _vector_to_move_keys(rx, ry, deadzone=0.03)
                if not move_keys:
                    move_keys = ["d"]
                action_step = f"ai_dodge:{hlabel}"
            elif chosen is not None and locked_target is not None:
                dx = float(locked_target["cx"]) - 0.5
                dy = float(locked_target["cy"]) - 0.5
                # Red Precise Target Hold stands still inside deadzone to let precision shots land
                if (
                    self.precise_target_hold
                    and locked_label in _PRECISE_LABELS
                    and math.hypot(dx, dy) <= 0.12
                ):
                    move_keys = []
                    action_step = "ai_hold:precise_target"
                else:
                    move_keys = _vector_to_move_keys(dx, dy, deadzone=0.055)
                    if not sprinkler_just_emitted:
                        action_step = f"ai_seek:{locked_label}"
            elif not sprinkler_just_emitted:
                action_step = "ai_sweep" if norm_state == "running" else "ai_ready"

        # 8. Update dead-reckoned drift only while actively running
        if norm_state == "running" and dt > 0.0 and move_keys:
            stud_step = float(effective_movespeed) * dt
            if "d" in move_keys:
                self.drift_x += stud_step
            if "a" in move_keys:
                self.drift_x -= stud_step
            if "s" in move_keys:
                self.drift_y += stud_step
            if "w" in move_keys:
                self.drift_y -= stud_step
            self.drift_x = max(-120.0, min(120.0, self.drift_x))
            self.drift_y = max(-120.0, min(120.0, self.drift_y))

        guidance = {
            "mode": self.mode,
            "hive_color": self.hive_color,
            "locked_label": locked_label,
            "locked_target": locked_target,
            "action_step": action_step,
            "move_keys": move_keys,
            "tap_keys": tap_keys,
            "speed_scale": round(spd_scale, 4),
            "bag_fill_pct": round(bag_pct, 1),
            "drift_x": round(self.drift_x, 2),
            "drift_y": round(self.drift_y, 2),
            "macro_phase": "gather" if norm_state == "running" else "idle",
            "player_zone": "unknown",
            "sprinkler_detected": self.sprinkler_placed,
            "suppress_gather_click": False,
            "click_actions": [],
        }
        self.last_guidance = guidance
        return guidance


# ---------------------------------------------------------------------------
# v0.8.2-alpha: Screen-Aware Revolution Macro Cycle, Sprinkler Detection & Treats
# ---------------------------------------------------------------------------

_FIELD_PLAY_AREA: dict[str, float] = {"x": 0.06, "y": 0.14, "w": 0.88, "h": 0.74}
_E_PROMPT_BANNER_ROI: dict[str, float] = {"x": 0.36, "y": 0.05, "w": 0.28, "h": 0.19}
_HOTBAR_ROI: dict[str, float] = {"x": 0.25, "y": 0.89, "w": 0.50, "h": 0.10}

_BLUE_FIELDS: frozenset[str] = frozenset(
    {"pine tree", "blue flower", "bamboo", "stump", "coconut", "mountain top"}
)
_RED_FIELDS: frozenset[str] = frozenset(
    {"pepper", "rose", "strawberry", "mushroom", "clover"}
)

_STARTER_GROUND_FIELDS: dict[str, dict[str, Any]] = {
    "mushroom": {"dir": "a", "base_sec": 1.35, "slot_factor": 0.30, "entry": ["w"], "entry_sec": 1.15, "jump": False},
    "blue flower": {"dir": "d", "base_sec": 1.25, "slot_factor": 0.28, "entry": ["w"], "entry_sec": 1.25, "jump": False},
    "sunflower": {"dir": "a", "base_sec": 2.40, "slot_factor": 0.35, "entry": ["w"], "entry_sec": 1.30, "jump": False},
    "dandelion": {"dir": "d", "base_sec": 2.25, "slot_factor": 0.32, "entry": ["w"], "entry_sec": 1.25, "jump": False},
    "clover": {"dir": "d", "base_sec": 2.45, "slot_factor": 0.32, "entry": ["w", "d"], "entry_sec": 1.55, "jump": True},
}

_CANNON_GLIDE_FIELDS: dict[str, dict[str, Any]] = {
    "pine tree": {"flight_wait": 1.45, "glide_keys": ["a", "w"], "glide_sec": 1.85},
    "pepper": {"flight_wait": 1.75, "glide_keys": ["d", "w"], "glide_sec": 2.10},
    "coconut": {"flight_wait": 1.65, "glide_keys": ["d"], "glide_sec": 2.00},
    "mountain top": {"flight_wait": 1.95, "glide_keys": ["w"], "glide_sec": 0.65},
    "spider": {"flight_wait": 0.90, "glide_keys": ["w"], "glide_sec": 0.95},
    "strawberry": {"flight_wait": 1.05, "glide_keys": ["a", "s"], "glide_sec": 1.35},
    "bamboo": {"flight_wait": 1.05, "glide_keys": ["d", "s"], "glide_sec": 1.25},
    "pineapple": {"flight_wait": 1.35, "glide_keys": ["d", "w"], "glide_sec": 1.55},
    "stump": {"flight_wait": 1.30, "glide_keys": ["d"], "glide_sec": 1.70},
    "cactus": {"flight_wait": 1.30, "glide_keys": ["a", "w"], "glide_sec": 1.35},
    "pumpkin": {"flight_wait": 1.25, "glide_keys": ["w"], "glide_sec": 1.35},
    "rose": {"flight_wait": 1.35, "glide_keys": ["a", "w"], "glide_sec": 1.50},
}

_WEST_FIELDS: frozenset[str] = frozenset(
    {"pine tree", "strawberry", "sunflower", "cactus", "rose", "mushroom"}
)
_EAST_FIELDS: frozenset[str] = frozenset(
    {"pepper", "coconut", "blue flower", "dandelion", "clover", "bamboo", "pineapple", "stump"}
)

SPRINKLER_REQUIRED_COUNTS: dict[str, int] = {
    "supreme": 1,
    "diamond": 4,
    "golden": 3,
    "silver": 2,
    "basic": 1,
}

_SPRINKLER_SHIFT_SEQUENCE: tuple[list[str], ...] = (["d"], ["s"], ["a"])
_SUPPRESS_CLICK_PHASES: frozenset[str] = frozenset(
    {"travel_to_field", "return_to_hive", "make_honey", "buy_treats"}
)


def _is_valid_color_frame(frame: Any) -> bool:
    if frame is None or not isinstance(frame, np.ndarray):
        return False
    if frame.ndim != 3 or frame.shape[2] != 3:
        return False
    h, w = frame.shape[:2]
    if h < 40 or w < 80:
        return False
    return float(np.mean(frame)) >= 2.5


def detect_screen_location(
    frame: np.ndarray | None,
    primary_field: str = "Pine Tree",
) -> dict[str, Any]:
    """Classify player zone, top-center [E] prompt banner, turf score, and flower balance."""
    default: dict[str, Any] = {
        "zone": "unknown",
        "e_prompt_kind": "none",
        "e_prompt_visible": False,
        "field_turf_score": 0.0,
        "flower_balance": {"left": 0.0, "right": 0.0, "top": 0.0, "bottom": 0.0},
    }
    if not _is_valid_color_frame(frame):
        return default

    assert frame is not None
    h, w = frame.shape[:2]

    # 1. Top-center [E] prompt banner (x: 0.36..0.64, y: 0.05..0.24)
    bx1 = max(0, int(round(w * _E_PROMPT_BANNER_ROI["x"])))
    bx2 = min(w, int(round(w * (_E_PROMPT_BANNER_ROI["x"] + _E_PROMPT_BANNER_ROI["w"]))))
    by1 = max(0, int(round(h * _E_PROMPT_BANNER_ROI["y"])))
    by2 = min(h, int(round(h * (_E_PROMPT_BANNER_ROI["y"] + _E_PROMPT_BANNER_ROI["h"]))))
    e_prompt_kind = "none"
    e_prompt_visible = False
    if bx2 > bx1 + 4 and by2 > by1 + 4:
        banner = frame[by1:by2, bx1:bx2]
        bhsv = cv2.cvtColor(banner, cv2.COLOR_BGR2HSV)
        b_size = float(max(1, bhsv.shape[0] * bhsv.shape[1]))
        lower_y = max(0, int(round(h * 0.09)) - by1)
        lower_hsv = bhsv[lower_y:, :] if lower_y < bhsv.shape[0] else bhsv
        lower_size = float(max(1, lower_hsv.shape[0] * lower_hsv.shape[1]))

        keycap_mask = cv2.inRange(
            bhsv, np.array((0, 0, 220), np.uint8), np.array((180, 45, 255), np.uint8)
        )
        keycap_frac = float(np.count_nonzero(keycap_mask)) / b_size

        prompt_masks: dict[str, tuple[np.ndarray, np.ndarray]] = {
            "make_honey": (
                cv2.inRange(bhsv, np.array((15, 110, 165), np.uint8), np.array((38, 255, 255), np.uint8)),
                cv2.inRange(lower_hsv, np.array((15, 110, 165), np.uint8), np.array((38, 255, 255), np.uint8)),
            ),
            "claim_hive": (
                cv2.inRange(bhsv, np.array((40, 100, 145), np.uint8), np.array((82, 255, 255), np.uint8)),
                cv2.inRange(lower_hsv, np.array((40, 100, 145), np.uint8), np.array((82, 255, 255), np.uint8)),
            ),
            "cannon": (
                cv2.bitwise_or(
                    cv2.inRange(bhsv, np.array((0, 120, 150), np.uint8), np.array((12, 255, 255), np.uint8)),
                    cv2.inRange(bhsv, np.array((168, 120, 150), np.uint8), np.array((180, 255, 255), np.uint8)),
                ),
                cv2.bitwise_or(
                    cv2.inRange(lower_hsv, np.array((0, 120, 150), np.uint8), np.array((12, 255, 255), np.uint8)),
                    cv2.inRange(lower_hsv, np.array((168, 120, 150), np.uint8), np.array((180, 255, 255), np.uint8)),
                ),
            ),
            "shop": (
                cv2.inRange(bhsv, np.array((95, 110, 150), np.uint8), np.array((130, 255, 255), np.uint8)),
                cv2.inRange(lower_hsv, np.array((95, 110, 150), np.uint8), np.array((130, 255, 255), np.uint8)),
            ),
        }

        best_kind = "none"
        best_frac = 0.0
        best_lower_frac = 0.0
        for kind, (mask, lmask) in prompt_masks.items():
            frac = float(np.count_nonzero(mask)) / b_size
            lfrac = float(np.count_nonzero(lmask)) / lower_size
            if frac > best_frac:
                best_frac = frac
                best_lower_frac = lfrac
                best_kind = kind

        if (
            best_kind != "none"
            and 0.12 <= best_frac <= 0.85
            and 0.015 <= keycap_frac <= 0.45
            and best_lower_frac >= 0.05
        ):
            e_prompt_kind = best_kind
            e_prompt_visible = True

    # 2. Field turf & flower color density inside field_play_area
    fx1 = max(0, int(round(w * _FIELD_PLAY_AREA["x"])))
    fx2 = min(w, int(round(w * (_FIELD_PLAY_AREA["x"] + _FIELD_PLAY_AREA["w"]))))
    fy1 = max(0, int(round(h * _FIELD_PLAY_AREA["y"])))
    fy2 = min(h, int(round(h * (_FIELD_PLAY_AREA["y"] + _FIELD_PLAY_AREA["h"]))))
    if fx2 <= fx1 + 4 or fy2 <= fy1 + 4:
        return {
            "zone": "hive_hub" if e_prompt_visible else "unknown",
            "e_prompt_kind": e_prompt_kind,
            "e_prompt_visible": e_prompt_visible,
            "field_turf_score": 0.0,
            "flower_balance": {"left": 0.0, "right": 0.0, "top": 0.0, "bottom": 0.0},
        }

    field_roi = frame[fy1:fy2, fx1:fx2]
    fhsv = cv2.cvtColor(field_roi, cv2.COLOR_BGR2HSV)
    f_area = float(max(1, fhsv.shape[0] * fhsv.shape[1]))

    turf_mask = cv2.inRange(fhsv, np.array((34, 45, 50), np.uint8), np.array((88, 255, 255), np.uint8))
    blue_flw = cv2.inRange(fhsv, np.array((95, 70, 75), np.uint8), np.array((132, 255, 255), np.uint8))
    red_flw = cv2.bitwise_or(
        cv2.inRange(fhsv, np.array((0, 80, 80), np.uint8), np.array((12, 255, 255), np.uint8)),
        cv2.inRange(fhsv, np.array((168, 80, 80), np.uint8), np.array((180, 255, 255), np.uint8)),
    )
    yellow_flw = cv2.inRange(fhsv, np.array((18, 90, 110), np.uint8), np.array((34, 255, 255), np.uint8))
    white_flw = cv2.inRange(fhsv, np.array((0, 0, 195), np.uint8), np.array((180, 42, 255), np.uint8))
    flower_mask = cv2.bitwise_or(cv2.bitwise_or(blue_flw, red_flw), cv2.bitwise_or(yellow_flw, white_flw))

    turf_frac = float(np.count_nonzero(turf_mask)) / f_area
    flower_frac = float(np.count_nonzero(flower_mask)) / f_area

    pf_key = str(primary_field or "Pine Tree").strip().lower()
    if pf_key in _BLUE_FIELDS:
        primary_bonus = float(np.count_nonzero(blue_flw)) / f_area
    elif pf_key in _RED_FIELDS:
        primary_bonus = float(np.count_nonzero(red_flw)) / f_area
    else:
        primary_bonus = float(np.count_nonzero(cv2.bitwise_or(yellow_flw, white_flw))) / f_area

    field_turf_score = round(max(0.0, min(1.0, turf_frac * 2.0 + flower_frac * 1.5 + primary_bonus * 0.4)), 3)

    hub_wood = cv2.inRange(fhsv, np.array((10, 30, 80), np.uint8), np.array((26, 135, 215), np.uint8))
    hub_slate = cv2.inRange(fhsv, np.array((0, 0, 45), np.uint8), np.array((180, 42, 185), np.uint8))
    hub_frac = float(np.count_nonzero(cv2.bitwise_or(hub_wood, hub_slate))) / f_area

    if e_prompt_visible:
        zone = "hive_hub"
    elif field_turf_score >= 0.28:
        zone = "in_field"
    elif hub_frac >= 0.35:
        zone = "hive_hub"
    else:
        zone = "unknown"

    active_mask: np.ndarray | None
    if flower_frac >= 0.012:
        active_mask = flower_mask
    elif turf_frac >= 0.02:
        active_mask = turf_mask
    else:
        active_mask = None

    if active_mask is None:
        balance = {"left": 0.0, "right": 0.0, "top": 0.0, "bottom": 0.0}
    else:
        mh, mw = active_mask.shape[:2]
        mid_x = max(1, mw // 2)
        mid_y = max(1, mh // 2)
        left_raw = float(np.mean(active_mask[:, :mid_x] > 0))
        right_raw = float(np.mean(active_mask[:, mid_x:] > 0))
        top_raw = float(np.mean(active_mask[:mid_y, :] > 0))
        bottom_raw = float(np.mean(active_mask[mid_y:, :] > 0))
        lr_sum = left_raw + right_raw
        tb_sum = top_raw + bottom_raw
        balance = {
            "left": round(left_raw / lr_sum, 3) if lr_sum >= 0.005 else 0.0,
            "right": round(right_raw / lr_sum, 3) if lr_sum >= 0.005 else 0.0,
            "top": round(top_raw / tb_sum, 3) if tb_sum >= 0.005 else 0.0,
            "bottom": round(bottom_raw / tb_sum, 3) if tb_sum >= 0.005 else 0.0,
        }

    return {
        "zone": zone,
        "e_prompt_kind": e_prompt_kind,
        "e_prompt_visible": e_prompt_visible,
        "field_turf_score": field_turf_score,
        "flower_balance": balance,
        "screen_profile": compute_auto_screen_profile(w, h)["label"],
    }


def detect_sprinkler_state(
    frame: np.ndarray | None,
    sprinkler_slot: int = 1,
    configured_type: str = "auto",
) -> dict[str, Any]:
    """Detect hotbar sprinkler tier and active cyan/white water-mist droplet arc in field."""
    slot = max(1, min(7, int(sprinkler_slot)))
    cfg_type = str(configured_type or "auto").strip().lower()
    explicit_type = cfg_type if cfg_type in SPRINKLER_REQUIRED_COUNTS else ""

    if not _is_valid_color_frame(frame):
        resolved_type = explicit_type or "unknown"
        return {
            "detected_in_hotbar": False,
            "sprinkler_type": resolved_type,
            "required_count": SPRINKLER_REQUIRED_COUNTS.get(resolved_type, 1),
            "sprinkler_active_in_field": False,
            "slot": slot,
        }

    assert frame is not None
    h, w = frame.shape[:2]
    screen_prof = compute_auto_screen_profile(w, h)
    area_rel = max(1.0, float(screen_prof["area_scale"]) / 0.2025)
    min_mist_contour = max(8.0, 16.0 * area_rel)

    # 1. Inspect hotbar slot inside 0.25..0.75 x 0.89..0.99
    hx1 = max(0, int(round(w * _HOTBAR_ROI["x"])))
    hx2 = min(w, int(round(w * (_HOTBAR_ROI["x"] + _HOTBAR_ROI["w"]))))
    hy1 = max(0, int(round(h * _HOTBAR_ROI["y"])))
    hy2 = min(h, int(round(h * (_HOTBAR_ROI["y"] + _HOTBAR_ROI["h"]))))
    slot_count = 6 if slot <= 6 else 7
    detected_type = "unknown"
    if hx2 > hx1 + 14 and hy2 > hy1 + 6:
        slot_w = max(4, (hx2 - hx1 - 14) // slot_count)
        sx1 = min(hx2 - 2, hx1 + 7 + (slot - 1) * slot_w + 3)
        sx2 = min(hx2, hx1 + 7 + slot * slot_w - 4)
        sy1 = min(hy2 - 2, hy1 + 5)
        sy2 = max(sy1 + 1, hy2 - 5)
        if sx2 > sx1 + 2 and sy2 > sy1 + 2:
            tile = frame[sy1:sy2, sx1:sx2]
            thsv = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)
            t_area = float(max(1, thsv.shape[0] * thsv.shape[1]))
            tier_masks: dict[str, np.ndarray] = {
                "supreme": cv2.inRange(thsv, np.array((82, 95, 180), np.uint8), np.array((102, 255, 255), np.uint8)),
                "diamond": cv2.inRange(thsv, np.array((103, 110, 165), np.uint8), np.array((130, 255, 255), np.uint8)),
                "golden": cv2.inRange(thsv, np.array((18, 120, 165), np.uint8), np.array((36, 255, 255), np.uint8)),
                "silver": cv2.inRange(thsv, np.array((0, 0, 175), np.uint8), np.array((180, 38, 255), np.uint8)),
                "basic": cv2.inRange(thsv, np.array((5, 90, 120), np.uint8), np.array((17, 255, 240), np.uint8)),
            }
            best_tier = "unknown"
            best_frac = 0.0
            for tier_name, tmask in tier_masks.items():
                frac = float(np.count_nonzero(tmask)) / t_area
                if frac > best_frac:
                    best_frac = frac
                    best_tier = tier_name
            if best_frac >= 0.08:
                detected_type = best_tier

    detected_in_hotbar = detected_type != "unknown"
    resolved_type = explicit_type if explicit_type else detected_type
    required_count = SPRINKLER_REQUIRED_COUNTS.get(resolved_type, 1)

    # 2. Detect cyan/white water-mist droplet arc or bright sprinkler head in lower-middle play area
    fx1 = max(0, int(round(w * _FIELD_PLAY_AREA["x"])))
    fx2 = min(w, int(round(w * (_FIELD_PLAY_AREA["x"] + _FIELD_PLAY_AREA["w"]))))
    fy1_full = max(0, int(round(h * _FIELD_PLAY_AREA["y"])))
    fy2 = min(h, int(round(h * (_FIELD_PLAY_AREA["y"] + _FIELD_PLAY_AREA["h"]))))
    fy1 = min(fy2 - 1, fy1_full + int(round((fy2 - fy1_full) * 0.30)))
    sprinkler_active = False
    if fx2 > fx1 + 4 and fy2 > fy1 + 4:
        sub_hsv = cv2.cvtColor(frame[fy1:fy2, fx1:fx2], cv2.COLOR_BGR2HSV)
        s_area = float(max(1, sub_hsv.shape[0] * sub_hsv.shape[1]))
        # Restrict cyan hue to 82..99 (aqua water mist) so cobalt blue flowers/bubbles (~105..125) do not false-trigger.
        mist_cyan = cv2.inRange(
            sub_hsv, np.array((82, 35, 195), np.uint8), np.array((99, 205, 255), np.uint8)
        )
        mist_white = cv2.inRange(
            sub_hsv, np.array((0, 0, 225), np.uint8), np.array((180, 32, 255), np.uint8)
        )
        cyan_frac = float(np.count_nonzero(mist_cyan)) / s_area
        white_frac = float(np.count_nonzero(mist_white)) / s_area
        if cyan_frac >= 0.004 or (cyan_frac >= 0.0015 and white_frac >= 0.004):
            sprinkler_active = True
        else:
            contours, _ = cv2.findContours(mist_cyan, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            big_cyan = sum(1 for c in contours if float(cv2.contourArea(c)) >= min_mist_contour)
            if big_cyan >= 2:
                sprinkler_active = True

    return {
        "detected_in_hotbar": detected_in_hotbar,
        "sprinkler_type": resolved_type,
        "required_count": required_count,
        "sprinkler_active_in_field": sprinkler_active,
        "slot": slot,
    }


def normalize_return_mode(mode: Any) -> tuple[str, bool]:
    """Normalize convert_return_mode, coercing legacy 'reset' to safe 'cannon' (no-reset)."""
    raw = str(mode or "cannon").strip().lower()
    if raw == "walk":
        return "walk", False
    if raw == "reset":
        return "cannon", True
    return "cannon", False


def plan_field_travel_legs(
    hive_slot: int,
    target_field: str,
    effective_movespeed: float = 28.0,
) -> list[dict[str, Any]]:
    """Build structured Nacho-style set path legs from hive_slot (1..6) to target_field."""
    slot = max(1, min(6, int(hive_slot)))
    eff_spd = max(10.0, float(effective_movespeed))
    scale = 28.0 / eff_spd
    field_key = str(target_field or "Pine Tree").strip().lower()
    slug = field_key.replace(" ", "_")

    if field_key in _STARTER_GROUND_FIELDS:
        meta = _STARTER_GROUND_FIELDS[field_key]
        lateral_dir = str(meta["dir"])
        if lateral_dir == "d":
            lateral_sec = (float(meta["base_sec"]) + (slot - 1) * float(meta["slot_factor"])) * scale
        else:
            lateral_sec = (float(meta["base_sec"]) + (6 - slot) * float(meta["slot_factor"])) * scale
        entry_taps = [{"key": "Space", "ms": 75}] if meta["jump"] else []
        return [
            {
                "move_keys": ["w"],
                "duration_sec": round(0.65 * scale, 3),
                "tap_keys": [],
                "label": "step_off_hive_pad",
                "mode": "walk",
            },
            {
                "move_keys": [lateral_dir],
                "duration_sec": round(max(0.35, lateral_sec), 3),
                "tap_keys": [],
                "label": f"walk_to_{slug}_ramp",
                "mode": "walk",
            },
            {
                "move_keys": list(meta["entry"]),
                "duration_sec": round(float(meta["entry_sec"]) * scale, 3),
                "tap_keys": entry_taps,
                "label": f"enter_{slug}",
                "mode": "walk",
            },
        ]

    # Nacho-style 6-leg Red Cannon + Glider set path for mid/endgame fields (including Pine Tree).
    glide = _CANNON_GLIDE_FIELDS.get(field_key, _CANNON_GLIDE_FIELDS["pine tree"])
    cannon_walk_sec = (slot * 0.52 + 1.1) * scale
    cam_taps = [{"key": ".", "ms": 45}] if field_key in _EAST_FIELDS else []
    return [
        {
            "move_keys": ["w"],
            "duration_sec": round(0.55 * scale, 3),
            "tap_keys": [],
            "label": "step_off_hive_pad",
            "mode": "walk",
        },
        {
            "move_keys": ["d"],
            "duration_sec": round(cannon_walk_sec, 3),
            "tap_keys": [{"key": "Space", "ms": 80}],
            "label": "walk_to_red_cannon",
            "mode": "walk",
        },
        {
            "move_keys": ["w"],
            "duration_sec": round(0.35 * scale, 3),
            "tap_keys": cam_taps,
            "camera_taps": cam_taps,
            "label": "align_red_cannon_pad",
            "mode": "align",
        },
        {
            "move_keys": [],
            "duration_sec": round(float(glide["flight_wait"]), 3),
            "tap_keys": [{"key": "e", "ms": 90}],
            "label": f"fire_red_cannon_{slug}",
            "mode": "cannon",
        },
        {
            "move_keys": list(glide["glide_keys"]),
            "duration_sec": round(float(glide["glide_sec"]) * scale, 3),
            "tap_keys": [{"key": "Space", "ms": 70}, {"key": "Space", "ms": 70}],
            "label": f"glide_to_{slug}",
            "mode": "glide",
        },
        {
            "move_keys": [],
            "duration_sec": 0.45,
            "tap_keys": [{"key": "Space", "ms": 60}],
            "label": f"land_in_{slug}",
            "mode": "settle",
        },
    ]


def plan_return_to_hive_legs(
    target_field: str,
    hive_slot: int,
    mode: str = "cannon",
    effective_movespeed: float = 28.0,
) -> list[dict[str, Any]]:
    """Build strict no-reset return-to-hive legs (straight back -> align -> turn 180 -> cannon -> hive).

    CRITICAL: Never emits Escape/r/Return character reset in any mode, because resetting
    inside a field discards all collected pollen. Legacy mode='reset' is coerced to 'cannon'.
    """
    slot = max(1, min(6, int(hive_slot)))
    eff_spd = max(10.0, float(effective_movespeed))
    scale = 28.0 / eff_spd
    mode_norm, _coerced = normalize_return_mode(mode)
    field_key = str(target_field or "Pine Tree").strip().lower()
    slug = field_key.replace(" ", "_")

    base_south = 2.0 if field_key in _STARTER_GROUND_FIELDS else 3.2
    legs: list[dict[str, Any]] = [
        {
            "move_keys": ["s"],
            "duration_sec": round(base_south * scale, 3),
            "tap_keys": [],
            "label": f"walk_straight_back_from_{slug}",
            "mode": "walk",
        }
    ]
    if field_key in _WEST_FIELDS:
        legs.append(
            {
                "move_keys": ["d"],
                "duration_sec": round(2.1 * scale, 3),
                "tap_keys": [],
                "label": f"align_return_cannon_{slug}" if mode_norm == "cannon" else "return_east_to_hive_row",
                "mode": "align",
            }
        )
    elif field_key in _EAST_FIELDS:
        legs.append(
            {
                "move_keys": ["a"],
                "duration_sec": round(2.1 * scale, 3),
                "tap_keys": [],
                "label": f"align_return_cannon_{slug}" if mode_norm == "cannon" else "return_west_to_hive_row",
                "mode": "align",
            }
        )
    else:
        legs.append(
            {
                "move_keys": ["s"],
                "duration_sec": round(0.8 * scale, 3),
                "tap_keys": [],
                "label": f"align_return_cannon_{slug}" if mode_norm == "cannon" else "align_hive_row",
                "mode": "align",
            }
        )

    turn_180_taps = [{"key": ",", "ms": 45}, {"key": ",", "ms": 45}, {"key": ",", "ms": 45}, {"key": ",", "ms": 45}]
    legs.append(
        {
            "move_keys": [],
            "duration_sec": 0.45,
            "tap_keys": turn_180_taps,
            "label": "turn_around_180",
            "mode": "turn",
        }
    )

    if mode_norm == "cannon":
        legs.append(
            {
                "move_keys": [],
                "duration_sec": round(1.8 * scale, 3),
                "tap_keys": [
                    {"key": "e", "ms": 90},
                    {"key": "Space", "ms": 70},
                    {"key": "Space", "ms": 70},
                ],
                "label": "use_cannon_return_to_hive",
                "mode": "cannon",
            }
        )

    slot_shift = (3 - slot) * 0.45
    if slot_shift != 0.0:
        legs.append(
            {
                "move_keys": ["d" if slot_shift > 0 else "a"],
                "duration_sec": round(abs(slot_shift) * scale, 3),
                "tap_keys": [],
                "label": f"align_hive_slot_{slot}",
                "mode": "walk",
            }
        )
    legs.append(
        {
            "move_keys": ["a"],
            "duration_sec": round(0.55 * scale, 3),
            "tap_keys": [],
            "label": "scan_hive_pad_left",
            "mode": "walk",
        }
    )
    legs.append(
        {
            "move_keys": ["d"],
            "duration_sec": round(1.1 * scale, 3),
            "tap_keys": [],
            "label": "scan_hive_pad_right",
            "mode": "walk",
        }
    )
    return legs


def plan_auto_buy_treats(
    amount: Any,
    walk_from_hive: bool = True,
    feed_after: bool = False,
    treat_name: str = "Treat",
    hive_slot: int = 1,
    effective_movespeed: float = 28.0,
) -> dict[str, Any]:
    """Build a custom Auto-Buy Treats plan supporting shorthand inputs up to 1,000T (1Qa)."""
    treat_clean = str(treat_name or "Treat").strip() or "Treat"
    slot = max(1, min(6, int(hive_slot)))
    eff_spd = max(10.0, float(effective_movespeed))
    scale = 28.0 / eff_spd

    try:
        qty = parse_shorthand_amount(amount, min_value=MIN_AUTO_BUY_AMOUNT, max_value=MAX_AUTO_BUY_AMOUNT)
    except ValueError as exc:
        return {
            "ok": False,
            "error": str(exc),
            "treat_name": treat_clean,
            "amount": 0,
            "amount_formatted": "0",
            "walk_from_hive": bool(walk_from_hive),
            "feed_after": bool(feed_after),
            "total_honey_cost": 0,
            "travel_legs": [],
            "click_actions": [],
            "tap_keys": [],
            "feed_plan": None,
            "steps": [],
        }

    qty_fmt = format_shorthand_amount(qty)
    unit_cost = 10_000 if treat_clean.lower() == "treat" else 0
    total_honey_cost = qty * unit_cost

    travel_legs: list[dict[str, Any]] = []
    if walk_from_hive:
        travel_legs = [
            {
                "move_keys": ["w"],
                "duration_sec": round(0.65 * scale, 3),
                "tap_keys": [],
                "label": "step_off_hive_for_treats",
                "mode": "walk",
            },
            {
                "move_keys": ["d"],
                "duration_sec": round((slot * 0.45 + 1.8) * scale, 3),
                "tap_keys": [],
                "label": "walk_to_treat_dispenser",
                "mode": "walk",
            },
            {
                "move_keys": ["w"],
                "duration_sec": round(1.25 * scale, 3),
                "tap_keys": [{"key": "e", "ms": 80}],
                "label": "open_treat_dispenser",
                "mode": "walk",
            },
        ]

    qty_box_click = {"nx": 0.50, "ny": 0.52, "button": "left", "count": 1}
    buy_btn_click = {"nx": 0.50, "ny": 0.62, "button": "left", "count": 1}
    click_actions = [qty_box_click, buy_btn_click]

    digit_taps = [{"key": ch, "ms": 50} for ch in str(qty)]
    tap_keys = list(digit_taps) + [{"key": "Escape", "ms": 60}]

    feed_plan = plan_auto_feed(treat_clean, min(10_000, qty), grid_view=True) if feed_after else None

    steps: list[dict[str, Any]] = []
    if walk_from_hive:
        steps.append(
            {
                "step": "travel_to_treat_shop",
                "legs": travel_legs,
                "description": f"Walk from hive slot {slot} to Treat Dispenser and press E.",
            }
        )
    else:
        steps.append(
            {
                "step": "open_treat_menu",
                "tap_keys": [{"key": "e", "ms": 80}],
                "description": "Interact with Treat Dispenser already in front of player.",
            }
        )
    steps.extend(
        [
            {
                "step": "focus_quantity_input",
                "click": dict(qty_box_click),
                "description": "Click Treat quantity input field.",
            },
            {
                "step": "type_amount",
                "amount": qty,
                "amount_formatted": qty_fmt,
                "tap_keys": digit_taps,
                "description": f"Type custom quantity '{qty}' ({qty_fmt}).",
            },
            {
                "step": "click_buy",
                "click": dict(buy_btn_click),
                "total_honey_cost": total_honey_cost,
                "description": f"Click Buy ({total_honey_cost:,} honey).",
            },
            {
                "step": "close_shop",
                "tap_keys": [{"key": "Escape", "ms": 60}],
                "description": "Close Treat Dispenser menu via Escape.",
            },
        ]
    )
    if feed_plan is not None:
        steps.append(
            {
                "step": "feed_after_buy",
                "feed_plan": feed_plan,
                "description": f"Feed purchased {treat_clean} via Auto Feed Bee plan.",
            }
        )

    return {
        "ok": True,
        "treat_name": treat_clean,
        "amount": qty,
        "amount_formatted": qty_fmt,
        "walk_from_hive": bool(walk_from_hive),
        "feed_after": bool(feed_after),
        "total_honey_cost": total_honey_cost,
        "travel_legs": travel_legs,
        "click_actions": click_actions,
        "tap_keys": tap_keys,
        "feed_plan": feed_plan,
        "steps": steps,
    }


class MacroCycleController:
    """6-stage screen-aware Revolution Macro loop: orient -> travel -> sprinkler -> gather -> return -> make_honey."""

    def __init__(self, ai_gather: AIGatherController) -> None:
        self.ai_gather = ai_gather
        self.hive_slot: int = 1
        self.convert_return_mode: str = "cannon"
        self.gather_secs: int = 5
        self.gather_mins: int = 1
        self.sprinkler_type: str = "auto"
        self.left_click_mode: str = "hold_reengage"

        self.auto_buy_treats_enabled: bool = False
        self.auto_buy_treats_amount: int = 1000
        self.auto_buy_treats_walk: bool = True
        self.auto_buy_treats_feed_after: bool = False

        self.phase: str = "idle"
        self._prev_state: str = "idle"
        self._paused_at: float | None = None
        self._claim_hive_attempted: bool = False
        self._route_checked_in_orient: bool = False
        self.pending_logs: list[str] = []
        self.last_location: dict[str, Any] = detect_screen_location(None)
        self.last_sprinkler_state: dict[str, Any] = detect_sprinkler_state(None)
        self.last_buy_treats_plan: dict[str, Any] | None = None

        self._active_legs: list[dict[str, Any]] = []
        self._leg_index: int = 0
        self._leg_started_at: float = 0.0
        self._leg_taps_sent: bool = False
        self._travel_started_at: float = 0.0
        self._in_field_confirm: int = 0

        self._sprinkler_target_count: int = 1
        self._sprinkler_placed_count: int = 0
        self._sprinkler_last_tap_at: float = -1e9
        self._sprinkler_last_check_at: float = 0.0

        self._gather_started_at: float = 0.0
        self._gather_elapsed_sec: float = 0.0
        self._make_honey_started_at: float = 0.0
        self._empty_bag_at: float | None = None
        self._make_honey_e_sent: bool = False

        self._queued_buy_treats: dict[str, Any] | None = None
        self._active_buy_plan: dict[str, Any] | None = None
        self._buy_stage: str = "idle"
        self._buy_interact_at: float = 0.0
        self._last_auto_buy_at: float = -1e9

    def record_log(self, msg: str) -> None:
        text = str(msg or "").strip()
        if not text:
            return
        self.pending_logs.append(text)
        if len(self.pending_logs) > 64:
            self.pending_logs = self.pending_logs[-64:]

    def pop_pending_logs(self) -> list[str]:
        if not self.pending_logs:
            return []
        out = list(self.pending_logs)
        self.pending_logs.clear()
        return out

    def update_from_config(self, cfg: Mapping[str, Any]) -> None:
        if not isinstance(cfg, Mapping):
            return
        automation = cfg.get("automation") if isinstance(cfg.get("automation"), Mapping) else {}
        gp = cfg.get("gameplay") if isinstance(cfg.get("gameplay"), Mapping) else {}
        tools = gp.get("tools") if isinstance(gp.get("tools"), Mapping) else {}

        if "hive_slot" in automation:
            try:
                self.hive_slot = max(1, min(6, int(automation["hive_slot"])))
            except (TypeError, ValueError):
                self.hive_slot = 1
        if "convert_return_mode" in automation:
            rm, coerced = normalize_return_mode(automation["convert_return_mode"])
            self.convert_return_mode = rm
            if coerced:
                self.record_log(
                    "[no-reset-guard] Coerced legacy convert_return_mode='reset' to 'cannon' (never resets in field)."
                )
        if "gather_secs" in automation and automation["gather_secs"] is not None:
            try:
                self.gather_secs = max(1, min(86400, int(automation["gather_secs"])))
            except (TypeError, ValueError):
                self.gather_secs = 5
            self.gather_mins = max(1, int(round(self.gather_secs / 60.0)))
        elif "gather_time_sec" in automation and automation["gather_time_sec"] is not None:
            try:
                self.gather_secs = max(1, min(86400, int(automation["gather_time_sec"])))
            except (TypeError, ValueError):
                self.gather_secs = 5
            self.gather_mins = max(1, int(round(self.gather_secs / 60.0)))
        elif "gather_mins" in automation and automation["gather_mins"] is not None:
            try:
                mins = int(automation["gather_mins"])
            except (TypeError, ValueError):
                mins = 0
            if mins > 0:
                self.gather_secs = max(1, min(86400, mins * 60))
                self.gather_mins = max(1, min(60, mins))
        if "sprinkler_type" in automation:
            st = str(automation["sprinkler_type"] or "auto").strip().lower()
            self.sprinkler_type = st if st in ("auto", *SPRINKLER_REQUIRED_COUNTS) else "auto"
        if "left_click_mode" in automation:
            lm = str(automation["left_click_mode"] or "hold_reengage").strip().lower()
            self.left_click_mode = lm if lm in ("hold_reengage", "rapid_click", "off") else "hold_reengage"

        if "auto_buy_treats_enabled" in tools:
            self.auto_buy_treats_enabled = bool(tools["auto_buy_treats_enabled"])
        if "auto_buy_treats_amount" in tools:
            try:
                self.auto_buy_treats_amount = parse_shorthand_amount(
                    tools["auto_buy_treats_amount"],
                    min_value=MIN_AUTO_BUY_AMOUNT,
                    max_value=MAX_AUTO_BUY_AMOUNT,
                )
            except ValueError:
                self.auto_buy_treats_amount = 1000
        if "auto_buy_treats_walk" in tools:
            self.auto_buy_treats_walk = bool(tools["auto_buy_treats_walk"])
        if "auto_buy_treats_feed_after" in tools:
            self.auto_buy_treats_feed_after = bool(tools["auto_buy_treats_feed_after"])

    def _hard_reset_cycle(self) -> None:
        self.phase = "idle"
        self._paused_at = None
        self._claim_hive_attempted = False
        self._route_checked_in_orient = False
        self._active_legs = []
        self._leg_index = 0
        self._leg_taps_sent = False
        self._in_field_confirm = 0
        self._gather_elapsed_sec = 0.0
        self._empty_bag_at = None
        self._make_honey_e_sent = False
        self._active_buy_plan = None
        self._buy_stage = "idle"

    def notify_state(self, state: str, *, now: float | None = None) -> None:
        ts = time.monotonic() if now is None else float(now)
        norm = str(state or "idle").strip().lower()
        if norm in ("idle", "emergency_stopped", "stopped"):
            self._hard_reset_cycle()
        elif norm in ("paused", "paused_focus_loss"):
            # Suspend in-place so Alt-Tab / temporary pause does not restart calibration.
            if self._paused_at is None:
                self._paused_at = ts
        elif norm == "running":
            if self._prev_state in ("paused", "paused_focus_loss") and self._paused_at is not None:
                pause_dur = max(0.0, ts - self._paused_at)
                if self._leg_started_at > 0.0:
                    self._leg_started_at += pause_dur
                if self._travel_started_at > 0.0:
                    self._travel_started_at += pause_dur
                if self._gather_started_at > 0.0:
                    self._gather_started_at += pause_dur
                if self._make_honey_started_at > 0.0:
                    self._make_honey_started_at += pause_dur
                if self._empty_bag_at is not None:
                    self._empty_bag_at += pause_dur
                if self._sprinkler_last_check_at > 0.0:
                    self._sprinkler_last_check_at += pause_dur
                if self._sprinkler_last_tap_at > -1e8:
                    self._sprinkler_last_tap_at += pause_dur
                if self._buy_interact_at > 0.0:
                    self._buy_interact_at += pause_dur
                self._paused_at = None
                if self.phase == "idle":
                    self.phase = "orient"
            elif self._prev_state != "running" or self.phase == "idle":
                self._claim_hive_attempted = False
                self._route_checked_in_orient = False
                self.phase = "orient"
        self._prev_state = norm

    def queue_buy_treats(self, plan: dict[str, Any]) -> None:
        self._queued_buy_treats = copy.deepcopy(plan)
        self.last_buy_treats_plan = copy.deepcopy(plan)

    def _enter_travel(self, primary_field: str, effective_movespeed: float, ts: float) -> None:
        self.phase = "travel_to_field"
        self._active_legs = plan_field_travel_legs(self.hive_slot, primary_field, effective_movespeed)
        self._leg_index = 0
        self._leg_started_at = ts
        self._travel_started_at = ts
        self._leg_taps_sent = False
        self._in_field_confirm = 0

    def _enter_place_sprinkler(self, spr: Mapping[str, Any], ts: float) -> None:
        self.phase = "place_sprinkler"
        self._sprinkler_target_count = max(1, min(4, int(spr.get("required_count", 1))))
        self._sprinkler_placed_count = 0
        self._sprinkler_last_tap_at = -1e9
        self._sprinkler_last_check_at = ts
        self.ai_gather.reset_drift()

    def _enter_gather(self, ts: float) -> None:
        self.phase = "gather"
        self._gather_started_at = ts
        self._gather_elapsed_sec = 0.0
        self._sprinkler_last_check_at = ts
        self.ai_gather.sprinkler_placed = True

    def _enter_return(self, primary_field: str, effective_movespeed: float, ts: float) -> None:
        self.phase = "return_to_hive"
        self._active_legs = plan_return_to_hive_legs(
            primary_field, self.hive_slot, mode=self.convert_return_mode, effective_movespeed=effective_movespeed
        )
        self._leg_index = 0
        self._leg_started_at = ts
        self._leg_taps_sent = False

    def _enter_make_honey(self, ts: float) -> None:
        self.phase = "make_honey"
        self._make_honey_started_at = ts
        self._empty_bag_at = None
        self._make_honey_e_sent = False

    def _enter_buy_treats(self, effective_movespeed: float, ts: float) -> None:
        if self._queued_buy_treats is not None:
            plan = self._queued_buy_treats
            self._queued_buy_treats = None
        else:
            plan = plan_auto_buy_treats(
                self.auto_buy_treats_amount,
                walk_from_hive=self.auto_buy_treats_walk,
                feed_after=self.auto_buy_treats_feed_after,
                hive_slot=self.hive_slot,
                effective_movespeed=effective_movespeed,
            )
        self._active_buy_plan = plan
        self.last_buy_treats_plan = copy.deepcopy(plan)
        self.phase = "buy_treats"
        legs = list(plan.get("travel_legs") or ())
        if legs:
            self._active_legs = legs
            self._leg_index = 0
            self._leg_started_at = ts
            self._leg_taps_sent = False
            self._buy_stage = "travel"
        else:
            self._active_legs = []
            self._buy_stage = "interact"

    def _advance_leg(self, ts: float) -> tuple[list[str], list[dict[str, Any]], str, bool]:
        if self._leg_index >= len(self._active_legs):
            return [], [], "", True
        leg = self._active_legs[self._leg_index]
        tap_keys: list[dict[str, Any]] = []
        if not self._leg_taps_sent:
            tap_keys = [dict(t) for t in (leg.get("tap_keys") or ())]
            self._leg_taps_sent = True
        move_keys = list(leg.get("move_keys") or ())
        label = str(leg.get("label", "leg"))
        if (ts - self._leg_started_at) >= float(leg.get("duration_sec", 0.0)):
            self._leg_index += 1
            self._leg_started_at = ts
            self._leg_taps_sent = False
        done = self._leg_index >= len(self._active_legs)
        return move_keys, tap_keys, label, done

    def _base_guidance(
        self,
        *,
        action_step: str,
        move_keys: list[str],
        tap_keys: list[dict[str, Any]],
        bag_fill_pct: float,
        base_movespeed: float,
        effective_movespeed: float,
        click_actions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        spd_scale = max(0.35, min(2.0, float(base_movespeed) / max(10.0, float(effective_movespeed))))
        if self.ai_gather.eco_mode:
            spd_scale = round(min(2.0, spd_scale * 1.15), 4)
        return {
            "mode": self.ai_gather.mode,
            "hive_color": self.ai_gather.hive_color,
            "locked_label": "",
            "locked_target": None,
            "action_step": action_step,
            "move_keys": move_keys,
            "tap_keys": tap_keys,
            "speed_scale": round(spd_scale, 4),
            "bag_fill_pct": round(max(0.0, min(100.0, float(bag_fill_pct))), 1),
            "drift_x": round(self.ai_gather.drift_x, 2),
            "drift_y": round(self.ai_gather.drift_y, 2),
            "macro_phase": self.phase,
            "player_zone": str(self.last_location.get("zone", "unknown")),
            "sprinkler_detected": bool(self.last_sprinkler_state.get("detected_in_hotbar", False)),
            "suppress_gather_click": self.phase in _SUPPRESS_CLICK_PHASES,
            "click_actions": list(click_actions or ()),
        }

    def step(
        self,
        frame: np.ndarray | None,
        detections: Sequence[Any],
        *,
        state: str = "idle",
        bag_fill_pct: float = 0.0,
        base_movespeed: float = 28.0,
        effective_movespeed: float = 28.0,
        primary_field: str = "Pine Tree",
        bee_count: int = 45,
        now: float | None = None,
        precomputed_location: dict[str, Any] | None = None,
        precomputed_sprinkler: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        ts = time.monotonic() if now is None else float(now)
        norm_state = str(state or "idle").strip().lower()
        bag_pct = max(0.0, min(100.0, float(bag_fill_pct)))

        self.last_location = (
            dict(precomputed_location)
            if precomputed_location is not None
            else detect_screen_location(frame, primary_field=primary_field)
        )
        self.last_sprinkler_state = (
            dict(precomputed_sprinkler)
            if precomputed_sprinkler is not None
            else detect_sprinkler_state(frame, self.ai_gather.sprinkler_slot, self.sprinkler_type)
        )
        zone = str(self.last_location.get("zone", "unknown"))
        e_kind = str(self.last_location.get("e_prompt_kind", "none"))

        self.notify_state(norm_state, now=ts)
        self.ai_gather.notify_state(norm_state)

        if norm_state != "running":
            guidance = self.ai_gather.step(
                detections,
                state=norm_state,
                bag_fill_pct=bag_pct,
                base_movespeed=base_movespeed,
                effective_movespeed=effective_movespeed,
                now=ts,
            )
            guidance["macro_phase"] = self.phase if norm_state in ("paused", "paused_focus_loss") else "idle"
            guidance["player_zone"] = zone
            guidance["sprinkler_detected"] = bool(self.last_sprinkler_state.get("detected_in_hotbar", False))
            guidance["suppress_gather_click"] = norm_state in ("paused", "paused_focus_loss")
            guidance["click_actions"] = []
            self.ai_gather.last_guidance = guidance
            return guidance

        # Stage 1: Orient immediately on running start (one-shot route & hive-claim checks).
        active_field = str(primary_field or "Pine Tree")
        if self.phase == "orient":
            if not self._route_checked_in_orient:
                self._route_checked_in_orient = True
                route_chk = plan_field_route("Hive", active_field, int(bee_count))
                if not route_chk.get("reachable", True):
                    fallback_field = "Blue Flower"
                    self.record_log(
                        f"[route-guard] Field '{active_field}' requires more bees than {bee_count}; routing to '{fallback_field}'."
                    )
                    active_field = fallback_field
            if e_kind == "claim_hive" and not self._claim_hive_attempted:
                self._claim_hive_attempted = True
                guidance = self._base_guidance(
                    action_step="macro_orient:claim_hive",
                    move_keys=[],
                    tap_keys=[{"key": "e", "ms": 80}],
                    bag_fill_pct=bag_pct,
                    base_movespeed=base_movespeed,
                    effective_movespeed=effective_movespeed,
                )
                self.ai_gather.last_guidance = guidance
                return guidance
            if self._queued_buy_treats is not None:
                self._enter_buy_treats(effective_movespeed, ts)
            elif zone == "in_field" and bag_pct < float(self.ai_gather.backpack_convert_pct):
                if self.ai_gather.auto_sprinkler:
                    self._enter_place_sprinkler(self.last_sprinkler_state, ts)
                else:
                    self._enter_gather(ts)
            elif bag_pct >= float(self.ai_gather.backpack_convert_pct) and zone == "hive_hub":
                self._enter_make_honey(ts)
            elif zone == "hive_hub":
                self._enter_travel(active_field, effective_movespeed, ts)
            else:
                # Unknown/synthetic frame fallback so headless tests gather without stalling in travel.
                if self.ai_gather.auto_sprinkler:
                    self._enter_place_sprinkler(self.last_sprinkler_state, ts)
                else:
                    self._enter_gather(ts)
        elif self._queued_buy_treats is not None and self.phase != "buy_treats":
            self._enter_buy_treats(effective_movespeed, ts)

        # Stage 2: Travel to field
        if self.phase == "travel_to_field":
            move_keys, tap_keys, leg_label, done = self._advance_leg(ts)
            field_key = active_field.strip().lower()
            min_launch = 0.8 if field_key in _STARTER_GROUND_FIELDS else 2.0
            if (ts - self._travel_started_at) >= min_launch and zone == "in_field":
                self._in_field_confirm += 1
            else:
                self._in_field_confirm = 0
            guidance = self._base_guidance(
                action_step=f"macro_travel:{leg_label or 'complete'}",
                move_keys=move_keys,
                tap_keys=tap_keys,
                bag_fill_pct=bag_pct,
                base_movespeed=base_movespeed,
                effective_movespeed=effective_movespeed,
            )
            if done or self._in_field_confirm >= 2:
                self.ai_gather.reset_drift()
                if self.ai_gather.auto_sprinkler:
                    self._enter_place_sprinkler(self.last_sprinkler_state, ts)
                else:
                    self._enter_gather(ts)
            self.ai_gather.last_guidance = guidance
            return guidance

        # Stage 3: Place sprinkler (1..4 spaced placements)
        if self.phase == "place_sprinkler":
            if not self.ai_gather.auto_sprinkler:
                self._enter_gather(ts)
            else:
                move_keys: list[str] = []
                tap_keys: list[dict[str, Any]] = []
                emit_phase = "place_sprinkler"
                if self._sprinkler_placed_count < self._sprinkler_target_count:
                    if self._sprinkler_placed_count == 0 or (ts - self._sprinkler_last_tap_at) >= 0.55:
                        tap_keys = [
                            {"key": "Space", "ms": 70},
                            {"key": str(self.ai_gather.sprinkler_slot), "ms": 60},
                        ]
                        self._sprinkler_placed_count += 1
                        self._sprinkler_last_tap_at = ts
                        action_step = (
                            f"macro_place_sprinkler:{self._sprinkler_placed_count}/{self._sprinkler_target_count}"
                        )
                    else:
                        shift_idx = (self._sprinkler_placed_count - 1) % len(_SPRINKLER_SHIFT_SEQUENCE)
                        move_keys = list(_SPRINKLER_SHIFT_SEQUENCE[shift_idx])
                        action_step = f"macro_place_sprinkler:shift_{self._sprinkler_placed_count}"
                else:
                    action_step = "macro_place_sprinkler:done"

                self.ai_gather.sprinkler_placed = True
                guidance = self._base_guidance(
                    action_step=action_step,
                    move_keys=move_keys,
                    tap_keys=tap_keys,
                    bag_fill_pct=bag_pct,
                    base_movespeed=base_movespeed,
                    effective_movespeed=effective_movespeed,
                )
                guidance["macro_phase"] = emit_phase
                if self._sprinkler_placed_count >= self._sprinkler_target_count:
                    self._enter_gather(ts)
                self.ai_gather.last_guidance = guidance
                return guidance

        # Stage 4: Gather (AI token seeking + border balance + 45s sprinkler check + convert trigger)
        if self.phase == "gather":
            self._gather_elapsed_sec = max(0.0, ts - self._gather_started_at)
            bag_trigger = self.ai_gather.auto_convert_bag and bag_pct >= float(self.ai_gather.backpack_convert_pct)
            time_trigger = self.ai_gather.auto_convert_bag and self._gather_elapsed_sec >= float(self.gather_secs)

            if bag_trigger or time_trigger:
                mc = self.ai_gather.hotbar_toys.get("micro_converter", {})
                mc_enabled = bool(mc.get("enabled", False))
                mc_cd = max(5.0, float(mc.get("interval_sec", 60)))
                mc_last = self.ai_gather._toy_last_used.get("micro_converter", -1e9)
                if mc_enabled and (ts - mc_last) >= mc_cd:
                    self.ai_gather._toy_last_used["micro_converter"] = ts
                    guidance = self._base_guidance(
                        action_step="macro_micro_convert",
                        move_keys=[],
                        tap_keys=[{"key": str(mc.get("slot", 3)), "ms": 60}],
                        bag_fill_pct=bag_pct,
                        base_movespeed=base_movespeed,
                        effective_movespeed=effective_movespeed,
                    )
                    if time_trigger and not bag_trigger:
                        self._gather_started_at = ts
                        self._gather_elapsed_sec = 0.0
                    self.ai_gather.last_guidance = guidance
                    return guidance

                self._enter_return(active_field, effective_movespeed, ts)
                guidance = self._base_guidance(
                    action_step="macro_return:start",
                    move_keys=[],
                    tap_keys=[],
                    bag_fill_pct=bag_pct,
                    base_movespeed=base_movespeed,
                    effective_movespeed=effective_movespeed,
                )
                self.ai_gather.last_guidance = guidance
                return guidance

            # Periodic 45s live-frame sprinkler check
            if self.ai_gather.auto_sprinkler and (ts - self._sprinkler_last_check_at) >= 45.0:
                self._sprinkler_last_check_at = ts
                if _is_valid_color_frame(frame) and not bool(
                    self.last_sprinkler_state.get("sprinkler_active_in_field", False)
                ):
                    self._enter_place_sprinkler(self.last_sprinkler_state, ts)
                    guidance = self._base_guidance(
                        action_step="macro_place_sprinkler:replace",
                        move_keys=[],
                        tap_keys=[],
                        bag_fill_pct=bag_pct,
                        base_movespeed=base_movespeed,
                        effective_movespeed=effective_movespeed,
                    )
                    self.ai_gather.last_guidance = guidance
                    return guidance

            # Keep sprinkler_placed=True so AIGatherController does not double-place
            prev_sp = self.ai_gather.sprinkler_placed
            self.ai_gather.sprinkler_placed = True
            guidance = self.ai_gather.step(
                detections,
                state="running",
                bag_fill_pct=bag_pct,
                base_movespeed=base_movespeed,
                effective_movespeed=effective_movespeed,
                now=ts,
            )
            self.ai_gather.sprinkler_placed = prev_sp or self.ai_gather.auto_sprinkler

            # Field-border flower containment nudge when unbalanced
            bal = self.last_location.get("flower_balance") or {}
            left_v = float(bal.get("left", 0.0))
            right_v = float(bal.get("right", 0.0))
            top_v = float(bal.get("top", 0.0))
            bottom_v = float(bal.get("bottom", 0.0))
            action_step = str(guidance.get("action_step", "ai_sweep"))
            if (
                zone == "in_field"
                and (left_v + right_v > 0.01 or top_v + bottom_v > 0.01)
                and not action_step.startswith("ai_dodge:")
            ):
                imb_x = right_v - left_v
                imb_y = bottom_v - top_v
                nudge_keys: list[str] = []
                if abs(imb_x) >= 0.30:
                    nudge_keys.append("d" if imb_x > 0 else "a")
                if abs(imb_y) >= 0.30:
                    nudge_keys.append("s" if imb_y > 0 else "w")
                if nudge_keys:
                    cur_keys = list(guidance.get("move_keys") or ())
                    pushing_barren = (
                        (imb_x >= 0.30 and "a" in cur_keys)
                        or (imb_x <= -0.30 and "d" in cur_keys)
                        or (imb_y >= 0.30 and "w" in cur_keys)
                        or (imb_y <= -0.30 and "s" in cur_keys)
                    )
                    if action_step in ("ai_sweep", "ai_ready") or not cur_keys or pushing_barren:
                        guidance["move_keys"] = nudge_keys
                        guidance["action_step"] = "macro_border_nudge"

            guidance["macro_phase"] = "gather"
            guidance["player_zone"] = zone
            guidance["sprinkler_detected"] = bool(self.last_sprinkler_state.get("detected_in_hotbar", False))
            guidance["suppress_gather_click"] = False
            guidance["click_actions"] = []
            self.ai_gather.last_guidance = guidance
            return guidance

        # Stage 5: Return to hive (strictly no-reset cannon/walk return)
        if self.phase == "return_to_hive":
            if e_kind == "make_honey":
                self._enter_make_honey(ts)
                guidance = self._base_guidance(
                    action_step="macro_make_honey:prompt_detected",
                    move_keys=[],
                    tap_keys=[],
                    bag_fill_pct=bag_pct,
                    base_movespeed=base_movespeed,
                    effective_movespeed=effective_movespeed,
                )
                self.ai_gather.last_guidance = guidance
                return guidance
            move_keys, tap_keys, leg_label, done = self._advance_leg(ts)
            guidance = self._base_guidance(
                action_step=f"macro_return:{leg_label or 'complete'}",
                move_keys=move_keys,
                tap_keys=tap_keys,
                bag_fill_pct=bag_pct,
                base_movespeed=base_movespeed,
                effective_movespeed=effective_movespeed,
            )
            if done:
                self._enter_make_honey(ts)
            self.ai_gather.last_guidance = guidance
            return guidance

        # Stage 6: Make Honey
        if self.phase == "make_honey":
            tap_keys = []
            if not self._make_honey_e_sent:
                tap_keys = [{"key": "e", "ms": 80}]
                self._make_honey_e_sent = True
            elapsed = max(0.0, ts - self._make_honey_started_at)
            action_step = "macro_make_honey:converting"
            if (bag_pct <= 2.0 and elapsed >= 6.0) or elapsed >= 90.0:
                if self._empty_bag_at is None:
                    self._empty_bag_at = ts
                linger = ts - self._empty_bag_at
                action_step = "macro_make_honey:linger"
                if linger >= 4.0:
                    should_buy = self._queued_buy_treats is not None or (
                        self.auto_buy_treats_enabled and (ts - self._last_auto_buy_at) >= 300.0
                    )
                    if should_buy:
                        self._enter_buy_treats(effective_movespeed, ts)
                    else:
                        self._enter_travel(active_field, effective_movespeed, ts)
            guidance = self._base_guidance(
                action_step=action_step,
                move_keys=[],
                tap_keys=tap_keys,
                bag_fill_pct=bag_pct,
                base_movespeed=base_movespeed,
                effective_movespeed=effective_movespeed,
            )
            # Keep emitted phase as make_honey on the linger completion tick
            if action_step == "macro_make_honey:linger" and self.phase != "make_honey":
                guidance["macro_phase"] = "make_honey"
                guidance["suppress_gather_click"] = True
            self.ai_gather.last_guidance = guidance
            return guidance

        # Optional Stage 7: Buy Treats (custom shorthand amount up to 1,000T / 1Qa)
        if self.phase == "buy_treats":
            plan = self._active_buy_plan or {}
            if self._buy_stage == "travel":
                move_keys, tap_keys, leg_label, done = self._advance_leg(ts)
                if done:
                    self._buy_stage = "interact"
                guidance = self._base_guidance(
                    action_step=f"macro_buy_treats:{leg_label or 'arrived'}",
                    move_keys=move_keys,
                    tap_keys=tap_keys,
                    bag_fill_pct=bag_pct,
                    base_movespeed=base_movespeed,
                    effective_movespeed=effective_movespeed,
                )
                self.ai_gather.last_guidance = guidance
                return guidance
            if self._buy_stage == "interact":
                self._last_auto_buy_at = ts
                self._buy_stage = "done"
                self._buy_interact_at = ts
                clicks = [dict(c) for c in (plan.get("click_actions") or ())]
                taps = [dict(t) for t in (plan.get("tap_keys") or ())]
                guidance = self._base_guidance(
                    action_step=f"macro_buy_treats:buy_{plan.get('amount', 0)}",
                    move_keys=[],
                    tap_keys=taps,
                    bag_fill_pct=bag_pct,
                    base_movespeed=base_movespeed,
                    effective_movespeed=effective_movespeed,
                    click_actions=clicks,
                )
                self.ai_gather.last_guidance = guidance
                return guidance

            guidance = self._base_guidance(
                action_step="macro_buy_treats:done",
                move_keys=[],
                tap_keys=[],
                bag_fill_pct=bag_pct,
                base_movespeed=base_movespeed,
                effective_movespeed=effective_movespeed,
            )
            if (ts - self._buy_interact_at) >= 0.5:
                self._active_buy_plan = None
                self._buy_stage = "idle"
                self._enter_travel(active_field, effective_movespeed, ts)
            self.ai_gather.last_guidance = guidance
            return guidance

        self._enter_gather(ts)
        guidance = self._base_guidance(
            action_step="macro_orient",
            move_keys=[],
            tap_keys=[],
            bag_fill_pct=bag_pct,
            base_movespeed=base_movespeed,
            effective_movespeed=effective_movespeed,
        )
        self.ai_gather.last_guidance = guidance
        return guidance

    def export_state(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "player_zone": str(self.last_location.get("zone", "unknown")),
            "e_prompt_kind": str(self.last_location.get("e_prompt_kind", "none")),
            "sprinkler_state": copy.deepcopy(self.last_sprinkler_state),
            "travel_leg_index": self._leg_index,
            "gather_elapsed_sec": round(self._gather_elapsed_sec, 2),
            "buy_treats_plan": copy.deepcopy(self.last_buy_treats_plan),
            "hive_slot": self.hive_slot,
            "convert_return_mode": self.convert_return_mode,
            "gather_secs": self.gather_secs,
            "gather_mins": self.gather_mins,
            "sprinkler_type": self.sprinkler_type,
            "left_click_mode": self.left_click_mode,
        }


# ---------------------------------------------------------------------------
# Stateful Gameplay Engine Orchestrator
# ---------------------------------------------------------------------------


class GameplayEngine:
    """Holds live BSS config, trackers, AI Gather controller, CV analyses, and action dispatch."""

    def __init__(
        self,
        config: Mapping[str, Any] | None = None,
        *,
        model_inspector: Callable[[], list[dict[str, Any]]] | None = None,
        preview_builder: Callable[[], str] | None = None,
        models: Sequence[dict[str, Any]] | None = None,
        cv_interval_sec: float = 0.25,
    ) -> None:
        self._model_inspector = model_inspector
        self._preview_builder = preview_builder
        self.models: list[dict[str, Any]] = list(models or ())
        self.cv_interval_sec = max(0.05, float(cv_interval_sec))
        self._last_cv_ts = 0.0

        self.active_preset = "blue_pine_meta"
        self.active_task = "gather"
        self.task_priority: list[str] = list(VALID_TASKS)
        self.primary_field = "Pine Tree"
        self.bee_count = 45
        self.effective_bee_count = 45
        self._hive_bee_confirm_streak = 0
        self.last_hive_state: dict[str, Any] = read_hive_screen_state(None, self.bee_count, self.primary_field)
        self.last_backpack_status: dict[str, Any] = read_backpack_status(None)
        self._vision_lost_active = False
        self._last_vision_lost_log_ts = -1e9
        self._pending_logs: list[str] = []

        self.pattern_name = "ai_gather"
        self.pattern_width = 5.0
        self.haste_compensation = True
        self.base_movespeed = 28.0
        self.effective_movespeed = 28.0
        self.disconnect_grace_sec = 90
        self.custom_pattern_dsl = ""
        self._preview_requested = False
        self.last_preview_frame = ""
        self.last_bag_fill_pct = 0.0

        self.planters = PlanterTracker()
        self.quests = QuestTracker()
        self.beesmas = BeesmasTracker()
        self.ai_gather = AIGatherController()
        self.macro_cycle = MacroCycleController(self.ai_gather)

        self.last_buffs: dict[str, Any] = detect_buff_bar(None, self.base_movespeed)
        self.last_ui_guards: dict[str, Any] = inspect_ui_guards(None, 0.0, self.disconnect_grace_sec)
        self._last_location: dict[str, Any] = detect_screen_location(None, self.primary_field)
        self._last_sprinkler: dict[str, Any] = detect_sprinkler_state(
            None, self.ai_gather.sprinkler_slot, self.macro_cycle.sprinkler_type
        )
        self.last_ai_guidance: dict[str, Any] = copy.deepcopy(self.ai_gather.last_guidance)
        self.last_vision_health: dict[str, Any] = build_vision_health()
        self._last_route_key: tuple[str, int] = (self.primary_field, self.bee_count)
        self.route_preview: dict[str, Any] = plan_field_route("Hive", self.primary_field, self.bee_count)
        self._last_pattern_key: tuple[str, float, float, float, bool] = (
            self.pattern_name,
            self.base_movespeed,
            self.effective_movespeed,
            self.pattern_width,
            self.haste_compensation,
        )
        self.pattern_preview: dict[str, Any] = compile_gather_pattern(
            self.pattern_name, self.base_movespeed, self.effective_movespeed, self.pattern_width, self.haste_compensation
        )
        self.tools_state: dict[str, Any] = {
            "auto_jelly": {"enabled": False, "target": "Mythic", "pause_on_hive_combo": True, "last_result": None},
            "auto_feed": {"enabled": False, "treat_name": "Treat", "amount": 50, "grid_view": True, "last_plan": None},
            "auto_buy_treats": {
                "enabled": False,
                "amount": 1000,
                "walk_from_hive": True,
                "feed_after": False,
                "last_plan": None,
            },
            "memory_match": {"enabled": True, "last_solution": None},
        }
        if config:
            self.update_from_config(config)

    def _record_log(self, msg: str) -> None:
        text = str(msg or "").strip()
        if not text:
            return
        self._pending_logs.append(text)
        if len(self._pending_logs) > 64:
            self._pending_logs = self._pending_logs[-64:]

    def pop_pending_logs(self) -> list[str]:
        out = list(self._pending_logs)
        self._pending_logs.clear()
        out.extend(self.macro_cycle.pop_pending_logs())
        return out

    def handle_vision_lost(
        self,
        reason: str,
        *,
        state: str = "idle",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Hold zero motion safely and emit rate-limited fallback logs when vision is lost."""
        ts = time.monotonic() if now is None else float(now)
        reason_clean = str(reason or "vision_lost").strip()
        if not self._vision_lost_active or (ts - self._last_vision_lost_log_ts) >= 5.0:
            self._record_log(f"[vision-fallback] Vision unavailable ({reason_clean}) — holding safe zero-motion.")
            self._last_vision_lost_log_ts = ts
        self._vision_lost_active = True
        self.last_backpack_status = {
            "fill_pct": self.last_bag_fill_pct,
            "is_full": False,
            "is_red_full_bar": False,
            "bar_detected": False,
            "vision_ok": False,
        }
        guidance = self.macro_cycle._base_guidance(
            action_step="macro_vision_lost",
            move_keys=[],
            tap_keys=[],
            bag_fill_pct=self.last_bag_fill_pct,
            base_movespeed=self.base_movespeed,
            effective_movespeed=self.effective_movespeed,
            click_actions=[],
        )
        guidance["suppress_gather_click"] = True
        guidance["vision_lost_reason"] = reason_clean
        guidance["state"] = str(state or "idle").strip().lower()
        self.last_ai_guidance = guidance
        self.ai_gather.last_guidance = guidance
        return guidance

    def set_state(self, state: str) -> None:
        self.ai_gather.notify_state(state)
        self.macro_cycle.notify_state(state)

    def set_vision_health(self, health: Mapping[str, Any]) -> None:
        if isinstance(health, Mapping):
            self.last_vision_health = dict(health)

    def set_preview_frame(self, data_uri: str) -> None:
        if isinstance(data_uri, str):
            self.last_preview_frame = data_uri

    def get_preview_frame(self) -> str:
        """Return the most recently captured preview frame data URI."""
        return self.last_preview_frame

    def consume_preview_request(self) -> bool:
        req = self._preview_requested
        self._preview_requested = False
        return req

    def update_from_config(self, cfg: Mapping[str, Any]) -> None:
        if not isinstance(cfg, Mapping):
            return
        presets = cfg.get("presets") if isinstance(cfg.get("presets"), Mapping) else {}
        automation = cfg.get("automation") if isinstance(cfg.get("automation"), Mapping) else {}
        safety = cfg.get("safety") if isinstance(cfg.get("safety"), Mapping) else {}
        gp = cfg.get("gameplay") if isinstance(cfg.get("gameplay"), Mapping) else {}

        active_p = str(presets.get("active", self.active_preset) or "blue_pine_meta")
        self.active_preset = active_p
        preset_meta = HIVE_PRESETS.get(active_p, {})

        self.primary_field = str(automation.get("field", preset_meta.get("field", self.primary_field)) or "Pine Tree")
        self.pattern_name = str(automation.get("pattern", preset_meta.get("pattern", self.pattern_name)) or "ai_gather")
        self.pattern_width = max(1.0, min(12.0, float(automation.get("pattern_width", preset_meta.get("pattern_width", 5.0)))))
        self.base_movespeed = max(10.0, float(automation.get("move_speed", preset_meta.get("move_speed", 28.0))))
        self.bee_count = max(0, min(50, int(automation.get("bee_count", preset_meta.get("bee_count", 45)))))
        self.effective_bee_count = self.bee_count
        self.haste_compensation = bool(automation.get("haste_compensation", True))
        self.custom_pattern_dsl = str(automation.get("custom_pattern_dsl", "") or "")
        self.disconnect_grace_sec = max(60, int(safety.get("disconnect_grace_sec", self.disconnect_grace_sec)))

        self.ai_gather.update_from_config(cfg)
        self.macro_cycle.update_from_config(cfg)
        self.task_priority = sanitize_task_priority(gp.get("task_priority"))
        if self.task_priority and self.active_task not in self.task_priority:
            self.active_task = self.task_priority[0]

        p_cfg = gp.get("planters") if isinstance(gp.get("planters"), Mapping) else {}
        if p_cfg:
            self.planters.max_slots = max(1, min(3, int(p_cfg.get("max_slots", self.planters.max_slots))))
            self.planters.allow_paper = bool(p_cfg.get("allow_paper", self.planters.allow_paper))
            self.planters.allow_ticket = bool(p_cfg.get("allow_ticket", self.planters.allow_ticket))
            lm = str(p_cfg.get("loot_mode", self.planters.loot_mode))
            if lm in PLANTER_LOOT_MODES:
                self.planters.loot_mode = lm
            np_list = p_cfg.get("nectar_priority")
            if isinstance(np_list, Sequence) and not isinstance(np_list, (str, bytes)):
                valid_np = [str(n) for n in np_list if str(n) in NECTAR_TYPES]
                if valid_np:
                    self.planters.nectar_priority = valid_np

        q_cfg = gp.get("quests") if isinstance(gp.get("quests"), Mapping) else {}
        if q_cfg:
            self.quests.strict_100_percent = bool(q_cfg.get("strict_100_percent", self.quests.strict_100_percent))
            self.quests.pause_on_sticker_prompt = bool(q_cfg.get("pause_on_sticker_prompt", self.quests.pause_on_sticker_prompt))
            if isinstance(q_cfg.get("skip_givers"), Sequence) and not isinstance(q_cfg.get("skip_givers"), (str, bytes)):
                self.quests.set_skip_givers(q_cfg["skip_givers"])

        b_cfg = gp.get("beesmas") if isinstance(gp.get("beesmas"), Mapping) else {}
        if b_cfg:
            ml = str(b_cfg.get("menu_layout_mode", self.beesmas.menu_layout_mode))
            if ml in MENU_LAYOUT_MODES:
                self.beesmas.menu_layout_mode = ml
            self.beesmas.pinned_quests_hud = bool(b_cfg.get("pinned_quests_hud", self.beesmas.pinned_quests_hud))
            self.beesmas.blooms_enabled = bool(b_cfg.get("blooms_enabled", self.beesmas.blooms_enabled))
            self.beesmas.auto_bloom_shaker = bool(b_cfg.get("auto_bloom_shaker", self.beesmas.auto_bloom_shaker))
            self.beesmas.shaker_slot = max(1, min(7, int(b_cfg.get("shaker_slot", self.beesmas.shaker_slot))))

        d_cfg = gp.get("dispensers") if isinstance(gp.get("dispensers"), Mapping) else {}
        if d_cfg:
            self.beesmas.bug_runs_enabled = bool(d_cfg.get("bug_runs", self.beesmas.bug_runs_enabled))

        t_cfg = gp.get("tools") if isinstance(gp.get("tools"), Mapping) else {}
        if t_cfg:
            self.tools_state["auto_jelly"]["enabled"] = bool(t_cfg.get("auto_jelly_enabled", False))
            self.tools_state["auto_jelly"]["target"] = str(t_cfg.get("auto_jelly_target", "Mythic"))
            self.tools_state["auto_jelly"]["pause_on_hive_combo"] = bool(t_cfg.get("auto_jelly_pause_on_combo", True))
            self.tools_state["auto_feed"]["enabled"] = bool(t_cfg.get("auto_feed_enabled", False))
            self.tools_state["auto_feed"]["treat_name"] = str(t_cfg.get("auto_feed_treat", "Treat"))
            self.tools_state["auto_feed"]["amount"] = max(1, min(10000, int(t_cfg.get("auto_feed_amount", 50))))
            self.tools_state["auto_feed"]["grid_view"] = bool(t_cfg.get("auto_feed_grid_view", True))
            self.tools_state["auto_buy_treats"]["enabled"] = bool(t_cfg.get("auto_buy_treats_enabled", False))
            try:
                buy_amt = parse_shorthand_amount(
                    t_cfg.get("auto_buy_treats_amount", 1000),
                    min_value=MIN_AUTO_BUY_AMOUNT,
                    max_value=MAX_AUTO_BUY_AMOUNT,
                )
            except ValueError:
                buy_amt = 1000
            self.tools_state["auto_buy_treats"]["amount"] = buy_amt
            self.tools_state["auto_buy_treats"]["walk_from_hive"] = bool(t_cfg.get("auto_buy_treats_walk", True))
            self.tools_state["auto_buy_treats"]["feed_after"] = bool(t_cfg.get("auto_buy_treats_feed_after", False))
            self.tools_state["memory_match"]["enabled"] = bool(t_cfg.get("memory_match_enabled", True))

        self.effective_movespeed = float(self.last_buffs.get("effective_movespeed", self.base_movespeed))
        route_key = (self.primary_field, self.effective_bee_count)
        if route_key != self._last_route_key:
            self._last_route_key = route_key
            self.route_preview = plan_field_route("Hive", self.primary_field, self.effective_bee_count)
        pattern_key = (
            self.pattern_name,
            self.base_movespeed,
            self.effective_movespeed,
            self.pattern_width,
            self.haste_compensation,
        )
        if pattern_key != self._last_pattern_key:
            self._last_pattern_key = pattern_key
            self.pattern_preview = compile_gather_pattern(*pattern_key)

    def process_frame(
        self,
        frame: np.ndarray | None,
        *,
        detections: Sequence[Any] | None = None,
        state: str = "idle",
        force: bool = False,
        loading_sec: float = 0.0,
        now: float | None = None,
    ) -> None:
        ts = time.monotonic() if now is None else float(now)
        if frame is not None and self._vision_lost_active:
            self._vision_lost_active = False
            self._record_log("[vision-fallback] Vision restored — resuming frame analysis.")

        should_cv = force or self._last_cv_ts <= 0.0 or (ts - self._last_cv_ts) >= self.cv_interval_sec
        if should_cv:
            self._last_cv_ts = ts
            self.last_buffs = detect_buff_bar(frame, self.base_movespeed)
            new_eff = float(self.last_buffs["effective_movespeed"])
            if abs(new_eff - self.effective_movespeed) >= 0.01:
                self.effective_movespeed = new_eff
                self._last_pattern_key = (
                    self.pattern_name,
                    self.base_movespeed,
                    self.effective_movespeed,
                    self.pattern_width,
                    self.haste_compensation,
                )
                self.pattern_preview = compile_gather_pattern(*self._last_pattern_key)
            self.last_ui_guards = inspect_ui_guards(
                frame, loading_sec=loading_sec, disconnect_grace_sec=self.disconnect_grace_sec
            )
            self.last_backpack_status = read_backpack_status(
                frame, threshold_pct=float(self.ai_gather.backpack_convert_pct)
            )
            self.last_bag_fill_pct = float(self.last_backpack_status["fill_pct"])
            self._last_location = detect_screen_location(frame, primary_field=self.primary_field)
            self.last_hive_state = read_hive_screen_state(frame, self.bee_count, self.primary_field)
            if self.last_hive_state.get("hive_visible"):
                self._hive_bee_confirm_streak += 1
            else:
                self._hive_bee_confirm_streak = 0
            eff_bees, bee_reason = reconcile_bee_count(
                self.bee_count,
                int(self.last_hive_state.get("detected_bee_cells", 0)),
                str(self.last_hive_state.get("zone", "unknown")),
                self.primary_field,
                self._hive_bee_confirm_streak,
            )
            if eff_bees != self.effective_bee_count:
                self.effective_bee_count = eff_bees
                self._record_log(f"[hive-vision] Updated effective bee count ({bee_reason}).")
                self._last_route_key = (self.primary_field, self.effective_bee_count)
                self.route_preview = plan_field_route("Hive", self.primary_field, self.effective_bee_count)
            self._last_sprinkler = detect_sprinkler_state(
                frame, self.ai_gather.sprinkler_slot, self.macro_cycle.sprinkler_type
            )
            self.macro_cycle.last_location = dict(self._last_location)
            self.macro_cycle.last_sprinkler_state = dict(self._last_sprinkler)

        if detections is not None:
            self.last_ai_guidance = self.macro_cycle.step(
                frame,
                detections,
                state=state,
                bag_fill_pct=self.last_bag_fill_pct,
                base_movespeed=self.base_movespeed,
                effective_movespeed=self.effective_movespeed,
                primary_field=self.primary_field,
                bee_count=self.effective_bee_count,
                now=ts,
                precomputed_location=self._last_location,
                precomputed_sprinkler=self._last_sprinkler,
            )

    def handle_action(self, action: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        data = payload if isinstance(payload, Mapping) else {}

        if act == "capture_preview":
            self._preview_requested = True
            uri = ""
            if self._preview_builder is not None:
                uri = str(self._preview_builder() or "")
                if uri:
                    self.last_preview_frame = uri
                    self._preview_requested = False
            return {
                "ok": True,
                "action": act,
                "result": {
                    "preview_frame": uri or self.last_preview_frame,
                    "requested": bool(not uri),
                    "size_bytes": len(uri or self.last_preview_frame),
                },
            }

        if act == "plan_route":
            start = str(data.get("start", "Hive"))
            target = str(data.get("target_field", data.get("target", self.primary_field)))
            bees = int(data.get("bee_count", self.effective_bee_count))
            res = plan_field_route(start, target, bees)
            self.route_preview = res
            return {"ok": res["reachable"], "action": act, "result": res}

        if act == "compile_pattern":
            dsl = data.get("dsl") or data.get("source")
            if isinstance(dsl, str) and dsl.strip():
                res = compile_custom_dsl(dsl)
                if res["valid"]:
                    self.custom_pattern_dsl = dsl
                    self.pattern_preview = {
                        "name": "custom_dsl",
                        "valid": True,
                        "scale_factor": 1.0,
                        "total_duration_ms": sum(int(s.get("duration_ms", 0)) for s in res["steps"]),
                        "steps": res["steps"],
                    }
                return {"ok": res["valid"], "action": act, "result": res}
            name = str(data.get("name", self.pattern_name))
            width = float(data.get("pattern_width", self.pattern_width))
            base_spd = float(data.get("base_movespeed", self.base_movespeed))
            eff_spd = float(data.get("effective_movespeed", self.effective_movespeed))
            comp = bool(data.get("haste_compensation", self.haste_compensation))
            res = compile_gather_pattern(name, base_spd, eff_spd, width, comp)
            self.pattern_name = res["name"]
            self.pattern_width = res["pattern_width"]
            self.pattern_preview = res
            return {"ok": True, "action": act, "result": res}

        if act == "place_planter":
            res = self.planters.place_planter(
                int(data.get("slot", 0)),
                str(data.get("planter", "")),
                str(data.get("field", self.primary_field)),
                available=bool(data.get("available", True)),
                inventory_open_ok=bool(data.get("inventory_open_ok", True)),
                placed_at=(float(data["placed_at"]) if "placed_at" in data else None),
            )
            return {"ok": bool(res.get("ok")), "action": act, "result": res}

        if act == "harvest_planter":
            res = self.planters.harvest_planter(
                int(data.get("slot", 0)),
                now=(float(data["now"]) if "now" in data else None),
                force=bool(data.get("force", False)),
            )
            return {"ok": bool(res.get("ok")), "action": act, "result": res}

        if act == "claim_station":
            station_id = str(data.get("station_id", data.get("id", "")))
            res = self.beesmas.claim_station(station_id, now=(float(data["now"]) if "now" in data else None))
            return {"ok": bool(res.get("ok")), "action": act, "result": res}

        if act == "solve_memory_match":
            tiles = data.get("tiles")
            grid_raw = data.get("grid_shape", [4, 4])
            grid_shape = (int(grid_raw[0]), int(grid_raw[1])) if isinstance(grid_raw, (list, tuple)) and len(grid_raw) == 2 else (4, 4)
            if tiles is None:
                return {"ok": False, "action": act, "error": "tiles payload required for solve_memory_match"}
            res = solve_memory_match(tiles, grid_shape=grid_shape)
            self.tools_state["memory_match"]["last_solution"] = res
            return {"ok": True, "action": act, "result": res}

        if act == "inspect_models":
            if self._model_inspector is not None:
                self.models = list(self._model_inspector())
            return {"ok": True, "action": act, "result": list(self.models)}

        if act == "reset_timers":
            self.beesmas.reset_timers()
            return {"ok": True, "action": act, "result": {"reset": True}}

        if act == "check_auto_jelly":
            res = evaluate_auto_jelly(
                str(data.get("roll_result", "")),
                str(data.get("target", self.tools_state["auto_jelly"]["target"])),
                pause_on_hive_combo=bool(
                    data.get("pause_on_hive_combo", self.tools_state["auto_jelly"]["pause_on_hive_combo"])
                ),
                hive_combo_warning_detected=bool(data.get("hive_combo_warning_detected", False)),
            )
            self.tools_state["auto_jelly"]["last_result"] = res
            return {"ok": True, "action": act, "result": res}

        if act == "plan_auto_feed":
            res = plan_auto_feed(
                str(data.get("treat_name", self.tools_state["auto_feed"]["treat_name"])),
                int(data.get("amount", self.tools_state["auto_feed"]["amount"])),
                grid_view=bool(data.get("grid_view", self.tools_state["auto_feed"]["grid_view"])),
            )
            self.tools_state["auto_feed"]["last_plan"] = res
            return {"ok": True, "action": act, "result": res}

        if act in ("buy_treats", "plan_auto_buy_treats"):
            bt_state = self.tools_state["auto_buy_treats"]
            raw_amount = data.get("amount", bt_state["amount"])
            walk = bool(data.get("walk_from_hive", bt_state["walk_from_hive"]))
            feed_after = bool(data.get("feed_after", bt_state["feed_after"]))
            treat_name = str(data.get("treat_name", "Treat"))
            run_now = bool(data.get("run_now", False))
            res = plan_auto_buy_treats(
                raw_amount,
                walk_from_hive=walk,
                feed_after=feed_after,
                treat_name=treat_name,
                hive_slot=self.macro_cycle.hive_slot,
                effective_movespeed=self.effective_movespeed,
            )
            bt_state["last_plan"] = copy.deepcopy(res)
            self.macro_cycle.last_buy_treats_plan = copy.deepcopy(res)
            queued = False
            if res.get("ok") and run_now:
                self.macro_cycle.queue_buy_treats(res)
                queued = True
            out = dict(res)
            out["queued"] = queued
            return {"ok": bool(res.get("ok")), "action": act, "result": out}

        return {"ok": False, "action": act, "error": f"Unknown gameplay action '{action}'"}

    def snapshot(self, now: float | None = None) -> dict[str, Any]:
        snap: dict[str, Any] = {
            "active_preset": self.active_preset,
            "active_task": self.active_task,
            "task_priority": list(self.task_priority),
            "effective_movespeed": round(float(self.effective_movespeed), 2),
            "effective_bee_count": self.effective_bee_count,
            "backpack": copy.deepcopy(self.last_backpack_status),
            "hive_state": copy.deepcopy(self.last_hive_state),
            "buffs": copy.deepcopy(self.last_buffs),
            "planters": self.planters.export_state(now=now),
            "quests": self.quests.export_state(),
            "beesmas": self.beesmas.export_beesmas(now=now),
            "dispensers": self.beesmas.export_dispensers(now=now),
            "ui_guards": copy.deepcopy(self.last_ui_guards),
            "route_preview": copy.deepcopy(self.route_preview),
            "pattern_preview": copy.deepcopy(self.pattern_preview),
            "tools": copy.deepcopy(self.tools_state),
            "ai_guidance": copy.deepcopy(self.last_ai_guidance),
            "macro_cycle": self.macro_cycle.export_state(),
            "vision_health": copy.deepcopy(self.last_vision_health),
        }
        return snap

