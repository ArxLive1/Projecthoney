"""Toggleable topmost click-through overlay using tkinter + Win32 WS_EX styles.

Credits: ARX
Applies WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW |
WS_EX_NOACTIVATE on Windows so mouse clicks pass straight through and focus is
never stolen from Roblox. Gracefully degrades to headless state tracking on
Linux/CI without DISPLAY/WAYLAND_DISPLAY.
"""

from __future__ import annotations

import ctypes
import os
import sys
from typing import Any, Mapping, Sequence

from desktop.vision.capture import WindowRect
from desktop.vision.detector import Detection

__credits__ = "ARX"

TRANSPARENT_KEY = "#010101"

# Win32 extended window style constants
_GWL_EXSTYLE = -20
_WS_EX_LAYERED = 0x00080000
_WS_EX_TRANSPARENT = 0x00000020
_WS_EX_TOPMOST = 0x00000008
_WS_EX_TOOLWINDOW = 0x00000080
_WS_EX_NOACTIVATE = 0x08000000
_OVERLAY_EX_STYLE = (
    _WS_EX_LAYERED
    | _WS_EX_TRANSPARENT
    | _WS_EX_TOPMOST
    | _WS_EX_TOOLWINDOW
    | _WS_EX_NOACTIVATE
)

_LABEL_COLORS: dict[str, str] = {
    "token_link": "#FACC15",
    "ability_token": "#4ADE80",
    "rare_drop": "#E879F9",
    "beesmas_snowflake": "#67E8F9",
    "pollen_bubble": "#60A5FA",
    "hazard": "#F87171",
    "vicious_spike": "#F87171",
}


def _color_for_label(label: str) -> str:
    return _LABEL_COLORS.get(label, "#FDE047")


def _apply_win32_clickthrough(hwnd: int) -> bool:  # pragma: no cover - Windows-only
    if sys.platform != "win32" or not hwnd:
        return False
    try:
        user32 = ctypes.windll.user32
        get_ptr = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
        set_ptr = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
        get_ptr.argtypes = [ctypes.c_void_p, ctypes.c_int]
        get_ptr.restype = ctypes.c_ssize_t
        set_ptr.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        set_ptr.restype = ctypes.c_ssize_t
        current = int(get_ptr(ctypes.c_void_p(hwnd), _GWL_EXSTYLE))
        set_ptr(ctypes.c_void_p(hwnd), _GWL_EXSTYLE, current | _OVERLAY_EX_STYLE)
        return True
    except Exception:
        return False


