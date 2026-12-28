// Projecthoney Desktop - In-Memory Bridge Unit Tests
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"encoding/json"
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
		}
	})
	return NewServer(hub, nil), hub
}

func TestBridgeCallAllRoutes(t *testing.T) {
	srv, hub := newTestBridgeServer(t)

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
	if winResp["found"] != true || winResp["hwnd"] != "0xABCD" {
		t.Fatalf("unexpected locate window response: %+v", winResp)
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
		{"bad control action", "/api/control", "POST", `{"action":"nope"}`, "unsupported control action"},
		{"bad control json", "/api/control", "POST", `{bad`, "invalid control JSON"},
		{"missing overlay field", "/api/control", "POST", `{"action":"set_overlay"}`, "overlay_enabled"},
		{"invalid config json", "/api/config", "POST", `{bad`, ""},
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
