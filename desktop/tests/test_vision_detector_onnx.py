"""Unit tests for ONNX YOLO decoding (real protobuf models), Hybrid CV, NMS, and overlay.

Credits: ARX
Constructs minimal valid opset-13 ONNX protobuf graphs without requiring the
external `onnx` package, and runs them inside onnxruntime.InferenceSession.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from desktop.vision.capture import SyntheticRobloxCapture, WindowRect
from desktop.vision.detector import (
    Detection,
    HybridCVDetector,
    ONNXDetector,
    VisionDetector,
    letterbox_bgr,
    nms_boxes,
)
from desktop.vision.overlay import TransparentOverlay


# --- Minimal protobuf wire encoder for valid opset-13 ONNX models ---


def _varint(value: int) -> bytes:
    if value < 0:
        value &= (1 << 64) - 1
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    return bytes(out)


def _field_varint(field_num: int, value: int) -> bytes:
    return _varint((field_num << 3) | 0) + _varint(value)


def _field_bytes(field_num: int, data: bytes) -> bytes:
    return _varint((field_num << 3) | 2) + _varint(len(data)) + data


def _field_str(field_num: int, text: str) -> bytes:
    return _field_bytes(field_num, text.encode("utf-8"))


def _tensor_proto(name: str, arr: np.ndarray) -> bytes:
    arr_f32 = np.ascontiguousarray(arr, dtype=np.float32)
    parts = b""
    for dim in arr_f32.shape:
        parts += _field_varint(1, int(dim))  # dims
    parts += _field_varint(2, 1)  # data_type = FLOAT (1)
    if name:
        parts += _field_str(8, name)
    parts += _field_bytes(9, arr_f32.tobytes())  # raw_data
    return parts


def _value_info_proto(name: str, shape: tuple[int, ...]) -> bytes:
    dims = b"".join(_field_bytes(1, _field_varint(1, int(d))) for d in shape)
    tensor_shape = dims
    tensor_type = _field_varint(1, 1) + _field_bytes(2, tensor_shape)  # FLOAT
    type_proto = _field_bytes(1, tensor_type)
    return _field_str(1, name) + _field_bytes(2, type_proto)


def _attr_ints(name: str, values: list[int]) -> bytes:
    parts = _field_str(1, name)
    for v in values:
        parts += _field_varint(8, v)
    parts += _field_varint(20, 7)  # AttributeType.INTS
    return parts


def _attr_int(name: str, value: int) -> bytes:
    return _field_str(1, name) + _field_varint(3, value) + _field_varint(20, 2)  # AttributeType.INT


def _node_proto(
    op_type: str,
    inputs: list[str],
    outputs: list[str],
    name: str,
    attrs: list[bytes] | None = None,
) -> bytes:
    parts = b""
    for inp in inputs:
        parts += _field_str(1, inp)
    for out in outputs:
        parts += _field_str(2, out)
    parts += _field_str(3, name)
    parts += _field_str(4, op_type)
    for attr in attrs or ():
        parts += _field_bytes(5, attr)
    return parts


def _build_constant_output_yolo_onnx(output_tensor: np.ndarray, *, input_size: int = 640) -> bytes:
    """Build a valid opset-13 ONNX model: images [1,3,S,S] -> ReduceMean*0 + const -> output0."""
    const_zero = _tensor_proto("const_zero", np.array(0.0, dtype=np.float32))
    const_out = _tensor_proto("const_out", np.asarray(output_tensor, dtype=np.float32))

    n_mean = _node_proto(
        "ReduceMean",
        ["images"],
        ["mean_val"],
        "reduce_mean",
        attrs=[_attr_ints("axes", [0, 1, 2, 3]), _attr_int("keepdims", 0)],
    )
    n_mul = _node_proto("Mul", ["mean_val", "const_zero"], ["zero_scalar"], "zero_mul")
    n_add = _node_proto("Add", ["zero_scalar", "const_out"], ["output0"], "add_const")

    graph = (
        _field_bytes(1, n_mean)
        + _field_bytes(1, n_mul)
        + _field_bytes(1, n_add)
        + _field_str(2, "synthetic_yolo_test")
        + _field_bytes(5, const_zero)
        + _field_bytes(5, const_out)
        + _field_bytes(11, _value_info_proto("images", (1, 3, input_size, input_size)))
        + _field_bytes(12, _value_info_proto("output0", tuple(int(d) for d in output_tensor.shape)))
    )
    opset = _field_str(1, "") + _field_varint(2, 13)
    model = _field_varint(1, 7) + _field_bytes(7, graph) + _field_bytes(8, opset)
    return model


def test_letterbox_bgr_geometry_and_dtype() -> None:
    frame = np.zeros((360, 640, 3), dtype=np.uint8)
    tensor, scale, pad_x, pad_y = letterbox_bgr(frame, size=640)
    assert tensor.shape == (1, 3, 640, 640)
    assert tensor.dtype == np.float32
    assert scale == pytest.approx(1.0)
    assert pad_x == 0
    assert pad_y == 140  # (640 - 360) // 2
    # Top padding region must be 114/255 normalized
    assert tensor[0, 0, 0, 0] == pytest.approx(114.0 / 255.0, abs=1e-3)
    # Center frame pixel must be 0.0
    assert tensor[0, 0, 320, 320] == pytest.approx(0.0, abs=1e-5)


def test_nms_prefers_onnx_over_cv_on_confidence_tie() -> None:
    cv_det = Detection("token_link", 0.80, 0.2, 0.2, 0.1, 0.1, 128, 72, 64, 36, "field_play_area", "opencv")
    onnx_det = Detection("token_link", 0.80, 0.2, 0.2, 0.1, 0.1, 128, 72, 64, 36, "field_play_area", "onnx")
    other = Detection("hazard", 0.70, 0.7, 0.6, 0.1, 0.1, 448, 216, 64, 36, "field_play_area", "opencv")
    kept = nms_boxes([cv_det, onnx_det, other], iou_threshold=0.45)
    assert len(kept) == 2
    assert kept[0].source == "onnx"
    assert kept[1].label == "hazard"


def test_onnx_detector_end_to_end_1_n_6(tmp_path: Path) -> None:
    # For 640x360 frame letterboxed into 640x640: scale=1.0, pad_x=0, pad_y=140
    # Box at letterbox (100, 240, 160, 300) -> client (100, 100, 160, 160)
    output = np.array(
        [
            [
                [100.0, 240.0, 160.0, 300.0, 0.91, 0.0],  # high conf cls 0
                [102.0, 242.0, 162.0, 302.0, 0.65, 0.0],  # overlapping duplicate (NMS drops)
                [400.0, 200.0, 440.0, 260.0, 0.22, 1.0],  # below conf_thresh 0.40
                [300.0, 260.0, 350.0, 310.0, 0.84, 1.0],  # kept cls 1
            ]
        ],
        dtype=np.float32,
    )
    model_path = tmp_path / "mini_e2e.onnx"
    model_path.write_bytes(_build_constant_output_yolo_onnx(output))
    (tmp_path / "mini_e2e.classes.json").write_text(
        json.dumps(["token_link", "beesmas_snowflake"]), encoding="utf-8"
    )

    det = ONNXDetector(model_path, confidence_threshold=0.40, iou_threshold=0.45)
    frame = np.zeros((360, 640, 3), dtype=np.uint8)
    results = det.detect(frame)

    assert len(results) == 2
    assert results[0].label == "token_link"
    assert results[0].source == "onnx"
    assert results[0].confidence == pytest.approx(0.91, abs=1e-3)
    assert (results[0].px, results[0].py, results[0].pw, results[0].ph) == (100, 100, 60, 60)
    assert results[0].nx == pytest.approx(100.0 / 640.0, abs=1e-3)
    assert results[0].ny == pytest.approx(100.0 / 360.0, abs=1e-3)

    assert results[1].label == "beesmas_snowflake"
    assert (results[1].px, results[1].py, results[1].pw, results[1].ph) == (300, 120, 50, 50)


def test_onnx_detector_anchor_free_1_4c_n(tmp_path: Path) -> None:
    # 4 coords + 2 classes = 6 channels, 3 anchors -> shape [1, 6, 3]
    # Note: last dim is 3 (!= 6), triggering anchor-free YOLO decoder
    raw = np.array(
        [
            [
                [200.0, 202.0, 500.0],  # cx
                [300.0, 302.0, 260.0],  # cy
                [80.0, 80.0, 60.0],     # w
                [60.0, 60.0, 60.0],     # h
                [0.88, 0.55, 0.10],     # class 0 score
                [0.05, 0.04, 0.77],     # class 1 score
            ]
        ],
        dtype=np.float32,
    )
    model_path = tmp_path / "mini_yolo.onnx"
    model_path.write_bytes(_build_constant_output_yolo_onnx(raw))
    (tmp_path / "mini_yolo.classes.json").write_text(
        json.dumps(["token_link", "hazard"]), encoding="utf-8"
    )

    wrapper = VisionDetector(model_path=model_path, hybrid_cv_fallback=False, confidence_threshold=0.40)
    assert wrapper.onnx_loaded is True
    assert wrapper.backend == "onnx"
    assert wrapper.loaded_models == ["mini_yolo.onnx"]

    frame = np.zeros((360, 640, 3), dtype=np.uint8)
    results = wrapper.detect(frame)

    assert len(results) == 2
    assert results[0].label == "token_link"
    # Letterbox pad_y=140: cx=200,w=80 -> x=[160,240]; cy=300,h=60 -> y_lb=[270,330] -> y=[130,190]
    assert (results[0].px, results[0].py, results[0].pw, results[0].ph) == (160, 130, 80, 60)
    assert results[1].label == "hazard"
    assert (results[1].px, results[1].py, results[1].pw, results[1].ph) == (470, 90, 60, 60)


def test_hybrid_cv_detector_on_synthetic_capture() -> None:
    cap = SyntheticRobloxCapture(width=640, height=360)
    try:
        frame, _ = cap.capture()
    finally:
        cap.close()

    detector = HybridCVDetector(confidence_threshold=0.40, iou_threshold=0.45)
    results = detector.detect(frame)
    labels = {d.label for d in results}

    assert len(results) >= 4
    assert "token_link" in labels
    assert "rare_drop" in labels
    assert "beesmas_snowflake" in labels
    assert "hazard" in labels
    for det in results:
        assert det.source == "opencv"
        assert 0.40 <= det.confidence <= 1.0
        assert 0.0 <= det.nx <= 1.0 and 0.0 <= det.ny <= 1.0
        assert 0.0 < det.nw <= 1.0 and 0.0 < det.nh <= 1.0
        assert det.region == "field_play_area"


def test_transparent_overlay_headless_mode() -> None:
    overlay = TransparentOverlay(enabled=False, opacity=0.88, force_headless=True)
    assert overlay.is_headless is True
    assert overlay.enabled is False

    det = Detection("token_link", 0.85, 0.25, 0.30, 0.08, 0.12, 160, 108, 51, 43, "field_play_area", "opencv")
    rect = WindowRect(found=True, client_x=10, client_y=20, client_w=640, client_h=360, is_focused=True)

    # Disabled overlay draws nothing
    assert overlay.update([det], rect, state="running") == []
    assert overlay.last_drawn == []

    # Enable, adjust opacity, draw, then disable
    overlay.set_opacity(0.65)
    assert overlay.opacity == pytest.approx(0.65)
    overlay.set_enabled(True)
    drawn = overlay.update([det], rect, state="running")
    assert len(drawn) == 1
    assert drawn[0]["label"] == "token_link"
    assert drawn[0]["x1"] == 160 and drawn[0]["y1"] == 108
    assert drawn[0]["x2"] == 211 and drawn[0]["y2"] == 151
    assert len(overlay.last_drawn) == 1

    overlay.set_enabled(False)
    assert overlay.last_drawn == []
    overlay.close()
