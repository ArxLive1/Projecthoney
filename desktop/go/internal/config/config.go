// Projecthoney Desktop - External Configuration
// MIT License - Copyright (c) 2026 ARX

package config

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

const (
	DefaultAppName = "Projecthoney Desktop"
	DefaultVersion = "0.5.0-alpha"
	DefaultCredits = "ARX"
)

// AppConfig defines server and application metadata settings.
type AppConfig struct {
	Name           string `json:"name"`
	Version        string `json:"version"`
	Credits        string `json:"credits"`
	Host           string `json:"host"`
	Port           int    `json:"port"`
	OpenGUIOnStart bool   `json:"open_gui_on_start"`
}

// KeybindsConfig defines global safety and movement key bindings.
type KeybindsConfig struct {
	EmergencyStop string `json:"emergency_stop"`
	TogglePause   string `json:"toggle_pause"`
	ToggleOverlay string `json:"toggle_overlay"`
	MoveForward   string `json:"move_forward"`
	MoveLeft      string `json:"move_left"`
	MoveBackward  string `json:"move_backward"`
	MoveRight     string `json:"move_right"`
	Jump          string `json:"jump"`
	Interact      string `json:"interact"`
	CameraLeft    string `json:"camera_left"`
	CameraRight   string `json:"camera_right"`
}

// SafetyConfig defines focus-loss and target window safety guards.
type SafetyConfig struct {
	PauseOnFocusLoss     bool     `json:"pause_on_focus_loss"`
	AutoResumeOnFocus    bool     `json:"auto_resume_on_focus"`
	ReleaseInputsOnPause bool     `json:"release_inputs_on_pause"`
	RobloxWindowTitles   []string `json:"roblox_window_titles"`
	RobloxProcessNames   []string `json:"roblox_process_names"`
}

// VisionConfig defines capture, detector, and overlay parameters.
type VisionConfig struct {
	ConfidenceThreshold float64 `json:"confidence_threshold"`
	IoUThreshold        float64 `json:"iou_threshold"`
	TargetFPS           int     `json:"target_fps"`
	ModelPath           string  `json:"model_path"`
	HybridCVFallback    bool    `json:"hybrid_cv_fallback"`
	OverlayEnabled      bool    `json:"overlay_enabled"`
	OverlayOpacity      float64 `json:"overlay_opacity"`
	CaptureSource       string  `json:"capture_source"`
}

// ScreenRegion defines a normalized ROI rectangle within the Roblox client area.
type ScreenRegion struct {
	Label   string  `json:"label"`
	Enabled bool    `json:"enabled"`
	X       float64 `json:"x"`
	Y       float64 `json:"y"`
	W       float64 `json:"w"`
	H       float64 `json:"h"`
}

// AutomationConfig defines pattern movement and target-seeking behavior.
type AutomationConfig struct {
	Pattern            string   `json:"pattern"`
	PatternWidth       int      `json:"pattern_width"`
	MoveSpeed          float64  `json:"move_speed"`
	MouseHoldGather    bool     `json:"mouse_hold_gather"`
	SeekDetectedTokens bool     `json:"seek_detected_tokens"`
	TargetPriority     []string `json:"target_priority"`
}

// Config is the root external JSON schema stored in desktop/config.json.
type Config struct {
	App           AppConfig               `json:"app"`
	Keybinds      KeybindsConfig          `json:"keybinds"`
	Safety        SafetyConfig            `json:"safety"`
	Vision        VisionConfig            `json:"vision"`
	ScreenRegions map[string]ScreenRegion `json:"screen_regions"`
	Automation    AutomationConfig        `json:"automation"`
}

