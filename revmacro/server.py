"""FastAPI REST + WebSocket Studio server for Open Revolution Macro."""

from __future__ import annotations

import asyncio
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from revmacro.core.bss_data import BEESMAS_STATIONS, FIELDS, PLANTERS, TOKENS
from revmacro.core.models import HiveProfile, TelemetrySnapshot
from revmacro.core.orchestrator import MacroOrchestrator
from revmacro.core.security import mask_secret
from revmacro.core.webhooks import build_discord_embed, send_discord_webhook
from revmacro.gather.benchmark import run_benchmark
from revmacro.patterns.engine import preview_pattern_path, validate_safe_pattern_script
from revmacro.patterns.library import PATTERN_REGISTRY


def _resolve_web_dir() -> Path:
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidate = Path(meipass) / "revmacro" / "web"
            if candidate.is_dir():
                return candidate
    return Path(__file__).resolve().parent / "web"


WEB_DIR = _resolve_web_dir()

orchestrator = MacroOrchestrator()


class ControlRequest(BaseModel):
    action: str
    adapter: str | None = None
    profile_id: str | None = None
    field_name: str | None = None


class BenchmarkRequest(BaseModel):
    profile_id: str | None = None
    duration_sec: float = 60.0


class PatternPreviewRequest(BaseModel):
    pattern_name: str = "e_lol"
    params: dict[str, Any] | None = None
    base_movespeed: float = 28.0
    haste_stacks: int = 10
    bear_morph: bool = False
    custom_script: str | None = None
    custom_json: list[dict[str, Any]] | None = None


class PatternExecuteRequest(BaseModel):
    script: str
    start_macro: bool = True
    base_movespeed: float = 28.0
    haste_stacks: int = 10
    bear_morph: bool = False


class RouteRequest(BaseModel):
    start_node: str
    goal_node: str
    bee_count: int = 50
    allow_cannons: bool = True


class AutomationToggleRequest(BaseModel):
    section: str  # planters | quests | dispensers | vichop | beesmas
    enabled: bool | None = None
    mode: str | None = None
    target_nectars: dict[str, int] | None = None
    action: str | None = None  # harvest_now | mark_missing | hop_server | claim_ready | toggle_station | use_bloom_shaker
    slot: int | None = None
    menu_layout_mode: str | None = None
    pinned_quests_hud: bool | None = None
    prioritize_blooms: bool | None = None
    auto_bloom_shaker: bool | None = None
    bloom_shaker_slot: int | None = None
    bee_bear_quests: bool | None = None
    festive_gift_priority: bool | None = None
    snowbear_assist: bool | None = None
    auto_snowflake_buff: bool | None = None
    station_id: str | None = None


class WebhookTestRequest(BaseModel):
    webhook_url: str = ""


class ApiKeySaveRequest(BaseModel):
    api_key: str = ""


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await orchestrator.start_background_loop()
    try:
        yield
    finally:
        await orchestrator.stop_background_loop()


app = FastAPI(title="Open Revolution Macro Studio — by ARX", version="0.3.0", lifespan=lifespan)

if WEB_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(str(WEB_DIR / "index.html"))


@app.get("/api/meta")
async def get_meta() -> dict[str, Any]:
    return {
        "credits": "ARX",
        "fields": {
            fid: {
                "id": f.id,
                "name": f.name,
                "bee_zone": f.bee_zone,
                "nectar": f.nectar,
                "anchor": f.recommended_anchor,
                "display_color": f.display_color,
                "blue_ratio": f.blue_ratio,
                "red_ratio": f.red_ratio,
                "white_ratio": f.white_ratio,
            }
            for fid, f in FIELDS.items()
        },
        "tokens": {
            tid: {
                "id": t.id,
                "label": t.label,
                "category": t.category,
                "rgb": list(t.rgb),
                "base_ttl_sec": t.base_ttl_sec,
                "default_priority": t.default_priority,
                "is_hazard": t.is_hazard,
                "description": t.description,
            }
            for tid, t in TOKENS.items()
        },
        "planters": {
            pid: {"id": p.id, "name": p.name, "growth_hours": p.growth_hours, "tier": p.tier}
            for pid, p in PLANTERS.items()
        },
        "beesmas_stations": {
            sid: {
                "id": s.id,
                "name": s.name,
                "cooldown_min": s.cooldown_min,
                "min_bees": s.min_bees,
                "node_id": s.node_id,
                "reward_label": s.reward_label,
                "host_npc": s.host_npc,
            }
            for sid, s in BEESMAS_STATIONS.items()
        },
    }


