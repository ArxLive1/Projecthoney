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

	// Mutate new v0.7.0-alpha slices/maps and ensure orig is isolated.
	cp.Presets.Saved["custom"] = PresetEntry{Name: "Custom", Field: "Rose", Pattern: "fork", PatternWidth: 4, MoveSpeed: 28, BeeCount: 40}
	cp.Gameplay.TaskPriority[0] = "gather"
	cp.Gameplay.Planters.NectarPriority[0] = "refreshing"
	cp.Gameplay.Quests.SkipGivers = append(cp.Gameplay.Quests.SkipGivers, "Brown Bear")
	cp.Gameplay.Beesmas.Stations[0] = "changed"
	cp.Gameplay.Dispensers.Items[0] = "changed"
	cp.Automation.TokenCategoryToggles["bubbles"] = false
	cp.Automation.HotbarToys["snowflake"] = HotbarToyConfig{Enabled: true, Slot: 7, IntervalSec: 60}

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
	if !orig.Automation.TokenCategoryToggles["bubbles"] {
		t.Fatalf("Clone mutated TokenCategoryToggles")
	}
	if orig.Automation.HotbarToys["snowflake"].Enabled || orig.Automation.HotbarToys["snowflake"].Slot != 2 {
		t.Fatalf("Clone mutated HotbarToys")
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
	if DefaultVersion != "0.9.0-alpha" {
		t.Fatalf("expected DefaultVersion 0.9.0-alpha, got %q", DefaultVersion)
	}
	ids := BuiltinPresetIDs()
	if len(ids) != 4 {
		t.Fatalf("expected 4 built-in preset IDs, got %d (%v)", len(ids), ids)
	}
	cfg := Default()
	if cfg.App.AlwaysOnTop || !cfg.App.CompactMode || !cfg.App.MinimizeOnStart || cfg.App.WindowWidth != 720 || cfg.App.WindowHeight != 500 {
		t.Fatalf("unexpected v0.8.2-alpha app defaults: %+v", cfg.App)
	}
	if !cfg.Safety.PauseOnFocusLoss || !cfg.Safety.AutoResumeOnFocus {
		t.Fatalf("expected PauseOnFocusLoss and AutoResumeOnFocus true by default, got %+v", cfg.Safety)
	}
	if !cfg.Updates.CheckOnStartup || cfg.Updates.AutoWikiSync {
		t.Fatalf("unexpected v0.8.2-alpha updates defaults: %+v", cfg.Updates)
	}
	if cfg.UI.ThemePreset != "obsidian_amber" || cfg.UI.AnimatedBackground != "none" || cfg.UI.BgDimOpacity != 0.85 ||
		cfg.UI.CustomAccent != "#f59e0b" || !cfg.UI.AutoThemeAccent || cfg.UI.FontVibe != "clean_sans" ||
		cfg.UI.AnimSpeed != 1.0 || cfg.UI.AnimIntensity != 1.0 || cfg.UI.CardOpacity != 0.88 ||
		!cfg.UI.TranslucentCards || !cfg.UI.GlowEffects || !cfg.UI.EcoPauseOnFocus {
		t.Fatalf("unexpected v0.8.2-alpha ui defaults: %+v", cfg.UI)
	}
	if cfg.RemoteDashboard.Enabled || cfg.RemoteDashboard.BindHost != "127.0.0.1" || cfg.RemoteDashboard.Port != 8790 {
		t.Fatalf("unexpected v0.8.2-alpha remote_dashboard defaults: %+v", cfg.RemoteDashboard)
	}
	if cfg.Vision.ModelPath != "models/yolov8n_bss.onnx" || !cfg.Vision.OverlayEnabled || !cfg.Vision.LivePreviewEnabled {
		t.Fatalf("unexpected vision defaults: %+v", cfg.Vision)
	}
	if cfg.Automation.Pattern != "ai_gather" || cfg.Automation.HiveColor != "blue" || !cfg.Automation.AutoSprinkler || !cfg.Automation.DriftCompensation ||
		cfg.Automation.HiveSlot != 1 || cfg.Automation.ConvertReturnMode != "cannon" || cfg.Automation.GatherSecs != 5 ||
		cfg.Automation.SprinklerType != "auto" || cfg.Automation.LeftClickMode != "hold_reengage" {
		t.Fatalf("unexpected automation defaults: %+v", cfg.Automation)
	}
	if cfg.Gameplay.Tools.AutoBuyTreatsEnabled || cfg.Gameplay.Tools.AutoBuyTreatsAmount != 1000 || !cfg.Gameplay.Tools.AutoBuyTreatsWalk || cfg.Gameplay.Tools.AutoBuyTreatsFeedAfter {
		t.Fatalf("unexpected auto_buy_treats defaults: %+v", cfg.Gameplay.Tools)
	}
	if len(cfg.Automation.TokenCategoryToggles) != 8 || len(cfg.Automation.HotbarToys) != 5 {
		t.Fatalf("unexpected toggle/toy counts: toggles=%d toys=%d", len(cfg.Automation.TokenCategoryToggles), len(cfg.Automation.HotbarToys))
	}
	for k, v := range cfg.Automation.TokenCategoryToggles {
		if !v {
			t.Fatalf("expected token category %q enabled by default", k)
		}
	}
	for k, toy := range cfg.Automation.HotbarToys {
		if toy.Enabled {
			t.Fatalf("expected hotbar toy %q disabled (opt-in) by default", k)
		}
	}
	if cfg.Presets.Active != "blue_pine_meta" {
		t.Fatalf("expected active preset blue_pine_meta, got %q", cfg.Presets.Active)
	}
	for _, id := range ids {
		p, ok := cfg.Presets.Saved[id]
		if !ok {
			t.Fatalf("missing seeded built-in preset %q", id)
		}
		if p.Pattern != "ai_gather" {
			t.Fatalf("expected preset %q to default to ai_gather, got %q", id, p.Pattern)
		}
	}
	// BuiltinPresetIDs returns a fresh copy.
	ids[0] = "tampered"
	if BuiltinPresetIDs()[0] != "blue_pine_meta" {
		t.Fatalf("BuiltinPresetIDs leaked mutable backing slice")
	}
}

