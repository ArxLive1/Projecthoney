"""Multi-frame IoU & centroid token tracker with TTL decay and reachability checks."""

from __future__ import annotations

import math
from dataclasses import dataclass

from revmacro.core.bss_data import TOKENS
from revmacro.core.models import DetectedObject, TrackedToken


@dataclass
class _TrackRecord:
    track_id: int
    token_class: str
    x: float
    z: float
    vx: float
    vz: float
    first_seen: float
    last_seen: float
    base_ttl: float
    confidence: float
    is_duped: bool
    source: str
    bbox: tuple[int, int, int, int]


def is_token_reachable(
    token: TrackedToken,
    player_pos: tuple[float, float],
    player_speed_studs_per_sec: float,
    margin_sec: float = 0.15,
) -> bool:
    """Return True if player can reach token before its estimated TTL expires."""
    if token.is_hazard:
        return True
    dist = math.hypot(token.x - player_pos[0], token.z - player_pos[1])
    speed = max(12.0, player_speed_studs_per_sec)
    eta = dist / speed + margin_sec
    return eta <= token.estimated_ttl_sec


class TokenTracker:
    """Maintains persistent track IDs, velocity, and TTL estimates across frames."""

    def __init__(self, max_match_dist: float = 5.5, stale_timeout_sec: float = 0.65) -> None:
        self.max_match_dist = max_match_dist
        self.stale_timeout_sec = stale_timeout_sec
        self._next_id = 1
        self._tracks: dict[int, _TrackRecord] = {}

    def reset(self) -> None:
        self._tracks.clear()
        self._next_id = 1

    def update(self, detections: list[DetectedObject], now: float) -> list[TrackedToken]:
        # Drop stale tracks
        stale = [tid for tid, rec in self._tracks.items() if now - rec.last_seen > self.stale_timeout_sec]
        for tid in stale:
            self._tracks.pop(tid, None)

        matched_track_ids: set[int] = set()
        for det in detections:
            best_tid: int | None = None
            best_dist = self.max_match_dist
            for tid, rec in self._tracks.items():
                if tid in matched_track_ids:
                    continue
                if rec.token_class != det.token_class:
                    continue
                dist = math.hypot(det.x - rec.x, det.z - rec.z)
                if dist < best_dist:
                    best_dist = dist
                    best_tid = tid

            if best_tid is not None:
                rec = self._tracks[best_tid]
                dt = max(1e-3, now - rec.last_seen)
                rec.vx = (det.x - rec.x) / dt
                rec.vz = (det.z - rec.z) / dt
                rec.x = det.x
                rec.z = det.z
                rec.last_seen = now
                rec.confidence = det.confidence
                rec.is_duped = rec.is_duped or det.is_duped
                rec.bbox = det.bbox
                rec.source = det.source
                matched_track_ids.add(best_tid)
            else:
                spec = TOKENS.get(det.token_class)
                base_ttl = spec.base_ttl_sec if spec else 7.0
                tid = self._next_id
                self._next_id += 1
                self._tracks[tid] = _TrackRecord(
                    track_id=tid,
                    token_class=det.token_class,
                    x=det.x,
                    z=det.z,
                    vx=0.0,
                    vz=0.0,
                    first_seen=now,
                    last_seen=now,
                    base_ttl=base_ttl,
                    confidence=det.confidence,
                    is_duped=det.is_duped,
                    source=det.source,
                    bbox=det.bbox,
                )
                matched_track_ids.add(tid)

        out: list[TrackedToken] = []
        for rec in self._tracks.values():
            age = max(0.0, now - rec.first_seen)
            ttl = max(0.0, rec.base_ttl - age)
            spec = TOKENS.get(rec.token_class)
            out.append(TrackedToken(
                track_id=rec.track_id,
                token_class=rec.token_class,
                x=round(rec.x, 2),
                z=round(rec.z, 2),
                vx=round(rec.vx, 2),
                vz=round(rec.vz, 2),
                age_sec=round(age, 2),
                estimated_ttl_sec=round(ttl, 2),
                confidence=round(rec.confidence, 3),
                is_duped=rec.is_duped,
                is_hazard=spec.is_hazard if spec else False,
                source=rec.source,  # type: ignore[arg-type]
                bbox=rec.bbox,
            ))
        return out