// Default returns a fresh copy of the default Projecthoney Desktop config.
func Default() Config {
	return Config{
		App: AppConfig{
			Name:           DefaultAppName,
			Version:        DefaultVersion,
			Credits:        DefaultCredits,
			Host:           "127.0.0.1",
			Port:           8787,
			OpenGUIOnStart: true,
		},
		Keybinds: KeybindsConfig{
			EmergencyStop: "F3",
			TogglePause:   "F1",
			ToggleOverlay: "F2",
			MoveForward:   "W",
			MoveLeft:      "A",
			MoveBackward:  "S",
			MoveRight:     "D",
			Jump:          "Space",
			Interact:      "E",
			CameraLeft:    ",",
			CameraRight:   ".",
		},
		Safety: SafetyConfig{
			PauseOnFocusLoss:     true,
			AutoResumeOnFocus:    false,
			ReleaseInputsOnPause: true,
			RobloxWindowTitles:   []string{"Roblox"},
			RobloxProcessNames:   []string{"RobloxPlayerBeta.exe", "Windows10Universal.exe"},
		},
		Vision: VisionConfig{
			ConfidenceThreshold: 0.40,
			IoUThreshold:        0.45,
			TargetFPS:           30,
			ModelPath:           "../models/yolov8n_bss.onnx",
			HybridCVFallback:    true,
			OverlayEnabled:      false,
			OverlayOpacity:      0.88,
			CaptureSource:       "roblox",
		},
		ScreenRegions: map[string]ScreenRegion{
			"active_capture": {
				Label:   "Full Roblox Client Area",
				Enabled: true,
				X:       0.0,
				Y:       0.0,
				W:       1.0,
				H:       1.0,
			},
			"field_play_area": {
				Label:   "Field & Token Detection Zone",
				Enabled: true,
				X:       0.06,
				Y:       0.14,
				W:       0.88,
				H:       0.74,
			},
			"top_hud_bars": {
				Label:   "Pollen & Health HUD Strip",
				Enabled: true,
				X:       0.20,
				Y:       0.01,
				W:       0.60,
				H:       0.09,
			},
			"hotbar_slots": {
				Label:   "Bottom Action Hotbar",
				Enabled: true,
				X:       0.25,
				Y:       0.89,
				W:       0.50,
				H:       0.10,
			},
		},
		Automation: AutomationConfig{
			Pattern:            "e_lol",
			PatternWidth:       5,
			MoveSpeed:          28.0,
			MouseHoldGather:    true,
			SeekDetectedTokens: true,
			TargetPriority: []string{
				"token_link",
				"ability_token",
				"rare_drop",
				"beesmas_snowflake",
				"pollen_bubble",
				"hazard",
			},
		},
	}
}

// Clone returns a deep copy safe to mutate concurrently.
func (c Config) Clone() Config {
	out := c
	if c.Safety.RobloxWindowTitles != nil {
		out.Safety.RobloxWindowTitles = append([]string(nil), c.Safety.RobloxWindowTitles...)
	}
	if c.Safety.RobloxProcessNames != nil {
		out.Safety.RobloxProcessNames = append([]string(nil), c.Safety.RobloxProcessNames...)
	}
	if c.Automation.TargetPriority != nil {
		out.Automation.TargetPriority = append([]string(nil), c.Automation.TargetPriority...)
	}
	if c.ScreenRegions != nil {
		out.ScreenRegions = make(map[string]ScreenRegion, len(c.ScreenRegions))
		for k, v := range c.ScreenRegions {
			out.ScreenRegions[k] = v
		}
	}
	return out
}

// Normalize fills blank metadata fields without overriding valid user settings.
func (c *Config) Normalize() {
	if strings.TrimSpace(c.App.Name) == "" {
		c.App.Name = DefaultAppName
	}
	if strings.TrimSpace(c.App.Version) == "" {
		c.App.Version = DefaultVersion
	}
	if strings.TrimSpace(c.App.Credits) == "" {
		c.App.Credits = DefaultCredits
	}
	if strings.TrimSpace(c.App.Host) == "" {
		c.App.Host = "127.0.0.1"
	}
	if strings.TrimSpace(c.Vision.CaptureSource) == "" {
		c.Vision.CaptureSource = "roblox"
	} else {
		c.Vision.CaptureSource = strings.ToLower(strings.TrimSpace(c.Vision.CaptureSource))
	}
	if strings.TrimSpace(c.Automation.Pattern) == "" {
		c.Automation.Pattern = "e_lol"
	}
	if c.ScreenRegions == nil {
		c.ScreenRegions = Default().ScreenRegions
	}
}

