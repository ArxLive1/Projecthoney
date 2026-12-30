// Projecthoney Desktop - IPC Hub Unit Tests
// MIT License - Copyright (c) 2026 ARX

package ipc

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"io"
	"os"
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
	hub.handleVisionMessage([]byte(`{"type":"vision_hello","version":"0.6.0-alpha","backend":"hybrid_cv","onnx_loaded":false,"loaded_models":[],"opencv_version":"4.10.0","overlay_supported":false}`))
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

func TestServeVisionPipe(t *testing.T) {
	hub := NewHub(config.Default(), "", nil)

	// fromWorker -> hub (stdin of ServeVisionPipe)
	workerOutR, workerOutW := io.Pipe()
	// hub -> worker (stdout/writer of ServeVisionPipe)
	workerInR, workerInW := io.Pipe()

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	nativeCh := make(chan StatusSnapshot, 4)
	go hub.SubscribeNativeUI(ctx, func(s StatusSnapshot) {
		select {
		case nativeCh <- s:
		default:
		}
	})

	done := make(chan struct{})
	go func() {
		defer close(done)
		hub.ServeVisionPipe(workerOutR, workerInW)
	}()

	// Verify initial config_update NDJSON line arrives immediately.
	sc := bufio.NewScanner(workerInR)
	if !sc.Scan() {
		t.Fatalf("expected initial config_update line, err=%v", sc.Err())
	}
	var initMsg map[string]any
	if err := json.Unmarshal(sc.Bytes(), &initMsg); err != nil {
		t.Fatalf("invalid initial config_update JSON: %v", err)
	}
	if initMsg["type"] != "config_update" {
		t.Fatalf("expected config_update, got %+v", initMsg)
	}

	// Send vision_hello + blank line + detections over NDJSON pipe.
	_, err := io.WriteString(workerOutW,
		`{"type":"vision_hello","version":"0.6.0-alpha","backend":"synthetic_pipe","onnx_loaded":true,"loaded_models":["yolov8n_bss.onnx"],"opencv_version":"4.10.0","overlay_supported":false,"models":[{"name":"yolov8n_bss.onnx","exists":true,"active":true}]}`+"\n\n"+
			`{"type":"detections","seq":7,"fps":30.0,"inference_ms":2.5,"backend":"synthetic_pipe","overlay_active":false,"gameplay":{"active_task":"planters","effective_movespeed":36.4,"buffs":{"haste_stacks":3}},"objects":[{"label":"token_link","confidence":0.88,"nx":0.5,"ny":0.5,"nw":0.04,"nh":0.04,"region":"field_play_area","source":"synthetic"}]}`+"\n",
	)
	if err != nil {
		t.Fatalf("write vision pipe messages: %v", err)
	}

	deadline := time.After(2 * time.Second)
	for {
		st := hub.Status()
		if st.VisionConnected && st.FrameSeq == 7 && st.VisionBackend == "synthetic_pipe" && st.Gameplay != nil {
			break
		}
		select {
		case <-deadline:
			t.Fatalf("timed out waiting for detections over pipe: %+v", hub.Status())
		case <-time.After(10 * time.Millisecond):
		}
	}

	// Verify forwarded ONNX/model/gameplay fields are deep-copied on Status().
	st := hub.Status()
	if !st.ONNXLoaded || len(st.LoadedModels) != 1 || st.OpenCVVersion != "4.10.0" || len(st.Models) != 1 {
		t.Fatalf("unexpected model/onnx telemetry: %+v", st)
	}
	if st.Gameplay["active_task"] != "planters" {
		t.Fatalf("unexpected gameplay telemetry: %+v", st.Gameplay)
	}
	st.Gameplay["active_task"] = "mutated"
	st.Models[0]["name"] = "mutated"
	if hub.Status().Gameplay["active_task"] != "planters" || hub.Status().Models[0]["name"] != "yolov8n_bss.onnx" {
		t.Fatalf("Status() leaked shared mutable gameplay/models maps")
	}

	// Verify DispatchGameplayAction broadcasts to connected vision worker.
	hub.DispatchGameplayAction("plan_route", map[string]any{"target_field": "Pine Tree"})
	if !sc.Scan() {
		t.Fatalf("expected gameplay_action line on worker pipe, err=%v", sc.Err())
	}
	var actionMsg map[string]any
	if err := json.Unmarshal(sc.Bytes(), &actionMsg); err != nil {
		t.Fatalf("invalid gameplay_action JSON: %v", err)
	}
	if actionMsg["type"] != "gameplay_action" || actionMsg["action"] != "plan_route" {
		t.Fatalf("unexpected gameplay_action message: %+v", actionMsg)
	}

	// Trigger broadcast and verify worker receives emergency_stop JSON line.
	hub.EmergencyStop("pipe estop test")
	if !sc.Scan() {
		t.Fatalf("expected emergency_stop line on worker pipe, err=%v", sc.Err())
	}
	var estopMsg map[string]any
	if err := json.Unmarshal(sc.Bytes(), &estopMsg); err != nil {
		t.Fatalf("invalid emergency_stop JSON: %v", err)
	}
	if estopMsg["type"] != "emergency_stop" {
		t.Fatalf("expected emergency_stop, got %+v", estopMsg)
	}

	// Close worker output (EOF) and verify ServeVisionPipe exits and resets visionConnected.
	_ = workerOutW.Close()
	select {
	case <-done:
	case <-time.After(2 * time.Second):
		t.Fatalf("ServeVisionPipe did not exit after EOF")
	}
	if hub.Status().VisionConnected {
		t.Fatalf("expected visionConnected=false after pipe EOF")
	}
	_ = workerInR.Close()
}

