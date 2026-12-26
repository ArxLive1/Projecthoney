"""Strongly typed Pydantic v2 schemas for Open Revolution Macro."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from revmacro.core.bss_data import HiveColor, NectarType

RuleOp = Literal["==", "!=", ">", ">=", "<", "<="]
RuleEffect = Literal["multiply", "add", "gate_exclude", "preempt_priority", "trigger_return"]
MacroMode = Literal["idle", "running", "paused", "emergency_stopped"]
TaskKind = Literal["gather", "convert", "planters", "dispensers", "quest", "vichop", "travel", "beesmas"]


class CurvePoint(BaseModel):
    x: float
    y: float


class CurveSpec(BaseModel):
    """Scoring curve supporting linear, piecewise-linear, or exponential shapes."""

    kind: Literal["linear", "piecewise", "exponential"] = "piecewise"
    points: list[CurvePoint] = Field(min_length=2)


class RuleCondition(BaseModel):
    metric: Literal[
        "haste_stacks",
        "focus_stacks",
        "melody_active",
        "baby_love_active",
        "pop_star_active",
        "scorch_star_active",
        "gummy_star_active",
        "bag_pct",
        "dist_from_sprinkler",
        "nearby_tokens",
        "active_precise_targets",
        "active_marks",
        "is_night",
        "token_ttl_sec",
        "is_duped",
        "active_blooms",
        "beesmas_active",
    ]
    op: RuleOp = ">="
    value: float = 1.0


class GatherRule(BaseModel):
    id: str
    name: str
    enabled: bool = True
    conditions: list[RuleCondition] = Field(default_factory=list)
    effect_type: RuleEffect = "multiply"
    target_tokens: list[str] = Field(default_factory=list)
    multiplier: float = 1.0
    additive: float = 0.0
    trigger_action: str | None = None
    description: str = ""


class PlanterConfig(BaseModel):
    enabled: bool = True
    max_slots: int = Field(default=3, ge=1, le=3)
    owned_planters: list[str] = Field(
        default_factory=lambda: ["hydroponic", "petal", "pesticide", "tacky", "blue_clay", "red_clay", "plastic"]
    )
    target_nectars: dict[NectarType, int] = Field(
        default_factory=lambda: {
            "comforting": 100,
            "motivating": 85,
            "satisfying": 85,
            "refreshing": 75,
            "invigorating": 60,
        }
    )
    auto_replant: bool = True
    degradation_cooldown_min: float = 120.0


class QuestConfig(BaseModel):
    enabled: bool = True
    enabled_givers: list[str] = Field(default_factory=lambda: ["polar_bear", "bucko_bee"])
    enable_bug_runs: bool = True
    bug_run_mobs: list[str] = Field(default_factory=lambda: ["ladybug", "rhino_beetle", "mantis", "scorpion", "spider", "werewolf"])


class DispenserConfig(BaseModel):
    enabled: bool = True
    enabled_dispensers: list[str] = Field(
        default_factory=lambda: ["wealth_clock", "blueberry", "strawberry", "treat", "glue", "coconut", "mondo_chick"]
    )


class VicHopConfig(BaseModel):
    enabled: bool = True
    mode: Literal["night_interrupt", "dedicated_hop"] = "night_interrupt"
    min_night_luminance_drop: float = 0.35
    server_hop_cooldown_sec: float = 18.0
    dodge_radius_studs: float = 9.0
    patrol_fields: list[str] = Field(
        default_factory=lambda: ["Clover", "Spider", "Cactus", "Rose", "Mountain Top", "Pepper"]
    )


class BeesmasConfig(BaseModel):
    enabled: bool = True
    menu_layout_mode: Literal["auto", "grid_view", "classic_list"] = "auto"
    pinned_quests_hud: bool = True
    prioritize_blooms: bool = True
    auto_bloom_shaker: bool = False
    bloom_shaker_slot: int = Field(default=4, ge=1, le=7)
    enabled_stations: list[str] = Field(
        default_factory=lambda: [
            "stockings",
            "honey_wreath",
            "feast",
            "gingerbread_house",
            "samovar",
            "candles",
            "lid_art",
            "snow_machine",
        ]
    )
    bee_bear_quests: bool = True
    festive_gift_priority: bool = True
    snowbear_assist: bool = False
    auto_snowflake_buff: bool = False


class HiveProfile(BaseModel):
    id: str
    name: str
    description: str = ""
    hive_color: HiveColor = "mixed"
    primary_field: str = "Pine Tree"
    rotation_fields: list[str] = Field(default_factory=lambda: ["Pine Tree"])
    pattern_name: str = "e_lol"
    pattern_params: dict[str, Any] = Field(default_factory=lambda: {"size": 1.0, "reps": 3, "invert_lr": False})
    base_movespeed: float = Field(default=28.0, ge=12.0, le=60.0)
    bee_count: int = Field(default=45, ge=0, le=50)
    sprinkler_type: Literal["basic", "silver", "golden", "diamond", "supreme"] = "supreme"
    convert_bag_pct: float = Field(default=95.0, ge=20.0, le=100.0)
    convert_balloon_mins: float = Field(default=12.0, ge=2.0, le=60.0)
    token_weights: dict[str, float] = Field(default_factory=dict)
    duped_weights: dict[str, float] = Field(default_factory=dict)
    distance_curve: CurveSpec
    cluster_curve: CurveSpec
    tether_curve: CurveSpec
    ttl_urgency_curve: CurveSpec
    rules: list[GatherRule] = Field(default_factory=list)
    planter_config: PlanterConfig = Field(default_factory=PlanterConfig)
    quest_config: QuestConfig = Field(default_factory=QuestConfig)
    dispenser_config: DispenserConfig = Field(default_factory=DispenserConfig)
    vichop_config: VicHopConfig = Field(default_factory=VicHopConfig)
    beesmas_config: BeesmasConfig = Field(default_factory=BeesmasConfig)
    webhook_url: str = ""
    updated_at: float = 0.0


class DetectedObject(BaseModel):
    token_class: str
    x: float
    z: float
    bbox: tuple[int, int, int, int] = (0, 0, 0, 0)
    confidence: float = 1.0
    source: Literal["onnx", "cv", "fused"] = "cv"
    is_duped: bool = False


class TrackedToken(BaseModel):
    track_id: int
    token_class: str
    x: float
    z: float
    vx: float = 0.0
    vz: float = 0.0
    age_sec: float = 0.0
    estimated_ttl_sec: float = 6.0
    confidence: float = 1.0
    is_duped: bool = False
    is_hazard: bool = False
    source: Literal["onnx", "cv", "fused"] = "cv"
    bbox: tuple[int, int, int, int] = (0, 0, 0, 0)


class FieldMechanicState(BaseModel):
    """Active field mechanics from Blue/Red/White endgame kits."""

    precise_targets: list[dict[str, float]] = Field(default_factory=list)
    marks: list[dict[str, Any]] = Field(default_factory=list)
    triangulate_vertices: list[tuple[float, float]] = Field(default_factory=list)
    balloons: list[dict[str, float]] = Field(default_factory=list)
    balloon_blessing: int = 0
    pop_star_active: bool = False
    pop_star_count: int = 0
    scorch_star_active: bool = False
    scorch_star_count: int = 0
    gummy_star_active: bool = False
    gummy_star_count: int = 0
    vicious_boss: dict[str, Any] | None = None
    blooms: list[dict[str, Any]] = Field(default_factory=list)
    bloom_petal_buff_active: bool = False


class HUDState(BaseModel):
    bag_pct: float = 0.0
    bag_pollen: float = 0.0
    bag_capacity: float = 10_000_000.0
    honey_total: float = 0.0
    honey_per_hour: float = 0.0
    ambient_luminance: float = 0.85
    is_night: bool = False
    haste_stacks: int = 0
    focus_stacks: int = 0
    melody_active: bool = False
    baby_love_active: bool = False
    bear_morph_active: bool = False
    oil_active: bool = False
    effective_movespeed: float = 28.0


class ScoreBreakdown(BaseModel):
    track_id: int | None = None
    token_class: str
    x: float
    z: float
    is_duped: bool = False
    base_weight: float = 0.0
    distance_factor: float = 1.0
    cluster_bonus: float = 0.0
    ttl_urgency: float = 1.0
    tether_penalty: float = 0.0
    mechanic_bonus: float = 0.0
    rule_multiplier: float = 1.0
    rule_additive: float = 0.0
    applied_rules: list[str] = Field(default_factory=list)
    total_score: float = 0.0
    reachable: bool = True


class GatherDecision(BaseModel):
    action: Literal[
        "collect_token",
        "align_precise",
        "align_triangulate",
        "dodge_hazard",
        "return_sprinkler",
        "pattern_step",
    ]
    target_pos: tuple[float, float]
    reason: str
    winning_token: ScoreBreakdown | None = None
    all_scored_tokens: list[ScoreBreakdown] = Field(default_factory=list)


class LogEvent(BaseModel):
    ts: float
    level: Literal["info", "warn", "success", "error"] = "info"
    category: str = "system"
    message: str


class TelemetrySnapshot(BaseModel):
    ts: float
    mode: MacroMode
    adapter_name: str
    active_task: TaskKind
    task_detail: str
    active_profile_id: str
    active_field: str
    field_width: float
    field_depth: float
    player_pos: tuple[float, float]
    sprinkler_pos: tuple[float, float]
    trail: list[tuple[float, float]] = Field(default_factory=list)
    hud: HUDState
    mechanics: FieldMechanicState
    tokens: list[TrackedToken] = Field(default_factory=list)
    decision: GatherDecision | None = None
    vision_backend: str = "hybrid_cv"
    vision_count: int = 0
    onnx_models_loaded: list[str] = Field(default_factory=list)
    session_kpis: dict[str, Any] = Field(default_factory=dict)
    honey_history: list[dict[str, float]] = Field(default_factory=list)
    planters: list[dict[str, Any]] = Field(default_factory=list)
    nectars: dict[str, float] = Field(default_factory=dict)
    vichop_status: dict[str, Any] = Field(default_factory=dict)
    beesmas_status: dict[str, Any] = Field(default_factory=dict)
    recent_logs: list[LogEvent] = Field(default_factory=list)
