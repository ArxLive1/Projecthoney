// Projecthoney Desktop - Non-Blocking Input Controller
// MIT License - Copyright (c) 2026 ARX

package input

import (
	"context"
	"strings"
	"sync"
	"time"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
)

const (
	defaultQueueCap  = 16
	defaultTickEvery = 50 * time.Millisecond
	targetFreshTTL   = 2 * time.Second
)

// Backend abstracts OS-level keyboard/mouse injection and virtual test backends.
type Backend interface {
	KeyDown(key string) error
	KeyUp(key string) error
	MouseDown(button string) error
	MouseUp(button string) error
	ReleaseAll() error
	HeldKeys() []string
	MouseDownState() bool
}

// DetectionRef describes a prioritized vision target passed to the input loop.
type DetectionRef struct {
	Label      string  `json:"label"`
	Confidence float64 `json:"confidence"`
	NX         float64 `json:"nx"`
	NY         float64 `json:"ny"`
	NW         float64 `json:"nw"`
	NH         float64 `json:"nh"`
	Region     string  `json:"region"`
}

// StatsSnapshot represents input telemetry exposed via /api/status and /ws/ui.
type StatsSnapshot struct {
	HeldKeys   []string `json:"held_keys"`
	MouseDown  bool     `json:"mouse_down"`
	QueueDepth int      `json:"queue_depth"`
	TicksTotal uint64   `json:"ticks_total"`
	ActiveStep string   `json:"active_step"`
	LastTarget string   `json:"last_target"`
}

type commandKind int

const (
	cmdTarget commandKind = iota + 1
	cmdConfig
	cmdState
	cmdRelease
)

type command struct {
	kind             commandKind
	target           *DetectionRef
	targetAt         time.Time
	cfg              config.Config
	state            string
	emergencyStopped bool
}

// Controller executes non-blocking movement and gather ticks fed by a drop-oldest queue.
type Controller struct {
	backend Backend
	cmdCh   chan command

	ioMu             sync.Mutex
	mu               sync.RWMutex
	cfg              config.Config
	state            string
	emergencyStopped bool
	ticksTotal       uint64
	activeStep       string
	lastTarget       string
	latestTarget     *DetectionRef
	latestTargetAt   time.Time
	patternStep      int
	tickInterval     time.Duration
}

// NewController constructs a non-blocking input controller with the supplied backend.
func NewController(backend Backend, cfg config.Config) *Controller {
	if backend == nil {
		backend = NewBackend()
	}
	return &Controller{
		backend:      backend,
		cmdCh:        make(chan command, defaultQueueCap),
		cfg:          cfg.Clone(),
		state:        "idle",
		activeStep:   "idle",
		tickInterval: defaultTickEvery,
	}
}

// enqueue pushes a command without blocking, dropping the oldest queued command when full.
func (c *Controller) enqueue(cmd command) {
	select {
	case c.cmdCh <- cmd:
		return
	default:
	}
	// Drop oldest item and attempt non-blocking insert of latest state.
	select {
	case <-c.cmdCh:
	default:
	}
	select {
	case c.cmdCh <- cmd:
	default:
	}
}

// EnqueueTarget submits the latest highest-priority detected object non-blockingly.
func (c *Controller) EnqueueTarget(ref *DetectionRef) {
	var cp *DetectionRef
	if ref != nil {
		v := *ref
		cp = &v
	}
	c.enqueue(command{
		kind:     cmdTarget,
		target:   cp,
		targetAt: time.Now(),
	})
}

// UpdateConfig pushes an updated config snapshot to the input loop.
func (c *Controller) UpdateConfig(cfg config.Config) {
	cloned := cfg.Clone()
	c.mu.Lock()
	c.cfg = cloned.Clone()
	c.mu.Unlock()
	c.enqueue(command{
		kind: cmdConfig,
		cfg:  cloned,
	})
}

// SetState updates automation execution state synchronously and notifies the loop.
func (c *Controller) SetState(state string, emergencyStopped bool) {
	c.mu.Lock()
	c.state = state
	c.emergencyStopped = emergencyStopped
	if state != "running" {
		c.activeStep = state
	}
	c.mu.Unlock()
	c.enqueue(command{
		kind:             cmdState,
		state:            state,
		emergencyStopped: emergencyStopped,
	})
}

