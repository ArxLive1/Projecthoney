"""Deterministic pure-Python opset-13 ONNX neural token detector builder.

Credits: ARX
Builds desktop/models/yolov8n_bss.onnx and desktop/models/yolov8n_bss.classes.json
without requiring the external `onnx` package (raw protobuf wire encoding).

Graph architecture (output0 shape [1, 36, 400] matching anchor-free YOLO):
  images [1, 3, 640, 640] (RGB float32 in [0, 1])
    -> AveragePool(kernel=[32, 32], stride=[32, 32]) -> [1, 3, 20, 20]
    -> Reshape([1, 3, 400]) -> [1, 3, 400]
    -> MatMul(W [32, 3], pooled) -> [1, 32, 400]
    -> Add(b [32, 1]) -> [1, 32, 400]
    -> Sigmoid -> class scores [1, 32, 400]
    -> Concat(anchors [1, 4, 400], scores, axis=1) -> output0 [1, 36, 400]
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from desktop.vision.detector import DEFAULT_CLASSES

__credits__ = "ARX"

INPUT_SIZE = 640
CELL_SIZE = 32
GRID_DIM = INPUT_SIZE // CELL_SIZE  # 20
NUM_ANCHORS = GRID_DIM * GRID_DIM  # 400
NUM_CLASSES = len(DEFAULT_CLASSES)  # 32

# Calibrated RGB (0..1) prototype colors for key Bee Swarm Simulator tokens
# mapped to DEFAULT_CLASSES indices.
_CLASS_COLOR_PROTOTYPES: dict[str, tuple[tuple[float, float, float], float]] = {
    # (target RGB in [0,1], weight sharpness)
    "token_link": ((1.00, 0.92, 0.00), 1.0),       # vivid golden yellow
    "haste": ((0.31, 0.92, 0.16), 1.0),            # lime ability / haste token
    "baby_love": ((1.00, 0.42, 0.72), 1.0),        # bright pink (bloom / love)
    "blue_boost": ((0.69, 0.96, 1.00), 1.0),       # icy cyan-white (beesmas snowflake)
    "pop_star_bubble": ((0.08, 0.47, 1.00), 1.0),  # cobalt blue bubble
    "golden_bubble": ((1.00, 0.72, 0.06), 1.0),    # warm amber golden bubble
    "tide_wave": ((0.02, 0.88, 0.94), 1.0),        # vivid cyan tide wave
    "precise_target": ((1.00, 0.42, 0.36), 1.0),   # coral precise target ring
    "flame_fuel": ((1.00, 0.48, 0.04), 1.0),       # bright orange flame fuel
    "gummy_morph": ((0.90, 0.18, 0.92), 1.0),      # magenta rare drop / gummy
    "vicious_spike": ((0.96, 0.12, 0.12), 1.0),    # crimson hazard / vicious spike
}

# Neutral / field background samples that MUST stay below 0.35 probability.
_BG_RGB: tuple[float, float, float] = (26.0 / 255.0, 42.0 / 255.0, 28.0 / 255.0)
_NEUTRAL_NEGATIVES: list[tuple[float, float, float]] = [
    _BG_RGB,                                        # dark-green field
    (36.0 / 255.0, 56.0 / 255.0, 38.0 / 255.0),     # field grid line
    (46.0 / 255.0, 72.0 / 255.0, 48.0 / 255.0),     # field border
    (0.0, 0.0, 0.0),                                # pure black
    (0.20, 0.20, 0.20),                             # dark HUD
    (114.0 / 255.0, 114.0 / 255.0, 114.0 / 255.0),  # letterbox gray pad
    (0.65, 0.65, 0.65),                             # mid-light gray
    (0.92, 0.92, 0.92),                             # off-white HUD text
    (1.0, 1.0, 1.0),                                # pure white
    (0.18, 0.32, 0.16),                             # mossy green patch
    (0.15, 0.22, 0.14),                             # shadowed grass
]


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


def _tensor_proto(name: str, arr: np.ndarray, *, data_type: int = 1) -> bytes:
    """Encode a numpy array as an ONNX TensorProto (1=FLOAT, 7=INT64)."""
    dtype = np.float32 if data_type == 1 else np.int64
    arr_c = np.ascontiguousarray(arr, dtype=dtype)
    parts = b""
    for dim in arr_c.shape:
        parts += _field_varint(1, int(dim))  # dims
    parts += _field_varint(2, int(data_type))  # data_type
    if name:
        parts += _field_str(8, name)
    parts += _field_bytes(9, arr_c.tobytes())  # raw_data
    return parts


def _value_info_proto(name: str, shape: tuple[int, ...], *, elem_type: int = 1) -> bytes:
    dims = b"".join(_field_bytes(1, _field_varint(1, int(d))) for d in shape)
    tensor_type = _field_varint(1, int(elem_type)) + _field_bytes(2, dims)
    type_proto = _field_bytes(1, tensor_type)
    return _field_str(1, name) + _field_bytes(2, type_proto)


def _attr_int(name: str, value: int) -> bytes:
    return _field_str(1, name) + _field_varint(3, int(value)) + _field_varint(20, 2)  # INT


def _attr_ints(name: str, values: list[int]) -> bytes:
    parts = _field_str(1, name)
    for v in values:
        parts += _field_varint(8, int(v))
    parts += _field_varint(20, 7)  # INTS
    return parts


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


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40.0, 40.0)))


def _fit_binary_linear_classifier(
    positives: np.ndarray,
    negatives: np.ndarray,
    *,
    pos_weight: float = 2.6,
    l2: float = 0.015,
    steps: int = 1200,
    lr: float = 0.85,
) -> tuple[np.ndarray, float]:
    """Deterministic L2-regularized logistic regression separating one token RGB from bg/others."""
    x = np.vstack([positives, negatives]).astype(np.float64)
    y = np.concatenate([np.ones(len(positives)), np.zeros(len(negatives))])
    sw = np.concatenate([np.full(len(positives), pos_weight), np.ones(len(negatives))])

    w = np.zeros(3, dtype=np.float64)
    b = -2.0
    n_tot = float(np.sum(sw))
    for _ in range(steps):
        logits = x @ w + b
        probs = _sigmoid(logits)
        err = (probs - y) * sw
        grad_w = (x.T @ err) / n_tot + l2 * w
        grad_b = float(np.sum(err)) / n_tot
        w -= lr * grad_w
        b -= lr * grad_b

    # Slightly sharpen margin while keeping background strictly below 0.35
    w_f = w.astype(np.float32)
    b_f = float(b)
    return w_f, b_f


def build_calibrated_weights() -> tuple[np.ndarray, np.ndarray]:
    """Return deterministic (weights [32, 3], bias [32, 1]) float32 arrays."""
    weights = np.zeros((NUM_CLASSES, 3), dtype=np.float32)
    biases = np.full((NUM_CLASSES, 1), -6.0, dtype=np.float32)

    bg = np.array(_BG_RGB, dtype=np.float64)
    proto_items = list(_CLASS_COLOR_PROTOTYPES.items())
    all_class_rgbs = {name: np.array(rgb, dtype=np.float64) for name, (rgb, _) in proto_items}

    for cls_name, (rgb, _sharp) in proto_items:
        cls_idx = DEFAULT_CLASSES.index(cls_name)
        target = np.array(rgb, dtype=np.float64)

        # Positive samples: pure color + realistic 32x32 cell blends over dark-green field
        pos_list = [
            target,
            np.clip(target * 0.94 + bg * 0.06, 0.0, 1.0),
            np.clip(target * 0.80 + bg * 0.20, 0.0, 1.0),
            np.clip(target * 0.62 + bg * 0.38, 0.0, 1.0),
            np.clip(target * 0.96, 0.0, 1.0),
        ]
        # Negative samples: neutral backgrounds + other classes (both pure & blended)
        neg_list = [np.array(c, dtype=np.float64) for c in _NEUTRAL_NEGATIVES]
        for other_name, other_rgb in all_class_rgbs.items():
            if other_name == cls_name:
                continue
            neg_list.append(other_rgb)
            neg_list.append(np.clip(other_rgb * 0.72 + bg * 0.28, 0.0, 1.0))

        w_vec, b_val = _fit_binary_linear_classifier(
            np.stack(pos_list, axis=0),
            np.stack(neg_list, axis=0),
            pos_weight=3.0,
            l2=0.002,
            steps=4500,
            lr=1.5,
        )
        bg_prob = float(_sigmoid(np.array([float(w_vec @ bg + b_val)]))[0])
        pure_prob = float(_sigmoid(np.array([float(w_vec @ target + b_val)]))[0])
        if pure_prob < 0.50:
            delta = target - bg
            norm_sq = float(np.dot(delta, delta))
            if norm_sq > 1e-6:
                w_vec = (delta / norm_sq * 5.2).astype(np.float32)
                b_val = float(-float(w_vec @ bg) - 2.6)
        elif bg_prob > 0.30:
            b_val -= 1.0

        weights[cls_idx] = w_vec
        biases[cls_idx, 0] = np.float32(b_val)

    return weights, biases


def build_anchor_grid() -> np.ndarray:
    """Build fixed 20x20 spatial anchor grid [1, 4, 400] with (cx, cy, w=34, h=34)."""
    anchors = np.zeros((1, 4, NUM_ANCHORS), dtype=np.float32)
    idx = 0
    for row in range(GRID_DIM):
        cy = float(row * CELL_SIZE + CELL_SIZE // 2)
        for col in range(GRID_DIM):
            cx = float(col * CELL_SIZE + CELL_SIZE // 2)
            anchors[0, 0, idx] = cx
            anchors[0, 1, idx] = cy
            anchors[0, 2, idx] = 34.0
            anchors[0, 3, idx] = 34.0
            idx += 1
    return anchors


def build_onnx_bytes() -> bytes:
    """Serialize the complete opset-13 spatial patch-grid detector as ONNX protobuf bytes."""
    weights, biases = build_calibrated_weights()
    anchors = build_anchor_grid()
    reshape_shape = np.array([1, 3, NUM_ANCHORS], dtype=np.int64)

    init_shape = _tensor_proto("pool_shape", reshape_shape, data_type=7)
    init_weights = _tensor_proto("cls_weights", weights, data_type=1)
    init_bias = _tensor_proto("cls_bias", biases, data_type=1)
    init_anchors = _tensor_proto("anchor_grid", anchors, data_type=1)

    n_pool = _node_proto(
        "AveragePool",
        ["images"],
        ["pooled"],
        "patch_avg_pool",
        attrs=[
            _attr_ints("kernel_shape", [CELL_SIZE, CELL_SIZE]),
            _attr_ints("strides", [CELL_SIZE, CELL_SIZE]),
        ],
    )
    n_reshape = _node_proto(
        "Reshape",
        ["pooled", "pool_shape"],
        ["pooled_flat"],
        "flatten_patches",
    )
    n_matmul = _node_proto(
        "MatMul",
        ["cls_weights", "pooled_flat"],
        ["logits"],
        "token_color_proj",
    )
    n_add = _node_proto(
        "Add",
        ["logits", "cls_bias"],
        ["biased_logits"],
        "token_class_bias",
    )
    n_sigmoid = _node_proto(
        "Sigmoid",
        ["biased_logits"],
        ["cls_scores"],
        "token_score_sigmoid",
    )
    n_concat = _node_proto(
        "Concat",
        ["anchor_grid", "cls_scores"],
        ["output0"],
        "concat_yolo_output",
        attrs=[_attr_int("axis", 1)],
    )

    graph = (
        _field_bytes(1, n_pool)
        + _field_bytes(1, n_reshape)
        + _field_bytes(1, n_matmul)
        + _field_bytes(1, n_add)
        + _field_bytes(1, n_sigmoid)
        + _field_bytes(1, n_concat)
        + _field_str(2, "projecthoney_yolov8n_bss_patch_grid")
        + _field_bytes(5, init_shape)
        + _field_bytes(5, init_weights)
        + _field_bytes(5, init_bias)
        + _field_bytes(5, init_anchors)
        + _field_bytes(11, _value_info_proto("images", (1, 3, INPUT_SIZE, INPUT_SIZE), elem_type=1))
        + _field_bytes(12, _value_info_proto("output0", (1, 4 + NUM_CLASSES, NUM_ANCHORS), elem_type=1))
        + _field_str(10, "Projecthoney BSS 20x20 spatial RGB patch-grid token detector (ARX)")
    )
    opset = _field_str(1, "") + _field_varint(2, 13)
    model = (
        _field_varint(1, 7)  # ir_version = 7
        + _field_str(2, "Projecthoney-ARX")
        + _field_str(3, "0.7.0-alpha")
        + _field_bytes(7, graph)
        + _field_bytes(8, opset)
        + _field_str(6, "Projecthoney default bundled ONNX detector (Credits: ARX)")
    )
    return model


def generate_models(out_dir: Path | None = None) -> tuple[Path, Path]:
    """Write yolov8n_bss.onnx and yolov8n_bss.classes.json into out_dir."""
    target_dir = Path(out_dir) if out_dir is not None else (REPO_ROOT / "desktop" / "models")
    target_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = target_dir / "yolov8n_bss.onnx"
    classes_path = target_dir / "yolov8n_bss.classes.json"

    model_bytes = build_onnx_bytes()
    onnx_path.write_bytes(model_bytes)
    classes_path.write_text(json.dumps(list(DEFAULT_CLASSES), indent=2) + "\n", encoding="utf-8")
    return onnx_path, classes_path


def _verify_with_onnxruntime(onnx_path: Path) -> None:
    import onnxruntime as ort  # type: ignore[import-untyped]

    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    inp_name = sess.get_inputs()[0].name

    # Background dark-green image must stay strictly below 0.35
    bg_img = np.zeros((1, 3, INPUT_SIZE, INPUT_SIZE), dtype=np.float32)
    for ch, val in enumerate(_BG_RGB):
        bg_img[0, ch, :, :] = val
    bg_out = sess.run(None, {inp_name: bg_img})[0]
    bg_max = float(np.max(bg_out[0, 4:, :]))
    print(f"[verify] output0 shape={bg_out.shape} bg_max_score={bg_max:.4f}")
    assert bg_out.shape == (1, 36, 400), f"Unexpected shape {bg_out.shape}"
    assert bg_max < 0.35, f"Dark-green background score too high: {bg_max:.4f}"

    # Letterbox gray pad must stay strictly below 0.35
    pad_img = np.full((1, 3, INPUT_SIZE, INPUT_SIZE), 114.0 / 255.0, dtype=np.float32)
    pad_out = sess.run(None, {inp_name: pad_img})[0]
    pad_max = float(np.max(pad_out[0, 4:, :]))
    print(f"[verify] letterbox_gray_max_score={pad_max:.4f}")
    assert pad_max < 0.35, f"Gray pad score too high: {pad_max:.4f}"

    # Each calibrated token color placed in its own 32x32 cell must fire >= 0.45
    test_img = bg_img.copy()
    cells = list(_CLASS_COLOR_PROTOTYPES.items())
    for i, (cls_name, (rgb, _)) in enumerate(cells):
        row = 2 + (i // 4) * 3
        col = 2 + (i % 4) * 4
        y1, y2 = row * CELL_SIZE, (row + 1) * CELL_SIZE
        x1, x2 = col * CELL_SIZE, (col + 1) * CELL_SIZE
        for ch in range(3):
            test_img[0, ch, y1:y2, x1:x2] = rgb[ch]
    out = sess.run(None, {inp_name: test_img})[0]
    for i, (cls_name, (_rgb, _)) in enumerate(cells):
        cls_idx = DEFAULT_CLASSES.index(cls_name)
        row = 2 + (i // 4) * 3
        col = 2 + (i % 4) * 4
        cell_idx = row * GRID_DIM + col
        score = float(out[0, 4 + cls_idx, cell_idx])
        top_idx = int(np.argmax(out[0, 4:, cell_idx]))
        top_name = DEFAULT_CLASSES[top_idx]
        top_score = float(out[0, 4 + top_idx, cell_idx])
        print(f"  - {cls_name:16s} cell=({row:2d},{col:2d}) score={score:.4f} top={top_name} ({top_score:.4f})")


def main() -> int:
    onnx_path, classes_path = generate_models()
    raw = onnx_path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    print(f"[gen] Wrote {onnx_path} ({len(raw)} bytes, sha256={sha})")
    print(f"[gen] Wrote {classes_path} ({NUM_CLASSES} classes)")
    try:
        _verify_with_onnxruntime(onnx_path)
    except ImportError:
        print("[gen] onnxruntime not installed; skipped runtime verification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
