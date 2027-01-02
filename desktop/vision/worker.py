"""Async WebSocket or NDJSON pipe vision worker for Projecthoney Desktop Go IPC.

Credits: ARX
Connects to Go's `/ws/vision` (or uses anonymous stdin/stdout NDJSON `--pipe`
IPC with zero network sockets), sends `vision_hello`, streams non-blocking
`detections` frames at target_fps, updates the transparent click-through overlay,
and reacts to `config_update`, `state_update`, `emergency_stop`, and `shutdown`.
"""

from __future__ import annotations

import argparse
import asyncio
import io
import json
import multiprocessing
import os
import signal
import sys
import threading
import time
from pathlib import Path
from typing import Any

if not getattr(sys, "frozen", False) and __package__ in (None, ""):
    _repo_root = str(Path(__file__).resolve().parent.parent.parent)
    if _repo_root not in sys.path:
        sys.path.insert(0, _repo_root)

import cv2

try:
    import onnxruntime as ort  # type: ignore[import-untyped]
except Exception:  # pragma: no cover
    ort = None  # type: ignore[assignment]

try:
    import websockets
except Exception:  # pragma: no cover
    websockets = None  # type: ignore[assignment]

from desktop.vision import APP_NAME, __credits__, __version__
from desktop.vision.capture import (
    RobloxWindowCapture,
    SyntheticRobloxCapture,
    WindowRect,
    enable_dpi_awareness,
    encode_preview_data_uri,
    mss_available,
)
from desktop.vision.detector import VisionDetector, compute_auto_screen_profile, inspect_onnx_models
from desktop.vision.gameplay import GameplayEngine, build_vision_health
from desktop.vision.overlay import TransparentOverlay, should_display_overlay

DEFAULT_WS_URL = "ws://127.0.0.1:8787/ws/vision"


def _guard_stdio(pipe_mode: bool) -> None:
    """Substitute in-memory sinks when frozen PyInstaller --noconsole leaves streams None."""
    if sys.stderr is None:
        sys.stderr = io.StringIO()
    if not pipe_mode and sys.stdout is None:
        sys.stdout = io.StringIO()


def _open_pipe_session() -> tuple[io.BufferedWriter, Any, int | None, int | None]:
    """Duplicate raw stdout fd for NDJSON IPC and divert stdout to stderr."""
    if sys.stdout is None:
        raise RuntimeError("stdout stream is unavailable for --pipe mode")
    if sys.stdin is None or getattr(sys.stdin, "buffer", None) is None:
        raise RuntimeError("stdin binary buffer is unavailable for --pipe mode")

    orig_stdout = sys.stdout
    try:
        orig_stdout.flush()
    except (OSError, ValueError):
        pass

    raw_out_fd = os.dup(orig_stdout.fileno())
    pipe_writer = os.fdopen(raw_out_fd, "wb", buffering=0)
    sys.stdout = sys.stderr

    # Redirect fd 1 to stderr as well so C/C++ prints from OpenCV/ONNX Runtime
    # cannot corrupt the anonymous NDJSON stdout pipe.
    saved_stdout_fd: int | None = None
    target_stdout_fd: int | None = None
    try:
        target_stdout_fd = orig_stdout.fileno()
        stderr_fd = sys.stderr.fileno()
        if target_stdout_fd != stderr_fd:
            saved_stdout_fd = os.dup(target_stdout_fd)
            os.dup2(stderr_fd, target_stdout_fd)
    except (AttributeError, OSError, ValueError, io.UnsupportedOperation):
        if saved_stdout_fd is not None:
            try:
                os.close(saved_stdout_fd)
            except OSError:
                pass
            saved_stdout_fd = None
            target_stdout_fd = None

    return pipe_writer, orig_stdout, saved_stdout_fd, target_stdout_fd


def _close_pipe_session(
    pipe_writer: io.BufferedWriter | None,
    orig_stdout: Any,
    saved_stdout_fd: int | None,
    target_stdout_fd: int | None,
) -> None:
    """Restore stdout and close the duplicated NDJSON pipe writer cleanly."""
    if saved_stdout_fd is not None and target_stdout_fd is not None:
        try:
            os.dup2(saved_stdout_fd, target_stdout_fd)
        except OSError:
            pass
        try:
            os.close(saved_stdout_fd)
        except OSError:
            pass
    if orig_stdout is not None:
        sys.stdout = orig_stdout
    if pipe_writer is not None and not pipe_writer.closed:
        try:
            pipe_writer.close()
        except OSError:
            pass