func TestDefaultMatchesDesktopConfigJSON(t *testing.T) {
	diskPath := filepath.Join("..", "..", "..", "config.json")
	diskCfg, err := Load(diskPath)
	if err != nil {
		t.Fatalf("Load(%s) failed: %v", diskPath, err)
	}
	def := Default()
	if diskCfg.App != def.App || diskCfg.UI != def.UI || diskCfg.RemoteDashboard != def.RemoteDashboard || diskCfg.Updates != def.Updates {
		t.Fatalf("desktop/config.json mismatch with Default(): disk=%+v/%+v/%+v/%+v def=%+v/%+v/%+v/%+v",
			diskCfg.App, diskCfg.UI, diskCfg.RemoteDashboard, diskCfg.Updates,
			def.App, def.UI, def.RemoteDashboard, def.Updates)
	}
	if diskCfg.Safety.AutoResumeOnFocus != def.Safety.AutoResumeOnFocus || diskCfg.Safety.PauseOnFocusLoss != def.Safety.PauseOnFocusLoss {
		t.Fatalf("desktop/config.json safety mismatch: disk=%+v default=%+v", diskCfg.Safety, def.Safety)
	}
	if diskCfg.Automation.HiveSlot != def.Automation.HiveSlot ||
		diskCfg.Automation.ConvertReturnMode != def.Automation.ConvertReturnMode ||
		diskCfg.Automation.GatherSecs != def.Automation.GatherSecs ||
		diskCfg.Automation.SprinklerType != def.Automation.SprinklerType ||
		diskCfg.Automation.LeftClickMode != def.Automation.LeftClickMode {
		t.Fatalf("desktop/config.json automation mismatch: disk=%+v default=%+v", diskCfg.Automation, def.Automation)
	}
	if diskCfg.Gameplay.Tools != def.Gameplay.Tools {
		t.Fatalf("desktop/config.json gameplay.tools mismatch: disk=%+v default=%+v", diskCfg.Gameplay.Tools, def.Gameplay.Tools)
	}
	for id, want := range def.Presets.Saved {
		got, ok := diskCfg.Presets.Saved[id]
		if !ok || got != want {
			t.Fatalf("preset %q mismatch: disk=%+v default=%+v", id, got, want)
		}
	}
	for k, want := range def.Automation.HotbarToys {
		got, ok := diskCfg.Automation.HotbarToys[k]
		if !ok || got != want {
			t.Fatalf("hotbar toy %q mismatch: disk=%+v default=%+v", k, got, want)
		}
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
	if cfg.Vision.CaptureMode != "auto" || !cfg.Vision.HUDCalibrationOverlay || !cfg.Vision.OverlayEnabled || !cfg.Vision.LivePreviewEnabled {
		t.Fatalf("unexpected vision defaults: %+v", cfg.Vision)
	}
	if !cfg.Safety.CurrentSessionOnly || !cfg.Safety.ShiftLockGuard || !cfg.Safety.CloseMenusBeforeTravel || cfg.Safety.DisconnectGraceSec != 90 {
		t.Fatalf("unexpected safety defaults: %+v", cfg.Safety)
	}
	if cfg.Automation.Field != "Pine Tree" || cfg.Automation.BeeCount != 45 || !cfg.Automation.HasteCompensation || cfg.Automation.Pattern != "e_lol" {
		t.Fatalf("unexpected automation defaults: %+v", cfg.Automation)
	}
	if cfg.Automation.HiveColor != "blue" || cfg.Automation.SprinklerSlot != 1 || cfg.Automation.MaxDriftStuds != 18 || cfg.Automation.BackpackConvertPct != 95 {
		t.Fatalf("unexpected automation defaults on legacy load: %+v", cfg.Automation)
	}
	if cfg.App.WindowWidth != 720 || cfg.App.WindowHeight != 500 || !cfg.App.CompactMode || cfg.App.AlwaysOnTop {
		t.Fatalf("unexpected v0.8 app defaults on legacy load: %+v", cfg.App)
	}
	if cfg.UI.ThemePreset != "obsidian_amber" || cfg.UI.AnimatedBackground != "none" || cfg.UI.BgDimOpacity != 0.85 ||
		cfg.UI.CustomAccent != "#f59e0b" || !cfg.UI.AutoThemeAccent || cfg.UI.FontVibe != "clean_sans" ||
		cfg.UI.AnimSpeed != 1.0 || cfg.UI.AnimIntensity != 1.0 || cfg.UI.CardOpacity != 0.88 ||
		!cfg.UI.TranslucentCards || !cfg.UI.GlowEffects || !cfg.UI.EcoPauseOnFocus {
		t.Fatalf("unexpected v0.8.1 ui defaults on legacy load: %+v", cfg.UI)
	}
	if cfg.RemoteDashboard.Enabled || cfg.RemoteDashboard.BindHost != "127.0.0.1" || cfg.RemoteDashboard.Port != 8790 {
		t.Fatalf("unexpected v0.8 remote defaults on legacy load: %+v", cfg.RemoteDashboard)
	}
	if len(cfg.Presets.Saved) != 4 || cfg.Presets.Active != "blue_pine_meta" {
		t.Fatalf("expected 4 seeded presets on legacy load, got active=%q len=%d", cfg.Presets.Active, len(cfg.Presets.Saved))
	}
	if len(cfg.Gameplay.Beesmas.Stations) != 9 || len(cfg.Gameplay.Dispensers.Items) != 7 {
		t.Fatalf("unexpected gameplay defaults: stations=%d items=%d", len(cfg.Gameplay.Beesmas.Stations), len(cfg.Gameplay.Dispensers.Items))
	}
	if cfg.Updates.Channel != "alpha" || !cfg.Updates.CheckOnStartup || cfg.Updates.AutoWikiSync {
		t.Fatalf("unexpected updates defaults: %+v", cfg.Updates)
	}
}

func TestLegacyV06JSONCompat(t *testing.T) {
	legacy := []byte(`{
		"app": {"name":"Projecthoney Desktop","version":"0.6.0-alpha","credits":"ARX","host":"127.0.0.1","port":8787,"open_gui_on_start":true},
		"vision": {"confidence_threshold":0.40,"iou_threshold":0.45,"target_fps":30,"capture_source":"roblox","capture_mode":"window_direct","overlay_enabled":false},
		"automation": {"field":"Pepper","bee_count":45,"pattern":"corner_x_snake","pattern_width":6,"move_speed":28.0,"token_category_toggles":{"bubbles":false}}
	}`)
	cfg, err := ParseJSON(legacy)
	if err != nil {
		t.Fatalf("ParseJSON rejected v0.6.0 config with window_direct: %v", err)
	}
	if cfg.Vision.CaptureMode != "window_direct" || cfg.Vision.OverlayEnabled {
		t.Fatalf("explicit v0.6 vision settings lost: %+v", cfg.Vision)
	}
	if cfg.Automation.TokenCategoryToggles["bubbles"] != false || !cfg.Automation.TokenCategoryToggles["token_link"] {
		t.Fatalf("expected merged token_category_toggles defaults, got %+v", cfg.Automation.TokenCategoryToggles)
	}
	if len(cfg.Automation.HotbarToys) != 5 {
		t.Fatalf("expected default hotbar toys filled on legacy v0.6 load, got %+v", cfg.Automation.HotbarToys)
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

func TestNormalizeZeroV08Fields(t *testing.T) {
	raw := []byte(`{"app":{"window_width":0,"window_height":0},"ui":{"bg_dim_opacity":0,"custom_accent":"","font_vibe":"","anim_speed":0,"anim_intensity":0,"card_opacity":0},"remote_dashboard":{"bind_host":"","port":0}}`)
	cfg, err := ParseJSON(raw)
	if err != nil {
		t.Fatalf("ParseJSON failed: %v", err)
	}
	if cfg.App.WindowWidth != 720 || cfg.App.WindowHeight != 500 ||
		cfg.UI.BgDimOpacity != 0.85 || cfg.UI.CustomAccent != "#f59e0b" ||
		cfg.UI.FontVibe != "clean_sans" || cfg.UI.AnimSpeed != 1.0 ||
		cfg.UI.AnimIntensity != 1.0 || cfg.UI.CardOpacity != 0.88 ||
		cfg.RemoteDashboard.BindHost != "127.0.0.1" || cfg.RemoteDashboard.Port != 8790 {
		t.Fatalf("zero fields did not normalize cleanly: app=%+v ui=%+v remote=%+v", cfg.App, cfg.UI, cfg.RemoteDashboard)
	}
}

func TestUIConfigAllEnumsAndV08Compat(t *testing.T) {
	allAnimBgs := []string{
		"none", "liquid_gold_silk", "glass_bokeh", "honeycomb_pulse", "golden_particles",
		"pollen_bees", "hive_mind_neural", "saturn_orrery", "earth_horizon",
		"nebula_star_shower", "sky_lanterns", "sakura_twilight", "rain_on_glass",
		"coder_stream", "circuit_nodes", "roblox_obby_studs", "custom_sprites",
	}
	if len(allAnimBgs) != 17 {
		t.Fatalf("expected 17 animated_background values, got %d", len(allAnimBgs))
	}
	for _, bg := range allAnimBgs {
		cfg := Default()
		cfg.UI.AnimatedBackground = bg
		if err := cfg.Validate(); err != nil {
			t.Fatalf("animated_background %q rejected: %v", bg, err)
		}
	}

	allFontVibes := []string{
		"clean_sans", "coder_mono", "hacker_term", "cyber_display", "playful_round", "retro_arcade",
	}
	if len(allFontVibes) != 6 {
		t.Fatalf("expected 6 font_vibe values, got %d", len(allFontVibes))
	}
	for _, fv := range allFontVibes {
		cfg := Default()
		cfg.UI.FontVibe = fv
		if err := cfg.Validate(); err != nil {
			t.Fatalf("font_vibe %q rejected: %v", fv, err)
		}
	}

	// Backward-compat JSON from v0.8.0-alpha omitting new ui fields keeps true defaults.
	v08 := []byte(`{"app":{"version":"0.8.0-alpha"},"ui":{"theme_preset":"midnight_blue","animated_background":"honeycomb_pulse","bg_dim_opacity":0.80}}`)
	cfg, err := ParseJSON(v08)
	if err != nil {
		t.Fatalf("ParseJSON rejected v0.8.0-alpha config: %v", err)
	}
	if cfg.UI.ThemePreset != "midnight_blue" || cfg.UI.AnimatedBackground != "honeycomb_pulse" || cfg.UI.BgDimOpacity != 0.80 {
		t.Fatalf("existing v0.8.0-alpha ui fields lost: %+v", cfg.UI)
	}
	if !cfg.UI.AutoThemeAccent || !cfg.UI.TranslucentCards || !cfg.UI.GlowEffects || !cfg.UI.EcoPauseOnFocus {
		t.Fatalf("omitted v0.8.1 boolean ui fields should default true: %+v", cfg.UI)
	}
	if cfg.UI.CustomAccent != "#f59e0b" || cfg.UI.FontVibe != "clean_sans" || cfg.UI.AnimSpeed != 1.0 || cfg.UI.AnimIntensity != 1.0 || cfg.UI.CardOpacity != 0.88 {
		t.Fatalf("omitted v0.8.1 ui fields did not get defaults: %+v", cfg.UI)
	}

	// Explicit false booleans and uppercase hex accent normalization persist cleanly.
	explicit := []byte(`{"ui":{"custom_accent":"#AB12EF","auto_theme_accent":false,"translucent_cards":false,"glow_effects":false,"eco_pause_on_focus":false,"bg_dim_opacity":0.20,"anim_speed":3.0,"anim_intensity":2.0,"card_opacity":0.45}}`)
	cfg2, err := ParseJSON(explicit)
	if err != nil {
		t.Fatalf("ParseJSON rejected valid boundary ui config: %v", err)
	}
	if cfg2.UI.CustomAccent != "#ab12ef" {
		t.Fatalf("expected lowercased custom_accent #ab12ef, got %q", cfg2.UI.CustomAccent)
	}
	if cfg2.UI.AutoThemeAccent || cfg2.UI.TranslucentCards || cfg2.UI.GlowEffects || cfg2.UI.EcoPauseOnFocus {
		t.Fatalf("explicit false booleans were overwritten: %+v", cfg2.UI)
	}
}

func TestValidationNewFieldsBounds(t *testing.T) {
	cases := []struct {
		name   string
		mutate func(*Config)
	}{
		{"win_w_low", func(c *Config) { c.App.WindowWidth = 519 }},
		{"win_w_high", func(c *Config) { c.App.WindowWidth = 2561 }},
		{"win_h_low", func(c *Config) { c.App.WindowHeight = 379 }},
		{"win_h_high", func(c *Config) { c.App.WindowHeight = 1601 }},
		{"bad_theme_preset", func(c *Config) { c.UI.ThemePreset = "neon_purple" }},
		{"bad_anim_bg", func(c *Config) { c.UI.AnimatedBackground = "matrix" }},
		{"bg_dim_low", func(c *Config) { c.UI.BgDimOpacity = 0.19 }},
		{"bg_dim_high", func(c *Config) { c.UI.BgDimOpacity = 0.99 }},
		{"accent_short", func(c *Config) { c.UI.CustomAccent = "#fff" }},
		{"accent_no_hash", func(c *Config) { c.UI.CustomAccent = "f59e0b" }},
		{"accent_bad_hex", func(c *Config) { c.UI.CustomAccent = "#gggggg" }},
		{"accent_long", func(c *Config) { c.UI.CustomAccent = "#1234567" }},
		{"bad_font_vibe", func(c *Config) { c.UI.FontVibe = "comic_sans" }},
		{"anim_speed_low", func(c *Config) { c.UI.AnimSpeed = 0.24 }},
		{"anim_speed_high", func(c *Config) { c.UI.AnimSpeed = 3.01 }},
		{"anim_intensity_low", func(c *Config) { c.UI.AnimIntensity = 0.24 }},
		{"anim_intensity_high", func(c *Config) { c.UI.AnimIntensity = 2.01 }},
		{"card_opacity_low", func(c *Config) { c.UI.CardOpacity = 0.44 }},
		{"card_opacity_high", func(c *Config) { c.UI.CardOpacity = 1.01 }},
		{"remote_bind_bad", func(c *Config) { c.RemoteDashboard.BindHost = "192.168.1.5" }},
		{"remote_port_low", func(c *Config) { c.RemoteDashboard.Port = 80 }},
		{"remote_port_high", func(c *Config) { c.RemoteDashboard.Port = 70000 }},
		{"bad_capture_mode", func(c *Config) { c.Vision.CaptureMode = "dx9" }},
		{"grace_low", func(c *Config) { c.Safety.DisconnectGraceSec = 14 }},
		{"grace_high", func(c *Config) { c.Safety.DisconnectGraceSec = 601 }},
		{"bee_count_neg", func(c *Config) { c.Automation.BeeCount = -1 }},
		{"bee_count_high", func(c *Config) { c.Automation.BeeCount = 51 }},
		{"bad_hive_color", func(c *Config) { c.Automation.HiveColor = "purple" }},
		{"sprinkler_slot_low", func(c *Config) { c.Automation.SprinklerSlot = 0 }},
		{"sprinkler_slot_high", func(c *Config) { c.Automation.SprinklerSlot = 8 }},
		{"bad_field_anchor", func(c *Config) { c.Automation.FieldAnchor = "middle" }},
		{"drift_low", func(c *Config) { c.Automation.MaxDriftStuds = 3 }},
		{"drift_high", func(c *Config) { c.Automation.MaxDriftStuds = 61 }},
		{"bag_pct_low", func(c *Config) { c.Automation.BackpackConvertPct = 49 }},
		{"bag_pct_high", func(c *Config) { c.Automation.BackpackConvertPct = 101 }},
		{"toy_slot_low", func(c *Config) { c.Automation.HotbarToys["snowflake"] = HotbarToyConfig{Slot: 0, IntervalSec: 60} }},
		{"toy_interval_zero", func(c *Config) { c.Automation.HotbarToys["snowflake"] = HotbarToyConfig{Slot: 2, IntervalSec: 0} }},
		{"planter_slots_low", func(c *Config) { c.Gameplay.Planters.MaxSlots = 0 }},
		{"planter_slots_high", func(c *Config) { c.Gameplay.Planters.MaxSlots = 4 }},
		{"planter_loot_bad", func(c *Config) { c.Gameplay.Planters.LootMode = "instant" }},
		{"menu_layout_bad", func(c *Config) { c.Gameplay.Beesmas.MenuLayoutMode = "radial" }},
		{"shaker_slot_low", func(c *Config) { c.Gameplay.Beesmas.ShakerSlot = 0 }},
		{"shaker_slot_high", func(c *Config) { c.Gameplay.Beesmas.ShakerSlot = 8 }},
		{"auto_feed_low", func(c *Config) { c.Gameplay.Tools.AutoFeedAmount = 0 }},
		{"auto_feed_high", func(c *Config) { c.Gameplay.Tools.AutoFeedAmount = 10001 }},
		{"hive_slot_low", func(c *Config) { c.Automation.HiveSlot = 0 }},
		{"hive_slot_high", func(c *Config) { c.Automation.HiveSlot = 7 }},
		{"convert_return_bad", func(c *Config) { c.Automation.ConvertReturnMode = "teleport" }},
		{"gather_secs_low", func(c *Config) { c.Automation.GatherSecs = 0 }},
		{"gather_secs_high", func(c *Config) { c.Automation.GatherSecs = 86401 }},
		{"sprinkler_type_bad", func(c *Config) { c.Automation.SprinklerType = "mythic" }},
		{"left_click_mode_bad", func(c *Config) { c.Automation.LeftClickMode = "spam" }},
		{"auto_buy_treats_low", func(c *Config) { c.Gameplay.Tools.AutoBuyTreatsAmount = 0 }},
		{"auto_buy_treats_high", func(c *Config) { c.Gameplay.Tools.AutoBuyTreatsAmount = MaxAutoBuyTreatsAmount + 1 }},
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

func TestV081CompatAndV082Normalize(t *testing.T) {
	// v0.8.1 config omitting new fields keeps safe v0.9 defaults (no-reset cannon + 5s gather).
	v081 := []byte(`{"app":{"version":"0.8.1-alpha"},"automation":{"field":"Rose","pattern":"ai_gather"},"gameplay":{"tools":{"auto_feed_amount":100}}}`)
	cfg, err := ParseJSON(v081)
	if err != nil {
		t.Fatalf("ParseJSON rejected v0.8.1-alpha config: %v", err)
	}
	if !cfg.Safety.AutoResumeOnFocus {
		t.Fatalf("omitted auto_resume_on_focus should default true")
	}
	if !cfg.App.MinimizeOnStart {
		t.Fatalf("omitted minimize_on_start should default true")
	}
	if cfg.Automation.HiveSlot != 1 || cfg.Automation.ConvertReturnMode != "cannon" || cfg.Automation.GatherSecs != 5 ||
		cfg.Automation.SprinklerType != "auto" || cfg.Automation.LeftClickMode != "hold_reengage" {
		t.Fatalf("unexpected automation defaults on v0.8.1 load: %+v", cfg.Automation)
	}
	if cfg.Gameplay.Tools.AutoBuyTreatsEnabled || cfg.Gameplay.Tools.AutoBuyTreatsAmount != 1000 ||
		!cfg.Gameplay.Tools.AutoBuyTreatsWalk || cfg.Gameplay.Tools.AutoBuyTreatsFeedAfter {
		t.Fatalf("unexpected tools defaults on v0.8.1 load: %+v", cfg.Gameplay.Tools)
	}

	// Explicit zero/empty new fields normalize cleanly.
	zeros := []byte(`{"app":{"minimize_on_start":false},"safety":{"auto_resume_on_focus":false},"automation":{"hive_slot":0,"convert_return_mode":"","gather_secs":0,"sprinkler_type":"","left_click_mode":""},"gameplay":{"tools":{"auto_buy_treats_amount":0}}}`)
	cfg2, err := ParseJSON(zeros)
	if err != nil {
		t.Fatalf("ParseJSON failed on zero fields: %v", err)
	}
	if cfg2.App.MinimizeOnStart {
		t.Fatalf("explicit minimize_on_start=false must persist")
	}
	if cfg2.Safety.AutoResumeOnFocus {
		t.Fatalf("explicit auto_resume_on_focus=false must persist")
	}
	if cfg2.Automation.HiveSlot != 1 || cfg2.Automation.ConvertReturnMode != "cannon" || cfg2.Automation.GatherSecs != 5 ||
		cfg2.Automation.SprinklerType != "auto" || cfg2.Automation.LeftClickMode != "hold_reengage" ||
		cfg2.Gameplay.Tools.AutoBuyTreatsAmount != 1000 {
		t.Fatalf("zero/empty fields did not normalize cleanly: auto=%+v tools=%+v", cfg2.Automation, cfg2.Gameplay.Tools)
	}
}

func TestShorthandAmountAndLegacyGatherMinsMigration(t *testing.T) {
	// Direct parser edge cases.
	validCases := map[string]int64{
		"1":        1,
		"100k":     100_000,
		"1.25M":    1_250_000,
		"25,000":   25_000,
		"1B":       1_000_000_000,
		"1T":       1_000_000_000_000,
		"25.5T":    25_500_000_000_000,
		"2.5e12":   2_500_000_000_000,
		"1000T":    1_000_000_000_000_000,
		"1Qa":      1_000_000_000_000_000,
	}
	for input, want := range validCases {
		got, err := ParseShorthandAmount(input)
		if err != nil {
			t.Fatalf("ParseShorthandAmount(%q) unexpected error: %v", input, err)
		}
		if got != want {
			t.Fatalf("ParseShorthandAmount(%q) = %d, want %d", input, got, want)
		}
	}
	invalidCases := []string{"", "0", "-5", "1,2", "1.2345k", "1.5", "1001T", "invalid"}
	for _, input := range invalidCases {
		if got, err := ParseShorthandAmount(input); err == nil {
			t.Fatalf("ParseShorthandAmount(%q) expected error, got %d", input, got)
		}
	}

	// ToolsConfig.UnmarshalJSON accepts shorthand strings and rejects invalid strings.
	for _, tc := range []struct {
		raw  string
		want int64
	}{
		{`{"gameplay":{"tools":{"auto_buy_treats_amount":"1T"}}}`, 1_000_000_000_000},
		{`{"gameplay":{"tools":{"auto_buy_treats_amount":"1.25M"}}}`, 1_250_000},
		{`{"gameplay":{"tools":{"auto_buy_treats_amount":"25.5T"}}}`, 25_500_000_000_000},
	} {
		cfg, err := ParseJSON([]byte(tc.raw))
		if err != nil {
			t.Fatalf("ParseJSON(%s) unexpected error: %v", tc.raw, err)
		}
		if cfg.Gameplay.Tools.AutoBuyTreatsAmount != tc.want {
			t.Fatalf("ParseJSON(%s) got %d, want %d", tc.raw, cfg.Gameplay.Tools.AutoBuyTreatsAmount, tc.want)
		}
	}
	if _, err := ParseJSON([]byte(`{"gameplay":{"tools":{"auto_buy_treats_amount":"invalid"}}}`)); err == nil {
		t.Fatalf("expected ParseJSON error for invalid auto_buy_treats_amount shorthand string")
	}

	// Legacy gather_mins migrates to gather_secs and legacy "reset" coerces to "cannon".
	legacy := []byte(`{"automation":{"gather_mins":2,"convert_return_mode":"reset"}}`)
	cfg, err := ParseJSON(legacy)
	if err != nil {
		t.Fatalf("ParseJSON legacy failed: %v", err)
	}
	if cfg.Automation.GatherSecs != 120 {
		t.Fatalf("expected legacy gather_mins=2 to migrate to gather_secs=120, got %d", cfg.Automation.GatherSecs)
	}
	if cfg.Automation.ConvertReturnMode != "cannon" {
		t.Fatalf("expected legacy convert_return_mode=reset to coerce to cannon, got %q", cfg.Automation.ConvertReturnMode)
	}
}