// Validate checks bounds and required fields before applying or persisting config.
func (c Config) Validate() error {
	if c.App.Port < 1 || c.App.Port > 65535 {
		return fmt.Errorf("app.port must be between 1 and 65535, got %d", c.App.Port)
	}
	if strings.TrimSpace(c.App.Host) == "" {
		return errors.New("app.host must not be empty")
	}
	if strings.TrimSpace(c.Keybinds.EmergencyStop) == "" {
		return errors.New("keybinds.emergency_stop must not be empty")
	}
	if strings.TrimSpace(c.Keybinds.TogglePause) == "" {
		return errors.New("keybinds.toggle_pause must not be empty")
	}
	if strings.TrimSpace(c.Keybinds.ToggleOverlay) == "" {
		return errors.New("keybinds.toggle_overlay must not be empty")
	}
	if c.Vision.ConfidenceThreshold < 0.0 || c.Vision.ConfidenceThreshold > 1.0 {
		return fmt.Errorf("vision.confidence_threshold must be in [0.0, 1.0], got %v", c.Vision.ConfidenceThreshold)
	}
	if c.Vision.IoUThreshold < 0.0 || c.Vision.IoUThreshold > 1.0 {
		return fmt.Errorf("vision.iou_threshold must be in [0.0, 1.0], got %v", c.Vision.IoUThreshold)
	}
	if c.Vision.TargetFPS < 1 || c.Vision.TargetFPS > 240 {
		return fmt.Errorf("vision.target_fps must be in [1, 240], got %d", c.Vision.TargetFPS)
	}
	if c.Vision.OverlayOpacity < 0.0 || c.Vision.OverlayOpacity > 1.0 {
		return fmt.Errorf("vision.overlay_opacity must be in [0.0, 1.0], got %v", c.Vision.OverlayOpacity)
	}
	switch strings.ToLower(strings.TrimSpace(c.Vision.CaptureSource)) {
	case "roblox", "synthetic", "auto":
	default:
		return fmt.Errorf("vision.capture_source must be one of roblox, synthetic, auto; got %q", c.Vision.CaptureSource)
	}
	if len(c.ScreenRegions) == 0 {
		return errors.New("screen_regions must contain at least one region")
	}
	const eps = 1e-6
	for name, r := range c.ScreenRegions {
		if strings.TrimSpace(name) == "" {
			return errors.New("screen_regions key must not be empty")
		}
		if r.X < -eps || r.Y < -eps || r.W <= 0 || r.H <= 0 || r.X+r.W > 1.0+1e-3 || r.Y+r.H > 1.0+1e-3 {
			return fmt.Errorf("screen_regions.%s out of normalized [0,1] bounds: x=%v y=%v w=%v h=%v", name, r.X, r.Y, r.W, r.H)
		}
	}
	if c.Automation.PatternWidth < 1 || c.Automation.PatternWidth > 30 {
		return fmt.Errorf("automation.pattern_width must be in [1, 30], got %d", c.Automation.PatternWidth)
	}
	if c.Automation.MoveSpeed <= 0 || c.Automation.MoveSpeed > 200 {
		return fmt.Errorf("automation.move_speed must be in (0, 200], got %v", c.Automation.MoveSpeed)
	}
	return nil
}

// ParseJSON unmarshals JSON overlaid onto Default() so omitted fields keep safe defaults.
func ParseJSON(data []byte) (Config, error) {
	cfg := Default()
	if err := json.Unmarshal(data, &cfg); err != nil {
		return Config{}, fmt.Errorf("invalid config JSON: %w", err)
	}
	cfg.Normalize()
	if err := cfg.Validate(); err != nil {
		return Config{}, err
	}
	return cfg, nil
}

// Load reads, merges onto defaults, and validates config JSON from path.
func Load(path string) (Config, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return Config{}, err
	}
	return ParseJSON(data)
}

// LoadOrCreate loads config from path, or creates it atomically with defaults if missing.
func LoadOrCreate(path string) (Config, error) {
	cfg, err := Load(path)
	if err == nil {
		return cfg, nil
	}
	if !errors.Is(err, os.ErrNotExist) {
		return Config{}, err
	}
	def := Default()
	if saveErr := SaveAtomic(path, def); saveErr != nil {
		return Config{}, saveErr
	}
	return def, nil
}

// SaveAtomic validates and writes cfg via temp-file + sync + rename.
func SaveAtomic(path string, cfg Config) error {
	cfg.Normalize()
	if err := cfg.Validate(); err != nil {
		return err
	}
	payload, err := json.MarshalIndent(cfg, "", "  ")
	if err != nil {
		return fmt.Errorf("marshal config: %w", err)
	}
	payload = append(payload, '\n')

	dir := filepath.Dir(path)
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return fmt.Errorf("create config dir: %w", err)
	}
	tmp, err := os.CreateTemp(dir, ".projecthoney-config-*.tmp")
	if err != nil {
		return fmt.Errorf("create temp config file: %w", err)
	}
	tmpPath := tmp.Name()
	cleanup := true
	defer func() {
		if cleanup {
			_ = os.Remove(tmpPath)
		}
	}()

	if _, err := tmp.Write(payload); err != nil {
		_ = tmp.Close()
		return fmt.Errorf("write temp config: %w", err)
	}
	if err := tmp.Sync(); err != nil {
		_ = tmp.Close()
		return fmt.Errorf("sync temp config: %w", err)
	}
	if err := tmp.Close(); err != nil {
		return fmt.Errorf("close temp config: %w", err)
	}
	if err := os.Rename(tmpPath, path); err != nil {
		return fmt.Errorf("atomic rename config: %w", err)
	}
	cleanup = false
	return nil
}
