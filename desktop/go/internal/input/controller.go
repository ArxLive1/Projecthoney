// Projecthoney Desktop - Non-Blocking Input Controller
// MIT License - Copyright (c) 2026 ARX

package input

import (
	"context"
	"math"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
)

const (
	defaultQueueCap  = 16
	defaultTickEvery = 50 * time.Millisecond
	targetFreshTTL   = 2 * time.Second
	maxPendingTaps   = 64
	maxPendingClicks = 16
	minTapMS         = 20
	maxTapMS         = 120
	reengageEvery    = 50
)

// Backend abstracts OS-level keyboard/mouse injection and virtual test backends.
type Backend interface {
	KeyDown(key string) error
	KeyUp(key string) error
	MouseDown(button string) error
	MouseUp(button string) error
	MoveCursor(x, y int) error
	ClickAt(x, y int, button string, holdMS int) error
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

// KeyTap describes a discrete short key press executed non-blockingly across ticks.
type KeyTap struct {
	Key string `json:"key"`
	MS  int    `json:"ms"`
}

// ClickAction describes a normalized viewport click executed non-blockingly while running.
type ClickAction struct {
	NX     float64 `json:"nx"`
	NY     float64 `json:"ny"`
	Button string  `json:"button"`
	Count  int     `json:"count"`
}

// AIGuidance carries per-frame steering, sniper hold, click actions, and discrete tap actions from AI gather.
type AIGuidance struct {
	Mode                string        `json:"mode"`
	HiveColor           string        `json:"hive_color"`
	LockedLabel         string        `json:"locked_label"`
	ActionStep          string        `json:"action_step"`
	MoveKeys            []string      `json:"move_keys"`
	TapKeys             []KeyTap      `json:"tap_keys"`
	SpeedScale          float64       `json:"speed_scale"`
	BagFillPct          float64       `json:"bag_fill_pct"`
	MacroPhase          string        `json:"macro_phase"`
	PlayerZone          string        `json:"player_zone"`
	SprinklerDetected   bool          `json:"sprinkler_detected"`
	SuppressGatherClick bool          `json:"suppress_gather_click"`
	ClickActions        []ClickAction `json:"click_actions"`
}

// StatsSnapshot represents input telemetry exposed via /api/status and /ws/ui.
type StatsSnapshot struct {
	HeldKeys          []string `json:"held_keys"`
	MouseDown         bool     `json:"mouse_down"`
	QueueDepth        int      `json:"queue_depth"`
	TicksTotal        uint64   `json:"ticks_total"`
	ActiveStep        string   `json:"active_step"`
	LastTarget        string   `json:"last_target"`
	SprinklerPlaced   bool     `json:"sprinkler_placed"`
	SprinklerDetected bool     `json:"sprinkler_detected"`
	MacroPhase        string   `json:"macro_phase"`
	PlayerZone        string   `json:"player_zone"`
	LastActionTap     string   `json:"last_action_tap"`
	ActiveHiveMode    string   `json:"active_hive_mode"`
	BagFillPct        float64  `json:"bag_fill_pct"`
}

type activeKeyTap struct {
	key   string
	until time.Time
}

type commandKind int

const (
	cmdTarget commandKind = iota + 1
	cmdAIGuidance
	cmdConfig
	cmdState
	cmdRelease
)

type command struct {
	kind             commandKind
	target           *DetectionRef
	targetAt         time.Time
	guidance         *AIGuidance
	guidanceAt       time.Time
	cfg              config.Config
	state            string
	emergencyStopped bool
}

// Controller executes non-blocking movement and gather ticks fed by a drop-oldest queue.
type Controller struct {
	backend Backend
	cmdCh   chan command

	ioMu              sync.Mutex
	mu                sync.RWMutex
	cfg               config.Config
	state             string
	emergencyStopped  bool
	ticksTotal        uint64
	activeStep        string
	lastTarget        string
	latestTarget      *DetectionRef
	latestTargetAt    time.Time
	latestGuidance    *AIGuidance
	latestGuidanceAt  time.Time
	pendingTaps       []KeyTap
	pendingClicks     []ClickAction
	activeTap         *activeKeyTap
	prevHadTap        bool
	gatherMouseActive bool
	gatherMouseTicks  int
	rapidClickPhase   bool
	winX              int
	winY              int
	winW              int
	winH              int
	winFocused        bool
	sprinklerPlaced   bool
	sprinklerDetected bool
	macroPhase        string
	playerZone        string
	lastActionTap     string
	activeHiveMode    string
	bagFillPct        float64
	patternStep       int
	tickInterval      time.Duration
}

// NewController constructs a non-blocking input controller with the supplied backend.
func NewController(backend Backend, cfg config.Config) *Controller {
	if backend == nil {
		backend = NewBackend()
	}
	hive := strings.TrimSpace(cfg.Automation.HiveColor)
	if hive == "" {
		hive = "blue"
	}
	return &Controller{
		backend:        backend,
		cmdCh:          make(chan command, defaultQueueCap),
		cfg:            cfg.Clone(),
		state:          "idle",
		activeStep:     "idle",
		activeHiveMode: hive,
		tickInterval:   defaultTickEvery,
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

// EnqueueAIGuidance submits the latest AI gather guidance and optional discrete key taps/clicks non-blockingly.
func (c *Controller) EnqueueAIGuidance(g AIGuidance) {
	cp := AIGuidance{
		Mode:                strings.TrimSpace(g.Mode),
		HiveColor:           strings.ToLower(strings.TrimSpace(g.HiveColor)),
		LockedLabel:         strings.TrimSpace(g.LockedLabel),
		ActionStep:          strings.TrimSpace(g.ActionStep),
		SpeedScale:          g.SpeedScale,
		BagFillPct:          g.BagFillPct,
		MacroPhase:          strings.TrimSpace(g.MacroPhase),
		PlayerZone:          strings.TrimSpace(g.PlayerZone),
		SprinklerDetected:   g.SprinklerDetected,
		SuppressGatherClick: g.SuppressGatherClick,
	}
	if len(g.MoveKeys) > 0 {
		cp.MoveKeys = append([]string(nil), g.MoveKeys...)
	}
	if len(g.TapKeys) > 0 {
		cp.TapKeys = append([]KeyTap(nil), g.TapKeys...)
	}
	if len(g.ClickActions) > 0 {
		cp.ClickActions = append([]ClickAction(nil), g.ClickActions...)
	}
	c.enqueue(command{
		kind:       cmdAIGuidance,
		guidance:   &cp,
		guidanceAt: time.Now(),
	})
}

// UpdateWindowRect updates the target Roblox client area rectangle used for cursor anchoring and click actions.
func (c *Controller) UpdateWindowRect(x, y, w, h int, focused bool) {
	c.mu.Lock()
	c.winX = x
	c.winY = y
	c.winW = w
	c.winH = h
	c.winFocused = focused
	c.mu.Unlock()
}

// UpdateConfig pushes an updated config snapshot to the input loop.
func (c *Controller) UpdateConfig(cfg config.Config) {
	cloned := cfg.Clone()
	c.mu.Lock()
	c.cfg = cloned.Clone()
	if strings.TrimSpace(cloned.Automation.HiveColor) != "" {
		c.activeHiveMode = strings.ToLower(strings.TrimSpace(cloned.Automation.HiveColor))
	}
	c.mu.Unlock()
	c.enqueue(command{
		kind: cmdConfig,
		cfg:  cloned,
	})
}

// SetState updates automation execution state synchronously and notifies the loop.
func (c *Controller) SetState(state string, emergencyStopped bool) {
	c.mu.Lock()
	prevState := c.state
	c.state = state
	c.emergencyStopped = emergencyStopped
	if state != "running" {
		c.activeStep = state
		c.activeTap = nil
		c.prevHadTap = false
		c.pendingTaps = nil
		c.pendingClicks = nil
		c.gatherMouseActive = false
		c.gatherMouseTicks = 0
		c.rapidClickPhase = false
		if emergencyStopped || state == "idle" || state == "emergency_stopped" || prevState == "running" && state != "paused" && state != "paused_focus_loss" {
			c.sprinklerPlaced = false
			c.sprinklerDetected = false
			c.macroPhase = ""
			c.playerZone = ""
			c.latestGuidance = nil
			c.latestGuidanceAt = time.Time{}
		}
	}
	if emergencyStopped || state == "idle" || state == "emergency_stopped" {
		c.sprinklerPlaced = false
		c.sprinklerDetected = false
		c.macroPhase = ""
		c.playerZone = ""
		c.latestGuidance = nil
		c.latestGuidanceAt = time.Time{}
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
	c.latestGuidance = nil
	c.latestGuidanceAt = time.Time{}
	c.pendingTaps = nil
	c.pendingClicks = nil
	c.activeTap = nil
	c.prevHadTap = false
	c.gatherMouseActive = false
	c.gatherMouseTicks = 0
	c.rapidClickPhase = false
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
		HeldKeys:          held,
		MouseDown:         c.backend.MouseDownState(),
		QueueDepth:        len(c.cmdCh),
		TicksTotal:        c.ticksTotal,
		ActiveStep:        c.activeStep,
		LastTarget:        c.lastTarget,
		SprinklerPlaced:   c.sprinklerPlaced,
		SprinklerDetected: c.sprinklerDetected,
		MacroPhase:        c.macroPhase,
		PlayerZone:        c.playerZone,
		LastActionTap:     c.lastActionTap,
		ActiveHiveMode:    c.activeHiveMode,
		BagFillPct:        c.bagFillPct,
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
			case cmdAIGuidance:
				if cmd.guidance == nil {
					continue
				}
				c.mu.Lock()
				c.latestGuidance = cmd.guidance
				c.latestGuidanceAt = cmd.guidanceAt
				if cmd.guidance.HiveColor != "" {
					c.activeHiveMode = cmd.guidance.HiveColor
				}
				if cmd.guidance.MacroPhase != "" {
					c.macroPhase = cmd.guidance.MacroPhase
				}
				if cmd.guidance.PlayerZone != "" {
					c.playerZone = cmd.guidance.PlayerZone
				}
				c.sprinklerDetected = cmd.guidance.SprinklerDetected
				c.bagFillPct = clampFloat(cmd.guidance.BagFillPct, 0, 100)
				if c.state == "running" && !c.emergencyStopped && len(cmd.guidance.TapKeys) > 0 {
					for _, tap := range cmd.guidance.TapKeys {
						cleanKey := strings.TrimSpace(tap.Key)
						if cleanKey == "" || len(c.pendingTaps) >= maxPendingTaps {
							continue
						}
						c.pendingTaps = append(c.pendingTaps, KeyTap{
							Key: cleanKey,
							MS:  clampInt(tap.MS, minTapMS, maxTapMS),
						})
					}
				}
				if c.state == "running" && !c.emergencyStopped && len(cmd.guidance.ClickActions) > 0 {
					for _, ca := range cmd.guidance.ClickActions {
						count := clampInt(ca.Count, 1, 5)
						btn := strings.ToLower(strings.TrimSpace(ca.Button))
						if btn == "" {
							btn = "left"
						}
						for i := 0; i < count && len(c.pendingClicks) < maxPendingClicks; i++ {
							c.pendingClicks = append(c.pendingClicks, ClickAction{
								NX:     clampFloat(ca.NX, 0, 1),
								NY:     clampFloat(ca.NY, 0, 1),
								Button: btn,
								Count:  1,
							})
						}
					}
				}
				c.mu.Unlock()
			case cmdConfig:
				c.mu.Lock()
				c.cfg = cmd.cfg.Clone()
				if strings.TrimSpace(cmd.cfg.Automation.HiveColor) != "" {
					c.activeHiveMode = strings.ToLower(strings.TrimSpace(cmd.cfg.Automation.HiveColor))
				}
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

func clampInt(v, lo, hi int) int {
	if v < lo {
		return lo
	}
	if v > hi {
		return hi
	}
	return v
}

func clampFloat(v, lo, hi float64) float64 {
	if v < lo {
		return lo
	}
	if v > hi {
		return hi
	}
	return v
}

func normalizeMoveKey(raw string, kb config.KeybindsConfig) string {
	k := strings.TrimSpace(raw)
	switch strings.ToLower(k) {
	case "w", "forward":
		return strings.TrimSpace(kb.MoveForward)
	case "a", "left":
		return strings.TrimSpace(kb.MoveLeft)
	case "s", "backward", "back":
		return strings.TrimSpace(kb.MoveBackward)
	case "d", "right":
		return strings.TrimSpace(kb.MoveRight)
	default:
		return k
	}
}

func scaleTicks(base int, speedScale float64) int {
	if base < 2 {
		base = 2
	}
	if speedScale <= 0 {
		speedScale = 1.0
	}
	scaled := int(math.Round(float64(base) / speedScale))
	if scaled < 2 {
		return 2
	}
	return scaled
}

func (c *Controller) applyTargetSteering(desiredKeys map[string]bool, target *DetectionRef, kb config.KeybindsConfig) (string, string) {
	lastTargetLabel := target.Label
	cx := target.NX + target.NW/2.0
	cy := target.NY + target.NH/2.0
	dx := cx - 0.5
	dy := cy - 0.5
	const deadzone = 0.06
	if strings.EqualFold(target.Label, "hazard") {
		if dx >= 0 {
			addKey(desiredKeys, kb.MoveLeft)
		} else {
			addKey(desiredKeys, kb.MoveRight)
		}
		if dy >= 0 {
			addKey(desiredKeys, kb.MoveForward)
		} else {
			addKey(desiredKeys, kb.MoveBackward)
		}
		return "evade:" + target.Label, lastTargetLabel
	}
	if dx < -deadzone {
		addKey(desiredKeys, kb.MoveLeft)
	} else if dx > deadzone {
		addKey(desiredKeys, kb.MoveRight)
	}
	if dy < -deadzone {
		addKey(desiredKeys, kb.MoveForward)
	} else if dy > deadzone {
		addKey(desiredKeys, kb.MoveBackward)
	}
	if len(desiredKeys) == 0 {
		addKey(desiredKeys, kb.MoveForward)
	}
	return "seek:" + target.Label, lastTargetLabel
}

func applyPatternStep(desiredKeys map[string]bool, pattern string, step, width int, speedScale float64, kb config.KeybindsConfig) string {
	baseWidth := max(4, width*2)
	widthTicks := scaleTicks(baseWidth, speedScale)
	shortTicks := scaleTicks(max(2, width/2), speedScale)

	switch strings.ToLower(strings.TrimSpace(pattern)) {
	case "stationary":
		return "stationary:hold"

	case "squares", "square":
		switch (step / widthTicks) % 4 {
		case 0:
			addKey(desiredKeys, kb.MoveForward)
			return "square:forward"
		case 1:
			addKey(desiredKeys, kb.MoveRight)
			return "square:right"
		case 2:
			addKey(desiredKeys, kb.MoveBackward)
			return "square:backward"
		default:
			addKey(desiredKeys, kb.MoveLeft)
			return "square:left"
		}

	case "snake":
		switch (step / widthTicks) % 4 {
		case 0:
			addKey(desiredKeys, kb.MoveRight)
			return "snake:right"
		case 1:
			addKey(desiredKeys, kb.MoveForward)
			return "snake:shift_up"
		case 2:
			addKey(desiredKeys, kb.MoveLeft)
			return "snake:left"
		default:
			addKey(desiredKeys, kb.MoveBackward)
			return "snake:shift_down"
		}

	case "corner_x_snake":
		switch (step / widthTicks) % 6 {
		case 0:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveLeft)
			return "corner_x_snake:corner_fl"
		case 1:
			addKey(desiredKeys, kb.MoveBackward)
			addKey(desiredKeys, kb.MoveRight)
			return "corner_x_snake:cross_br"
		case 2:
			addKey(desiredKeys, kb.MoveRight)
			return "corner_x_snake:lane_r"
		case 3:
			addKey(desiredKeys, kb.MoveForward)
			return "corner_x_snake:step_up"
		case 4:
			addKey(desiredKeys, kb.MoveLeft)
			return "corner_x_snake:lane_l"
		default:
			addKey(desiredKeys, kb.MoveBackward)
			return "corner_x_snake:step_down"
		}

	case "super_cat":
		switch (step / widthTicks) % 6 {
		case 0:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveRight)
			return "super_cat:arc_fr"
		case 1:
			addKey(desiredKeys, kb.MoveLeft)
			return "super_cat:cross_l"
		case 2:
			addKey(desiredKeys, kb.MoveBackward)
			addKey(desiredKeys, kb.MoveRight)
			return "super_cat:arc_br"
		case 3:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveLeft)
			return "super_cat:arc_fl"
		case 4:
			addKey(desiredKeys, kb.MoveRight)
			return "super_cat:cross_r"
		default:
			addKey(desiredKeys, kb.MoveBackward)
			addKey(desiredKeys, kb.MoveLeft)
			return "super_cat:arc_bl"
		}

	case "fork":
		switch (step / widthTicks) % 6 {
		case 0:
			addKey(desiredKeys, kb.MoveForward)
			return "fork:prong_left_up"
		case 1:
			addKey(desiredKeys, kb.MoveBackward)
			return "fork:prong_left_down"
		case 2:
			addKey(desiredKeys, kb.MoveRight)
			return "fork:shift_mid"
		case 3:
			addKey(desiredKeys, kb.MoveForward)
			return "fork:prong_mid_up"
		case 4:
			addKey(desiredKeys, kb.MoveRight)
			addKey(desiredKeys, kb.MoveBackward)
			return "fork:prong_right"
		default:
			addKey(desiredKeys, kb.MoveLeft)
			return "fork:return_left"
		}

	case "kettle":
		switch (step / shortTicks) % 8 {
		case 0:
			addKey(desiredKeys, kb.MoveForward)
			return "kettle:north"
		case 1:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveRight)
			return "kettle:ne"
		case 2:
			addKey(desiredKeys, kb.MoveRight)
			return "kettle:east"
		case 3:
			addKey(desiredKeys, kb.MoveBackward)
			addKey(desiredKeys, kb.MoveRight)
			return "kettle:se"
		case 4:
			addKey(desiredKeys, kb.MoveBackward)
			return "kettle:south"
		case 5:
			addKey(desiredKeys, kb.MoveBackward)
			addKey(desiredKeys, kb.MoveLeft)
			return "kettle:sw"
		case 6:
			addKey(desiredKeys, kb.MoveLeft)
			return "kettle:west"
		default:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveLeft)
			return "kettle:nw"
		}

	case "lines":
		laneCycle := widthTicks + shortTicks
		pos := step % (laneCycle * 2)
		switch {
		case pos < widthTicks:
			addKey(desiredKeys, kb.MoveRight)
			return "lines:right"
		case pos < laneCycle:
			addKey(desiredKeys, kb.MoveForward)
			return "lines:shift_up"
		case pos < laneCycle+widthTicks:
			addKey(desiredKeys, kb.MoveLeft)
			return "lines:left"
		default:
			addKey(desiredKeys, kb.MoveBackward)
			return "lines:shift_down"
		}

	case "slimline":
		slimTicks := scaleTicks(max(3, width), speedScale)
		switch (step / slimTicks) % 4 {
		case 0:
			addKey(desiredKeys, kb.MoveForward)
			return "slimline:up"
		case 1:
			addKey(desiredKeys, kb.MoveRight)
			return "slimline:nudge_r"
		case 2:
			addKey(desiredKeys, kb.MoveBackward)
			return "slimline:down"
		default:
			addKey(desiredKeys, kb.MoveLeft)
			return "slimline:nudge_l"
		}

	case "ai_gather":
		aiWidthTicks := scaleTicks(max(12, width*3), speedScale)
		switch (step / aiWidthTicks) % 4 {
		case 0:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveRight)
			return "ai_gather:sweep_fr"
		case 1:
			addKey(desiredKeys, kb.MoveBackward)
			return "ai_gather:sweep_back"
		case 2:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveLeft)
			return "ai_gather:sweep_fl"
		default:
			addKey(desiredKeys, kb.MoveBackward)
			return "ai_gather:sweep_return"
		}

	default: // e_lol default sweeping pattern
		switch (step / widthTicks) % 4 {
		case 0:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveRight)
			return "e_lol:sweep_fr"
		case 1:
			addKey(desiredKeys, kb.MoveBackward)
			return "e_lol:sweep_back"
		case 2:
			addKey(desiredKeys, kb.MoveForward)
			addKey(desiredKeys, kb.MoveLeft)
			return "e_lol:sweep_fl"
		default:
			addKey(desiredKeys, kb.MoveBackward)
			return "e_lol:return"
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
	guidance := c.latestGuidance
	guidanceAt := c.latestGuidanceAt
	step := c.patternStep
	winX, winY, winW, winH := c.winX, c.winY, c.winW, c.winH
	curTap := c.activeTap
	tapExpired := false
	var nextTap *KeyTap
	var nextClick *ClickAction
	if curTap != nil && !now.Before(curTap.until) {
		c.activeTap = nil
		curTap = nil
		tapExpired = true
	}
	if curTap == nil && len(c.pendingTaps) > 0 && !estop && state == "running" {
		t := c.pendingTaps[0]
		c.pendingTaps = c.pendingTaps[1:]
		nextTap = &t
	}
	if len(c.pendingClicks) > 0 && !estop && state == "running" {
		ca := c.pendingClicks[0]
		c.pendingClicks = c.pendingClicks[1:]
		nextClick = &ca
	}
	tapJustFinished := (tapExpired || c.prevHadTap) && curTap == nil && nextTap == nil
	c.mu.Unlock()

	if estop || state != "running" {
		if (estop || state == "paused_focus_loss" || cfg.Safety.ReleaseInputsOnPause || state == "idle") &&
			(c.backend.MouseDownState() || len(c.backend.HeldKeys()) > 0) {
			_ = c.backend.ReleaseAll()
		}
		c.mu.Lock()
		c.activeStep = state
		c.gatherMouseActive = false
		c.gatherMouseTicks = 0
		c.rapidClickPhase = false
		c.mu.Unlock()
		return
	}

	desiredKeys := make(map[string]bool)
	stepLabel := "pattern:" + cfg.Automation.Pattern
	lastTargetLabel := ""
	hiveMode := strings.ToLower(strings.TrimSpace(cfg.Automation.HiveColor))
	if hiveMode == "" {
		hiveMode = "blue"
	}

	freshGuidance := guidance != nil && !guidanceAt.IsZero() && now.Sub(guidanceAt) <= targetFreshTTL
	freshTarget := target != nil && !targetAt.IsZero() && now.Sub(targetAt) <= targetFreshTTL

	speedScale := 1.0
	if freshGuidance && guidance.SpeedScale > 0 {
		speedScale = clampFloat(guidance.SpeedScale, 0.35, 3.0)
	} else if cfg.Automation.HasteCompensation && cfg.Automation.MoveSpeed > 0 {
		speedScale = clampFloat(cfg.Automation.MoveSpeed/28.0, 0.5, 2.5)
	}

	if strings.EqualFold(cfg.Automation.Pattern, "ai_gather") {
		if freshGuidance {
			if guidance.HiveColor != "" {
				hiveMode = guidance.HiveColor
			}
			lastTargetLabel = guidance.LockedLabel
			stepLabel = guidance.ActionStep
			if stepLabel == "" {
				stepLabel = "ai_gather:active"
			}
			if len(guidance.MoveKeys) > 0 && !isIntentionalHoldStep(stepLabel, guidance.MacroPhase) {
				for _, raw := range guidance.MoveKeys {
					addKey(desiredKeys, normalizeMoveKey(raw, cfg.Keybinds))
				}
			} else if isIntentionalHoldStep(stepLabel, guidance.MacroPhase) {
				// Never apply movement keys during a vision_lost safety hold.
				if !strings.Contains(strings.ToLower(stepLabel), "vision_lost") {
					// Intentional hold / macro phase: keep movement keys empty unless explicitly requested.
					for _, raw := range guidance.MoveKeys {
						addKey(desiredKeys, normalizeMoveKey(raw, cfg.Keybinds))
					}
				}
			} else if cfg.Automation.SeekDetectedTokens && freshTarget {
				stepLabel, lastTargetLabel = c.applyTargetSteering(desiredKeys, target, cfg.Keybinds)
			} else {
				stepLabel = applyPatternStep(desiredKeys, "ai_gather", step, cfg.Automation.PatternWidth, speedScale, cfg.Keybinds)
			}
		} else if cfg.Automation.SeekDetectedTokens && freshTarget {
			stepLabel, lastTargetLabel = c.applyTargetSteering(desiredKeys, target, cfg.Keybinds)
		} else {
			stepLabel = applyPatternStep(desiredKeys, "ai_gather", step, cfg.Automation.PatternWidth, speedScale, cfg.Keybinds)
		}
	} else if cfg.Automation.SeekDetectedTokens && freshTarget {
		stepLabel, lastTargetLabel = c.applyTargetSteering(desiredKeys, target, cfg.Keybinds)
	} else {
		stepLabel = applyPatternStep(desiredKeys, cfg.Automation.Pattern, step, cfg.Automation.PatternWidth, speedScale, cfg.Keybinds)
	}

	var startedTap *activeKeyTap
	var tapLabel string
	var placedSprinkler bool
	if nextTap != nil {
		ms := clampInt(nextTap.MS, minTapMS, maxTapMS)
		startedTap = &activeKeyTap{
			key:   nextTap.Key,
			until: now.Add(time.Duration(ms) * time.Millisecond),
		}
		tapLabel = nextTap.Key
		if cfg.Automation.AutoSprinkler && nextTap.Key == strconv.Itoa(cfg.Automation.SprinklerSlot) {
			placedSprinkler = true
		}
		addKey(desiredKeys, nextTap.Key)
	} else if curTap != nil {
		addKey(desiredKeys, curTap.key)
	}

	leftClickMode := strings.ToLower(strings.TrimSpace(cfg.Automation.LeftClickMode))
	if leftClickMode == "" {
		leftClickMode = "hold_reengage"
	}
	suppressGather := freshGuidance && guidance.SuppressGatherClick
	wantGatherMouse := cfg.Automation.MouseHoldGather && leftClickMode != "off" && !suppressGather

	if !c.syncKeysAndMouse(desiredKeys, wantGatherMouse, leftClickMode, tapJustFinished, nextClick, winX, winY, winW, winH) {
		return
	}

	c.mu.Lock()
	c.ticksTotal++
	c.patternStep = step + 1
	c.activeStep = stepLabel
	c.activeHiveMode = hiveMode
	c.prevHadTap = startedTap != nil || curTap != nil
	if lastTargetLabel != "" {
		c.lastTarget = lastTargetLabel
	}
	if startedTap != nil {
		c.activeTap = startedTap
		c.lastActionTap = tapLabel
	}
	if placedSprinkler {
		c.sprinklerPlaced = true
	}
	c.mu.Unlock()
}

