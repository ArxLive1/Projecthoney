"""Self-contained Bee Swarm Simulator Phases 1–3 gameplay intelligence engine.

Credits: ARX
Zero `revmacro` runtime imports so PyInstaller builds stay minimal.
Operates purely on external frame arrays, config dictionaries, and pure state.
"""

from __future__ import annotations

import ast
import copy
import heapq
import math
import time
from typing import Any, Callable, Mapping, Sequence

import cv2
import numpy as np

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
        "pattern": "corner_x_snake",
        "pattern_width": 5,
        "move_speed": 31.0,
        "bee_count": 50,
        "star_passive": "pop_star",
        "priority_labels": [
            "token_link",
            "pollen_bubble",
            "ability_token",
            "bloom",
            "beesmas_snowflake",
            "rare_drop",
        ],
    },
    "red_scorch_precise": {
        "id": "red_scorch_precise",
        "name": "Red Hive — Scorch-Saw & Precise Meta",
        "hive_color": "red",
        "field": "Pepper",
        "pattern": "stationary",
        "pattern_width": 4,
        "move_speed": 33.0,
        "bee_count": 50,
        "star_passive": "scorching_star",
        "priority_labels": [
            "rare_drop",
            "token_link",
            "ability_token",
            "bloom",
            "beesmas_snowflake",
            "pollen_bubble",
        ],
    },
    "white_gummy_vector": {
        "id": "white_gummy_vector",
        "name": "White Hive — Gummyballer & Vector Meta",
        "hive_color": "white",
        "field": "Spider",
        "pattern": "super_cat",
        "pattern_width": 5,
        "move_speed": 32.0,
        "bee_count": 50,
        "star_passive": "gummy_star",
        "priority_labels": [
            "token_link",
            "rare_drop",
            "ability_token",
            "bloom",
            "beesmas_snowflake",
            "pollen_bubble",
        ],
    },
    "mixed_progression": {
        "id": "mixed_progression",
        "name": "Mixed Hive — All-Round Progression",
        "hive_color": "mixed",
        "field": "Mountain Top",
        "pattern": "e_lol",
        "pattern_width": 5,
        "move_speed": 28.0,
        "bee_count": 35,
        "star_passive": "none",
        "priority_labels": [
            "token_link",
            "ability_token",
            "rare_drop",
            "beesmas_snowflake",
            "pollen_bubble",
            "bloom",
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
    "bloom": 128.0,
    "rare_drop": 120.0,
    "beesmas_snowflake": 96.0,
    "ability_token": 90.0,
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

    # Haste: crisp silver-white badges (low saturation, high brightness)
    haste_mask = cv2.inRange(hsv, np.array((0, 0, 205), np.uint8), np.array((180, 35, 255), np.uint8))
    haste_stacks = _count_badge_blobs(haste_mask, min_area=24, max_count=10)

    # Bear Morph: warm tan-brown badge
    bear_mask = cv2.inRange(hsv, np.array((8, 120, 110), np.uint8), np.array((20, 255, 235), np.uint8))
    bear_morph = _has_badge_blob(bear_mask, min_area=28)

    # Oil: bright amber-gold badge
    oil_mask = cv2.inRange(hsv, np.array((21, 150, 150), np.uint8), np.array((34, 255, 255), np.uint8))
    oil = _has_badge_blob(oil_mask, min_area=28)

    # Super Smoothie: vivid magenta/pink badge
    smoothie_mask = cv2.inRange(hsv, np.array((148, 130, 150), np.uint8), np.array((172, 255, 255), np.uint8))
    super_smoothie = _has_badge_blob(smoothie_mask, min_area=28)

    # Star passive badge
    pop_mask = cv2.inRange(hsv, np.array((98, 150, 150), np.uint8), np.array((122, 255, 255), np.uint8))
    scorch_a = cv2.inRange(hsv, np.array((0, 150, 150), np.uint8), np.array((7, 255, 255), np.uint8))
    scorch_b = cv2.inRange(hsv, np.array((173, 150, 150), np.uint8), np.array((180, 255, 255), np.uint8))
    scorch_mask = cv2.bitwise_or(scorch_a, scorch_b)
    gummy_mask = cv2.inRange(hsv, np.array((126, 130, 150), np.uint8), np.array((146, 255, 255), np.uint8))

    if _has_badge_blob(pop_mask, min_area=28):
        star_passive = "pop_star"
    elif _has_badge_blob(scorch_mask, min_area=28):
        star_passive = "scorching_star"
    elif _has_badge_blob(gummy_mask, min_area=28):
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
# Stateful Gameplay Engine Orchestrator
# ---------------------------------------------------------------------------


class GameplayEngine:
    """Holds live BSS config, trackers, throttled CV analyses, and action dispatch."""

    def __init__(
        self,
        config: Mapping[str, Any] | None = None,
        *,
        model_inspector: Callable[[], list[dict[str, Any]]] | None = None,
        models: Sequence[dict[str, Any]] | None = None,
        cv_interval_sec: float = 0.25,
    ) -> None:
        self._model_inspector = model_inspector
        self.models: list[dict[str, Any]] = list(models or ())
        self.cv_interval_sec = max(0.05, float(cv_interval_sec))
        self._last_cv_ts = 0.0

        self.active_preset = "blue_pine_meta"
        self.active_task = "gather"
        self.task_priority: list[str] = list(VALID_TASKS)
        self.primary_field = "Pine Tree"
        self.bee_count = 45
        self.pattern_name = "corner_x_snake"
        self.pattern_width = 5.0
        self.haste_compensation = True
        self.base_movespeed = 28.0
        self.effective_movespeed = 28.0
        self.disconnect_grace_sec = 90
        self.custom_pattern_dsl = ""

        self.planters = PlanterTracker()
        self.quests = QuestTracker()
        self.beesmas = BeesmasTracker()

        self.last_buffs: dict[str, Any] = detect_buff_bar(None, self.base_movespeed)
        self.last_ui_guards: dict[str, Any] = inspect_ui_guards(None, 0.0, self.disconnect_grace_sec)
        self.route_preview: dict[str, Any] = plan_field_route("Hive", self.primary_field, self.bee_count)
        self.pattern_preview: dict[str, Any] = compile_gather_pattern(
            self.pattern_name, self.base_movespeed, self.effective_movespeed, self.pattern_width, self.haste_compensation
        )
        self.tools_state: dict[str, Any] = {
            "auto_jelly": {"enabled": False, "target": "Mythic", "pause_on_hive_combo": True, "last_result": None},
            "auto_feed": {"enabled": False, "treat_name": "Treat", "amount": 50, "grid_view": True, "last_plan": None},
            "memory_match": {"enabled": True, "last_solution": None},
        }
        if config:
            self.update_from_config(config)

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
        self.pattern_name = str(automation.get("pattern", preset_meta.get("pattern", self.pattern_name)) or "e_lol")
        self.pattern_width = max(1.0, min(12.0, float(automation.get("pattern_width", preset_meta.get("pattern_width", 5.0)))))
        self.base_movespeed = max(10.0, float(automation.get("move_speed", preset_meta.get("move_speed", 28.0))))
        self.bee_count = max(0, min(50, int(automation.get("bee_count", preset_meta.get("bee_count", 45)))))
        self.haste_compensation = bool(automation.get("haste_compensation", True))
        self.custom_pattern_dsl = str(automation.get("custom_pattern_dsl", "") or "")
        self.disconnect_grace_sec = max(60, int(safety.get("disconnect_grace_sec", self.disconnect_grace_sec)))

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
            self.tools_state["memory_match"]["enabled"] = bool(t_cfg.get("memory_match_enabled", True))

        self.effective_movespeed = float(self.last_buffs.get("effective_movespeed", self.base_movespeed))
        self.route_preview = plan_field_route("Hive", self.primary_field, self.bee_count)
        self.pattern_preview = compile_gather_pattern(
            self.pattern_name,
            self.base_movespeed,
            self.effective_movespeed,
            self.pattern_width,
            self.haste_compensation,
        )

    def process_frame(
        self,
        frame: np.ndarray | None,
        *,
        force: bool = False,
        loading_sec: float = 0.0,
        now: float | None = None,
    ) -> None:
        ts = time.monotonic() if now is None else float(now)
        if not force and self._last_cv_ts > 0.0 and (ts - self._last_cv_ts) < self.cv_interval_sec:
            return
        self._last_cv_ts = ts

        self.last_buffs = detect_buff_bar(frame, self.base_movespeed)
        new_eff = float(self.last_buffs["effective_movespeed"])
        if abs(new_eff - self.effective_movespeed) >= 0.01:
            self.effective_movespeed = new_eff
            self.pattern_preview = compile_gather_pattern(
                self.pattern_name,
                self.base_movespeed,
                self.effective_movespeed,
                self.pattern_width,
                self.haste_compensation,
            )
        self.last_ui_guards = inspect_ui_guards(frame, loading_sec=loading_sec, disconnect_grace_sec=self.disconnect_grace_sec)

    def handle_action(self, action: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        data = payload if isinstance(payload, Mapping) else {}

        if act == "plan_route":
            start = str(data.get("start", "Hive"))
            target = str(data.get("target_field", data.get("target", self.primary_field)))
            bees = int(data.get("bee_count", self.bee_count))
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

        return {"ok": False, "action": act, "error": f"Unknown gameplay action '{action}'"}

    def snapshot(self, now: float | None = None) -> dict[str, Any]:
        return {
            "active_preset": self.active_preset,
            "active_task": self.active_task,
            "task_priority": list(self.task_priority),
            "effective_movespeed": round(float(self.effective_movespeed), 2),
            "buffs": copy.deepcopy(self.last_buffs),
            "planters": self.planters.export_state(now=now),
            "quests": self.quests.export_state(),
            "beesmas": self.beesmas.export_beesmas(now=now),
            "dispensers": self.beesmas.export_dispensers(now=now),
            "ui_guards": copy.deepcopy(self.last_ui_guards),
            "route_preview": copy.deepcopy(self.route_preview),
            "pattern_preview": copy.deepcopy(self.pattern_preview),
            "tools": copy.deepcopy(self.tools_state),
        }
