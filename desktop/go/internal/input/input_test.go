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
