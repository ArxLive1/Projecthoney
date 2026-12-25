"""HUD analyzer reading bag fill %, day/night ambient luminance, and buff hints."""

from __future__ import annotations

import numpy as np

from revmacro.core.models import HUDState


class HUDAnalyzer:
    """Extracts bag pollen percentage and sky luminance directly from RGB frames."""

    def __init__(self, night_luminance_threshold: float = 0.24) -> None:
        self.night_luminance_threshold = night_luminance_threshold

    def measure_bag_pct(self, frame: np.ndarray) -> float:
        """Measure top pollen bar fill ratio in [0, 100]."""
        h, w = frame.shape[:2]
        if h < 40 or w < 500:
            return 0.0
        # Sample mid-row of the standard top HUD pollen bar (y=24, x=180..460)
        strip = frame[22:26, 180:460].mean(axis=0)
        # Filled pixels are warm gold (R>180, G>120) or full red (R>180, G<110, B<100)
        filled = (strip[:, 0] > 165) & ((strip[:, 1] > 110) | (strip[:, 2] < 95))
        return round(float(filled.mean() * 100.0), 1)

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

    def analyze(self, frame: np.ndarray, base_hud: HUDState | None = None) -> HUDState:
        bag_pct_px = self.measure_bag_pct(frame)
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
