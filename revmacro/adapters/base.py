"""Abstract MacroAdapter contract shared by Desktop hardware and BSS Simulator."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import numpy as np


class MacroAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def capture_frame(self) -> np.ndarray:
        """Capture and return an RGB uint8 image array of shape (H, W, 3)."""

    @abstractmethod
    def apply_movement(self, dx: float, dz: float, dt: float, jump: bool = False) -> None:
        """Move player along normalized field vector (dx, dz) for `dt` seconds."""

    @abstractmethod
    def press_key(self, key: str, hold: float = 0.05) -> None:
        """Tap or hold a single keyboard key."""

    @abstractmethod
    def rotate_camera(self, steps: int) -> None:
        """Snap camera left (negative) or right (positive) in 45-degree increments."""

    @abstractmethod
    def get_capabilities(self) -> dict[str, Any]:
        """Return adapter readiness and platform diagnostic metadata."""

    @abstractmethod
    def emergency_stop(self) -> None:
        """Immediately release all held keys and halt active input."""
