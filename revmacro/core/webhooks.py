"""Session KPI aggregator, ring-buffer event log, and Discord webhook client."""

from __future__ import annotations

import time
from collections import Counter, deque
from typing import Any

import httpx

from revmacro.core.models import LogEvent


class SessionTracker:
    """Tracks honey/hr history, collected token counts, mechanics, and event logs."""

    def __init__(self, max_logs: int = 200, max_history: int = 120) -> None:
        self.started_at: float = time.time()
        self.ticks: int = 0
        self.tokens_collected: int = 0
        self.links_collected: int = 0
        self.precise_super_crits: int = 0
        self.triangulate_hits: int = 0
        self.bubbles_popped: int = 0
        self.balloons_converted: int = 0
        self.stingers_collected: int = 0
        self.vic_kills: int = 0
        self.planters_harvested: int = 0
        self.dispensers_claimed: int = 0
        self.blooms_popped: int = 0
        self.gingerbread_collected: int = 0
        self.snowflakes_collected: int = 0
        self.beesmas_claimed: int = 0
        self.token_counts: Counter[str] = Counter()
        self.category_counts: Counter[str] = Counter()
        self._logs: deque[LogEvent] = deque(maxlen=max_logs)
        self._honey_history: deque[dict[str, float]] = deque(maxlen=max_history)
        self._last_history_ts: float = 0.0

    def reset(self) -> None:
        self.started_at = time.time()
        self.ticks = 0
        self.tokens_collected = 0
        self.links_collected = 0
        self.precise_super_crits = 0
        self.triangulate_hits = 0
        self.bubbles_popped = 0
        self.balloons_converted = 0
        self.stingers_collected = 0
        self.vic_kills = 0
        self.planters_harvested = 0
        self.dispensers_claimed = 0
        self.blooms_popped = 0
        self.gingerbread_collected = 0
        self.snowflakes_collected = 0
        self.beesmas_claimed = 0
        self.token_counts.clear()
        self.category_counts.clear()
        self._honey_history.clear()
        self._last_history_ts = 0.0

    def log(self, message: str, *, category: str = "system", level: str = "info") -> LogEvent:
        evt = LogEvent(ts=time.time(), level=level, category=category, message=message)  # type: ignore[arg-type]
        self._logs.append(evt)
        return evt

    def record_token(self, token_class: str, category: str) -> None:
        self.tokens_collected += 1
        self.token_counts[token_class] += 1
        self.category_counts[category] += 1
        if token_class == "token_link":
            self.links_collected += 1
        elif token_class in ("pop_star_bubble", "golden_bubble"):
            self.bubbles_popped += 1
        elif token_class == "stinger":
            self.stingers_collected += 1
        elif token_class == "gingerbread_bear":
            self.gingerbread_collected += 1
        elif token_class == "snowflake_token":
            self.snowflakes_collected += 1

    def record_honey_sample(self, honey_total: float, honey_per_hour: float, now: float | None = None) -> None:
        ts = now if now is not None else time.time()
        if ts - self._last_history_ts >= 1.0:
            self._last_history_ts = ts
            self._honey_history.append({
                "t": round(ts - self.started_at, 1),
                "honey_total": round(honey_total, 0),
                "honey_per_hour": round(honey_per_hour, 0),
            })

    def summary(self, honey_total: float = 0.0, honey_per_hour: float = 0.0) -> dict[str, Any]:
        uptime = max(0.0, time.time() - self.started_at)
        return {
            "uptime_sec": round(uptime, 1),
            "ticks": self.ticks,
            "honey_total": round(honey_total, 0),
            "honey_per_hour": round(honey_per_hour, 0),
            "tokens_collected": self.tokens_collected,
            "links_collected": self.links_collected,
            "precise_super_crits": self.precise_super_crits,
            "triangulate_hits": self.triangulate_hits,
            "bubbles_popped": self.bubbles_popped,
            "balloons_converted": self.balloons_converted,
            "stingers_collected": self.stingers_collected,
            "vic_kills": self.vic_kills,
            "planters_harvested": self.planters_harvested,
            "dispensers_claimed": self.dispensers_claimed,
            "blooms_popped": self.blooms_popped,
            "gingerbread_collected": self.gingerbread_collected,
            "snowflakes_collected": self.snowflakes_collected,
            "beesmas_claimed": self.beesmas_claimed,
            "category_counts": dict(self.category_counts),
            "top_tokens": dict(self.token_counts.most_common(10)),
        }

    def recent_logs(self, limit: int = 40) -> list[LogEvent]:
        return list(self._logs)[-limit:]

    def honey_history(self) -> list[dict[str, float]]:
        return list(self._honey_history)


def build_discord_embed(
    profile_name: str,
    active_field: str,
    kpis: dict[str, Any],
    hive_color: str = "mixed",
) -> dict[str, Any]:
    """Build a Discord webhook payload summarizing current macro telemetry."""
    color_map = {
        "blue": 0x2F80ED,
        "red": 0xE04438,
        "white": 0xF2EAD3,
        "mixed": 0xF2B134,
    }
    return {
        "username": "Open Revolution Macro • ARX",
        "embeds": [
            {
                "title": f"Hourly Report — {profile_name}",
                "color": color_map.get(hive_color, 0xF2B134),
                "fields": [
                    {"name": "Active Field", "value": active_field, "inline": True},
                    {"name": "Honey / Hour", "value": f"{kpis.get('honey_per_hour', 0):,.0f}", "inline": True},
                    {"name": "Session Honey", "value": f"{kpis.get('honey_total', 0):,.0f}", "inline": True},
                    {"name": "Tokens Collected", "value": str(kpis.get("tokens_collected", 0)), "inline": True},
                    {"name": "Links / Bubbles", "value": f"{kpis.get('links_collected', 0)} / {kpis.get('bubbles_popped', 0)}", "inline": True},
                    {"name": "Precise Crits / Tri", "value": f"{kpis.get('precise_super_crits', 0)} / {kpis.get('triangulate_hits', 0)}", "inline": True},
                    {"name": "Stingers / Vic Kills", "value": f"{kpis.get('stingers_collected', 0)} / {kpis.get('vic_kills', 0)}", "inline": True},
                    {"name": "Planters / Dispensers", "value": f"{kpis.get('planters_harvested', 0)} / {kpis.get('dispensers_claimed', 0)}", "inline": True},
                    {"name": "Beesmas (Blooms / GBB)", "value": f"{kpis.get('blooms_popped', 0)} / {kpis.get('gingerbread_collected', 0)}", "inline": True},
                    {"name": "Uptime", "value": f"{kpis.get('uptime_sec', 0):.0f}s", "inline": True},
                ],
                "footer": {"text": "Open Revolution Macro • Credits: ARX"},
            }
        ],
    }


async def send_discord_webhook(webhook_url: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Post a Discord embed if a valid webhook URL is configured; otherwise dry-run."""
    if not webhook_url or not webhook_url.startswith("https://discord.com/api/webhooks/"):
        return {"sent": False, "mode": "preview", "payload": payload}
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.post(webhook_url, json=payload)
        return {
            "sent": resp.is_success,
            "status_code": resp.status_code,
            "mode": "live",
            "payload": payload,
        }
