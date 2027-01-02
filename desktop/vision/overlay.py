"""Toggleable topmost click-through overlay using pure Win32 ctypes (user32 + gdi32).

Credits: ARX
Applies WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW |
WS_EX_NOACTIVATE with color-key transparency (0x00010101) and non-blocking
PeekMessageW pumping on a dedicated daemon Win32 GUI thread — zero Tcl/Tk
required. Gracefully degrades to headless state tracking on Linux/CI or when
force_headless=True.
"""

from __future__ import annotations

import ctypes
import sys
import threading
from typing import Any, Mapping, Sequence

from desktop.vision.capture import WindowRect
from desktop.vision.detector import Detection

__credits__ = "ARX"

TRANSPARENT_KEY = "#010101"
_WIN32_COLORKEY_REF = 0x00010101  # RGB(1, 1, 1)
_DESKTOP_WINDOW_TITLE_PREFIX = "Projecthoney Desktop"

# Win32 window styles, messages & flags
_GWL_EXSTYLE = -20
_WS_POPUP = 0x80000000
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
_LWA_COLORKEY = 0x00000001
_LWA_ALPHA = 0x00000002
_HWND_TOPMOST = ctypes.c_void_p(-1)
_SWP_NOACTIVATE = 0x0010
_SWP_FRAMECHANGED = 0x0020
_SW_HIDE = 0
_SW_SHOWNA = 8
_PM_REMOVE = 0x0001
_SRCCOPY = 0x00CC0020
_TRANSPARENT_BK = 1
_PS_SOLID = 0
_PS_DASH = 1
_RGN_DIFF = 4
_WM_DESTROY = 0x0002
_WM_MOUSEACTIVATE = 0x0021
_MA_NOACTIVATE = 3
_WM_NCHITTEST = 0x0084
_HTTRANSPARENT = -1
_CLEARTYPE_QUALITY = 5

_LABEL_COLORS: dict[str, str] = {
    "token_link": "#FACC15",
    "ability_token": "#4ADE80",
    "haste": "#4ADE80",
    "focus": "#4ADE80",
    "melody": "#F472B6",
    "baby_love": "#F472B6",
    "bloom": "#F472B6",
    "rare_drop": "#E879F9",
    "gummy_morph": "#E879F9",
    "beesmas_snowflake": "#67E8F9",
    "blue_boost": "#67E8F9",
    "tide_wave": "#22D3EE",
    "pollen_bubble": "#60A5FA",
    "pop_star_bubble": "#60A5FA",
    "golden_bubble": "#F59E0B",
    "flame_fuel": "#FB923C",
    "precise_target": "#FB7185",
    "target_practice": "#FB7185",
    "triangulate": "#A7F3D0",
    "hazard": "#F87171",
    "vicious_spike": "#F87171",
}


def should_display_overlay(
    *,
    enabled: bool,
    emergency_stopped: bool,
    rect: WindowRect,
    state: str = "idle",
    hud_calibration: bool = False,
) -> bool:
    """Return True only when it is click-safe and intended to display the overlay."""
    del hud_calibration
    if not enabled or emergency_stopped:
        return False
    if str(state or "").strip().lower() == "emergency_stopped":
        return False
    if not rect.found or rect.is_minimized:
        return False
    if rect.client_w <= 0 or rect.client_h <= 0:
        return False
    if not rect.is_focused:
        return False
    return True


def compute_cutout_rects(
    overlay_rect: WindowRect | tuple[int, int, int, int],
    windows: Sequence[tuple[str, tuple[int, int, int, int]]],
    *,
    title_prefix: str = _DESKTOP_WINDOW_TITLE_PREFIX,
) -> list[tuple[int, int, int, int]]:
    """Compute overlay-local (left, top, right, bottom) cutout rects for matching windows.

    ``overlay_rect`` is a ``WindowRect`` or ``(x, y, w, h)`` screen rect, while each
    entry in ``windows`` is ``(title, (left, top, right, bottom))`` in screen coords.
    Returned rects are intersected with the overlay bounds and shifted into overlay
    client-local coordinates for ``CreateRectRgn`` + ``CombineRgn(..., RGN_DIFF)``.
    """
    if isinstance(overlay_rect, WindowRect):
        ox1 = int(overlay_rect.client_x)
        oy1 = int(overlay_rect.client_y)
        ox2 = ox1 + int(overlay_rect.client_w)
        oy2 = oy1 + int(overlay_rect.client_h)
    else:
        ox1 = int(overlay_rect[0])
        oy1 = int(overlay_rect[1])
        ox2 = ox1 + int(overlay_rect[2])
        oy2 = oy1 + int(overlay_rect[3])

    if ox2 <= ox1 or oy2 <= oy1:
        return []

    cutouts: list[tuple[int, int, int, int]] = []
    for title, win_rect in windows:
        if not str(title or "").startswith(title_prefix):
            continue
        wl, wt, wr, wb = (
            int(win_rect[0]),
            int(win_rect[1]),
            int(win_rect[2]),
            int(win_rect[3]),
        )
        if wr <= wl or wb <= wt:
            continue
        ix1 = max(ox1, wl)
        iy1 = max(oy1, wt)
        ix2 = min(ox2, wr)
        iy2 = min(oy2, wb)
        if ix2 > ix1 and iy2 > iy1:
            cutouts.append((ix1 - ox1, iy1 - oy1, ix2 - ox1, iy2 - oy1))
    return cutouts