// FlushQueue drains all buffered commands immediately without blocking.
func (c *Controller) FlushQueue() {
	for {
		select {
		case <-c.cmdCh:
		default:
			return
		}
	}
}

// ReleaseAll flushes pending commands and immediately releases every held key and mouse button.
func (c *Controller) ReleaseAll() error {
	c.FlushQueue()
	c.ioMu.Lock()
	defer c.ioMu.Unlock()
	c.mu.Lock()
	c.latestTarget = nil
	c.latestTargetAt = time.Time{}
	if c.state != "running" {
		c.activeStep = c.state
	} else {
		c.activeStep = "released"
	}
	c.mu.Unlock()
	return c.backend.ReleaseAll()
}

// Stats returns a thread-safe snapshot of input state and queue health.
func (c *Controller) Stats() StatsSnapshot {
	held := c.backend.HeldKeys()
	if held == nil {
		held = []string{}
	}
	c.mu.RLock()
	snap := StatsSnapshot{
		HeldKeys:   held,
		MouseDown:  c.backend.MouseDownState(),
		QueueDepth: len(c.cmdCh),
		TicksTotal: c.ticksTotal,
		ActiveStep: c.activeStep,
		LastTarget: c.lastTarget,
	}
	c.mu.RUnlock()
	return snap
}

// Run drives the fixed-interval input tick loop until ctx is canceled.
func (c *Controller) Run(ctx context.Context) {
	ticker := time.NewTicker(c.tickInterval)
	defer ticker.Stop()
	defer func() {
		_ = c.ReleaseAll()
	}()

	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			c.drainCommands()
			c.stepOnce(time.Now())
		}
	}
}

func (c *Controller) drainCommands() {
	for {
		select {
		case cmd := <-c.cmdCh:
			switch cmd.kind {
			case cmdTarget:
				c.mu.Lock()
				c.latestTarget = cmd.target
				c.latestTargetAt = cmd.targetAt
				c.mu.Unlock()
			case cmdConfig:
				c.mu.Lock()
				c.cfg = cmd.cfg.Clone()
				c.mu.Unlock()
			case cmdState:
				// SetState updates state synchronously under mu; waking via queue avoids stale overwrites.
			case cmdRelease:
				c.ioMu.Lock()
				_ = c.backend.ReleaseAll()
				c.ioMu.Unlock()
			}
		default:
			return
		}
	}
}