class _PipeTransport:
    """Async NDJSON transport over anonymous stdin/stdout pipes."""

    def __init__(
        self,
        stdin_buf: Any,
        pipe_writer: io.BufferedWriter,
        loop: asyncio.AbstractEventLoop,
        stop_event: asyncio.Event,
    ) -> None:
        self._stdin_buf = stdin_buf
        try:
            self._stdin_fd: int | None = stdin_buf.fileno()
        except (AttributeError, OSError, ValueError, io.UnsupportedOperation):
            self._stdin_fd = None
        self._writer = pipe_writer
        self._loop = loop
        self._stop_event = stop_event
        self._queue: asyncio.Queue[str | None] = asyncio.Queue()
        self._write_lock = threading.Lock()
        self._closed = False
        self._eof_sent = False
        self._reader: threading.Thread | None = None

    def start(self) -> None:
        if self._reader is not None:
            return
        self._reader = threading.Thread(
            target=self._reader_loop,
            name="vision-pipe-stdin",
            daemon=True,
        )
        self._reader.start()

    def _signal_stop_threadsafe(self) -> None:
        if self._eof_sent:
            return
        self._eof_sent = True
        try:
            self._loop.call_soon_threadsafe(self._stop_event.set)
        except RuntimeError:
            pass
        try:
            self._loop.call_soon_threadsafe(self._queue.put_nowait, None)
        except RuntimeError:
            pass

    def _enqueue_line(self, raw_line: bytes) -> bool:
        line = raw_line.decode("utf-8", errors="replace").strip()
        if not line:
            return True
        try:
            self._loop.call_soon_threadsafe(self._queue.put_nowait, line)
            return True
        except RuntimeError:
            return False

    def _reader_loop(self) -> None:
        try:
            if self._stdin_fd is not None:
                # Read via raw fd to avoid holding BufferedReader's C lock during
                # interpreter shutdown when a daemon thread waits on stdin.
                pending = b""
                while not self._closed:
                    chunk = os.read(self._stdin_fd, 4096)
                    if not chunk:
                        if pending and not self._enqueue_line(pending):
                            return
                        break
                    pending += chunk
                    while b"\n" in pending:
                        raw_line, pending = pending.split(b"\n", 1)
                        if not self._enqueue_line(raw_line):
                            return
            else:
                while not self._closed:
                    raw = self._stdin_buf.readline()
                    if not raw:
                        break
                    if not self._enqueue_line(raw):
                        return
        except (OSError, ValueError):
            pass
        finally:
            self._signal_stop_threadsafe()

    def _write_line_sync(self, text: str) -> None:
        payload = (text + "\n").encode("utf-8")
        with self._write_lock:
            if self._closed or self._writer.closed:
                raise BrokenPipeError("pipe transport is closed")
            view = memoryview(payload)
            written_total = 0
            while written_total < len(view):
                written = self._writer.write(view[written_total:])
                if not written:
                    raise BrokenPipeError("pipe write returned 0 bytes")
                written_total += written
            try:
                self._writer.flush()
            except (OSError, ValueError):
                pass

    async def send(self, text: str) -> None:
        try:
            self._write_line_sync(text)
        except (BrokenPipeError, OSError, ValueError):
            self.close()
            self._stop_event.set()
            try:
                self._queue.put_nowait(None)
            except Exception:
                pass

    def __aiter__(self) -> _PipeTransport:
        return self

    async def __anext__(self) -> str:
        item = await self._queue.get()
        if item is None:
            raise StopAsyncIteration
        return item

    def close(self) -> None:
        with self._write_lock:
            if self._closed:
                return
            self._closed = True
            if not self._writer.closed:
                try:
                    self._writer.close()
                except OSError:
                    pass


def _default_config_path() -> Path:
    if getattr(sys, "frozen", False):
        exe_candidate = Path(sys.executable).resolve().parent / "config.json"
        if exe_candidate.is_file():
            return exe_candidate
    cwd_candidate = Path("../config.json")
    if cwd_candidate.is_file():
        return cwd_candidate.resolve()
    return (Path(__file__).resolve().parent.parent / "config.json").resolve()


