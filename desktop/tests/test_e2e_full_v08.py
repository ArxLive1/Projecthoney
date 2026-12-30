"""Full multi-process E2E smoke test for Projecthoney Desktop v0.8.0-alpha.

Credits: ARX
Launches the compiled Go desktop binary (`projecthoney-desktop-linux-amd64`) in
headless IPC mode and lets its real supervisor spawn `projecthoney-vision` over
private stdin/stdout `--pipe --source synthetic`, then verifies v0.8.0-alpha
journeys: version/preview dedup, live `set_always_on_top`, updater local
stage/rollback routes & lock guards, Bee Swarm Wiki & cross-macro sync,
UI custom background persistence, and password-protected Remote Progress
Dashboard (login, summary, F3 E-Stop, and auto-stop on local auth reset).
"""

from __future__ import annotations

import base64
import http.cookiejar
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
    timeout: float = 8.0,
    opener: urllib.request.OpenerDirector | None = None,
) -> tuple[int, dict[str, Any], str]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    fetch = opener.open if opener is not None else urllib.request.urlopen
    try:
        with fetch(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                payload = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                payload = {"raw": raw}
            return int(resp.status), payload, raw
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            payload = {"raw": raw}
        return int(err.code), payload, raw


def _http_json(
    method: str,
    url: str,
    body: dict[str, Any] | None = None,
    timeout: float = 8.0,
    opener: urllib.request.OpenerDirector | None = None,
) -> dict[str, Any]:
    code, payload, _ = _http_request(method, url, body=body, timeout=timeout, opener=opener)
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


def _build_temp_config(port: int, remote_port: int) -> dict[str, Any]:
    base_cfg = json.loads((REPO_ROOT / "desktop" / "config.json").read_text(encoding="utf-8"))
    base_cfg["app"]["port"] = port
    base_cfg["app"]["host"] = "127.0.0.1"
    base_cfg["app"]["open_gui_on_start"] = False
    base_cfg["app"]["always_on_top"] = False
    base_cfg["app"]["compact_mode"] = True
    base_cfg["app"]["window_width"] = 720
    base_cfg["app"]["window_height"] = 500
    base_cfg["vision"]["capture_source"] = "synthetic"
    base_cfg["vision"]["overlay_enabled"] = True
    base_cfg["vision"]["live_preview_enabled"] = True
    base_cfg["vision"]["target_fps"] = 20
    base_cfg["vision"]["model_path"] = "models/yolov8n_bss.onnx"
    base_cfg["vision"]["hybrid_cv_fallback"] = True
    base_cfg["updates"]["auto_wiki_sync"] = False
    base_cfg["remote_dashboard"] = {
        "enabled": False,
        "bind_host": "127.0.0.1",
        "port": remote_port,
    }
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
def test_e2e_full_v08_multiprocess(tmp_path: Path) -> None:
    port = _find_free_port()
    remote_port = _find_free_port()
    while remote_port == port:
        remote_port = _find_free_port()

    base_url = f"http://127.0.0.1:{port}"
    remote_url = f"http://127.0.0.1:{remote_port}"
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(_build_temp_config(port, remote_port), indent=2), encoding="utf-8")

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
        def _ready():
            observed_children.update(_child_pids(go_proc.pid))
            st = _http_json("GET", f"{base_url}/api/status")
            if st.get("vision_connected") is True and st.get("onnx_loaded") is True:
                return st
            return None

        st0 = _wait_until(_ready, timeout=30.0)
        assert st0["version"] == "0.8.0-alpha"
        assert st0["credits"] == "ARX"
        assert st0["always_on_top"] is False
        assert "preview_frame" not in (st0.get("gameplay") or {})
        assert "wiki_sync" in st0 and st0["wiki_sync"]["ok"] is True
        assert "remote_dash" in st0 and st0["remote_dash"]["running"] is False

        if VISION_BINARY.is_file():
            assert observed_children, "Expected Go supervisor to spawn projecthoney-vision child process"

        # 1. Live Always on Top toggle
        aot_on = _http_json(
            "POST",
            f"{base_url}/api/control",
            {"action": "set_always_on_top", "always_on_top": True},
        )
        assert aot_on["ok"] is True
        assert aot_on["always_on_top"] is True
        assert _http_json("GET", f"{base_url}/api/status")["always_on_top"] is True

        aot_off = _http_json(
            "POST",
            f"{base_url}/api/control",
            {"action": "set_always_on_top", "always_on_top": False},
        )
        assert aot_off["ok"] is True
        assert aot_off["always_on_top"] is False
        assert _http_json("GET", f"{base_url}/api/status")["always_on_top"] is False

        # 2. Bee Swarm Wiki & Cross-Macro Sync status (offline-safe baseline)
        wiki = _http_json("GET", f"{base_url}/api/wikisync/status")
        assert wiki["ok"] is True
        assert wiki["latest_bss_patch"]
        assert isinstance(wiki["beesmas_active"], bool)
        assert isinstance(wiki["cross_macro_refs"], list) and len(wiki["cross_macro_refs"]) >= 1
        assert wiki["compatibility_status"]

        # 3. UI custom background persistence & validation
        sample_uri = "data:image/png;base64," + base64.b64encode(
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        ).decode("ascii")
        bg_set = _http_json("POST", f"{base_url}/api/ui/background", {"data_uri": sample_uri})
        assert bg_set["ok"] is True
        assert bg_set["data_uri"] == sample_uri
        bg_get = _http_json("GET", f"{base_url}/api/ui/background")
        assert bg_get["data_uri"] == sample_uri

        bad_bg_code, _, _ = _http_request(
            "POST", f"{base_url}/api/ui/background", {"data_uri": "javascript:alert(1)"}
        )
        assert bad_bg_code == 400

        bg_clear = _http_json("POST", f"{base_url}/api/ui/background", {"data_uri": ""})
        assert bg_clear["data_uri"] == ""

        # 4. Updater rollback fails cleanly when no backup exists yet
        rb_code, rb_body, _ = _http_request("POST", f"{base_url}/api/updates/rollback", {})
        assert rb_code == 400
        assert rb_body.get("ok") is False

        # 5. Remote Progress Dashboard refuses to start without local auth
        refuse_code, refuse_body, _ = _http_request(
            "POST",
            f"{base_url}/api/remote/toggle",
            {"enabled": True, "bind_host": "127.0.0.1", "port": remote_port},
        )
        assert refuse_code == 400
        assert "local username" in refuse_body.get("error", "").lower()

        # Configure local auth and enable remote dashboard
        setup_resp = _http_json(
            "POST",
            f"{base_url}/api/auth/setup",
            {
                "username": "arx_v08",
                "password": "arx-v08-remote-password",
                "lock_on_startup": False,
            },
        )
        assert setup_resp["ok"] is True

        rd_on = _http_json(
            "POST",
            f"{base_url}/api/remote/toggle",
            {"enabled": True, "bind_host": "127.0.0.1", "port": remote_port},
        )
        assert rd_on["ok"] is True
        assert rd_on["remote_dash"]["running"] is True
        assert rd_on["remote_dash"]["url"] == remote_url

        # Remote dashboard HTML & unauthenticated API guard
        idx_code, _, idx_html = _http_request("GET", f"{remote_url}/")
        assert idx_code == 200
        assert "Projecthoney" in idx_html
        assert "innerhtml" not in idx_html.lower()
        assert "outerhtml" not in idx_html.lower()

        unauth_code, _, _ = _http_request("GET", f"{remote_url}/api/remote/summary")
        assert unauth_code == 401

        bad_login_code, _, _ = _http_request(
            "POST",
            f"{remote_url}/api/remote/login",
            {"username": "arx_v08", "password": "wrong-password"},
        )
        assert bad_login_code == 401

        # Authenticated session cookie flow
        cj = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        login_resp = _http_json(
            "POST",
            f"{remote_url}/api/remote/login",
            {"username": "arx_v08", "password": "arx-v08-remote-password"},
            opener=opener,
        )
        assert login_resp["ok"] is True
        assert any(c.name == "ph_remote_sess" for c in cj)

        summary = _http_json("GET", f"{remote_url}/api/remote/summary", opener=opener)
        assert summary["version"] == "0.8.0-alpha"
        assert summary["credits"] == "ARX"
        assert summary["doctor_total"] == 12
        assert "state" in summary

        # Lock desktop app and verify v0.8.0-alpha mutating routes return 423 Locked
        _http_json("POST", f"{base_url}/api/auth/lock", {})
        for route, body in [
            ("/api/control", {"action": "set_always_on_top", "always_on_top": True}),
            ("/api/updates/stage", {"channel": "alpha"}),
            ("/api/updates/rollback", {}),
            ("/api/ui/background", {"data_uri": ""}),
            ("/api/remote/toggle", {"enabled": False}),
        ]:
            code, payload, _ = _http_request("POST", f"{base_url}{route}", body)
            assert code == 423, f"Expected 423 on locked {route}, got {code}: {payload}"

        # Remote F3 Emergency Stop bypasses desktop lock safely
        rem_estop = _http_json(
            "POST",
            f"{remote_url}/api/remote/control",
            {"action": "emergency_stop"},
            opener=opener,
        )
        assert rem_estop["ok"] is True
        assert _http_json("GET", f"{base_url}/api/status")["state"] == "emergency_stopped"

        # Resetting local auth stops the remote dashboard automatically
        reset_resp = _http_json(
            "POST", f"{base_url}/api/auth/reset-local", {"confirm": "RESET"}
        )
        assert reset_resp["ok"] is True
        rd_after = _http_json("GET", f"{base_url}/api/remote/status")
        assert rd_after["running"] is False

        # Clean shutdown
        try:
            _http_json("POST", f"{base_url}/api/control", {"action": "shutdown"})
        except (urllib.error.URLError, ConnectionResetError, TimeoutError):
            pass

        go_rc = go_proc.wait(timeout=10.0)
        stderr_out = go_proc.stderr.read() if go_proc.stderr else ""
        assert go_rc == 0, f"Go exited with {go_rc}, stderr={stderr_out}"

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
