// Projecthoney Desktop - Input Controller Unit Tests
// MIT License - Copyright (c) 2026 ARX

package input

import (
	"context"
	"testing"
	"time"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
)

func TestControllerNonBlockingQueueAndReleaseAll(t *testing.T) {
	cfg := config.Default()
	backend := NewBackend()
	ctrl := NewController(backend, cfg)
	ctrl.tickInterval = 15 * time.Millisecond

	// Flooding target updates must never block.
	for i := 0; i < 500; i++ {
		ctrl.EnqueueTarget(&DetectionRef{
			Label:      "token_link",
			Confidence: 0.9,
			NX:         0.7,
			NY:         0.3,
			NW:         0.05,
			NH:         0.05,
		})
	}
	if q := ctrl.Stats().QueueDepth; q > defaultQueueCap {
		t.Fatalf("queue depth %d exceeded cap %d", q, defaultQueueCap)
	}

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	go ctrl.Run(ctx)

	ctrl.SetState("running", false)
	deadline := time.Now().Add(500 * time.Millisecond)
	for time.Now().Before(deadline) {
		st := ctrl.Stats()
		if st.TicksTotal >= 2 && len(st.HeldKeys) > 0 && st.MouseDown {
			break
		}
		time.Sleep(10 * time.Millisecond)
	}

	st := ctrl.Stats()
	if st.TicksTotal == 0 {
		t.Fatalf("expected ticks_total to increment while running")
	}
	if len(st.HeldKeys) == 0 || !st.MouseDown {
		t.Fatalf("expected held keys and mouse_down during running state, got %+v", st)
	}

	// Emergency release must clear queue + all held keys & mouse in <1 ms.
	start := time.Now()
	ctrl.SetState("emergency_stopped", true)
	if err := ctrl.ReleaseAll(); err != nil {
		t.Fatalf("ReleaseAll failed: %v", err)
	}
	elapsed := time.Since(start)
	if elapsed > 20*time.Millisecond {
		t.Fatalf("ReleaseAll took too long: %v", elapsed)
	}
	after := ctrl.Stats()
	if len(after.HeldKeys) != 0 || after.MouseDown || after.QueueDepth != 0 {
		t.Fatalf("expected fully released state after ReleaseAll, got %+v", after)
	}
}

func TestControllerHazardEvadeAndPatternFallback(t *testing.T) {
	cfg := config.Default()
	cfg.Automation.Pattern = "squares"
	cfg.Automation.MouseHoldGather = false
	backend := NewBackend()
	ctrl := NewController(backend, cfg)
	ctrl.SetState("running", false)

	// Fresh hazard on the right should steer left.
	ctrl.EnqueueTarget(&DetectionRef{
		Label:      "hazard",
		Confidence: 0.95,
		NX:         0.75,
		NY:         0.45,
		NW:         0.08,
		NH:         0.08,
	})
	ctrl.drainCommands()
	ctrl.stepOnce(time.Now())

	st := ctrl.Stats()
	if st.ActiveStep != "evade:hazard" {
		t.Fatalf("expected evade:hazard, got %q", st.ActiveStep)
	}
	if st.MouseDown {
		t.Fatalf("expected mouse_down false when MouseHoldGather is disabled")
	}
	hasLeft := false
	for _, k := range st.HeldKeys {
		if k == cfg.Keybinds.MoveLeft {
			hasLeft = true
		}
	}
	if !hasLeft {
		t.Fatalf("expected MoveLeft held while evading right-side hazard, got %v", st.HeldKeys)
	}

	// Stale target falls back to configured pattern.
	ctrl.stepOnce(time.Now().Add(targetFreshTTL + time.Second))
	st = ctrl.Stats()
	if st.ActiveStep != "square:forward" {
		t.Fatalf("expected square:forward fallback after target expiry, got %q", st.ActiveStep)
	}
}

