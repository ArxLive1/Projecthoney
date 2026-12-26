"""Utility-curve token scorer with Blue Pop Star, Red Precise, and White Triangulate solvers."""

from __future__ import annotations

import math

from revmacro.core.models import (
    FieldMechanicState,
    GatherDecision,
    GatherRule,
    HiveProfile,
    HUDState,
    RuleCondition,
    ScoreBreakdown,
    TrackedToken,
)
from revmacro.gather.curves import eval_curve
from revmacro.vision.tracker import is_token_reachable


def _compare(lhs: float, op: str, rhs: float) -> bool:
    if op == "==":
        return abs(lhs - rhs) < 1e-6
    if op == "!=":
        return abs(lhs - rhs) >= 1e-6
    if op == ">":
        return lhs > rhs
    if op == ">=":
        return lhs >= rhs
    if op == "<":
        return lhs < rhs
    if op == "<=":
        return lhs <= rhs
    return False


def _metric_value(
    metric: str,
    hud: HUDState,
    mechanics: FieldMechanicState,
    dist_from_sprinkler: float,
    nearby_tokens: int,
    token: TrackedToken | None,
    beesmas_enabled: bool = True,
) -> float:
    if metric == "haste_stacks":
        return float(hud.haste_stacks)
    if metric == "focus_stacks":
        return float(hud.focus_stacks)
    if metric == "melody_active":
        return 1.0 if hud.melody_active else 0.0
    if metric == "baby_love_active":
        return 1.0 if hud.baby_love_active else 0.0
    if metric == "pop_star_active":
        return 1.0 if mechanics.pop_star_active else 0.0
    if metric == "scorch_star_active":
        return 1.0 if mechanics.scorch_star_active else 0.0
    if metric == "gummy_star_active":
        return 1.0 if mechanics.gummy_star_active else 0.0
    if metric == "bag_pct":
        return hud.bag_pct
    if metric == "dist_from_sprinkler":
        return dist_from_sprinkler
    if metric == "nearby_tokens":
        return float(nearby_tokens)
    if metric == "active_precise_targets":
        return float(len(mechanics.precise_targets))
    if metric == "active_marks":
        return float(len(mechanics.marks))
    if metric == "active_blooms":
        return float(len(mechanics.blooms))
    if metric == "beesmas_active":
        return 1.0 if beesmas_enabled else 0.0
    if metric == "is_night":
        return 1.0 if hud.is_night else 0.0
    if metric == "token_ttl_sec":
        return token.estimated_ttl_sec if token else 99.0
    if metric == "is_duped":
        return 1.0 if (token and token.is_duped) else 0.0
    return 0.0


def _conditions_match(
    rule: GatherRule,
    hud: HUDState,
    mechanics: FieldMechanicState,
    dist_from_sprinkler: float,
    nearby_tokens: int,
    token: TrackedToken | None = None,
    beesmas_enabled: bool = True,
) -> bool:
    if not rule.enabled:
        return False
    return all(
        _compare(
            _metric_value(
                c.metric,
                hud,
                mechanics,
                dist_from_sprinkler,
                nearby_tokens,
                token,
                beesmas_enabled=beesmas_enabled,
            ),
            c.op,
            c.value,
        )
        for c in rule.conditions
    )


def solve_precise_target_order(
    targets: list[dict[str, float]],
    player_pos: tuple[float, float],
    sprinkler_pos: tuple[float, float],
) -> list[dict[str, float]]:
    """Order Precise targets along the shortest angular arc starting closest to the player."""
    if len(targets) <= 1:
        return list(targets)
    remaining = list(targets)
    ordered: list[dict[str, float]] = []
    cur = player_pos
    while remaining:
        # Prefer earliest expiring or nearest target along the arc
        best = min(
            remaining,
            key=lambda t: math.hypot(t["x"] - cur[0], t["z"] - cur[1]) + 0.15 * max(0.0, t.get("ttl_sec", 6.0)),
        )
        ordered.append(best)
        remaining.remove(best)
        cur = (best["x"], best["z"])
    return ordered


def compute_mark_centroid(
    marks: list[dict],
    duped_tokens: list[TrackedToken],
    fallback: tuple[float, float],
) -> tuple[float, float]:
    """Compute highest-density intersection centroid for White Vector Triangulate alignment."""
    pts: list[tuple[float, float, float]] = []
    for m in marks:
        w = 2.4 if m.get("kind") == "pollen_mark" else 1.8
        pts.append((float(m["x"]), float(m["z"]), w))
    for t in duped_tokens:
        pts.append((t.x, t.z, 1.4))
    if not pts:
        return fallback
    total_w = sum(w for _, _, w in pts)
    cx = sum(x * w for x, _, w in pts) / total_w
    cz = sum(z * w for _, z, w in pts) / total_w
    return round(cx, 2), round(cz, 2)


