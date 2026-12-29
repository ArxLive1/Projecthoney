// Projecthoney Desktop - Config Unit Tests
// MIT License - Copyright (c) 2026 ARX

package config

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

func TestDefaultValidAndCredits(t *testing.T) {
	cfg := Default()
	if err := cfg.Validate(); err != nil {
		t.Fatalf("default config failed validation: %v", err)
	}
	if cfg.App.Credits != "ARX" {
		t.Fatalf("expected credits ARX, got %q", cfg.App.Credits)
	}
	if cfg.App.Port != 8787 {
		t.Fatalf("expected port 8787, got %d", cfg.App.Port)
	}
	if cfg.Keybinds.EmergencyStop != "F3" {
		t.Fatalf("expected emergency_stop F3, got %q", cfg.Keybinds.EmergencyStop)
	}
	if len(cfg.ScreenRegions) != 4 {
		t.Fatalf("expected 4 default screen regions, got %d", len(cfg.ScreenRegions))
	}
}

func TestSaveAtomicAndLoadRoundTrip(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "config.json")

	cfg, err := LoadOrCreate(path)
	if err != nil {
		t.Fatalf("LoadOrCreate failed: %v", err)
	}
	cfg.Vision.ConfidenceThreshold = 0.62
	cfg.Vision.CaptureSource = "synthetic"
	cfg.Safety.PauseOnFocusLoss = false

	if err := SaveAtomic(path, cfg); err != nil {
		t.Fatalf("SaveAtomic failed: %v", err)
	}

	reloaded, err := Load(path)
	if err != nil {
		t.Fatalf("Load failed: %v", err)
	}
	if reloaded.Vision.ConfidenceThreshold != 0.62 {
		t.Fatalf("expected confidence 0.62, got %v", reloaded.Vision.ConfidenceThreshold)
	}
	if reloaded.Vision.CaptureSource != "synthetic" {
		t.Fatalf("expected capture_source synthetic, got %q", reloaded.Vision.CaptureSource)
	}
	if reloaded.Safety.PauseOnFocusLoss != false {
		t.Fatalf("expected explicit false pause_on_focus_loss to persist")
	}

	// Verify no stray temp files remain after atomic rename.
	entries, err := os.ReadDir(dir)
	if err != nil {
		t.Fatalf("ReadDir failed: %v", err)
	}
	if len(entries) != 1 || entries[0].Name() != "config.json" {
		t.Fatalf("unexpected files in config dir: %v", entries)
	}
}

func TestParseJSONPartialPreservesDefaults(t *testing.T) {
	raw := []byte(`{"vision":{"target_fps":45}}`)
	cfg, err := ParseJSON(raw)
	if err != nil {
		t.Fatalf("ParseJSON failed: %v", err)
	}
	if cfg.Vision.TargetFPS != 45 {
		t.Fatalf("expected target_fps 45, got %d", cfg.Vision.TargetFPS)
	}
	if cfg.Keybinds.EmergencyStop != "F3" {
		t.Fatalf("expected default emergency_stop F3, got %q", cfg.Keybinds.EmergencyStop)
	}
	if !cfg.Safety.PauseOnFocusLoss {
		t.Fatalf("expected default pause_on_focus_loss true")
	}
}

func TestValidationRejectsInvalidValues(t *testing.T) {
	cases := []struct {
		name   string
		mutate func(*Config)
	}{
		{"port_zero", func(c *Config) { c.App.Port = 0 }},
		{"port_high", func(c *Config) { c.App.Port = 70000 }},
		{"empty_estop", func(c *Config) { c.Keybinds.EmergencyStop = "" }},
		{"conf_high", func(c *Config) { c.Vision.ConfidenceThreshold = 1.5 }},
		{"iou_neg", func(c *Config) { c.Vision.IoUThreshold = -0.1 }},
		{"fps_zero", func(c *Config) { c.Vision.TargetFPS = 0 }},
		{"bad_source", func(c *Config) { c.Vision.CaptureSource = "invalid" }},
		{"bad_region_oob", func(c *Config) {
			r := c.ScreenRegions["field_play_area"]
			r.X = 0.8
			r.W = 0.5
			c.ScreenRegions["field_play_area"] = r
		}},
		{"bad_pattern_width", func(c *Config) { c.Automation.PatternWidth = 0 }},
		{"bad_move_speed", func(c *Config) { c.Automation.MoveSpeed = -5 }},
	}

	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			cfg := Default()
			tc.mutate(&cfg)
			if err := cfg.Validate(); err == nil {
				t.Fatalf("expected validation error for %s", tc.name)
			}
			// Verify SaveAtomic does not write invalid config.
			path := filepath.Join(t.TempDir(), "bad.json")
			if err := SaveAtomic(path, cfg); err == nil {
				t.Fatalf("expected SaveAtomic error for %s", tc.name)
			}
			if _, err := os.Stat(path); !os.IsNotExist(err) {
				t.Fatalf("expected invalid config file not to be created for %s", tc.name)
			}
		})
	}
}

