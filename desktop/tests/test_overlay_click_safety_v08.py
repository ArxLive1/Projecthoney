"""Tests for v0.8.0-alpha overlay click-safety gating, cutout math, and preview omission.

Credits: ARX
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest

from desktop.vision.capture import WindowRect
from desktop.vision.detector import Detection
from desktop.vision.gameplay import GameplayEngine
from desktop.vision.overlay import (
    _HTTRANSPARENT,
    _MA_NOACTIVATE,
    _OVERLAY_EX_STYLE,
    _WIN32_COLORKEY_REF,
    _WM_MOUSEACTIVATE,
    _WM_NCHITTEST,
    TransparentOverlay,
    compute_cutout_rects,
    should_display_overlay,
)
from desktop.vision.worker import VisionWorker


def _focused_rect(**overrides: Any) -> WindowRect:
    base = {
        "found": True,
        "hwnd": 0x1234,
        "title": "Roblox",
        "client_x": 100,
        "client_y": 50,
        "client_w": 1280,
        "client_h": 720,
        "is_focused": True,
        "is_minimized": False,
    }
    base.update(overrides)
    return WindowRect(**base)


@pytest.mark.parametrize(
    ("name", "enabled", "emergency_stopped", "rect", "state", "hud_calibration", "expected"),
    [
        ("idle_focused", True, False, _focused_rect(), "idle", False, True),
        ("paused_focused", True, False, _focused_rect(), "paused", False, True),
        ("paused_focus_loss_focused", True, False, _focused_rect(), "paused_focus_loss", False, True),
        ("paused_focus_loss_unfocused", True, False, _focused_rect(is_focused=False), "paused_focus_loss", False, False),
        ("stopped_focused", True, False, _focused_rect(), "stopped", False, True),
        ("emergency_stopped_state_flag_false", True, False, _focused_rect(), "emergency_stopped", False, False),
        ("unfocused_running", True, False, _focused_rect(is_focused=False), "running", False, False),
        ("unfocused_hud_cal", True, False, _focused_rect(is_focused=False), "idle", True, False),
        ("not_found_running", True, False, _focused_rect(found=False), "running", False, False),
        ("not_found_hud_cal", True, False, _focused_rect(found=False), "idle", True, False),
        ("minimized_running", True, False, _focused_rect(is_minimized=True), "running", False, False),
        ("minimized_hud_cal", True, False, _focused_rect(is_minimized=True), "idle", True, False),
        ("zero_width", True, False, _focused_rect(client_w=0), "running", False, False),
        ("zero_height", True, False, _focused_rect(client_h=0), "running", False, False),
        ("negative_size", True, False, _focused_rect(client_w=-10, client_h=720), "running", False, False),
        ("emergency_stopped_running", True, True, _focused_rect(), "running", False, False),
        ("emergency_stopped_hud_cal", True, True, _focused_rect(), "idle", True, False),
        ("disabled_running", False, False, _focused_rect(), "running", False, False),
        ("disabled_hud_cal", False, False, _focused_rect(), "idle", True, False),
        ("running_and_focused", True, False, _focused_rect(), "running", False, True),
        ("running_case_and_ws", True, False, _focused_rect(), "  Running  ", False, True),
        ("hud_calibration_and_focused_idle", True, False, _focused_rect(), "idle", True, True),
        ("hud_calibration_and_focused_paused", True, False, _focused_rect(), "paused", True, True),
        ("running_and_hud_calibration_focused", True, False, _focused_rect(), "running", True, True),
    ],
)
def test_should_display_overlay_matrix(
    name: str,
    enabled: bool,
    emergency_stopped: bool,
    rect: WindowRect,
    state: str,
    hud_calibration: bool,
    expected: bool,
) -> None:
    assert (
        should_display_overlay(
            enabled=enabled,
            emergency_stopped=emergency_stopped,
            rect=rect,
            state=state,
            hud_calibration=hud_calibration,
        )
        is expected
    ), name


def test_win32_clickthrough_constants_and_overlay_gating() -> None:
    assert _WM_NCHITTEST == 0x0084
    assert _HTTRANSPARENT == -1
    assert _WM_MOUSEACTIVATE == 0x0021
    assert _MA_NOACTIVATE == 3
    assert _WIN32_COLORKEY_REF == 0x00010101
    # WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
    assert _OVERLAY_EX_STYLE == (0x00080000 | 0x00000020 | 0x00000008 | 0x00000080 | 0x08000000)

    ov = TransparentOverlay(enabled=True, opacity=0.85, force_headless=True)
    det = Detection("token_link", 0.9, 0.2, 0.2, 0.1, 0.1, 100, 100, 40, 40)

    # Focused Roblox shows live token overlay even while idle or paused.
    assert len(ov.update([det], _focused_rect(), state="idle")) == 1
    assert len(ov.update([det], _focused_rect(), state="paused")) == 1

    # Unfocused clears immediately and draws nothing.
    assert ov.update([det], _focused_rect(is_focused=False), state="running") == []
    assert ov.last_drawn == []

    # Running + focused draws normally with target lock line.
    drawn = ov.update([det], _focused_rect(), state="running", locked_target=det)
    assert len(drawn) == 1
    assert ov.target_vector is not None

    # Disabling (F2) or emergency stop (F3) clears immediately even during HUD calibration.
    assert ov.update([det], _focused_rect(), state="idle", hud_calibration=True, emergency_stopped=True) == []
    assert ov.last_drawn == []
    assert ov.target_vector is None
    assert ov.update([det], _focused_rect(), state="emergency_stopped") == []

    # HUD calibration shows when idle while Roblox is focused and not E-stopped.
    drawn_cal = ov.update([det], _focused_rect(), state="idle", hud_calibration=True)
    assert len(drawn_cal) == 1

    ov.set_enabled(False)
    assert ov.last_drawn == []
    ov.close()


def test_compute_cutout_rects_math() -> None:
    overlay_rect = WindowRect(found=True, client_x=100, client_y=50, client_w=1000, client_h=600)
    windows = [
        # Non-matching title ignored even if overlapping
        ("Discord", (150, 100, 500, 400)),
        # Partial top-left overlap clipped to overlay bounds and translated to local coords
        ("Projecthoney Desktop", (50, 20, 350, 250)),
        # Fully inside overlap (with suffix title)
        ("Projecthoney Desktop - Studio", (800, 300, 950, 500)),
        # Disjoint matching window ignored
        ("Projecthoney Desktop Mini", (1200, 50, 1500, 400)),
        # Touching edge only (zero-width intersection) ignored
        ("Projecthoney Desktop Edge", (1100, 100, 1300, 300)),
        # Inverted/empty rect ignored
        ("Projecthoney Desktop Empty", (400, 400, 400, 500)),
    ]
    cutouts = compute_cutout_rects(overlay_rect, windows)
    assert cutouts == [
        (0, 0, 250, 200),
        (700, 250, 850, 450),
    ]

    # Tuple (x, y, w, h) overlay_rect form produces the same math.
    assert compute_cutout_rects((100, 50, 1000, 600), windows) == cutouts
    # Empty overlay bounds yield no cutouts.
    assert compute_cutout_rects((0, 0, 0, 600), windows) == []
    assert compute_cutout_rects(_focused_rect(client_w=0), windows) == []


def test_gameplay_snapshot_omits_preview_frame() -> None:
    engine = GameplayEngine({})
    sample_uri = "data:image/jpeg;base64,/9j/4AAQSkZJRg=="
    engine.set_preview_frame(sample_uri)

    assert engine.get_preview_frame() == sample_uri
    snap = engine.snapshot()
    assert "preview_frame" not in snap


def test_worker_omits_stale_preview_and_clears_overlay_on_state_update(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        json.dumps(
            {
                "vision": {
                    "model_path": "models/yolov8n_bss.onnx",
                    "capture_source": "synthetic",
                    "overlay_enabled": True,
                    "hud_calibration_overlay": False,
                },
                "automation": {"pattern": "ai_gather", "hive_color": "blue"},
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
        cached = "data:image/jpeg;base64,cached"
        worker._last_preview_frame = cached
        worker.gameplay.set_preview_frame(cached)

        rect = _focused_rect()
        # No preview_uri on 30 Hz tick -> preview_frame omitted from payload and gameplay snapshot.
        p_tick = worker._build_detections_payload(
            rect=rect, objects=[], fps=30.0, infer_ms=2.0, preview_frame=""
        )
        assert "preview_frame" not in p_tick
        assert "preview_frame" not in p_tick["gameplay"]

        # Fresh preview_uri -> top-level payload["preview_frame"] included, gameplay snapshot still omits it.
        fresh = "data:image/jpeg;base64,fresh"
        p_fresh = worker._build_detections_payload(
            rect=rect, objects=[], fps=30.0, infer_ms=2.0, preview_frame=fresh
        )
        assert p_fresh["preview_frame"] == fresh
        assert "preview_frame" not in p_fresh["gameplay"]

        # Seed overlay drawn boxes, then send non-running state_update -> clears immediately.
        worker.overlay.update(
            [Detection("token_link", 0.9, 0.2, 0.2, 0.1, 0.1, 100, 100, 40, 40)],
            rect,
            state="running",
        )
        assert len(worker.overlay.last_drawn) == 1

        class _FakeWS:
            def __init__(self, msgs: list[str]) -> None:
                self._msgs = msgs

            def __aiter__(self):
                return self

            async def __anext__(self) -> str:
                if not self._msgs:
                    raise StopAsyncIteration
                return self._msgs.pop(0)

            async def send(self, _text: str) -> None:
                pass

        asyncio.run(
            worker._listener_loop(
                _FakeWS(
                    [
                        json.dumps({"type": "state_update", "state": "idle", "emergency_stopped": False}),
                        json.dumps({"type": "shutdown"}),
                    ]
                )
            )
        )
        assert worker.overlay.last_drawn == []
        assert worker.overlay.target_vector is None
    finally:
        worker.close()
