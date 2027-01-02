"""End-to-end IPC tests between the compiled Go backend and Python vision worker.

Credits: ARX
Verifies /api/status, /api/control, focus-loss auto-pause & input release,
overlay toggle, F3 emergency stop, /api/config persistence, and clean shutdown.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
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


def _wait_until(predicate, timeout: float = 8.0, interval: float = 0.1) -> Any:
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


@pytest.mark.skipif(not GO_BINARY.is_file(), reason="Linux Go binary not built yet")
def test_go_python_ipc_e2e(tmp_path: Path) -> None:
    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    ws_url = f"ws://127.0.0.1:{port}/ws/vision"
    cfg_path = tmp_path / "config.json"

    cfg = {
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
            "target_fps": 20,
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
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    go_proc = subprocess.Popen(
        [
            str(GO_BINARY),
            "--no-browser",
            "--no-spawn-vision",
            "--port",
            str(port),
            "--config",
            str(cfg_path),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    env = os.environ.copy()
    existing_py = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(REPO_ROOT) if not existing_py else f"{REPO_ROOT}{os.pathsep}{existing_py}"
    py_proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "desktop.vision.worker",
            "--ws-url",
            ws_url,
            "--source",
            "synthetic",
            "--config",
            str(cfg_path),
        ],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        # (a) Wait for Go API and Python worker detections
        def _vision_ready():
            status = _http_json("GET", f"{base_url}/api/status")
            if (
                status.get("vision_connected") is True
                and status.get("frame_seq", 0) > 0
                and len(status.get("detections", [])) > 0
            ):
                return status
            return None

        status = _wait_until(_vision_ready, timeout=10.0)
        assert status["credits"] == "ARX"
        assert status["vision_connected"] is True
        assert status["frame_seq"] > 0
        dets = status["detections"]
        assert len(dets) > 0
        for det in dets:
            assert 0.0 <= det["confidence"] <= 1.0
            assert 0.0 <= det["nx"] <= 1.0
            assert 0.0 <= det["ny"] <= 1.0
            assert 0.0 < det["nw"] <= 1.0
            assert 0.0 < det["nh"] <= 1.0

        # (b) Start automation and verify input ticks advance without blocking
        _http_json("POST", f"{base_url}/api/control", {"action": "start"})
        started = _http_json("GET", f"{base_url}/api/status")
        assert started["state"] == "running"
        t0 = int(started["input"]["ticks_total"])
        seq0 = int(started["frame_seq"])

        def _ticks_advanced():
            s = _http_json("GET", f"{base_url}/api/status")
            if int(s["input"]["ticks_total"]) > t0 and int(s["frame_seq"]) > seq0:
                return s
            return None

        _wait_until(_ticks_advanced, timeout=6.0)

        # (c) Toggle overlay on and verify Python worker reports overlay_active == True
        _http_json("POST", f"{base_url}/api/control", {"action": "set_overlay", "overlay_enabled": True})
        _wait_until(
            lambda: _http_json("GET", f"{base_url}/api/status").get("overlay_active") is True,
            timeout=5.0,
        )

        # (d) Simulate focus loss -> auto-pause & release all held inputs
        _http_json("POST", f"{base_url}/api/control", {"action": "simulate_focus", "focused": False})
        paused = _http_json("GET", f"{base_url}/api/status")
        assert paused["state"] == "paused_focus_loss"
        assert paused["input"]["held_keys"] == []
        assert paused["input"]["mouse_down"] is False

        # (e) Restore focus & resume -> back to running
        _http_json("POST", f"{base_url}/api/control", {"action": "simulate_focus", "focused": True})
        _http_json("POST", f"{base_url}/api/control", {"action": "resume"})
        resumed = _http_json("GET", f"{base_url}/api/status")
        assert resumed["state"] == "running"

        # (f) F3 emergency stop -> immediate stop & release
        estop = _http_json("POST", f"{base_url}/api/emergency-stop")
        assert estop["state"] == "emergency_stopped"
        estop_status = _http_json("GET", f"{base_url}/api/status")
        assert estop_status["state"] == "emergency_stopped"
        assert estop_status["emergency_stopped"] is True
        assert estop_status["input"]["held_keys"] == []
        assert estop_status["input"]["mouse_down"] is False

        # (g) Config update persists to temp config.json
        updated_cfg = dict(cfg)
        updated_cfg["vision"] = dict(cfg["vision"], confidence_threshold=0.55)
        cfg_resp = _http_json("POST", f"{base_url}/api/config", updated_cfg)
        assert cfg_resp.get("ok") is True
        persisted = json.loads(cfg_path.read_text(encoding="utf-8"))
        assert persisted["vision"]["confidence_threshold"] == pytest.approx(0.55)

        # (h) Shutdown exits both Go server and Python worker cleanly
        try:
            _http_json("POST", f"{base_url}/api/control", {"action": "shutdown"})
        except (urllib.error.URLError, ConnectionResetError, TimeoutError):
            pass

        go_rc = go_proc.wait(timeout=8.0)
        py_rc = py_proc.wait(timeout=8.0)
        assert go_rc == 0, f"Go exited with {go_rc}, stderr={go_proc.stderr.read() if go_proc.stderr else ''}"
        assert py_rc == 0, f"Python worker exited with {py_rc}, stderr={py_proc.stderr.read() if py_proc.stderr else ''}"
    finally:
        for proc in (py_proc, go_proc):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3.0)
                except subprocess.TimeoutExpired:
                    proc.kill()
