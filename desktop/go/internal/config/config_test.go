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

	// Ensure JSON schema keys serialize cleanly.
	b, err := json.Marshal(orig)
	if err != nil {
		t.Fatalf("json.Marshal failed: %v", err)
	}
	if len(b) == 0 {
		t.Fatalf("empty JSON output")
	}
}