def _color_for_label(label: str) -> str:
    return _LABEL_COLORS.get(str(label).strip().lower(), "#FDE047")


def _hex_to_colorref(hex_color: str) -> int:
    """Convert '#RRGGBB' to Win32 COLORREF (0x00BBGGRR)."""
    h = str(hex_color or "#FDE047").lstrip("#")
    if len(h) != 6:
        return 0x0047E0FD
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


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


def _resolve_target_center(
    target: Detection | Mapping[str, Any] | None,
    cw: int,
    ch: int,
) -> tuple[int, int, str, float] | None:
    if target is None:
        return None
    if isinstance(target, Detection):
        tx = int(round(target.px + target.pw * 0.5))
        ty = int(round(target.py + target.ph * 0.5))
        return tx, ty, target.label, float(target.confidence)
    if not isinstance(target, Mapping):
        return None
    label = str(target.get("label", "") or "")
    if not label:
        return None
    conf = float(target.get("confidence", 0.0) or 0.0)
    if "px" in target and "pw" in target:
        tx = int(round(float(target.get("px", 0)) + float(target.get("pw", 0)) * 0.5))
        ty = int(round(float(target.get("py", 0)) + float(target.get("ph", 0)) * 0.5))
        return tx, ty, label, conf
    if "cx" in target and "cy" in target:
        cx_val = float(target["cx"])
        cy_val = float(target["cy"])
        if 0.0 <= cx_val <= 1.0 and 0.0 <= cy_val <= 1.0 and cw > 0 and ch > 0:
            return int(round(cx_val * cw)), int(round(cy_val * ch)), label, conf
        return int(round(cx_val)), int(round(cy_val)), label, conf
    if cw > 0 and ch > 0:
        nx = float(target.get("nx", 0.5))
        ny = float(target.get("ny", 0.5))
        nw = float(target.get("nw", 0.0))
        nh = float(target.get("nh", 0.0))
        return int(round((nx + nw * 0.5) * cw)), int(round((ny + nh * 0.5) * ch)), label, conf
    return None