class TransparentOverlay:
    """Click-through topmost detection bounding-box overlay with headless fallback."""

    def __init__(
        self,
        *,
        enabled: bool = False,
        opacity: float = 0.88,
        force_headless: bool = False,
    ) -> None:
        self.enabled: bool = bool(enabled)
        self.opacity: float = max(0.10, min(1.0, float(opacity)))
        self.window_rect: WindowRect = WindowRect()
        self.last_drawn: list[dict[str, Any]] = []
        self.is_headless: bool = True
        self._root: Any = None
        self._canvas: Any = None
        self._force_headless = bool(force_headless)

        if not self._force_headless and self._display_present():
            self._init_tk()

    @staticmethod
    def _display_present() -> bool:
        if sys.platform == "win32":
            return True
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))

    def _init_tk(self) -> None:  # pragma: no cover - GUI display path
        try:
            import tkinter as tk

            root = tk.Tk()
            root.withdraw()
            root.overrideredirect(True)
            root.wm_attributes("-topmost", True)
            root.wm_attributes("-alpha", self.opacity)
            try:
                root.wm_attributes("-transparentcolor", TRANSPARENT_KEY)
            except tk.TclError:
                pass
            root.configure(bg=TRANSPARENT_KEY)
            canvas = tk.Canvas(
                root,
                bg=TRANSPARENT_KEY,
                highlightthickness=0,
                bd=0,
            )
            canvas.pack(fill="both", expand=True)
            root.update_idletasks()
            if sys.platform == "win32":
                hwnd = int(root.winfo_id())
                _apply_win32_clickthrough(hwnd)
            self._root = root
            self._canvas = canvas
            self.is_headless = False
            if self.enabled:
                root.deiconify()
        except Exception:
            self._root = None
            self._canvas = None
            self.is_headless = True

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = bool(enabled)
        if not self.enabled:
            self.clear()
        if not self.is_headless and self._root is not None:  # pragma: no cover
            try:
                if self.enabled:
                    self._root.deiconify()
                    self._root.wm_attributes("-topmost", True)
                else:
                    self._root.withdraw()
                self._root.update_idletasks()
            except Exception:
                pass

    def set_opacity(self, opacity: float) -> None:
        self.opacity = max(0.10, min(1.0, float(opacity)))
        if not self.is_headless and self._root is not None:  # pragma: no cover
            try:
                self._root.wm_attributes("-alpha", self.opacity)
            except Exception:
                pass

    def clear(self) -> None:
        self.last_drawn = []
        if not self.is_headless and self._canvas is not None:  # pragma: no cover
            try:
                self._canvas.delete("all")
                self._root.update_idletasks()
            except Exception:
                pass

    def update(
        self,
        detections: Sequence[Detection | Mapping[str, Any]],
        window_rect: WindowRect | None = None,
    ) -> list[dict[str, Any]]:
        """Render bounding boxes over the target client rect (or track metadata headlessly)."""
        if window_rect is not None:
            self.window_rect = window_rect

        if not self.enabled:
            if self.last_drawn:
                self.clear()
            return []

        drawn: list[dict[str, Any]] = []
        cw = self.window_rect.client_w
        ch = self.window_rect.client_h
        for det in detections:
            if isinstance(det, Detection):
                label = det.label
                conf = float(det.confidence)
                x1, y1 = int(det.px), int(det.py)
                x2, y2 = int(det.px + det.pw), int(det.py + det.ph)
                region = det.region
                source = det.source
            else:
                label = str(det.get("label", "object"))
                conf = float(det.get("confidence", 0.0))
                if "px" in det and "pw" in det:
                    x1 = int(det.get("px", 0))
                    y1 = int(det.get("py", 0))
                    x2 = x1 + int(det.get("pw", 0))
                    y2 = y1 + int(det.get("ph", 0))
                else:
                    x1 = int(round(float(det.get("nx", 0.0)) * cw))
                    y1 = int(round(float(det.get("ny", 0.0)) * ch))
                    x2 = x1 + int(round(float(det.get("nw", 0.0)) * cw))
                    y2 = y1 + int(round(float(det.get("nh", 0.0)) * ch))
                region = str(det.get("region", "field_play_area"))
                source = str(det.get("source", "opencv"))
            drawn.append(
                {
                    "label": label,
                    "confidence": round(conf, 4),
                    "x1": x1,
                    "y1": y1,
                    "x2": x2,
                    "y2": y2,
                    "color": _color_for_label(label),
                    "region": region,
                    "source": source,
                }
            )

        self.last_drawn = drawn

        if not self.is_headless and self._root is not None and self._canvas is not None:  # pragma: no cover
            try:
                if cw > 0 and ch > 0:
                    gx = self.window_rect.client_x
                    gy = self.window_rect.client_y
                    self._root.geometry(f"{cw}x{ch}+{gx}+{gy}")
                self._canvas.delete("all")
                for box in drawn:
                    x1, y1, x2, y2 = box["x1"], box["y1"], box["x2"], box["y2"]
                    color = box["color"]
                    self._canvas.create_rectangle(x1, y1, x2, y2, outline=color, width=2)
                    caption = f"{box['label']} {int(round(box['confidence'] * 100))}%"
                    ty = max(10, y1 - 8)
                    pill_w = max(48, len(caption) * 7 + 8)
                    self._canvas.create_rectangle(
                        x1, ty - 9, x1 + pill_w, ty + 7, fill="#111827", outline=color, width=1
                    )
                    self._canvas.create_text(
                        x1 + 4,
                        ty - 1,
                        anchor="w",
                        text=caption,
                        fill=color,
                        font=("Segoe UI", 8, "bold"),
                    )
                self._root.update_idletasks()
                self._root.update()
            except Exception:
                pass

        return drawn

    def close(self) -> None:
        self.last_drawn = []
        if self._root is not None:  # pragma: no cover
            try:
                self._root.destroy()
            except Exception:
                pass
        self._root = None
        self._canvas = None
