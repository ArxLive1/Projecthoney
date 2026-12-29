// Projecthoney Desktop - 12-Check Beginner Auto-Doctor & Auto-Fix Engine
// MIT License - Copyright (c) 2026 ARX

package diagnostics

import (
	"fmt"
	"strings"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/localauth"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/window"
)

const (
	StatusPass = "pass"
	StatusWarn = "warn"
	StatusFail = "fail"

	OverallHealthy   = "healthy"
	OverallAttention = "attention"
	OverallCritical  = "critical"

	defaultModelPath = "models/yolov8n_bss.onnx"
)

// Input supplies configuration and live runtime facts evaluated by Evaluate.
type Input struct {
	Config           config.Config
	ConfigPath       string
	VisionConnected  bool
	VisionBackend    string
	VisionFPS        float64
	ONNXLoaded       bool
	LoadedModels     []string
	OverlayActive    bool
	EmergencyStopped bool
	ShiftLockStuck   bool
	VisionHealth     map[string]any
	Window           window.WindowInfo
	AuthStatus       localauth.Status
}

// CheckItem is one plain-English diagnostic card shown in the Auto-Troubleshooter.
type CheckItem struct {
	ID         string `json:"id"`
	Title      string `json:"title"`
	Status     string `json:"status"`
	Summary    string `json:"summary"`
	Detail     string `json:"detail"`
	HowToFix   string `json:"how_to_fix"`
	CanAutoFix bool   `json:"can_auto_fix"`
	FixID      string `json:"fix_id,omitempty"`
}

// Report aggregates all 12 diagnostic checks and plain-English summary guidance.
type Report struct {
	OverallStatus       string      `json:"overall_status"`
	ScorePassed         int         `json:"score_passed"`
	TotalChecks         int         `json:"total_checks"`
	SummaryPlainEnglish string      `json:"summary_plain_english"`
	FixableCount        int         `json:"fixable_count"`
	Checks              []CheckItem `json:"checks"`
}

func mapBool(m map[string]any, key string) (bool, bool) {
	if m == nil {
		return false, false
	}
	v, ok := m[key]
	if !ok {
		return false, false
	}
	b, ok := v.(bool)
	return b, ok
}

func mapString(m map[string]any, key string) string {
	if m == nil {
		return ""
	}
	s, _ := m[key].(string)
	return strings.TrimSpace(s)
}

func mapFloat(m map[string]any, key string) (float64, bool) {
	if m == nil {
		return 0, false
	}
	switch v := m[key].(type) {
	case float64:
		return v, true
	case int:
		return float64(v), true
	default:
		return 0, false
	}
}