func TestHubManagePresetAllOpsAndUpdateStatus(t *testing.T) {
	cfgPath := filepath.Join(t.TempDir(), "config.json")
	hub := NewHub(config.Default(), cfgPath, nil)

	// Activate built-in preset applies fields to Automation and persists atomically.
	saved, res, err := hub.ManagePreset("activate", "red_scorch_precise", "", nil)
	if err != nil {
		t.Fatalf("activate failed: %v", err)
	}
	if saved.Presets.Active != "red_scorch_precise" || saved.Automation.Field != "Pepper" || saved.Automation.Pattern != "ai_gather" {
		t.Fatalf("unexpected activated config: active=%q auto=%+v res=%+v", saved.Presets.Active, saved.Automation, res)
	}

	// Refuse deleting any of the 4 built-in presets.
	for _, bid := range config.BuiltinPresetIDs() {
		if _, _, err := hub.ManagePreset("delete", bid, "", nil); err == nil {
			t.Fatalf("expected error deleting built-in preset %q", bid)
		}
	}

	// Duplicate.
	_, dupRes, err := hub.ManagePreset("duplicate", "blue_pine_meta", "My Pine Clone", nil)
	if err != nil {
		t.Fatalf("duplicate failed: %v", err)
	}
	dupID := dupRes.(map[string]any)["id"].(string)
	if dupID != "my_pine_clone" {
		t.Fatalf("expected duplicate id my_pine_clone, got %q", dupID)
	}

	// Rename.
	saved, _, err = hub.ManagePreset("rename", dupID, "Renamed Pine", nil)
	if err != nil {
		t.Fatalf("rename failed: %v", err)
	}
	if saved.Presets.Saved[dupID].Name != "Renamed Pine" {
		t.Fatalf("expected renamed preset, got %+v", saved.Presets.Saved[dupID])
	}

	// Export.
	_, expRes, err := hub.ManagePreset("export", dupID, "", nil)
	if err != nil {
		t.Fatalf("export failed: %v", err)
	}
	exported := expRes.(map[string]any)["preset"].(config.PresetEntry)
	if exported.Name != "Renamed Pine" {
		t.Fatalf("unexpected exported preset: %+v", exported)
	}

	// Import custom preset + refuse overwriting built-in preset ID.
	if _, _, err := hub.ManagePreset("import", "blue_pine_meta", "", &exported); err == nil {
		t.Fatalf("expected error overwriting built-in preset on import")
	}
	customImport := config.PresetEntry{Name: "Rose Boost", HiveColor: "red", Field: "Rose", Pattern: "fork", PatternWidth: 4, MoveSpeed: 30, BeeCount: 42}
	_, impRes, err := hub.ManagePreset("import", "", "", &customImport)
	if err != nil {
		t.Fatalf("import failed: %v", err)
	}
	impID := impRes.(map[string]any)["id"].(string)
	if impID != "rose_boost" {
		t.Fatalf("expected import id rose_boost, got %q", impID)
	}

	// Activate imported custom preset then delete it -> must fall back active to blue_pine_meta.
	if _, _, err := hub.ManagePreset("activate", impID, "", nil); err != nil {
		t.Fatalf("activate imported failed: %v", err)
	}
	saved, _, err = hub.ManagePreset("delete", impID, "", nil)
	if err != nil {
		t.Fatalf("delete custom failed: %v", err)
	}
	if saved.Presets.Active != "blue_pine_meta" {
		t.Fatalf("expected fallback active blue_pine_meta after deleting active custom preset, got %q", saved.Presets.Active)
	}
	if _, _, err := hub.ManagePreset("delete", dupID, "", nil); err != nil {
		t.Fatalf("delete duplicated failed: %v", err)
	}

	// Last-preset delete guard (simulated directly in hub state).
	hub.mu.Lock()
	hub.cfg.Presets.Saved = map[string]config.PresetEntry{
		"only_custom": {Name: "Only", Field: "Dandelion", Pattern: "e_lol", PatternWidth: 5, MoveSpeed: 28, BeeCount: 25},
	}
	hub.cfg.Presets.Active = "only_custom"
	hub.mu.Unlock()
	if _, _, err := hub.ManagePreset("delete", "only_custom", "", nil); err == nil {
		t.Fatalf("expected error deleting last remaining preset")
	}

	// SetUpdateStatus stores deep copy.
	info := map[string]any{"ok": true, "channel": "alpha", "message": "Up to date"}
	hub.SetUpdateStatus(info)
	info["message"] = "mutated"
	if hub.Status().UpdateStatus["message"] != "Up to date" {
		t.Fatalf("SetUpdateStatus leaked mutable map: %+v", hub.Status().UpdateStatus)
	}
}