func TestCloneIsolation(t *testing.T) {
	orig := Default()
	cp := orig.Clone()
	cp.Safety.RobloxWindowTitles[0] = "Changed"
	cp.Automation.TargetPriority[0] = "changed"
	r := cp.ScreenRegions["top_hud_bars"]
	r.Enabled = false
	cp.ScreenRegions["top_hud_bars"] = r

	if orig.Safety.RobloxWindowTitles[0] != "Roblox" {
		t.Fatalf("Clone mutated RobloxWindowTitles")
	}
	if orig.Automation.TargetPriority[0] != "token_link" {
		t.Fatalf("Clone mutated TargetPriority")
	}
	if !orig.ScreenRegions["top_hud_bars"].Enabled {
		t.Fatalf("Clone mutated ScreenRegions")
	}

	// Mutate new v0.6.0-alpha slices/maps and ensure orig is isolated.
	cp.Presets.Saved["custom"] = PresetEntry{Name: "Custom", Field: "Rose", Pattern: "fork", PatternWidth: 4, MoveSpeed: 28, BeeCount: 40}
	cp.Gameplay.TaskPriority[0] = "gather"
	cp.Gameplay.Planters.NectarPriority[0] = "refreshing"
	cp.Gameplay.Quests.SkipGivers = append(cp.Gameplay.Quests.SkipGivers, "Brown Bear")
	cp.Gameplay.Beesmas.Stations[0] = "changed"
	cp.Gameplay.Dispensers.Items[0] = "changed"

	if _, exists := orig.Presets.Saved["custom"]; exists {
		t.Fatalf("Clone mutated Presets.Saved")
	}
	if orig.Gameplay.TaskPriority[0] != "planters" {
		t.Fatalf("Clone mutated TaskPriority")
	}
	if orig.Gameplay.Planters.NectarPriority[0] != "comforting" {
		t.Fatalf("Clone mutated NectarPriority")
	}
	if len(orig.Gameplay.Quests.SkipGivers) != 0 {
		t.Fatalf("Clone mutated SkipGivers")
	}
	if orig.Gameplay.Beesmas.Stations[0] != "stockings" {
		t.Fatalf("Clone mutated Beesmas.Stations")
	}
	if orig.Gameplay.Dispensers.Items[0] != "wealth_clock" {
		t.Fatalf("Clone mutated Dispensers.Items")
	}

	// Ensure JSON schema keys serialize cleanly.
	b, err := json.Marshal(orig)
	if err != nil {
		t.Fatalf("json.Marshal failed: %v", err)
	}
	if len(b) == 0 {
		t.Fatalf("empty JSON output")
	}
}

func TestVersionAndBuiltinPresets(t *testing.T) {
	if DefaultVersion != "0.6.0-alpha" {
		t.Fatalf("expected DefaultVersion 0.6.0-alpha, got %q", DefaultVersion)
	}
	ids := BuiltinPresetIDs()
	if len(ids) != 4 {
		t.Fatalf("expected 4 built-in preset IDs, got %d (%v)", len(ids), ids)
	}
	cfg := Default()
	if cfg.Presets.Active != "blue_pine_meta" {
		t.Fatalf("expected active preset blue_pine_meta, got %q", cfg.Presets.Active)
	}
	for _, id := range ids {
		if _, ok := cfg.Presets.Saved[id]; !ok {
			t.Fatalf("missing seeded built-in preset %q", id)
		}
	}
	// BuiltinPresetIDs returns a fresh copy.
	ids[0] = "tampered"
	if BuiltinPresetIDs()[0] != "blue_pine_meta" {
		t.Fatalf("BuiltinPresetIDs leaked mutable backing slice")
	}
}

