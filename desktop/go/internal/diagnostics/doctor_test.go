// Projecthoney Desktop - Auto-Doctor Diagnostics Unit Tests
// MIT License - Copyright (c) 2026 ARX

package diagnostics

import (
	"testing"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/localauth"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/window"
)

func healthyInput() Input {
	return Input{
		Config:           config.Default(),
		ConfigPath:       "desktop/config.json",
		VisionConnected:  true,
		VisionBackend:    "onnx+opencv",
		VisionFPS:        29.8,
		ONNXLoaded:       true,
		LoadedModels:     []string{"yolov8n_bss.onnx"},
		OverlayActive:    true,
		EmergencyStopped: false,
		ShiftLockStuck:   false,
		VisionHealth: map[string]any{
			"onnx_loaded":      true,
			"capture_backend":  "window_direct",
			"frame_brightness": 95.4,
			"is_black_frame":   false,
			"resolution_ok":    true,
		},
		Window: window.WindowInfo{
			Found:       true,
			Title:       "Roblox",
			ClientW:     1366,
			ClientH:     768,
			DPI:         96,
			ScaleFactor: 1.0,
			IsFocused:   true,
		},
		AuthStatus: localauth.Status{Configured: false, Unlocked: true},
	}
}

func TestEvaluateHealthy12Of12(t *testing.T) {
	rep := Evaluate(healthyInput())
	if rep.TotalChecks != 12 {
		t.Fatalf("expected 12 checks, got %d", rep.TotalChecks)
	}
	if rep.ScorePassed != 12 || rep.OverallStatus != OverallHealthy {
		t.Fatalf("expected 12/12 healthy report, got %d/%d (%s): %+v", rep.ScorePassed, rep.TotalChecks, rep.OverallStatus, rep.Checks)
	}
	if rep.FixableCount != 0 {
		t.Fatalf("expected 0 fixable items on healthy setup, got %d", rep.FixableCount)
	}
}

func TestEvaluateBrokenAndApplyFixes(t *testing.T) {
	in := healthyInput()
	in.ONNXLoaded = false
	in.VisionHealth["onnx_loaded"] = false
	in.VisionHealth["is_black_frame"] = true
	in.Config.Vision.ModelPath = "wrong/model.onnx"
	in.Config.Vision.HybridCVFallback = false
	in.Config.Vision.OverlayEnabled = false
	in.Config.Vision.CaptureMode = "mss"
	in.Config.Automation.Pattern = "e_lol"
	in.Config.Automation.SeekDetectedTokens = false
	in.Config.Automation.MoveSpeed = 62.0
	in.Config.Automation.HasteCompensation = false
	in.Config.Automation.AutoSprinkler = false
	in.Config.Automation.MouseHoldGather = false
	in.Config.Safety.ShiftLockGuard = false
	in.Config.Safety.CloseMenusBeforeTravel = false
	in.Config.Safety.PauseOnFocusLoss = false
	in.EmergencyStopped = true
	in.Window.ClientW = 800
	in.Window.ClientH = 600

	rep := Evaluate(in)
	if rep.OverallStatus != OverallCritical {
		t.Fatalf("expected critical overall status, got %q", rep.OverallStatus)
	}
	if rep.FixableCount < 7 {
		t.Fatalf("expected >=7 auto-fixable checks, got %d", rep.FixableCount)
	}

	// Verify individual fixes work cleanly.
	cfg, _, clearEstop, err := ApplyAutoFix("fix_capture_mode", in.Config)
	if err != nil || cfg.Vision.CaptureMode != "window_direct" || clearEstop {
		t.Fatalf("fix_capture_mode failed: mode=%q clear=%v err=%v", cfg.Vision.CaptureMode, clearEstop, err)
	}
	cfg, _, clearEstop, err = ApplyAutoFix("clear_estop_latch", in.Config)
	if err != nil || !clearEstop {
		t.Fatalf("clear_estop_latch failed: clear=%v err=%v", clearEstop, err)
	}
	if _, _, _, err := ApplyAutoFix("no_such_fix", in.Config); err == nil {
		t.Fatalf("expected error on unknown fix_id")
	}

	// Apply fix_all and confirm config settings are restored to safe optimal values.
	fixed, msg, wantClear, err := ApplyAutoFix("fix_all", in.Config)
	if err != nil {
		t.Fatalf("fix_all failed: %v", err)
	}
	if !wantClear || msg == "" {
		t.Fatalf("expected clear=true and non-empty message, got clear=%v msg=%q", wantClear, msg)
	}
	if fixed.Vision.ModelPath != "models/yolov8n_bss.onnx" || !fixed.Vision.HybridCVFallback {
		t.Fatalf("fix_all did not restore model path/hybrid fallback: %+v", fixed.Vision)
	}
	if fixed.Vision.CaptureMode != "window_direct" || !fixed.Vision.OverlayEnabled {
		t.Fatalf("fix_all did not fix capture_mode/overlay: %+v", fixed.Vision)
	}
	if fixed.Automation.Pattern != "ai_gather" || !fixed.Automation.SeekDetectedTokens {
		t.Fatalf("fix_all did not enable ai_gather: %+v", fixed.Automation)
	}
	if fixed.Automation.MoveSpeed != 28.0 || !fixed.Automation.HasteCompensation {
		t.Fatalf("fix_all did not fix movespeed/haste: %+v", fixed.Automation)
	}
	if !fixed.Automation.AutoSprinkler || !fixed.Automation.MouseHoldGather {
		t.Fatalf("fix_all did not fix sprinkler/dipper: %+v", fixed.Automation)
	}
	if !fixed.Safety.ShiftLockGuard || !fixed.Safety.CloseMenusBeforeTravel || !fixed.Safety.PauseOnFocusLoss {
		t.Fatalf("fix_all did not fix safety guards: %+v", fixed.Safety)
	}

	// Re-evaluate with fixed config + healthy runtime -> back to 12/12 healthy!
	in.Config = fixed
	in.ONNXLoaded = true
	in.VisionHealth["onnx_loaded"] = true
	in.VisionHealth["is_black_frame"] = false
	in.EmergencyStopped = false
	in.Window.ClientW = 1366
	in.Window.ClientH = 768
	after := Evaluate(in)
	if after.ScorePassed != 12 || after.OverallStatus != OverallHealthy {
		t.Fatalf("expected 12/12 after fix_all, got %d/%d (%s): %+v", after.ScorePassed, after.TotalChecks, after.OverallStatus, after.Checks)
	}
}
