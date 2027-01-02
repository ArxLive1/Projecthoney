"""Unit tests for DPI helpers, multi-monitor clamping, and capture backends.

Credits: ARX
"""

from __future__ import annotations

import numpy as np
import pytest

from desktop.vision import __credits__, __version__
from desktop.vision.capture import (
    RobloxWindowCapture,
    SyntheticRobloxCapture,
    WindowRect,
    clamp_capture_region,
    compute_scale_factor,
    enable_dpi_awareness,
    logical_to_physical_rect,
    resolve_region_box,
)


def test_package_metadata_credits_arx() -> None:
    assert __version__ == "0.10.0-alpha"
    assert __credits__ == "ARX"


@pytest.mark.parametrize(
    ("dpi", "expected"),
    [
        (96, 1.0),
        (120, 1.25),
        (144, 1.5),
        (168, 1.75),
        (192, 2.0),
        (0, 1.0),
        (-96, 1.0),
    ],
)
def test_compute_scale_factor(dpi: int, expected: float) -> None:
    assert compute_scale_factor(dpi) == pytest.approx(expected)


def test_logical_to_physical_rect() -> None:
    assert logical_to_physical_rect((100, 200, 640, 360), 1.5) == (150, 300, 960, 540)
    assert logical_to_physical_rect((-100, 50, 400, 300), 1.25) == (-125, 62, 500, 375)
    assert logical_to_physical_rect({"x": 10, "y": 20, "w": 100, "h": 50}, 2.0) == (
        20,
        40,
        200,
        100,
    )
    assert logical_to_physical_rect((10, 20, 100, 50), 0.0) == (10, 20, 100, 50)


def test_clamp_capture_region_negative_multi_monitor() -> None:
    # Left monitor spans [-1920, 0), primary spans [0, 1920) -> virtual width 3840
    virtual = {"left": -1920, "top": -100, "width": 3840, "height": 1180}

    # Window fully on negative-coordinate secondary monitor
    clamped = clamp_capture_region((-1600, 50, 800, 600), virtual)
    assert clamped == {"left": -1600, "top": 50, "width": 800, "height": 600}

    # Window hanging off left and top edges of virtual desktop
    clamped_edge = clamp_capture_region((-2100, -250, 500, 400), virtual)
    assert clamped_edge == {"left": -1920, "top": -100, "width": 320, "height": 250}

    # Window hanging off right/bottom edges
    clamped_rb = clamp_capture_region((1700, 900, 500, 400), virtual)
    assert clamped_rb == {"left": 1700, "top": 900, "width": 220, "height": 180}

    # Completely out of bounds returns None so mss is never called with invalid bounds
    assert clamp_capture_region((-3000, 0, 500, 500), virtual) is None
    assert clamp_capture_region((2500, 0, 500, 500), virtual) is None
    assert clamp_capture_region((0, 0, 0, 500), virtual) is None

    # WindowRect overload
    wr = WindowRect(found=True, client_x=-800, client_y=10, client_w=640, client_h=360)
    assert clamp_capture_region(wr, virtual) == {
        "left": -800,
        "top": 10,
        "width": 640,
        "height": 360,
    }


def test_resolve_region_box_clamping() -> None:
    rect = WindowRect(found=True, client_x=100, client_y=200, client_w=640, client_h=360)
    field_roi = {"x": 0.06, "y": 0.14, "w": 0.88, "h": 0.74}
    px, py, pw, ph = resolve_region_box(rect, field_roi)
    assert px == 38
    assert py == 50
    assert pw == 564
    assert ph == 267
    assert 0 <= px and px + pw <= 640
    assert 0 <= py and py + ph <= 360

    sx, sy, sw, sh = resolve_region_box(rect, field_roi, screen_space=True)
    assert sx == 138 and sy == 250 and sw == pw and sh == ph

    # Out-of-range normalized values clamp safely within client rect
    assert resolve_region_box(rect, {"x": -0.5, "y": 0.8, "w": 2.0, "h": 0.5}) == (
        0,
        288,
        640,
        72,
    )
    assert resolve_region_box((0, 0, 0, 0), field_roi) == (0, 0, 0, 0)


def test_synthetic_roblox_capture_shape_dtype_and_motion() -> None:
    cap = SyntheticRobloxCapture(width=640, height=360)
    try:
        frame1, rect1 = cap.capture()
        frame2, rect2 = cap.capture()
    finally:
        cap.close()

    assert rect1.found is True
    assert rect1.client_w == 640 and rect1.client_h == 360
    assert rect1.dpi == 96 and rect1.scale_factor == 1.0
    assert rect1.is_focused is True and rect1.is_minimized is False
    assert rect2.found is True

    assert frame1.shape == (360, 640, 3)
    assert frame1.dtype == np.uint8
    assert frame2.shape == (360, 640, 3)
    assert frame2.dtype == np.uint8

    # Confirm objects move between consecutive frames
    diff = np.abs(frame2.astype(np.int16) - frame1.astype(np.int16))
    assert int(diff.sum()) > 1000


def test_enable_dpi_awareness_and_headless_fallback() -> None:
    mode = enable_dpi_awareness()
    assert isinstance(mode, str) and len(mode) > 0

    cap = RobloxWindowCapture()
    try:
        frame, rect = cap.capture()
    finally:
        cap.close()

    assert isinstance(rect, WindowRect)
    if not rect.found:
        assert frame is None
    data = rect.to_dict()
    assert "scale_factor" in data
    assert isinstance(data["hwnd"], str)
    assert WindowRect(hwnd=0x1234).to_dict()["hwnd"] == "0x1234"