func TestControllerAIGatherMoveHoldAndSprinklerTaps(t *testing.T) {
	cfg := config.Default()
	cfg.Automation.Pattern = "ai_gather"
	cfg.Automation.AutoSprinkler = true
	cfg.Automation.SprinklerSlot = 1
	cfg.Automation.MouseHoldGather = true
	backend := NewBackend()
	ctrl := NewController(backend, cfg)
	ctrl.SetState("running", false)

	// 1. ai_gather MoveKeys + discrete sprinkler taps.
	ctrl.EnqueueAIGuidance(AIGuidance{
		Mode:        "ai_gather",
		HiveColor:   "blue",
		LockedLabel: "pollen_bubble",
		ActionStep:  "ai_seek:pollen_bubble",
		MoveKeys:    []string{"W", "D"},
		TapKeys: []KeyTap{
			{Key: "Space", MS: 70},
			{Key: "1", MS: 60},
		},
		SpeedScale: 1.25,
		BagFillPct: 42.5,
	})
	ctrl.drainCommands()

	now := time.Now()
	ctrl.stepOnce(now)
	st := ctrl.Stats()
	if st.ActiveStep != "ai_seek:pollen_bubble" || st.LastTarget != "pollen_bubble" || st.ActiveHiveMode != "blue" || st.BagFillPct != 42.5 {
		t.Fatalf("unexpected AI gather stats: %+v", st)
	}
	if st.LastActionTap != "Space" {
		t.Fatalf("expected first discrete tap Space, got %q", st.LastActionTap)
	}
	if !containsKey(st.HeldKeys, "W") || !containsKey(st.HeldKeys, "D") || !containsKey(st.HeldKeys, "Space") {
		t.Fatalf("expected W, D, and Space held during first tick, got %v", st.HeldKeys)
	}

	// Next tick after 150ms releases Space and executes slot "1" tap -> marks sprinkler placed.
	ctrl.stepOnce(now.Add(150 * time.Millisecond))
	st = ctrl.Stats()
	if containsKey(st.HeldKeys, "Space") {
		t.Fatalf("expected Space released after tap expiry, got %v", st.HeldKeys)
	}
	if !containsKey(st.HeldKeys, "1") || !st.SprinklerPlaced || st.LastActionTap != "1" {
		t.Fatalf("expected slot 1 sprinkler tap active and marked placed, got %+v", st)
	}

	// 2. Red Precise Target Hold stands still (zero movement keys) while swinging dipper.
	ctrl.EnqueueAIGuidance(AIGuidance{
		Mode:        "ai_gather",
		HiveColor:   "red",
		LockedLabel: "precise_target",
		ActionStep:  "ai_hold:precise_target",
		MoveKeys:    []string{},
		SpeedScale:  1.0,
		BagFillPct:  61.0,
	})
	ctrl.drainCommands()
	ctrl.stepOnce(now.Add(300 * time.Millisecond))
	st = ctrl.Stats()
	if st.ActiveStep != "ai_hold:precise_target" || st.ActiveHiveMode != "red" {
		t.Fatalf("unexpected ai_hold stats: %+v", st)
	}
	if len(st.HeldKeys) != 0 || !st.MouseDown {
		t.Fatalf("expected zero held keys and mouse_down=true during ai_hold, got %+v", st)
	}

	// 3. Reset sprinklerPlaced on idle/estop transition.
	ctrl.SetState("idle", false)
	if ctrl.Stats().SprinklerPlaced {
		t.Fatalf("expected SprinklerPlaced reset on transition to idle")
	}
	ctrl.SetState("running", false)
	ctrl.EnqueueAIGuidance(AIGuidance{
		Mode:       "ai_gather",
		ActionStep: "ai_seek:token_link",
		TapKeys:    []KeyTap{{Key: "1", MS: 50}},
	})
	ctrl.drainCommands()
	ctrl.stepOnce(time.Now())
	if !ctrl.Stats().SprinklerPlaced {
		t.Fatalf("expected SprinklerPlaced=true again after restart")
	}
	ctrl.SetState("emergency_stopped", true)
	if ctrl.Stats().SprinklerPlaced {
		t.Fatalf("expected SprinklerPlaced reset on emergency_stopped")
	}
}

