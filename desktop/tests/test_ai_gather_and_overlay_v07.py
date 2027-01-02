"""Tests for v0.8.2-alpha bundled ONNX model, pure-Win32/headless overlay, preview, and AI Gather.

Credits: ARX
"""

from __future__ import annotations

import asyncio
import base64
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from desktop.vision import __version__
from desktop.vision.capture import (
    RobloxWindowCapture,
    SyntheticRobloxCapture,
    WindowRect,
    encode_preview_data_uri,
)
from desktop.vision.detector import (
    DEFAULT_CLASSES,
    Detection,
    ONNXDetector,
    TemporalTokenTracker,
    VisionDetector,
)
from desktop.vision.gameplay import (
    HIVE_PRESETS,
    AIGatherController,
    GameplayEngine,
    build_vision_health,
    estimate_bag_fill_pct,
)
from desktop.vision.overlay import TransparentOverlay
from desktop.vision.worker import VisionWorker

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
MODELS_DIR = REPO_ROOT / "desktop" / "models"
BUNDLED_ONNX = MODELS_DIR / "yolov8n_bss.onnx"
BUNDLED_CLASSES = MODELS_DIR / "yolov8n_bss.classes.json"


def test_bundled_onnx_spatial_inference_and_fused_default() -> None:
    assert BUNDLED_ONNX.is_file(), "desktop/models/yolov8n_bss.onnx must be generated"
    assert BUNDLED_CLASSES.is_file(), "desktop/models/yolov8n_bss.classes.json must exist"
    assert BUNDLED_ONNX.stat().st_size > 4096

    classes = json.loads(BUNDLED_CLASSES.read_text(encoding="utf-8"))
    assert classes == list(DEFAULT_CLASSES)
    assert len(classes) == 32

    det = ONNXDetector(BUNDLED_ONNX, confidence_threshold=0.45, iou_threshold=0.45)

    # Dark-green field background must stay below 0.35 (zero false positives)
    bg = np.full((360, 640, 3), (28, 42, 26), dtype=np.uint8)
    assert det.detect(bg, confidence_threshold=0.35) == []

    # Real calibrated BSS token colors placed in separate cells (letterbox pad_y=140 for 640x360)
    # y_frame = row * 32 - 140 => row=6 -> y=52..84, row=10 -> y=180..212
    scene = bg.copy()
    cv2.rectangle(scene, (64, 52), (96, 84), (0, 235, 255), -1)      # golden token_link
    cv2.rectangle(scene, (192, 52), (224, 84), (40, 235, 80), -1)    # lime haste
    cv2.rectangle(scene, (320, 52), (352, 84), (255, 120, 20), -1)   # cobalt pop_star_bubble
    cv2.rectangle(scene, (448, 52), (480, 84), (30, 30, 245), -1)    # crimson vicious_spike
    cv2.rectangle(scene, (192, 180), (224, 212), (235, 45, 230), -1) # magenta gummy_morph
    cv2.rectangle(scene, (320, 180), (352, 212), (255, 245, 175), -1)# icy blue_boost / snowflake

    preds = det.detect(scene, confidence_threshold=0.45)
    labels = {p.label for p in preds}
    assert "token_link" in labels
    assert "haste" in labels
    assert "pop_star_bubble" in labels
    assert "vicious_spike" in labels
    assert "gummy_morph" in labels
    assert "blue_boost" in labels
    assert all(p.source == "onnx" for p in preds)

    # VisionDetector defaults to fused mode ("onnx+opencv") when model is bundled
    vd = VisionDetector(model_path="models/yolov8n_bss.onnx", config_dir=REPO_ROOT / "desktop")
    assert vd.mode == "fused"
    assert vd.onnx_loaded is True
    assert vd.backend == "onnx+opencv"
    assert "yolov8n_bss.onnx" in vd.loaded_models


