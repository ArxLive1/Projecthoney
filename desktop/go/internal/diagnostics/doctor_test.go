// Projecthoney Desktop - Auto-Doctor Diagnostics Unit Tests
// MIT License - Copyright (c) 2026 ARX

package diagnostics

import (
	"bytes"
	"compress/zlib"
	"encoding/base64"
	"encoding/json"
	"strings"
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

func TestBuildAndDecodeTroubleshootBundle(t *testing.T) {
	in := healthyInput()
	in.ConfigPath = `C:\Users\alice\AppData\Roaming\Projecthoney\config.json`
	in.AuthStatus = localauth.Status{Configured: true, Unlocked: true, Username: "p", StoragePath: `C:\Users\alice\local.json`}
	in.VisionHealth["debug_path"] = `/home/alice/open-revolution-macro/models/yolov8n_bss.onnx`
	in.EmergencyStopped = true

	logs := make([]string, 0, 20)
	for i := 0; i < 20; i++ {
		logs = append(logs, `log line from C:\Users\alice\secret and /home/alice/work`)
	}
	stats := map[string]any{
		"held_keys":          []string{"W", "D"},
		"mouse_down":         true,
		"active_step":        "ai_seek:pollen_bubble",
		"macro_phase":        "gathering",
		"player_zone":        "pine_tree",
		"sprinkler_placed":   true,
		"sprinkler_detected": true,
		"bag_fill_pct":       54.2,
	}

	bundle, err := BuildTroubleshootBundle(in, "running", `started from C:\Users\alice\run`, stats, logs)
	if err != nil {
		t.Fatalf("BuildTroubleshootBundle failed: %v", err)
	}
	if !strings.HasPrefix(bundle.Code, TroubleshootCodePrefix) {
		t.Fatalf("expected code prefix %q, got %q", TroubleshootCodePrefix, bundle.Code[:min(20, len(bundle.Code))])
	}
	if !strings.HasPrefix(bundle.GitHubIssueURL, "https://github.com/ArxLive1/Projecthoney/issues/new?") {
		t.Fatalf("unexpected GitHubIssueURL: %q", bundle.GitHubIssueURL)
	}
	if len(bundle.GitHubIssueURL) > maxIssueURLLength {
		t.Fatalf("GitHubIssueURL length %d exceeded limit %d", len(bundle.GitHubIssueURL), maxIssueURLLength)
	}

	// Verify zero leaked home paths across code, payload, summary, and URL.
	decoded, err := DecodeTroubleshootCode(bundle.Code)
	if err != nil {
		t.Fatalf("DecodeTroubleshootCode round-trip failed: %v", err)
	}
	rawDecoded, _ := json.Marshal(decoded)
	for _, field := range []string{string(rawDecoded), bundle.PlainSummary, bundle.GitHubIssueURL} {
		if strings.Contains(strings.ToLower(field), `users\alice`) || strings.Contains(strings.ToLower(field), `/home/alice`) {
			t.Fatalf("PII home path leaked in bundle output: %q", field)
		}
	}
	if decoded["schema"] != "ph-diag-v1" || decoded["version"] != config.DefaultVersion {
		t.Fatalf("unexpected decoded schema/version: %+v", decoded)
	}
	recentLogs, ok := decoded["recent_logs"].([]any)
	if !ok || len(recentLogs) != 15 {
		t.Fatalf("expected 15 sanitized recent logs, got %T len=%d", decoded["recent_logs"], len(recentLogs))
	}
	for _, item := range recentLogs {
		s := item.(string)
		if !strings.Contains(s, `%USERPROFILE%`) || !strings.Contains(s, `$HOME`) {
			t.Fatalf("expected redacted placeholders in log %q", s)
		}
	}

	// Verify negative decoder cases (invalid prefix, corrupt base64, truncated zlib, zip-bomb > 256 KiB).
	if _, err := DecodeTroubleshootCode("WRONG-PREFIX-abc"); err == nil {
		t.Fatalf("expected invalid prefix rejected")
	}
	if _, err := DecodeTroubleshootCode(TroubleshootCodePrefix + "!!!invalid!!!"); err == nil {
		t.Fatalf("expected corrupt base64 rejected")
	}
	if _, err := DecodeTroubleshootCode(TroubleshootCodePrefix + bundle.Code[len(TroubleshootCodePrefix):len(TroubleshootCodePrefix)+6]); err == nil {
		t.Fatalf("expected truncated zlib rejected")
	}
	var bomb bytes.Buffer
	zw, _ := zlib.NewWriterLevel(&bomb, zlib.BestCompression)
	_, _ = zw.Write(bytes.Repeat([]byte("A"), maxDecodedBundleBytes+1024))
	_ = zw.Close()
	bombCode := TroubleshootCodePrefix + base64.RawURLEncoding.EncodeToString(bomb.Bytes())
	if _, err := DecodeTroubleshootCode(bombCode); err == nil {
		t.Fatalf("expected oversized decompressed payload rejected")
	}
}

func TestDetectAndFixKeybindConflicts(t *testing.T) {
	def := config.Default().Keybinds
	if got := DetectKeybindConflicts(def); len(got) != 0 {
		t.Fatalf("expected 0 conflicts on default keybinds, got %v", got)
	}

	in := healthyInput()
	in.Config.Keybinds.TogglePause = "w" // case-insensitive collision with MoveForward ("W")
	conflicts := DetectKeybindConflicts(in.Config.Keybinds)
	if len(conflicts) != 1 || !strings.Contains(conflicts[0], "Toggle Pause") || !strings.Contains(conflicts[0], "Move Forward") {
		t.Fatalf("unexpected conflicts: %v", conflicts)
	}

	rep := Evaluate(in)
	if rep.TotalChecks != 12 {
		t.Fatalf("expected 12 total checks, got %d", rep.TotalChecks)
	}
	found := false
	for _, ch := range rep.Checks {
		if ch.ID == "focus_safety" {
			found = true
			if ch.Status != StatusWarn || ch.FixID != "fix_keybind_conflicts" || !ch.CanAutoFix {
				t.Fatalf("expected focus_safety warn with fix_keybind_conflicts, got %+v", ch)
			}
		}
	}
	if !found {
		t.Fatalf("missing focus_safety check")
	}

	fixed, _, clearEstop, err := ApplyAutoFix("fix_keybind_conflicts", in.Config)
	if err != nil || clearEstop {
		t.Fatalf("fix_keybind_conflicts failed: clear=%v err=%v", clearEstop, err)
	}
	if rem := DetectKeybindConflicts(fixed.Keybinds); len(rem) != 0 {
		t.Fatalf("expected 0 conflicts after fix_keybind_conflicts, got %v", rem)
	}

	// fix_all also clears duplicate keybinds.
	fixedAll, _, _, err := ApplyAutoFix("fix_all", in.Config)
	if err != nil {
		t.Fatalf("fix_all failed: %v", err)
	}
	if rem := DetectKeybindConflicts(fixedAll.Keybinds); len(rem) != 0 {
		t.Fatalf("expected 0 conflicts after fix_all, got %v", rem)
	}
}
