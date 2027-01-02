"""Tests for zero-port anonymous stdin/stdout NDJSON pipe IPC mode.

Credits: ARX
Covers direct worker pipe streaming + control messages + shutdown, stdin EOF
exit (no orphan processes), and Go Supervisor auto-spawning the Python vision
worker over OS pipes without WebSocket sockets.
"""

from __future__ import annotations

import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GO_BINARY = REPO_ROOT / "desktop" / "dist" / "projecthoney-desktop-linux-amd64"


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _http_json(
    method: str,
    url: str,
    body: dict[str, Any] | None = None,
    timeout: float = 3.0,
) -> dict[str, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _wait_until(predicate, timeout: float = 10.0, interval: float = 0.1) -> Any:
    deadline = time.monotonic() + timeout
    last_err: Exception | None = None
    while time.monotonic() < deadline:
        try:
            result = predicate()
            if result:
                return result
        except Exception as exc:
            last_err = exc
        time.sleep(interval)
    if last_err is not None:
        raise AssertionError(f"Condition timed out after {timeout}s (last error: {last_err})")
    raise AssertionError(f"Condition timed out after {timeout}s")


def _sample_config(port: int) -> dict[str, Any]:
    return {
        "app": {
            "name": "Projecthoney Desktop",
            "version": "0.10.0-alpha",
            "credits": "ARX",
            "host": "127.0.0.1",
            "port": port,
            "open_gui_on_start": False,
        },
        "keybinds": {
            "emergency_stop": "F3",
            "toggle_pause": "F1",
            "toggle_overlay": "F2",
            "move_forward": "W",
            "move_left": "A",
            "move_backward": "S",
            "move_right": "D",
            "jump": "Space",
            "interact": "E",
            "camera_left": ",",
            "camera_right": ".",
        },
        "safety": {
            "pause_on_focus_loss": True,
            "auto_resume_on_focus": False,
            "release_inputs_on_pause": True,
            "roblox_window_titles": ["Roblox"],
            "roblox_process_names": ["RobloxPlayerBeta.exe", "Windows10Universal.exe"],
        },
        "vision": {
            "confidence_threshold": 0.40,
            "iou_threshold": 0.45,
            "target_fps": 15,
            "model_path": str(REPO_ROOT / "models" / "yolov8n_bss.onnx"),
            "hybrid_cv_fallback": True,
            "overlay_enabled": False,
            "overlay_opacity": 0.88,
            "capture_source": "synthetic",
        },
        "screen_regions": {
            "active_capture": {"label": "Full Roblox Client Area", "enabled": True, "x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0},
            "field_play_area": {"label": "Field & Token Detection Zone", "enabled": True, "x": 0.06, "y": 0.14, "w": 0.88, "h": 0.74},
            "top_hud_bars": {"label": "Pollen & Health HUD Strip", "enabled": True, "x": 0.20, "y": 0.01, "w": 0.60, "h": 0.09},
            "hotbar_slots": {"label": "Bottom Action Hotbar", "enabled": True, "x": 0.25, "y": 0.89, "w": 0.50, "h": 0.10},
        },
        "automation": {
            "pattern": "e_lol",
            "pattern_width": 5,
            "move_speed": 28.0,
            "mouse_hold_gather": True,
            "seek_detected_tokens": True,
            "target_priority": [
                "token_link",
                "ability_token",
                "rare_drop",
                "beesmas_snowflake",
                "pollen_bubble",
                "hazard",
            ],
        },
    }


class _LineReader:
    """Background stdout reader so pipe tests never block indefinitely."""

    def __init__(self, stream) -> None:
        self._stream = stream
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._thread = threading.Thread(target=self._pump, daemon=True)
        self._thread.start()

    def _pump(self) -> None:
        try:
            for raw in iter(self._stream.readline, b""):
                self._queue.put(raw.decode("utf-8"))
        finally:
            self._queue.put(None)

    def next_json(self, timeout: float = 5.0) -> dict[str, Any]:
        line = self._queue.get(timeout=timeout)
        assert line is not None, "worker stdout closed unexpectedly"
        msg = json.loads(line)
        assert isinstance(msg, dict)
        return msg


def _spawn_worker_pipe(extra_args: list[str]) -> subprocess.Popen[bytes]:
    env = os.environ.copy()
    existing_py = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(REPO_ROOT) if not existing_py else f"{REPO_ROOT}{os.pathsep}{existing_py}"
    return subprocess.Popen(
        [sys.executable, "-m", "desktop.vision.worker", "--pipe", *extra_args],
        cwd=str(REPO_ROOT),
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _write_json_line(proc: subprocess.Popen[bytes], payload: dict[str, Any]) -> None:
    assert proc.stdin is not None
    proc.stdin.write((json.dumps(payload) + "\n").encode("utf-8"))
    proc.stdin.flush()


def _cleanup_proc(proc: subprocess.Popen[Any]) -> None:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3.0)


def test_vision_worker_pipe_streams_and_shutdown(tmp_path: Path) -> None:
    cfg = _sample_config(0)
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    proc = _spawn_worker_pipe(
        ["--source", "synthetic", "--fps", "15", "--no-overlay", "--config", str(cfg_path)]
    )
    try:
        assert proc.stdout is not None
        reader = _LineReader(proc.stdout)

        hello = reader.next_json(timeout=6.0)
        assert hello["type"] == "vision_hello"
        assert hello["credits"] == "ARX"
        assert hello["version"]
        assert hello["backend"]
        assert hello["overlay_supported"] is False

        det_frames = 0
        non_empty_frames = 0
        deadline = time.monotonic() + 6.0
        while time.monotonic() < deadline and non_empty_frames < 2:
            msg = reader.next_json(timeout=3.0)
            assert msg["type"] == "detections"
            det_frames += 1
            objs = msg.get("objects", [])
            if objs:
                non_empty_frames += 1
                for det in objs:
                    assert 0.0 <= det["confidence"] <= 1.0
                    assert 0.0 <= det["nx"] <= 1.0
                    assert 0.0 <= det["ny"] <= 1.0
                    assert 0.0 < det["nw"] <= 1.0
                    assert 0.0 < det["nh"] <= 1.0

        assert det_frames >= 2
        assert non_empty_frames >= 2

        updated_cfg = dict(cfg)
        updated_cfg["vision"] = dict(cfg["vision"], confidence_threshold=0.50)
        _write_json_line(proc, {"type": "config_update", "config": updated_cfg, "state": "running"})
        _write_json_line(proc, {"type": "emergency_stop", "reason": "test"})

        post_msg = reader.next_json(timeout=3.0)
        assert post_msg["type"] == "detections"

        _write_json_line(proc, {"type": "shutdown"})
        rc = proc.wait(timeout=5.0)
        stderr_text = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        assert rc == 0, f"Worker exited with {rc}, stderr={stderr_text}"
    finally:
        _cleanup_proc(proc)


def test_vision_worker_pipe_exits_on_stdin_eof() -> None:
    proc = _spawn_worker_pipe(["--source", "synthetic", "--no-overlay"])
    try:
        assert proc.stdout is not None
        assert proc.stdin is not None
        reader = _LineReader(proc.stdout)

        hello = reader.next_json(timeout=6.0)
        assert hello["type"] == "vision_hello"
        assert hello["credits"] == "ARX"

        proc.stdin.close()
        rc = proc.wait(timeout=5.0)
        stderr_text = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        assert rc == 0, f"Worker exited with {rc} on EOF, stderr={stderr_text}"
    finally:
        _cleanup_proc(proc)


@pytest.mark.skipif(not GO_BINARY.is_file(), reason="Linux Go binary not built yet")
def test_go_supervisor_spawns_vision_pipe_integration(tmp_path: Path) -> None:
    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    cfg = _sample_config(port)
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    go_proc = subprocess.Popen(
        [
            str(GO_BINARY),
            "--no-browser",
            "--headless-server",
            "--port",
            str(port),
            "--config",
            str(cfg_path),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        def _vision_ready():
            status = _http_json("GET", f"{base_url}/api/status")
            if (
                status.get("vision_connected") is True
                and status.get("frame_seq", 0) > 0
                and len(status.get("detections", [])) > 0
            ):
                return status
            return None

        status = _wait_until(_vision_ready, timeout=12.0)
        assert status["credits"] == "ARX"
        assert status["vision_connected"] is True
        assert status["frame_seq"] > 0
        assert len(status["detections"]) > 0

        try:
            _http_json("POST", f"{base_url}/api/control", {"action": "shutdown"})
        except (urllib.error.URLError, ConnectionResetError, TimeoutError):
            pass

        go_rc = go_proc.wait(timeout=8.0)
        go_stderr = go_proc.stderr.read() if go_proc.stderr else ""
        assert go_rc == 0, f"Go exited with {go_rc}, stderr={go_stderr}"
    finally:
        _cleanup_proc(go_proc)
