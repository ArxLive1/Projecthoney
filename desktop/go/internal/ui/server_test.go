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
			{"tag_name":"v0.6.2-beta.1","name":"Beta 0.6.2","draft":false,"prerelease":true,"assets":[{"name":"Projecthoney-Desktop-Windows-x64.zip","browser_download_url":"https://example.test/beta.zip"},{"name":"SHA256SUMS.txt","browser_download_url":"https://example.test/beta.sums"}]},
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
	if updPost["latest_version"] != "0.6.2-beta.1" || updPost["update_available"] != true {
		t.Fatalf("unexpected beta update response: %+v", updPost)
	}
	if hub.Status().UpdateStatus["latest_version"] != "0.6.2-beta.1" {
		t.Fatalf("expected cached update status, got %+v", hub.Status().UpdateStatus)
	}

	// POST /api/updates/check with empty body falls back to configured channel (alpha).
	rec = doJSONReq(t, h, http.MethodPost, "/api/updates/check", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/updates/check empty body failed (%d): %s", rec.Code, rec.Body.String())
	}
}