def _load_config(config_path: Path) -> dict[str, Any]:
    if not config_path.is_file():
        return {}
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _run_self_test() -> int:
    overlay = TransparentOverlay(enabled=False, force_headless=False)
    try:
        headless_fallback = overlay.is_headless
        overlay_backend = overlay.backend_name
    finally:
        overlay.close()

    cfg_dir = (
        Path(sys.executable).resolve().parent
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent
    )
    det = VisionDetector(model_path="models/yolov8n_bss.onnx", config_dir=cfg_dir)

    payload = {
        "app": APP_NAME,
        "version": __version__,
        "credits": __credits__,
        "opencv_version": getattr(cv2, "__version__", "unavailable"),
        "onnxruntime_version": getattr(ort, "__version__", "unavailable") if ort else "unavailable",
        "onnx_model_bundled": bool(det.onnx_loaded),
        "loaded_models": list(det.loaded_models),
        "mss_available": bool(mss_available()),
        "overlay_headless_fallback": bool(headless_fallback),
        "overlay_backend": overlay_backend,
        "status": "ok",
    }
    print(json.dumps(payload), flush=True)
    return 0


class VisionWorker:
    """Long-running external capture + detection + overlay IPC worker."""

    def __init__(
        self,
        *,
        ws_url: str,
        config_path: Path,
        source_override: str | None = None,
        no_overlay: bool = False,
        fps_override: float | None = None,
        use_pipe: bool = False,
        pipe_writer: io.BufferedWriter | None = None,
    ) -> None:
        self.ws_url = ws_url
        self.config_path = config_path
        self.config_dir = config_path.parent
        self.source_override = source_override
        self.no_overlay = bool(no_overlay)
        self.fps_override = fps_override
        self.use_pipe = bool(use_pipe)
        self._pipe_writer = pipe_writer

        self.config: dict[str, Any] = _load_config(config_path)
        self.stop_event = asyncio.Event()
        self.state = "idle"
        self.emergency_stopped = False
        self.seq = 0

        vision_cfg = self._vision_cfg()
        self.target_fps = self._resolve_fps(vision_cfg)
        self.detector = VisionDetector(
            model_path=vision_cfg.get("model_path", "models/yolov8n_bss.onnx"),
            config_dir=self.config_dir,
            hybrid_cv_fallback=bool(vision_cfg.get("hybrid_cv_fallback", True)),
            confidence_threshold=float(vision_cfg.get("confidence_threshold", 0.40)),
            iou_threshold=float(vision_cfg.get("iou_threshold", 0.45)),
        )
        self.models: list[dict[str, Any]] = self._inspect_models()
        self.gameplay = GameplayEngine(
            self.config,
            model_inspector=self._inspect_models,
            preview_builder=self._build_preview_snapshot,
            models=self.models,
            cv_interval_sec=0.25,
        )
        self.overlay = TransparentOverlay(
            enabled=(False if self.no_overlay else bool(vision_cfg.get("overlay_enabled", False))),
            opacity=float(vision_cfg.get("overlay_opacity", 0.88)),
            force_headless=self.no_overlay,
        )
        self.overlay.hud_calibration = bool(vision_cfg.get("hud_calibration_overlay", True))
        self.overlay.hive_mode = self.gameplay.ai_gather.hive_color.upper()

        self._active_source_name = ""
        self._active_capture_opts: tuple[str, bool] = ("auto", True)
        self._capture: RobloxWindowCapture | SyntheticRobloxCapture | None = None
        self._send_lock: asyncio.Lock | None = None
        self._last_rect: WindowRect = WindowRect()
        self._last_frame: Any = None
        self._last_detections: list[dict[str, Any]] = []
        self._last_infer_ms: float = 0.0
        self._last_fps: float = 0.0
        self._last_preview_ts: float = 0.0
        self._preview_interval_sec: float = 1.0
        self._last_preview_frame: str = ""
        self._rebuild_capture(self._desired_source_name())

    def _vision_cfg(self) -> dict[str, Any]:
        raw = self.config.get("vision")
        return raw if isinstance(raw, dict) else {}

    def _safety_cfg(self) -> dict[str, Any]:
        raw = self.config.get("safety")
        return raw if isinstance(raw, dict) else {}

    def _screen_regions(self) -> dict[str, Any] | None:
        raw = self.config.get("screen_regions")
        return raw if isinstance(raw, dict) else None

    def _configured_model_path(self) -> str:
        return str(self._vision_cfg().get("model_path", "models/yolov8n_bss.onnx") or "")

    def _inspect_models(self) -> list[dict[str, Any]]:
        models = inspect_onnx_models(self.config_dir, self._configured_model_path())
        self.models = list(models)
        return models

    def _resolve_fps(self, vision_cfg: dict[str, Any]) -> float:
        raw_fps = self.fps_override if self.fps_override is not None else vision_cfg.get("target_fps", 30)
        try:
            fps = float(raw_fps)
        except (TypeError, ValueError):
            fps = 30.0
        return max(1.0, min(60.0, fps))

    def _desired_source_name(self) -> str:
        if self.source_override:
            return self.source_override.lower()
        return str(self._vision_cfg().get("capture_source", "auto")).lower()

    def _build_preview_snapshot(self) -> str:
        frame = self._last_frame
        if frame is None and self._capture is not None:
            captured, rect = self._capture.capture()
            if captured is not None:
                frame = captured
                self._last_frame = captured
                if isinstance(rect, WindowRect):
                    self._last_rect = rect
                dets = self.detector.detect(captured, screen_regions=self._screen_regions())
                self._last_detections = [d.to_dict() for d in dets]
                self.gameplay.process_frame(
                    captured,
                    detections=self._last_detections,
                    state=self.state,
                    force=True,
                )
        if frame is None:
            return ""
        hud_regs = self._screen_regions() if self._vision_cfg().get("hud_calibration_overlay", True) else None
        locked = self.gameplay.last_ai_guidance.get("locked_target")
        uri = encode_preview_data_uri(
            frame,
            self._last_detections,
            locked_target=locked,
            hud_regions=hud_regs,
            max_width=320,
            fps=self._last_fps,
        )
        if uri:
            self._last_preview_frame = uri
            self._last_preview_ts = time.monotonic()
            self.gameplay.set_preview_frame(uri)
        return uri

    def _collect_vision_health(self, det_count: int) -> dict[str, Any]:
        cap = self._capture
        if cap is not None and hasattr(cap, "capture_diagnostics"):
            diag = cap.capture_diagnostics()
        else:
            diag = {
                "frame_brightness": 0.0,
                "is_black_frame": False,
                "resolution_ok": False,
                "resolution_label": "0x0",
                "active_capture_backend": "unavailable",
                "capture_hint": "Capture backend not initialized.",
            }
        pw = int(self._last_rect.client_w)
        ph = int(self._last_rect.client_h)
        if (pw <= 0 or ph <= 0) and self._last_frame is not None and getattr(self._last_frame, "ndim", 0) == 3:
            ph, pw = int(self._last_frame.shape[0]), int(self._last_frame.shape[1])
        screen_prof = compute_auto_screen_profile(pw, ph, self._last_rect.dpi)
        health = build_vision_health(
            onnx_loaded=self.detector.onnx_loaded,
            loaded_models=self.detector.loaded_models,
            capture_backend=diag.get("active_capture_backend", "unavailable"),
            frame_brightness=float(diag.get("frame_brightness", 0.0)),
            is_black_frame=bool(diag.get("is_black_frame", False)),
            resolution_ok=bool(diag.get("resolution_ok", False)),
            resolution_label=str(diag.get("resolution_label", "0x0")),
            overlay_active=bool(self.overlay.enabled),
            overlay_backend=self.overlay.backend_name,
            detections_count=det_count,
            ai_gather_active=(self.gameplay.pattern_name == "ai_gather"),
            active_hive_mode=self.gameplay.ai_gather.hive_color,
            capture_hint=str(diag.get("capture_hint", "")),
            macro_phase=str(self.gameplay.last_ai_guidance.get("macro_phase", "idle")),
            player_zone=str(self.gameplay.last_ai_guidance.get("player_zone", "unknown")),
            sprinkler_detected=bool(self.gameplay.last_ai_guidance.get("sprinkler_detected", False)),
            screen_profile=str(screen_prof["label"]),
        )
        self.gameplay.set_vision_health(health)
        return health

    def _rebuild_capture(self, mode: str) -> None:
        mode = mode.lower()
        if mode == "auto":
            if sys.platform == "win32":
                resolved = "roblox"
            else:
                has_display = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
                resolved = "roblox" if has_display else "synthetic"
        elif mode in ("roblox", "synthetic"):
            resolved = mode
        else:
            resolved = "synthetic"

        vision_cfg = self._vision_cfg()
        safety = self._safety_cfg()
        capture_mode = str(vision_cfg.get("capture_mode", "auto") or "auto").lower()
        current_session_only = bool(safety.get("current_session_only", True))
        desired_opts = (capture_mode, current_session_only)

        if (
            resolved == self._active_source_name
            and desired_opts == self._active_capture_opts
            and self._capture is not None
        ):
            return

        if self._capture is not None:
            self._capture.close()
        if resolved == "synthetic":
            self._capture = SyntheticRobloxCapture(width=640, height=360)
        else:
            self._capture = RobloxWindowCapture(
                window_titles=safety.get("roblox_window_titles"),
                process_names=safety.get("roblox_process_names"),
                current_session_only=current_session_only,
                capture_mode=capture_mode,
            )
        self._active_source_name = resolved
        self._active_capture_opts = desired_opts

    def apply_config_update(self, new_cfg: dict[str, Any]) -> None:
        if not isinstance(new_cfg, dict):
            return
        self.config = new_cfg
        v = self._vision_cfg()
        self.target_fps = self._resolve_fps(v)
        self.detector.update_config(
            confidence_threshold=v.get("confidence_threshold"),
            iou_threshold=v.get("iou_threshold"),
            hybrid_cv_fallback=v.get("hybrid_cv_fallback"),
            model_path=v.get("model_path"),
        )
        self.models = self._inspect_models()
        self.gameplay.models = list(self.models)
        self.gameplay.update_from_config(new_cfg)
        self.overlay.hive_mode = self.gameplay.ai_gather.hive_color.upper()
        if not self.no_overlay:
            if "hud_calibration_overlay" in v:
                self.overlay.hud_calibration = bool(v["hud_calibration_overlay"])
            if "overlay_opacity" in v:
                self.overlay.set_opacity(float(v["overlay_opacity"]))
            if "overlay_enabled" in v:
                self.overlay.set_enabled(bool(v["overlay_enabled"]))
            self.overlay.hide_if_needed(
                self._last_rect,
                state=self.state,
                emergency_stopped=self.emergency_stopped,
                hud_calibration=self.overlay.hud_calibration,
            )
        self._rebuild_capture(self._desired_source_name())

    def _hello_payload(self) -> dict[str, Any]:
        return {
            "type": "vision_hello",
            "version": __version__,
            "credits": __credits__,
            "backend": self.detector.backend,
            "onnx_loaded": self.detector.onnx_loaded,
            "onnx_model_bundled": bool(self.detector.onnx_loaded),
            "loaded_models": list(self.detector.loaded_models),
            "models": list(self.models),
            "opencv_version": getattr(cv2, "__version__", ""),
            "overlay_supported": not self.no_overlay,
            "overlay_backend": self.overlay.backend_name,
        }

    def _build_detections_payload(
        self,
        *,
        rect: WindowRect,
        objects: list[dict[str, Any]],
        fps: float,
        infer_ms: float,
        action_result: dict[str, Any] | None = None,
        preview_frame: str = "",
    ) -> dict[str, Any]:
        self.seq += 1
        health = self._collect_vision_health(len(objects))
        ai_guidance = dict(self.gameplay.last_ai_guidance)
        if ai_guidance.get("click_actions"):
            ai_guidance["click_actions"] = list(ai_guidance["click_actions"])
            self.gameplay.last_ai_guidance["click_actions"] = []
        payload: dict[str, Any] = {
            "type": "detections",
            "seq": self.seq,
            "ts_ms": int(time.time() * 1000),
            "fps": round(fps, 2),
            "inference_ms": round(infer_ms, 2),
            "backend": self.detector.backend,
            "overlay_active": bool(self.overlay.enabled),
            "window": rect.to_dict(),
            "objects": objects,
            "ai_guidance": ai_guidance,
            "vision_health": health,
            "gameplay": self.gameplay.snapshot(),
        }
        # Only attach preview_frame when freshly generated or explicitly requested.
        if preview_frame:
            payload["preview_frame"] = preview_frame
        if action_result is not None:
            payload["action_result"] = action_result
        vision_logs = self.gameplay.pop_pending_logs() if hasattr(self.gameplay, "pop_pending_logs") else []
        if vision_logs:
            payload["vision_logs"] = vision_logs
        return payload

    async def _send_json(self, ws: Any, payload: dict[str, Any]) -> None:
        if self._send_lock is None:
            self._send_lock = asyncio.Lock()
        encoded = json.dumps(payload)
        async with self._send_lock:
            await asyncio.wait_for(ws.send(encoded), timeout=1.0)

    async def _listener_loop(self, ws: Any) -> None:
        async for raw in ws:
            if self.stop_event.is_set():
                return
            try:
                msg = json.loads(raw)
            except Exception:
                continue
            if not isinstance(msg, dict):
                continue

            mtype = str(msg.get("type", "")).lower()
            if mtype == "config_update":
                cfg = msg.get("config")
                if isinstance(cfg, dict):
                    self.apply_config_update(cfg)
                if "state" in msg:
                    self.state = str(msg["state"])
                    self.gameplay.set_state(self.state)
                    if (
                        self.emergency_stopped
                        or str(self.state or "").strip().lower() in ("emergency_stopped", "paused_focus_loss")
                        or not self.overlay.enabled
                        or not self._last_rect.is_focused
                    ):
                        self.overlay.clear()
            elif mtype == "gameplay_action":
                action = str(msg.get("action", "") or "")
                raw_payload = msg.get("payload")
                action_payload = raw_payload if isinstance(raw_payload, dict) else {}
                result = self.gameplay.handle_action(action, action_payload)
                act_l = action.strip().lower()
                if act_l == "inspect_models":
                    self.models = list(self.gameplay.models)
                forced_preview = ""
                if act_l == "capture_preview" and isinstance(result.get("result"), dict):
                    forced_preview = str(result["result"].get("preview_frame", "") or "")
                status_payload = self._build_detections_payload(
                    rect=self._last_rect,
                    objects=list(self._last_detections),
                    fps=self._last_fps,
                    infer_ms=self._last_infer_ms,
                    action_result=result,
                    preview_frame=forced_preview,
                )
                try:
                    await self._send_json(ws, status_payload)
                except (asyncio.TimeoutError, Exception):
                    pass
            elif mtype == "state_update":
                self.state = str(msg.get("state", self.state))
                self.emergency_stopped = bool(msg.get("emergency_stopped", self.emergency_stopped))
                self.gameplay.set_state(self.state)
                if (
                    self.emergency_stopped
                    or str(self.state or "").strip().lower() in ("emergency_stopped", "paused_focus_loss")
                    or not self.overlay.enabled
                    or not self._last_rect.is_focused
                ):
                    self.overlay.clear()
            elif mtype == "emergency_stop":
                self.state = "emergency_stopped"
                self.emergency_stopped = True
                self.gameplay.set_state(self.state)
                self.overlay.clear()
            elif mtype == "shutdown":
                self.stop_event.set()
                return

    async def _sender_loop(self, ws: Any) -> None:
        ema_fps = 0.0
        prev_frame_ts = time.monotonic()

        while not self.stop_event.is_set():
            tick_start = time.monotonic()
            cap = self._capture
            if cap is None:
                await asyncio.sleep(0.1)
                continue

            frame, rect = cap.capture()
            if not isinstance(rect, WindowRect):
                rect = WindowRect()

            infer_start = time.monotonic()
            capture_ok = (
                frame is not None
                and rect.found
                and not rect.is_minimized
                and rect.client_w > 0
                and rect.client_h > 0
            )
            is_black = False
            if capture_ok and self._capture is not None and hasattr(self._capture, "capture_diagnostics"):
                is_black = bool(self._capture.capture_diagnostics().get("is_black_frame", False))
            if capture_ok and not is_black:
                self._last_frame = frame
                detections = self.detector.detect(
                    frame,
                    screen_regions=self._screen_regions(),
                    dpi=rect.dpi,
                )
                det_dicts = [d.to_dict() for d in detections]
                self.gameplay.process_frame(
                    frame,
                    detections=det_dicts,
                    state=self.state,
                )
            else:
                detections = []
                det_dicts = []
                reason = "capture_black_frame" if is_black else (
                    "window_minimized" if rect.is_minimized else (
                        "window_not_found" if not rect.found else "capture_0x0"
                    )
                )
                if hasattr(self.gameplay, "handle_vision_lost"):
                    self.gameplay.handle_vision_lost(reason, state=self.state)
            infer_ms = (time.monotonic() - infer_start) * 1000.0

            now = time.monotonic()
            dt = max(1e-4, now - prev_frame_ts)
            prev_frame_ts = now
            inst_fps = 1.0 / dt
            ema_fps = inst_fps if ema_fps == 0.0 else (ema_fps * 0.8 + inst_fps * 0.2)

            locked_target = self.gameplay.last_ai_guidance.get("locked_target")
            hud_cal = bool(self._vision_cfg().get("hud_calibration_overlay", True))
            if should_display_overlay(
                enabled=self.overlay.enabled,
                emergency_stopped=self.emergency_stopped,
                rect=rect,
                state=self.state,
                hud_calibration=hud_cal,
            ):
                self.overlay.update(
                    detections,
                    rect,
                    locked_target=locked_target,
                    hud_regions=self._screen_regions(),
                    hud_calibration=hud_cal,
                    hive_mode=self.gameplay.ai_gather.hive_color,
                    macro_phase=str(self.gameplay.last_ai_guidance.get("macro_phase", "")),
                    fps=ema_fps,
                    state=self.state,
                    emergency_stopped=self.emergency_stopped,
                )
            else:
                self.overlay.clear()

            # Throttled (~1 Hz) annotated JPEG preview when enabled or explicitly requested
            preview_uri = ""
            live_preview_on = bool(self._vision_cfg().get("live_preview_enabled", False))
            want_preview = self.gameplay.consume_preview_request() or (
                live_preview_on and (now - self._last_preview_ts) >= self._preview_interval_sec
            )
            if want_preview and frame is not None and rect.found and not rect.is_minimized:
                preview_uri = encode_preview_data_uri(
                    frame,
                    det_dicts,
                    locked_target=locked_target,
                    hud_regions=(self._screen_regions() if hud_cal else None),
                    max_width=320,
                    fps=ema_fps,
                )
                if preview_uri:
                    self._last_preview_frame = preview_uri
                    self._last_preview_ts = now
                    self.gameplay.set_preview_frame(preview_uri)

            self._last_rect = rect
            self._last_detections = det_dicts
            self._last_fps = ema_fps
            self._last_infer_ms = infer_ms

            payload = self._build_detections_payload(
                rect=rect,
                objects=det_dicts,
                fps=ema_fps,
                infer_ms=infer_ms,
                preview_frame=preview_uri,
            )

            try:
                await self._send_json(ws, payload)
            except asyncio.TimeoutError:
                # Drop stale frame rather than stalling the worker
                pass

            interval = 1.0 / max(1.0, self.target_fps)
            elapsed = time.monotonic() - tick_start
            sleep_for = interval - elapsed
            if sleep_for > 0.0:
                try:
                    await asyncio.wait_for(self.stop_event.wait(), timeout=sleep_for)
                except asyncio.TimeoutError:
                    pass

    async def _run_pipe(self) -> int:
        owns_session = False
        pipe_writer = self._pipe_writer
        orig_stdout: Any = None
        saved_stdout_fd: int | None = None
        target_stdout_fd: int | None = None
        transport: _PipeTransport | None = None

        try:
            if sys.stdin is None or getattr(sys.stdin, "buffer", None) is None:
                print("stdin binary buffer is required for --pipe mode", file=sys.stderr)
                return 1
            if pipe_writer is None:
                try:
                    pipe_writer, orig_stdout, saved_stdout_fd, target_stdout_fd = _open_pipe_session()
                    owns_session = True
                except (AttributeError, OSError, RuntimeError, ValueError, io.UnsupportedOperation) as exc:
                    print(f"failed to initialize --pipe stdio: {exc}", file=sys.stderr)
                    return 1

            loop = asyncio.get_running_loop()
            transport = _PipeTransport(sys.stdin.buffer, pipe_writer, loop, self.stop_event)
            transport.start()

            if self.stop_event.is_set():
                return 0

            await asyncio.wait_for(
                transport.send(json.dumps(self._hello_payload())),
                timeout=2.0,
            )
            if self.stop_event.is_set():
                return 0

            listener = asyncio.create_task(self._listener_loop(transport))
            sender = asyncio.create_task(self._sender_loop(transport))
            done, pending = await asyncio.wait(
                {listener, sender},
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            for task in done:
                exc = task.exception()
                if exc is not None and not self.stop_event.is_set():
                    raise exc
            return 0
        except asyncio.CancelledError:
            return 0
        finally:
            if transport is not None:
                transport.close()
            if owns_session:
                _close_pipe_session(pipe_writer, orig_stdout, saved_stdout_fd, target_stdout_fd)
            self.close()

    async def _run_ws(self) -> int:
        if websockets is None:
            print("websockets package is required for vision worker", file=sys.stderr)
            return 1

        backoff = 0.25
        try:
            while not self.stop_event.is_set():
                try:
                    async with websockets.connect(
                        self.ws_url,
                        proxy=None,
                        compression=None,
                        open_timeout=5.0,
                        ping_interval=15.0,
                        ping_timeout=15.0,
                        close_timeout=2.0,
                    ) as ws:
                        backoff = 0.25
                        await asyncio.wait_for(
                            ws.send(json.dumps(self._hello_payload())),
                            timeout=2.0,
                        )
                        listener = asyncio.create_task(self._listener_loop(ws))
                        sender = asyncio.create_task(self._sender_loop(ws))
                        done, pending = await asyncio.wait(
                            {listener, sender},
                            return_when=asyncio.FIRST_COMPLETED,
                        )
                        for task in pending:
                            task.cancel()
                        await asyncio.gather(*pending, return_exceptions=True)
                        for task in done:
                            exc = task.exception()
                            if exc is not None and not self.stop_event.is_set():
                                raise exc
                except asyncio.CancelledError:
                    break
                except Exception:
                    if self.stop_event.is_set():
                        break
                    try:
                        await asyncio.wait_for(self.stop_event.wait(), timeout=backoff)
                    except asyncio.TimeoutError:
                        pass
                    backoff = min(2.0, backoff * 2.0)
        finally:
            self.close()
        return 0

    async def run(self) -> int:
        if self.use_pipe:
            return await self._run_pipe()
        return await self._run_ws()

    def close(self) -> None:
        if self._capture is not None:
            self._capture.close()
            self._capture = None
        self.overlay.close()


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=f"{APP_NAME} v{__version__} (Credits: {__credits__})",
    )
    parser.add_argument("--ws-url", default=DEFAULT_WS_URL, help="Go IPC /ws/vision URL")
    parser.add_argument(
        "--pipe",
        action="store_true",
        help="Use anonymous stdin/stdout NDJSON pipe IPC instead of WebSocket",
    )
    parser.add_argument("--config", default=None, help="Path to external desktop/config.json")
    parser.add_argument(
        "--source",
        choices=("roblox", "synthetic", "auto"),
        default=None,
        help="Override capture source mode",
    )
    parser.add_argument("--no-overlay", action="store_true", help="Disable overlay window")
    parser.add_argument("--fps", type=float, default=None, help="Override target capture FPS")
    parser.add_argument("--self-test", action="store_true", help="Print runtime health JSON and exit")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    _guard_stdio("--pipe" in raw_argv)
    args = _parse_args(raw_argv)
    enable_dpi_awareness()
    if args.self_test:
        return _run_self_test()

    pipe_writer: io.BufferedWriter | None = None
    orig_stdout: Any = None
    saved_stdout_fd: int | None = None
    target_stdout_fd: int | None = None

    if args.pipe:
        try:
            pipe_writer, orig_stdout, saved_stdout_fd, target_stdout_fd = _open_pipe_session()
        except (AttributeError, OSError, RuntimeError, ValueError, io.UnsupportedOperation) as exc:
            print(f"failed to initialize --pipe stdio: {exc}", file=sys.stderr)
            return 1

    try:
        cfg_path = Path(args.config).resolve() if args.config else _default_config_path()
        worker = VisionWorker(
            ws_url=args.ws_url,
            config_path=cfg_path,
            source_override=args.source,
            no_overlay=bool(args.no_overlay),
            fps_override=args.fps,
            use_pipe=bool(args.pipe),
            pipe_writer=pipe_writer,
        )

        async def _entry() -> int:
            loop = asyncio.get_running_loop()
            for sig_name in ("SIGINT", "SIGTERM"):
                sig = getattr(signal, sig_name, None)
                if sig is not None:
                    try:
                        loop.add_signal_handler(sig, worker.stop_event.set)
                    except (NotImplementedError, RuntimeError):
                        pass
            return await worker.run()

        try:
            return asyncio.run(_entry())
        except KeyboardInterrupt:
            worker.close()
            return 0
    finally:
        if args.pipe:
            _close_pipe_session(pipe_writer, orig_stdout, saved_stdout_fd, target_stdout_fd)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
