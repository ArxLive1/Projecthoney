"""Async WebSocket vision worker streaming detections to Projecthoney Desktop Go IPC.

Credits: ARX
Connects to Go's `/ws/vision`, sends `vision_hello`, streams non-blocking
`detections` frames at target_fps, updates the transparent click-through overlay,
and reacts to `config_update`, `state_update`, `emergency_stop`, and `shutdown`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import signal
import sys
import time
from pathlib import Path
from typing import Any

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
    mss_available,
)
from desktop.vision.detector import VisionDetector
from desktop.vision.overlay import TransparentOverlay

DEFAULT_WS_URL = "ws://127.0.0.1:8787/ws/vision"


def _default_config_path() -> Path:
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
    finally:
        overlay.close()

    payload = {
        "app": APP_NAME,
        "version": __version__,
        "credits": __credits__,
        "opencv_version": getattr(cv2, "__version__", "unavailable"),
        "onnxruntime_version": getattr(ort, "__version__", "unavailable") if ort else "unavailable",
        "mss_available": bool(mss_available()),
        "overlay_headless_fallback": bool(headless_fallback),
        "status": "ok",
    }
    print(json.dumps(payload))
    return 0


class VisionWorker:
    """Long-running external capture + detection + overlay WebSocket client."""

    def __init__(
        self,
        *,
        ws_url: str,
        config_path: Path,
        source_override: str | None = None,
        no_overlay: bool = False,
        fps_override: float | None = None,
    ) -> None:
        self.ws_url = ws_url
        self.config_path = config_path
        self.config_dir = config_path.parent
        self.source_override = source_override
        self.no_overlay = bool(no_overlay)
        self.fps_override = fps_override

        self.config: dict[str, Any] = _load_config(config_path)
        self.stop_event = asyncio.Event()
        self.state = "idle"
        self.emergency_stopped = False
        self.seq = 0

        vision_cfg = self._vision_cfg()
        self.target_fps = self._resolve_fps(vision_cfg)
        self.detector = VisionDetector(
            model_path=vision_cfg.get("model_path", "../models/yolov8n_bss.onnx"),
            config_dir=self.config_dir,
            hybrid_cv_fallback=bool(vision_cfg.get("hybrid_cv_fallback", True)),
            confidence_threshold=float(vision_cfg.get("confidence_threshold", 0.40)),
            iou_threshold=float(vision_cfg.get("iou_threshold", 0.45)),
        )
        self.overlay = TransparentOverlay(
            enabled=(False if self.no_overlay else bool(vision_cfg.get("overlay_enabled", False))),
            opacity=float(vision_cfg.get("overlay_opacity", 0.88)),
            force_headless=self.no_overlay,
        )
        self._active_source_name = ""
        self._capture: RobloxWindowCapture | SyntheticRobloxCapture | None = None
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

        if resolved == self._active_source_name and self._capture is not None:
            return

        if self._capture is not None:
            self._capture.close()
        if resolved == "synthetic":
            self._capture = SyntheticRobloxCapture(width=640, height=360)
        else:
            safety = self._safety_cfg()
            self._capture = RobloxWindowCapture(
                window_titles=safety.get("roblox_window_titles"),
                process_names=safety.get("roblox_process_names"),
            )
        self._active_source_name = resolved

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
        if not self.no_overlay:
            if "overlay_opacity" in v:
                self.overlay.set_opacity(float(v["overlay_opacity"]))
            if "overlay_enabled" in v:
                self.overlay.set_enabled(bool(v["overlay_enabled"]))
        self._rebuild_capture(self._desired_source_name())

    def _hello_payload(self) -> dict[str, Any]:
        return {
            "type": "vision_hello",
            "version": __version__,
            "backend": self.detector.backend,
            "onnx_loaded": self.detector.onnx_loaded,
            "loaded_models": list(self.detector.loaded_models),
            "opencv_version": getattr(cv2, "__version__", ""),
            "overlay_supported": not self.no_overlay,
        }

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
            elif mtype == "state_update":
                self.state = str(msg.get("state", self.state))
                self.emergency_stopped = bool(msg.get("emergency_stopped", self.emergency_stopped))
                if self.emergency_stopped or self.state in ("emergency_stopped", "paused_focus_loss"):
                    self.overlay.clear()
            elif mtype == "emergency_stop":
                self.state = "emergency_stopped"
                self.emergency_stopped = True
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
            if frame is not None and rect.found and not rect.is_minimized:
                detections = self.detector.detect(
                    frame,
                    screen_regions=self._screen_regions(),
                )
            else:
                detections = []
            infer_ms = (time.monotonic() - infer_start) * 1000.0

            if self.overlay.enabled and not self.emergency_stopped:
                self.overlay.update(detections, rect)
            elif self.overlay.last_drawn:
                self.overlay.clear()

            now = time.monotonic()
            dt = max(1e-4, now - prev_frame_ts)
            prev_frame_ts = now
            inst_fps = 1.0 / dt
            ema_fps = inst_fps if ema_fps == 0.0 else (ema_fps * 0.8 + inst_fps * 0.2)

            self.seq += 1
            payload = {
                "type": "detections",
                "seq": self.seq,
                "ts_ms": int(time.time() * 1000),
                "fps": round(ema_fps, 2),
                "inference_ms": round(infer_ms, 2),
                "backend": self.detector.backend,
                "overlay_active": bool(self.overlay.enabled),
                "window": rect.to_dict(),
                "objects": [d.to_dict() for d in detections],
            }

            try:
                await asyncio.wait_for(ws.send(json.dumps(payload)), timeout=1.0)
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

    async def run(self) -> int:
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
    args = _parse_args(argv)
    enable_dpi_awareness()
    if args.self_test:
        return _run_self_test()

    cfg_path = Path(args.config).resolve() if args.config else _default_config_path()
    worker = VisionWorker(
        ws_url=args.ws_url,
        config_path=cfg_path,
        source_override=args.source,
        no_overlay=bool(args.no_overlay),
        fps_override=args.fps,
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


if __name__ == "__main__":
    raise SystemExit(main())
