// Projecthoney Desktop - In-Memory Bridge Unit Tests
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/input"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/ipc"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/window"
)

func newTestBridgeServer(t *testing.T) (*Server, *ipc.Hub) {
	t.Helper()
	cfgPath := filepath.Join(t.TempDir(), "config.json")
	cfg := config.Default()
	cfg.Vision.CaptureSource = "synthetic"
	hub := ipc.NewHub(cfg, cfgPath, input.NewController(input.NewBackend(), cfg))
	hub.SetWindowLocator(func(_, _ []string) window.WindowInfo {
		return window.WindowInfo{
			Found:       true,
			HWND:        "0xABCD",
			Title:       "Roblox",
			ProcessName: "RobloxPlayerBeta.exe",
			ClientW:     1280,
			ClientH:     720,
			DPI:         96,
			ScaleFactor: 1.0,
			IsFocused:   true,
			SessionID:   1,
		}
	})
	return NewServer(hub, nil), hub
}

func TestBridgeCallAllRoutes(t *testing.T) {
	srv, hub := newTestBridgeServer(t)
	gh := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`[{"tag_name":"v0.10.1-alpha","name":"Release 0.10.1-alpha","draft":false,"prerelease":true,"assets":[{"name":"Projecthoney-Desktop-Windows-x64.zip","browser_download_url":"https://example.test/app.zip"},{"name":"SHA256SUMS.txt","browser_download_url":"https://example.test/sums.txt"}]}]`))
	}))
	defer gh.Close()
	srv.SetUpdaterBaseURL(gh.URL)

	// 1. GET /api/status
	res, err := srv.BridgeCall("/api/status", "GET", "")
	if err != nil {
		t.Fatalf("GET /api/status failed: %v", err)
	}
	statusMap, ok := res.(map[string]any)
	if !ok {
		t.Fatalf("expected object from /api/status, got %T", res)
	}
	if statusMap["credits"] != config.DefaultCredits {
		t.Fatalf("expected credits %q, got %v", config.DefaultCredits, statusMap["credits"])
	}

	// 2. GET /api/config
	res, err = srv.BridgeCall("/api/config", "GET", "")
	if err != nil {
		t.Fatalf("GET /api/config failed: %v", err)
	}
	cfgMap, ok := res.(map[string]any)
	if !ok {
		t.Fatalf("expected object from GET /api/config, got %T", res)
	}
	visionMap := cfgMap["vision"].(map[string]any)
	visionMap["confidence_threshold"] = 0.62
	cfgBytes, err := json.Marshal(cfgMap)
	if err != nil {
		t.Fatalf("marshal updated config: %v", err)
	}

	// 2b. POST /api/config
	res, err = srv.BridgeCall("/api/config", "POST", string(cfgBytes))
	if err != nil {
		t.Fatalf("POST /api/config failed: %v", err)
	}
	saveResp := res.(map[string]any)
	if saveResp["ok"] != true {
		t.Fatalf("expected ok=true from POST /api/config, got %+v", saveResp)
	}
	if got := hub.Config().Vision.ConfidenceThreshold; got != 0.62 {
		t.Fatalf("expected updated confidence 0.62, got %v", got)
	}

	// 3. POST /api/config/reset
	res, err = srv.BridgeCall("/api/config/reset", "POST", "")
	if err != nil {
		t.Fatalf("POST /api/config/reset failed: %v", err)
	}
	resetResp := res.(map[string]any)
	if resetResp["ok"] != true {
		t.Fatalf("expected ok=true from /api/config/reset, got %+v", resetResp)
	}
	if got := hub.Config().Vision.ConfidenceThreshold; got != config.Default().Vision.ConfidenceThreshold {
		t.Fatalf("expected reset confidence %v, got %v", config.Default().Vision.ConfidenceThreshold, got)
	}

	// 4. POST /api/control
	res, err = srv.BridgeCall("/api/control", "POST", `{"action":"start"}`)
	if err != nil {
		t.Fatalf("POST /api/control start failed: %v", err)
	}
	if res.(map[string]any)["state"] != ipc.StateRunning {
		t.Fatalf("expected running state, got %+v", res)
	}
	res, err = srv.BridgeCall("/api/control", "POST", `{"action":"pause"}`)
	if err != nil {
		t.Fatalf("POST /api/control pause failed: %v", err)
	}
	if res.(map[string]any)["state"] != ipc.StatePaused {
		t.Fatalf("expected paused state, got %+v", res)
	}
	res, err = srv.BridgeCall("/api/control", "POST", `{"action":"set_overlay","overlay_enabled":true}`)
	if err != nil {
		t.Fatalf("POST /api/control set_overlay failed: %v", err)
	}
	if res.(map[string]any)["overlay_active"] != true {
		t.Fatalf("expected overlay_active=true, got %+v", res)
	}
	res, err = srv.BridgeCall("/api/control", "POST", `{"action":"set_always_on_top","always_on_top":true}`)
	if err != nil {
		t.Fatalf("POST /api/control set_always_on_top failed: %v", err)
	}
	if res.(map[string]any)["always_on_top"] != true {
		t.Fatalf("expected always_on_top=true, got %+v", res)
	}

	// 5. POST /api/emergency-stop
	res, err = srv.BridgeCall("/api/emergency-stop", "POST", `{"reason":"test F3"}`)
	if err != nil {
		t.Fatalf("POST /api/emergency-stop failed: %v", err)
	}
	estopResp := res.(map[string]any)
	if estopResp["ok"] != true || estopResp["state"] != ipc.StateEmergencyStopped {
		t.Fatalf("unexpected emergency stop response: %+v", estopResp)
	}
	if !hub.Status().EmergencyStopped {
		t.Fatalf("expected hub emergency_stopped=true")
	}

	// Empty body emergency stop also works.
	if _, err := srv.BridgeCall("/api/emergency-stop", "POST", ""); err != nil {
		t.Fatalf("POST /api/emergency-stop with empty body failed: %v", err)
	}

	// 6. GET /api/window/locate
	res, err = srv.BridgeCall("/api/window/locate", "GET", "")
	if err != nil {
		t.Fatalf("GET /api/window/locate failed: %v", err)
	}
	winResp := res.(map[string]any)
	if winResp["found"] != true || winResp["hwnd"] != "0xABCD" || winResp["session_id"] != float64(1) {
		t.Fatalf("unexpected locate window response: %+v", winResp)
	}

	// 7. GET & POST /api/presets
	res, err = srv.BridgeCall("/api/presets", "GET", "")
	if err != nil {
		t.Fatalf("GET /api/presets failed: %v", err)
	}
	presetsResp := res.(map[string]any)
	if presetsResp["active"] != "blue_pine_meta" {
		t.Fatalf("unexpected active preset: %+v", presetsResp)
	}
	res, err = srv.BridgeCall("/api/presets", "POST", `{"op":"activate","id":"red_scorch_precise"}`)
	if err != nil {
		t.Fatalf("POST /api/presets activate failed: %v", err)
	}
	if res.(map[string]any)["active"] != "red_scorch_precise" || hub.Config().Automation.Field != "Pepper" {
		t.Fatalf("expected active red_scorch_precise on Pepper, got %+v", res)
	}

	// 8. POST /api/gameplay/action
	res, err = srv.BridgeCall("/api/gameplay/action", "POST", `{"action":"plan_route","payload":{"target_field":"Pine Tree"}}`)
	if err != nil {
		t.Fatalf("POST /api/gameplay/action failed: %v", err)
	}
	if res.(map[string]any)["ok"] != true || res.(map[string]any)["action"] != "plan_route" {
		t.Fatalf("unexpected gameplay action response: %+v", res)
	}

	// 9. GET & POST /api/updates/check
	res, err = srv.BridgeCall("/api/updates/check", "GET", "")
	if err != nil {
		t.Fatalf("GET /api/updates/check failed: %v", err)
	}
	updGet := res.(map[string]any)
	if updGet["ok"] != true || updGet["update_available"] != true || updGet["latest_version"] != "0.10.1-alpha" {
		t.Fatalf("unexpected GET update response: %+v", updGet)
	}
	res, err = srv.BridgeCall("/api/updates/check", "POST", `{"channel":"stable"}`)
	if err != nil {
		t.Fatalf("POST /api/updates/check failed: %v", err)
	}
	updPost := res.(map[string]any)
	if updPost["ok"] != true || updPost["channel"] != "stable" || updPost["update_available"] != false {
		t.Fatalf("unexpected POST update response: %+v", updPost)
	}
	if hub.Status().UpdateStatus["channel"] != "stable" {
		t.Fatalf("expected cached update_status in hub, got %+v", hub.Status().UpdateStatus)
	}

	// 10. GET /api/wikisync/status, GET/POST /api/ui/background, GET/POST /api/ui/sprites, GET /api/remote/status
	res, err = srv.BridgeCall("/api/wikisync/status", "GET", "")
	if err != nil || res.(map[string]any)["ok"] != true {
		t.Fatalf("GET /api/wikisync/status failed: res=%+v err=%v", res, err)
	}
	res, err = srv.BridgeCall("/api/ui/background", "POST", `{"data_uri":"data:image/jpeg;base64,/9j/4AAQ"}`)
	if err != nil {
		t.Fatalf("POST /api/ui/background failed: %v", err)
	}
	bgPost := res.(map[string]any)
	if bgPost["has_media"] != true || bgPost["mime"] != "image/jpeg" || bgPost["size"] != float64(6) || bgPost["data_uri"] != "data:image/jpeg;base64,/9j/4AAQ" {
		t.Fatalf("POST /api/ui/background unexpected response: %+v", bgPost)
	}
	res, err = srv.BridgeCall("/api/ui/background", "GET", "")
	if err != nil {
		t.Fatalf("GET /api/ui/background failed: %v", err)
	}
	bgGet := res.(map[string]any)
	if bgGet["has_media"] != true || bgGet["mime"] != "image/jpeg" || bgGet["size"] != float64(6) || bgGet["data_uri"] != "data:image/jpeg;base64,/9j/4AAQ" {
		t.Fatalf("GET /api/ui/background unexpected response: %+v", bgGet)
	}
	res, err = srv.BridgeCall("/api/ui/sprites", "GET", "")
	if err != nil || res.(map[string]any)["count"] != float64(0) {
		t.Fatalf("GET /api/ui/sprites initial failed: res=%+v err=%v", res, err)
	}
	res, err = srv.BridgeCall("/api/ui/sprites", "POST", `{"sprites":["data:image/png;base64,AQID","data:image/gif;base64,BAUG"]}`)
	if err != nil || res.(map[string]any)["count"] != float64(2) {
		t.Fatalf("POST /api/ui/sprites failed: res=%+v err=%v", res, err)
	}
	res, err = srv.BridgeCall("/api/ui/sprites", "GET", "")
	if err != nil || res.(map[string]any)["count"] != float64(2) {
		t.Fatalf("GET /api/ui/sprites after set failed: res=%+v err=%v", res, err)
	}
	res, err = srv.BridgeCall("/api/ui/sprites", "POST", `{"sprites":[]}`)
	if err != nil || res.(map[string]any)["count"] != float64(0) {
		t.Fatalf("POST /api/ui/sprites clear failed: res=%+v err=%v", res, err)
	}
	res, err = srv.BridgeCall("/api/remote/status", "GET", "")
	if err != nil || res.(map[string]any)["ok"] != true {
		t.Fatalf("GET /api/remote/status failed: res=%+v err=%v", res, err)
	}
	if _, err := srv.BridgeCall("/api/remote/toggle", "POST", `{"enabled":true,"bind_host":"127.0.0.1","port":8790}`); err == nil {
		t.Fatalf("expected remote/toggle to fail when local account is not configured")
	}

	// 11. GET/POST /api/diagnostics/run, POST /api/diagnostics/autofix, bundle, decode, and /api/ui/open-url
	res, err = srv.BridgeCall("/api/diagnostics/run", "GET", "")
	if err != nil {
		t.Fatalf("GET /api/diagnostics/run failed: %v", err)
	}
	if int(res.(map[string]any)["total_checks"].(float64)) != 12 {
		t.Fatalf("expected 12 checks from bridge diagnostics/run, got %+v", res)
	}
	res, err = srv.BridgeCall("/api/diagnostics/autofix", "POST", `{"fix_id":"fix_all"}`)
	if err != nil {
		t.Fatalf("POST /api/diagnostics/autofix failed: %v", err)
	}
	if res.(map[string]any)["ok"] != true {
		t.Fatalf("unexpected autofix response: %+v", res)
	}
	res, err = srv.BridgeCall("/api/diagnostics/bundle", "GET", "")
	if err != nil {
		t.Fatalf("GET /api/diagnostics/bundle failed: %v", err)
	}
	bundleMap := res.(map[string]any)
	codeStr, _ := bundleMap["code"].(string)
	issueURL, _ := bundleMap["github_issue_url"].(string)
	if bundleMap["ok"] != true || !strings.HasPrefix(codeStr, "PH-DIAG-v1-") || issueURL == "" {
		t.Fatalf("unexpected bridge bundle response: %+v", bundleMap)
	}
	decPayload, _ := json.Marshal(map[string]string{"code": codeStr})
	res, err = srv.BridgeCall("/api/diagnostics/decode", "POST", string(decPayload))
	if err != nil || res.(map[string]any)["ok"] != true {
		t.Fatalf("POST /api/diagnostics/decode failed: res=%+v err=%v", res, err)
	}
	origOpen := openBrowserFn
	defer func() { openBrowserFn = origOpen }()
	openBrowserFn = func(string) error { return nil }
	openPayload, _ := json.Marshal(map[string]string{"url": issueURL})
	res, err = srv.BridgeCall("/api/ui/open-url", "POST", string(openPayload))
	if err != nil || res.(map[string]any)["ok"] != true {
		t.Fatalf("POST /api/ui/open-url allowlisted failed: res=%+v err=%v", res, err)
	}
	if _, err := srv.BridgeCall("/api/ui/open-url", "POST", `{"url":"https://evil.example/"}`); err == nil {
		t.Fatalf("expected bridge /api/ui/open-url to reject disallowed URL")
	}

	// 12. /api/auth/* bridge routes
	res, err = srv.BridgeCall("/api/auth/status", "GET", "")
	if err != nil || res.(map[string]any)["configured"] != false {
		t.Fatalf("GET /api/auth/status failed: res=%+v err=%v", res, err)
	}
	if _, err := srv.BridgeCall("/api/auth/setup", "POST", `{"username":"BridgeUser","new_password":"BridgePassword1","lock_on_startup":false}`); err != nil {
		t.Fatalf("POST /api/auth/setup failed: %v", err)
	}
	if _, err := srv.BridgeCall("/api/auth/lock", "POST", ""); err != nil {
		t.Fatalf("POST /api/auth/lock failed: %v", err)
	}
	if _, err := srv.BridgeCall("/api/control", "POST", `{"action":"start"}`); err == nil || !strings.Contains(strings.ToLower(err.Error()), "locked") {
		t.Fatalf("expected locked error on bridge /api/control start, got %v", err)
	}
	if _, err := srv.BridgeCall("/api/ui/background", "POST", `{"data_uri":"data:image/png;base64,AQID"}`); err == nil || !strings.Contains(strings.ToLower(err.Error()), "locked") {
		t.Fatalf("expected locked error on bridge /api/ui/background POST, got %v", err)
	}
	if _, err := srv.BridgeCall("/api/ui/sprites", "POST", `{"sprites":["data:image/png;base64,AQID"]}`); err == nil || !strings.Contains(strings.ToLower(err.Error()), "locked") {
		t.Fatalf("expected locked error on bridge /api/ui/sprites POST, got %v", err)
	}
	if _, err := srv.BridgeCall("/api/auth/login", "POST", `{"username":"BridgeUser","password":"BridgePassword1"}`); err != nil {
		t.Fatalf("POST /api/auth/login failed: %v", err)
	}
	if _, err := srv.BridgeCall("/api/auth/toggle-startup-lock", "POST", `{"lock_on_startup":true}`); err != nil {
		t.Fatalf("POST /api/auth/toggle-startup-lock failed: %v", err)
	}
	if _, err := srv.BridgeCall("/api/auth/reset-local", "POST", `{"confirm_phrase":"RESET"}`); err != nil {
		t.Fatalf("POST /api/auth/reset-local failed: %v", err)
	}
}