func TestSubscribeNativeUI(t *testing.T) {
	hub := NewHub(config.Default(), "", nil)
	ctx, cancel := context.WithCancel(context.Background())

	gotCh := make(chan StatusSnapshot, 8)
	subDone := make(chan struct{})
	go func() {
		defer close(subDone)
		hub.SubscribeNativeUI(ctx, func(snap StatusSnapshot) {
			gotCh <- snap
		})
	}()

	// Initial snapshot should arrive immediately.
	select {
	case snap := <-gotCh:
		if snap.State != StateIdle {
			t.Fatalf("expected initial idle state, got %q", snap.State)
		}
	case <-time.After(time.Second):
		t.Fatalf("timed out waiting for initial native UI snapshot")
	}

	// State mutation should push updated snapshot to native UI subscriber.
	hub.Pause("native UI test")
	deadline := time.After(time.Second)
	for {
		select {
		case snap := <-gotCh:
			if snap.State == StatePaused {
				goto pausedSeen
			}
		case <-deadline:
			t.Fatalf("timed out waiting for paused snapshot on native UI")
		}
	}

pausedSeen:
	cancel()
	select {
	case <-subDone:
	case <-time.After(time.Second):
		t.Fatalf("SubscribeNativeUI did not exit after context cancel")
	}

	// Verify subscriber was removed from hub map.
	hub.clientsMu.RLock()
	remaining := len(hub.nativeUISubs)
	hub.clientsMu.RUnlock()
	if remaining != 0 {
		t.Fatalf("expected 0 remaining nativeUISubs, got %d", remaining)
	}
}

