// Projecthoney Desktop - External Configuration
// MIT License - Copyright (c) 2026 ARX

package config

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"strings"
)

const (
	DefaultAppName = "Projecthoney Desktop"
	DefaultVersion = "0.10.0-alpha"
	DefaultCredits = "ARX"
)

// AppConfig defines server and application metadata settings.
type AppConfig struct {
	Name            string `json:"name"`
	Version         string `json:"version"`
	Credits         string `json:"credits"`
	Host            string `json:"host"`
	Port            int    `json:"port"`
	OpenGUIOnStart  bool   `json:"open_gui_on_start"`
	MinimizeOnStart bool   `json:"minimize_on_start"`
	AlwaysOnTop     bool   `json:"always_on_top"`
	CompactMode     bool   `json:"compact_mode"`
	WindowWidth     int    `json:"window_width"`
	WindowHeight    int    `json:"window_height"`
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

// SafetyConfig defines focus-loss, session isolation, UI, and target window safety guards.
type SafetyConfig struct {
	PauseOnFocusLoss       bool     `json:"pause_on_focus_loss"`
	AutoResumeOnFocus      bool     `json:"auto_resume_on_focus"`
	ReleaseInputsOnPause   bool     `json:"release_inputs_on_pause"`
	CurrentSessionOnly     bool     `json:"current_session_only"`
	ShiftLockGuard         bool     `json:"shift_lock_guard"`
	CloseMenusBeforeTravel bool     `json:"close_menus_before_travel"`
	DisconnectGraceSec     int      `json:"disconnect_grace_sec"`
	RobloxWindowTitles     []string `json:"roblox_window_titles"`
	RobloxProcessNames     []string `json:"roblox_process_names"`
}

// VisionConfig defines capture, detector, and overlay parameters.
type VisionConfig struct {
	ConfidenceThreshold   float64 `json:"confidence_threshold"`
	IoUThreshold          float64 `json:"iou_threshold"`
	TargetFPS             int     `json:"target_fps"`
	ModelPath             string  `json:"model_path"`
	HybridCVFallback      bool    `json:"hybrid_cv_fallback"`
	OverlayEnabled        bool    `json:"overlay_enabled"`
	OverlayOpacity        float64 `json:"overlay_opacity"`
	CaptureSource         string  `json:"capture_source"`
	CaptureMode           string  `json:"capture_mode"`
	HUDCalibrationOverlay bool    `json:"hud_calibration_overlay"`
	LivePreviewEnabled    bool    `json:"live_preview_enabled"`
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

// HotbarToyConfig defines opt-in auto-use settings for a single hotbar toy slot.
type HotbarToyConfig struct {
	Enabled     bool `json:"enabled"`
	Slot        int  `json:"slot"`
	IntervalSec int  `json:"interval_sec"`
}

// AutomationConfig defines pattern movement, field targeting, AI gather, and DSL behavior.
type AutomationConfig struct {
	Field                string                     `json:"field"`
	BeeCount             int                        `json:"bee_count"`
	Pattern              string                     `json:"pattern"`
	PatternWidth         int                        `json:"pattern_width"`
	MoveSpeed            float64                    `json:"move_speed"`
	HasteCompensation    bool                       `json:"haste_compensation"`
	CustomPatternDSL     string                     `json:"custom_pattern_dsl"`
	MouseHoldGather      bool                       `json:"mouse_hold_gather"`
	SeekDetectedTokens   bool                       `json:"seek_detected_tokens"`
	TargetPriority       []string                   `json:"target_priority"`
	HiveColor            string                     `json:"hive_color"`
	HiveSlot             int                        `json:"hive_slot"`
	ConvertReturnMode    string                     `json:"convert_return_mode"`
	GatherSecs           int                        `json:"gather_secs"`
	GatherMins           int                        `json:"gather_mins,omitempty"`
	AutoSprinkler        bool                       `json:"auto_sprinkler"`
	SprinklerSlot        int                        `json:"sprinkler_slot"`
	SprinklerType        string                     `json:"sprinkler_type"`
	LeftClickMode        string                     `json:"left_click_mode"`
	DriftCompensation    bool                       `json:"drift_compensation"`
	FieldAnchor          string                     `json:"field_anchor"`
	MaxDriftStuds        int                        `json:"max_drift_studs"`
	EcoMode              bool                       `json:"eco_mode"`
	LootMode             bool                       `json:"loot_mode"`
	DupedTokenPriority   bool                       `json:"duped_token_priority"`
	PreciseTargetHold    bool                       `json:"precise_target_hold"`
	BubbleMarkChain      bool                       `json:"bubble_mark_chain"`
	HazardDodge          bool                       `json:"hazard_dodge"`
	AutoConvertBag       bool                       `json:"auto_convert_bag"`
	BackpackConvertPct   int                        `json:"backpack_convert_pct"`
	TokenCategoryToggles map[string]bool            `json:"token_category_toggles"`
	HotbarToys           map[string]HotbarToyConfig `json:"hotbar_toys"`
}

// PresetEntry describes a saved hive preset configuration.
type PresetEntry struct {
	Name         string  `json:"name"`
	HiveColor    string  `json:"hive_color"`
	Field        string  `json:"field"`
	Pattern      string  `json:"pattern"`
	PatternWidth int     `json:"pattern_width"`
	MoveSpeed    float64 `json:"move_speed"`
	BeeCount     int     `json:"bee_count"`
	UpdatedAt    string  `json:"updated_at"`
}

// PresetsConfig tracks the active preset ID and saved hive presets.
type PresetsConfig struct {
	Active string                 `json:"active"`
	Saved  map[string]PresetEntry `json:"saved"`
}

// PlantersConfig defines Smart Planters+ v2 settings.
type PlantersConfig struct {
	Enabled        bool     `json:"enabled"`
	MaxSlots       int      `json:"max_slots"`
	AllowPaper     bool     `json:"allow_paper"`
	AllowTicket    bool     `json:"allow_ticket"`
	LootMode       string   `json:"loot_mode"`
	NectarPriority []string `json:"nectar_priority"`
}

// QuestsConfig defines Quests v2 safety guards and skip list settings.
type QuestsConfig struct {
	Enabled              bool     `json:"enabled"`
	Strict100Percent     bool     `json:"strict_100_percent"`
	PauseOnStickerPrompt bool     `json:"pause_on_sticker_prompt"`
	SkipGivers           []string `json:"skip_givers"`
}

// BeesmasConfig defines Beesmas 2026 station, HUD layout, and bloom settings.
type BeesmasConfig struct {
	Enabled         bool     `json:"enabled"`
	MenuLayoutMode  string   `json:"menu_layout_mode"`
	PinnedQuestsHUD bool     `json:"pinned_quests_hud"`
	BloomsEnabled   bool     `json:"blooms_enabled"`
	AutoBloomShaker bool     `json:"auto_bloom_shaker"`
	ShakerSlot      int      `json:"shaker_slot"`
	Stations        []string `json:"stations"`
}

// DispensersConfig defines dispenser claiming and bug run toggles.
type DispensersConfig struct {
	Enabled bool     `json:"enabled"`
	BugRuns bool     `json:"bug_runs"`
	Items   []string `json:"items"`
}

// ToolsConfig defines Auto-Jelly, Auto Feed Bee, and Memory Match options.
type ToolsConfig struct {
	AutoJellyEnabled       bool   `json:"auto_jelly_enabled"`
	AutoJellyTarget        string `json:"auto_jelly_target"`
	AutoJellyPauseOnCombo  bool   `json:"auto_jelly_pause_on_combo"`
	AutoFeedEnabled        bool   `json:"auto_feed_enabled"`
	AutoFeedTreat          string `json:"auto_feed_treat"`
	AutoFeedAmount         int    `json:"auto_feed_amount"`
	AutoFeedGridView       bool   `json:"auto_feed_grid_view"`
	AutoBuyTreatsEnabled   bool   `json:"auto_buy_treats_enabled"`
	AutoBuyTreatsAmount    int64  `json:"auto_buy_treats_amount"`
	AutoBuyTreatsWalk      bool   `json:"auto_buy_treats_walk"`
	AutoBuyTreatsFeedAfter bool   `json:"auto_buy_treats_feed_after"`
	MemoryMatchEnabled     bool   `json:"memory_match_enabled"`
}

// UnmarshalJSON accepts either a JSON integer or a shorthand string (e.g. "1T", "1.25M")
// for auto_buy_treats_amount while preserving defaults on omitted fields.
func (t *ToolsConfig) UnmarshalJSON(data []byte) error {
	type alias ToolsConfig
	aux := struct {
		*alias
		AutoBuyTreatsAmount json.RawMessage `json:"auto_buy_treats_amount"`
	}{
		alias: (*alias)(t),
	}
	if err := json.Unmarshal(data, &aux); err != nil {
		return err
	}
	trimmed := bytes.TrimSpace(aux.AutoBuyTreatsAmount)
	if len(trimmed) == 0 || string(trimmed) == "null" {
		return nil
	}
	raw := string(trimmed)
	if strings.HasPrefix(raw, `"`) {
		var s string
		if err := json.Unmarshal(trimmed, &s); err != nil {
			return fmt.Errorf("invalid gameplay.tools.auto_buy_treats_amount: %w", err)
		}
		if strings.TrimSpace(s) == "" {
			t.AutoBuyTreatsAmount = 0
			return nil
		}
		parsed, err := ParseShorthandAmount(s)
		if err != nil {
			return fmt.Errorf("invalid gameplay.tools.auto_buy_treats_amount: %w", err)
		}
		t.AutoBuyTreatsAmount = parsed
		return nil
	}
	var num int64
	if err := json.Unmarshal(trimmed, &num); err != nil {
		parsed, perr := ParseShorthandAmount(raw)
		if perr != nil {
			return fmt.Errorf("invalid gameplay.tools.auto_buy_treats_amount: %w", err)
		}
		t.AutoBuyTreatsAmount = parsed
		return nil
	}
	t.AutoBuyTreatsAmount = num
	return nil
}

// GameplayConfig groups Phases 1-3 BSS gameplay scheduling and feature options.
type GameplayConfig struct {
	TaskPriority []string         `json:"task_priority"`
	Planters     PlantersConfig   `json:"planters"`
	Quests       QuestsConfig     `json:"quests"`
	Beesmas      BeesmasConfig    `json:"beesmas"`
	Dispensers   DispensersConfig `json:"dispensers"`
	Tools        ToolsConfig      `json:"tools"`
}

// UpdatesConfig defines GitHub Release update check and BSS Wiki sync preferences.
type UpdatesConfig struct {
	Channel        string `json:"channel"`
	CheckOnStartup bool   `json:"check_on_startup"`
	AutoWikiSync   bool   `json:"auto_wiki_sync"`
}

// UIConfig defines theme, animated background, typography, glassmorphism, and backdrop settings.
type UIConfig struct {
	ThemePreset        string  `json:"theme_preset"`
	AnimatedBackground string  `json:"animated_background"`
	BgDimOpacity       float64 `json:"bg_dim_opacity"`
	CustomAccent       string  `json:"custom_accent"`
	AutoThemeAccent    bool    `json:"auto_theme_accent"`
	FontVibe           string  `json:"font_vibe"`
	AnimSpeed          float64 `json:"anim_speed"`
	AnimIntensity      float64 `json:"anim_intensity"`
	CardOpacity        float64 `json:"card_opacity"`
	TranslucentCards   bool    `json:"translucent_cards"`
	GlowEffects        bool    `json:"glow_effects"`
	EcoPauseOnFocus    bool    `json:"eco_pause_on_focus"`
}

// RemoteDashboardConfig defines the optional password-protected remote status web server.
type RemoteDashboardConfig struct {
	Enabled  bool   `json:"enabled"`
	BindHost string `json:"bind_host"`
	Port     int    `json:"port"`
}

// Config is the root external JSON schema stored in desktop/config.json.
type Config struct {
	App             AppConfig               `json:"app"`
	Keybinds        KeybindsConfig          `json:"keybinds"`
	Safety          SafetyConfig            `json:"safety"`
	Vision          VisionConfig            `json:"vision"`
	ScreenRegions   map[string]ScreenRegion `json:"screen_regions"`
	Automation      AutomationConfig        `json:"automation"`
	Presets         PresetsConfig           `json:"presets"`
	Gameplay        GameplayConfig          `json:"gameplay"`
	Updates         UpdatesConfig           `json:"updates"`
	UI              UIConfig                `json:"ui"`
	RemoteDashboard RemoteDashboardConfig   `json:"remote_dashboard"`
}

var builtinPresetIDs = []string{
	"blue_pine_meta",
	"red_scorch_precise",
	"white_gummy_vector",
	"mixed_progression",
}

// BuiltinPresetIDs returns a fresh copy of the 4 protected built-in preset identifiers.
func BuiltinPresetIDs() []string {
	return append([]string(nil), builtinPresetIDs...)
}

func defaultTaskPriority() []string {
	return []string{"planters", "beesmas", "quests", "dispensers", "bug_runs", "gather"}
}

func defaultNectarPriority() []string {
	return []string{"comforting", "motivating", "satisfying", "refreshing", "invigorating"}
}

func defaultBeesmasStations() []string {
	return []string{
		"stockings",
		"wreath",
		"feast",
		"gingerbread_house",
		"snow_machine",
		"candles",
		"samovar",
		"lid_art",
		"gummy_beacon",
	}
}

func defaultDispenserItems() []string {
	return []string{
		"wealth_clock",
		"blueberry",
		"strawberry",
		"coconut",
		"royal_jelly",
		"treat",
		"glue",
	}
}

func defaultTokenCategoryToggles() map[string]bool {
	return map[string]bool{
		"token_link":        true,
		"bubbles":           true,
		"precise_targets":   true,
		"flames":            true,
		"marks":             true,
		"abilities":         true,
		"blooms_snowflakes": true,
		"rare_loot":         true,
	}
}

func defaultHotbarToys() map[string]HotbarToyConfig {
	return map[string]HotbarToyConfig{
		"snowflake":       {Enabled: false, Slot: 2, IntervalSec: 180},
		"micro_converter": {Enabled: false, Slot: 3, IntervalSec: 600},
		"coconut":         {Enabled: false, Slot: 4, IntervalSec: 120},
		"gumdrops":        {Enabled: false, Slot: 5, IntervalSec: 90},
		"whirligig":       {Enabled: false, Slot: 6, IntervalSec: 300},
	}
}

func defaultPresets() map[string]PresetEntry {
	return map[string]PresetEntry{
		"blue_pine_meta": {
			Name:         "Blue Hive — Pine Tree Meta",
			HiveColor:    "blue",
			Field:        "Pine Tree",
			Pattern:      "ai_gather",
			PatternWidth: 5,
			MoveSpeed:    31.0,
			BeeCount:     50,
			UpdatedAt:    "2026-12-29T00:00:00Z",
		},
		"red_scorch_precise": {
			Name:         "Red Hive — Scorch-Saw & Precise",
			HiveColor:    "red",
			Field:        "Pepper",
			Pattern:      "ai_gather",
			PatternWidth: 5,
			MoveSpeed:    33.0,
			BeeCount:     50,
			UpdatedAt:    "2026-12-29T00:00:00Z",
		},
		"white_gummy_vector": {
			Name:         "White Hive — Gummyballer & Vector",
			HiveColor:    "white",
			Field:        "Spider",
			Pattern:      "ai_gather",
			PatternWidth: 5,
			MoveSpeed:    32.0,
			BeeCount:     50,
			UpdatedAt:    "2026-12-29T00:00:00Z",
		},
		"mixed_progression": {
			Name:         "Mixed Hive — All-Round Progression",
			HiveColor:    "mixed",
			Field:        "Mountain Top",
			Pattern:      "ai_gather",
			PatternWidth: 5,
			MoveSpeed:    28.0,
			BeeCount:     35,
			UpdatedAt:    "2026-12-29T00:00:00Z",
		},
	}
}

// Default returns a fresh copy of the default Projecthoney Desktop config.
func Default() Config {
	return Config{
		App: AppConfig{
			Name:            DefaultAppName,
			Version:         DefaultVersion,
			Credits:         DefaultCredits,
			Host:            "127.0.0.1",
			Port:            8787,
			OpenGUIOnStart:  true,
			MinimizeOnStart: true,
			AlwaysOnTop:     false,
			CompactMode:     true,
			WindowWidth:     720,
			WindowHeight:    500,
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
			PauseOnFocusLoss:       true,
			AutoResumeOnFocus:      true,
			ReleaseInputsOnPause:   true,
			CurrentSessionOnly:     true,
			ShiftLockGuard:         true,
			CloseMenusBeforeTravel: true,
			DisconnectGraceSec:     90,
			RobloxWindowTitles:     []string{"Roblox"},
			RobloxProcessNames:     []string{"RobloxPlayerBeta.exe", "Windows10Universal.exe"},
		},
		Vision: VisionConfig{
			ConfidenceThreshold:   0.40,
			IoUThreshold:          0.45,
			TargetFPS:             30,
			ModelPath:             "models/yolov8n_bss.onnx",
			HybridCVFallback:      true,
			OverlayEnabled:        true,
			OverlayOpacity:        0.88,
			CaptureSource:         "roblox",
			CaptureMode:           "auto",
			HUDCalibrationOverlay: true,
			LivePreviewEnabled:    true,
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
			Field:              "Pine Tree",
			BeeCount:           45,
			Pattern:            "ai_gather",
			PatternWidth:       5,
			MoveSpeed:          28.0,
			HasteCompensation:  true,
			CustomPatternDSL:   "",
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
			HiveColor:            "blue",
			HiveSlot:             1,
			ConvertReturnMode:    "cannon",
			GatherSecs:           5,
			AutoSprinkler:        true,
			SprinklerSlot:        1,
			SprinklerType:        "auto",
			LeftClickMode:        "hold_reengage",
			DriftCompensation:    true,
			FieldAnchor:          "center",
			MaxDriftStuds:        18,
			EcoMode:              false,
			LootMode:             false,
			DupedTokenPriority:   true,
			PreciseTargetHold:    true,
			BubbleMarkChain:      true,
			HazardDodge:          true,
			AutoConvertBag:       true,
			BackpackConvertPct:   95,
			TokenCategoryToggles: defaultTokenCategoryToggles(),
			HotbarToys:           defaultHotbarToys(),
		},
		Presets: PresetsConfig{
			Active: "blue_pine_meta",
			Saved:  defaultPresets(),
		},
		Gameplay: GameplayConfig{
			TaskPriority: defaultTaskPriority(),
			Planters: PlantersConfig{
				Enabled:        true,
				MaxSlots:       3,
				AllowPaper:     true,
				AllowTicket:    true,
				LootMode:       "full_grown",
				NectarPriority: defaultNectarPriority(),
			},
			Quests: QuestsConfig{
				Enabled:              true,
				Strict100Percent:     true,
				PauseOnStickerPrompt: true,
				SkipGivers:           []string{},
			},
			Beesmas: BeesmasConfig{
				Enabled:         true,
				MenuLayoutMode:  "auto",
				PinnedQuestsHUD: true,
				BloomsEnabled:   true,
				AutoBloomShaker: true,
				ShakerSlot:      2,
				Stations:        defaultBeesmasStations(),
			},
			Dispensers: DispensersConfig{
				Enabled: true,
				BugRuns: false,
				Items:   defaultDispenserItems(),
			},
			Tools: ToolsConfig{
				AutoJellyEnabled:       false,
				AutoJellyTarget:        "Mythic",
				AutoJellyPauseOnCombo:  true,
				AutoFeedEnabled:        false,
				AutoFeedTreat:          "Treat",
				AutoFeedAmount:         50,
				AutoFeedGridView:       true,
				AutoBuyTreatsEnabled:   false,
				AutoBuyTreatsAmount:    1000,
				AutoBuyTreatsWalk:      true,
				AutoBuyTreatsFeedAfter: false,
				MemoryMatchEnabled:     true,
			},
		},
		Updates: UpdatesConfig{
			Channel:        "alpha",
			CheckOnStartup: true,
			AutoWikiSync:   false,
		},
		UI: UIConfig{
			ThemePreset:        "obsidian_amber",
			AnimatedBackground: "none",
			BgDimOpacity:       0.85,
			CustomAccent:       "#f59e0b",
			AutoThemeAccent:    true,
			FontVibe:           "clean_sans",
			AnimSpeed:          1.0,
			AnimIntensity:      1.0,
			CardOpacity:        0.88,
			TranslucentCards:   true,
			GlowEffects:        true,
			EcoPauseOnFocus:    true,
		},
		RemoteDashboard: RemoteDashboardConfig{
			Enabled:  false,
			BindHost: "127.0.0.1",
			Port:     8790,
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
	if c.Automation.TokenCategoryToggles != nil {
		out.Automation.TokenCategoryToggles = make(map[string]bool, len(c.Automation.TokenCategoryToggles))
		for k, v := range c.Automation.TokenCategoryToggles {
			out.Automation.TokenCategoryToggles[k] = v
		}
	}
	if c.Automation.HotbarToys != nil {
		out.Automation.HotbarToys = make(map[string]HotbarToyConfig, len(c.Automation.HotbarToys))
		for k, v := range c.Automation.HotbarToys {
			out.Automation.HotbarToys[k] = v
		}
	}
	if c.ScreenRegions != nil {
		out.ScreenRegions = make(map[string]ScreenRegion, len(c.ScreenRegions))
		for k, v := range c.ScreenRegions {
			out.ScreenRegions[k] = v
		}
	}
	if c.Presets.Saved != nil {
		out.Presets.Saved = make(map[string]PresetEntry, len(c.Presets.Saved))
		for k, v := range c.Presets.Saved {
			out.Presets.Saved[k] = v
		}
	}
	if c.Gameplay.TaskPriority != nil {
		out.Gameplay.TaskPriority = append([]string(nil), c.Gameplay.TaskPriority...)
	}
	if c.Gameplay.Planters.NectarPriority != nil {
		out.Gameplay.Planters.NectarPriority = append([]string(nil), c.Gameplay.Planters.NectarPriority...)
	}
	if c.Gameplay.Quests.SkipGivers != nil {
		out.Gameplay.Quests.SkipGivers = append([]string(nil), c.Gameplay.Quests.SkipGivers...)
	}
	if c.Gameplay.Beesmas.Stations != nil {
		out.Gameplay.Beesmas.Stations = append([]string(nil), c.Gameplay.Beesmas.Stations...)
	}
	if c.Gameplay.Dispensers.Items != nil {
		out.Gameplay.Dispensers.Items = append([]string(nil), c.Gameplay.Dispensers.Items...)
	}
	return out
}

func isRemovedTask(raw string) bool {
	norm := strings.ToLower(strings.TrimSpace(raw))
	if norm == "vic_hop" || norm == "vichop" {
		return true
	}
	compact := strings.ReplaceAll(strings.ReplaceAll(strings.ReplaceAll(norm, "_", ""), " ", ""), "-", "")
	return compact == "vichop"
}

func sanitizeTaskPriority(tasks []string) []string {
	out := make([]string, 0, len(tasks))
	seen := make(map[string]bool, len(tasks))
	for _, t := range tasks {
		clean := strings.ToLower(strings.TrimSpace(t))
		if clean == "" || isRemovedTask(clean) || seen[clean] {
			continue
		}
		seen[clean] = true
		out = append(out, clean)
	}
	if len(out) == 0 {
		return defaultTaskPriority()
	}
	return out
}

func dedupeStrings(items []string) []string {
	out := make([]string, 0, len(items))
	seen := make(map[string]bool, len(items))
	for _, item := range items {
		clean := strings.TrimSpace(item)
		if clean == "" {
			continue
		}
		key := strings.ToLower(clean)
		if seen[key] {
			continue
		}
		seen[key] = true
		out = append(out, clean)
	}
	return out
}

// Normalize fills blank metadata fields and sanitizes legacy/removed tasks without overriding valid user settings.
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
	if c.App.WindowWidth == 0 {
		c.App.WindowWidth = 720
	}
	if c.App.WindowHeight == 0 {
		c.App.WindowHeight = 500
	}
	if strings.TrimSpace(c.Vision.CaptureSource) == "" {
		c.Vision.CaptureSource = "roblox"
	} else {
		c.Vision.CaptureSource = strings.ToLower(strings.TrimSpace(c.Vision.CaptureSource))
	}
	if strings.TrimSpace(c.Vision.CaptureMode) == "" {
		c.Vision.CaptureMode = "auto"
	} else {
		c.Vision.CaptureMode = strings.ToLower(strings.TrimSpace(c.Vision.CaptureMode))
	}
	if strings.TrimSpace(c.Automation.Field) == "" {
		c.Automation.Field = "Pine Tree"
	}
	if strings.TrimSpace(c.Automation.Pattern) == "" {
		c.Automation.Pattern = "ai_gather"
	} else {
		c.Automation.Pattern = strings.ToLower(strings.TrimSpace(c.Automation.Pattern))
	}
	if strings.TrimSpace(c.Automation.HiveColor) == "" {
		c.Automation.HiveColor = "blue"
	} else {
		c.Automation.HiveColor = strings.ToLower(strings.TrimSpace(c.Automation.HiveColor))
	}
	if c.Automation.HiveSlot == 0 {
		c.Automation.HiveSlot = 1
	}
	if strings.TrimSpace(c.Automation.ConvertReturnMode) == "" {
		c.Automation.ConvertReturnMode = "cannon"
	} else {
		mode := strings.ToLower(strings.TrimSpace(c.Automation.ConvertReturnMode))
		if mode == "reset" {
			mode = "cannon"
		}
		c.Automation.ConvertReturnMode = mode
	}
	if c.Automation.GatherSecs == 0 {
		if c.Automation.GatherMins > 0 {
			migrated := c.Automation.GatherMins * 60
			if migrated > 86400 {
				migrated = 86400
			}
			c.Automation.GatherSecs = migrated
		} else {
			c.Automation.GatherSecs = 5
		}
	}
	if strings.TrimSpace(c.Automation.SprinklerType) == "" {
		c.Automation.SprinklerType = "auto"
	} else {
		c.Automation.SprinklerType = strings.ToLower(strings.TrimSpace(c.Automation.SprinklerType))
	}
	if strings.TrimSpace(c.Automation.LeftClickMode) == "" {
		c.Automation.LeftClickMode = "hold_reengage"
	} else {
		c.Automation.LeftClickMode = strings.ToLower(strings.TrimSpace(c.Automation.LeftClickMode))
	}
	if strings.TrimSpace(c.Automation.FieldAnchor) == "" {
		c.Automation.FieldAnchor = "center"
	} else {
		c.Automation.FieldAnchor = strings.ToLower(strings.TrimSpace(c.Automation.FieldAnchor))
	}
	if c.Automation.TokenCategoryToggles == nil {
		c.Automation.TokenCategoryToggles = defaultTokenCategoryToggles()
	} else {
		for k, defVal := range defaultTokenCategoryToggles() {
			if _, ok := c.Automation.TokenCategoryToggles[k]; !ok {
				c.Automation.TokenCategoryToggles[k] = defVal
			}
		}
	}
	if c.Automation.HotbarToys == nil {
		c.Automation.HotbarToys = defaultHotbarToys()
	} else {
		for k, defToy := range defaultHotbarToys() {
			if _, ok := c.Automation.HotbarToys[k]; !ok {
				c.Automation.HotbarToys[k] = defToy
			}
		}
	}
	if c.ScreenRegions == nil {
		c.ScreenRegions = Default().ScreenRegions
	}

	if len(c.Presets.Saved) == 0 {
		c.Presets.Saved = defaultPresets()
	}
	if strings.TrimSpace(c.Presets.Active) == "" {
		c.Presets.Active = "blue_pine_meta"
	}
	if _, ok := c.Presets.Saved[c.Presets.Active]; !ok {
		if _, hasBlue := c.Presets.Saved["blue_pine_meta"]; hasBlue {
			c.Presets.Active = "blue_pine_meta"
		} else {
			for id := range c.Presets.Saved {
				c.Presets.Active = id
				break
			}
		}
	}

	c.Gameplay.TaskPriority = sanitizeTaskPriority(c.Gameplay.TaskPriority)
	if strings.TrimSpace(c.Gameplay.Planters.LootMode) == "" {
		c.Gameplay.Planters.LootMode = "full_grown"
	} else {
		c.Gameplay.Planters.LootMode = strings.ToLower(strings.TrimSpace(c.Gameplay.Planters.LootMode))
	}
	if c.Gameplay.Planters.NectarPriority == nil {
		c.Gameplay.Planters.NectarPriority = defaultNectarPriority()
	} else {
		c.Gameplay.Planters.NectarPriority = dedupeStrings(c.Gameplay.Planters.NectarPriority)
	}
	if c.Gameplay.Quests.SkipGivers == nil {
		c.Gameplay.Quests.SkipGivers = []string{}
	} else {
		c.Gameplay.Quests.SkipGivers = dedupeStrings(c.Gameplay.Quests.SkipGivers)
	}
	if strings.TrimSpace(c.Gameplay.Beesmas.MenuLayoutMode) == "" {
		c.Gameplay.Beesmas.MenuLayoutMode = "auto"
	} else {
		c.Gameplay.Beesmas.MenuLayoutMode = strings.ToLower(strings.TrimSpace(c.Gameplay.Beesmas.MenuLayoutMode))
	}
	if c.Gameplay.Beesmas.Stations == nil {
		c.Gameplay.Beesmas.Stations = defaultBeesmasStations()
	} else {
		c.Gameplay.Beesmas.Stations = dedupeStrings(c.Gameplay.Beesmas.Stations)
	}
	if c.Gameplay.Dispensers.Items == nil {
		c.Gameplay.Dispensers.Items = defaultDispenserItems()
	} else {
		c.Gameplay.Dispensers.Items = dedupeStrings(c.Gameplay.Dispensers.Items)
	}
	if strings.TrimSpace(c.Gameplay.Tools.AutoJellyTarget) == "" {
		c.Gameplay.Tools.AutoJellyTarget = "Mythic"
	}
	if strings.TrimSpace(c.Gameplay.Tools.AutoFeedTreat) == "" {
		c.Gameplay.Tools.AutoFeedTreat = "Treat"
	}
	if c.Gameplay.Tools.AutoBuyTreatsAmount == 0 {
		c.Gameplay.Tools.AutoBuyTreatsAmount = 1000
	}
	if strings.TrimSpace(c.Updates.Channel) == "" {
		c.Updates.Channel = "alpha"
	} else {
		c.Updates.Channel = strings.ToLower(strings.TrimSpace(c.Updates.Channel))
	}
	if strings.TrimSpace(c.UI.ThemePreset) == "" {
		c.UI.ThemePreset = "obsidian_amber"
	} else {
		c.UI.ThemePreset = strings.ToLower(strings.TrimSpace(c.UI.ThemePreset))
	}
	if strings.TrimSpace(c.UI.AnimatedBackground) == "" {
		c.UI.AnimatedBackground = "none"
	} else {
		c.UI.AnimatedBackground = strings.ToLower(strings.TrimSpace(c.UI.AnimatedBackground))
	}
	if c.UI.BgDimOpacity == 0 {
		c.UI.BgDimOpacity = 0.85
	}
	if strings.TrimSpace(c.UI.CustomAccent) == "" {
		c.UI.CustomAccent = "#f59e0b"
	} else {
		c.UI.CustomAccent = strings.ToLower(strings.TrimSpace(c.UI.CustomAccent))
	}
	if strings.TrimSpace(c.UI.FontVibe) == "" {
		c.UI.FontVibe = "clean_sans"
	} else {
		c.UI.FontVibe = strings.ToLower(strings.TrimSpace(c.UI.FontVibe))
	}
	if c.UI.AnimSpeed == 0 {
		c.UI.AnimSpeed = 1.0
	}
	if c.UI.AnimIntensity == 0 {
		c.UI.AnimIntensity = 1.0
	}
	if c.UI.CardOpacity == 0 {
		c.UI.CardOpacity = 0.88
	}
	if strings.TrimSpace(c.RemoteDashboard.BindHost) == "" {
		c.RemoteDashboard.BindHost = "127.0.0.1"
	} else {
		c.RemoteDashboard.BindHost = strings.TrimSpace(c.RemoteDashboard.BindHost)
	}
	if c.RemoteDashboard.Port == 0 {
		c.RemoteDashboard.Port = 8790
	}
}

func inRange(v, minVal, maxVal float64) bool {
	return !math.IsNaN(v) && !math.IsInf(v, 0) && v >= minVal && v <= maxVal
}

func isValidHexColor(s string) bool {
	if len(s) != 7 || s[0] != '#' {
		return false
	}
	for i := 1; i < 7; i++ {
		b := s[i]
		if !((b >= '0' && b <= '9') || (b >= 'a' && b <= 'f') || (b >= 'A' && b <= 'F')) {
			return false
		}
	}
	return true
}

// Validate checks bounds and required fields before applying or persisting config.
func (c Config) Validate() error {
	if c.App.Port < 1 || c.App.Port > 65535 {
		return fmt.Errorf("app.port must be between 1 and 65535, got %d", c.App.Port)
	}
	if strings.TrimSpace(c.App.Host) == "" {
		return errors.New("app.host must not be empty")
	}
	if c.App.WindowWidth < 520 || c.App.WindowWidth > 2560 {
		return fmt.Errorf("app.window_width must be between 520 and 2560, got %d", c.App.WindowWidth)
	}
	if c.App.WindowHeight < 380 || c.App.WindowHeight > 1600 {
		return fmt.Errorf("app.window_height must be between 380 and 1600, got %d", c.App.WindowHeight)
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
	if c.Safety.DisconnectGraceSec < 15 || c.Safety.DisconnectGraceSec > 600 {
		return fmt.Errorf("safety.disconnect_grace_sec must be in [15, 600], got %d", c.Safety.DisconnectGraceSec)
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
	switch strings.ToLower(strings.TrimSpace(c.Vision.CaptureMode)) {
	case "auto", "mss", "window_direct", "wgc_dxgi":
	default:
		return fmt.Errorf("vision.capture_mode must be one of auto, mss, window_direct, wgc_dxgi; got %q", c.Vision.CaptureMode)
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
	if c.Automation.BeeCount < 0 || c.Automation.BeeCount > 50 {
		return fmt.Errorf("automation.bee_count must be in [0, 50], got %d", c.Automation.BeeCount)
	}
	if c.Automation.PatternWidth < 1 || c.Automation.PatternWidth > 30 {
		return fmt.Errorf("automation.pattern_width must be in [1, 30], got %d", c.Automation.PatternWidth)
	}
	if c.Automation.MoveSpeed <= 0 || c.Automation.MoveSpeed > 200 {
		return fmt.Errorf("automation.move_speed must be in (0, 200], got %v", c.Automation.MoveSpeed)
	}
	switch strings.ToLower(strings.TrimSpace(c.Automation.HiveColor)) {
	case "blue", "red", "white", "mixed":
	default:
		return fmt.Errorf("automation.hive_color must be one of blue, red, white, mixed; got %q", c.Automation.HiveColor)
	}
	if c.Automation.HiveSlot < 1 || c.Automation.HiveSlot > 6 {
		return fmt.Errorf("automation.hive_slot must be in [1, 6], got %d", c.Automation.HiveSlot)
	}
	switch strings.ToLower(strings.TrimSpace(c.Automation.ConvertReturnMode)) {
	case "cannon", "walk":
	default:
		return fmt.Errorf("automation.convert_return_mode must be one of cannon, walk; got %q", c.Automation.ConvertReturnMode)
	}
	if c.Automation.GatherSecs < 1 || c.Automation.GatherSecs > 86400 {
		return fmt.Errorf("automation.gather_secs must be in [1, 86400], got %d", c.Automation.GatherSecs)
	}
	if c.Automation.SprinklerSlot < 1 || c.Automation.SprinklerSlot > 7 {
		return fmt.Errorf("automation.sprinkler_slot must be in [1, 7], got %d", c.Automation.SprinklerSlot)
	}
	switch strings.ToLower(strings.TrimSpace(c.Automation.SprinklerType)) {
	case "auto", "supreme", "diamond", "golden", "silver", "basic":
	default:
		return fmt.Errorf("automation.sprinkler_type must be one of auto, supreme, diamond, golden, silver, basic; got %q", c.Automation.SprinklerType)
	}
	switch strings.ToLower(strings.TrimSpace(c.Automation.LeftClickMode)) {
	case "hold_reengage", "rapid_click", "off":
	default:
		return fmt.Errorf("automation.left_click_mode must be one of hold_reengage, rapid_click, off; got %q", c.Automation.LeftClickMode)
	}
	switch strings.ToLower(strings.TrimSpace(c.Automation.FieldAnchor)) {
	case "center", "top_left", "top_right", "bottom_left", "bottom_right":
	default:
		return fmt.Errorf("automation.field_anchor must be one of center, top_left, top_right, bottom_left, bottom_right; got %q", c.Automation.FieldAnchor)
	}
	if c.Automation.MaxDriftStuds < 4 || c.Automation.MaxDriftStuds > 60 {
		return fmt.Errorf("automation.max_drift_studs must be in [4, 60], got %d", c.Automation.MaxDriftStuds)
	}
	if c.Automation.BackpackConvertPct < 50 || c.Automation.BackpackConvertPct > 100 {
		return fmt.Errorf("automation.backpack_convert_pct must be in [50, 100], got %d", c.Automation.BackpackConvertPct)
	}
	for k := range c.Automation.TokenCategoryToggles {
		if strings.TrimSpace(k) == "" {
			return errors.New("automation.token_category_toggles key must not be empty")
		}
	}
	for name, toy := range c.Automation.HotbarToys {
		if strings.TrimSpace(name) == "" {
			return errors.New("automation.hotbar_toys key must not be empty")
		}
		if toy.Slot < 1 || toy.Slot > 7 {
			return fmt.Errorf("automation.hotbar_toys.%s.slot must be in [1, 7], got %d", name, toy.Slot)
		}
		if toy.IntervalSec < 1 || toy.IntervalSec > 86400 {
			return fmt.Errorf("automation.hotbar_toys.%s.interval_sec must be in [1, 86400], got %d", name, toy.IntervalSec)
		}
	}
	for id, preset := range c.Presets.Saved {
		if strings.TrimSpace(id) == "" {
			return errors.New("presets.saved key must not be empty")
		}
		if preset.PatternWidth < 1 || preset.PatternWidth > 30 {
			return fmt.Errorf("presets.saved.%s.pattern_width must be in [1, 30], got %d", id, preset.PatternWidth)
		}
		if preset.MoveSpeed <= 0 || preset.MoveSpeed > 200 {
			return fmt.Errorf("presets.saved.%s.move_speed must be in (0, 200], got %v", id, preset.MoveSpeed)
		}
		if preset.BeeCount < 0 || preset.BeeCount > 50 {
			return fmt.Errorf("presets.saved.%s.bee_count must be in [0, 50], got %d", id, preset.BeeCount)
		}
	}
	if c.Gameplay.Planters.MaxSlots < 1 || c.Gameplay.Planters.MaxSlots > 3 {
		return fmt.Errorf("gameplay.planters.max_slots must be in [1, 3], got %d", c.Gameplay.Planters.MaxSlots)
	}
	switch strings.ToLower(strings.TrimSpace(c.Gameplay.Planters.LootMode)) {
	case "full_grown", "timed_interval", "nectar_threshold":
	default:
		return fmt.Errorf("gameplay.planters.loot_mode must be one of full_grown, timed_interval, nectar_threshold; got %q", c.Gameplay.Planters.LootMode)
	}
	switch strings.ToLower(strings.TrimSpace(c.Gameplay.Beesmas.MenuLayoutMode)) {
	case "auto", "grid_view", "classic_list":
	default:
		return fmt.Errorf("gameplay.beesmas.menu_layout_mode must be one of auto, grid_view, classic_list; got %q", c.Gameplay.Beesmas.MenuLayoutMode)
	}
	if c.Gameplay.Beesmas.ShakerSlot < 1 || c.Gameplay.Beesmas.ShakerSlot > 7 {
		return fmt.Errorf("gameplay.beesmas.shaker_slot must be in [1, 7], got %d", c.Gameplay.Beesmas.ShakerSlot)
	}
	if c.Gameplay.Tools.AutoFeedAmount < 1 || c.Gameplay.Tools.AutoFeedAmount > 10000 {
		return fmt.Errorf("gameplay.tools.auto_feed_amount must be in [1, 10000], got %d", c.Gameplay.Tools.AutoFeedAmount)
	}
	if c.Gameplay.Tools.AutoBuyTreatsAmount < MinAutoBuyTreatsAmount || c.Gameplay.Tools.AutoBuyTreatsAmount > MaxAutoBuyTreatsAmount {
		return fmt.Errorf("gameplay.tools.auto_buy_treats_amount must be in [%d, %d], got %d", MinAutoBuyTreatsAmount, MaxAutoBuyTreatsAmount, c.Gameplay.Tools.AutoBuyTreatsAmount)
	}
	switch strings.ToLower(strings.TrimSpace(c.Updates.Channel)) {
	case "alpha", "beta", "stable":
	default:
		return fmt.Errorf("updates.channel must be one of alpha, beta, stable; got %q", c.Updates.Channel)
	}
	switch strings.ToLower(strings.TrimSpace(c.UI.ThemePreset)) {
	case "obsidian_amber", "midnight_blue", "crimson_scorch", "gummy_nebula", "emerald_clover":
	default:
		return fmt.Errorf("ui.theme_preset must be one of obsidian_amber, midnight_blue, crimson_scorch, gummy_nebula, emerald_clover; got %q", c.UI.ThemePreset)
	}
	switch strings.ToLower(strings.TrimSpace(c.UI.AnimatedBackground)) {
	case "none", "liquid_gold_silk", "glass_bokeh", "honeycomb_pulse", "golden_particles",
		"pollen_bees", "hive_mind_neural", "saturn_orrery", "earth_horizon",
		"nebula_star_shower", "sky_lanterns", "sakura_twilight", "rain_on_glass",
		"coder_stream", "circuit_nodes", "roblox_obby_studs", "custom_sprites":
	default:
		return fmt.Errorf("ui.animated_background is invalid: got %q", c.UI.AnimatedBackground)
	}
	if !inRange(c.UI.BgDimOpacity, 0.20, 0.98) {
		return fmt.Errorf("ui.bg_dim_opacity must be in [0.20, 0.98], got %v", c.UI.BgDimOpacity)
	}
	if !isValidHexColor(strings.TrimSpace(c.UI.CustomAccent)) {
		return fmt.Errorf("ui.custom_accent must be a 7-char hex color (#RRGGBB), got %q", c.UI.CustomAccent)
	}
	switch strings.ToLower(strings.TrimSpace(c.UI.FontVibe)) {
	case "clean_sans", "coder_mono", "hacker_term", "cyber_display", "playful_round", "retro_arcade":
	default:
		return fmt.Errorf("ui.font_vibe must be one of clean_sans, coder_mono, hacker_term, cyber_display, playful_round, retro_arcade; got %q", c.UI.FontVibe)
	}
	if !inRange(c.UI.AnimSpeed, 0.25, 3.0) {
		return fmt.Errorf("ui.anim_speed must be in [0.25, 3.0], got %v", c.UI.AnimSpeed)
	}
	if !inRange(c.UI.AnimIntensity, 0.25, 2.0) {
		return fmt.Errorf("ui.anim_intensity must be in [0.25, 2.0], got %v", c.UI.AnimIntensity)
	}
	if !inRange(c.UI.CardOpacity, 0.45, 1.0) {
		return fmt.Errorf("ui.card_opacity must be in [0.45, 1.0], got %v", c.UI.CardOpacity)
	}
	switch strings.TrimSpace(c.RemoteDashboard.BindHost) {
	case "127.0.0.1", "0.0.0.0":
	default:
		return fmt.Errorf("remote_dashboard.bind_host must be 127.0.0.1 or 0.0.0.0; got %q", c.RemoteDashboard.BindHost)
	}
	if c.RemoteDashboard.Port < 1024 || c.RemoteDashboard.Port > 65535 {
		return fmt.Errorf("remote_dashboard.port must be between 1024 and 65535, got %d", c.RemoteDashboard.Port)
	}
	return nil
}

// ParseJSON unmarshals JSON overlaid onto Default() so omitted fields keep safe defaults.
func ParseJSON(data []byte) (Config, error) {
	cfg := Default()
	if err := json.Unmarshal(data, &cfg); err != nil {
		return Config{}, fmt.Errorf("invalid config JSON: %w", err)
	}
	var rawProbe struct {
		Automation struct {
			GatherSecs *int `json:"gather_secs"`
			GatherMins *int `json:"gather_mins"`
		} `json:"automation"`
	}
	if json.Unmarshal(data, &rawProbe) == nil &&
		rawProbe.Automation.GatherSecs == nil &&
		rawProbe.Automation.GatherMins != nil &&
		*rawProbe.Automation.GatherMins > 0 {
		cfg.Automation.GatherSecs = 0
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
