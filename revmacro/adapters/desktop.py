"""Cross-platform Roblox capture (mss) and OS input (pynput) adapter.

All GUI/display libraries are lazily imported so importing this module on
headless Linux containers never fails.
"""

from __future__ import annotations

import importlib.util
import platform
import time
from typing import Any

import numpy as np

from revmacro.adapters.base import MacroAdapter


def compute_effective_movespeed(
    base_movespeed: float,
    haste_stacks: int = 0,
    bear_morph: bool = False,
    oil_active: bool = False,
) -> float:
    """Estimate Bee Swarm Simulator movement speed in studs/sec."""
    speed = max(12.0, base_movespeed)
    haste = max(0, min(10, haste_stacks))
    speed *= 1.0 + 0.10 * haste
    if bear_morph:
        speed += 4.0
    if oil_active:
        speed *= 1.2
    return round(speed, 2)


class DesktopHardwareAdapter(MacroAdapter):
    """Drives a real Roblox client via mss screen capture and pynput input."""

    name = "desktop"

    def __init__(
        self,
        monitor_region: dict[str, int] | None = None,
        on_toggle_pause: Any = None,
        on_emergency_stop: Any = None,
    ) -> None:
        self.os_name = platform.system().lower()
        self.monitor_region = monitor_region
        self.on_toggle_pause = on_toggle_pause
        self.on_emergency_stop = on_emergency_stop
        self._held_keys: set[str] = set()
        self._controller: Any = None
        self._hotkey_listener: Any = None
        self._last_error: str | None = None
        self._mss_instance: Any = None

    def _ensure_mss(self) -> Any:
        if self._mss_instance is not None:
            return self._mss_instance
        try:
            import mss  # noqa: PLC0415

            self._mss_instance = mss.mss()
            self._last_error = None
            return self._mss_instance
        except Exception as exc:
            self._last_error = f"Screen capture unavailable: {exc}"
            return None

    def _ensure_keyboard(self) -> Any:
        if self._controller is not None:
            return self._controller
        try:
            from pynput.keyboard import Controller  # noqa: PLC0415

            self._controller = Controller()
            self._last_error = None
            return self._controller
        except Exception as exc:
            self._last_error = f"Input controller unavailable: {exc}"
            return None

    def start_hotkeys(self) -> bool:
        """Bind global F1 (Start/Pause) and F3 (Emergency Stop) kill-switches."""
        if self._hotkey_listener is not None:
            return True
        try:
            from pynput import keyboard  # noqa: PLC0415

            def _on_press(key: Any) -> None:
                if key == keyboard.Key.f1 and self.on_toggle_pause:
                    self.on_toggle_pause()
                elif key == keyboard.Key.f3:
                    self.emergency_stop()
                    if self.on_emergency_stop:
                        self.on_emergency_stop()

            self._hotkey_listener = keyboard.Listener(on_press=_on_press)
            self._hotkey_listener.daemon = True
            self._hotkey_listener.start()
            return True
        except Exception as exc:
            self._last_error = f"Global hotkey listener unavailable: {exc}"
            return False

    def capture_frame(self) -> np.ndarray:
        if self.monitor_region is None:
            try:
                from desktop.vision.capture import RobloxWindowCapture  # noqa: PLC0415

                if not hasattr(self, "_roblox_capture") or self._roblox_capture is None:
                    self._roblox_capture = RobloxWindowCapture()
                frame_bgr, rect = self._roblox_capture.capture()
                if frame_bgr is not None and rect.found and rect.client_w > 0 and rect.client_h > 0:
                    self._last_error = None
                    return np.ascontiguousarray(frame_bgr[:, :, ::-1])
            except Exception:
                pass

        sct = self._ensure_mss()
        if sct is None:
            # Return blank frame if running headless without display server
            return np.zeros((380, 640, 3), dtype=np.uint8)
        try:
            region = self.monitor_region or sct.monitors[1]
            shot = sct.grab(region)
            # mss returns BGRA; convert to RGB
            arr = np.asarray(shot, dtype=np.uint8)[:, :, :3][:, :, ::-1]
            return np.ascontiguousarray(arr)
        except Exception as exc:
            self._last_error = f"Capture failed: {exc}"
            return np.zeros((380, 640, 3), dtype=np.uint8)

    def _set_key(self, char: str, pressed: bool) -> None:
        kb = self._ensure_keyboard()
        if kb is None:
            return
        if pressed and char not in self._held_keys:
            kb.press(char)
            self._held_keys.add(char)
        elif not pressed and char in self._held_keys:
            kb.release(char)
            self._held_keys.discard(char)

    def apply_movement(self, dx: float, dz: float, dt: float, jump: bool = False) -> None:
        threshold = 0.18
        self._set_key("d", dx > threshold)
        self._set_key("a", dx < -threshold)
        self._set_key("s", dz > threshold)
        self._set_key("w", dz < -threshold)
        if jump:
            self.press_key("space", hold=0.04)
        if dt > 0:
            time.sleep(min(dt, 0.2))

    def press_key(self, key: str, hold: float = 0.05) -> None:
        kb = self._ensure_keyboard()
        if kb is None:
            return
        try:
            from pynput.keyboard import Key  # noqa: PLC0415

            special = {
                "space": Key.space,
                "enter": Key.enter,
                "esc": Key.esc,
                "shift": Key.shift,
                "tab": Key.tab,
            }
            target = special.get(key.lower(), key)
            kb.press(target)
            time.sleep(max(0.01, min(hold, 0.5)))
            kb.release(target)
        except Exception as exc:
            self._last_error = f"Key press failed for '{key}': {exc}"

    def rotate_camera(self, steps: int) -> None:
        key = "." if steps > 0 else ","
        for _ in range(abs(steps)):
            self.press_key(key, hold=0.04)
            time.sleep(0.03)

    def emergency_stop(self) -> None:
        kb = self._controller
        for ch in list(self._held_keys):
            try:
                if kb is not None:
                    kb.release(ch)
            except Exception:
                pass
            self._held_keys.discard(ch)

    def get_capabilities(self) -> dict[str, Any]:
        return self.diagnostics()

    def diagnostics(self) -> dict[str, Any]:
        has_mss = importlib.util.find_spec("mss") is not None
        has_pynput = importlib.util.find_spec("pynput") is not None
        has_onnx = importlib.util.find_spec("onnxruntime") is not None
        has_webview = importlib.util.find_spec("webview") is not None
        return {
            "adapter": self.name,
            "os": self.os_name,
            "mss_installed": has_mss,
            "pynput_installed": has_pynput,
            "onnxruntime_installed": has_onnx,
            "pywebview_installed": has_webview,
            "hotkeys_supported": has_pynput and self._last_error is None,
            "kill_switch_keys": {"toggle_pause": "F1", "emergency_stop": "F3"},
            "display_ready": self._last_error is None and (has_mss or self.os_name in ("windows", "darwin")),
            "last_error": self._last_error,
            "note": (
                "Install optional extras (`pip install -e .[desktop]`) on Windows/macOS/X11 Linux "
                "for live Roblox capture and F1/F3 hotkeys."
            ),
        }
