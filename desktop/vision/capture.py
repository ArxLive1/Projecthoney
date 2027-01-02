"""External Roblox window locator, DPI helpers, mss capture, and synthetic frames.

Credits: ARX
Strictly external screen capture (Win32 client rect + mss BGRA->BGR).
Zero Roblox process injection or memory access.
"""

from __future__ import annotations

import base64
import ctypes
import math
import os
import sys
import time
from dataclasses import asdict, dataclass
from typing import Any, Mapping, Sequence

import cv2
import numpy as np

try:
    import mss  # type: ignore[import-untyped]
except Exception:  # pragma: no cover - optional runtime dependency guard
    mss = None  # type: ignore[assignment]

__credits__ = "ARX"

_DEFAULT_DPI = 96
_DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
_PROCESS_PER_MONITOR_DPI_AWARE = 2
_PW_RENDERFULLCONTENT = 0x00000002
_PW_CLIENTONLY_RENDERFULLCONTENT = 0x00000003  # PW_CLIENTONLY | PW_RENDERFULLCONTENT
_DWMWA_EXTENDED_FRAME_BOUNDS = 9
_MONITOR_DEFAULTTONEAREST = 2
_SRCCOPY = 0x00CC0020
_BLACK_FRAME_THRESHOLD = 2.5
_MIN_OK_WIDTH = 1280
_MIN_OK_HEIGHT = 700
_dpi_initialized = False

_EXCLUDED_PROCESS_NAMES: frozenset[str] = frozenset({
    "chrome.exe",
    "msedge.exe",
    "firefox.exe",
    "brave.exe",
    "opera.exe",
    "operagx.exe",
    "vivaldi.exe",
    "arc.exe",
    "discord.exe",
    "code.exe",
    "explorer.exe",
    "projecthoney-desktop.exe",
    "projecthoney-desktop-windows-amd64.exe",
    "projecthoney-vision.exe",
})

_GENERIC_HOST_PROCESS_NAMES: frozenset[str] = frozenset({
    "windows10universal.exe",
    "applicationframehost.exe",
    "robloxplayerlauncher.exe",
})


@dataclass(slots=True)
class WindowRect:
    """Physical pixel client rectangle and window metadata for the target window."""

    found: bool = False
    hwnd: int = 0
    title: str = ""
    class_name: str = ""
    process_name: str = ""
    client_x: int = 0
    client_y: int = 0
    client_w: int = 0
    client_h: int = 0
    dpi: int = _DEFAULT_DPI
    scale_factor: float = 1.0
    is_focused: bool = False
    is_minimized: bool = False
    session_id: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize matching the Go/Python/UI IPC contract."""
        data = asdict(self)
        data["hwnd"] = f"0x{self.hwnd:X}" if self.hwnd else ""
        return data


def matches_process_session(
    current_session: int | None,
    target_session: int | None,
    enforce: bool = True,
) -> bool:
    """Return True when the target window belongs to the active OS/RDP session."""
    if not enforce:
        return True
    if current_session is None or target_session is None:
        return True
    return int(current_session) == int(target_session)


def compute_scale_factor(dpi: int | float) -> float:
    """Convert Win32 DPI (e.g. 96, 120, 144, 168, 192) to scale factor (1.0..2.0)."""
    try:
        value = float(dpi)
    except (TypeError, ValueError):
        return 1.0
    if not math.isfinite(value) or value <= 0.0:
        return 1.0
    return value / float(_DEFAULT_DPI)


def logical_to_physical_rect(
    rect: Sequence[float] | Mapping[str, float],
    scale_factor: float,
) -> tuple[int, int, int, int]:
    """Scale a logical (x, y, w, h) rect to integer physical pixels."""
    if not math.isfinite(scale_factor) or scale_factor <= 0.0:
        scale_factor = 1.0
    if isinstance(rect, Mapping):
        x = float(rect.get("x", rect.get("left", 0.0)))
        y = float(rect.get("y", rect.get("top", 0.0)))
        w = float(rect.get("w", rect.get("width", 0.0)))
        h = float(rect.get("h", rect.get("height", 0.0)))
    else:
        x, y, w, h = (float(rect[0]), float(rect[1]), float(rect[2]), float(rect[3]))
    px = int(round(x * scale_factor))
    py = int(round(y * scale_factor))
    pw = max(0, int(round(w * scale_factor)))
    ph = max(0, int(round(h * scale_factor)))
    return (px, py, pw, ph)


def clamp_capture_region(
    rect: Sequence[int] | Mapping[str, int] | WindowRect,
    virtual_monitor: Sequence[int] | Mapping[str, int],
) -> dict[str, int] | None:
    """Clamp a capture rect inside virtual desktop bounds (handles negative coordinates).

    Returns an mss-compatible ``{"left", "top", "width", "height"}`` dict,
    or ``None`` if the intersection is empty.
    """
    if isinstance(rect, WindowRect):
        x, y, w, h = rect.client_x, rect.client_y, rect.client_w, rect.client_h
    elif isinstance(rect, Mapping):
        x = int(rect.get("left", rect.get("x", rect.get("client_x", 0))))
        y = int(rect.get("top", rect.get("y", rect.get("client_y", 0))))
        w = int(rect.get("width", rect.get("w", rect.get("client_w", 0))))
        h = int(rect.get("height", rect.get("h", rect.get("client_h", 0))))
    else:
        x, y, w, h = int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3])

    if isinstance(virtual_monitor, Mapping):
        vx = int(virtual_monitor.get("left", virtual_monitor.get("x", 0)))
        vy = int(virtual_monitor.get("top", virtual_monitor.get("y", 0)))
        vw = int(virtual_monitor.get("width", virtual_monitor.get("w", 0)))
        vh = int(virtual_monitor.get("height", virtual_monitor.get("h", 0)))
    else:
        vx, vy, vw, vh = (
            int(virtual_monitor[0]),
            int(virtual_monitor[1]),
            int(virtual_monitor[2]),
            int(virtual_monitor[3]),
        )

    if w <= 0 or h <= 0 or vw <= 0 or vh <= 0:
        return None

    clamped_left = max(x, vx)
    clamped_top = max(y, vy)
    clamped_right = min(x + w, vx + vw)
    clamped_bottom = min(y + h, vy + vh)

    width = clamped_right - clamped_left
    height = clamped_bottom - clamped_top
    if width <= 0 or height <= 0:
        return None

    return {
        "left": int(clamped_left),
        "top": int(clamped_top),
        "width": int(width),
        "height": int(height),
    }


def resolve_region_box(
    client_rect: WindowRect | Sequence[int],
    norm_region: Mapping[str, float],
    *,
    screen_space: bool = False,
) -> tuple[int, int, int, int]:
    """Map normalized ``{x, y, w, h}`` in ``[0, 1]`` to an integer physical pixel box.

    The returned ``(x, y, w, h)`` box is strictly clamped inside ``client_rect``.
    When ``screen_space=False`` (default), coordinates are relative to the client
    frame origin ``(0, 0)``. When ``screen_space=True``, ``client_x/client_y`` are added.
    """
    if isinstance(client_rect, WindowRect):
        ox, oy, cw, ch = (
            client_rect.client_x,
            client_rect.client_y,
            max(0, client_rect.client_w),
            max(0, client_rect.client_h),
        )
    else:
        ox = int(client_rect[0])
        oy = int(client_rect[1])
        cw = max(0, int(client_rect[2]))
        ch = max(0, int(client_rect[3]))

    if cw == 0 or ch == 0:
        return (ox, oy, 0, 0) if screen_space else (0, 0, 0, 0)

    nx = max(0.0, min(1.0, float(norm_region.get("x", 0.0))))
    ny = max(0.0, min(1.0, float(norm_region.get("y", 0.0))))
    nw = max(0.0, float(norm_region.get("w", 0.0)))
    nh = max(0.0, float(norm_region.get("h", 0.0)))

    nx2 = max(nx, min(1.0, nx + nw))
    ny2 = max(ny, min(1.0, ny + nh))

    x1 = max(0, min(cw, int(round(nx * cw))))
    y1 = max(0, min(ch, int(round(ny * ch))))
    x2 = max(x1, min(cw, int(round(nx2 * cw))))
    y2 = max(y1, min(ch, int(round(ny2 * ch))))

    pw = x2 - x1
    ph = y2 - y1
    if screen_space:
        return (ox + x1, oy + y1, pw, ph)
    return (x1, y1, pw, ph)


def enable_dpi_awareness() -> str:
    """Enable Windows Per-Monitor DPI Awareness V2 safely (no-op on non-Windows).

    Tries ``SetProcessDpiAwarenessContext(-4)``, falling back to
    ``shcore.SetProcessDpiAwareness(2)`` and ``user32.SetProcessDPIAware()``.
    """
    global _dpi_initialized
    if sys.platform != "win32":
        return "noop_non_windows"
    if _dpi_initialized:
        return "already_initialized"

    try:  # pragma: no cover - Windows-only Win32 API path
        user32 = ctypes.windll.user32
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetProcessDpiAwarenessContext.restype = ctypes.c_int
        if user32.SetProcessDpiAwarenessContext(
            ctypes.c_void_p(_DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)
        ):
            _dpi_initialized = True
            return "per_monitor_v2"
    except Exception:
        pass

    try:  # pragma: no cover - Windows-only fallback
        shcore = ctypes.windll.shcore
        shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]
        shcore.SetProcessDpiAwareness.restype = ctypes.c_long
        hr = shcore.SetProcessDpiAwareness(_PROCESS_PER_MONITOR_DPI_AWARE)
        # S_OK (0) or E_ACCESSDENIED (already set in manifest/host)
        if hr in (0, -2147024891):
            _dpi_initialized = True
            return "per_monitor_v1"
    except Exception:
        pass

    try:  # pragma: no cover - legacy Windows fallback
        user32 = ctypes.windll.user32
        if user32.SetProcessDPIAware():
            _dpi_initialized = True
            return "system_aware"
    except Exception:
        pass

    return "unavailable"


def mss_available() -> bool:
    """Return True if the mss library can be imported."""
    return mss is not None


class _Win32Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _Win32Rect(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class _Win32MonitorInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint32),
        ("rcMonitor", _Win32Rect),
        ("rcWork", _Win32Rect),
        ("dwFlags", ctypes.c_uint32),
    ]


def is_browser_or_excluded_process(process_name: str) -> bool:
    """Return True for browsers, editors, or Projecthoney's own windows."""
    if not process_name:
        return False
    base = os.path.basename(str(process_name).replace("\\", "/")).strip().lower()
    return base in _EXCLUDED_PROCESS_NAMES