def test_temporal_token_tracker_smoothing_and_age() -> None:
    tracker = TemporalTokenTracker(iou_threshold=0.25, ema_alpha=0.5, max_missed=2)
    f1 = [Detection("token_link", 0.9, 0.2, 0.2, 0.1, 0.1, 100, 100, 40, 40)]
    out1 = tracker.update(f1, frame_w=640, frame_h=360)
    assert len(out1) == 1
    tid = out1[0].track_id
    assert tid == 1 and out1[0].age_frames == 1

    f2 = [Detection("token_link", 0.9, 0.21, 0.21, 0.1, 0.1, 110, 104, 40, 40)]
    out2 = tracker.update(f2, frame_w=640, frame_h=360)
    assert out2[0].track_id == tid
    assert out2[0].age_frames == 2
    assert out2[0].px == 105  # EMA smoothed halfway between 100 and 110
    assert out2[0].py == 102


def test_ai_gather_all_four_hive_modes_and_precise_hold() -> None:
    for pid, preset in HIVE_PRESETS.items():
        assert preset["pattern"] == "ai_gather", pid

    # 1. Blue hive prioritizes pop_star_bubble over precise_target / triangulate
    blue = AIGatherController()
    blue.update_from_config({"automation": {"hive_color": "blue", "pattern": "ai_gather"}})
    dets = [
        {"label": "pop_star_bubble", "confidence": 0.9, "nx": 0.70, "ny": 0.45, "nw": 0.05, "nh": 0.05},
        {"label": "precise_target", "confidence": 0.9, "nx": 0.25, "ny": 0.45, "nw": 0.05, "nh": 0.05},
        {"label": "triangulate", "confidence": 0.9, "nx": 0.45, "ny": 0.75, "nw": 0.05, "nh": 0.05},
    ]
    g_blue = blue.step(dets, state="running", now=10.0)
    assert g_blue["hive_color"] == "blue"
    assert g_blue["locked_label"] == "pop_star_bubble"
    assert "d" in g_blue["move_keys"]

    # 2. Red hive prioritizes precise_target and HOLDS position when inside deadzone
    red = AIGatherController()
    red.update_from_config(
        {"automation": {"hive_color": "red", "pattern": "ai_gather", "precise_target_hold": True}}
    )
    red_dets = [
        {"label": "pop_star_bubble", "confidence": 0.9, "nx": 0.70, "ny": 0.45, "nw": 0.05, "nh": 0.05},
        {"label": "precise_target", "confidence": 0.95, "nx": 0.48, "ny": 0.48, "nw": 0.05, "nh": 0.05},
    ]
    g_red = red.step(red_dets, state="running", now=10.0)
    assert g_red["hive_color"] == "red"
    assert g_red["locked_label"] == "precise_target"
    assert g_red["move_keys"] == []
    assert g_red["action_step"] == "ai_hold:precise_target"

    # 3. White hive prioritizes triangulate
    white = AIGatherController()
    white.update_from_config({"automation": {"hive_color": "white", "pattern": "ai_gather"}})
    g_white = white.step(dets, state="running", now=10.0)
    assert g_white["hive_color"] == "white"
    assert g_white["locked_label"] == "triangulate"

    # 4. Mixed hive prioritizes token_link cleanly
    mixed = AIGatherController()
    mixed.update_from_config({"automation": {"hive_color": "mixed", "pattern": "ai_gather"}})
    mixed_dets = dets + [
        {"label": "token_link", "confidence": 0.92, "nx": 0.48, "ny": 0.20, "nw": 0.05, "nh": 0.05}
    ]
    g_mixed = mixed.step(mixed_dets, state="running", now=10.0)
    assert g_mixed["hive_color"] == "mixed"
    assert g_mixed["locked_label"] == "token_link"


