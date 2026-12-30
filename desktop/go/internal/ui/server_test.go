// Projecthoney Desktop - HTTP Server Endpoint Tests
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
)

func doJSONReq(t *testing.T, handler http.Handler, method, target, body string) *httptest.ResponseRecorder {
	t.Helper()
	var buf *bytes.Reader
	if body == "" {
		buf = bytes.NewReader(nil)
	} else {
		buf = bytes.NewReader([]byte(body))
	}
	req := httptest.NewRequest(method, target, buf)
	if body != "" {
		req.Header.Set("Content-Type", "application/json")
	}
	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, req)
	return rec
}

func TestServerPresetsGameplayAndUpdatesHTTP(t *testing.T) {
	srv, hub := newTestBridgeServer(t)
	gh := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`[
			{"tag_name":"v0.9.0","name":"[NOT READY] Drafted","draft":false,"prerelease":false},
			{"tag_name":"v0.8.2-beta.1","name":"Beta 0.8.2","draft":false,"prerelease":true,"assets":[{"name":"Projecthoney-Desktop-Windows-x64.zip","browser_download_url":"https://example.test/beta.zip"},{"name":"SHA256SUMS.txt","browser_download_url":"https://example.test/beta.sums"}]},
			{"tag_name":"v0.5.0","name":"Stable 0.5.0","draft":false,"prerelease":false,"assets":[{"name":"Projecthoney-Desktop-Windows-x64.zip","browser_download_url":"https://example.test/stable.zip"}]}
		]`))
	}))
	defer gh.Close()
	srv.SetUpdaterBaseURL(gh.URL)

	h := srv.Handler()

	// GET /api/presets
	rec := doJSONReq(t, h, http.MethodGet, "/api/presets", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("GET /api/presets status %d: %s", rec.Code, rec.Body.String())
	}
	var listResp map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &listResp); err != nil {
		t.Fatalf("decode GET /api/presets: %v", err)
	}
	if listResp["active"] != "blue_pine_meta" {
		t.Fatalf("expected active blue_pine_meta, got %+v", listResp)
	}

	// POST /api/presets duplicate + rename + delete
	rec = doJSONReq(t, h, http.MethodPost, "/api/presets", `{"op":"duplicate","id":"blue_pine_meta","target_name":"Night Farm"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("duplicate failed (%d): %s", rec.Code, rec.Body.String())
	}
	var dupResp map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &dupResp); err != nil {
		t.Fatalf("decode duplicate: %v", err)
	}
	newID := dupResp["result"].(map[string]any)["id"].(string)
	if newID != "night_farm" {
		t.Fatalf("expected duplicated id night_farm, got %q", newID)
	}

	rec = doJSONReq(t, h, http.MethodPost, "/api/presets", `{"op":"rename","id":"night_farm","target_name":"Night Pine"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("rename failed (%d): %s", rec.Code, rec.Body.String())
	}

	rec = doJSONReq(t, h, http.MethodPost, "/api/presets", `{"op":"delete","id":"blue_pine_meta"}`)
	if rec.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 deleting built-in preset, got %d: %s", rec.Code, rec.Body.String())
	}

	rec = doJSONReq(t, h, http.MethodPost, "/api/presets", `{"op":"delete","id":"night_farm"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("delete custom failed (%d): %s", rec.Code, rec.Body.String())
	}

	// POST /api/gameplay/action
	rec = doJSONReq(t, h, http.MethodPost, "/api/gameplay/action", `{"action":"compile_pattern","payload":{"pattern":"e_lol"}}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("gameplay/action failed (%d): %s", rec.Code, rec.Body.String())
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/gameplay/action", `{"action":""}`)
	if rec.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 on empty gameplay action, got %d", rec.Code)
	}

	// GET /api/updates/check?channel=stable
	rec = doJSONReq(t, h, http.MethodGet, "/api/updates/check?channel=stable", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("GET /api/updates/check failed (%d): %s", rec.Code, rec.Body.String())
	}
	var updGet map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &updGet); err != nil {
		t.Fatalf("decode GET updates: %v", err)
	}
	if updGet["latest_version"] != "0.5.0" || updGet["update_available"] != false {
		t.Fatalf("unexpected stable update response: %+v", updGet)
	}

	// POST /api/updates/check {"channel":"beta"}
	rec = doJSONReq(t, h, http.MethodPost, "/api/updates/check", `{"channel":"beta"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/updates/check failed (%d): %s", rec.Code, rec.Body.String())
	}
	var updPost map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &updPost); err != nil {
		t.Fatalf("decode POST updates: %v", err)
	}
	if updPost["latest_version"] != "0.8.2-beta.1" || updPost["update_available"] != true {
		t.Fatalf("unexpected beta update response: %+v", updPost)
	}
	if hub.Status().UpdateStatus["latest_version"] != "0.8.2-beta.1" {
		t.Fatalf("expected cached update status, got %+v", hub.Status().UpdateStatus)
	}

	// POST /api/updates/check with empty body falls back to configured channel (alpha).
	rec = doJSONReq(t, h, http.MethodPost, "/api/updates/check", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/updates/check empty body failed (%d): %s", rec.Code, rec.Body.String())
	}
}

func TestServerDiagnosticsAndAuthLockGuard(t *testing.T) {
	srv, hub := newTestBridgeServer(t)
	h := srv.Handler()

	// 1. Diagnostics run returns 12 checks.
	rec := doJSONReq(t, h, http.MethodGet, "/api/diagnostics/run", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("GET /api/diagnostics/run failed (%d): %s", rec.Code, rec.Body.String())
	}
	var diagResp map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &diagResp); err != nil {
		t.Fatalf("decode diagnostics: %v", err)
	}
	if int(diagResp["total_checks"].(float64)) != 12 {
		t.Fatalf("expected 12 diagnostic checks, got %+v", diagResp)
	}

	// 1b. Enabling remote dashboard before configuring local account must return 400.
	rec = doJSONReq(t, h, http.MethodPost, "/api/remote/toggle", `{"enabled":true,"bind_host":"127.0.0.1","port":8790}`)
	if rec.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 enabling remote dashboard without local account, got %d: %s", rec.Code, rec.Body.String())
	}

	// 2. Setup local account with lock_on_startup=true and lock immediately.
	rec = doJSONReq(t, h, http.MethodPost, "/api/auth/setup", `{"username":"PlayerOne","new_password":"StrongPassword!","lock_on_startup":true}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/auth/setup failed (%d): %s", rec.Code, rec.Body.String())
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/auth/lock", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/auth/lock failed (%d): %s", rec.Code, rec.Body.String())
	}

	// 3. While locked, mutating routes must return HTTP 423 Locked.
	lockedEndpoints := []struct {
		method string
		path   string
		body   string
	}{
		{http.MethodPost, "/api/control", `{"action":"start"}`},
		{http.MethodPost, "/api/control", `{"action":"set_always_on_top","always_on_top":true}`},
		{http.MethodPost, "/api/config", `{"vision":{"target_fps":40}}`},
		{http.MethodPost, "/api/config/reset", ""},
		{http.MethodPost, "/api/presets", `{"op":"activate","id":"red_scorch_precise"}`},
		{http.MethodPost, "/api/gameplay/action", `{"action":"capture_preview"}`},
		{http.MethodPost, "/api/diagnostics/autofix", `{"fix_id":"fix_all"}`},
		{http.MethodPost, "/api/auth/toggle-startup-lock", `{"lock_on_startup":false}`},
		{http.MethodPost, "/api/updates/stage", `{"channel":"alpha"}`},
		{http.MethodPost, "/api/updates/rollback", ""},
		{http.MethodPost, "/api/ui/background", `{"data_uri":"data:image/jpeg;base64,/9j/"}`},
		{http.MethodPost, "/api/remote/toggle", `{"enabled":true}`},
	}
	for _, ep := range lockedEndpoints {
		rec = doJSONReq(t, h, ep.method, ep.path, ep.body)
		if rec.Code != http.StatusLocked {
			t.Fatalf("expected HTTP 423 on locked %s %s, got %d: %s", ep.method, ep.path, rec.Code, rec.Body.String())
		}
	}

	// 4. While locked, safety/read routes MUST remain accessible.
	for _, path := range []string{"/api/status", "/api/diagnostics/run", "/api/auth/status", "/api/wikisync/status", "/api/ui/background", "/api/remote/status"} {
		rec = doJSONReq(t, h, http.MethodGet, path, "")
		if rec.Code != http.StatusOK {
			t.Fatalf("expected HTTP 200 on locked GET %s, got %d", path, rec.Code)
		}
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/emergency-stop", `{"reason":"F3 safety bypass"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("emergency-stop MUST bypass auth lock, got %d: %s", rec.Code, rec.Body.String())
	}
	if !hub.Status().EmergencyStopped {
		t.Fatalf("expected hub emergency_stopped=true")
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/control", `{"action":"shutdown"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("shutdown action must bypass auth lock, got %d: %s", rec.Code, rec.Body.String())
	}

	// 5. Wrong password rejected with 401; valid login unlocks and permits autofix fix_all.
	rec = doJSONReq(t, h, http.MethodPost, "/api/auth/login", `{"username":"PlayerOne","password":"bad"}`)
	if rec.Code != http.StatusUnauthorized {
		t.Fatalf("expected 401 on wrong password, got %d", rec.Code)
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/auth/login", `{"username":"playerone","password":"StrongPassword!"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 on valid login, got %d: %s", rec.Code, rec.Body.String())
	}

	rec = doJSONReq(t, h, http.MethodPost, "/api/diagnostics/autofix", `{"fix_id":"fix_all"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/diagnostics/autofix failed (%d): %s", rec.Code, rec.Body.String())
	}
	if hub.Status().EmergencyStopped {
		t.Fatalf("expected autofix fix_all to clear emergency_stopped latch")
	}

	// 6. Toggle startup lock and reset local account requiring exact RESET.
	rec = doJSONReq(t, h, http.MethodPost, "/api/auth/toggle-startup-lock", `{"lock_on_startup":false}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("toggle-startup-lock failed (%d): %s", rec.Code, rec.Body.String())
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/auth/reset-local", `{"confirm_phrase":"nope"}`)
	if rec.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 on bad reset phrase, got %d", rec.Code)
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/auth/reset-local", `{"confirm_phrase":"RESET"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("reset-local failed (%d): %s", rec.Code, rec.Body.String())
	}
	if hub.AuthStatus().Configured {
		t.Fatalf("expected auth configured=false after reset-local")
	}
}