def resolve_physical_client_bounds(
    client_rect: tuple[int, int, int, int] | None,
    *,
    window_rect: tuple[int, int, int, int] | None = None,
    dwm_rect: tuple[int, int, int, int] | None = None,
    monitor_rect: tuple[int, int, int, int] | None = None,
    dpi: int = _DEFAULT_DPI,
    is_minimized: bool = False,
) -> tuple[int, int, int, int, float, str]:
    """Resolve physical pixel (x, y, w, h, scale_factor, source) with fullscreen/UWP fallbacks."""
    scale = compute_scale_factor(dpi)
    if is_minimized:
        if client_rect is not None:
            return (int(client_rect[0]), int(client_rect[1]), 0, 0, scale, "minimized")
        return (0, 0, 0, 0, scale, "minimized")

    for name, rect in (
        ("client", client_rect),
        ("dwm_extended", dwm_rect),
        ("window", window_rect),
        ("monitor", monitor_rect),
    ):
        if rect is None:
            continue
        x, y, w, h = int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3])
        if w > 0 and h > 0:
            return (x, y, w, h, scale, name)
    return (0, 0, 0, 0, scale, "empty")


def select_best_roblox_window(
    candidates: Sequence[WindowRect],
    *,
    window_titles: Sequence[str] = ("roblox",),
    process_names: Sequence[str] = ("robloxplayerbeta.exe", "windows10universal.exe"),
) -> WindowRect | None:
    """Rank candidate HWNDs, discarding excluded processes and non-minimized 0x0 helpers."""
    titles_l = tuple(t.strip().lower() for t in window_titles if str(t).strip())
    procs_l = tuple(p.strip().lower() for p in process_names if str(p).strip())
    scored: list[tuple[int, int, WindowRect]] = []
    for cand in candidates:
        if not cand.found:
            continue
        proc_l = os.path.basename(str(cand.process_name or "").replace("\\", "/")).strip().lower()
        title_l = str(cand.title or "").strip().lower()
        if is_browser_or_excluded_process(proc_l):
            continue
        if not cand.is_minimized and (cand.client_w <= 0 or cand.client_h <= 0):
            continue

        title_match = any(t in title_l for t in titles_l)
        proc_match = proc_l in procs_l if proc_l else False
        is_generic_host = proc_l in _GENERIC_HOST_PROCESS_NAMES

        if is_generic_host and titles_l and not title_match:
            continue
        if not (proc_match or (is_generic_host and title_match) or (not proc_l and title_match)):
            continue

        area = max(0, int(cand.client_w)) * max(0, int(cand.client_h))
        score = 0
        if proc_l == "robloxplayerbeta.exe":
            score += 40
        elif proc_l == "windows10universal.exe":
            score += 35
        elif proc_l == "applicationframehost.exe":
            score += 20
        elif proc_l == "robloxplayerlauncher.exe":
            score += 15
        elif proc_match:
            score += 30
        if title_match:
            score += 15
        if cand.is_focused:
            score += 100
        if not cand.is_minimized:
            score += 25
        score += min(30, area // 100_000)
        scored.append((score, area, cand))

    if not scored:
        return None
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return scored[0][2]


def _configure_win32_locator_signatures(
    user32: Any,
    kernel32: Any,
    dwmapi: Any = None,
    wndenumproc_type: Any = None,
) -> None:  # pragma: no cover - Win32 only
    """Set 64-bit-safe argtypes/restype on all Win32 window-locator API calls."""
    VP = ctypes.c_void_p
    CI = ctypes.c_int
    CU = ctypes.c_uint
    CL = ctypes.c_long
    CUL = ctypes.c_ulong

    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = VP
    user32.IsWindowVisible.argtypes = [VP]
    user32.IsWindowVisible.restype = CI
    user32.IsIconic.argtypes = [VP]
    user32.IsIconic.restype = CI
    user32.GetWindowTextLengthW.argtypes = [VP]
    user32.GetWindowTextLengthW.restype = CI
    user32.GetWindowTextW.argtypes = [VP, ctypes.c_wchar_p, CI]
    user32.GetWindowTextW.restype = CI
    user32.GetClassNameW.argtypes = [VP, ctypes.c_wchar_p, CI]
    user32.GetClassNameW.restype = CI
    user32.GetWindowThreadProcessId.argtypes = [VP, ctypes.POINTER(CUL)]
    user32.GetWindowThreadProcessId.restype = CUL
    user32.GetClientRect.argtypes = [VP, ctypes.POINTER(_Win32Rect)]
    user32.GetClientRect.restype = CI
    user32.GetWindowRect.argtypes = [VP, ctypes.POINTER(_Win32Rect)]
    user32.GetWindowRect.restype = CI
    user32.ClientToScreen.argtypes = [VP, ctypes.POINTER(_Win32Point)]
    user32.ClientToScreen.restype = CI
    if hasattr(user32, "MonitorFromWindow"):
        user32.MonitorFromWindow.argtypes = [VP, CU]
        user32.MonitorFromWindow.restype = VP
    if hasattr(user32, "GetMonitorInfoW"):
        user32.GetMonitorInfoW.argtypes = [VP, ctypes.POINTER(_Win32MonitorInfo)]
        user32.GetMonitorInfoW.restype = CI
    if hasattr(user32, "GetDpiForWindow"):
        user32.GetDpiForWindow.argtypes = [VP]
        user32.GetDpiForWindow.restype = CU
    if wndenumproc_type is not None:
        user32.EnumWindows.argtypes = [wndenumproc_type, ctypes.c_ssize_t]
        user32.EnumWindows.restype = CI

    kernel32.OpenProcess.argtypes = [CUL, CI, CUL]
    kernel32.OpenProcess.restype = VP
    kernel32.QueryFullProcessImageNameW.argtypes = [VP, CUL, ctypes.c_wchar_p, ctypes.POINTER(CUL)]
    kernel32.QueryFullProcessImageNameW.restype = CI
    kernel32.CloseHandle.argtypes = [VP]
    kernel32.CloseHandle.restype = CI
    kernel32.GetCurrentProcessId.argtypes = []
    kernel32.GetCurrentProcessId.restype = CUL
    kernel32.ProcessIdToSessionId.argtypes = [CUL, ctypes.POINTER(CUL)]
    kernel32.ProcessIdToSessionId.restype = CI

    if dwmapi is not None and hasattr(dwmapi, "DwmGetWindowAttribute"):
        dwmapi.DwmGetWindowAttribute.argtypes = [VP, CU, VP, CU]
        dwmapi.DwmGetWindowAttribute.restype = CL



def _compute_frame_brightness(frame: np.ndarray | None) -> float:
    if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
        return 0.0
    return float(np.mean(frame))


def compute_capture_diagnostics(
    rect: WindowRect,
    *,
    frame_brightness: float,
    is_black_frame: bool,
    active_capture_backend: str,
) -> dict[str, Any]:
    """Build live capture health diagnostics matching the IPC vision_health contract."""
    cw = max(0, int(rect.client_w))
    ch = max(0, int(rect.client_h))
    res_ok = bool(cw >= _MIN_OK_WIDTH and ch >= _MIN_OK_HEIGHT) if rect.found else False
    res_label = f"{cw}x{ch}" if (rect.found and cw > 0 and ch > 0) else "0x0"

    if not rect.found:
        hint = "Open Roblox and keep its window visible on screen."
    elif rect.is_minimized:
        hint = "Roblox is minimized — restore the window so frames can be captured."
    elif is_black_frame:
        hint = (
            "Captured frame is nearly black. Switch Capture Mode to Window Direct "
            "(PrintWindow) or disable fullscreen exclusive mode in Roblox."
        )
    elif not res_ok:
        hint = (
            f"Client area {res_label} is smaller than recommended 1280x700. "
            "Maximize Roblox or use 100% display scaling."
        )
    elif active_capture_backend == "unavailable":
        hint = "Screen capture backend is unavailable on this host."
    else:
        hint = "Capture looks healthy."

    return {
        "frame_brightness": round(max(0.0, min(255.0, float(frame_brightness))), 2),
        "is_black_frame": bool(is_black_frame),
        "resolution_ok": res_ok,
        "resolution_label": res_label,
        "active_capture_backend": str(active_capture_backend),
        "capture_hint": hint,
    }


class _Win32BitmapInfoHeader(ctypes.Structure):
    _fields_ = [
        ("biSize", ctypes.c_uint32),
        ("biWidth", ctypes.c_int32),
        ("biHeight", ctypes.c_int32),
        ("biPlanes", ctypes.c_uint16),
        ("biBitCount", ctypes.c_uint16),
        ("biCompression", ctypes.c_uint32),
        ("biSizeImage", ctypes.c_uint32),
        ("biXPelsPerMeter", ctypes.c_int32),
        ("biYPelsPerMeter", ctypes.c_int32),
        ("biClrUsed", ctypes.c_uint32),
        ("biClrImportant", ctypes.c_uint32),
    ]


class _Win32BitmapInfo(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", _Win32BitmapInfoHeader),
        ("bmiColors", ctypes.c_uint32 * 3),
    ]


class RobloxWindowCapture:
    """External screen capture restricted to the Roblox client area.

    On Windows, locates the Roblox HWND via ctypes Win32 APIs and captures its
    DPI-aware physical client area via ``mss`` and/or Win32 ``PrintWindow``
    (``PW_CLIENTONLY | PW_RENDERFULLCONTENT``) fallback for black frames.
    On Linux/headless environments, degrades cleanly without crashing.
    """

    def __init__(
        self,
        window_titles: Sequence[str] | None = None,
        process_names: Sequence[str] | None = None,
        current_session_only: bool = True,
        capture_mode: str = "auto",
    ) -> None:
        self.window_titles = tuple(t.lower() for t in (window_titles or ("Roblox",)))
        self.process_names = tuple(
            p.lower()
            for p in (process_names or ("RobloxPlayerBeta.exe", "Windows10Universal.exe"))
        )
        self.current_session_only = bool(current_session_only)
        mode = str(capture_mode or "auto").strip().lower()
        self.capture_mode = mode if mode in ("auto", "mss", "window_direct", "wgc_dxgi") else "auto"
        self._sct: Any = None
        self._last_rect = WindowRect()
        self._last_brightness: float = 0.0
        self._last_is_black: bool = False
        self._is_windows = sys.platform == "win32"
        self._active_backend: str = "mss" if mss is not None else ("print_window" if self._is_windows else "unavailable")
        self._display_available = self._is_windows or bool(
            os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
        )
        if self._is_windows:
            enable_dpi_awareness()

    @property
    def active_capture_backend(self) -> str:
        """Report the active capture backend (mss, print_window, or unavailable)."""
        return self._active_backend

    def capture_diagnostics(self) -> dict[str, Any]:
        return compute_capture_diagnostics(
            self._last_rect,
            frame_brightness=self._last_brightness,
            is_black_frame=self._last_is_black,
            active_capture_backend=self.active_capture_backend,
        )

    def _ensure_mss(self) -> Any:
        if mss is None:
            return None
        if self._sct is not None:
            return self._sct
        if not self._display_available:
            return None
        try:
            self._sct = mss.mss()
            return self._sct
        except Exception:
            self._sct = None
            return None

    def _get_current_session_id_win32(self) -> int | None:  # pragma: no cover - Win32 only
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.GetCurrentProcessId.argtypes = []
            kernel32.GetCurrentProcessId.restype = ctypes.c_ulong
            kernel32.ProcessIdToSessionId.argtypes = [
                ctypes.c_ulong,
                ctypes.POINTER(ctypes.c_ulong),
            ]
            kernel32.ProcessIdToSessionId.restype = ctypes.c_int
            cur_pid = int(kernel32.GetCurrentProcessId())
            sess = ctypes.c_ulong(0)
            if kernel32.ProcessIdToSessionId(cur_pid, ctypes.byref(sess)):
                return int(sess.value)
        except Exception:
            pass
        return None

    def _get_process_session_id_win32(self, pid: int) -> int | None:  # pragma: no cover - Win32 only
        if not pid:
            return None
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.ProcessIdToSessionId.argtypes = [
                ctypes.c_ulong,
                ctypes.POINTER(ctypes.c_ulong),
            ]
            kernel32.ProcessIdToSessionId.restype = ctypes.c_int
            sess = ctypes.c_ulong(0)
            if kernel32.ProcessIdToSessionId(int(pid), ctypes.byref(sess)):
                return int(sess.value)
        except Exception:
            pass
        return None

    def _get_process_name_win32(self, pid: int) -> str:  # pragma: no cover - Win32 only
        if not pid:
            return ""
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ""
        try:
            buf_len = ctypes.c_ulong(512)
            buf = ctypes.create_unicode_buffer(buf_len.value)
            if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(buf_len)):
                return os.path.basename(buf.value)
            return ""
        finally:
            kernel32.CloseHandle(handle)

    def _get_window_dpi_win32(self, hwnd: int) -> int:  # pragma: no cover - Win32 only
        try:
            user32 = ctypes.windll.user32
            user32.GetDpiForWindow.argtypes = [ctypes.c_void_p]
            user32.GetDpiForWindow.restype = ctypes.c_uint
            dpi = int(user32.GetDpiForWindow(ctypes.c_void_p(hwnd)))
            if dpi > 0:
                return dpi
        except Exception:
            pass
        return _DEFAULT_DPI

    def locate(self) -> WindowRect:
        """Locate the Roblox window and return its physical client rect metadata."""
        if not self._is_windows:
            self._last_rect = WindowRect(found=False)
            return self._last_rect

        try:  # pragma: no cover - Windows-only enumeration
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            dwmapi = getattr(ctypes.windll, "dwmapi", None)
            try:
                dwmapi = ctypes.windll.dwmapi
            except Exception:
                dwmapi = None
            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_ssize_t)
            _configure_win32_locator_signatures(user32, kernel32, dwmapi=dwmapi, wndenumproc_type=WNDENUMPROC)

            candidates: list[WindowRect] = []
            fg_hwnd = int(user32.GetForegroundWindow() or 0)
            current_session = self._get_current_session_id_win32()

            def _enum_cb(hwnd_ptr: int, _lparam: int) -> int:
                hwnd = int(hwnd_ptr or 0)
                if not hwnd or not user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
                    return 1

                title_len = int(user32.GetWindowTextLengthW(ctypes.c_void_p(hwnd)))
                title_buf = ctypes.create_unicode_buffer(max(1, title_len + 1))
                user32.GetWindowTextW(ctypes.c_void_p(hwnd), title_buf, len(title_buf))
                title = title_buf.value.strip()

                cls_buf = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(ctypes.c_void_p(hwnd), cls_buf, len(cls_buf))
                class_name = cls_buf.value.strip()

                pid = ctypes.c_ulong(0)
                user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
                pid_val = int(pid.value)
                proc_name = self._get_process_name_win32(pid_val)

                if is_browser_or_excluded_process(proc_name):
                    return 1

                title_l = title.lower()
                proc_l = proc_name.lower()
                proc_match = any(p and p == proc_l for p in self.process_names)
                generic_host_match = proc_l in _GENERIC_HOST_PROCESS_NAMES
                title_match = any(t and t in title_l for t in self.window_titles)
                if generic_host_match and self.window_titles and not title_match:
                    return 1
                if not (proc_match or (generic_host_match and title_match) or (not proc_l and title_match)):
                    return 1

                target_session = self._get_process_session_id_win32(pid_val)
                if not matches_process_session(
                    current_session,
                    target_session,
                    enforce=self.current_session_only,
                ):
                    return 1

                is_minimized = bool(user32.IsIconic(ctypes.c_void_p(hwnd)))
                crect = _Win32Rect()
                client_tuple: tuple[int, int, int, int] | None = None
                if user32.GetClientRect(ctypes.c_void_p(hwnd), ctypes.byref(crect)):
                    origin = _Win32Point(0, 0)
                    user32.ClientToScreen(ctypes.c_void_p(hwnd), ctypes.byref(origin))
                    client_tuple = (
                        int(origin.x),
                        int(origin.y),
                        max(0, int(crect.right - crect.left)),
                        max(0, int(crect.bottom - crect.top)),
                    )

                window_tuple: tuple[int, int, int, int] | None = None
                wrect = _Win32Rect()
                if user32.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(wrect)):
                    window_tuple = (
                        int(wrect.left),
                        int(wrect.top),
                        max(0, int(wrect.right - wrect.left)),
                        max(0, int(wrect.bottom - wrect.top)),
                    )

                dwm_tuple: tuple[int, int, int, int] | None = None
                if dwmapi is not None and hasattr(dwmapi, "DwmGetWindowAttribute"):
                    try:
                        drc = _Win32Rect()
                        hr = int(
                            dwmapi.DwmGetWindowAttribute(
                                ctypes.c_void_p(hwnd),
                                _DWMWA_EXTENDED_FRAME_BOUNDS,
                                ctypes.byref(drc),
                                ctypes.sizeof(drc),
                            )
                        )
                        if hr == 0:
                            dwm_tuple = (
                                int(drc.left),
                                int(drc.top),
                                max(0, int(drc.right - drc.left)),
                                max(0, int(drc.bottom - drc.top)),
                            )
                    except Exception:
                        pass

                monitor_tuple: tuple[int, int, int, int] | None = None
                try:
                    if hasattr(user32, "MonitorFromWindow") and hasattr(user32, "GetMonitorInfoW"):
                        hmon = user32.MonitorFromWindow(ctypes.c_void_p(hwnd), _MONITOR_DEFAULTTONEAREST)
                        if hmon:
                            mi = _Win32MonitorInfo()
                            mi.cbSize = ctypes.sizeof(_Win32MonitorInfo)
                            if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                                mrc = mi.rcMonitor
                                monitor_tuple = (
                                    int(mrc.left),
                                    int(mrc.top),
                                    max(0, int(mrc.right - mrc.left)),
                                    max(0, int(mrc.bottom - mrc.top)),
                                )
                except Exception:
                    pass

                dpi = self._get_window_dpi_win32(hwnd)
                cx, cy, cw, ch, scale, _source = resolve_physical_client_bounds(
                    client_tuple,
                    window_rect=window_tuple,
                    dwm_rect=dwm_tuple,
                    monitor_rect=monitor_tuple,
                    dpi=dpi,
                    is_minimized=is_minimized,
                )
                rect = WindowRect(
                    found=True,
                    hwnd=hwnd,
                    title=title,
                    class_name=class_name,
                    process_name=proc_name,
                    client_x=cx,
                    client_y=cy,
                    client_w=cw,
                    client_h=ch,
                    dpi=dpi,
                    scale_factor=scale,
                    is_focused=(hwnd == fg_hwnd),
                    is_minimized=is_minimized,
                    session_id=(int(target_session) if target_session is not None else 0),
                )
                candidates.append(rect)
                return 1

            cb = WNDENUMPROC(_enum_cb)
            user32.EnumWindows(cb, 0)
            best = select_best_roblox_window(
                candidates,
                window_titles=self.window_titles,
                process_names=self.process_names,
            )
            if best is not None:
                self._last_rect = best
                return self._last_rect
        except Exception:
            pass

        self._last_rect = WindowRect(found=False)
        return self._last_rect

    def _capture_print_window_win32(self, rect: WindowRect) -> np.ndarray | None:  # pragma: no cover - Win32 only
        if not self._is_windows or not rect.hwnd or rect.client_w <= 0 or rect.client_h <= 0:
            return None
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        VP = ctypes.c_void_p
        CI = ctypes.c_int
        CU = ctypes.c_uint

        user32.GetDC.argtypes = [VP]
        user32.GetDC.restype = VP
        user32.ReleaseDC.argtypes = [VP, VP]
        user32.ReleaseDC.restype = CI
        user32.PrintWindow.argtypes = [VP, VP, CU]
        user32.PrintWindow.restype = CI

        gdi32.CreateCompatibleDC.argtypes = [VP]
        gdi32.CreateCompatibleDC.restype = VP
        gdi32.CreateCompatibleBitmap.argtypes = [VP, CI, CI]
        gdi32.CreateCompatibleBitmap.restype = VP
        gdi32.SelectObject.argtypes = [VP, VP]
        gdi32.SelectObject.restype = VP
        gdi32.DeleteObject.argtypes = [VP]
        gdi32.DeleteObject.restype = CI
        gdi32.DeleteDC.argtypes = [VP]
        gdi32.DeleteDC.restype = CI
        gdi32.GetDIBits.argtypes = [VP, VP, CU, CU, VP, VP, CU]
        gdi32.GetDIBits.restype = CI

        cw = int(rect.client_w)
        ch = int(rect.client_h)
        hwnd_vp = VP(rect.hwnd)
        hdc_src = user32.GetDC(hwnd_vp)
        if not hdc_src:
            return None
        mem_dc = None
        bmp = None
        old_bmp = None
        try:
            mem_dc = gdi32.CreateCompatibleDC(hdc_src)
            bmp = gdi32.CreateCompatibleBitmap(hdc_src, cw, ch)
            if not mem_dc or not bmp:
                return None
            old_bmp = gdi32.SelectObject(mem_dc, bmp)
            ok = user32.PrintWindow(hwnd_vp, mem_dc, _PW_CLIENTONLY_RENDERFULLCONTENT)
            if not ok:
                ok = user32.PrintWindow(hwnd_vp, mem_dc, _PW_RENDERFULLCONTENT)
            if not ok:
                return None

            bmi = _Win32BitmapInfo()
            bmi.bmiHeader.biSize = ctypes.sizeof(_Win32BitmapInfoHeader)
            bmi.bmiHeader.biWidth = cw
            bmi.bmiHeader.biHeight = -ch  # top-down DIB
            bmi.bmiHeader.biPlanes = 1
            bmi.bmiHeader.biBitCount = 32
            bmi.bmiHeader.biCompression = 0  # BI_RGB

            buf = (ctypes.c_ubyte * (cw * ch * 4))()
            rows = gdi32.GetDIBits(mem_dc, bmp, 0, ch, buf, ctypes.byref(bmi), 0)
            if rows != ch:
                return None
            bgra = np.frombuffer(buf, dtype=np.uint8).reshape((ch, cw, 4))
            return cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)
        except Exception:
            return None
        finally:
            if old_bmp and mem_dc:
                gdi32.SelectObject(mem_dc, old_bmp)
            if bmp:
                gdi32.DeleteObject(bmp)
            if mem_dc:
                gdi32.DeleteDC(mem_dc)
            user32.ReleaseDC(hwnd_vp, hdc_src)

    def _capture_screen_bitblt_win32(self, rect: WindowRect) -> np.ndarray | None:  # pragma: no cover - Win32 only
        if not self._is_windows or rect.client_w <= 0 or rect.client_h <= 0:
            return None
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        VP = ctypes.c_void_p
        CI = ctypes.c_int
        CU = ctypes.c_uint

        user32.GetDC.argtypes = [VP]
        user32.GetDC.restype = VP
        user32.ReleaseDC.argtypes = [VP, VP]
        user32.ReleaseDC.restype = CI
        gdi32.CreateCompatibleDC.argtypes = [VP]
        gdi32.CreateCompatibleDC.restype = VP
        gdi32.CreateCompatibleBitmap.argtypes = [VP, CI, CI]
        gdi32.CreateCompatibleBitmap.restype = VP
        gdi32.SelectObject.argtypes = [VP, VP]
        gdi32.SelectObject.restype = VP
        gdi32.BitBlt.argtypes = [VP, CI, CI, CI, CI, VP, CI, CI, CU]
        gdi32.BitBlt.restype = CI
        gdi32.DeleteObject.argtypes = [VP]
        gdi32.DeleteObject.restype = CI
        gdi32.DeleteDC.argtypes = [VP]
        gdi32.DeleteDC.restype = CI
        gdi32.GetDIBits.argtypes = [VP, VP, CU, CU, VP, VP, CU]
        gdi32.GetDIBits.restype = CI

        cw = int(rect.client_w)
        ch = int(rect.client_h)
        hdc_screen = user32.GetDC(None)
        if not hdc_screen:
            return None
        mem_dc = None
        bmp = None
        old_bmp = None
        try:
            mem_dc = gdi32.CreateCompatibleDC(hdc_screen)
            bmp = gdi32.CreateCompatibleBitmap(hdc_screen, cw, ch)
            if not mem_dc or not bmp:
                return None
            old_bmp = gdi32.SelectObject(mem_dc, bmp)
            if not gdi32.BitBlt(
                mem_dc, 0, 0, cw, ch, hdc_screen, int(rect.client_x), int(rect.client_y), _SRCCOPY
            ):
                return None
            bmi = _Win32BitmapInfo()
            bmi.bmiHeader.biSize = ctypes.sizeof(_Win32BitmapInfoHeader)
            bmi.bmiHeader.biWidth = cw
            bmi.bmiHeader.biHeight = -ch
            bmi.bmiHeader.biPlanes = 1
            bmi.bmiHeader.biBitCount = 32
            bmi.bmiHeader.biCompression = 0
            buf = (ctypes.c_ubyte * (cw * ch * 4))()
            if gdi32.GetDIBits(mem_dc, bmp, 0, ch, buf, ctypes.byref(bmi), 0) != ch:
                return None
            bgra = np.frombuffer(buf, dtype=np.uint8).reshape((ch, cw, 4))
            return cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)
        except Exception:
            return None
        finally:
            if old_bmp and mem_dc:
                gdi32.SelectObject(mem_dc, old_bmp)
            if bmp:
                gdi32.DeleteObject(bmp)
            if mem_dc:
                gdi32.DeleteDC(mem_dc)
            user32.ReleaseDC(None, hdc_screen)

    def _capture_mss(self, rect: WindowRect) -> np.ndarray | None:
        for attempt in range(2):
            sct = self._ensure_mss()
            if sct is None:
                return None
            try:
                virtual_mon = sct.monitors[0]
                clamped = clamp_capture_region(rect, virtual_mon)
                if clamped is None:
                    return None
                shot = sct.grab(clamped)
                bgra = np.asarray(shot, dtype=np.uint8)
                if bgra.size == 0:
                    raise RuntimeError("mss returned empty buffer")
                return cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)
            except Exception:
                # Monitor/fullscreen transitions invalidate cached mss handles.
                self.close()
                if attempt >= 1:
                    return None
        return None

    def capture(self) -> tuple[np.ndarray | None, WindowRect]:
        """Capture the clamped Roblox client rect as BGR uint8, with PrintWindow/BitBlt fallback."""
        rect = self.locate()
        self._last_rect = rect
        if not rect.found or rect.is_minimized or rect.client_w <= 0 or rect.client_h <= 0:
            self._last_brightness = 0.0
            self._last_is_black = False
            return None, rect

        bgr: np.ndarray | None = None
        used_backend = "unavailable"

        prefer_direct = self._is_windows and self.capture_mode in ("window_direct", "wgc_dxgi")
        if prefer_direct:
            pw_frame = self._capture_print_window_win32(rect)
            if pw_frame is not None:
                bgr = pw_frame
                used_backend = "print_window"
            if bgr is None or _compute_frame_brightness(bgr) < _BLACK_FRAME_THRESHOLD:
                mss_frame = self._capture_mss(rect)
                if mss_frame is not None and (
                    bgr is None or _compute_frame_brightness(mss_frame) > _compute_frame_brightness(bgr)
                ):
                    bgr = mss_frame
                    used_backend = "mss"
        else:
            mss_frame = self._capture_mss(rect)
            if mss_frame is not None:
                bgr = mss_frame
                used_backend = "mss"
            if self._is_windows and self.capture_mode == "auto":
                if bgr is None or _compute_frame_brightness(bgr) < _BLACK_FRAME_THRESHOLD:
                    pw_frame = self._capture_print_window_win32(rect)
                    if pw_frame is not None and (
                        bgr is None or _compute_frame_brightness(pw_frame) >= _compute_frame_brightness(bgr)
                    ):
                        bgr = pw_frame
                        used_backend = "print_window"

        if self._is_windows and (bgr is None or _compute_frame_brightness(bgr) < _BLACK_FRAME_THRESHOLD):
            bitblt_frame = self._capture_screen_bitblt_win32(rect)
            if bitblt_frame is not None and (
                bgr is None or _compute_frame_brightness(bitblt_frame) > _compute_frame_brightness(bgr)
            ):
                bgr = bitblt_frame
                used_backend = "bitblt"

        if bgr is not None:
            brightness = _compute_frame_brightness(bgr)
            self._last_brightness = brightness
            self._last_is_black = brightness < _BLACK_FRAME_THRESHOLD
            self._active_backend = used_backend
        else:
            self._last_brightness = 0.0
            self._last_is_black = False

        return bgr, rect

    def close(self) -> None:
        if self._sct is not None:
            try:
                self._sct.close()
            except Exception:
                pass
            self._sct = None


