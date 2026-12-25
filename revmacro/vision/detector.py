"""ONNXDetector (YOLOv8/v11 .onnx) + fast vectorized HybridCVDetector with NMS fusion."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from revmacro.adapters.simulator import FIELD_BOTTOM, FIELD_MARGIN_X, FIELD_TOP, FRAME_H, FRAME_W
from revmacro.core.bss_data import FIELDS, TOKENS
from revmacro.core.models import DetectedObject

DEFAULT_MODELS_DIR = Path(__file__).resolve().parent.parent.parent / "models"


def _iou(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    area_a = max(1, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(1, (bx2 - bx1) * (by2 - by1))
    return inter / float(area_a + area_b - inter)


def nms_detections(detections: list[DetectedObject], iou_threshold: float = 0.45) -> list[DetectedObject]:
    """Class-agnostic spatial NMS preferring ONNX over CV when confidence matches."""
    if not detections:
        return []
    ordered = sorted(
        detections,
        key=lambda d: (d.confidence + (0.08 if d.source == "onnx" else 0.0)),
        reverse=True,
    )
    kept: list[DetectedObject] = []
    for det in ordered:
        duplicate = False
        for k in kept:
            if _iou(det.bbox, k.bbox) >= iou_threshold:
                duplicate = True
                break
            if math.hypot(det.x - k.x, det.z - k.z) <= 1.2 and det.token_class == k.token_class:
                duplicate = True
                break
        if not duplicate:
            kept.append(det)
    return kept


class ONNXDetector:
    """Loads drop-in YOLOv8/v11 .onnx models from `models/` when onnxruntime is available."""

    def __init__(self, models_dir: Path | None = None, conf_threshold: float = 0.35) -> None:
        self.models_dir = Path(models_dir or DEFAULT_MODELS_DIR)
        self.conf_threshold = conf_threshold
        self.sessions: dict[str, tuple[Any, list[str]]] = {}
        self.loaded_models: list[str] = []
        self._load_models()

    def _load_models(self) -> None:
        if not self.models_dir.is_dir():
            return
        onnx_files = sorted(self.models_dir.glob("*.onnx"))
        if not onnx_files:
            return
        try:
            import onnxruntime as ort  # noqa: PLC0415
        except Exception:
            return

        default_classes = list(TOKENS.keys())
        for path in onnx_files:
            try:
                sess = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
                classes_file = path.with_suffix(".classes.json")
                if classes_file.is_file():
                    classes = json.loads(classes_file.read_text(encoding="utf-8"))
                else:
                    classes = default_classes
                self.sessions[path.stem] = (sess, classes)
                self.loaded_models.append(path.name)
            except Exception:
                continue

    def _letterbox(self, frame: np.ndarray, size: int = 640) -> tuple[np.ndarray, float, int, int]:
        h, w = frame.shape[:2]
        scale = min(size / w, size / h)
        nw, nh = int(round(w * scale)), int(round(h * scale))
        resized = Image.fromarray(frame).resize((nw, nh), Image.Resampling.BILINEAR)
        canvas = Image.new("RGB", (size, size), (114, 114, 114))
        pad_x = (size - nw) // 2
        pad_y = (size - nh) // 2
        canvas.paste(resized, (pad_x, pad_y))
        arr = np.asarray(canvas, dtype=np.float32) / 255.0
        chw = np.transpose(arr, (2, 0, 1))[None, ...]
        return chw, scale, pad_x, pad_y

    def detect(self, frame: np.ndarray, field_name: str = "Pine Tree") -> list[DetectedObject]:
        if not self.sessions:
            return []
        info = FIELDS.get(field_name, FIELDS["Pine Tree"])
        results: list[DetectedObject] = []
        h, w = frame.shape[:2]
        inp, scale, pad_x, pad_y = self._letterbox(frame, 640)
        usable_w = max(1.0, FRAME_W - FIELD_MARGIN_X * 2)
        usable_h = max(1.0, FIELD_BOTTOM - FIELD_TOP)

        for _, (sess, classes) in self.sessions.items():
            try:
                input_name = sess.get_inputs()[0].name
                out = sess.run(None, {input_name: inp})[0]
            except Exception:
                continue
            preds = np.squeeze(out)
            if preds.ndim != 2:
                continue
            # Handle [4+C, N] YOLOv8 output or [N, 6] end-to-end output
            if preds.shape[1] == 6:
                rows = preds
                for row in rows:
                    x1, y1, x2, y2, conf, cls_id = [float(v) for v in row]
                    if conf < self.conf_threshold:
                        continue
                    cid = int(cls_id)
                    if cid < 0 or cid >= len(classes):
                        continue
                    rx1 = int(max(0, min(w - 1, (x1 - pad_x) / scale)))
                    ry1 = int(max(0, min(h - 1, (y1 - pad_y) / scale)))
                    rx2 = int(max(rx1 + 1, min(w, (x2 - pad_x) / scale)))
                    ry2 = int(max(ry1 + 1, min(h, (y2 - pad_y) / scale)))
                    cx, cy = (rx1 + rx2) * 0.5, (ry1 + ry2) * 0.5
                    wx = ((cx - FIELD_MARGIN_X) / usable_w - 0.5) * info.width_studs
                    wz = ((cy - FIELD_TOP) / usable_h - 0.5) * info.depth_studs
                    results.append(DetectedObject(
                        token_class=classes[cid],
                        x=round(wx, 2),
                        z=round(wz, 2),
                        bbox=(rx1, ry1, rx2, ry2),
                        confidence=round(conf, 3),
                        source="onnx",
                    ))
            else:
                if preds.shape[0] < preds.shape[1]:
                    preds = preds.T
                if preds.shape[1] < 5:
                    continue
                boxes = preds[:, :4]
                scores = preds[:, 4:]
                cls_ids = np.argmax(scores, axis=1)
                confs = scores[np.arange(len(scores)), cls_ids]
                mask = confs >= self.conf_threshold
                for box, conf, cid in zip(boxes[mask], confs[mask], cls_ids[mask]):
                    cid_i = int(cid)
                    if cid_i >= len(classes):
                        continue
                    cx_l, cy_l, bw_l, bh_l = [float(v) for v in box]
                    rx1 = int(max(0, min(w - 1, (cx_l - bw_l * 0.5 - pad_x) / scale)))
                    ry1 = int(max(0, min(h - 1, (cy_l - bh_l * 0.5 - pad_y) / scale)))
                    rx2 = int(max(rx1 + 1, min(w, (cx_l + bw_l * 0.5 - pad_x) / scale)))
                    ry2 = int(max(ry1 + 1, min(h, (cy_l + bh_l * 0.5 - pad_y) / scale)))
                    cx, cy = (rx1 + rx2) * 0.5, (ry1 + ry2) * 0.5
                    wx = ((cx - FIELD_MARGIN_X) / usable_w - 0.5) * info.width_studs
                    wz = ((cy - FIELD_TOP) / usable_h - 0.5) * info.depth_studs
                    results.append(DetectedObject(
                        token_class=classes[cid_i],
                        x=round(wx, 2),
                        z=round(wz, 2),
                        bbox=(rx1, ry1, rx2, ry2),
                        confidence=round(float(conf), 3),
                        source="onnx",
                    ))
        return nms_detections(results)


class HybridCVDetector:
    """Fast vectorized NumPy color-blob & nearest-signature detector fused with ONNX."""

    def __init__(self, models_dir: Path | None = None, color_tolerance: int = 20) -> None:
        self.onnx = ONNXDetector(models_dir=models_dir)
        self.color_tolerance = color_tolerance
        self._palette_names = list(TOKENS.keys())
        self._palette_rgb = np.array([TOKENS[k].rgb for k in self._palette_names], dtype=np.int16)

    @property
    def backend_name(self) -> str:
        return "hybrid_onnx_cv" if self.onnx.loaded_models else "hybrid_cv"

    def _find_blobs_for_color(
        self,
        crop: np.ndarray,
        rgb: tuple[int, int, int],
        min_pixels: int = 32,
        cell_size: int = 12,
    ) -> list[tuple[int, int, int, int, int]]:
        """Find connected/nearby bright token clusters matching `rgb` using fast cell pooling."""
        diff = np.abs(crop[:, :, 0].astype(np.int16) - rgb[0])
        diff += np.abs(crop[:, :, 1].astype(np.int16) - rgb[1])
        diff += np.abs(crop[:, :, 2].astype(np.int16) - rgb[2])
        ys, xs = np.where(diff <= self.color_tolerance)
        if xs.size < min_pixels:
            return []

        # Simple greedy spatial clustering in pixel space (radius ~14px)
        # Fast enough on 20Hz streams because each color has few foreground pixels.
        boxes: list[tuple[int, int, int, int, int]] = []
        used = np.zeros(xs.size, dtype=bool)
        for i in range(xs.size):
            if used[i]:
                continue
            cx, cy = int(xs[i]), int(ys[i])
            dist_mask = (~used) & (np.abs(xs - cx) <= 13) & (np.abs(ys - cy) <= 13)
            count = int(dist_mask.sum())
            used |= dist_mask
            if count >= min_pixels:
                cxs = xs[dist_mask]
                cys = ys[dist_mask]
                boxes.append((int(cxs.min()), int(cys.min()), int(cxs.max()) + 1, int(cys.max()) + 1, count))
        return boxes

    def _detect_cv(self, frame: np.ndarray, field_name: str) -> list[DetectedObject]:
        h, w = frame.shape[:2]
        info = FIELDS.get(field_name, FIELDS["Pine Tree"])
        # Crop to the playable field region to skip top HUD bar & borders
        x0 = min(FIELD_MARGIN_X, w - 1)
        x1 = max(x0 + 1, w - FIELD_MARGIN_X)
        y0 = min(FIELD_TOP, h - 1)
        y1 = max(y0 + 1, min(h, FIELD_BOTTOM))
        crop = frame[y0:y1, x0:x1]
        usable_w = max(1.0, float(x1 - x0))
        usable_h = max(1.0, float(y1 - y0))

        # Fast candidate extraction: skip field background pixels (low saturation / dark green)
        r = crop[:, :, 0].astype(np.int16)
        g = crop[:, :, 1].astype(np.int16)
        b = crop[:, :, 2].astype(np.int16)
        # Most canonical tokens have max channel >= 92; background field is darker
        bright_mask = (np.maximum(np.maximum(r, g), b) >= 92) & ~((r < 68) & (g < 82) & (b < 72))
        if not np.any(bright_mask):
            return []

        raw: list[DetectedObject] = []
        # Check exact signatures for tokens that actually have nearby pixels
        sample_rgb = crop[bright_mask].astype(np.int16)
        if sample_rgb.shape[0] > 4000:
            sample_rgb = sample_rgb[::4]
        # Compute which palette colors appear anywhere in the sampled foreground
        dists = np.abs(sample_rgb[:, None, :] - self._palette_rgb[None, :, :]).sum(axis=2)
        present_indices = np.unique(np.where(dists <= self.color_tolerance)[1])

        for idx in present_indices:
            tc = self._palette_names[int(idx)]
            rgb = TOKENS[tc].rgb
            blobs = self._find_blobs_for_color(crop, rgb, min_pixels=36)
            for bx1, by1, bx2, by2, count in blobs:
                bw, bh = bx2 - bx1, by2 - by1
                if bw < 6 or bh < 6 or bw > 42 or bh > 42:
                    continue
                gx1, gy1, gx2, gy2 = bx1 + x0, by1 + y0, bx2 + x0, by2 + y0
                cx, cy = (gx1 + gx2) * 0.5, (gy1 + gy2) * 0.5
                wx = ((cx - x0) / usable_w - 0.5) * info.width_studs
                wz = ((cy - y0) / usable_h - 0.5) * info.depth_studs
                conf = min(0.99, 0.72 + min(0.27, count / 450.0))
                raw.append(DetectedObject(
                    token_class=tc,
                    x=round(wx, 2),
                    z=round(wz, 2),
                    bbox=(gx1, gy1, gx2, gy2),
                    confidence=round(conf, 3),
                    source="cv",
                ))
        return nms_detections(raw, iou_threshold=0.4)

    def detect_sprinkler_px(self, frame: np.ndarray) -> tuple[int, int] | None:
        """Locate the cyan-teal sprinkler anchor square inside the field crop."""
        h, w = frame.shape[:2]
        crop = frame[FIELD_TOP:min(h, FIELD_BOTTOM), FIELD_MARGIN_X:max(FIELD_MARGIN_X + 1, w - FIELD_MARGIN_X)]
        diff = (
            np.abs(crop[:, :, 0].astype(np.int16) - 16)
            + np.abs(crop[:, :, 1].astype(np.int16) - 224)
            + np.abs(crop[:, :, 2].astype(np.int16) - 212)
        )
        ys, xs = np.where(diff <= 24)
        if xs.size < 25:
            return None
        return int(xs.mean()) + FIELD_MARGIN_X, int(ys.mean()) + FIELD_TOP

    def detect(self, frame: np.ndarray, field_name: str = "Pine Tree") -> list[DetectedObject]:
        cv_dets = self._detect_cv(frame, field_name)
        onnx_dets = self.onnx.detect(frame, field_name)
        if not onnx_dets:
            return cv_dets
        return nms_detections(onnx_dets + cv_dets, iou_threshold=0.4)
