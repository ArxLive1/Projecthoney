// Projecthoney Desktop - IPC Hub Unit Tests
// MIT License - Copyright (c) 2026 ARX

package ipc

import (
	"path/filepath"
	"testing"
	"time"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/input"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/window"
)

func TestHubFocusLossEmergencyStopAndConfig(t *testing.T) {
	cfgPath := filepath.Join(t.TempDir(), "config.json")
	cfg := config.Default()
	cfg.Vision.CaptureSource = "synthetic"
	backend := input.NewBackend()
	ctrl := input.NewController(backend, cfg)
	hub := NewHub(cfg, cfgPath, ctrl)
	hub.SetWindowLocator(func(_, _ []string) window.WindowInfo {
		return window.WindowInfo{
			Found:       true,
			HWND:        "0x1234",
			Title:       "Roblox",
			ProcessName: "RobloxPlayerBeta.exe",
			ClientW:     1280,
			ClientH:     720,
			DPI:         144,
			ScaleFactor: 1.5,
			IsFocused:   true,
		}
	})

	// Simulate starting while focus override is false -> must immediately pause_focus_loss.
	hub.SimulateFocus(false)
	st := hub.StartOrResume()
	if st.State != StatePausedFocusLoss {
		t.Fatalf("expected %s when starting unfocused, got %q", StatePausedFocusLoss, st.State)
	}

	// Focus restored -> start transitions to running.
	hub.SimulateFocus(true)
	st = hub.StartOrResume()
	if st.State != StateRunning {
		t.Fatalf("expected %s, got %q", StateRunning, st.State)
	}

	// Hold virtual key & mouse, then simulate focus loss -> must auto-pause & release all.
	_ = backend.KeyDown("W")
	_ = backend.MouseDown("left")
	st = hub.SimulateFocus(false)
	if st.State != StatePausedFocusLoss {
		t.Fatalf("expected auto-pause on focus loss, got %q", st.State)
	}
	if len(st.Input.HeldKeys) != 0 || st.Input.MouseDown {
		t.Fatalf("expected all inputs released on focus loss, got %+v", st.Input)
	}

	// Resume, hold inputs again, trigger F3 emergency stop.
	hub.SimulateFocus(true)
	hub.StartOrResume()
	_ = backend.KeyDown("A")
	_ = backend.MouseDown("left")
	st = hub.EmergencyStop("F3 pressed")
	if !st.EmergencyStopped || st.State != StateEmergencyStopped {
		t.Fatalf("expected emergency_stopped latch, got %+v", st)
	}
	if len(st.Input.HeldKeys) != 0 || st.Input.MouseDown {
		t.Fatalf("expected zero held inputs on emergency stop, got %+v", st.Input)
	}

	// TogglePause must NOT clear emergency stop latch.
	st = hub.TogglePause()
	if !st.EmergencyStopped || st.State != StateEmergencyStopped {
		t.Fatalf("toggle_pause must not bypass emergency_stopped latch, got %+v", st)
	}

	// Config update persists atomically to disk.
	updated := hub.Config()
	updated.Vision.ConfidenceThreshold = 0.55
	if _, err := hub.UpdateConfig(updated); err != nil {
		t.Fatalf("UpdateConfig failed: %v", err)
	}
	reloaded, err := config.Load(cfgPath)
	if err != nil {
		t.Fatalf("reload config failed: %v", err)
	}
	if reloaded.Vision.ConfidenceThreshold != 0.55 {
		t.Fatalf("expected persisted confidence 0.55, got %v", reloaded.Vision.ConfidenceThreshold)
	}
}

func TestHubVisionMessageHandlingAndPriority(t *testing.T) {
	hub := NewHub(config.Default(), "", nil)
	hub.handleVisionMessage([]byte(`{"type":"vision_hello","version":"1.0.0","backend":"hybrid_cv","onnx_loaded":false,"loaded_models":[],"opencv_version":"4.10.0","overlay_supported":false}`))
	hub.handleVisionMessage([]byte(`{"type":"detections","seq":42,"ts_ms":1000,"fps":29.5,"inference_ms":4.2,"backend":"hybrid_cv","overlay_active":true,"window":{"found":true,"hwnd":"0x10","title":"Roblox","client_w":640,"client_h":360,"dpi":120,"scale_factor":1.25,"is_focused":true},"objects":[{"label":"pollen_bubble","confidence":0.95,"nx":0.2,"ny":0.2,"nw":0.05,"nh":0.05,"region":"field_play_area","source":"hsv"},{"label":"token_link","confidence":0.60,"nx":0.8,"ny":0.4,"nw":0.05,"nh":0.05,"region":"field_play_area","source":"hsv"}]}`))

	st := hub.Status()
	if !st.VisionConnected || st.FrameSeq != 42 || st.VisionBackend != "hybrid_cv" || !st.OverlayActive {
		t.Fatalf("unexpected vision telemetry: %+v", st)
	}
	if st.Window.DPI != 120 || st.Window.ScaleFactor != 1.25 {
		t.Fatalf("expected merged window DPI 120/1.25, got %+v", st.Window)
	}
	if len(st.Detections) != 2 {
		t.Fatalf("expected 2 detections, got %d", len(st.Detections))
	}
	// Highest priority target (token_link) should be queued in input controller.
	if st.Input.QueueDepth == 0 {
		t.Fatalf("expected priority target queued in input controller")
	}
	_ = time.Now()
}

func TestPickPriorityTargetOrdering(t *testing.T) {
	objs := []Detection{
		{Label: "pollen_bubble", Confidence: 0.99},
		{Label: "rare_drop", Confidence: 0.50},
		{Label: "token_link", Confidence: 0.45},
	}
	got := pickPriorityTarget(objs, []string{"token_link", "rare_drop", "pollen_bubble"})
	if got == nil || got.Label != "token_link" {
		t.Fatalf("expected token_link, got %+v", got)
	}
}