// Evaluate runs all 12 beginner-friendly health checks and produces a Report.
func Evaluate(in Input) Report {
	cfg := in.Config
	checks := make([]CheckItem, 0, 12)

	// 1. vision_worker
	if in.VisionConnected {
		backend := strings.TrimSpace(in.VisionBackend)
		if backend == "" {
			backend = "connected"
		}
		checks = append(checks, CheckItem{
			ID:      "vision_worker",
			Title:   "Vision Worker Connection",
			Status:  StatusPass,
			Summary: "The AI vision worker is running and talking to the desktop app.",
			Detail:  fmt.Sprintf("Backend: %s | %.1f FPS", backend, in.VisionFPS),
		})
	} else {
		checks = append(checks, CheckItem{
			ID:       "vision_worker",
			Title:    "Vision Worker Connection",
			Status:   StatusFail,
			Summary:  "The vision worker is not connected yet, so the macro cannot see tokens.",
			Detail:   "Waiting for projecthoney-vision to attach over the private pipe.",
			HowToFix: "Wait a few seconds after launch, or restart Projecthoney Desktop from the extracted folder so both executables sit side by side.",
		})
	}

	// 2. onnx_model
	onnxLoaded := in.ONNXLoaded
	if v, ok := mapBool(in.VisionHealth, "onnx_loaded"); ok && v {
		onnxLoaded = true
	}
	hasDefaultModelPath := strings.TrimSpace(cfg.Vision.ModelPath) == defaultModelPath
	if onnxLoaded && cfg.Vision.HybridCVFallback {
		modelsText := defaultModelPath
		if len(in.LoadedModels) > 0 {
			modelsText = strings.Join(in.LoadedModels, ", ")
		}
		checks = append(checks, CheckItem{
			ID:      "onnx_model",
			Title:   "Bundled ONNX Token Model",
			Status:  StatusPass,
			Summary: "Neural token detection and OpenCV color fusion are both active.",
			Detail:  fmt.Sprintf("Loaded: %s", modelsText),
		})
	} else if onnxLoaded {
		checks = append(checks, CheckItem{
			ID:         "onnx_model",
			Title:      "Bundled ONNX Token Model",
			Status:     StatusWarn,
			Summary:    "ONNX is loaded, but OpenCV hybrid fallback is turned off.",
			Detail:     fmt.Sprintf("Model path: %s", cfg.Vision.ModelPath),
			HowToFix:   "Click Auto-Fix to enable hybrid OpenCV fusion alongside yolov8n_bss.onnx.",
			CanAutoFix: true,
			FixID:      "fix_model_path",
		})
	} else if !hasDefaultModelPath || !cfg.Vision.HybridCVFallback {
		checks = append(checks, CheckItem{
			ID:         "onnx_model",
			Title:      "Bundled ONNX Token Model",
			Status:     StatusFail,
			Summary:    "Your model path does not point to the bundled yolov8n_bss.onnx file.",
			Detail:     fmt.Sprintf("Current path: %q | Hybrid fallback: %v", cfg.Vision.ModelPath, cfg.Vision.HybridCVFallback),
			HowToFix:   "Click Auto-Fix to restore models/yolov8n_bss.onnx and enable OpenCV fusion.",
			CanAutoFix: true,
			FixID:      "fix_model_path",
		})
	} else {
		checks = append(checks, CheckItem{
			ID:       "onnx_model",
			Title:    "Bundled ONNX Token Model",
			Status:   StatusWarn,
			Summary:  "Model path is set correctly, waiting for ONNX runtime to report ready.",
			Detail:   fmt.Sprintf("Configured path: %s", cfg.Vision.ModelPath),
			HowToFix: "Confirm the models/ folder sits next to Projecthoney-Desktop.exe and wait for the vision worker to load.",
		})
	}

	// 3. roblox_window
	if in.Window.Found {
		focusNote := "focused"
		if !in.Window.IsFocused {
			focusNote = "in background"
		}
		checks = append(checks, CheckItem{
			ID:      "roblox_window",
			Title:   "Roblox Window Detection",
			Status:  StatusPass,
			Summary: "Roblox client window was found and tracked automatically.",
			Detail:  fmt.Sprintf("%s (%dx%d, %s)", in.Window.Title, in.Window.ClientW, in.Window.ClientH, focusNote),
		})
	} else if strings.EqualFold(cfg.Vision.CaptureSource, "synthetic") {
		checks = append(checks, CheckItem{
			ID:       "roblox_window",
			Title:    "Roblox Window Detection",
			Status:   StatusWarn,
			Summary:  "Synthetic test source is active without a live Roblox window.",
			Detail:   "Capture source: synthetic",
			HowToFix: "Switch Capture Source back to roblox in Vision & AI when you are ready to gather in-game.",
		})
	} else {
		checks = append(checks, CheckItem{
			ID:       "roblox_window",
			Title:    "Roblox Window Detection",
			Status:   StatusFail,
			Summary:  "No open Roblox window was detected right now.",
			Detail:   "Open Bee Swarm Simulator inside Roblox (desktop player, not minimized).",
			HowToFix: "Launch Roblox, join Bee Swarm Simulator, keep the window visible (not minimized), then run this check again.",
		})
	}

	// 4. screen_resolution
	cw, ch := in.Window.ClientW, in.Window.ClientH
	if in.Window.Found && cw > 0 && ch > 0 {
		switch {
		case cw >= 1366 && ch >= 768:
			checks = append(checks, CheckItem{
				ID:      "screen_resolution",
				Title:   "Screen Size & Scaling",
				Status:  StatusPass,
				Summary: "Window size is spacious and works cleanly with HUD & token detection.",
				Detail:  fmt.Sprintf("Client area: %dx%d (DPI %d, %.0f%%)", cw, ch, in.Window.DPI, in.Window.ScaleFactor*100),
			})
		case cw >= 1280 && ch >= 700:
			checks = append(checks, CheckItem{
				ID:       "screen_resolution",
				Title:    "Screen Size & Scaling",
				Status:   StatusWarn,
				Summary:  "Window works, though it is slightly smaller than 1366x768.",
				Detail:   fmt.Sprintf("Client area: %dx%d (DPI %d, %.0f%%)", cw, ch, in.Window.DPI, in.Window.ScaleFactor*100),
				HowToFix: "Maximize Roblox or set Windows Display Scale to 100% if top bars look cramped.",
			})
		default:
			checks = append(checks, CheckItem{
				ID:       "screen_resolution",
				Title:    "Screen Size & Scaling",
				Status:   StatusFail,
				Summary:  "Your Roblox window is too small for reliable HUD and token reading.",
				Detail:   fmt.Sprintf("Client area: %dx%d (minimum recommended: 1280x700)", cw, ch),
				HowToFix: "Maximize Roblox or raise screen resolution to at least 1366x768 with Windows scaling at 100%-125%.",
			})
		}
	} else if resOK, has := mapBool(in.VisionHealth, "resolution_ok"); has && !resOK {
		label := mapString(in.VisionHealth, "resolution_label")
		if label == "" {
			label = "below 1280x700"
		}
		checks = append(checks, CheckItem{
			ID:       "screen_resolution",
			Title:    "Screen Size & Scaling",
			Status:   StatusFail,
			Summary:  "Captured frame resolution is too small for accurate detection.",
			Detail:   label,
			HowToFix: "Maximize Roblox to at least 1280x700 (1366x768 or 1920x1080 recommended).",
		})
	} else {
		checks = append(checks, CheckItem{
			ID:       "screen_resolution",
			Title:    "Screen Size & Scaling",
			Status:   StatusWarn,
			Summary:  "Waiting for Roblox window dimensions before checking scaling.",
			Detail:   "Minimum recommended client area: 1280x700 (1366x768 ideal).",
			HowToFix: "Open Roblox (not minimized) and re-run the check.",
		})
	}

	// 5. capture_health
	isBlack, hasBlack := mapBool(in.VisionHealth, "is_black_frame")
	capBackend := mapString(in.VisionHealth, "capture_backend")
	if capBackend == "" {
		capBackend = cfg.Vision.CaptureMode
	}
	brightness, hasBright := mapFloat(in.VisionHealth, "frame_brightness")
	if hasBlack && isBlack {
		checks = append(checks, CheckItem{
			ID:         "capture_health",
			Title:      "Screen Capture Brightness",
			Status:     StatusFail,
			Summary:    "The captured frame looks completely black, so the AI cannot see tokens.",
			Detail:     fmt.Sprintf("Backend: %s | Brightness: %.1f", capBackend, brightness),
			HowToFix:   "Click Auto-Fix to switch Capture Mode to window_direct (PrintWindow direct capture fixes black Roblox frames).",
			CanAutoFix: true,
			FixID:      "fix_capture_mode",
		})
	} else if in.VisionConnected && in.VisionFPS <= 0 {
		checks = append(checks, CheckItem{
			ID:       "capture_health",
			Title:    "Screen Capture Brightness",
			Status:   StatusWarn,
			Summary:  "Vision worker is connected, but no frames have been measured yet.",
			Detail:   fmt.Sprintf("Capture mode: %s", cfg.Vision.CaptureMode),
			HowToFix: "If FPS stays at 0, switch Capture Mode to window_direct in Vision & AI.",
		})
	} else {
		detail := fmt.Sprintf("Mode: %s", capBackend)
		if hasBright {
			detail = fmt.Sprintf("Mode: %s | Brightness: %.1f", capBackend, brightness)
		}
		checks = append(checks, CheckItem{
			ID:      "capture_health",
			Title:   "Screen Capture Brightness",
			Status:  StatusPass,
			Summary: "Screen capture is healthy with no black-frame issue detected.",
			Detail:  detail,
		})
	}

	// 6. ai_gather_mode
	if strings.EqualFold(cfg.Automation.Pattern, "ai_gather") && cfg.Automation.SeekDetectedTokens {
		checks = append(checks, CheckItem{
			ID:      "ai_gather_mode",
			Title:   "AI Token Gathering Mode",
			Status:  StatusPass,
			Summary: "Smart token-to-token AI gathering is enabled instead of plain blind WASD.",
			Detail:  fmt.Sprintf("Pattern: ai_gather | Hive mode: %s", cfg.Automation.HiveColor),
		})
	} else {
		checks = append(checks, CheckItem{
			ID:         "ai_gather_mode",
			Title:      "AI Token Gathering Mode",
			Status:     StatusFail,
			Summary:    "The macro is set to a classic blind pattern or token seeking is turned off.",
			Detail:     fmt.Sprintf("Pattern: %s | Seek tokens: %v", cfg.Automation.Pattern, cfg.Automation.SeekDetectedTokens),
			HowToFix:   "Click Auto-Fix to switch Pattern to ai_gather and turn ON Seek Detected Tokens.",
			CanAutoFix: true,
			FixID:      "enable_ai_gather",
		})
	}

	// 7. token_overlay
	if cfg.Vision.OverlayEnabled {
		detail := "Overlay enabled (press F2 anytime to hide/show)."
		if in.OverlayActive {
			detail = "Overlay active on screen (press F2 anytime to hide/show)."
		}
		checks = append(checks, CheckItem{
			ID:      "token_overlay",
			Title:   "Live Token Overlay (F2)",
			Status:  StatusPass,
			Summary: "The transparent Win32 box overlay is turned ON so you can see what the AI sees.",
			Detail:  detail,
		})
	} else {
		checks = append(checks, CheckItem{
			ID:         "token_overlay",
			Title:      "Live Token Overlay (F2)",
			Status:     StatusWarn,
			Summary:    "The live token overlay is currently turned OFF, so boxes will be hidden.",
			Detail:     "Toggle key: F2",
			HowToFix:   "Click Auto-Fix (or press F2) to turn the live token overlay back ON.",
			CanAutoFix: true,
			FixID:      "enable_overlay",
		})
	}

	// 8. movespeed_haste
	if cfg.Automation.MoveSpeed >= 20 && cfg.Automation.MoveSpeed <= 45 && cfg.Automation.HasteCompensation {
		checks = append(checks, CheckItem{
			ID:      "movespeed_haste",
			Title:   "Movespeed & Haste Scaling",
			Status:  StatusPass,
			Summary: "Movement speed and haste scaling are tuned for clean Bee Swarm stepping.",
			Detail:  fmt.Sprintf("MoveSpeed: %.1f | Haste compensation: ON", cfg.Automation.MoveSpeed),
		})
	} else {
		checks = append(checks, CheckItem{
			ID:         "movespeed_haste",
			Title:      "Movespeed & Haste Scaling",
			Status:     StatusWarn,
			Summary:    "Movespeed looks unusual or haste compensation is OFF, which can overshoot tokens.",
			Detail:     fmt.Sprintf("MoveSpeed: %.1f (recommended 20-45) | Haste compensation: %v", cfg.Automation.MoveSpeed, cfg.Automation.HasteCompensation),
			HowToFix:   "Click Auto-Fix to enable Haste Compensation and keep MoveSpeed inside 20-45.",
			CanAutoFix: true,
			FixID:      "fix_movespeed_haste",
		})
	}

	// 9. sprinkler_dipper
	if cfg.Automation.AutoSprinkler && cfg.Automation.MouseHoldGather {
		checks = append(checks, CheckItem{
			ID:      "sprinkler_dipper",
			Title:   "Sprinkler & Dipper Auto-Gather",
			Status:  StatusPass,
			Summary: "Auto-sprinkler placement and left-click dipper swing are both enabled.",
			Detail:  fmt.Sprintf("Sprinkler slot: %d | Mouse hold gather: ON", cfg.Automation.SprinklerSlot),
		})
	} else {
		checks = append(checks, CheckItem{
			ID:         "sprinkler_dipper",
			Title:      "Sprinkler & Dipper Auto-Gather",
			Status:     StatusWarn,
			Summary:    "Auto-sprinkler or dipper left-click hold is turned off.",
			Detail:     fmt.Sprintf("Auto-sprinkler: %v (slot %d) | Dipper hold: %v", cfg.Automation.AutoSprinkler, cfg.Automation.SprinklerSlot, cfg.Automation.MouseHoldGather),
			HowToFix:   "Click Auto-Fix to enable automatic sprinkler placement and dipper swinging.",
			CanAutoFix: true,
			FixID:      "enable_sprinkler_dipper",
		})
	}

	// 10. ui_shift_menu
	if cfg.Safety.ShiftLockGuard && cfg.Safety.CloseMenusBeforeTravel && !in.ShiftLockStuck {
		checks = append(checks, CheckItem{
			ID:      "ui_shift_menu",
			Title:   "Shift-Lock & Menu Guard",
			Status:  StatusPass,
			Summary: "UI safety guards are ON to avoid stray camera spins and open menu blocks.",
			Detail:  "Shift-lock guard: ON | Close menus before travel: ON",
		})
	} else {
		detail := fmt.Sprintf("Shift-lock guard: %v | Close menus: %v", cfg.Safety.ShiftLockGuard, cfg.Safety.CloseMenusBeforeTravel)
		if in.ShiftLockStuck {
			detail += " | Shift-lock reported stuck"
		}
		checks = append(checks, CheckItem{
			ID:         "ui_shift_menu",
			Title:      "Shift-Lock & Menu Guard",
			Status:     StatusWarn,
			Summary:    "A shift-lock or menu safety guard needs attention before gathering.",
			Detail:     detail,
			HowToFix:   "Click Auto-Fix to enable both UI guards, and press Shift inside Roblox if shift-lock is active.",
			CanAutoFix: true,
			FixID:      "enable_ui_guards",
		})
	}

	// 11. focus_safety
	if in.EmergencyStopped {
		checks = append(checks, CheckItem{
			ID:         "focus_safety",
			Title:      "Focus & Emergency Stop Safety",
			Status:     StatusFail,
			Summary:    "Emergency Stop (F3) latch is currently active, so movement is blocked.",
			Detail:     "All held keys and mouse clicks are safely released.",
			HowToFix:   "Click Auto-Fix (or Start/Resume) once you are ready to clear the F3 latch.",
			CanAutoFix: true,
			FixID:      "clear_estop_latch",
		})
	} else if !cfg.Safety.PauseOnFocusLoss {
		checks = append(checks, CheckItem{
			ID:         "focus_safety",
			Title:      "Focus & Emergency Stop Safety",
			Status:     StatusWarn,
			Summary:    "Pause on Focus Loss is OFF, so keys could keep running if you Alt-Tab.",
			Detail:     "Emergency Stop key: " + cfg.Keybinds.EmergencyStop,
			HowToFix:   "Click Auto-Fix to turn Pause on Focus Loss back ON for safety.",
			CanAutoFix: true,
			FixID:      "enable_focus_guard",
		})
	} else {
		checks = append(checks, CheckItem{
			ID:      "focus_safety",
			Title:   "Focus & Emergency Stop Safety",
			Status:  StatusPass,
			Summary: "Safety lock is armed: F3 stops everything instantly and Alt-Tab auto-pauses.",
			Detail:  fmt.Sprintf("Pause on focus loss: ON | E-Stop key: %s", cfg.Keybinds.EmergencyStop),
		})
	}

	// 12. local_storage_auth
	cfgPath := strings.TrimSpace(in.ConfigPath)
	if cfgPath == "" {
		cfgPath = "in-memory"
	}
	switch {
	case in.AuthStatus.Configured && !in.AuthStatus.Unlocked:
		checks = append(checks, CheckItem{
			ID:       "local_storage_auth",
			Title:    "Local Storage & Account Lock",
			Status:   StatusWarn,
			Summary:  "Your on-device local account lock is active and currently locked.",
			Detail:   fmt.Sprintf("User: %s | Storage: %s", in.AuthStatus.Username, in.AuthStatus.StoragePath),
			HowToFix: "Unlock with your local password to change settings or run Auto-Fix (F3 always works).",
		})
	case in.AuthStatus.Configured && in.AuthStatus.Unlocked:
		checks = append(checks, CheckItem{
			ID:      "local_storage_auth",
			Title:   "Local Storage & Account Lock",
			Status:  StatusPass,
			Summary: "On-device local account lock is configured and currently unlocked.",
			Detail:  fmt.Sprintf("User: %s | Config: %s", in.AuthStatus.Username, cfgPath),
		})
	default:
		checks = append(checks, CheckItem{
			ID:      "local_storage_auth",
			Title:   "Local Storage & Account Lock",
			Status:  StatusPass,
			Summary: "Config storage is ready; optional local password lock is stored only on this PC.",
			Detail:  fmt.Sprintf("Config: %s", cfgPath),
		})
	}

	passed := 0
	warns := 0
	fails := 0
	fixable := 0
	for _, chItem := range checks {
		switch chItem.Status {
		case StatusPass:
			passed++
		case StatusWarn:
			warns++
		case StatusFail:
			fails++
		}
		if chItem.CanAutoFix && chItem.Status != StatusPass {
			fixable++
		}
	}

	overall := OverallHealthy
	summary := fmt.Sprintf("All %d checks look healthy — ready for AI token gathering.", len(checks))
	if fails > 0 {
		overall = OverallCritical
		summary = fmt.Sprintf("%d issue(s) need attention and %d warning(s) found. %d fix(es) can be applied in 1 click.", fails, warns, fixable)
	} else if warns > 0 {
		overall = OverallAttention
		summary = fmt.Sprintf("%d/%d checks passed with %d recommendation(s) to review.", passed, len(checks), warns)
	}

	return Report{
		OverallStatus:       overall,
		ScorePassed:         passed,
		TotalChecks:         len(checks),
		SummaryPlainEnglish: summary,
		FixableCount:        fixable,
		Checks:              checks,
	}
}