class _Win32GDIOverlay:  # pragma: no cover - Windows-only runtime backend
    """Dedicated-thread pure ctypes user32 + gdi32 layered topmost click-through overlay."""

    _CLASS_NAME = "ProjecthoneyAIOverlayClass"
    _PUMP_INTERVAL_SEC = 0.016

    def __init__(self, opacity: float = 0.88) -> None:
        self._user32: Any = None
        self._gdi32: Any = None
        self._kernel32: Any = None
        self._wndenumproc_type: Any = None
        self._hwnd: int = 0
        self._opacity: float = max(0.10, min(1.0, float(opacity)))
        self._visible: bool = False
        self._last_cutout_key: tuple[int, int, tuple[tuple[int, int, int, int], ...]] | None = None
        self._wndproc_ref: Any = None
        self._font_label: int = 0
        self._font_badge: int = 0
        self._key_brush: int = 0

        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._ready = threading.Event()
        self._stop_event = threading.Event()
        self._init_error: Exception | None = None
        self._closing: bool = False
        self._pending_opacity: float | None = None
        self._pending_show: bool | None = None
        self._pending_clear: bool = False
        self._pending_render: dict[str, Any] | None = None

        self._thread: threading.Thread | None = threading.Thread(
            target=self._gui_thread_main,
            name="win32-overlay-gui",
            daemon=True,
        )
        self._thread.start()
        if not self._ready.wait(timeout=5.0):
            with self._lock:
                self._closing = True
            self._stop_event.set()
            self._wake.set()
            raise RuntimeError("Timed out initializing Win32 overlay GUI thread")
        if self._init_error is not None:
            raise self._init_error

    def _gui_thread_main(self) -> None:
        try:
            self._user32 = ctypes.windll.user32
            self._gdi32 = ctypes.windll.gdi32
            self._kernel32 = ctypes.windll.kernel32
            self._wndenumproc_type = ctypes.WINFUNCTYPE(
                ctypes.c_int,
                ctypes.c_void_p,
                ctypes.c_ssize_t,
            )
            self._configure_signatures()
            self._create_window()
        except Exception as exc:
            self._init_error = exc
            self._ready.set()
            self._destroy_window()
            return

        self._ready.set()
        try:
            while not self._stop_event.is_set():
                with self._lock:
                    closing = self._closing
                    op = self._pending_opacity
                    self._pending_opacity = None
                    do_clear = self._pending_clear
                    self._pending_clear = False
                    show_req = self._pending_show
                    self._pending_show = None
                    render_req = self._pending_render
                    self._pending_render = None
                    self._wake.clear()

                if closing:
                    break
                if op is not None:
                    self._apply_opacity(op)
                if do_clear:
                    self._clear_impl()
                if render_req is not None:
                    self._render_impl(**render_req)
                elif show_req is not None:
                    self._show_impl(show_req)

                self._pump_messages()
                self._wake.wait(timeout=self._PUMP_INTERVAL_SEC)
        finally:
            self._destroy_window()

    def _configure_signatures(self) -> None:
        u = self._user32
        g = self._gdi32
        k = self._kernel32
        VP = ctypes.c_void_p
        CI = ctypes.c_int
        CU = ctypes.c_uint

        k.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
        k.GetModuleHandleW.restype = VP

        u.DefWindowProcW.argtypes = [VP, CU, ctypes.c_size_t, ctypes.c_ssize_t]
        u.DefWindowProcW.restype = ctypes.c_ssize_t
        u.RegisterClassW.argtypes = [VP]
        u.RegisterClassW.restype = ctypes.c_ushort
        u.CreateWindowExW.argtypes = [
            CU, ctypes.c_wchar_p, ctypes.c_wchar_p, CU,
            CI, CI, CI, CI,
            VP, VP, VP, VP,
        ]
        u.CreateWindowExW.restype = VP
        u.SetLayeredWindowAttributes.argtypes = [VP, CU, ctypes.c_ubyte, CU]
        u.SetLayeredWindowAttributes.restype = CI
        u.SetWindowPos.argtypes = [VP, VP, CI, CI, CI, CI, CU]
        u.SetWindowPos.restype = CI
        u.ShowWindow.argtypes = [VP, CI]
        u.ShowWindow.restype = CI
        u.DestroyWindow.argtypes = [VP]
        u.DestroyWindow.restype = CI
        u.PeekMessageW.argtypes = [VP, VP, CU, CU, CU]
        u.PeekMessageW.restype = CI
        u.TranslateMessage.argtypes = [VP]
        u.TranslateMessage.restype = CI
        u.DispatchMessageW.argtypes = [VP]
        u.DispatchMessageW.restype = ctypes.c_ssize_t
        u.GetDC.argtypes = [VP]
        u.GetDC.restype = VP
        u.ReleaseDC.argtypes = [VP, VP]
        u.ReleaseDC.restype = CI
        u.FillRect.argtypes = [VP, VP, VP]
        u.FillRect.restype = CI
        u.DrawTextW.argtypes = [VP, ctypes.c_wchar_p, CI, VP, CU]
        u.DrawTextW.restype = CI
        u.EnumWindows.argtypes = [self._wndenumproc_type, ctypes.c_ssize_t]
        u.EnumWindows.restype = CI
        u.IsWindowVisible.argtypes = [VP]
        u.IsWindowVisible.restype = CI
        u.GetWindowTextLengthW.argtypes = [VP]
        u.GetWindowTextLengthW.restype = CI
        u.GetWindowTextW.argtypes = [VP, ctypes.c_wchar_p, CI]
        u.GetWindowTextW.restype = CI
        u.GetWindowRect.argtypes = [VP, VP]
        u.GetWindowRect.restype = CI
        u.SetWindowRgn.argtypes = [VP, VP, CI]
        u.SetWindowRgn.restype = CI

        g.CreateCompatibleDC.argtypes = [VP]
        g.CreateCompatibleDC.restype = VP
        g.CreateCompatibleBitmap.argtypes = [VP, CI, CI]
        g.CreateCompatibleBitmap.restype = VP
        g.SelectObject.argtypes = [VP, VP]
        g.SelectObject.restype = VP
        g.DeleteObject.argtypes = [VP]
        g.DeleteObject.restype = CI
        g.DeleteDC.argtypes = [VP]
        g.DeleteDC.restype = CI
        g.CreateSolidBrush.argtypes = [CU]
        g.CreateSolidBrush.restype = VP
        g.CreatePen.argtypes = [CI, CI, CU]
        g.CreatePen.restype = VP
        g.GetStockObject.argtypes = [CI]
        g.GetStockObject.restype = VP
        g.Rectangle.argtypes = [VP, CI, CI, CI, CI]
        g.Rectangle.restype = CI
        g.MoveToEx.argtypes = [VP, CI, CI, VP]
        g.MoveToEx.restype = CI
        g.LineTo.argtypes = [VP, CI, CI]
        g.LineTo.restype = CI
        g.BitBlt.argtypes = [VP, CI, CI, CI, CI, VP, CI, CI, CU]
        g.BitBlt.restype = CI
        g.SetBkMode.argtypes = [VP, CI]
        g.SetBkMode.restype = CI
        g.SetTextColor.argtypes = [VP, CU]
        g.SetTextColor.restype = CU
        g.CreateFontW.argtypes = [
            CI, CI, CI, CI, CI, CU, CU, CU, CU, CU, CU, CU, CU, ctypes.c_wchar_p,
        ]
        g.CreateFontW.restype = VP
        g.CreateRectRgn.argtypes = [CI, CI, CI, CI]
        g.CreateRectRgn.restype = VP
        g.CombineRgn.argtypes = [VP, VP, VP, CI]
        g.CombineRgn.restype = CI

    def _create_window(self) -> None:
        WNDPROC = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t,
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_size_t,
            ctypes.c_ssize_t,
        )

        class _WNDCLASSW(ctypes.Structure):
            _fields_ = [
                ("style", ctypes.c_uint),
                ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int),
                ("hInstance", ctypes.c_void_p),
                ("hIcon", ctypes.c_void_p),
                ("hCursor", ctypes.c_void_p),
                ("hbrBackground", ctypes.c_void_p),
                ("lpszMenuName", ctypes.c_wchar_p),
                ("lpszClassName", ctypes.c_wchar_p),
            ]

        def _wnd_proc(hwnd: int, msg: int, wparam: int, lparam: int) -> int:
            if msg == _WM_NCHITTEST:
                return _HTTRANSPARENT
            if msg == _WM_MOUSEACTIVATE:
                return _MA_NOACTIVATE
            if msg == _WM_DESTROY:
                return 0
            return int(self._user32.DefWindowProcW(ctypes.c_void_p(hwnd), msg, wparam, lparam))

        self._key_brush = int(self._gdi32.CreateSolidBrush(_WIN32_COLORKEY_REF) or 0)
        self._wndproc_ref = WNDPROC(_wnd_proc)
        hinstance = self._kernel32.GetModuleHandleW(None)
        wc = _WNDCLASSW()
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = hinstance
        wc.hbrBackground = ctypes.c_void_p(self._key_brush) if self._key_brush else None
        wc.lpszClassName = self._CLASS_NAME
        # Ignore ERROR_CLASS_ALREADY_EXISTS (0 return when already registered in process)
        self._user32.RegisterClassW(ctypes.byref(wc))

        hwnd_ptr = self._user32.CreateWindowExW(
            _OVERLAY_EX_STYLE,
            self._CLASS_NAME,
            "Projecthoney AI Overlay",
            _WS_POPUP,
            0,
            0,
            640,
            360,
            None,
            None,
            hinstance,
            None,
        )
        if not hwnd_ptr:
            raise RuntimeError("CreateWindowExW returned NULL for Win32 overlay")
        self._hwnd = int(hwnd_ptr)
        _apply_win32_clickthrough(self._hwnd)
        self._apply_opacity(self._opacity)
        # Overlay MUST start hidden until a click-safe render arrives.
        self._user32.ShowWindow(ctypes.c_void_p(self._hwnd), _SW_HIDE)
        self._visible = False

        # Reusable GDI fonts (cleaned up in _destroy_window())
        self._font_label = int(
            self._gdi32.CreateFontW(
                -12, 0, 0, 0, 700, 0, 0, 0, 1, 0, 0, _CLEARTYPE_QUALITY, 0, "Segoe UI"
            )
            or 0
        )
        self._font_badge = int(
            self._gdi32.CreateFontW(
                -13, 0, 0, 0, 700, 0, 0, 0, 1, 0, 0, _CLEARTYPE_QUALITY, 0, "Segoe UI"
            )
            or 0
        )

    def _pump_messages(self) -> None:
        if not self._hwnd:
            return

        class _MSG(ctypes.Structure):
            _fields_ = [
                ("hwnd", ctypes.c_void_p),
                ("message", ctypes.c_uint),
                ("wParam", ctypes.c_size_t),
                ("lParam", ctypes.c_ssize_t),
                ("time", ctypes.c_uint),
                ("pt_x", ctypes.c_long),
                ("pt_y", ctypes.c_long),
            ]

        msg = _MSG()
        for _ in range(64):
            if not self._user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, _PM_REMOVE):
                break
            self._user32.TranslateMessage(ctypes.byref(msg))
            self._user32.DispatchMessageW(ctypes.byref(msg))

    def pump_messages(self) -> None:
        # Pumping runs continuously on the dedicated Win32 GUI thread.
        self._wake.set()

    def _apply_opacity(self, opacity: float) -> None:
        self._opacity = max(0.10, min(1.0, float(opacity)))
        if not self._hwnd:
            return
        alpha = max(25, min(255, int(round(self._opacity * 255.0))))
        self._user32.SetLayeredWindowAttributes(
            ctypes.c_void_p(self._hwnd),
            _WIN32_COLORKEY_REF,
            alpha,
            _LWA_COLORKEY | _LWA_ALPHA,
        )

    def set_opacity(self, opacity: float) -> None:
        clamped = max(0.10, min(1.0, float(opacity)))
        with self._lock:
            self._opacity = clamped
            self._pending_opacity = clamped
        self._wake.set()

    def _fill_colorkey(self, hdc: Any, cw: int, ch: int) -> None:
        class _RECT(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long),
                ("top", ctypes.c_long),
                ("right", ctypes.c_long),
                ("bottom", ctypes.c_long),
            ]

        brush = ctypes.c_void_p(self._key_brush) if self._key_brush else self._gdi32.CreateSolidBrush(_WIN32_COLORKEY_REF)
        owns_brush = not bool(self._key_brush)
        if not brush:
            return
        try:
            full_rc = _RECT(0, 0, cw, ch)
            self._user32.FillRect(hdc, ctypes.byref(full_rc), brush)
        finally:
            if owns_brush:
                self._gdi32.DeleteObject(brush)

    def _show_impl(self, visible: bool) -> None:
        if not self._hwnd:
            return
        hwnd_vp = ctypes.c_void_p(self._hwnd)
        if visible:
            _apply_win32_clickthrough(self._hwnd)
            self._apply_opacity(self._opacity)
            self._user32.ShowWindow(hwnd_vp, _SW_SHOWNA)
            self._visible = True
        else:
            self._user32.SetWindowRgn(hwnd_vp, None, False)
            self._last_cutout_key = None
            self._user32.ShowWindow(hwnd_vp, _SW_HIDE)
            self._visible = False
        self._pump_messages()

    def show(self, visible: bool) -> None:
        with self._lock:
            self._pending_show = bool(visible)
            if not visible:
                self._pending_render = None
                self._pending_clear = True
        self._wake.set()

    def _enumerate_cutout_rects(self, rect: WindowRect) -> list[tuple[int, int, int, int]]:
        class _RECT(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long),
                ("top", ctypes.c_long),
                ("right", ctypes.c_long),
                ("bottom", ctypes.c_long),
            ]

        matches: list[tuple[str, tuple[int, int, int, int]]] = []

        def _enum_cb(hwnd: int, _lparam: int) -> int:
            if not hwnd or int(hwnd) == self._hwnd:
                return 1
            hwnd_vp = ctypes.c_void_p(hwnd)
            if not self._user32.IsWindowVisible(hwnd_vp):
                return 1
            length = int(self._user32.GetWindowTextLengthW(hwnd_vp))
            if length <= 0:
                return 1
            buf = ctypes.create_unicode_buffer(length + 1)
            copied = int(self._user32.GetWindowTextW(hwnd_vp, buf, length + 1))
            if copied <= 0:
                return 1
            title = buf.value
            if not title.startswith(_DESKTOP_WINDOW_TITLE_PREFIX):
                return 1
            rc = _RECT()
            if self._user32.GetWindowRect(hwnd_vp, ctypes.byref(rc)):
                matches.append((title, (int(rc.left), int(rc.top), int(rc.right), int(rc.bottom))))
            return 1

        cb = self._wndenumproc_type(_enum_cb)
        self._user32.EnumWindows(cb, 0)
        return compute_cutout_rects(rect, matches)

    def _apply_cutout_region(self, cw: int, ch: int, cutouts: list[tuple[int, int, int, int]]) -> None:
        if not self._hwnd:
            return
        key = (cw, ch, tuple(cutouts))
        if key == self._last_cutout_key:
            return
        hwnd_vp = ctypes.c_void_p(self._hwnd)
        if not cutouts:
            self._user32.SetWindowRgn(hwnd_vp, None, True)
            self._last_cutout_key = key
            return

        base_rgn = self._gdi32.CreateRectRgn(0, 0, cw, ch)
        if not base_rgn:
            return
        applied = False
        try:
            for cl, ct, cr, cb in cutouts:
                cut_rgn = self._gdi32.CreateRectRgn(cl, ct, cr, cb)
                if cut_rgn:
                    self._gdi32.CombineRgn(base_rgn, base_rgn, cut_rgn, _RGN_DIFF)
                    self._gdi32.DeleteObject(cut_rgn)
            if self._user32.SetWindowRgn(hwnd_vp, base_rgn, True):
                # On success, Windows owns base_rgn; do not DeleteObject it.
                applied = True
                self._last_cutout_key = key
        finally:
            if not applied:
                self._gdi32.DeleteObject(base_rgn)

    def render(
        self,
        *,
        rect: WindowRect,
        boxes: Sequence[dict[str, Any]],
        target_vector: dict[str, Any] | None,
        hud_regions: Mapping[str, Mapping[str, Any]] | None,
        hud_calibration: bool,
        hive_mode: str,
        macro_phase: str = "",
        fps: float = 0.0,
    ) -> None:
        req = {
            "rect": WindowRect(
                found=rect.found,
                hwnd=rect.hwnd,
                title=rect.title,
                class_name=rect.class_name,
                process_name=rect.process_name,
                client_x=rect.client_x,
                client_y=rect.client_y,
                client_w=rect.client_w,
                client_h=rect.client_h,
                dpi=rect.dpi,
                scale_factor=rect.scale_factor,
                is_focused=rect.is_focused,
                is_minimized=rect.is_minimized,
                session_id=rect.session_id,
            ),
            "boxes": [dict(b) for b in boxes],
            "target_vector": (dict(target_vector) if target_vector is not None else None),
            "hud_regions": (
                {k: dict(v) for k, v in hud_regions.items() if isinstance(v, Mapping)}
                if hud_regions
                else None
            ),
            "hud_calibration": bool(hud_calibration),
            "hive_mode": str(hive_mode or "BLUE"),
            "macro_phase": str(macro_phase or ""),
            "fps": float(fps or 0.0),
        }
        with self._lock:
            if self._closing:
                return
            self._pending_clear = False
            self._pending_show = None
            self._pending_render = req
        self._wake.set()

    def _render_impl(
        self,
        *,
        rect: WindowRect,
        boxes: Sequence[dict[str, Any]],
        target_vector: dict[str, Any] | None,
        hud_regions: Mapping[str, Mapping[str, Any]] | None,
        hud_calibration: bool,
        hive_mode: str,
        macro_phase: str = "",
        fps: float = 0.0,
    ) -> None:
        if not self._hwnd:
            return
        if not rect.found or rect.is_minimized or not rect.is_focused or rect.client_w <= 0 or rect.client_h <= 0:
            self._clear_impl()
            return

        cw = int(rect.client_w)
        ch = int(rect.client_h)
        gx = int(rect.client_x)
        gy = int(rect.client_y)
        hwnd_vp = ctypes.c_void_p(self._hwnd)

        # Re-assert click-through extended style and geometry before showing.
        _apply_win32_clickthrough(self._hwnd)
        self._apply_opacity(self._opacity)
        self._user32.SetWindowPos(
            hwnd_vp,
            _HWND_TOPMOST,
            gx,
            gy,
            cw,
            ch,
            _SWP_NOACTIVATE | _SWP_FRAMECHANGED,
        )

        # Subtract pinned Always-on-Top Projecthoney Desktop windows before showing.
        cutouts = self._enumerate_cutout_rects(rect)
        self._apply_cutout_region(cw, ch, cutouts)

        class _RECT(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long),
                ("top", ctypes.c_long),
                ("right", ctypes.c_long),
                ("bottom", ctypes.c_long),
            ]

        hdc_win = self._user32.GetDC(hwnd_vp)
        if not hdc_win:
            return
        mem_dc = None
        bmp = None
        old_bmp = None
        local_key_brush = None
        pill_brush = None
        try:
            # Fill the window surface with the transparent color key prior to showing.
            if not self._visible:
                self._fill_colorkey(hdc_win, cw, ch)
                self._user32.ShowWindow(hwnd_vp, _SW_SHOWNA)
                self._visible = True

            mem_dc = self._gdi32.CreateCompatibleDC(hdc_win)
            bmp = self._gdi32.CreateCompatibleBitmap(hdc_win, cw, ch)
            old_bmp = self._gdi32.SelectObject(mem_dc, bmp)

            if self._key_brush:
                key_brush = ctypes.c_void_p(self._key_brush)
            else:
                local_key_brush = self._gdi32.CreateSolidBrush(_WIN32_COLORKEY_REF)
                key_brush = local_key_brush
            full_rc = _RECT(0, 0, cw, ch)
            self._user32.FillRect(mem_dc, ctypes.byref(full_rc), key_brush)

            self._gdi32.SetBkMode(mem_dc, _TRANSPARENT_BK)
            pill_brush = self._gdi32.CreateSolidBrush(_hex_to_colorref("#111827"))
            null_brush = self._gdi32.GetStockObject(5)  # HOLLOW_BRUSH

            # Optional HUD calibration region outlines
            if hud_calibration and hud_regions:
                cal_pen = self._gdi32.CreatePen(_PS_DASH, 1, _hex_to_colorref("#38BDF8"))
                old_pen = self._gdi32.SelectObject(mem_dc, cal_pen)
                old_br = self._gdi32.SelectObject(mem_dc, null_brush)
                old_font = (
                    self._gdi32.SelectObject(mem_dc, ctypes.c_void_p(self._font_label))
                    if self._font_label
                    else None
                )
                self._gdi32.SetTextColor(mem_dc, _hex_to_colorref("#38BDF8"))
                for rname, rcfg in hud_regions.items():
                    if not isinstance(rcfg, Mapping) or rname == "active_capture":
                        continue
                    if not rcfg.get("enabled", True):
                        continue
                    rx1 = int(round(float(rcfg.get("x", 0.0)) * cw))
                    ry1 = int(round(float(rcfg.get("y", 0.0)) * ch))
                    rx2 = int(round((float(rcfg.get("x", 0.0)) + float(rcfg.get("w", 0.0))) * cw))
                    ry2 = int(round((float(rcfg.get("y", 0.0)) + float(rcfg.get("h", 0.0))) * ch))
                    self._gdi32.Rectangle(mem_dc, rx1, ry1, rx2, ry2)
                    trc = _RECT(rx1 + 4, ry1 + 2, max(rx1 + 140, rx2), ry1 + 18)
                    self._user32.DrawTextW(mem_dc, str(rname), -1, ctypes.byref(trc), 0)
                if old_font is not None:
                    self._gdi32.SelectObject(mem_dc, old_font)
                self._gdi32.SelectObject(mem_dc, old_br)
                self._gdi32.SelectObject(mem_dc, old_pen)
                self._gdi32.DeleteObject(cal_pen)

            # AI Target Lock vector line from client center to locked target
            if target_vector is not None:
                vec_pen = self._gdi32.CreatePen(_PS_SOLID, 2, _hex_to_colorref("#F59E0B"))
                old_pen = self._gdi32.SelectObject(mem_dc, vec_pen)
                self._gdi32.MoveToEx(mem_dc, int(target_vector["x1"]), int(target_vector["y1"]), None)
                self._gdi32.LineTo(mem_dc, int(target_vector["x2"]), int(target_vector["y2"]))
                self._gdi32.SelectObject(mem_dc, old_pen)
                self._gdi32.DeleteObject(vec_pen)

            # Detection bounding boxes + label/confidence pills
            old_font = (
                self._gdi32.SelectObject(mem_dc, ctypes.c_void_p(self._font_label))
                if self._font_label
                else None
            )
            for box in boxes:
                cref = _hex_to_colorref(box["color"])
                pen = self._gdi32.CreatePen(_PS_SOLID, 2, cref)
                old_pen = self._gdi32.SelectObject(mem_dc, pen)
                old_br = self._gdi32.SelectObject(mem_dc, null_brush)
                x1, y1, x2, y2 = int(box["x1"]), int(box["y1"]), int(box["x2"]), int(box["y2"])
                self._gdi32.Rectangle(mem_dc, x1, y1, x2, y2)

                caption = f"{box['label']} {int(round(box['confidence'] * 100))}%"
                pill_w = max(56, len(caption) * 7 + 10)
                ty = max(2, y1 - 18)
                prc = _RECT(x1, ty, x1 + pill_w, ty + 16)
                self._user32.FillRect(mem_dc, ctypes.byref(prc), pill_brush)
                self._gdi32.SetTextColor(mem_dc, cref)
                trc = _RECT(x1 + 4, ty + 1, x1 + pill_w, ty + 16)
                self._user32.DrawTextW(mem_dc, caption, -1, ctypes.byref(trc), 0)

                self._gdi32.SelectObject(mem_dc, old_br)
                self._gdi32.SelectObject(mem_dc, old_pen)
                self._gdi32.DeleteObject(pen)
            if old_font is not None:
                self._gdi32.SelectObject(mem_dc, old_font)

            # Corner status badge
            hive_tag = str(hive_mode or "BLUE").upper()
            phase_tag = str(macro_phase or "").strip().replace("_", " ").upper()
            fps_suffix = f" · {float(fps):.1f} FPS" if float(fps or 0.0) > 0.0 else ""
            if phase_tag:
                badge_text = f"PROJECTHONEY · {hive_tag} · {phase_tag}{fps_suffix}"
            else:
                badge_text = f"PROJECTHONEY AI GATHER · {hive_tag}{fps_suffix}"
            badge_w = max(240, len(badge_text) * 8 + 24)
            brc = _RECT(10, 10, 10 + badge_w, 32)
            badge_pen = self._gdi32.CreatePen(_PS_SOLID, 1, _hex_to_colorref("#F59E0B"))
            old_pen = self._gdi32.SelectObject(mem_dc, badge_pen)
            old_br = self._gdi32.SelectObject(mem_dc, pill_brush)
            self._gdi32.Rectangle(mem_dc, brc.left, brc.top, brc.right, brc.bottom)
            old_bf = (
                self._gdi32.SelectObject(mem_dc, ctypes.c_void_p(self._font_badge))
                if self._font_badge
                else None
            )
            self._gdi32.SetTextColor(mem_dc, _hex_to_colorref("#FDE047"))
            btrc = _RECT(18, 13, 10 + badge_w, 32)
            self._user32.DrawTextW(mem_dc, badge_text, -1, ctypes.byref(btrc), 0)
            if old_bf is not None:
                self._gdi32.SelectObject(mem_dc, old_bf)
            self._gdi32.SelectObject(mem_dc, old_br)
            self._gdi32.SelectObject(mem_dc, old_pen)
            self._gdi32.DeleteObject(badge_pen)

            self._gdi32.BitBlt(hdc_win, 0, 0, cw, ch, mem_dc, 0, 0, _SRCCOPY)
            self._pump_messages()
        finally:
            if pill_brush:
                self._gdi32.DeleteObject(pill_brush)
            if local_key_brush:
                self._gdi32.DeleteObject(local_key_brush)
            if old_bmp and mem_dc:
                self._gdi32.SelectObject(mem_dc, old_bmp)
            if bmp:
                self._gdi32.DeleteObject(bmp)
            if mem_dc:
                self._gdi32.DeleteDC(mem_dc)
            self._user32.ReleaseDC(hwnd_vp, hdc_win)

    def _clear_impl(self) -> None:
        if not self._hwnd:
            return
        if self._visible or self._last_cutout_key is not None:
            self._show_impl(False)

    def clear(self) -> None:
        with self._lock:
            self._pending_render = None
            self._pending_show = False
            self._pending_clear = True
        self._wake.set()

    def _destroy_window(self) -> None:
        if self._hwnd and self._user32 is not None:
            self._user32.DestroyWindow(ctypes.c_void_p(self._hwnd))
            self._hwnd = 0
        self._visible = False
        self._last_cutout_key = None
        if self._font_label and self._gdi32 is not None:
            self._gdi32.DeleteObject(ctypes.c_void_p(self._font_label))
            self._font_label = 0
        if self._font_badge and self._gdi32 is not None:
            self._gdi32.DeleteObject(ctypes.c_void_p(self._font_badge))
            self._font_badge = 0
        if self._key_brush and self._gdi32 is not None:
            self._gdi32.DeleteObject(ctypes.c_void_p(self._key_brush))
            self._key_brush = 0

    def close(self) -> None:
        with self._lock:
            self._closing = True
            self._pending_render = None
            self._pending_show = False
            self._pending_clear = True
        self._stop_event.set()
        self._wake.set()
        thread = self._thread
        if thread is not None and thread.is_alive() and threading.current_thread() is not thread:
            thread.join(timeout=2.0)
        self._thread = None


