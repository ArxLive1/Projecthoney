"""In-process FastAPI REST + WebSocket API tests verifying ARX credits and all Studio endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from revmacro.server import app


def test_api_endpoints_and_arx_credits():
    with TestClient(app) as client:
        r_home = client.get("/")
        assert r_home.status_code == 200
        assert "ARX" in r_home.text
        assert "profile-io-dialog" in r_home.text

        r_meta = client.get("/api/meta")
        assert r_meta.status_code == 200
        meta = r_meta.json()
        assert meta["credits"] == "ARX"
        assert len(meta["fields"]) == 17
        assert len(meta["planters"]) == 14

        r_status = client.get("/api/status")
        assert r_status.status_code == 200
        assert r_status.json()["credits"] == "ARX"

        r_profiles = client.get("/api/profiles")
        assert r_profiles.status_code == 200
        assert len(r_profiles.json()["profiles"]) >= 4

        r_ctrl = client.post("/api/control", json={"action": "step_once"})
        assert r_ctrl.status_code == 200
        assert "player_pos" in r_ctrl.json()

        r_pat = client.post("/api/patterns/preview", json={"pattern_name": "pine_tide_drift", "haste_stacks": 10})
        assert r_pat.status_code == 200
        assert r_pat.json()["step_count"] > 0

        r_bad_dsl = client.post("/api/patterns/preview", json={"custom_script": "import os"})
        assert r_bad_dsl.status_code == 400

        r_exec_bad = client.post("/api/patterns/execute", json={"script": "import os"})
        assert r_exec_bad.status_code == 400

        r_exec = client.post(
            "/api/patterns/execute",
            json={"script": "for i in range(2):\n    move('d', 10)\n    anchor()", "start_macro": False},
        )
        assert r_exec.status_code == 200
        ex = r_exec.json()
        assert ex["executed"] is True
        assert ex["custom_active"] is True
        assert ex["step_count"] == 4

        r_clear = client.post("/api/patterns/clear_custom")
        assert r_clear.status_code == 200
        assert r_clear.json()["custom_active"] is False

        r_route = client.post("/api/map/route", json={"start_node": "Field:Pine Tree", "goal_node": "Field:Pepper", "bee_count": 50})
        assert r_route.status_code == 200
        assert r_route.json()["found"] is True

        r_bench = client.post("/api/benchmark", json={"profile_id": "blue_pine_meta", "duration_sec": 15.0})
        assert r_bench.status_code == 200
        assert len(r_bench.json()["scenarios"]) == 5

        r_auto = client.post("/api/automation/toggle", json={"section": "planters", "action": "mark_missing", "slot": 0})
        assert r_auto.status_code == 200
        assert r_auto.json()["planters"]["slots"][0]["status"] == "missing"

        r_wh = client.post("/api/webhook/test", json={"webhook_url": ""})
        assert r_wh.status_code == 200
        wh = r_wh.json()
        assert wh["mode"] == "preview"
        assert "ARX" in wh["payload"]["username"]
        assert "ARX" in wh["payload"]["embeds"][0]["footer"]["text"]

        with client.websocket_connect("/ws/telemetry") as ws:
            msg = ws.receive_json()
            assert "active_field" in msg
            assert "hud" in msg


def test_compiled_launcher_self_test():
    import json
    import subprocess
    from pathlib import Path

    bin_path = Path(__file__).resolve().parent.parent / "dist" / "Projecthoney-linux-amd64"
    if not bin_path.is_file():
        return
    out = subprocess.check_output([str(bin_path), "--self-test"], text=True)
    data = json.loads(out)
    assert data["status"] == "ok"
    assert data["app"] == "Projecthoney"
    assert data["credits"] == "ARX"
    assert data["embedded_files"] >= 35