@app.get("/api/status")
async def get_status() -> dict[str, Any]:
    snap = orchestrator.snapshot()
    return {
        "credits": "ARX",
        "mode": snap.mode,
        "adapter": snap.adapter_name,
        "active_profile_id": snap.active_profile_id,
        "active_field": snap.active_field,
        "active_task": snap.active_task,
        "task_detail": snap.task_detail,
        "diagnostics": orchestrator.desktop.diagnostics()
        if snap.adapter_name == "desktop"
        else orchestrator.sim.get_capabilities(),
        "desktop_diagnostics": orchestrator.desktop.diagnostics(),
        "vision_backend": snap.vision_backend,
        "onnx_models_loaded": snap.onnx_models_loaded,
        "webhook_configured": orchestrator.store.vault.has_webhook(),
        "api_key_configured": orchestrator.store.vault.has_api_key(),
        "session_kpis": snap.session_kpis,
    }


@app.post("/api/control")
async def control(req: ControlRequest) -> dict[str, Any]:
    act = req.action.lower()
    if act == "start":
        orchestrator.start()
    elif act == "pause":
        orchestrator.pause()
    elif act == "resume":
        orchestrator.resume()
    elif act == "stop":
        orchestrator.stop()
    elif act == "emergency_stop":
        orchestrator.emergency_stop()
    elif act == "trigger_night":
        orchestrator.trigger_night_test()
    elif act == "trigger_blooms":
        orchestrator.trigger_bloom_test()
    elif act == "step_once":
        orchestrator.step_once(dt=0.05)
    elif act == "reset_stats":
        orchestrator.session.reset()
        orchestrator.session.log("Session KPIs reset", category="system")
    elif act == "switch_adapter":
        if not req.adapter:
            raise HTTPException(400, "adapter is required")
        orchestrator.switch_adapter(req.adapter)
    elif act == "switch_profile":
        if not req.profile_id:
            raise HTTPException(400, "profile_id is required")
        try:
            orchestrator.switch_profile(req.profile_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
    elif act == "set_field":
        if req.field_name not in FIELDS:
            raise HTTPException(400, f"Unknown field '{req.field_name}'")
        p = orchestrator.active_profile()
        orchestrator.sim.configure(req.field_name, p.hive_color, p.base_movespeed)
        orchestrator.session.log(f"Moved simulator field to {req.field_name}", category="nav")
    else:
        raise HTTPException(400, f"Unsupported action '{req.action}'")
    return orchestrator.snapshot().model_dump()


@app.get("/api/profiles")
async def list_profiles() -> dict[str, Any]:
    return {
        "active_id": orchestrator.store.active_profile_id,
        "profiles": [p.model_dump() for p in orchestrator.store.list_profiles()],
    }


@app.get("/api/profiles/{profile_id}")
async def get_profile(profile_id: str) -> dict[str, Any]:
    try:
        return orchestrator.store.get(profile_id).model_dump()
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.put("/api/profiles/{profile_id}")
async def update_profile(profile_id: str, profile: HiveProfile) -> dict[str, Any]:
    if profile.id != profile_id:
        profile.id = profile_id
    saved = orchestrator.store.save(profile)
    if saved.id == orchestrator.store.active_profile_id:
        orchestrator.pattern_engine.configure(saved.pattern_name, saved.pattern_params)
        orchestrator.sim.configure(saved.primary_field, saved.hive_color, saved.base_movespeed)
    orchestrator.session.log(f"Saved profile '{saved.name}'", category="profile", level="success")
    return saved.model_dump()


@app.post("/api/profiles/import")
async def import_profile(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        profile = HiveProfile.model_validate(payload)
    except Exception as exc:
        raise HTTPException(422, f"Invalid profile JSON: {exc}") from exc
    saved = orchestrator.store.save(profile)
    orchestrator.switch_profile(saved.id)
    return {"imported": True, "profile": saved.model_dump()}


@app.post("/api/benchmark")
async def benchmark(req: BenchmarkRequest) -> dict[str, Any]:
    pid = req.profile_id or orchestrator.store.active_profile_id
    try:
        profile = orchestrator.store.get(pid)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    dur = max(10.0, min(90.0, req.duration_sec))
    res = await asyncio.to_thread(run_benchmark, profile, dur)
    orchestrator.session.log(
        f"Benchmark '{profile.name}': {res['overall_honey_gain_pct']:+.1f}% honey vs pattern-only",
        category="benchmark",
        level="success",
    )
    return res


@app.get("/api/patterns")
async def list_patterns() -> dict[str, Any]:
    return {
        "patterns": [
            {"id": pid, "label": info["label"], "best_for": info["best_for"], "desc": info["desc"]}
            for pid, info in PATTERN_REGISTRY.items()
        ]
    }


@app.post("/api/patterns/preview")
async def preview_pattern(req: PatternPreviewRequest) -> dict[str, Any]:
    if req.custom_script:
        ok, msg = validate_safe_pattern_script(req.custom_script)
        if not ok:
            raise HTTPException(400, msg)
    try:
        return preview_pattern_path(
            pattern_name=req.pattern_name,
            params=req.params,
            base_movespeed=req.base_movespeed,
            haste_stacks=req.haste_stacks,
            bear_morph=req.bear_morph,
            custom_script=req.custom_script,
            custom_json=req.custom_json,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/patterns/execute")
async def execute_pattern(req: PatternExecuteRequest) -> dict[str, Any]:
    ok, msg = validate_safe_pattern_script(req.script)
    if not ok:
        raise HTTPException(400, msg)
    try:
        exec_res = orchestrator.execute_custom_pattern(req.script, start_macro=req.start_macro)
        preview = preview_pattern_path(
            pattern_name="custom_executor",
            base_movespeed=req.base_movespeed,
            haste_stacks=req.haste_stacks,
            bear_morph=req.bear_morph,
            custom_script=req.script,
        )
        return {**exec_res, **preview}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/patterns/clear_custom")
async def clear_custom_pattern() -> dict[str, Any]:
    return orchestrator.clear_custom_pattern()


@app.get("/api/map")
async def get_map() -> dict[str, Any]:
    return orchestrator.pathfinder.export_map()


@app.post("/api/map/route")
async def compute_route(req: RouteRequest) -> dict[str, Any]:
    try:
        return orchestrator.pathfinder.find_route(
            req.start_node,
            req.goal_node,
            bee_count=req.bee_count,
            allow_cannons=req.allow_cannons,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/automation")
async def get_automation() -> dict[str, Any]:
    profile = orchestrator.active_profile()
    return {
        "planters": orchestrator.planters.export_state(),
        "planter_config": profile.planter_config.model_dump(),
        "quests": orchestrator.quests.export_state(profile.quest_config),
        "dispensers": orchestrator.dispensers.export_state(profile.dispenser_config),
        "vichop": orchestrator.vichop.export_status(profile.vichop_config),
        "beesmas": orchestrator.beesmas.export_state(profile.beesmas_config, profile.bee_count),
        "beesmas_config": profile.beesmas_config.model_dump(),
    }


@app.post("/api/automation/planters/recommend")
async def recommend_planters(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    profile = orchestrator.active_profile()
    cfg = profile.planter_config.model_copy(deep=True)
    if payload and "target_nectars" in payload:
        for k, v in payload["target_nectars"].items():
            if k in cfg.target_nectars:
                cfg.target_nectars[k] = max(0, min(100, int(v)))
        profile.planter_config = cfg
        orchestrator.store.save(profile)
    recs = orchestrator.planters.recommend_placements(cfg, count=3)
    return {"recommendations": recs, "target_nectars": cfg.target_nectars}


@app.post("/api/automation/toggle")
async def toggle_automation(req: AutomationToggleRequest) -> dict[str, Any]:
    profile = orchestrator.active_profile()
    events: list[dict[str, Any]] = []

    if req.section == "planters":
        if req.enabled is not None:
            profile.planter_config.enabled = req.enabled
        if req.target_nectars:
            for k, v in req.target_nectars.items():
                if k in profile.planter_config.target_nectars:
                    profile.planter_config.target_nectars[k] = max(0, min(100, int(v)))
        if req.action == "harvest_now":
            events = orchestrator.planters.harvest_ready_slots(profile.planter_config)
            orchestrator.session.planters_harvested += sum(1 for e in events if e["action"] == "harvest")
            orchestrator.session.log(f"Smart Planters+ cycle executed ({len(events)} actions)", category="planters", level="success")
        elif req.action == "mark_missing" and req.slot is not None:
            orchestrator.planters.mark_slot_missing(req.slot)
            orchestrator.session.log(f"Planter slot {req.slot + 1} marked missing (isolated; siblings unaffected)", category="planters", level="warn")
    elif req.section == "quests":
        if req.enabled is not None:
            profile.quest_config.enable_bug_runs = req.enabled
    elif req.section == "dispensers":
        if req.enabled is not None:
            profile.dispenser_config.enabled = req.enabled
        if req.action == "claim_ready":
            ready = orchestrator.dispensers.get_ready(profile.dispenser_config, profile.bee_count)
            for did in ready:
                orchestrator.dispensers.mark_claimed(did)
                orchestrator.session.dispensers_claimed += 1
            orchestrator.session.log(f"Claimed {len(ready)} ready dispenser(s)", category="dispensers", level="success")
    elif req.section == "vichop":
        if req.enabled is not None:
            profile.vichop_config.enabled = req.enabled
        if req.mode in ("night_interrupt", "dedicated_hop"):
            profile.vichop_config.mode = req.mode  # type: ignore[assignment]
        if req.action == "hop_server":
            srv = orchestrator.vichop.hop_server()
            orchestrator.session.log(f"Hopped to server {srv}", category="vichop", level="info")
    elif req.section == "beesmas":
        cfg = profile.beesmas_config
        if req.enabled is not None and req.action != "toggle_station":
            cfg.enabled = req.enabled
        if req.menu_layout_mode is not None:
            if req.menu_layout_mode not in ("auto", "grid_view", "classic_list"):
                raise HTTPException(400, f"Invalid menu_layout_mode '{req.menu_layout_mode}'")
            cfg.menu_layout_mode = req.menu_layout_mode  # type: ignore[assignment]
        if req.pinned_quests_hud is not None:
            cfg.pinned_quests_hud = req.pinned_quests_hud
        if req.prioritize_blooms is not None:
            cfg.prioritize_blooms = req.prioritize_blooms
        if req.auto_bloom_shaker is not None:
            cfg.auto_bloom_shaker = req.auto_bloom_shaker
        if req.bloom_shaker_slot is not None:
            cfg.bloom_shaker_slot = max(1, min(7, int(req.bloom_shaker_slot)))
        if req.bee_bear_quests is not None:
            cfg.bee_bear_quests = req.bee_bear_quests
        if req.festive_gift_priority is not None:
            cfg.festive_gift_priority = req.festive_gift_priority
        if req.snowbear_assist is not None:
            cfg.snowbear_assist = req.snowbear_assist
        if req.auto_snowflake_buff is not None:
            cfg.auto_snowflake_buff = req.auto_snowflake_buff

        orchestrator.sim.beesmas_enabled = cfg.enabled

        if req.action == "toggle_station":
            if req.station_id and req.station_id in BEESMAS_STATIONS:
                enabled_list = list(cfg.enabled_stations)
                if req.enabled is not None:
                    if req.enabled and req.station_id not in enabled_list:
                        enabled_list.append(req.station_id)
                    elif not req.enabled and req.station_id in enabled_list:
                        enabled_list.remove(req.station_id)
                elif req.station_id in enabled_list:
                    enabled_list.remove(req.station_id)
                else:
                    enabled_list.append(req.station_id)
                cfg.enabled_stations = enabled_list
                state_lbl = "enabled" if req.station_id in enabled_list else "disabled"
                orchestrator.session.log(
                    f"Beesmas station '{BEESMAS_STATIONS[req.station_id].name}' {state_lbl}",
                    category="beesmas",
                )
            else:
                raise HTTPException(400, f"Unknown station_id '{req.station_id}'")
        elif req.action == "claim_ready":
            events = orchestrator.beesmas.claim_all_ready(cfg, profile.bee_count)
            orchestrator.session.beesmas_claimed += len(events)
            orchestrator.session.log(
                f"Claimed {len(events)} ready Beesmas station(s)",
                category="beesmas",
                level="success",
            )
        elif req.action == "use_bloom_shaker":
            res = orchestrator.beesmas.trigger_bloom_shaker(cfg)
            orchestrator.sim.spawn_blooms(3)
            events = [res]
            orchestrator.session.log(
                f"Used Bloom Shaker (slot {res['slot']}) — spawned 3 Blooms",
                category="beesmas",
                level="success",
            )
    else:
        raise HTTPException(400, f"Unknown section '{req.section}'")

    orchestrator.store.save(profile)
    return {
        "events": events,
        "planters": orchestrator.planters.export_state(),
        "planter_config": profile.planter_config.model_dump(),
        "quests": orchestrator.quests.export_state(profile.quest_config),
        "dispensers": orchestrator.dispensers.export_state(profile.dispenser_config),
        "vichop": orchestrator.vichop.export_status(profile.vichop_config),
        "beesmas": orchestrator.beesmas.export_state(profile.beesmas_config, profile.bee_count),
        "beesmas_config": profile.beesmas_config.model_dump(),
    }


@app.post("/api/webhook/test")
async def test_webhook(req: WebhookTestRequest) -> dict[str, Any]:
    profile = orchestrator.active_profile()
    snap = orchestrator.snapshot()
    embed = build_discord_embed(profile.name, snap.active_field, snap.session_kpis, profile.hive_color)
    entered = req.webhook_url.strip()
    if entered:
        orchestrator.store.vault.set_webhook_url(entered)
    url = entered or orchestrator.store.vault.get_webhook_url()
    result = await send_discord_webhook(url, embed)
    result["webhook_configured"] = orchestrator.store.vault.has_webhook()
    return result


@app.post("/api/secrets/apikey")
async def save_api_key(req: ApiKeySaveRequest) -> dict[str, Any]:
    orchestrator.store.vault.set_api_key(req.api_key)
    configured = orchestrator.store.vault.has_api_key()
    return {
        "credits": "ARX",
        "saved": True,
        "api_key_configured": configured,
        "masked": mask_secret(orchestrator.store.vault.get_api_key()),
        "storage": ".env (git-ignored, 0600)",
    }


@app.websocket("/ws/telemetry")
async def ws_telemetry(ws: WebSocket) -> None:
    await ws.accept()
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=4)

    def _on_snapshot(snap: TelemetrySnapshot) -> None:
        payload = json.dumps(snap.model_dump())
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            queue.put_nowait(payload)
        except asyncio.QueueFull:
            pass

    orchestrator.subscribe(_on_snapshot)
    try:
        # Send immediate initial frame
        await ws.send_text(json.dumps(orchestrator.snapshot().model_dump()))
        while True:
            try:
                msg = await asyncio.wait_for(queue.get(), timeout=2.0)
                await ws.send_text(msg)
            except asyncio.TimeoutError:
                await ws.send_text(json.dumps(orchestrator.snapshot().model_dump()))
    except (WebSocketDisconnect, Exception):
        pass
    finally:
        orchestrator.unsubscribe(_on_snapshot)