func TestControllerAllEightBSSPatterns(t *testing.T) {
	patterns := []struct {
		name     string
		wantPref string
		wantIdle bool
	}{
		{"e_lol", "e_lol:", false},
		{"corner_x_snake", "corner_x_snake:", false},
		{"super_cat", "super_cat:", false},
		{"fork", "fork:", false},
		{"kettle", "kettle:", false},
		{"stationary", "stationary:", true},
		{"lines", "lines:", false},
		{"slimline", "slimline:", false},
	}

	for _, tc := range patterns {
		t.Run(tc.name, func(t *testing.T) {
			cfg := config.Default()
			cfg.Automation.Pattern = tc.name
			cfg.Automation.SeekDetectedTokens = false
			cfg.Automation.MouseHoldGather = true
			ctrl := NewController(NewBackend(), cfg)
			ctrl.SetState("running", false)
			ctrl.stepOnce(time.Now())
			st := ctrl.Stats()
			if len(st.ActiveStep) < len(tc.wantPref) || st.ActiveStep[:len(tc.wantPref)] != tc.wantPref {
				t.Fatalf("pattern %s produced ActiveStep=%q, want prefix %q", tc.name, st.ActiveStep, tc.wantPref)
			}
			if tc.wantIdle && len(st.HeldKeys) != 0 {
				t.Fatalf("pattern %s expected zero held keys, got %v", tc.name, st.HeldKeys)
			}
			if !tc.wantIdle && len(st.HeldKeys) == 0 {
				t.Fatalf("pattern %s expected movement keys held", tc.name)
			}
		})
	}
}

func containsKey(keys []string, target string) bool {
	for _, k := range keys {
		if k == target {
			return true
		}
	}
	return false
}

type countingBackend struct {
	Backend
	releaseCalls int
}

func (cb *countingBackend) ReleaseAll() error {
	cb.releaseCalls++
	return cb.Backend.ReleaseAll()
}

func TestControllerIdleDoesNotSpamReleaseAll(t *testing.T) {
	cfg := config.Default()
	inner := NewBackend()
	cb := &countingBackend{Backend: inner}
	ctrl := NewController(cb, cfg)

	now := time.Now()
	// Idle with nothing held: 10 ticks -> 0 ReleaseAll calls.
	for i := 0; i < 10; i++ {
		ctrl.stepOnce(now.Add(time.Duration(i) * 50 * time.Millisecond))
	}
	if cb.releaseCalls != 0 {
		t.Fatalf("expected 0 ReleaseAll calls while idle with no held inputs, got %d", cb.releaseCalls)
	}

	// Paused & estop with nothing held: still 0 ReleaseAll calls.
	ctrl.SetState("paused", false)
	ctrl.stepOnce(now.Add(time.Second))
	ctrl.SetState("emergency_stopped", true)
	ctrl.stepOnce(now.Add(2 * time.Second))
	if cb.releaseCalls != 0 {
		t.Fatalf("expected 0 ReleaseAll calls while paused/estop with no held inputs, got %d", cb.releaseCalls)
	}

	// If a key is stuck down while not running, ReleaseAll fires exactly once until cleared.
	_ = inner.KeyDown("W")
	ctrl.stepOnce(now.Add(3 * time.Second))
	ctrl.stepOnce(now.Add(4 * time.Second))
	if cb.releaseCalls != 1 {
		t.Fatalf("expected exactly 1 ReleaseAll call to clear stuck key, got %d", cb.releaseCalls)
	}
	if len(inner.HeldKeys()) != 0 {
		t.Fatalf("expected stuck key released, got %v", inner.HeldKeys())
	}
}

type recordedClick struct {
	x, y   int
	button string
	holdMS int
}

type recordedPoint struct {
	x, y int
}

type spyBackend struct {
	Backend
	moves      []recordedPoint
	clicks     []recordedClick
	mouseDowns int
	mouseUps   int
}

func (s *spyBackend) MouseDown(btn string) error {
	s.mouseDowns++
	return s.Backend.MouseDown(btn)
}

func (s *spyBackend) MouseUp(btn string) error {
	s.mouseUps++
	return s.Backend.MouseUp(btn)
}

func (s *spyBackend) MoveCursor(x, y int) error {
	s.moves = append(s.moves, recordedPoint{x: x, y: y})
	return s.Backend.MoveCursor(x, y)
}

func (s *spyBackend) ClickAt(x, y int, btn string, holdMS int) error {
	s.clicks = append(s.clicks, recordedClick{x: x, y: y, button: btn, holdMS: holdMS})
	return s.Backend.ClickAt(x, y, btn, holdMS)
}