// ApplyAutoFix applies one named safe fix (or "fix_all") to a cloned Config.
// It returns the updated Config, a plain-English summary message, whether the F3 latch should clear, and any error.
func ApplyAutoFix(fixID string, cfg config.Config) (config.Config, string, bool, error) {
	next := cfg.Clone()
	next.Normalize()
	id := strings.ToLower(strings.TrimSpace(fixID))

	switch id {
	case "fix_model_path":
		next.Vision.ModelPath = defaultModelPath
		next.Vision.HybridCVFallback = true
		return next, "Restored bundled models/yolov8n_bss.onnx and enabled OpenCV fusion.", false, nil

	case "fix_capture_mode":
		next.Vision.CaptureMode = "window_direct"
		return next, "Switched Capture Mode to window_direct (PrintWindow direct capture).", false, nil

	case "enable_ai_gather":
		next.Automation.Pattern = "ai_gather"
		next.Automation.SeekDetectedTokens = true
		return next, "Enabled AI Gather mode with token seeking.", false, nil

	case "enable_overlay":
		next.Vision.OverlayEnabled = true
		return next, "Turned ON the live Win32 token overlay (toggle anytime with F2).", false, nil

	case "fix_movespeed_haste":
		if next.Automation.MoveSpeed < 20 || next.Automation.MoveSpeed > 45 {
			next.Automation.MoveSpeed = 28.0
		}
		next.Automation.HasteCompensation = true
		return next, fmt.Sprintf("Set Haste Compensation ON and tuned MoveSpeed to %.1f.", next.Automation.MoveSpeed), false, nil

	case "enable_sprinkler_dipper":
		next.Automation.AutoSprinkler = true
		next.Automation.MouseHoldGather = true
		return next, "Enabled Auto-Sprinkler placement and dipper left-click hold.", false, nil

	case "enable_ui_guards":
		next.Safety.ShiftLockGuard = true
		next.Safety.CloseMenusBeforeTravel = true
		return next, "Enabled Shift-Lock Guard and Close Menus Before Travel.", false, nil

	case "enable_focus_guard":
		next.Safety.PauseOnFocusLoss = true
		return next, "Turned ON Pause on Focus Loss for safer Alt-Tab behavior.", false, nil

	case "clear_estop_latch":
		return next, "Cleared the Emergency Stop (F3) latch and returned to Idle.", true, nil

	case "fix_all":
		changed := make([]string, 0, 8)
		if strings.TrimSpace(next.Vision.ModelPath) != defaultModelPath || !next.Vision.HybridCVFallback {
			next.Vision.ModelPath = defaultModelPath
			next.Vision.HybridCVFallback = true
			changed = append(changed, "ONNX model + OpenCV fusion")
		}
		if strings.EqualFold(next.Vision.CaptureMode, "mss") {
			next.Vision.CaptureMode = "window_direct"
			changed = append(changed, "window_direct capture")
		}
		if !strings.EqualFold(next.Automation.Pattern, "ai_gather") || !next.Automation.SeekDetectedTokens {
			next.Automation.Pattern = "ai_gather"
			next.Automation.SeekDetectedTokens = true
			changed = append(changed, "ai_gather mode")
		}
		if !next.Vision.OverlayEnabled {
			next.Vision.OverlayEnabled = true
			changed = append(changed, "live token overlay")
		}
		if next.Automation.MoveSpeed < 20 || next.Automation.MoveSpeed > 45 || !next.Automation.HasteCompensation {
			if next.Automation.MoveSpeed < 20 || next.Automation.MoveSpeed > 45 {
				next.Automation.MoveSpeed = 28.0
			}
			next.Automation.HasteCompensation = true
			changed = append(changed, "movespeed/haste scaling")
		}
		if !next.Automation.AutoSprinkler || !next.Automation.MouseHoldGather {
			next.Automation.AutoSprinkler = true
			next.Automation.MouseHoldGather = true
			changed = append(changed, "sprinkler & dipper")
		}
		if !next.Safety.ShiftLockGuard || !next.Safety.CloseMenusBeforeTravel {
			next.Safety.ShiftLockGuard = true
			next.Safety.CloseMenusBeforeTravel = true
			changed = append(changed, "UI shift/menu guards")
		}
		if !next.Safety.PauseOnFocusLoss {
			next.Safety.PauseOnFocusLoss = true
			changed = append(changed, "focus-loss safety")
		}
		msg := "All auto-fixable settings were already optimal; F3 latch cleared if active."
		if len(changed) > 0 {
			msg = "Applied safe fixes: " + strings.Join(changed, ", ") + "."
		}
		return next, msg, true, nil

	default:
		return config.Config{}, "", false, fmt.Errorf("unknown diagnostic fix_id: %q", fixID)
	}
}
