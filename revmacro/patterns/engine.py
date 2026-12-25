"""Haste/movespeed-compensated pattern executor & AST-whitelisted custom pattern DSL."""

from __future__ import annotations

import ast
import math
from typing import Any

from revmacro.adapters.desktop import compute_effective_movespeed
from revmacro.patterns.library import PatternStep, build_pattern_steps

REFERENCE_SPEED = 28.0

_ALLOWED_AST_NODES = (
    ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.For, ast.If, ast.Compare,
    ast.BoolOp, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Constant,
    ast.Tuple, ast.List, ast.Dict, ast.Load, ast.Store,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.USub, ast.UAdd,
    ast.And, ast.Or, ast.Not, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
)
_ALLOWED_FUNCS = {"move", "turn", "wait", "anchor", "range", "abs", "min", "max", "round", "sin", "cos"}


def scale_duration_for_speed(base_duration: float, effective_speed: float, reference_speed: float = REFERENCE_SPEED) -> float:
    """Scale step hold duration inversely with movespeed so stud distance stays constant."""
    eff = max(12.0, effective_speed)
    return round(base_duration * (reference_speed / eff), 4)


def keys_to_vector(keys: tuple[str, ...]) -> tuple[float, float]:
    dx = (1.0 if "d" in keys else 0.0) - (1.0 if "a" in keys else 0.0)
    dz = (1.0 if "s" in keys else 0.0) - (1.0 if "w" in keys else 0.0)
    mag = math.hypot(dx, dz)
    if mag > 1e-4:
        return dx / mag, dz / mag
    return 0.0, 0.0


def validate_safe_pattern_script(source: str) -> tuple[bool, str]:
    """Validate custom Python pattern DSL script via strict AST allowlist."""
    if len(source) > 4000:
        return False, "Pattern script exceeds 4000 character limit."
    try:
        tree = ast.parse(source, mode="exec")
    except SyntaxError as exc:
        return False, f"Syntax error: {exc}"

    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_AST_NODES):
            return False, f"Disallowed syntax node: {type(node).__name__}"
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            return False, f"Dunder identifier '{node.id}' is not allowed."
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_FUNCS:
                name = node.func.id if isinstance(node.func, ast.Name) else type(node.func).__name__
                return False, f"Call to '{name}' is not allowed. Allowed: {sorted(_ALLOWED_FUNCS)}"
    return True, "Valid safe pattern script."


def compile_custom_python_pattern(source: str, reference_speed: float = REFERENCE_SPEED) -> list[PatternStep]:
    ok, msg = validate_safe_pattern_script(source)
    if not ok:
        raise ValueError(msg)

    steps: list[PatternStep] = []

    def _move(direction: str, studs: float) -> None:
        if len(steps) >= 240:
            raise ValueError("Pattern exceeded 240 maximum steps.")
        key_map = {
            "w": ("w",), "n": ("w",), "up": ("w",),
            "s": ("s",), "south": ("s",), "down": ("s",),
            "a": ("a",), "west": ("a",), "left": ("a",),
            "d": ("d",), "east": ("d",), "right": ("d",),
            "wd": ("w", "d"), "ne": ("w", "d"),
            "wa": ("w", "a"), "nw": ("w", "a"),
            "sd": ("s", "d"), "se": ("s", "d"),
            "sa": ("s", "a"), "sw": ("s", "a"),
        }
        keys = key_map.get(str(direction).lower().strip(), ())
        dist = max(0.5, min(60.0, float(studs)))
        steps.append(PatternStep(keys=keys, base_duration=round(dist / reference_speed, 3)))

    def _turn(turn_steps: int) -> None:
        steps.append(PatternStep(keys=(), base_duration=0.04, camera_turn=max(-4, min(4, int(turn_steps)))))

    def _wait(seconds: float) -> None:
        steps.append(PatternStep(keys=(), base_duration=max(0.02, min(5.0, float(seconds)))))

    def _anchor() -> None:
        steps.append(PatternStep(keys=(), base_duration=0.02, drift_anchor_check=True))

    env = {
        "__builtins__": {},
        "move": _move,
        "turn": _turn,
        "wait": _wait,
        "anchor": _anchor,
        "range": range,
        "abs": abs,
        "min": min,
        "max": max,
        "round": round,
        "sin": math.sin,
        "cos": math.cos,
    }
    exec(compile(source, "<custom_pattern>", "exec"), env, {})  # noqa: S102
    return steps


def compile_json_pattern(waypoints: list[dict[str, Any]]) -> list[PatternStep]:
    steps: list[PatternStep] = []
    for wp in waypoints[:240]:
        raw_keys = wp.get("keys", [])
        keys = tuple(str(k).lower() for k in raw_keys if str(k).lower() in ("w", "a", "s", "d"))
        dur = max(0.02, min(5.0, float(wp.get("duration", 0.3))))
        steps.append(PatternStep(
            keys=keys,
            base_duration=round(dur, 3),
            camera_turn=int(wp.get("camera_turn", 0)),
            drift_anchor_check=bool(wp.get("anchor", False)),
        ))
    return steps