func (c *Controller) syncKeysAndMouse(
	desired map[string]bool,
	wantMouse bool,
	leftClickMode string,
	tapJustFinished bool,
	pendingClick *ClickAction,
	winX, winY, winW, winH int,
) bool {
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

	if pendingClick != nil {
		if c.backend.MouseDownState() {
			_ = c.backend.MouseUp("left")
		}
		c.mu.Lock()
		c.gatherMouseActive = false
		c.gatherMouseTicks = 0
		c.rapidClickPhase = false
		c.mu.Unlock()

		if winW > 100 && winH > 100 {
			px := winX + int(math.Round(clampFloat(pendingClick.NX, 0, 1)*float64(winW)))
			py := winY + int(math.Round(clampFloat(pendingClick.NY, 0, 1)*float64(winH)))
			btn := strings.ToLower(strings.TrimSpace(pendingClick.Button))
			if btn == "" {
				btn = "left"
			}
			_ = c.backend.ClickAt(px, py, btn, 40)
		}
		return true
	}

	mouseNow := c.backend.MouseDownState()
	if !wantMouse {
		if mouseNow {
			_ = c.backend.MouseUp("left")
		}
		c.mu.Lock()
		c.gatherMouseActive = false
		c.gatherMouseTicks = 0
		c.rapidClickPhase = false
		c.mu.Unlock()
		return true
	}

	c.mu.Lock()
	firstEngage := !c.gatherMouseActive
	if firstEngage {
		c.gatherMouseActive = true
		c.gatherMouseTicks = 0
		c.rapidClickPhase = false
	}
	c.gatherMouseTicks++
	tickNum := c.gatherMouseTicks
	rapidDownNext := !c.rapidClickPhase
	if leftClickMode == "rapid_click" {
		c.rapidClickPhase = rapidDownNext
	}
	c.mu.Unlock()

	if firstEngage && winW > 100 && winH > 100 {
		_ = c.backend.MoveCursor(winX+winW/2, winY+int(float64(winH)*0.56))
	}

	switch leftClickMode {
	case "rapid_click":
		if rapidDownNext {
			_ = c.backend.MouseDown("left")
		} else {
			_ = c.backend.MouseUp("left")
		}
	default: // "hold_reengage"
		if tapJustFinished || (tickNum > 1 && tickNum%reengageEvery == 0) {
			if mouseNow {
				_ = c.backend.MouseUp("left")
			}
			_ = c.backend.MouseDown("left")
		} else if !mouseNow {
			_ = c.backend.MouseDown("left")
		}
	}
	return true
}

func addKey(m map[string]bool, key string) {
	k := strings.TrimSpace(key)
	if k != "" {
		m[k] = true
	}
}

func isIntentionalHoldStep(actionStep, macroPhase string) bool {
	step := strings.ToLower(strings.TrimSpace(actionStep))
	phase := strings.ToLower(strings.TrimSpace(macroPhase))
	if strings.HasPrefix(step, "ai_hold:") ||
		strings.HasPrefix(step, "macro_") ||
		strings.Contains(step, "vision_lost") ||
		step == "ai_convert_bag" ||
		step == "idle" {
		return true
	}
	return phase != "" && phase != "gather" && phase != "gathering"
}

