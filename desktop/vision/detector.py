"""ONNX (YOLOv8/v11) and OpenCV Hybrid CV detectors for Projecthoney Desktop.

Credits: ARX
Supports both `[1, 4+C, N]` anchor-free YOLO cxcywh output and `[1, N, 6]`
end-to-end xyxy+conf+cls output via onnxruntime CPUExecutionProvider, with an
OpenCV HSV + contour fallback detector.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import cv2
import numpy as np

try:
    import onnxruntime as ort  # type: ignore[import-untyped]
except Exception:  # pragma: no cover - optional dependency guard
    ort = None  # type: ignore[assignment]

__credits__ = "ARX"

DEFAULT_CLASSES: tuple[str, ...] = (
    "token_link",
    "inspire",
    "haste",
    "focus",
    "melody",
    "baby_love",
    "treat",
    "royal_jelly",
    "blue_boost",
    "inflate_balloons",
    "summon_frog",
    "pop_star_bubble",
    "golden_bubble",
    "tide_wave",
    "red_boost",
    "target_practice",
    "precise_target",
    "flame_fuel",
    "inferno",
    "scorch_flame_ring",
    "white_boost",
    "triangulate",
    "pollen_mark",
    "honey_mark",
    "mark_surge",
    "gummy_morph",
    "coconut_drop",
    "duped_ability",
    "fuzz_bomb",
    "bomb_plus",
    "vicious_spike",
    "stinger",
)

DEFAULT_FIELD_REGION: dict[str, float] = {
    "x": 0.06,
    "y": 0.14,
    "w": 0.88,
    "h": 0.74,
}


@dataclass(slots=True)
class Detection:
    """Single detected object matching the Go/Python/UI IPC contract."""

    label: str
    confidence: float
    nx: float
    ny: float
    nw: float
    nh: float
    px: int
    py: int
    pw: int
    ph: int
    region: str = "field_play_area"
    source: str = "opencv"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def letterbox_bgr(
    frame: np.ndarray,
    size: int = 640,
    pad_color: tuple[int, int, int] = (114, 114, 114),
) -> tuple[np.ndarray, float, int, int]:
    """Resize and pad a BGR uint8 frame to square ``[1, 3, size, size]`` RGB float32.

    Returns ``(tensor, scale, pad_x, pad_y)`` where ``pad_x`` and ``pad_y`` are
    the left and top padding offsets in the letterboxed image.
    """
    if frame.ndim != 3 or frame.shape[2] != 3:
        raise ValueError(f"Expected BGR image with shape (H, W, 3), got {frame.shape}")

    h, w = frame.shape[:2]
    size = int(size)
    if h <= 0 or w <= 0 or size <= 0:
        raise ValueError("Frame dimensions and target size must be positive")

    scale = min(float(size) / float(w), float(size) / float(h))
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))

    if (new_w, new_h) != (w, h):
        resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    else:
        resized = frame

    dw = size - new_w
    dh = size - new_h
    pad_left = dw // 2
    pad_right = dw - pad_left
    pad_top = dh // 2
    pad_bottom = dh - pad_top

    padded = cv2.copyMakeBorder(
        resized,
        pad_top,
        pad_bottom,
        pad_left,
        pad_right,
        borderType=cv2.BORDER_CONSTANT,
        value=pad_color,
    )
    rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)
    chw = np.transpose(rgb, (2, 0, 1)).astype(np.float32) * (1.0 / 255.0)
    tensor = np.ascontiguousarray(chw[np.newaxis, :, :, :])
    return tensor, scale, pad_left, pad_top


def _box_iou(a: Detection, b: Detection) -> float:
    if a.pw > 0 and a.ph > 0 and b.pw > 0 and b.ph > 0:
        ax1, ay1, ax2, ay2 = float(a.px), float(a.py), float(a.px + a.pw), float(a.py + a.ph)
        bx1, by1, bx2, by2 = float(b.px), float(b.py), float(b.px + b.pw), float(b.py + b.ph)
    else:
        ax1, ay1, ax2, ay2 = a.nx, a.ny, a.nx + a.nw, a.ny + a.nh
        bx1, by1, bx2, by2 = b.nx, b.ny, b.nx + b.nw, b.ny + b.nh

    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    denom = area_a + area_b - inter
    return inter / denom if denom > 0.0 else 0.0


def _source_rank(source: str) -> int:
    return 1 if source.lower().startswith("onnx") else 0


def nms_boxes(
    detections: Sequence[Detection],
    iou_threshold: float = 0.45,
) -> list[Detection]:
    """Class-agnostic IoU NMS that prefers ONNX detections over CV on confidence ties."""
    if len(detections) <= 1:
        return list(detections)

    ordered = sorted(
        detections,
        key=lambda d: (round(float(d.confidence), 6), _source_rank(d.source)),
        reverse=True,
    )
    kept: list[Detection] = []
    for candidate in ordered:
        if any(_box_iou(candidate, prev) > iou_threshold for prev in kept):
            continue
        kept.append(candidate)
    return kept


def _resolve_region_name(
    nx: float,
    ny: float,
    nw: float,
    nh: float,
    screen_regions: Mapping[str, Mapping[str, Any]] | None = None,
) -> str:
    if not screen_regions:
        return "field_play_area"
    cx = nx + nw * 0.5
    cy = ny + nh * 0.5
    for name, reg in screen_regions.items():
        if name == "active_capture":
            continue
        if not reg.get("enabled", True):
            continue
        rx = float(reg.get("x", 0.0))
        ry = float(reg.get("y", 0.0))
        rw = float(reg.get("w", 0.0))
        rh = float(reg.get("h", 0.0))
        if rx <= cx <= rx + rw and ry <= cy <= ry + rh:
            return str(name)
    return "field_play_area"


def _unletterbox_to_detection(
    bx1: float,
    by1: float,
    bx2: float,
    by2: float,
    conf: float,
    label: str,
    *,
    orig_w: int,
    orig_h: int,
    scale: float,
    pad_x: int,
    pad_y: int,
    source: str,
    region: str = "field_play_area",
) -> Detection | None:
    if orig_w <= 0 or orig_h <= 0 or scale <= 0.0:
        return None
    x1 = max(0.0, min(float(orig_w), (bx1 - float(pad_x)) / scale))
    y1 = max(0.0, min(float(orig_h), (by1 - float(pad_y)) / scale))
    x2 = max(0.0, min(float(orig_w), (bx2 - float(pad_x)) / scale))
    y2 = max(0.0, min(float(orig_h), (by2 - float(pad_y)) / scale))
    if x2 - x1 < 1.0 or y2 - y1 < 1.0:
        return None

    px = max(0, min(orig_w - 1, int(round(x1))))
    py = max(0, min(orig_h - 1, int(round(y1))))
    px2 = max(px + 1, min(orig_w, int(round(x2))))
    py2 = max(py + 1, min(orig_h, int(round(y2))))

    nx = max(0.0, min(1.0, x1 / float(orig_w)))
    ny = max(0.0, min(1.0, y1 / float(orig_h)))
    nw = max(0.0, min(1.0 - nx, (x2 - x1) / float(orig_w)))
    nh = max(0.0, min(1.0 - ny, (y2 - y1) / float(orig_h)))

    return Detection(
        label=label,
        confidence=float(round(max(0.0, min(1.0, conf)), 4)),
        nx=float(round(nx, 5)),
        ny=float(round(ny, 5)),
        nw=float(round(nw, 5)),
        nh=float(round(nh, 5)),
        px=px,
        py=py,
        pw=px2 - px,
        ph=py2 - py,
        region=region,
        source=source,
    )


def _load_sibling_classes(model_path: Path) -> list[str]:
    classes_path = model_path.with_suffix(".classes.json")
    if not classes_path.is_file():
        return list(DEFAULT_CLASSES)
    try:
        raw = json.loads(classes_path.read_text(encoding="utf-8"))
        if isinstance(raw, list) and raw:
            return [str(item) for item in raw]
        if isinstance(raw, dict) and raw:
            max_idx = max(int(k) for k in raw.keys())
            names = [f"class_{i}" for i in range(max_idx + 1)]
            for k, v in raw.items():
                names[int(k)] = str(v)
            return names
    except Exception:
        pass
    return list(DEFAULT_CLASSES)


def onnxruntime_available() -> bool:
    """Return True if onnxruntime is importable."""
    return ort is not None


def _sha256_short(path: Path, length: int = 12) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()[:length]


def inspect_onnx_models(
    config_dir: Path,
    configured_model_path: str,
) -> list[dict[str, Any]]:
    """Scan models directories and configured path for `.onnx` models."""
    cfg_dir = Path(config_dir)
    candidates: list[Path] = []
    active_targets: set[str] = set()
    active_dirs: set[str] = set()

    for scan_dir in (cfg_dir.parent / "models", cfg_dir / "models"):
        if scan_dir.is_dir():
            candidates.extend(sorted(scan_dir.glob("*.onnx")))

    configured = str(configured_model_path or "").strip()
    if configured:
        raw_p = Path(configured)
        resolved = raw_p.resolve() if raw_p.is_absolute() else (cfg_dir / raw_p).resolve()
        if resolved.is_dir():
            active_dirs.add(str(resolved))
            candidates.extend(sorted(resolved.glob("*.onnx")))
        else:
            active_targets.add(str(resolved))
            if resolved.suffix.lower() == ".onnx" or resolved.exists():
                candidates.append(resolved)

    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    for p in candidates:
        try:
            key = str(p.resolve())
        except OSError:
            key = str(p)
        if key in seen:
            continue
        seen.add(key)

        exists = p.is_file()
        size_kb = 0.0
        sha_short = ""
        if exists:
            try:
                size_kb = round(p.stat().st_size / 1024.0, 2)
                sha_short = _sha256_short(p, 12)
            except OSError:
                exists = False
                size_kb = 0.0
                sha_short = ""

        in_active_dir = False
        try:
            in_active_dir = str(p.resolve().parent) in active_dirs
        except OSError:
            in_active_dir = False

        is_active = bool(exists and (key in active_targets or in_active_dir))
        backend = "onnx" if (exists and ort is not None) else "opencv_fallback"
        results.append(
            {
                "name": p.name,
                "path": key,
                "exists": exists,
                "size_kb": size_kb,
                "sha256_short": sha_short,
                "active": is_active,
                "backend": backend,
            }
        )

    results.sort(key=lambda item: (not item["active"], not item["exists"], item["name"].lower()))
    return results


class ONNXDetector:
    """YOLOv8/v11 ONNX Runtime CPU detector supporting `[1, 4+C, N]` and `[1, N, 6]`."""

    def __init__(
        self,
        model_path: str | Path,
        *,
        classes: Sequence[str] | None = None,
        input_size: int = 640,
        confidence_threshold: float = 0.40,
        iou_threshold: float = 0.45,
    ) -> None:
        if ort is None:
            raise RuntimeError("onnxruntime is not installed")
        self.model_path = Path(model_path)
        if not self.model_path.is_file():
            raise FileNotFoundError(f"ONNX model not found: {self.model_path}")

        self.classes = list(classes) if classes is not None else _load_sibling_classes(self.model_path)
        self.confidence_threshold = float(confidence_threshold)
        self.iou_threshold = float(iou_threshold)
        self.session = ort.InferenceSession(
            str(self.model_path),
            providers=["CPUExecutionProvider"],
        )
        inp = self.session.get_inputs()[0]
        self.input_name = inp.name
        shape = inp.shape
        if (
            len(shape) == 4
            and isinstance(shape[2], int)
            and isinstance(shape[3], int)
            and shape[2] == shape[3]
            and shape[2] > 0
        ):
            self.input_size = int(shape[2])
        else:
            self.input_size = int(input_size)

    def _class_name(self, cls_id: int) -> str:
        if 0 <= cls_id < len(self.classes):
            return self.classes[cls_id]
        return f"class_{cls_id}"

    def _decode_outputs(
        self,
        output: np.ndarray,
        *,
        orig_w: int,
        orig_h: int,
        scale: float,
        pad_x: int,
        pad_y: int,
        conf_thresh: float,
        iou_thresh: float,
        screen_regions: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> list[Detection]:
        arr = np.asarray(output, dtype=np.float32)
        if arr.ndim == 2:
            arr = arr[np.newaxis, :, :]
        if arr.ndim != 3:
            return []

        raw: list[Detection] = []
        # End-to-end YOLO format: [1, N, 6] => (x1, y1, x2, y2, conf, class_id)
        if arr.shape[2] == 6:
            rows = arr[0]
            for row in rows:
                conf = float(row[4])
                if not np.isfinite(conf) or conf < conf_thresh:
                    continue
                bx1, by1, bx2, by2 = float(row[0]), float(row[1]), float(row[2]), float(row[3])
                cls_id = int(round(float(row[5])))
                det = _unletterbox_to_detection(
                    bx1,
                    by1,
                    bx2,
                    by2,
                    conf,
                    self._class_name(cls_id),
                    orig_w=orig_w,
                    orig_h=orig_h,
                    scale=scale,
                    pad_x=pad_x,
                    pad_y=pad_y,
                    source="onnx",
                )
                if det is not None:
                    det.region = _resolve_region_name(det.nx, det.ny, det.nw, det.nh, screen_regions)
                    raw.append(det)
        # Anchor-free YOLO format: [1, 4+C, N] => (cx, cy, w, h, cls0..clsC-1)
        elif arr.shape[1] >= 5:
            preds = arr[0].T  # (N, 4+C)
            boxes = preds[:, :4]
            scores = preds[:, 4:]
            if scores.shape[1] == 0:
                return []
            cls_ids = np.argmax(scores, axis=1)
            confs = scores[np.arange(scores.shape[0]), cls_ids]
            keep_idxs = np.nonzero(np.isfinite(confs) & (confs >= conf_thresh))[0]
            for idx in keep_idxs:
                cx, cy, bw, bh = (
                    float(boxes[idx, 0]),
                    float(boxes[idx, 1]),
                    float(boxes[idx, 2]),
                    float(boxes[idx, 3]),
                )
                if bw <= 0.0 or bh <= 0.0:
                    continue
                bx1 = cx - bw * 0.5
                by1 = cy - bh * 0.5
                bx2 = cx + bw * 0.5
                by2 = cy + bh * 0.5
                conf = float(confs[idx])
                cls_id = int(cls_ids[idx])
                det = _unletterbox_to_detection(
                    bx1,
                    by1,
                    bx2,
                    by2,
                    conf,
                    self._class_name(cls_id),
                    orig_w=orig_w,
                    orig_h=orig_h,
                    scale=scale,
                    pad_x=pad_x,
                    pad_y=pad_y,
                    source="onnx",
                )
                if det is not None:
                    det.region = _resolve_region_name(det.nx, det.ny, det.nw, det.nh, screen_regions)
                    raw.append(det)

        return nms_boxes(raw, iou_threshold=iou_thresh)

    def detect(
        self,
        frame: np.ndarray,
        *,
        confidence_threshold: float | None = None,
        iou_threshold: float | None = None,
        screen_regions: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> list[Detection]:
        orig_h, orig_w = frame.shape[:2]
        tensor, scale, pad_x, pad_y = letterbox_bgr(frame, size=self.input_size)
        outputs = self.session.run(None, {self.input_name: tensor})
        if not outputs:
            return []
        return self._decode_outputs(
            outputs[0],
            orig_w=orig_w,
            orig_h=orig_h,
            scale=scale,
            pad_x=pad_x,
            pad_y=pad_y,
            conf_thresh=(
                self.confidence_threshold
                if confidence_threshold is None
                else float(confidence_threshold)
            ),
            iou_thresh=self.iou_threshold if iou_threshold is None else float(iou_threshold),
            screen_regions=screen_regions,
        )


@dataclass(frozen=True, slots=True)
class _ColorProfile:
    label: str
    ranges: tuple[tuple[tuple[int, int, int], tuple[int, int, int]], ...]
    min_area: int = 120
    max_area_frac: float = 0.20
    base_confidence: float = 0.68
    shape_hint: str = "any"  # "round", "spike", "any"


_DEFAULT_HSV_PROFILES: tuple[_ColorProfile, ...] = (
    _ColorProfile(
        label="token_link",
        ranges=(((20, 130, 150), (36, 255, 255)),),
        min_area=120,
        base_confidence=0.72,
        shape_hint="round",
    ),
    _ColorProfile(
        label="ability_token",
        ranges=(((44, 130, 130), (78, 255, 255)),),
        min_area=120,
        base_confidence=0.70,
        shape_hint="round",
    ),
    _ColorProfile(
        label="rare_drop",
        ranges=(((135, 120, 130), (165, 255, 255)),),
        min_area=100,
        base_confidence=0.76,
        shape_hint="any",
    ),
    _ColorProfile(
        label="beesmas_snowflake",
        ranges=(((82, 25, 210), (104, 140, 255)),),
        min_area=80,
        base_confidence=0.74,
        shape_hint="any",
    ),
    _ColorProfile(
        label="pollen_bubble",
        ranges=(((100, 145, 145), (128, 255, 255)),),
        min_area=120,
        base_confidence=0.69,
        shape_hint="round",
    ),
    _ColorProfile(
        label="hazard",
        ranges=(
            ((0, 150, 140), (10, 255, 255)),
            ((170, 150, 140), (180, 255, 255)),
        ),
        min_area=100,
        base_confidence=0.78,
        shape_hint="spike",
    ),
)


class HybridCVDetector:
    """Fast local OpenCV HSV + contour detector when no `.onnx` model is present."""

    def __init__(
        self,
        *,
        confidence_threshold: float = 0.40,
        iou_threshold: float = 0.45,
        profiles: Sequence[_ColorProfile] = _DEFAULT_HSV_PROFILES,
    ) -> None:
        self.confidence_threshold = float(confidence_threshold)
        self.iou_threshold = float(iou_threshold)
        self.profiles = tuple(profiles)
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

    def detect(
        self,
        frame: np.ndarray,
        *,
        confidence_threshold: float | None = None,
        iou_threshold: float | None = None,
        screen_regions: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> list[Detection]:
        if frame is None or frame.ndim != 3 or frame.shape[2] != 3:
            return []

        h, w = frame.shape[:2]
        if h <= 0 or w <= 0:
            return []

        conf_thresh = (
            self.confidence_threshold if confidence_threshold is None else float(confidence_threshold)
        )
        iou_thresh = self.iou_threshold if iou_threshold is None else float(iou_threshold)

        # Restrict HSV scan to enabled field_play_area so HUD bars/hotbar stay quiet
        roi_def: Mapping[str, Any] = DEFAULT_FIELD_REGION
        if screen_regions and "field_play_area" in screen_regions:
            candidate = screen_regions["field_play_area"]
            if candidate.get("enabled", True):
                roi_def = candidate
            else:
                roi_def = {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}

        rx = max(0, min(w - 1, int(round(float(roi_def.get("x", 0.0)) * w))))
        ry = max(0, min(h - 1, int(round(float(roi_def.get("y", 0.0)) * h))))
        rx2 = max(rx + 1, min(w, int(round((float(roi_def.get("x", 0.0)) + float(roi_def.get("w", 1.0))) * w))))
        ry2 = max(ry + 1, min(h, int(round((float(roi_def.get("y", 0.0)) + float(roi_def.get("h", 1.0))) * h))))

        roi = frame[ry:ry2, rx:rx2]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        roi_area = float(max(1, roi.shape[0] * roi.shape[1]))

        detections: list[Detection] = []
        for profile in self.profiles:
            mask: np.ndarray | None = None
            for lower, upper in profile.ranges:
                part = cv2.inRange(
                    hsv,
                    np.array(lower, dtype=np.uint8),
                    np.array(upper, dtype=np.uint8),
                )
                mask = part if mask is None else cv2.bitwise_or(mask, part)
            if mask is None:
                continue
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self._kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self._kernel)

            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                area = float(cv2.contourArea(contour))
                if area < profile.min_area or area > roi_area * profile.max_area_frac:
                    continue
                bx, by, bw, bh = cv2.boundingRect(contour)
                if bw < 6 or bh < 6:
                    continue
                aspect = float(bw) / float(max(1, bh))
                if aspect < 0.30 or aspect > 3.20:
                    continue

                perimeter = float(cv2.arcLength(contour, True))
                circularity = (4.0 * np.pi * area) / (perimeter * perimeter) if perimeter > 0 else 0.0
                fill_ratio = area / float(max(1, bw * bh))

                conf = profile.base_confidence
                if profile.shape_hint == "round":
                    conf += 0.14 * min(1.0, circularity)
                elif profile.shape_hint == "spike":
                    # Triangles fill ~0.5 of bbox; reward pointy contour
                    conf += 0.12 * (1.0 - min(1.0, abs(fill_ratio - 0.5) * 2.0))
                else:
                    conf += 0.08 * min(1.0, fill_ratio + 0.25)

                conf = max(0.0, min(0.95, conf))
                if conf < conf_thresh:
                    continue

                px = rx + int(bx)
                py = ry + int(by)
                pw = int(bw)
                ph = int(bh)
                nx = max(0.0, min(1.0, float(px) / float(w)))
                ny = max(0.0, min(1.0, float(py) / float(h)))
                nw = max(0.0, min(1.0 - nx, float(pw) / float(w)))
                nh = max(0.0, min(1.0 - ny, float(ph) / float(h)))
                region_name = _resolve_region_name(nx, ny, nw, nh, screen_regions)

                detections.append(
                    Detection(
                        label=profile.label,
                        confidence=float(round(conf, 4)),
                        nx=float(round(nx, 5)),
                        ny=float(round(ny, 5)),
                        nw=float(round(nw, 5)),
                        nh=float(round(nh, 5)),
                        px=px,
                        py=py,
                        pw=pw,
                        ph=ph,
                        region=region_name,
                        source="opencv",
                    )
                )

        return nms_boxes(detections, iou_threshold=iou_thresh)


class VisionDetector:
    """Unified detector selecting ONNX, Hybrid CV, or fused mode."""

    def __init__(
        self,
        *,
        model_path: str | Path | None = None,
        config_dir: str | Path | None = None,
        hybrid_cv_fallback: bool = True,
        confidence_threshold: float = 0.40,
        iou_threshold: float = 0.45,
        mode: str = "auto",
    ) -> None:
        self.confidence_threshold = float(confidence_threshold)
        self.iou_threshold = float(iou_threshold)
        self.hybrid_cv_fallback = bool(hybrid_cv_fallback)
        self.mode = mode  # "auto" | "onnx" | "hybrid_cv" | "fused"
        self.config_dir = Path(config_dir) if config_dir else Path.cwd()
        self.cv_detector = HybridCVDetector(
            confidence_threshold=self.confidence_threshold,
            iou_threshold=self.iou_threshold,
        )
        self.onnx_detectors: list[ONNXDetector] = []
        self.loaded_models: list[str] = []
        self._load_models(model_path)

    def _resolve_model_path(self, model_path: str | Path | None) -> Path | None:
        if not model_path:
            return None
        p = Path(model_path)
        if not p.is_absolute():
            candidate = (self.config_dir / p).resolve()
            if candidate.exists():
                return candidate
        return p

    def _load_models(self, model_path: str | Path | None) -> None:
        self.onnx_detectors = []
        self.loaded_models = []
        if ort is None:
            return
        resolved = self._resolve_model_path(model_path)
        if resolved is None:
            return
        paths: list[Path] = []
        if resolved.is_file() and resolved.suffix.lower() == ".onnx":
            paths = [resolved]
        elif resolved.is_dir():
            paths = sorted(resolved.glob("*.onnx"))

        for p in paths:
            try:
                det = ONNXDetector(
                    p,
                    confidence_threshold=self.confidence_threshold,
                    iou_threshold=self.iou_threshold,
                )
                self.onnx_detectors.append(det)
                self.loaded_models.append(p.name)
            except Exception:
                continue

    @property
    def onnx_loaded(self) -> bool:
        return len(self.onnx_detectors) > 0

    @property
    def backend(self) -> str:
        if self.mode == "hybrid_cv":
            return "opencv"
        if self.mode == "fused" and self.onnx_loaded:
            return "onnx+opencv"
        if self.onnx_loaded:
            return "onnx"
        return "opencv"

    def update_config(
        self,
        *,
        confidence_threshold: float | None = None,
        iou_threshold: float | None = None,
        hybrid_cv_fallback: bool | None = None,
        model_path: str | Path | None = None,
    ) -> None:
        if confidence_threshold is not None:
            self.confidence_threshold = max(0.05, min(0.99, float(confidence_threshold)))
            self.cv_detector.confidence_threshold = self.confidence_threshold
            for det in self.onnx_detectors:
                det.confidence_threshold = self.confidence_threshold
        if iou_threshold is not None:
            self.iou_threshold = max(0.05, min(0.95, float(iou_threshold)))
            self.cv_detector.iou_threshold = self.iou_threshold
            for det in self.onnx_detectors:
                det.iou_threshold = self.iou_threshold
        if hybrid_cv_fallback is not None:
            self.hybrid_cv_fallback = bool(hybrid_cv_fallback)
        if model_path is not None:
            self._load_models(model_path)

    def detect(
        self,
        frame: np.ndarray,
        *,
        confidence_threshold: float | None = None,
        iou_threshold: float | None = None,
        screen_regions: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> list[Detection]:
        if frame is None:
            return []
        conf = self.confidence_threshold if confidence_threshold is None else float(confidence_threshold)
        iou = self.iou_threshold if iou_threshold is None else float(iou_threshold)

        results: list[Detection] = []
        run_onnx = self.onnx_loaded and self.mode in ("auto", "onnx", "fused")
        run_cv = (
            self.mode == "hybrid_cv"
            or (self.mode == "fused")
            or (self.mode == "auto" and (not self.onnx_loaded and self.hybrid_cv_fallback))
        )

        if run_onnx:
            for det in self.onnx_detectors:
                results.extend(
                    det.detect(
                        frame,
                        confidence_threshold=conf,
                        iou_threshold=iou,
                        screen_regions=screen_regions,
                    )
                )
        if run_cv:
            results.extend(
                self.cv_detector.detect(
                    frame,
                    confidence_threshold=conf,
                    iou_threshold=iou,
                    screen_regions=screen_regions,
                )
            )
        if len(results) > 1:
            results = nms_boxes(results, iou_threshold=iou)
        return results
