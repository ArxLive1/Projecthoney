"""HUD analyzer reading bag fill %, day/night ambient luminance, and buff hints."""

from __future__ import annotations

import numpy as np

from revmacro.core.models import HUDState


class HUDAnalyzer:
    """Extracts bag pollen percentage and sky luminance directly from RGB frames."""

    def __init__(self, night_luminance_threshold: float = 0.24) -> None:
        self.night_luminance_threshold = night_luminance_threshold

    def measure_bag_pct(
        self,
        frame: np.ndarray,
        menu_layout_mode: str = "auto",
        pinned_quests_hud: bool = True,
    ) -> float:
        """Measure top pollen bar fill ratio in [0, 100].

        Samples the center strip (x in [0.28125*w, 0.71875*w], i.e. 180:460 at w=640)
        so left/right Pinned Quests HUD panels do not distort readings, and supports
        both classic (y=22:26) and Grid View shifted (y=28:32) topbars.
        """
        h, w = frame.shape[:2]
        if h < 40 or w < 500:
            return 0.0

        x0 = int(round(w * 0.28125))
        x1 = int(round(w * 0.71875))
        if x1 <= x0:
            return 0.0

        def _read_strip(y0: int, y1: int) -> float:
            strip = frame[y0:y1, x0:x1].mean(axis=0)
            # Filled pixels are warm gold (R>180, G>120) or full red (R>180, G<110, B<100)
            filled = (strip[:, 0] > 165) & ((strip[:, 1] > 110) | (strip[:, 2] < 95))
            return round(float(filled.mean() * 100.0), 1)

        if menu_layout_mode == "classic_list":
            return _read_strip(22, 26)
        if menu_layout_mode == "grid_view":
            if h < 34:
                return _read_strip(22, 26)
            return _read_strip(28, 32)
        # "auto": measure classic and shifted Grid View strips and return the higher reading
        classic_pct = _read_strip(22, 26)
        if h >= 36:
            grid_pct = _read_strip(28, 32)
            return max(classic_pct, grid_pct)
        return classic_pct

    def detect_grid_view_modal(self, frame: np.ndarray) -> bool:
        """Detect an opaque Beesmas 2026 Grid View modal covering the central playfield."""
        if frame.size == 0 or frame.ndim < 3:
            return False
        h, w = frame.shape[:2]
        if h < 300 or w < 520:
            return False
        modal = frame[90:290, 140:500].astype(np.float32)
        modal_std = float(modal.std())
        modal_mean = float(modal.mean())
        if modal_std >= 6.0 or not (45.0 <= modal_mean <= 195.0):
            return False
        border = np.concatenate([
            frame[:12, :, :].reshape(-1, 3),
            frame[-12:, :, :].reshape(-1, 3),
        ], axis=0).astype(np.float32)
        border_mean = float(border.mean())
        border_diff = abs(border_mean - modal_mean)
        return border_diff > 10.0 or float(border.std()) > 6.0

    def measure_ambient_luminance(self, frame: np.ndarray) -> float:
        """Measure background sky/border luminance normalized to [0, 1]."""
        if frame.size == 0:
            return 1.0
        border = np.concatenate([
            frame[:12, :, :].reshape(-1, 3),
            frame[-12:, :, :].reshape(-1, 3),
        ], axis=0)
        lum = (0.299 * border[:, 0] + 0.587 * border[:, 1] + 0.114 * border[:, 2]) / 255.0
        return round(float(lum.mean()), 3)

    def analyze(
        self,
        frame: np.ndarray,
        base_hud: HUDState | None = None,
        menu_layout_mode: str = "auto",
        pinned_quests_hud: bool = True,
    ) -> HUDState:
        bag_pct_px = self.measure_bag_pct(
            frame,
            menu_layout_mode=menu_layout_mode,
            pinned_quests_hud=pinned_quests_hud,
        )
        lum = self.measure_ambient_luminance(frame)
        is_night_px = lum < self.night_luminance_threshold
        if base_hud is None:
            return HUDState(
                bag_pct=bag_pct_px,
                ambient_luminance=lum,
                is_night=is_night_px,
            )
        return base_hud.model_copy(update={
            "bag_pct": base_hud.bag_pct if base_hud.bag_pct > 0 else bag_pct_px,
            "ambient_luminance": min(base_hud.ambient_luminance, lum) if is_night_px else base_hud.ambient_luminance,
            "is_night": base_hud.is_night or is_night_px,
        })
