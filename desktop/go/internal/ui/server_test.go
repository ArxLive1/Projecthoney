// Projecthoney Desktop - HTTP Server Endpoint Tests
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/updater"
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
			{"tag_name":"v0.10.1-beta.1","name":"Beta 0.8.2","draft":false,"prerelease":true,"assets":[{"name":"Projecthoney-Desktop-Windows-x64.zip","browser_download_url":"https://example.test/beta.zip"},{"name":"SHA256SUMS.txt","browser_download_url":"https://example.test/beta.sums"}]},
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
	if updPost["latest_version"] != "0.10.1-beta.1" || updPost["update_available"] != true {
		t.Fatalf("unexpected beta update response: %+v", updPost)
	}
	if hub.Status().UpdateStatus["latest_version"] != "0.10.1-beta.1" {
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
		{http.MethodPost, "/api/updates/apply", `{"channel":"alpha","detach":false}`},
		{http.MethodPost, "/api/updates/rollback", ""},
		{http.MethodPost, "/api/ui/background", `{"data_uri":"data:image/jpeg;base64,/9j/"}`},
		{http.MethodPost, "/api/ui/sprites", `{"sprites":["data:image/png;base64,AQID"]}`},
		{http.MethodPost, "/api/remote/toggle", `{"enabled":true}`},
	}
	for _, ep := range lockedEndpoints {
		rec = doJSONReq(t, h, ep.method, ep.path, ep.body)
		if rec.Code != http.StatusLocked {
			t.Fatalf("expected HTTP 423 on locked %s %s, got %d: %s", ep.method, ep.path, rec.Code, rec.Body.String())
		}
	}

	// 4. While locked, safety/read routes MUST remain accessible.
	for _, path := range []string{"/api/status", "/api/diagnostics/run", "/api/auth/status", "/api/wikisync/status", "/api/ui/background", "/api/ui/sprites", "/api/remote/status"} {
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

func TestServerUIBackgroundRawAndSprites(t *testing.T) {
	srv, _ := newTestBridgeServer(t)
	h := srv.Handler()

	// 1. Empty background raw returns 404; GET /api/ui/background returns has_media=false.
	rec := doJSONReq(t, h, http.MethodGet, "/api/ui/background/raw", "")
	if rec.Code != http.StatusNotFound {
		t.Fatalf("expected 404 for empty /api/ui/background/raw, got %d", rec.Code)
	}
	rec = doJSONReq(t, h, http.MethodGet, "/api/ui/background", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("GET /api/ui/background failed (%d): %s", rec.Code, rec.Body.String())
	}
	var bgEmpty map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &bgEmpty); err != nil {
		t.Fatalf("decode empty bg: %v", err)
	}
	if bgEmpty["has_media"] != false || bgEmpty["mime"] != "" || bgEmpty["size"] != float64(0) || bgEmpty["data_uri"] != "" {
		t.Fatalf("unexpected empty bg response: %+v", bgEmpty)
	}

	// 2. Upload GIF background, verify JSON meta and /api/ui/background/raw headers + bytes.
	sampleURI := "data:image/gif;base64,AQIDBAUG"
	rec = doJSONReq(t, h, http.MethodPost, "/api/ui/background", `{"data_uri":"`+sampleURI+`"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/ui/background failed (%d): %s", rec.Code, rec.Body.String())
	}
	var bgSet map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &bgSet); err != nil {
		t.Fatalf("decode set bg: %v", err)
	}
	if bgSet["has_media"] != true || bgSet["mime"] != "image/gif" || bgSet["size"] != float64(6) || bgSet["data_uri"] != sampleURI {
		t.Fatalf("unexpected set bg response: %+v", bgSet)
	}

	rec = doJSONReq(t, h, http.MethodGet, "/api/ui/background/raw", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("GET /api/ui/background/raw failed (%d)", rec.Code)
	}
	if ct := rec.Header().Get("Content-Type"); ct != "image/gif" {
		t.Fatalf("expected Content-Type image/gif, got %q", ct)
	}
	if cc := rec.Header().Get("Cache-Control"); cc != "no-store" {
		t.Fatalf("expected Cache-Control no-store, got %q", cc)
	}
	if !bytes.Equal(rec.Body.Bytes(), []byte{1, 2, 3, 4, 5, 6}) {
		t.Fatalf("unexpected raw bg bytes: %v", rec.Body.Bytes())
	}

	// Reject SVG background over HTTP.
	rec = doJSONReq(t, h, http.MethodPost, "/api/ui/background", `{"data_uri":"data:image/svg+xml;base64,PHN2Zy8+"}`)
	if rec.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 rejecting SVG background, got %d", rec.Code)
	}

	// Clear background and confirm raw is 404 again.
	rec = doJSONReq(t, h, http.MethodPost, "/api/ui/background", `{"data_uri":""}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("clear background failed (%d): %s", rec.Code, rec.Body.String())
	}
	var bgClr map[string]any
	_ = json.Unmarshal(rec.Body.Bytes(), &bgClr)
	if bgClr["has_media"] != false || bgClr["mime"] != "" || bgClr["size"] != float64(0) || bgClr["data_uri"] != "" {
		t.Fatalf("unexpected cleared bg response: %+v", bgClr)
	}
	if rec = doJSONReq(t, h, http.MethodGet, "/api/ui/background/raw", ""); rec.Code != http.StatusNotFound {
		t.Fatalf("expected 404 after clearing bg, got %d", rec.Code)
	}

	// 3. Sprites GET returns [] (not null), POST stores, rejects SVG & 5th, clears with [].
	rec = doJSONReq(t, h, http.MethodGet, "/api/ui/sprites", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("GET /api/ui/sprites failed (%d): %s", rec.Code, rec.Body.String())
	}
	if !bytes.Contains(rec.Body.Bytes(), []byte(`"sprites":[]`)) {
		t.Fatalf("expected JSON array [] (never null) for empty sprites, got %s", rec.Body.String())
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/ui/sprites", `{"sprites":["data:image/png;base64,AQID","data:image/webp;base64,BAUG"]}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/ui/sprites failed (%d): %s", rec.Code, rec.Body.String())
	}
	var spResp map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &spResp); err != nil {
		t.Fatalf("decode sprites response: %v", err)
	}
	if spResp["count"] != float64(2) {
		t.Fatalf("expected count=2, got %+v", spResp)
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/ui/sprites", `{"sprites":["data:image/svg+xml;base64,PHN2Zy8+"]}`)
	if rec.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 rejecting SVG sprite, got %d", rec.Code)
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/ui/sprites", `{"sprites":[]}`)
	if rec.Code != http.StatusOK || !bytes.Contains(rec.Body.Bytes(), []byte(`"sprites":[]`)) {
		t.Fatalf("expected clear sprites 200 with [], got %d: %s", rec.Code, rec.Body.String())
	}
}

