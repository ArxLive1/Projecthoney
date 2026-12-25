"""Piecewise-linear, linear, and exponential scoring curve evaluator."""

from __future__ import annotations

import math

from revmacro.core.models import CurveSpec


def eval_curve(spec: CurveSpec, x: float) -> float:
    """Evaluate a scoring curve at value `x` with boundary clamping."""
    pts = sorted(spec.points, key=lambda p: p.x)
    if not pts:
        return 1.0
    if len(pts) == 1:
        return pts[0].y

    if x <= pts[0].x:
        return pts[0].y
    if x >= pts[-1].x:
        return pts[-1].y

    if spec.kind == "linear":
        p0, p1 = pts[0], pts[-1]
        dx = p1.x - p0.x
        if dx <= 1e-9:
            return p1.y
        t = (x - p0.x) / dx
        return p0.y + t * (p1.y - p0.y)

    if spec.kind == "exponential":
        p0, p1 = pts[0], pts[-1]
        dx = p1.x - p0.x
        if dx <= 1e-9:
            return p1.y
        t = max(0.0, min(1.0, (x - p0.x) / dx))
        # Smooth monotonic curve shaped through the first interior point if provided.
        mid = pts[len(pts) // 2]
        if len(pts) >= 3 and abs(p1.y - p0.y) > 1e-6:
            tm = max(0.05, min(0.95, (mid.x - p0.x) / dx))
            ym = max(0.02, min(0.98, (mid.y - p0.y) / (p1.y - p0.y)))
            exponent = max(0.25, min(4.0, math.log(ym) / math.log(tm)))
        else:
            exponent = 1.8
        return p0.y + (p1.y - p0.y) * (t ** exponent)

    # Piecewise-linear interpolation
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if a.x <= x <= b.x:
            dx = b.x - a.x
            if dx <= 1e-9:
                return b.y
            t = (x - a.x) / dx
            return a.y + t * (b.y - a.y)
    return pts[-1].y