func enqueueFreshGuidance(ctrl *Controller, stepAt time.Time, g AIGuidance) {
	ctrl.EnqueueAIGuidance(g)
	ctrl.drainCommands()
	ctrl.mu.Lock()
	ctrl.latestGuidanceAt = stepAt
	ctrl.mu.Unlock()
}

func TestControllerCursorAnchorHoldReengageRapidAndSuppress(t *testing.T) {
	// 1. hold_reengage anchors cursor, re-engages after tap ends, and re-engages periodically every 50 ticks.
	cfg := config.Default()
	cfg.Automation.LeftClickMode = "hold_reengage"
	cfg.Automation.MouseHoldGather = true
	spy := &spyBackend{Backend: NewBackend()}
	ctrl := NewController(spy, cfg)
	ctrl.UpdateWindowRect(100, 200, 1000, 500, true)
	ctrl.SetState("running", false)

	now := time.Now()
	ctrl.stepOnce(now)
	if len(spy.moves) != 1 || spy.moves[0].x != 600 || spy.moves[0].y != 480 {
		t.Fatalf("expected initial cursor anchor at (600,480), got %+v", spy.moves)
	}
	if spy.mouseDowns != 1 || spy.mouseUps != 0 {
		t.Fatalf("expected initial MouseDown=1 MouseUp=0, got downs=%d ups=%d", spy.mouseDowns, spy.mouseUps)
	}

	// Periodic re-engage at tick 50.
	for i := 1; i < 50; i++ {
		ctrl.stepOnce(now.Add(time.Duration(i) * 50 * time.Millisecond))
	}
	if spy.mouseDowns != 2 || spy.mouseUps != 1 {
		t.Fatalf("expected periodic re-engage at tick 50 (downs=2 ups=1), got downs=%d ups=%d", spy.mouseDowns, spy.mouseUps)
	}

	// Tap starts and ends -> triggers clean post-tap re-engage.
	tapAt := now.Add(3 * time.Second)
	enqueueFreshGuidance(ctrl, tapAt, AIGuidance{
		Mode:              "ai_gather",
		ActionStep:        "ai_seek:bubble",
		MacroPhase:        "gathering",
		PlayerZone:        "pine_tree",
		SprinklerDetected: true,
		TapKeys:           []KeyTap{{Key: "1", MS: 50}},
	})
	ctrl.stepOnce(tapAt)                             // tap active
	ctrl.stepOnce(tapAt.Add(200 * time.Millisecond)) // tap expires -> re-engage
	if spy.mouseDowns != 3 || spy.mouseUps != 2 {
		t.Fatalf("expected post-tap re-engage (downs=3 ups=2), got downs=%d ups=%d", spy.mouseDowns, spy.mouseUps)
	}
	st := ctrl.Stats()
	if st.MacroPhase != "gathering" || st.PlayerZone != "pine_tree" || !st.SprinklerDetected {
		t.Fatalf("expected phase/zone/sprinkler_detected propagated, got %+v", st)
	}

	// suppress_gather_click releases left mouse.
	suppressAt := now.Add(3300 * time.Millisecond)
	enqueueFreshGuidance(ctrl, suppressAt, AIGuidance{
		Mode:                "ai_gather",
		ActionStep:          "menu_open",
		SuppressGatherClick: true,
	})
	ctrl.stepOnce(suppressAt)
	if spy.MouseDownState() {
		t.Fatalf("expected mouse released when suppress_gather_click=true")
	}

	// ClickActions convert normalized coords using client rect and execute via ClickAt.
	clickAt := now.Add(3400 * time.Millisecond)
	enqueueFreshGuidance(ctrl, clickAt, AIGuidance{
		Mode:                "ai_gather",
		ActionStep:          "buy_treats",
		SuppressGatherClick: true,
		ClickActions: []ClickAction{
			{NX: 0.25, NY: 0.5, Button: "left", Count: 2},
		},
	})
	ctrl.stepOnce(clickAt)
	ctrl.stepOnce(clickAt.Add(50 * time.Millisecond))
	if len(spy.clicks) != 2 || spy.clicks[0].x != 350 || spy.clicks[0].y != 450 || spy.clicks[0].button != "left" {
		t.Fatalf("expected 2 ClickAt calls at (350,450), got %+v", spy.clicks)
	}

	// 2. rapid_click toggles MouseDown/MouseUp on alternate ticks.
	cfgRapid := config.Default()
	cfgRapid.Automation.LeftClickMode = "rapid_click"
	cfgRapid.Automation.MouseHoldGather = true
	spyRapid := &spyBackend{Backend: NewBackend()}
	ctrlRapid := NewController(spyRapid, cfgRapid)
	ctrlRapid.SetState("running", false)
	ctrlRapid.stepOnce(now)
	if !spyRapid.MouseDownState() {
		t.Fatalf("expected rapid_click down on tick 1")
	}
	ctrlRapid.stepOnce(now.Add(50 * time.Millisecond))
	if spyRapid.MouseDownState() {
		t.Fatalf("expected rapid_click up on tick 2")
	}
	ctrlRapid.stepOnce(now.Add(100 * time.Millisecond))
	if !spyRapid.MouseDownState() {
		t.Fatalf("expected rapid_click down on tick 3")
	}
}