func TestHubAIGuidancePreviewAndAutoDoctor(t *testing.T) {
	cfgPath := filepath.Join(t.TempDir(), "config.json")
	cfg := config.Default()
	cfg.Vision.OverlayEnabled = false
	cfg.Automation.Pattern = "e_lol"
	cfg.Automation.SeekDetectedTokens = false
	backend := input.NewBackend()
	ctrl := input.NewController(backend, cfg)
	hub := NewHub(cfg, cfgPath, ctrl)
	hub.EmergencyStop("test latch")

	validPreview := "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ=="
	msg := `{"type":"detections","seq":9,"fps":28.4,"inference_ms":3.1,"backend":"onnx+opencv","overlay_active":false,"vision_health":{"onnx_loaded":true,"capture_backend":"mss","frame_brightness":0.4,"is_black_frame":true,"resolution_ok":true},"preview_frame":"` + validPreview + `","ai_guidance":{"mode":"ai_gather","hive_color":"red","locked_label":"precise_target","action_step":"ai_hold:precise_target","move_keys":[],"tap_keys":[],"speed_scale":1.1,"bag_fill_pct":73.2},"objects":[{"label":"precise_target","confidence":0.91,"nx":0.48,"ny":0.48,"nw":0.05,"nh":0.05}]}`
	hub.handleVisionMessage([]byte(msg))

	// Invalid preview prefix must be ignored while retaining previous valid preview.
	hub.handleVisionMessage([]byte(`{"type":"detections","seq":10,"preview_frame":"data:image/png;base64,iVBORw0KGgo="}`))

	st := hub.Status()
	if st.PreviewFrame != validPreview {
		t.Fatalf("expected preserved valid JPEG preview frame, got %q", st.PreviewFrame)
	}
	if st.VisionHealth["is_black_frame"] != true {
		t.Fatalf("expected vision_health stored, got %+v", st.VisionHealth)
	}
	if st.Input.QueueDepth == 0 {
		t.Fatalf("expected ai_guidance enqueued into input controller")
	}
	if st.Diagnostics.TotalChecks != 12 || st.Diagnostics.OverallStatus != "critical" {
		t.Fatalf("expected 12-check critical diagnostic report, got %+v", st.Diagnostics)
	}

	// Apply fix_all -> clears estop, switches capture_mode to window_direct (black frame!), enables ai_gather + overlay.
	saved, fixMsg, cleared, rep, err := hub.ApplyDiagnosticFix("fix_all")
	if err != nil {
		t.Fatalf("ApplyDiagnosticFix fix_all failed: %v", err)
	}
	if !cleared || fixMsg == "" {
		t.Fatalf("expected cleared=true and non-empty message, got cleared=%v msg=%q", cleared, fixMsg)
	}
	if saved.Vision.CaptureMode != "window_direct" || !saved.Vision.OverlayEnabled || saved.Automation.Pattern != "ai_gather" || !saved.Automation.SeekDetectedTokens {
		t.Fatalf("unexpected fixed config: vision=%+v auto=%+v", saved.Vision, saved.Automation)
	}
	if hub.Status().EmergencyStopped {
		t.Fatalf("expected emergency stop cleared after fix_all")
	}
	if rep.TotalChecks != 12 {
		t.Fatalf("expected 12 checks after fix_all, got %d", rep.TotalChecks)
	}
}

func TestSupervisorNeverPassesNoOverlay(t *testing.T) {
	data, err := os.ReadFile(filepath.Join("..", "proc", "supervisor.go"))
	if err != nil {
		t.Fatalf("read supervisor.go failed: %v", err)
	}
	if bytes.Contains(data, []byte("--no-overlay")) {
		t.Fatalf("supervisor.go must never pass --no-overlay so F2/dynamic overlay toggles work")
	}
}