class TransparentOverlay:
    """Click-through topmost detection bounding-box overlay with Win32 GDI + headless fallback."""

    def __init__(
        self,
        *,
        enabled: bool = False,
        opacity: float = 0.88,
        hud_calibration: bool = True,
        force_headless: bool = False,
    ) -> None:
        self.enabled: bool = bool(enabled)
        self.opacity: float = max(0.10, min(1.0, float(opacity)))
        self.window_rect: WindowRect = WindowRect()
        self.last_drawn: list[dict[str, Any]] = []
        self.target_vector: dict[str, Any] | None = None
        self.hud_calibration: bool = bool(hud_calibration)
        self.hive_mode: str = "BLUE"
        self.macro_phase: str = ""
        self.last_fps: float = 0.0
        self.last_error: str = ""
        self.is_headless: bool = True
        self._win32: _Win32GDIOverlay | None = None
        self._force_headless = bool(force_headless)

        if not self._force_headless and sys.platform == "win32":
            self._init_win32()

    @property
    def backend_name(self) -> str:
        return "win32_gdi" if self._win32 is not None else "headless"

    @property
    def overlay_backend(self) -> str:
        return self.backend_name

    def _init_win32(self) -> None:  # pragma: no cover - Windows-only path
        try:
            # Never call show(True) on init; overlay always starts hidden (_SW_HIDE).
            self._win32 = _Win32GDIOverlay(opacity=self.opacity)
            self.is_headless = False
            self.last_error = ""
        except Exception as exc:
            self._win32 = None
            self.is_headless = True
            self.last_error = str(exc)

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = bool(enabled)
        if not self.enabled:
            self.clear()

    def set_opacity(self, opacity: float) -> None:
        self.opacity = max(0.10, min(1.0, float(opacity)))
        if self._win32 is not None:  # pragma: no cover - Windows-only
            try:
                self._win32.set_opacity(self.opacity)
            except Exception as exc:
                self.last_error = str(exc)

    def clear(self) -> None:
        self.last_drawn = []
        self.target_vector = None
        if self._win32 is not None:  # pragma: no cover - Windows-only
            try:
                self._win32.clear()
            except Exception as exc:
                self.last_error = str(exc)

    def hide_if_needed(
        self,
        rect: WindowRect | None = None,
        *,
        state: str = "idle",
        emergency_stopped: bool = False,
        hud_calibration: bool | None = None,
    ) -> bool:
        """Clear and hide overlay immediately if click-safety preconditions fail."""
        if rect is not None:
            self.window_rect = rect
        if hud_calibration is not None:
            self.hud_calibration = bool(hud_calibration)
        if should_display_overlay(
            enabled=self.enabled,
            emergency_stopped=emergency_stopped,
            rect=self.window_rect,
            state=state,
            hud_calibration=self.hud_calibration,
        ):
            return False
        if self.last_drawn or self.target_vector is not None or self._win32 is not None:
            self.clear()
        return True

    def update(
        self,
        detections: Sequence[Detection | Mapping[str, Any]],
        window_rect: WindowRect | None = None,
        *,
        locked_target: Detection | Mapping[str, Any] | None = None,
        hud_regions: Mapping[str, Mapping[str, Any]] | None = None,
        hud_calibration: bool | None = None,
        draw_field_hud: bool | None = None,
        hive_mode: str | None = None,
        macro_phase: str | None = None,
        fps: float | None = None,
        state: str = "idle",
        emergency_stopped: bool = False,
    ) -> list[dict[str, Any]]:
        """Render bounding boxes, target lock line, badge (with FPS), and optional HUD calibration."""
        if window_rect is not None:
            self.window_rect = window_rect
        if hud_calibration is not None:
            self.hud_calibration = bool(hud_calibration)
        elif draw_field_hud is not None:
            self.hud_calibration = bool(draw_field_hud)
        if hive_mode is not None:
            self.hive_mode = str(hive_mode).strip().upper() or "BLUE"
        if macro_phase is not None:
            self.macro_phase = str(macro_phase).strip().lower()
        if fps is not None:
            try:
                self.last_fps = max(0.0, float(fps))
            except (TypeError, ValueError):
                self.last_fps = 0.0

        if self.hide_if_needed(
            self.window_rect,
            state=state,
            emergency_stopped=emergency_stopped,
            hud_calibration=self.hud_calibration,
        ):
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

        resolved_target = _resolve_target_center(locked_target, cw, ch)
        if resolved_target is not None:
            tx, ty, tlabel, tconf = resolved_target
            self.target_vector = {
                "x1": cw // 2,
                "y1": ch // 2,
                "x2": tx,
                "y2": ty,
                "label": tlabel,
                "confidence": round(tconf, 4),
            }
        else:
            self.target_vector = None

        if self._win32 is not None:  # pragma: no cover - Windows-only
            try:
                self._win32.render(
                    rect=self.window_rect,
                    boxes=drawn,
                    target_vector=self.target_vector,
                    hud_regions=hud_regions,
                    hud_calibration=self.hud_calibration,
                    hive_mode=self.hive_mode,
                    macro_phase=self.macro_phase,
                    fps=self.last_fps,
                )
            except Exception as exc:
                self.last_error = str(exc)

        return drawn

    def close(self) -> None:
        self.last_drawn = []
        self.target_vector = None
        if self._win32 is not None:  # pragma: no cover - Windows-only
            try:
                self._win32.close()
            except Exception as exc:
                self.last_error = str(exc)
        self._win32 = None
        self.is_headless = True