class AIGatherScorer:
    """Evaluates tracked tokens & active hive mechanics to choose the optimal move."""

    def __init__(self, cluster_radius: float = 10.0, hazard_dodge_radius: float = 8.5) -> None:
        self.cluster_radius = cluster_radius
        self.hazard_dodge_radius = hazard_dodge_radius

    def decide(
        self,
        profile: HiveProfile,
        tokens: list[TrackedToken],
        player_pos: tuple[float, float],
        sprinkler_pos: tuple[float, float],
        hud: HUDState,
        mechanics: FieldMechanicState,
        pattern_fallback: tuple[float, float] | None = None,
    ) -> GatherDecision:
        dist_from_sprinkler = math.hypot(player_pos[0] - sprinkler_pos[0], player_pos[1] - sprinkler_pos[1])
        non_hazards = [t for t in tokens if not t.is_hazard]
        hazards = [t for t in tokens if t.is_hazard]

        # 1. Immediate thorn spike dodge
        for hz in hazards:
            d = math.hypot(hz.x - player_pos[0], hz.z - player_pos[1])
            if d < self.hazard_dodge_radius:
                away_x = player_pos[0] - hz.x
                away_z = player_pos[1] - hz.z
                mag = max(1e-4, math.hypot(away_x, away_z))
                target = (
                    round(player_pos[0] + (away_x / mag) * 10.0, 2),
                    round(player_pos[1] + (away_z / mag) * 10.0, 2),
                )
                return GatherDecision(
                    action="dodge_hazard",
                    target_pos=target,
                    reason=f"Dodging {hz.token_class} ({d:.1f} studs away)",
                )

        # 2. Check return-to-sprinkler tether rules (unless active Precise/Star overrides)
        beesmas_enabled = bool(profile.beesmas_config.enabled)
        for rule in profile.rules:
            if rule.effect_type == "trigger_return" and _conditions_match(
                rule, hud, mechanics, dist_from_sprinkler, len(non_hazards), beesmas_enabled=beesmas_enabled
            ):
                if not (mechanics.precise_targets and profile.hive_color == "red"):
                    return GatherDecision(
                        action="return_sprinkler",
                        target_pos=sprinkler_pos,
                        reason=f"Rule '{rule.name}' triggered (drift {dist_from_sprinkler:.1f} studs)",
                    )

        # 3. Dedicated Red Hive 3-target Precise solver (checks shortest arc & links)
        if mechanics.precise_targets and profile.hive_color in ("red", "mixed"):
            ordered = solve_precise_target_order(mechanics.precise_targets, player_pos, sprinkler_pos)
            nxt = ordered[0]
            # Check if a Token Link sits practically directly between player and next Precise target
            link_tok = next(
                (t for t in non_hazards if t.token_class == "token_link" and math.hypot(t.x - player_pos[0], t.z - player_pos[1]) <= 9.0),
                None,
            )
            if link_tok is not None and profile.hive_color != "red":
                return GatherDecision(
                    action="collect_token",
                    target_pos=(link_tok.x, link_tok.z),
                    reason="Sweeping nearby Token Link before Precise target",
                )
            return GatherDecision(
                action="align_precise",
                target_pos=(round(nxt["x"], 2), round(nxt["z"], 2)),
                reason=f"Precise sniper arc target #{int(nxt.get('idx', 0)) + 1} ({len(ordered)} remaining)",
            )

        # 4. Score all visible non-hazard tokens with utility curves + conditional rules
        scored: list[ScoreBreakdown] = []
        speed = max(12.0, hud.effective_movespeed)
        for tok in non_hazards:
            reachable = is_token_reachable(tok, player_pos, speed)
            base_w = (
                profile.duped_weights.get(tok.token_class, profile.token_weights.get(tok.token_class, 40.0) * 1.35)
                if tok.is_duped
                else profile.token_weights.get(tok.token_class, 40.0)
            )
            d_player = math.hypot(tok.x - player_pos[0], tok.z - player_pos[1])
            d_sprink = math.hypot(tok.x - sprinkler_pos[0], tok.z - sprinkler_pos[1])

            # Weighted neighbor count within cluster radius
            nearby_weighted = sum(
                1.0
                for other in non_hazards
                if other.track_id != tok.track_id and math.hypot(other.x - tok.x, other.z - tok.z) <= self.cluster_radius
            )
            # Token Link effectively collects the entire field!
            if tok.token_class == "token_link":
                nearby_weighted += max(0.0, len(non_hazards) - 1) * 0.75

            dist_factor = eval_curve(profile.distance_curve, d_player)
            cluster_bonus = eval_curve(profile.cluster_curve, nearby_weighted)
            ttl_urgency = eval_curve(profile.ttl_urgency_curve, tok.estimated_ttl_sec)
            tether_penalty = eval_curve(profile.tether_curve, d_sprink)

            # Hive-specific mechanic bonuses
            mech_bonus = 0.0
            if profile.hive_color == "blue" and mechanics.balloons:
                nearest_bal = min(math.hypot(tok.x - b["x"], tok.z - b["z"]) for b in mechanics.balloons)
                if nearest_bal <= 14.0:
                    mech_bonus += 18.0 if mechanics.pop_star_active else 9.0
            elif profile.hive_color == "white" and mechanics.marks:
                inside = sum(1 for m in mechanics.marks if math.hypot(tok.x - m["x"], tok.z - m["z"]) <= float(m.get("radius", 9.5)))
                mech_bonus += inside * 16.0
                if tok.token_class in ("triangulate", "mark_surge", "duped_ability"):
                    mech_bonus += 22.0
            elif profile.hive_color == "red" and mechanics.scorch_star_active:
                if tok.token_class in ("flame_fuel", "scorch_flame_ring", "red_boost", "inferno"):
                    mech_bonus += 26.0

            # Beesmas 2026 mechanic bonuses
            if beesmas_enabled:
                if profile.beesmas_config.prioritize_blooms and tok.token_class in ("bloom", "bloom_petal", "shooting_star"):
                    mech_bonus += 34.0
                    if tok.token_class == "shooting_star":
                        mech_bonus += 16.0
                if profile.beesmas_config.festive_gift_priority and tok.token_class in ("festive_gift", "gingerbread_bear"):
                    mech_bonus += 38.0

            # Evaluate conditional rules
            rule_mult = 1.0
            rule_add = 0.0
            applied: list[str] = []
            excluded = False
            for rule in profile.rules:
                if rule.effect_type == "trigger_return":
                    continue
                if rule.target_tokens and tok.token_class not in rule.target_tokens:
                    continue
                if _conditions_match(rule, hud, mechanics, d_sprink, int(nearby_weighted), tok, beesmas_enabled=beesmas_enabled):
                    applied.append(rule.name)
                    if rule.effect_type == "gate_exclude":
                        excluded = True
                        break
                    elif rule.effect_type == "multiply":
                        rule_mult *= rule.multiplier
                    elif rule.effect_type in ("add", "preempt_priority"):
                        rule_add += rule.additive

            if excluded or not reachable:
                total = 0.0
            else:
                raw = (base_w + cluster_bonus + mech_bonus) * dist_factor * ttl_urgency * rule_mult + rule_add - tether_penalty
                total = max(0.0, round(raw, 2))

            scored.append(ScoreBreakdown(
                track_id=tok.track_id,
                token_class=tok.token_class,
                x=tok.x,
                z=tok.z,
                is_duped=tok.is_duped,
                base_weight=round(base_w, 1),
                distance_factor=round(dist_factor, 2),
                cluster_bonus=round(cluster_bonus, 1),
                ttl_urgency=round(ttl_urgency, 2),
                tether_penalty=round(tether_penalty, 1),
                mechanic_bonus=round(mech_bonus, 1),
                rule_multiplier=round(rule_mult, 2),
                rule_additive=round(rule_add, 1),
                applied_rules=applied,
                total_score=total,
                reachable=reachable,
            ))

        scored.sort(key=lambda s: s.total_score, reverse=True)

        # 5. White Hive Triangulate alignment when 2+ marks overlap and no massive link beats it
        if profile.hive_color == "white" and len(mechanics.marks) >= 2 and mechanics.triangulate_vertices:
            centroid = compute_mark_centroid(mechanics.marks, [t for t in non_hazards if t.is_duped], sprinkler_pos)
            dist_c = math.hypot(player_pos[0] - centroid[0], player_pos[1] - centroid[1])
            best_score = scored[0].total_score if scored else 0.0
            if dist_c > 3.5 and best_score < 210.0:
                return GatherDecision(
                    action="align_triangulate",
                    target_pos=centroid,
                    reason=f"Centering Triangulate across {len(mechanics.marks)} overlapping Vector Marks",
                    all_scored_tokens=scored[:12],
                )

        if scored and scored[0].total_score > 18.0:
            win = scored[0]
            return GatherDecision(
                action="collect_token",
                target_pos=(win.x, win.z),
                reason=f"Best utility token: {win.token_class} (score {win.total_score:.1f})",
                winning_token=win,
                all_scored_tokens=scored[:12],
            )

        fallback = pattern_fallback or sprinkler_pos
        return GatherDecision(
            action="pattern_step",
            target_pos=fallback,
            reason="Following haste-compensated gather pattern",
            all_scored_tokens=scored[:12],
        )