func (c *Controller) stepOnce(now time.Time) {
	c.mu.Lock()
	state := c.state
	estop := c.emergencyStopped
	cfg := c.cfg.Clone()
	target := c.latestTarget
	targetAt := c.latestTargetAt
	step := c.patternStep
	c.mu.Unlock()

	if estop || state != "running" {
		if estop || state == "paused_focus_loss" || cfg.Safety.ReleaseInputsOnPause || state == "idle" {
			_ = c.backend.ReleaseAll()
		}
		c.mu.Lock()
		c.activeStep = state
		c.mu.Unlock()
		return
	}

	desiredKeys := make(map[string]bool)
	stepLabel := "pattern:" + cfg.Automation.Pattern
	lastTargetLabel := ""

	if cfg.Automation.SeekDetectedTokens && target != nil && !targetAt.IsZero() && now.Sub(targetAt) <= targetFreshTTL {
		lastTargetLabel = target.Label
		cx := target.NX + target.NW/2.0
		cy := target.NY + target.NH/2.0
		dx := cx - 0.5
		dy := cy - 0.5
		const deadzone = 0.06
		if strings.EqualFold(target.Label, "hazard") {
			// Evade hazards away from center.
			stepLabel = "evade:" + target.Label
			if dx >= 0 {
				addKey(desiredKeys, cfg.Keybinds.MoveLeft)
			} else {
				addKey(desiredKeys, cfg.Keybinds.MoveRight)
			}
			if dy >= 0 {
				addKey(desiredKeys, cfg.Keybinds.MoveForward)
			} else {
				addKey(desiredKeys, cfg.Keybinds.MoveBackward)
			}
		} else {
			stepLabel = "seek:" + target.Label
			if dx < -deadzone {
				addKey(desiredKeys, cfg.Keybinds.MoveLeft)
			} else if dx > deadzone {
				addKey(desiredKeys, cfg.Keybinds.MoveRight)
			}
			if dy < -deadzone {
				addKey(desiredKeys, cfg.Keybinds.MoveForward)
			} else if dy > deadzone {
				addKey(desiredKeys, cfg.Keybinds.MoveBackward)
			}
			if len(desiredKeys) == 0 {
				addKey(desiredKeys, cfg.Keybinds.MoveForward)
			}
		}
	} else {
		widthTicks := max(4, cfg.Automation.PatternWidth*2)
		phase := (step / widthTicks) % 4
		switch strings.ToLower(cfg.Automation.Pattern) {
		case "squares", "square":
			switch phase {
			case 0:
				addKey(desiredKeys, cfg.Keybinds.MoveForward)
				stepLabel = "square:forward"
			case 1:
				addKey(desiredKeys, cfg.Keybinds.MoveRight)
				stepLabel = "square:right"
			case 2:
				addKey(desiredKeys, cfg.Keybinds.MoveBackward)
				stepLabel = "square:backward"
			default:
				addKey(desiredKeys, cfg.Keybinds.MoveLeft)
				stepLabel = "square:left"
			}
		case "snake":
			switch phase {
			case 0:
				addKey(desiredKeys, cfg.Keybinds.MoveRight)
				stepLabel = "snake:right"
			case 1:
				addKey(desiredKeys, cfg.Keybinds.MoveForward)
				stepLabel = "snake:shift_up"
			case 2:
				addKey(desiredKeys, cfg.Keybinds.MoveLeft)
				stepLabel = "snake:left"
			default:
				addKey(desiredKeys, cfg.Keybinds.MoveBackward)
				stepLabel = "snake:shift_down"
			}
		default: // e_lol default sweeping pattern
			switch phase {
			case 0:
				addKey(desiredKeys, cfg.Keybinds.MoveForward)
				addKey(desiredKeys, cfg.Keybinds.MoveRight)
				stepLabel = "e_lol:sweep_fr"
			case 1:
				addKey(desiredKeys, cfg.Keybinds.MoveBackward)
				stepLabel = "e_lol:sweep_back"
			case 2:
				addKey(desiredKeys, cfg.Keybinds.MoveForward)
				addKey(desiredKeys, cfg.Keybinds.MoveLeft)
				stepLabel = "e_lol:sweep_fl"
			default:
				addKey(desiredKeys, cfg.Keybinds.MoveBackward)
				stepLabel = "e_lol:return"
			}
		}
	}

	if !c.syncKeysAndMouse(desiredKeys, cfg.Automation.MouseHoldGather) {
		return
	}

	c.mu.Lock()
	c.ticksTotal++
	c.patternStep = step + 1
	c.activeStep = stepLabel
	if lastTargetLabel != "" {
		c.lastTarget = lastTargetLabel
	}
	c.mu.Unlock()
}

func (c *Controller) syncKeysAndMouse(desired map[string]bool, wantMouse bool) bool {
	c.ioMu.Lock()
	defer c.ioMu.Unlock()

	c.mu.RLock()
	active := !c.emergencyStopped && c.state == "running"
	c.mu.RUnlock()
	if !active {
		return false
	}

	currentlyHeld := c.backend.HeldKeys()
	heldSet := make(map[string]bool, len(currentlyHeld))
	for _, k := range currentlyHeld {
		heldSet[k] = true
		if !desired[k] {
			_ = c.backend.KeyUp(k)
		}
	}
	for k := range desired {
		if !heldSet[k] {
			_ = c.backend.KeyDown(k)
		}
	}
	mouseNow := c.backend.MouseDownState()
	if wantMouse && !mouseNow {
		_ = c.backend.MouseDown("left")
	} else if !wantMouse && mouseNow {
		_ = c.backend.MouseUp("left")
	}
	return true
}

func addKey(m map[string]bool, key string) {
	k := strings.TrimSpace(key)
	if k != "" {
		m[k] = true
	}
}