def test_ai_gather_loot_sprinkler_drift_bag_toys_and_dodge() -> None:
    ctrl = AIGatherController()
    ctrl.update_from_config(
        {
            "automation": {
                "hive_color": "blue",
                "pattern": "ai_gather",
                "loot_mode": True,
                "auto_sprinkler": True,
                "sprinkler_slot": 3,
                "drift_compensation": True,
                "field_anchor": "center",
                "max_drift_studs": 10,
                "auto_convert_bag": True,
                "backpack_convert_pct": 90,
                "hotbar_toys": {
                    "snowflake": {"enabled": True, "slot": 2, "interval_sec": 30},
                    "micro_converter": {"enabled": True, "slot": 4, "interval_sec": 60},
                },
            }
        }
    )

    # Entering running emits sprinkler Space + slot 3 AND enabled toy slot 2
    g1 = ctrl.step(
        [
            {"label": "pollen_bubble", "confidence": 0.9, "nx": 0.55, "ny": 0.50, "nw": 0.05, "nh": 0.05},
            {"label": "rare_drop", "confidence": 0.9, "nx": 0.20, "ny": 0.50, "nw": 0.05, "nh": 0.05},
        ],
        state="running",
        now=100.0,
    )
    assert g1["locked_label"] == "rare_drop"  # loot_mode beats bubble
    assert {"key": "Space", "ms": 70} in g1["tap_keys"]
    assert {"key": "3", "ms": 60} in g1["tap_keys"]
    assert {"key": "2", "ms": 60} in g1["tap_keys"]

    # Second tick does NOT re-place sprinkler or re-tap snowflake inside interval
    g2 = ctrl.step([], state="running", now=101.0)
    assert g2["tap_keys"] == []

    # Drift compensation pulls player back to center anchor
    ctrl.drift_x = 25.0
    g_drift = ctrl.step([], state="running", now=102.0)
    assert g_drift["action_step"] == "ai_drift_return"
    assert "a" in g_drift["move_keys"]
    ctrl.reset_drift()

    # Full bag triggers ai_convert_bag and stops seeking
    g_bag = ctrl.step([], state="running", bag_fill_pct=94.0, now=103.0)
    assert g_bag["action_step"] == "ai_convert_bag"
    assert g_bag["move_keys"] == []

    # Exiting running resets sprinkler_placed so next start places again
    ctrl.notify_state("idle")
    assert ctrl.sprinkler_placed is False

    # Hazard dodge overrides normal seeking
    g_dodge = ctrl.step(
        [
            {"label": "hazard", "confidence": 0.95, "nx": 0.52, "ny": 0.48, "nw": 0.05, "nh": 0.05},
            {"label": "token_link", "confidence": 0.9, "nx": 0.80, "ny": 0.50, "nw": 0.05, "nh": 0.05},
        ],
        state="running",
        now=110.0,
    )
    assert g_dodge["action_step"] == "ai_dodge:hazard"
    assert "a" in g_dodge["move_keys"]

    # Bag fill meter reads synthetic HUD vs blank frame
    cap = SyntheticRobloxCapture(width=640, height=360)
    frame, _ = cap.capture()
    assert estimate_bag_fill_pct(frame) > 10.0
    assert estimate_bag_fill_pct(np.zeros((360, 640, 3), dtype=np.uint8)) == 0.0


def test_overlay_dynamic_toggle_target_vector_and_hud_calibration() -> None:
    ov = TransparentOverlay(enabled=False, opacity=0.85, force_headless=True)
    assert ov.backend_name == "headless"
    assert ov.overlay_backend == "headless"
    rect = WindowRect(found=True, client_x=0, client_y=0, client_w=640, client_h=360, is_focused=True)
    det = Detection("token_link", 0.91, 0.25, 0.25, 0.08, 0.10, 160, 90, 51, 36)
    hud_regs = {"field_play_area": {"enabled": True, "x": 0.06, "y": 0.14, "w": 0.88, "h": 0.74}}

    # ON -> draws box, vector, calibration, hive mode
    ov.set_enabled(True)
    drawn = ov.update(
        [det],
        rect,
        locked_target=det,
        hud_regions=hud_regs,
        hud_calibration=True,
        hive_mode="red",
        state="running",
    )
    assert len(drawn) == 1
    assert ov.hud_calibration is True
    assert ov.hive_mode == "RED"
    assert ov.target_vector == {
        "x1": 320,
        "y1": 180,
        "x2": 186,
        "y2": 108,
        "label": "token_link",
        "confidence": 0.91,
    }

    # OFF -> clears boxes and vector
    ov.set_enabled(False)
    assert ov.last_drawn == []
    assert ov.target_vector is None

    # ON again -> draws cleanly
    ov.set_enabled(True)
    drawn2 = ov.update([det], rect, state="running")
    assert len(drawn2) == 1
    ov.close()