func TestHubV08ThrottleDedupTopmostBgAndRemoteDash(t *testing.T) {
	cfgPath := filepath.Join(t.TempDir(), "config.json")
	cfg := config.Default()
	hub := NewHub(cfg, cfgPath, nil)
	defer hub.Close()

	// 1. Always-on-top handler + persistence.
	var gotTop []bool
	hub.SetWindowTopmostHandler(func(top bool) {
		gotTop = append(gotTop, top)
	})
	st := hub.SetAlwaysOnTop(true)
	if !st.AlwaysOnTop || len(gotTop) != 1 || !gotTop[0] {
		t.Fatalf("SetAlwaysOnTop(true) failed: snap=%v calls=%v", st.AlwaysOnTop, gotTop)
	}
	upd := hub.Config()
	upd.App.AlwaysOnTop = false
	if _, err := hub.UpdateConfig(upd); err != nil {
		t.Fatalf("UpdateConfig failed: %v", err)
	}
	if len(gotTop) != 2 || gotTop[1] {
		t.Fatalf("UpdateConfig did not invoke topmost handler on change: %v", gotTop)
	}

	// 2. Preview frame stripped from gameplay map + SubscribeNativeUI dedup + detections 200ms throttle.
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	snaps := make(chan StatusSnapshot, 16)
	go hub.SubscribeNativeUI(ctx, func(snap StatusSnapshot) {
		select {
		case snaps <- snap:
		default:
		}
	})
	// Drain initial snapshot.
	select {
	case <-snaps:
	case <-time.After(time.Second):
		t.Fatalf("timed out waiting for initial native UI snapshot")
	}

	preview := "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ=="
	payload := `{"type":"detections","seq":1,"fps":30,"gameplay":{"active_task":"gather","preview_frame":"` + preview + `"},"objects":[]}`
	hub.handleVisionMessage([]byte(payload))
	hub.handleVisionMessage([]byte(`{"type":"detections","seq":2,"fps":30,"gameplay":{"active_task":"gather","preview_frame":"` + preview + `"},"objects":[]}`))
	hub.handleVisionMessage([]byte(`{"type":"detections","seq":3,"fps":30,"gameplay":{"active_task":"gather","preview_frame":"` + preview + `"},"objects":[]}`))

	// Wait briefly to confirm only 1 throttled detections push arrived for the burst of 3.
	time.Sleep(80 * time.Millisecond)
	received := 0
	var firstSnap StatusSnapshot
	for {
		select {
		case s := <-snaps:
			if received == 0 {
				firstSnap = s
			}
			received++
		default:
			goto drained
		}
	}
drained:
	if received != 1 {
		t.Fatalf("expected 1 throttled UI push for 3 rapid detections, got %d", received)
	}
	if firstSnap.PreviewFrame != preview {
		t.Fatalf("expected first snapshot to carry preview frame, got %q", firstSnap.PreviewFrame)
	}
	if _, dup := hub.Status().Gameplay["preview_frame"]; dup {
		t.Fatalf("expected duplicate preview_frame stripped from gameplay map")
	}

	// Next push after throttle interval with identical preview must clear PreviewFrame in subscriber copy.
	time.Sleep(210 * time.Millisecond)
	hub.handleVisionMessage([]byte(`{"type":"detections","seq":4,"fps":30,"gameplay":{"active_task":"gather","preview_frame":"` + preview + `"},"objects":[]}`))
	select {
	case s := <-snaps:
		if s.PreviewFrame != "" {
			t.Fatalf("expected duplicate consecutive preview_frame omitted for native UI subscriber, got %q", s.PreviewFrame)
		}
	case <-time.After(time.Second):
		t.Fatalf("timed out waiting for post-throttle snapshot")
	}

	// 3. UI background validation + persistence.
	if err := hub.SetUIBackground("https://evil.example/bg.png"); err == nil {
		t.Fatalf("expected non-data-URI background rejected")
	}
	big := "data:image/jpeg;base64," + string(bytes.Repeat([]byte("A"), maxUIBackgroundBytes))
	if err := hub.SetUIBackground(big); err == nil {
		t.Fatalf("expected oversized background rejected")
	}
	if err := hub.SetUIBackground(preview); err != nil {
		t.Fatalf("SetUIBackground failed: %v", err)
	}
	if hub.UIBackground() != preview {
		t.Fatalf("unexpected UIBackground: %q", hub.UIBackground())
	}
	if err := hub.SetUIBackground(""); err != nil {
		t.Fatalf("clearing UIBackground failed: %v", err)
	}

	// 4. Remote dashboard refuses without auth, then starts & stops cleanly once auth is configured.
	if _, _, err := hub.ToggleRemoteDash(true, "127.0.0.1", 18790); err == nil {
		t.Fatalf("expected error enabling remote dashboard without local account")
	}
	if _, err := hub.AuthManager().Setup("TestUser", "", "StrongPass123!", false); err != nil {
		t.Fatalf("auth setup failed: %v", err)
	}
	_, rst, err := hub.ToggleRemoteDash(true, "127.0.0.1", 0)
	if err != nil {
		// Port 0 isn't persisted by validation (1024..65535); test valid high port via direct server or high port.
		_, rst, err = hub.ToggleRemoteDash(true, "127.0.0.1", 18791)
		if err != nil {
			t.Fatalf("ToggleRemoteDash enable failed: %v", err)
		}
	}
	if rst["running"] != true {
		t.Fatalf("expected remote dashboard running=true, got %+v", rst)
	}
	hub.Close()
	if hub.RemoteDashStatus()["running"] != false {
		t.Fatalf("expected remote dashboard stopped after hub.Close()")
	}
}