func TestServerDiagnosticsBundleDecodeOpenURLAndRelaunch(t *testing.T) {
	srv, hub := newTestBridgeServer(t)
	h := srv.Handler()

	// Hook browser launcher so tests never spawn a process.
	origOpen := openBrowserFn
	defer func() { openBrowserFn = origOpen }()
	var openedURLs []string
	openBrowserFn = func(u string) error {
		openedURLs = append(openedURLs, u)
		return nil
	}

	// 1. GET /api/diagnostics/bundle returns PH-DIAG-v1 code & GitHub URL.
	rec := doJSONReq(t, h, http.MethodGet, "/api/diagnostics/bundle", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("GET /api/diagnostics/bundle failed (%d): %s", rec.Code, rec.Body.String())
	}
	var bundleResp map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &bundleResp); err != nil {
		t.Fatalf("decode bundle response: %v", err)
	}
	code, _ := bundleResp["code"].(string)
	issueURL, _ := bundleResp["github_issue_url"].(string)
	if bundleResp["ok"] != true || code == "" || issueURL == "" {
		t.Fatalf("unexpected bundle response: %+v", bundleResp)
	}

	// 2. POST /api/diagnostics/decode round-trips valid code and rejects invalid code.
	decBody, _ := json.Marshal(map[string]string{"code": code})
	rec = doJSONReq(t, h, http.MethodPost, "/api/diagnostics/decode", string(decBody))
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/diagnostics/decode failed (%d): %s", rec.Code, rec.Body.String())
	}
	var decResp map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &decResp); err != nil {
		t.Fatalf("decode decode response: %v", err)
	}
	if decResp["decoded"].(map[string]any)["schema"] != "ph-diag-v1" {
		t.Fatalf("unexpected decoded schema: %+v", decResp)
	}
	rec = doJSONReq(t, h, http.MethodPost, "/api/diagnostics/decode", `{"code":"bad"}`)
	if rec.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 on invalid troubleshoot code, got %d", rec.Code)
	}

	// 3. POST /api/ui/open-url strictly allowlists https://github.com/ArxLive1/Projecthoney/.
	openBody, _ := json.Marshal(map[string]string{"url": issueURL})
	rec = doJSONReq(t, h, http.MethodPost, "/api/ui/open-url", string(openBody))
	if rec.Code != http.StatusOK || len(openedURLs) != 1 || openedURLs[0] != issueURL {
		t.Fatalf("expected allowlisted open-url to succeed: code=%d opened=%v body=%s", rec.Code, openedURLs, rec.Body.String())
	}
	for _, badURL := range []string{
		"https://evil.example/phish",
		"http://127.0.0.1:8787/",
		"javascript:alert(1)",
		"http://github.com/ArxLive1/Projecthoney/issues/new",
		"https:github.com/ArxLive1/Projecthoney/issues/new",
		"https://github.com/ArxLive1/Projecthoney/../other/repo",
		"https://user:pass@github.com/ArxLive1/Projecthoney/issues/new",
	} {
		b, _ := json.Marshal(map[string]string{"url": badURL})
		rec = doJSONReq(t, h, http.MethodPost, "/api/ui/open-url", string(b))
		if rec.Code != http.StatusBadRequest {
			t.Fatalf("expected 400 for disallowed URL %q, got %d: %s", badURL, rec.Code, rec.Body.String())
		}
	}

	// 4. relaunch control action clears F3 latch and starts automation.
	hub.EmergencyStop("test F3")
	rec = doJSONReq(t, h, http.MethodPost, "/api/control", `{"action":"relaunch"}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("relaunch action failed (%d): %s", rec.Code, rec.Body.String())
	}
	if hub.Status().EmergencyStopped || hub.Status().State != "running" {
		t.Fatalf("expected relaunch to clear F3 and run, got %+v", hub.Status())
	}

	// 5. Locked app rejects /api/ui/open-url with 423 Locked.
	_, _ = hub.AuthManager().Setup("LockUser", "", "StrongPass1!", true)
	hub.AuthManager().Lock()
	rec = doJSONReq(t, h, http.MethodPost, "/api/ui/open-url", string(openBody))
	if rec.Code != http.StatusLocked {
		t.Fatalf("expected 423 on locked /api/ui/open-url, got %d", rec.Code)
	}
}

func TestServerApplyUpdatePrepared(t *testing.T) {
	srv, _ := newTestBridgeServer(t)

	var zbuf bytes.Buffer
	zw := zip.NewWriter(&zbuf)
	fw, err := zw.Create("app.bin")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := fw.Write([]byte("new-release-payload")); err != nil {
		t.Fatal(err)
	}
	if err := zw.Close(); err != nil {
		t.Fatal(err)
	}
	zipBytes := zbuf.Bytes()
	sum := sha256.Sum256(zipBytes)
	sumHex := hex.EncodeToString(sum[:])

	var baseURL string
	gh := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/repos/ArxLive1/Projecthoney/releases":
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode([]map[string]any{
				{
					"tag_name":   "v0.9.5-alpha",
					"name":       "Projecthoney v0.9.5-alpha",
					"body":       "Critical updater release",
					"prerelease": true,
					"assets": []map[string]string{
						{"name": updater.ExpectedAssetName, "browser_download_url": baseURL + "/dl/" + updater.ExpectedAssetName},
						{"name": updater.ExpectedChecksumName, "browser_download_url": baseURL + "/dl/" + updater.ExpectedChecksumName},
					},
				},
			})
		case "/dl/" + updater.ExpectedChecksumName:
			_, _ = w.Write([]byte(sumHex + "  " + updater.ExpectedAssetName + "\n"))
		case "/dl/" + updater.ExpectedAssetName:
			_, _ = w.Write(zipBytes)
		default:
			http.NotFound(w, r)
		}
	}))
	defer gh.Close()
	baseURL = gh.URL

	srv.SetUpdaterBaseURL(gh.URL)
	h := srv.Handler()

	rec := doJSONReq(t, h, http.MethodPost, "/api/updates/apply", `{"channel":"alpha","detach":false}`)
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/updates/apply failed (%d): %s", rec.Code, rec.Body.String())
	}
	var resp updater.ApplyResult
	if err := json.Unmarshal(rec.Body.Bytes(), &resp); err != nil {
		t.Fatalf("decode apply response: %v", err)
	}
	if !resp.OK || resp.Mode != "prepared" || resp.Version != "0.9.5-alpha" || resp.ShouldExit || resp.TXPath == "" {
		t.Fatalf("unexpected ApplyResult from /api/updates/apply: %+v", resp)
	}
}