class SyntheticRobloxCapture:
    """Deterministic animated 640x360 BGR frame generator for headless demos & E2E tests.

    Renders a dark field grid, top pollen/health HUD strip, buff badges, bottom
    action hotbar, sprinkler pad, and multi-hive animated tokens (token link,
    ability, rare drop, beesmas snowflake, pollen bubble, golden bubble, precise
    target ring, triangulate mark, bloom, and hazard spike).
    """

    def __init__(self, width: int = 640, height: int = 360) -> None:
        self.width = max(160, int(width))
        self.height = max(120, int(height))
        self._frame_idx = 0
        self._start_ts = time.monotonic()
        self._last_brightness = 36.0
        self._last_is_black = False
        self._last_rect = self.locate()

    @property
    def active_capture_backend(self) -> str:
        return "synthetic"

    def capture_diagnostics(self) -> dict[str, Any]:
        return compute_capture_diagnostics(
            self._last_rect,
            frame_brightness=self._last_brightness,
            is_black_frame=self._last_is_black,
            active_capture_backend="synthetic",
        )

    def locate(self) -> WindowRect:
        return WindowRect(
            found=True,
            hwnd=0,
            title="Roblox [Synthetic]",
            class_name="WINDOWSCLIENT",
            process_name="synthetic",
            client_x=0,
            client_y=0,
            client_w=self.width,
            client_h=self.height,
            dpi=_DEFAULT_DPI,
            scale_factor=1.0,
            is_focused=True,
            is_minimized=False,
        )

    def _draw_snowflake(
        self,
        frame: np.ndarray,
        cx: int,
        cy: int,
        radius: int,
        color: tuple[int, int, int],
    ) -> None:
        for angle_deg in (0, 60, 120):
            rad = math.radians(angle_deg)
            dx = int(round(math.cos(rad) * radius))
            dy = int(round(math.sin(rad) * radius))
            cv2.line(frame, (cx - dx, cy - dy), (cx + dx, cy + dy), color, 3, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), max(4, radius // 2), color, -1, cv2.LINE_AA)

    def capture(self) -> tuple[np.ndarray, WindowRect]:
        w, h = self.width, self.height
        t = self._frame_idx * 0.14
        self._frame_idx += 1

        # Dark neutral-green field background for crisp contrast against tokens/hazards
        frame = np.full((h, w, 3), (28, 42, 26), dtype=np.uint8)

        # Subtle field grid
        grid_color = (38, 56, 36)
        step = 40
        for x in range(0, w, step):
            cv2.line(frame, (x, 0), (x, h), grid_color, 1)
        for y in range(0, h, step):
            cv2.line(frame, (0, y), (w, y), grid_color, 1)

        # Play area subtle border hint (0.06, 0.14, 0.88, 0.74)
        fx1, fy1, fw, fh = resolve_region_box(
            (0, 0, w, h), {"x": 0.06, "y": 0.14, "w": 0.88, "h": 0.74}
        )
        cv2.rectangle(frame, (fx1, fy1), (fx1 + fw, fy1 + fh), (48, 72, 46), 1)

        # Top HUD strip: pollen & health bars (inside 0.20, 0.01, 0.60, 0.09)
        hx1, hy1, hw, hh = resolve_region_box(
            (0, 0, w, h), {"x": 0.20, "y": 0.01, "w": 0.60, "h": 0.09}
        )
        cv2.rectangle(frame, (hx1, hy1), (hx1 + hw, hy1 + hh), (30, 34, 40), -1)
        bar_h = max(6, (hh - 10) // 2)
        pollen_fill = 0.55 + 0.18 * math.sin(t * 0.4)
        hp_fill = 0.82 + 0.10 * math.cos(t * 0.3)
        cv2.rectangle(
            frame,
            (hx1 + 8, hy1 + 3),
            (hx1 + 8 + int((hw - 16) * pollen_fill), hy1 + 3 + bar_h),
            (40, 200, 240),
            -1,
        )
        cv2.rectangle(
            frame,
            (hx1 + 8, hy1 + hh - 3 - bar_h),
            (hx1 + 8 + int((hw - 16) * hp_fill), hy1 + hh - 3),
            (70, 200, 80),
            -1,
        )

        # Top buff-bar strips (inside x 0.02..0.75, y 0.09..0.16; above field_play_area y=0.14)
        buff_y1 = int(round(h * 0.104))
        buff_y2 = int(round(h * 0.134))
        if buff_y2 > buff_y1 + 2:
            # 3 Haste stack badges (silver-white: high V, low S)
            haste_count = 3
            for idx in range(haste_count):
                bx = int(round(w * 0.04)) + idx * 18
                cv2.rectangle(frame, (bx, buff_y1), (bx + 12, buff_y2), (235, 235, 240), -1)
            # Bear Morph badge (warm tan-brown)
            bm_x = int(round(w * 0.04)) + haste_count * 18 + 8
            cv2.rectangle(frame, (bm_x, buff_y1), (bm_x + 14, buff_y2), (60, 120, 195), -1)
            # Oil badge (golden amber-yellow)
            oil_x = bm_x + 22
            cv2.rectangle(frame, (oil_x, buff_y1), (oil_x + 14, buff_y2), (35, 200, 235), -1)
            # Pop Star passive badge (cobalt blue)
            star_x = oil_x + 22
            cv2.rectangle(frame, (star_x, buff_y1), (star_x + 14, buff_y2), (245, 130, 35), -1)

        # Bottom action hotbar (inside 0.25, 0.89, 0.50, 0.10)
        bx1, by1, bw, bh = resolve_region_box(
            (0, 0, w, h), {"x": 0.25, "y": 0.89, "w": 0.50, "h": 0.10}
        )
        cv2.rectangle(frame, (bx1, by1), (bx1 + bw, by1 + bh), (26, 30, 36), -1)
        slot_count = 6
        slot_w = max(8, (bw - 14) // slot_count)
        for i in range(slot_count):
            sx = bx1 + 7 + i * slot_w
            cv2.rectangle(
                frame, (sx + 2, by1 + 4), (sx + slot_w - 4, by1 + bh - 4), (58, 66, 78), 1
            )

        # Subtle sprinkler base marker near lower-center of field (neutral gray-teal, avoids shift-lock box)
        sp_x = int(fx1 + fw * 0.50)
        sp_y = int(fy1 + fh * 0.84)
        cv2.ellipse(frame, (sp_x, sp_y), (14, 7), 0, 0, 360, (120, 135, 130), 2, cv2.LINE_AA)
        cv2.circle(frame, (sp_x, sp_y - 4), 4, (165, 175, 170), -1, cv2.LINE_AA)

        # 1. Golden Token Link / Ability Token (vivid yellow in BGR: 0, 235, 255)
        tx1 = int(fx1 + fw * (0.22 + 0.06 * math.sin(t)))
        ty1 = int(fy1 + fh * (0.34 + 0.06 * math.cos(t * 0.9)))
        cv2.circle(frame, (tx1, ty1), 16, (0, 235, 255), -1, cv2.LINE_AA)
        cv2.circle(frame, (tx1, ty1), 16, (0, 170, 210), 2, cv2.LINE_AA)

        # 2. Second Ability Token (vivid emerald-lime circle in BGR: 40, 235, 80)
        tx2 = int(fx1 + fw * (0.43 + 0.06 * math.cos(t * 0.8)))
        ty2 = int(fy1 + fh * (0.68 + 0.05 * math.sin(t * 1.1)))
        cv2.circle(frame, (tx2, ty2), 14, (40, 235, 80), -1, cv2.LINE_AA)
        cv2.circle(frame, (tx2, ty2), 14, (20, 150, 45), 2, cv2.LINE_AA)

        # 3. Rare Drop (vivid magenta/purple diamond in BGR: 235, 45, 230)
        rx = int(fx1 + fw * (0.74 + 0.05 * math.sin(t * 0.7 + 1.0)))
        ry = int(fy1 + fh * (0.30 + 0.06 * math.sin(t * 1.2)))
        diamond = np.array(
            [[rx, ry - 15], [rx + 15, ry], [rx, ry + 15], [rx - 15, ry]], dtype=np.int32
        )
        cv2.fillConvexPoly(frame, diamond, (235, 45, 230), cv2.LINE_AA)

        # 4. Beesmas Snowflake (bright icy cyan-white in BGR: 255, 245, 175)
        sx = int(fx1 + fw * (0.57 + 0.05 * math.sin(t * 0.55 + 2.0)))
        sy = int(fy1 + fh * (0.24 + 0.05 * math.cos(t * 0.85)))
        self._draw_snowflake(frame, sx, sy, 16, (255, 245, 175))

        # 5. Pollen Bubble (vivid cobalt blue in BGR: 255, 120, 20)
        pbx = int(fx1 + fw * (0.24 + 0.05 * math.cos(t * 0.65 + 0.5)))
        pby = int(fy1 + fh * (0.72 + 0.05 * math.sin(t * 0.75)))
        cv2.circle(frame, (pbx, pby), 15, (255, 120, 20), -1, cv2.LINE_AA)
        cv2.circle(frame, (pbx - 5, pby - 5), 4, (255, 210, 140), -1, cv2.LINE_AA)

        # 6. Hazard Spike (vivid crimson red triangle in BGR: 30, 30, 245)
        hzx = int(fx1 + fw * (0.82 + 0.04 * math.cos(t * 1.05)))
        hzy = int(fy1 + fh * (0.72 + 0.05 * math.sin(t * 0.6)))
        tri = np.array(
            [[hzx, hzy - 18], [hzx - 15, hzy + 14], [hzx + 15, hzy + 14]], dtype=np.int32
        )
        cv2.fillConvexPoly(frame, tri, (30, 30, 245), cv2.LINE_AA)

        # 7. Golden Bubble (amber gold circle in BGR: 20, 170, 250)
        gbx = int(fx1 + fw * (0.14 + 0.03 * math.sin(t * 0.5)))
        gby = int(fy1 + fh * (0.56 + 0.04 * math.cos(t * 0.7)))
        cv2.circle(frame, (gbx, gby), 13, (20, 170, 250), -1, cv2.LINE_AA)
        cv2.circle(frame, (gbx - 4, gby - 4), 3, (120, 225, 255), -1, cv2.LINE_AA)

        # 8. Precise Target Ring (coral-salmon ring in BGR: 115, 145, 250)
        ptx = int(fx1 + fw * (0.64 + 0.04 * math.cos(t * 0.5)))
        pty = int(fy1 + fh * (0.54 + 0.04 * math.sin(t * 0.65)))
        cv2.circle(frame, (ptx, pty), 16, (115, 145, 250), 3, cv2.LINE_AA)
        cv2.circle(frame, (ptx, pty), 7, (115, 145, 250), 2, cv2.LINE_AA)

        # 9. Triangulate Mark (soft mint-aqua triangle in BGR: 185, 240, 175)
        trx = int(fx1 + fw * (0.86 + 0.03 * math.sin(t * 0.6)))
        try_y = int(fy1 + fh * (0.48 + 0.04 * math.cos(t * 0.55)))
        mark_tri = np.array(
            [[trx, try_y - 14], [trx - 13, try_y + 11], [trx + 13, try_y + 11]], dtype=np.int32
        )
        cv2.fillConvexPoly(frame, mark_tri, (185, 240, 175), cv2.LINE_AA)

        # 10. Bloom (soft pink blossom in BGR: 205, 155, 245)
        blx = int(fx1 + fw * (0.37 + 0.04 * math.sin(t * 0.45 + 1.4)))
        bly = int(fy1 + fh * (0.24 + 0.04 * math.cos(t * 0.75)))
        cv2.circle(frame, (blx, bly), 12, (205, 155, 245), -1, cv2.LINE_AA)
        cv2.circle(frame, (blx, bly), 4, (220, 235, 255), -1, cv2.LINE_AA)

        # Small corner label
        cv2.putText(
            frame,
            f"SYNTH #{self._frame_idx}",
            (10, 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (180, 200, 180),
            1,
            cv2.LINE_AA,
        )

        rect = self.locate()
        self._last_rect = rect
        brightness = _compute_frame_brightness(frame)
        self._last_brightness = brightness
        self._last_is_black = brightness < _BLACK_FRAME_THRESHOLD
        return frame, rect

    def close(self) -> None:
        return None


_PREVIEW_COLORS_BGR: dict[str, tuple[int, int, int]] = {
    "token_link": (21, 204, 250),
    "ability_token": (128, 222, 74),
    "haste": (128, 222, 74),
    "rare_drop": (249, 121, 232),
    "gummy_morph": (249, 121, 232),
    "beesmas_snowflake": (249, 232, 103),
    "blue_boost": (249, 232, 103),
    "pollen_bubble": (250, 165, 96),
    "pop_star_bubble": (250, 165, 96),
    "golden_bubble": (11, 158, 245),
    "precise_target": (133, 113, 251),
    "flame_fuel": (60, 146, 251),
    "tide_wave": (238, 211, 34),
    "triangulate": (208, 243, 167),
    "bloom": (182, 114, 244),
    "hazard": (113, 113, 248),
    "vicious_spike": (113, 113, 248),
}


def encode_preview_data_uri(
    frame: np.ndarray | None,
    detections: Sequence[Any] = (),
    locked_target: Mapping[str, Any] | Any | None = None,
    hud_regions: Mapping[str, Mapping[str, Any]] | None = None,
    max_width: int = 320,
    fps: float | None = None,
) -> str:
    """Encode an annotated compact JPEG snapshot as a base64 data URI (~6-12 KB)."""
    if frame is None or not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] != 3:
        return ""
    h, w = frame.shape[:2]
    if h <= 0 or w <= 0:
        return ""

    target_w = max(80, min(640, int(max_width)))
    if w > target_w:
        scale = float(target_w) / float(w)
        new_h = max(1, int(round(h * scale)))
        canvas = cv2.resize(frame, (target_w, new_h), interpolation=cv2.INTER_AREA)
    else:
        scale = 1.0
        canvas = frame.copy()
    ch, cw = canvas.shape[:2]

    # Optional HUD calibration outlines
    if hud_regions:
        for rname, rcfg in hud_regions.items():
            if not isinstance(rcfg, Mapping) or rname == "active_capture" or not rcfg.get("enabled", True):
                continue
            rx1 = max(0, min(cw - 1, int(round(float(rcfg.get("x", 0.0)) * cw))))
            ry1 = max(0, min(ch - 1, int(round(float(rcfg.get("y", 0.0)) * ch))))
            rx2 = max(rx1 + 1, min(cw, int(round((float(rcfg.get("x", 0.0)) + float(rcfg.get("w", 0.0))) * cw))))
            ry2 = max(ry1 + 1, min(ch, int(round((float(rcfg.get("y", 0.0)) + float(rcfg.get("h", 0.0))) * ch))))
            cv2.rectangle(canvas, (rx1, ry1), (rx2, ry2), (248, 189, 56), 1)

    # Bounding boxes & labels
    for det in detections or ():
        if isinstance(det, Mapping):
            label = str(det.get("label", "obj"))
            conf = float(det.get("confidence", 0.0))
            if "px" in det and "pw" in det:
                x1 = int(round(float(det.get("px", 0)) * scale))
                y1 = int(round(float(det.get("py", 0)) * scale))
                x2 = x1 + max(2, int(round(float(det.get("pw", 0)) * scale)))
                y2 = y1 + max(2, int(round(float(det.get("ph", 0)) * scale)))
            else:
                x1 = int(round(float(det.get("nx", 0.0)) * cw))
                y1 = int(round(float(det.get("ny", 0.0)) * ch))
                x2 = x1 + max(2, int(round(float(det.get("nw", 0.0)) * cw)))
                y2 = y1 + max(2, int(round(float(det.get("nh", 0.0)) * ch)))
        else:
            label = str(getattr(det, "label", "obj"))
            conf = float(getattr(det, "confidence", 0.0))
            x1 = int(round(float(getattr(det, "px", 0)) * scale))
            y1 = int(round(float(getattr(det, "py", 0)) * scale))
            x2 = x1 + max(2, int(round(float(getattr(det, "pw", 0)) * scale)))
            y2 = y1 + max(2, int(round(float(getattr(det, "ph", 0)) * scale)))
        color = _PREVIEW_COLORS_BGR.get(label.lower(), (71, 224, 253))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 1)
        tag = f"{label[:10]} {int(round(conf * 100))}%"
        cv2.putText(
            canvas,
            tag,
            (max(1, x1), max(9, y1 - 2)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.28,
            color,
            1,
            cv2.LINE_AA,
        )

    # AI Target Lock line from center to locked target
    if locked_target is not None:
        lx = ly = None
        if isinstance(locked_target, Mapping):
            if "cx" in locked_target and "cy" in locked_target:
                lcx, lcy = float(locked_target["cx"]), float(locked_target["cy"])
                lx = int(round(lcx * cw)) if lcx <= 1.0 else int(round(lcx * scale))
                ly = int(round(lcy * ch)) if lcy <= 1.0 else int(round(lcy * scale))
            elif "nx" in locked_target:
                lx = int(round((float(locked_target.get("nx", 0.5)) + float(locked_target.get("nw", 0.0)) * 0.5) * cw))
                ly = int(round((float(locked_target.get("ny", 0.5)) + float(locked_target.get("nh", 0.0)) * 0.5) * ch))
        else:
            lx = int(round((float(getattr(locked_target, "px", 0)) + float(getattr(locked_target, "pw", 0)) * 0.5) * scale))
            ly = int(round((float(getattr(locked_target, "py", 0)) + float(getattr(locked_target, "ph", 0)) * 0.5) * scale))
        if lx is not None and ly is not None:
            cv2.line(canvas, (cw // 2, ch // 2), (lx, ly), (11, 158, 245), 2, cv2.LINE_AA)
            cv2.circle(canvas, (lx, ly), 3, (11, 158, 245), -1, cv2.LINE_AA)

    # Live FPS pill in top-right corner when provided
    if fps is not None and math.isfinite(float(fps)) and float(fps) > 0.0:
        fps_label = f"{float(fps):.1f} FPS"
        cv2.rectangle(canvas, (max(0, cw - 68), 3), (cw - 3, 18), (18, 22, 30), -1)
        cv2.putText(
            canvas,
            fps_label,
            (max(2, cw - 64), 14),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.34,
            (71, 224, 253),
            1,
            cv2.LINE_AA,
        )

    ok, buf = cv2.imencode(".jpg", canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 68])
    if not ok:
        return ""
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"