func TestAIGatherFallbackSmoothSweepDuration(t *testing.T) {
	desired := make(map[string]bool)
	kb := config.Default().Keybinds
	first := applyPatternStep(desired, "ai_gather", 0, 5, 1.0, kb)
	if first != "ai_gather:sweep_fr" {
		t.Fatalf("expected smooth ai_gather:sweep_fr on step 0, got %q", first)
	}
	// At width=5, speedScale=1.0 -> max(12, 15)=15 ticks before phase switch.
	sameCount := 0
	for step := 0; step < 20; step++ {
		d := make(map[string]bool)
		lbl := applyPatternStep(d, "ai_gather", step, 5, 1.0, kb)
		if lbl == first {
			sameCount++
		} else {
			break
		}
	}
	if sameCount < 12 {
		t.Fatalf("expected smooth ai_gather sweep lane >= 12 ticks, got %d", sameCount)
	}
}

func TestControllerHighCapacityTapBurstAndIntentionalHold(t *testing.T) {
	if maxPendingTaps < 64 {
		t.Fatalf("expected maxPendingTaps >= 64, got %d", maxPendingTaps)
	}
	cfg := config.Default()
	cfg.Automation.Pattern = "ai_gather"
	spy := &spyBackend{Backend: NewBackend()}
	ctrl := NewController(spy, cfg)
	ctrl.SetState("running", false)

	// 14-tap burst (matching a 1T treat-purchase sequence) must not truncate.
	taps := make([]KeyTap, 14)
	for i := range taps {
		taps[i] = KeyTap{Key: "1", MS: 30}
	}
	now := time.Now()
	enqueueFreshGuidance(ctrl, now, AIGuidance{
		Mode:       "ai_gather",
		ActionStep: "buy_treats:1T",
		MacroPhase: "gathering",
		TapKeys:    taps,
	})
	ctrl.stepOnce(now)
	ctrl.mu.Lock()
	queued := len(ctrl.pendingTaps)
	ctrl.mu.Unlock()
	if queued != 13 {
		t.Fatalf("expected 13 remaining pending taps after firing 1 of 14, got %d", queued)
	}

	// isIntentionalHoldStep prevents fallthrough into random movement during macro_orient and macro_vision_lost.
	if !isIntentionalHoldStep("macro_orient", "orient") {
		t.Fatalf("expected macro_orient to be an intentional hold step")
	}
	if !isIntentionalHoldStep("macro_vision_lost", "gathering") {
		t.Fatalf("expected macro_vision_lost to be an intentional hold step")
	}
	if isIntentionalHoldStep("ai_seek:token_link", "gathering") {
		t.Fatalf("expected ai_seek:token_link in gathering phase not to be an intentional hold step")
	}
	enqueueFreshGuidance(ctrl, now.Add(50*time.Millisecond), AIGuidance{
		Mode:       "ai_gather",
		ActionStep: "macro_vision_lost",
		MacroPhase: "gathering",
		MoveKeys:   []string{"W"},
	})
	ctrl.stepOnce(now.Add(50 * time.Millisecond))
	st := ctrl.Stats()
	for _, k := range st.HeldKeys {
		if k == "W" || k == "A" || k == "S" || k == "D" {
			t.Fatalf("expected zero WASD movement during macro_vision_lost hold, got %v", st.HeldKeys)
		}
	}
}