def test_preview_encoding_and_capture_diagnostics() -> None:
    cap = SyntheticRobloxCapture(width=640, height=360)
    frame, _ = cap.capture()
    diag = cap.capture_diagnostics()
    assert diag["active_capture_backend"] == "synthetic"
    assert diag["frame_brightness"] > 10.0
    assert diag["is_black_frame"] is False
    assert diag["resolution_label"] == "640x360"
    assert diag["resolution_ok"] is False  # 640x360 < 1280x700

    uri = encode_preview_data_uri(
        frame,
        [{"label": "token_link", "confidence": 0.92, "px": 120, "py": 120, "pw": 32, "ph": 32}],
        locked_target={"cx": 0.25, "cy": 0.40},
        hud_regions={"field_play_area": {"enabled": True, "x": 0.06, "y": 0.14, "w": 0.88, "h": 0.74}},
        max_width=320,
    )
    assert uri.startswith("data:image/jpeg;base64,")
    raw_jpg = base64.b64decode(uri.split(",", 1)[1])
    decoded = cv2.imdecode(np.frombuffer(raw_jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert decoded is not None and decoded.shape[1] == 320 and decoded.shape[0] == 180

    win_cap = RobloxWindowCapture(capture_mode="window_direct")
    assert win_cap.capture_mode == "window_direct"
    wdiag = win_cap.capture_diagnostics()
    assert "capture_hint" in wdiag
    win_cap.close()


def test_worker_self_test_bundled_onnx_and_preview_roundtrip(tmp_path: Path) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "desktop.vision.worker", "--self-test"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr!r}\nstdout={proc.stdout!r}"
    st = json.loads(proc.stdout.strip())
    assert st["status"] == "ok"
    assert st["version"] == __version__ == "0.10.0-alpha"
    assert st["onnx_model_bundled"] is True
    assert "yolov8n_bss.onnx" in st["loaded_models"]
    assert st["overlay_backend"] in ("headless", "win32_gdi")

    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        json.dumps(
            {
                "vision": {
                    "model_path": "models/yolov8n_bss.onnx",
                    "capture_source": "synthetic",
                    "overlay_enabled": True,
                    "live_preview_enabled": True,
                },
                "automation": {"pattern": "ai_gather", "hive_color": "red"},
            }
        ),
        encoding="utf-8",
    )
    worker = VisionWorker(
        ws_url="ws://127.0.0.1:1/ws/vision",
        config_path=cfg_path,
        source_override="synthetic",
        no_overlay=False,
    )
    try:
        hello = worker._hello_payload()
        assert hello["onnx_model_bundled"] is True
        assert hello["onnx_loaded"] is True
        assert worker.detector.backend == "onnx+opencv"
        assert worker.overlay.enabled is True

        # Dynamic config_update toggles overlay OFF -> ON
        worker.apply_config_update({"vision": {"overlay_enabled": False, "capture_source": "synthetic"}})
        assert worker.overlay.enabled is False
        worker.apply_config_update({"vision": {"overlay_enabled": True, "capture_source": "synthetic"}})
        assert worker.overlay.enabled is True

        # capture_preview gameplay action returns valid JPEG data URI immediately
        class _FakeWS:
            def __init__(self, msgs: list[str]) -> None:
                self._msgs = msgs
                self.sent: list[dict[str, Any]] = []

            def __aiter__(self):
                return self

            async def __anext__(self) -> str:
                if not self._msgs:
                    raise StopAsyncIteration
                return self._msgs.pop(0)

            async def send(self, text: str) -> None:
                self.sent.append(json.loads(text))

        ws = _FakeWS(
            [
                json.dumps({"type": "gameplay_action", "action": "capture_preview", "payload": {}}),
                json.dumps({"type": "shutdown"}),
            ]
        )
        asyncio.run(worker._listener_loop(ws))
        assert len(ws.sent) == 1
        msg = ws.sent[0]
        assert msg["action_result"]["ok"] is True
        assert msg["preview_frame"].startswith("data:image/jpeg;base64,")
        assert msg["action_result"]["result"]["preview_frame"].startswith("data:image/jpeg;base64,")
        assert "preview_frame" not in msg["gameplay"]
        assert "vision_health" in msg and msg["vision_health"]["onnx_loaded"] is True
        assert "ai_guidance" in msg and msg["ai_guidance"]["hive_color"] == "red"
    finally:
        worker.close()
