"""Full multi-process E2E smoke test for Projecthoney Desktop (v0.7.0 baseline, running v0.8.2-alpha).

Credits: ARX
Launches the compiled Go desktop binary (`projecthoney-desktop-linux-amd64`) in
headless IPC mode and lets its real supervisor spawn `projecthoney-vision` over
private stdin/stdout `--pipe --source synthetic`, then verifies all 5 core
user journeys over live HTTP APIs.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GO_BINARY = REPO_ROOT / "desktop" / "dist" / "projecthoney-desktop-linux-amd64"
VISION_BINARY = REPO_ROOT / "desktop" / "dist" / "projecthoney-vision"


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _http_request(
    method: str,
    url: str,
    body: dict[str, Any] | None = None,
    timeout: float = 5.0,
) -> tuple[int, dict[str, Any]]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"raw": raw}
        return int(err.code), payload


def _http_json(
    method: str,
    url: str,
    body: dict[str, Any] | None = None,
    timeout: float = 5.0,
) -> dict[str, Any]:
    code, payload = _http_request(method, url, body=body, timeout=timeout)
    if code >= 400:
        raise AssertionError(f"{method} {url} returned HTTP {code}: {payload}")
    return payload


def _wait_until(predicate, timeout: float = 20.0, interval: float = 0.15) -> Any:
    deadline = time.monotonic() + timeout
    last_err: Exception | None = None
    last_val: Any = None
    while time.monotonic() < deadline:
        try:
            res = predicate()
            last_val = res
            if res:
                return res
        except Exception as exc:
            last_err = exc
        time.sleep(interval)
    if last_err is not None:
        raise AssertionError(
            f"Condition timed out after {timeout}s (last error: {last_err}, last value: {last_val})"
        )
    raise AssertionError(f"Condition timed out after {timeout}s (last value: {last_val})")


def _build_temp_config(port: int) -> dict[str, Any]:
    base_cfg = json.loads((REPO_ROOT / "desktop" / "config.json").read_text(encoding="utf-8"))
    base_cfg["app"]["port"] = port
    base_cfg["app"]["host"] = "127.0.0.1"
    base_cfg["app"]["open_gui_on_start"] = False
    base_cfg["vision"]["capture_source"] = "synthetic"
    base_cfg["vision"]["overlay_enabled"] = True
    base_cfg["vision"]["live_preview_enabled"] = True
    base_cfg["vision"]["target_fps"] = 20
    base_cfg["vision"]["model_path"] = "models/yolov8n_bss.onnx"
    base_cfg["vision"]["hybrid_cv_fallback"] = True
    base_cfg["automation"]["pattern"] = "ai_gather"
    base_cfg["automation"]["hive_color"] = "blue"
    base_cfg["automation"]["auto_sprinkler"] = True
    base_cfg["automation"]["sprinkler_slot"] = 1
    base_cfg["automation"]["seek_detected_tokens"] = True
    base_cfg["automation"]["move_speed"] = 28.0
    base_cfg["automation"]["haste_compensation"] = True
    return base_cfg


def _child_pids(parent_pid: int) -> list[int]:
    children: list[int] = []
    proc_dir = Path("/proc")
    if not proc_dir.is_dir():
        return children
    for entry in proc_dir.iterdir():
        if not entry.name.isdigit():
            continue
        stat_path = entry / "stat"
        try:
            text = stat_path.read_text(encoding="utf-8", errors="ignore")
            rparen = text.rfind(")")
            if rparen == -1:
                continue
            fields = text[rparen + 2 :].split()
            if len(fields) >= 2 and int(fields[1]) == parent_pid:
                children.append(int(entry.name))
        except (OSError, ValueError):
            continue
    return children


@pytest.mark.skipif(not GO_BINARY.is_file(), reason="Linux Go binary not built yet")
def test_e2e_full_v07_multiprocess(tmp_path: Path) -> None:
    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(_build_temp_config(port), indent=2), encoding="utf-8")

    # Note: Supervisor finds desktop/dist/projecthoney-vision when present and spawns
    # it automatically with --pipe --config <cfg_path> --source synthetic.
    go_proc = subprocess.Popen(
        [
            str(GO_BINARY),
            "--headless-server",
            "--port",
            str(port),
            "--config",
            str(cfg_path),
        ],
        cwd=str(tmp_path),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    observed_children: set[int] = set()

    try:
        # (a) Vision & Bundled ONNX + Live Preview
        def _vision_and_preview_ready():
            observed_children.update(_child_pids(go_proc.pid))
            st = _http_json("GET", f"{base_url}/api/status")
            preview = st.get("preview_frame", "")
            if (
                st.get("vision_connected") is True
                and st.get("onnx_loaded") is True
                and "yolov8n_bss.onnx" in (st.get("loaded_models") or [])
                and len(st.get("detections") or []) > 0
                and isinstance(preview, str)
                and preview.startswith("data:image/jpeg;base64,")
            ):
                return st
            return None

        # PyInstaller one-file extraction can take a few seconds on first spawn.
        status_a = _wait_until(_vision_and_preview_ready, timeout=30.0)
        assert status_a["version"] == "0.10.0-alpha"
        assert status_a["credits"] == "ARX"
        assert status_a["vision_connected"] is True
        assert status_a["onnx_loaded"] is True
        assert "yolov8n_bss.onnx" in status_a["loaded_models"]
        assert len(status_a["detections"]) > 0
        assert status_a["preview_frame"].startswith("data:image/jpeg;base64,")
        assert status_a["overlay_active"] is True

        if VISION_BINARY.is_file():
            assert observed_children, "Expected Go supervisor to spawn projecthoney-vision child process"

        # (b) Revolution-Style AI Gathering & Hive Modes
        _http_json("POST", f"{base_url}/api/control", {"action": "start"})

        saw_ai_step = False
        saw_sprinkler_or_tap = False

        def _ai_gather_active():
            nonlocal saw_ai_step, saw_sprinkler_or_tap
            st = _http_json("GET", f"{base_url}/api/status")
            inp = st.get("input") or {}
            step = str(inp.get("active_step") or "")
            if step.startswith("ai_"):
                saw_ai_step = True
            if inp.get("sprinkler_placed") is True or bool(inp.get("last_action_tap")):
                saw_sprinkler_or_tap = True
            if st.get("state") == "running" and saw_ai_step and saw_sprinkler_or_tap:
                return st
            return None

        status_b = _wait_until(_ai_gather_active, timeout=12.0)
        assert status_b["state"] == "running"
        assert saw_ai_step is True
        assert saw_sprinkler_or_tap is True

        preset_resp = _http_json(
            "POST",
            f"{base_url}/api/presets",
            {"op": "activate", "id": "red_scorch_precise"},
        )
        assert preset_resp["ok"] is True
        assert preset_resp["active"] == "red_scorch_precise"
        assert preset_resp["config"]["automation"]["hive_color"] == "red"

        _wait_until(
            lambda: (_http_json("GET", f"{base_url}/api/status").get("input") or {}).get("active_hive_mode") == "red",
            timeout=6.0,
        )

        # (c) Dynamic Overlay Toggle (proves --no-overlay supervisor bug is dead)
        def _overlay_equals(expected: bool, min_frame_seq: int = -1):
            st = _http_json("GET", f"{base_url}/api/status")
            if st.get("overlay_active") is expected and int(st.get("frame_seq", 0)) > min_frame_seq:
                return st
            return None

        _http_json(
            "POST",
            f"{base_url}/api/control",
            {"action": "set_overlay", "overlay_enabled": False},
        )
        off_status = _wait_until(lambda: _overlay_equals(False), timeout=8.0)
        seq_off = int(off_status["frame_seq"])
        _wait_until(lambda: _overlay_equals(False, seq_off), timeout=8.0)

        _http_json(
            "POST",
            f"{base_url}/api/control",
            {"action": "set_overlay", "overlay_enabled": True},
        )
        on_status = _wait_until(lambda: _overlay_equals(True), timeout=8.0)
        seq_on = int(on_status["frame_seq"])
        _wait_until(lambda: _overlay_equals(True, seq_on), timeout=8.0)

        # (d) Self-Integrated 12-Check Auto-Doctor + 1-Click Auto-Fix
        diag_initial = _http_json("GET", f"{base_url}/api/diagnostics/run")
        assert diag_initial["total_checks"] == 12
        assert len(diag_initial["checks"]) == 12

        broken_cfg = _http_json("GET", f"{base_url}/api/config")
        broken_cfg["automation"]["pattern"] = "e_lol"
        broken_cfg["vision"]["overlay_enabled"] = False
        broken_cfg["automation"]["move_speed"] = 99
        broken_cfg["automation"]["haste_compensation"] = False
        _http_json("POST", f"{base_url}/api/config", broken_cfg)

        diag_broken = _http_json("GET", f"{base_url}/api/diagnostics/run")
        assert diag_broken["total_checks"] == 12
        assert diag_broken["fixable_count"] >= 2
        broken_score = int(diag_broken["score_passed"])

        fix_resp = _http_json("POST", f"{base_url}/api/diagnostics/autofix", {"fix_id": "fix_all"})
        assert fix_resp["ok"] is True
        repaired_cfg = fix_resp["config"]
        assert repaired_cfg["automation"]["pattern"] == "ai_gather"
        assert repaired_cfg["vision"]["overlay_enabled"] is True
        assert repaired_cfg["automation"]["haste_compensation"] is True
        assert repaired_cfg["automation"]["move_speed"] == pytest.approx(28.0)
        assert int(fix_resp["diagnostics"]["score_passed"]) > broken_score

        # (e) On-Device Local Account Lock & F3 Safety Bypass
        setup_resp = _http_json(
            "POST",
            f"{base_url}/api/auth/setup",
            {
                "username": "arx_tester",
                "password": "arx-e2e-lock-value-1",
                "lock_on_startup": True,
            },
        )
        assert setup_resp["ok"] is True
        assert setup_resp["auth_status"]["configured"] is True
        assert setup_resp["auth_status"]["username"] == "arx_tester"
        assert setup_resp["auth_status"]["lock_on_startup"] is True

        lock_resp = _http_json("POST", f"{base_url}/api/auth/lock")
        assert lock_resp["ok"] is True
        assert lock_resp["auth_status"]["unlocked"] is False

        locked_code, locked_body = _http_request(
            "POST", f"{base_url}/api/control", {"action": "start"}
        )
        assert locked_code == 423, f"Expected 423 Locked, got {locked_code}: {locked_body}"

        estop_code, estop_body = _http_request("POST", f"{base_url}/api/emergency-stop")
        assert estop_code == 200, f"Safety E-stop must bypass lock, got {estop_code}: {estop_body}"
        assert estop_body["state"] == "emergency_stopped"

        bad_login_code, _ = _http_request(
            "POST",
            f"{base_url}/api/auth/login",
            {"username": "arx_tester", "password": "wrong-password-123"},
        )
        assert bad_login_code in (401, 403), f"Expected 401/403 on wrong password, got {bad_login_code}"

        good_login_code, good_login_body = _http_request(
            "POST",
            f"{base_url}/api/auth/login",
            {"username": "arx_tester", "password": "arx-e2e-lock-value-1"},
        )
        assert good_login_code == 200
        assert good_login_body["auth_status"]["unlocked"] is True

        reset_resp = _http_json(
            "POST", f"{base_url}/api/auth/reset-local", {"confirm": "RESET"}
        )
        assert reset_resp["ok"] is True
        assert reset_resp["auth_status"]["configured"] is False
        assert reset_resp["auth_status"]["unlocked"] is True

        # Clean shutdown
        try:
            _http_json("POST", f"{base_url}/api/control", {"action": "shutdown"})
        except (urllib.error.URLError, ConnectionResetError, TimeoutError):
            pass

        go_rc = go_proc.wait(timeout=10.0)
        stderr_out = go_proc.stderr.read() if go_proc.stderr else ""
        assert go_rc == 0, f"Go exited with {go_rc}, stderr={stderr_out}"

        # Confirm zero lingering spawned vision child processes.
        def _children_exited() -> bool:
            alive = []
            for pid in observed_children:
                try:
                    os.kill(pid, 0)
                    alive.append(pid)
                except ProcessLookupError:
                    continue
                except PermissionError:
                    continue
            return len(alive) == 0

        _wait_until(_children_exited, timeout=5.0)
    finally:
        if go_proc.poll() is None:
            go_proc.terminate()
            try:
                go_proc.wait(timeout=4.0)
            except subprocess.TimeoutExpired:
                go_proc.kill()
                go_proc.wait(timeout=2.0)
        for pid in observed_children:
            try:
                os.kill(pid, 0)
                os.kill(pid, 15)
            except OSError:
                pass