def preview_pattern_path(
    pattern_name: str,
    params: dict[str, Any] | None = None,
    base_movespeed: float = REFERENCE_SPEED,
    haste_stacks: int = 0,
    bear_morph: bool = False,
    custom_script: str | None = None,
    custom_json: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate 2D path coordinates showing exact drift-compensated geometry at 1x vs boosted Haste."""
    if custom_script:
        steps = compile_custom_python_pattern(custom_script)
    elif custom_json:
        steps = compile_json_pattern(custom_json)
    else:
        steps = build_pattern_steps(pattern_name, params)

    eff_speed = compute_effective_movespeed(base_movespeed, haste_stacks, bear_morph=bear_morph)

    def _trace(speed: float, compensate: bool) -> tuple[list[dict[str, float]], float]:
        x, z = 0.0, 0.0
        pts = [{"x": 0.0, "z": 0.0, "anchor": False}]
        total_t = 0.0
        for st in steps:
            dur = scale_duration_for_speed(st.base_duration, speed) if compensate else st.base_duration
            dx, dz = keys_to_vector(st.keys)
            x += dx * speed * dur
            z += dz * speed * dur
            total_t += dur
            pts.append({"x": round(x, 2), "z": round(z, 2), "anchor": st.drift_anchor_check})
        return pts, round(total_t, 2)

    base_pts, base_time = _trace(REFERENCE_SPEED, compensate=True)
    comp_pts, comp_time = _trace(eff_speed, compensate=True)
    uncomp_pts, uncomp_time = _trace(eff_speed, compensate=False)

    return {
        "pattern_name": pattern_name,
        "step_count": len(steps),
        "reference_speed": REFERENCE_SPEED,
        "effective_speed": eff_speed,
        "base_time_sec": base_time,
        "compensated_time_sec": comp_time,
        "uncompensated_time_sec": uncomp_time,
        "base_path": base_pts,
        "compensated_path": comp_pts,
        "uncompensated_path": uncomp_pts,
    }


class PatternEngine:
    """Stateful pattern stepper returning the next field target relative to sprinkler."""

    def __init__(self, pattern_name: str = "e_lol", params: dict[str, Any] | None = None) -> None:
        self.pattern_name = pattern_name
        self.params = params or {}
        self.steps = build_pattern_steps(pattern_name, self.params)
        self.custom_active: bool = False
        self.custom_label: str | None = None
        self._cursor: int = 0
        self._step_elapsed: float = 0.0
        self._offset_x: float = 0.0
        self._offset_z: float = 0.0

    def configure(self, pattern_name: str, params: dict[str, Any] | None = None) -> None:
        if self.custom_active:
            return
        if pattern_name != self.pattern_name or (params or {}) != self.params:
            self.pattern_name = pattern_name
            self.params = params or {}
            self.steps = build_pattern_steps(pattern_name, self.params)
            self.reset()

    def load_custom_script(self, source: str, label: str = "custom_script") -> int:
        compiled = compile_custom_python_pattern(source)
        self.steps = compiled
        self.custom_active = True
        self.custom_label = label
        self.reset()
        return len(compiled)

    def clear_custom(self) -> None:
        self.custom_active = False
        self.custom_label = None
        self.steps = build_pattern_steps(self.pattern_name, self.params)
        self.reset()

    def reset(self) -> None:
        self._cursor = 0
        self._step_elapsed = 0.0
        self._offset_x = 0.0
        self._offset_z = 0.0

    def next_target(self, sprinkler_pos: tuple[float, float], effective_speed: float, dt: float) -> tuple[float, float]:
        if not self.steps:
            return sprinkler_pos
        st = self.steps[self._cursor]
        scaled_dur = scale_duration_for_speed(st.base_duration, effective_speed)
        dx, dz = keys_to_vector(st.keys)
        self._offset_x += dx * effective_speed * dt
        self._offset_z += dz * effective_speed * dt
        self._offset_x = max(-18.0, min(18.0, self._offset_x))
        self._offset_z = max(-16.0, min(16.0, self._offset_z))
        self._step_elapsed += dt
        if self._step_elapsed >= scaled_dur:
            self._step_elapsed = 0.0
            if st.drift_anchor_check:
                self._offset_x *= 0.25
                self._offset_z *= 0.25
            self._cursor = (self._cursor + 1) % len(self.steps)
        return round(sprinkler_pos[0] + self._offset_x, 2), round(sprinkler_pos[1] + self._offset_z, 2)