func TestBridgeCallErrorsAndShutdown(t *testing.T) {
	srv, hub := newTestBridgeServer(t)

	badCases := []struct {
		name   string
		route  string
		method string
		body   string
		want   string
	}{
		{"invalid route", "/api/unknown", "GET", "", "unsupported bridge route"},
		{"ws route blocked", "/ws/vision", "GET", "", "unsupported bridge route"},
		{"absolute url blocked", "http://127.0.0.1/api/status", "GET", "", "invalid bridge route"},
		{"wrong method status", "/api/status", "POST", "", "not allowed"},
		{"wrong method control", "/api/control", "GET", "", "not allowed"},
		{"wrong method reset", "/api/config/reset", "GET", "", "not allowed"},
		{"wrong method gameplay", "/api/gameplay/action", "GET", "", "not allowed"},
		{"bad control action", "/api/control", "POST", `{"action":"nope"}`, "unsupported control action"},
		{"bad control json", "/api/control", "POST", `{bad`, "invalid control JSON"},
		{"missing overlay field", "/api/control", "POST", `{"action":"set_overlay"}`, "overlay_enabled"},
		{"invalid config json", "/api/config", "POST", `{bad`, ""},
		{"missing preset op", "/api/presets", "POST", `{"id":"blue_pine_meta"}`, "op is required"},
		{"delete builtin refused", "/api/presets", "POST", `{"op":"delete","id":"blue_pine_meta"}`, "built-in"},
		{"missing gameplay action", "/api/gameplay/action", "POST", `{"payload":{}}`, "action is required"},
	}
	for _, tc := range badCases {
		t.Run(tc.name, func(t *testing.T) {
			_, err := srv.BridgeCall(tc.route, tc.method, tc.body)
			if err == nil {
				t.Fatalf("expected error for %s, got nil", tc.name)
			}
			if tc.want != "" && !strings.Contains(err.Error(), tc.want) {
				t.Fatalf("expected error containing %q, got %q", tc.want, err.Error())
			}
		})
	}

	quitCh := make(chan struct{}, 1)
	hub.SetShutdownHandler(func() {
		select {
		case quitCh <- struct{}{}:
		default:
		}
	})
	res, err := srv.BridgeCall("/api/control", "POST", `{"action":"shutdown"}`)
	if err != nil {
		t.Fatalf("shutdown control failed: %v", err)
	}
	if res.(map[string]any)["state"] != "shutting_down" {
		t.Fatalf("unexpected shutdown response: %+v", res)
	}
	select {
	case <-quitCh:
	case <-time.After(time.Second):
		t.Fatalf("expected shutdown handler to be invoked")
	}
}
