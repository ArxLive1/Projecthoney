// Projecthoney Desktop - Window Helper Unit Tests
// MIT License - Copyright (c) 2026 ARX

package window

import (
	"math"
	"testing"
)

func TestComputeScaleFactor(t *testing.T) {
	cases := []struct {
		dpi  int
		want float64
	}{
		{0, 1.0},
		{-96, 1.0},
		{96, 1.0},
		{120, 1.25},
		{144, 1.5},
		{168, 1.75},
		{192, 2.0},
	}
	for _, tc := range cases {
		got := ComputeScaleFactor(tc.dpi)
		if math.Abs(got-tc.want) > 1e-9 {
			t.Fatalf("ComputeScaleFactor(%d) = %v, want %v", tc.dpi, got, tc.want)
		}
	}
}

func TestMatchesRobloxWindow(t *testing.T) {
	titles := []string{"Roblox"}
	procs := []string{"RobloxPlayerBeta.exe", "Windows10Universal.exe"}

	if !MatchesRobloxWindow("Roblox", "RobloxPlayerBeta.exe", titles, procs) {
		t.Fatalf("expected standard RobloxPlayerBeta window to match")
	}
	if !MatchesRobloxWindow("Roblox", `C:\Users\Player\AppData\Local\Roblox\RobloxPlayerBeta.exe`, titles, procs) {
		t.Fatalf("expected full Windows path to match basename")
	}
	if !MatchesRobloxWindow("Roblox - Bee Swarm", "Windows10Universal.exe", titles, procs) {
		t.Fatalf("expected UWP Roblox window to match")
	}
	if MatchesRobloxWindow("Calculator", "Windows10Universal.exe", titles, procs) {
		t.Fatalf("expected non-Roblox UWP app to be rejected")
	}
	if MatchesRobloxWindow("Roblox Wiki - Browser", "chrome.exe", titles, procs) {
		t.Fatalf("expected browser tab with Roblox title to be rejected when process does not match")
	}
	if !MatchesRobloxWindow("Roblox", "", titles, procs) {
		t.Fatalf("expected title match fallback when process name unavailable")
	}
}

func TestClampClientRectMultiMonitorNegativeCoords(t *testing.T) {
	// Secondary monitor left of primary spans [-1920, 0).
	cx, cy, cw, ch := ClampClientRect(-1600, 100, 1280, 720, -1920, 0, 3840, 1080)
	if cx != -1600 || cy != 100 || cw != 1280 || ch != 720 {
		t.Fatalf("unexpected clamped rect: (%d,%d,%d,%d)", cx, cy, cw, ch)
	}

	// Partially off-left monitor edge.
	cx, cy, cw, ch = ClampClientRect(-2000, -50, 1000, 500, -1920, 0, 3840, 1080)
	if cx != -1920 || cy != 0 || cw != 920 || ch != 450 {
		t.Fatalf("unexpected partial clamped rect: (%d,%d,%d,%d)", cx, cy, cw, ch)
	}

	// Fully outside virtual desktop.
	cx, cy, cw, ch = ClampClientRect(5000, 0, 800, 600, -1920, 0, 3840, 1080)
	if cw != 0 || ch != 0 {
		t.Fatalf("expected empty rect for out-of-bounds window, got (%d,%d,%d,%d)", cx, cy, cw, ch)
	}
}