func TestLegacyV05JSONCompat(t *testing.T) {
	legacy := []byte(`{
		"app": {"name":"Projecthoney Desktop","version":"0.5.0-alpha","credits":"ARX","host":"127.0.0.1","port":8787,"open_gui_on_start":true},
		"safety": {"pause_on_focus_loss":true,"auto_resume_on_focus":false,"release_inputs_on_pause":true},
		"vision": {"confidence_threshold":0.42,"iou_threshold":0.45,"target_fps":30,"capture_source":"roblox"},
		"automation": {"pattern":"e_lol","pattern_width":5,"move_speed":28.0}
	}`)
	cfg, err := ParseJSON(legacy)
	if err != nil {
		t.Fatalf("ParseJSON rejected legacy v0.5.0 config: %v", err)
	}
	if cfg.Vision.CaptureMode != "auto" || cfg.Vision.HUDCalibrationOverlay {
		t.Fatalf("unexpected vision defaults: %+v", cfg.Vision)
	}
	if !cfg.Safety.CurrentSessionOnly || !cfg.Safety.ShiftLockGuard || !cfg.Safety.CloseMenusBeforeTravel || cfg.Safety.DisconnectGraceSec != 90 {
		t.Fatalf("unexpected safety defaults: %+v", cfg.Safety)
	}
	if cfg.Automation.Field != "Pine Tree" || cfg.Automation.BeeCount != 45 || !cfg.Automation.HasteCompensation {
		t.Fatalf("unexpected automation defaults: %+v", cfg.Automation)
	}
	if len(cfg.Presets.Saved) != 4 || cfg.Presets.Active != "blue_pine_meta" {
		t.Fatalf("expected 4 seeded presets on legacy load, got active=%q len=%d", cfg.Presets.Active, len(cfg.Presets.Saved))
	}
	if len(cfg.Gameplay.Beesmas.Stations) != 9 || len(cfg.Gameplay.Dispensers.Items) != 7 {
		t.Fatalf("unexpected gameplay defaults: stations=%d items=%d", len(cfg.Gameplay.Beesmas.Stations), len(cfg.Gameplay.Dispensers.Items))
	}
	if cfg.Updates.Channel != "alpha" || cfg.Updates.CheckOnStartup {
		t.Fatalf("unexpected updates defaults: %+v", cfg.Updates)
	}
}

func TestNormalizeStripsVicHopAndDeduplicates(t *testing.T) {
	raw := []byte(`{"gameplay":{"task_priority":["vic_hop","Planters","vichop","beesmas","planters","Vic Hop"]}}`)
	cfg, err := ParseJSON(raw)
	if err != nil {
		t.Fatalf("ParseJSON failed: %v", err)
	}
	want := []string{"planters", "beesmas"}
	if len(cfg.Gameplay.TaskPriority) != len(want) {
		t.Fatalf("got task_priority=%v, want %v", cfg.Gameplay.TaskPriority, want)
	}
	for i := range want {
		if cfg.Gameplay.TaskPriority[i] != want[i] {
			t.Fatalf("got task_priority=%v, want %v", cfg.Gameplay.TaskPriority, want)
		}
	}

	// Only vic_hop entries -> falls back to full default list.
	onlyVic := []byte(`{"gameplay":{"task_priority":["vic_hop","vichop"]}}`)
	cfg2, err := ParseJSON(onlyVic)
	if err != nil {
		t.Fatalf("ParseJSON failed: %v", err)
	}
	if len(cfg2.Gameplay.TaskPriority) != 6 || cfg2.Gameplay.TaskPriority[0] != "planters" {
		t.Fatalf("expected fallback default task priority, got %v", cfg2.Gameplay.TaskPriority)
	}
}

func TestValidationNewFieldsBounds(t *testing.T) {
	cases := []struct {
		name   string
		mutate func(*Config)
	}{
		{"bad_capture_mode", func(c *Config) { c.Vision.CaptureMode = "dx9" }},
		{"grace_low", func(c *Config) { c.Safety.DisconnectGraceSec = 14 }},
		{"grace_high", func(c *Config) { c.Safety.DisconnectGraceSec = 601 }},
		{"bee_count_neg", func(c *Config) { c.Automation.BeeCount = -1 }},
		{"bee_count_high", func(c *Config) { c.Automation.BeeCount = 51 }},
		{"planter_slots_low", func(c *Config) { c.Gameplay.Planters.MaxSlots = 0 }},
		{"planter_slots_high", func(c *Config) { c.Gameplay.Planters.MaxSlots = 4 }},
		{"planter_loot_bad", func(c *Config) { c.Gameplay.Planters.LootMode = "instant" }},
		{"menu_layout_bad", func(c *Config) { c.Gameplay.Beesmas.MenuLayoutMode = "radial" }},
		{"shaker_slot_low", func(c *Config) { c.Gameplay.Beesmas.ShakerSlot = 0 }},
		{"shaker_slot_high", func(c *Config) { c.Gameplay.Beesmas.ShakerSlot = 8 }},
		{"auto_feed_low", func(c *Config) { c.Gameplay.Tools.AutoFeedAmount = 0 }},
		{"auto_feed_high", func(c *Config) { c.Gameplay.Tools.AutoFeedAmount = 10001 }},
		{"update_channel_bad", func(c *Config) { c.Updates.Channel = "nightly" }},
		{"preset_bad_speed", func(c *Config) {
			p := c.Presets.Saved["blue_pine_meta"]
			p.MoveSpeed = 0
			c.Presets.Saved["blue_pine_meta"] = p
		}},
		{"preset_bad_bees", func(c *Config) {
			p := c.Presets.Saved["blue_pine_meta"]
			p.BeeCount = 60
			c.Presets.Saved["blue_pine_meta"] = p
		}},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			cfg := Default()
			tc.mutate(&cfg)
			if err := cfg.Validate(); err == nil {
				t.Fatalf("expected validation error for %s", tc.name)
			}
		})
	}
}
