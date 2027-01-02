// Projecthoney Desktop - Window Telemetry Types & Geometry Helpers
// MIT License - Copyright (c) 2026 ARX

package window

import (
	"path/filepath"
	"strings"
)

// WindowInfo reports the located Roblox client area and DPI scaling state.
type WindowInfo struct {
	Found       bool    `json:"found"`
	HWND        string  `json:"hwnd"`
	Title       string  `json:"title"`
	ClassName   string  `json:"class_name"`
	ProcessName string  `json:"process_name"`
	ClientX     int     `json:"client_x"`
	ClientY     int     `json:"client_y"`
	ClientW     int     `json:"client_w"`
	ClientH     int     `json:"client_h"`
	DPI         int     `json:"dpi"`
	ScaleFactor float64 `json:"scale_factor"`
	IsFocused   bool    `json:"is_focused"`
	IsMinimized bool    `json:"is_minimized"`
	SessionID   uint32  `json:"session_id"`
}

// ComputeScaleFactor converts Windows DPI (96 = 100%) to a scale multiplier.
func ComputeScaleFactor(dpi int) float64 {
	if dpi <= 0 {
		return 1.0
	}
	return float64(dpi) / 96.0
}

// NormalizeDPI guarantees safe default DPI (96) and matching scale factor.
func (w *WindowInfo) NormalizeDPI() {
	if w.DPI <= 0 {
		w.DPI = 96
	}
	w.ScaleFactor = ComputeScaleFactor(w.DPI)
}

// EmptyWindowInfo returns a default not-found WindowInfo with 96 DPI (1.0x).
func EmptyWindowInfo() WindowInfo {
	return WindowInfo{
		DPI:         96,
		ScaleFactor: 1.0,
	}
}

// MatchesSession returns true when session isolation is disabled, either session ID is unknown (0),
// or both IDs match the active Windows/RDP session.
func MatchesSession(currentSession, windowSession uint32, enforce bool) bool {
	if !enforce || currentSession == 0 || windowSession == 0 {
		return true
	}
	return currentSession == windowSession
}

var excludedWindowProcesses = map[string]struct{}{
	"chrome.exe":                             {},
	"msedge.exe":                             {},
	"firefox.exe":                            {},
	"brave.exe":                              {},
	"opera.exe":                              {},
	"operagx.exe":                            {},
	"vivaldi.exe":                            {},
	"arc.exe":                                {},
	"discord.exe":                            {},
	"code.exe":                               {},
	"explorer.exe":                           {},
	"projecthoney-desktop.exe":               {},
	"projecthoney-desktop-windows-amd64.exe": {},
	"projecthoney-vision.exe":                {},
}

// IsExcludedProcess reports whether a process basename is a browser, editor, or self window.
func IsExcludedProcess(processName string) bool {
	procClean := strings.TrimSpace(strings.ReplaceAll(processName, "\\", "/"))
	if procClean == "" {
		return false
	}
	_, excluded := excludedWindowProcesses[strings.ToLower(filepath.Base(procClean))]
	return excluded
}

// MatchesRobloxWindow checks title substrings and process basenames case-insensitively.
func MatchesRobloxWindow(title, processName string, targetTitles, targetProcs []string) bool {
	titleLower := strings.ToLower(strings.TrimSpace(title))
	procClean := strings.TrimSpace(strings.ReplaceAll(processName, "\\", "/"))
	procBaseLower := ""
	if procClean != "" {
		procBaseLower = strings.ToLower(filepath.Base(procClean))
	}
	if procBaseLower != "" {
		if _, excluded := excludedWindowProcesses[procBaseLower]; excluded {
			return false
		}
	}

	titleMatch := false
	for _, want := range targetTitles {
		w := strings.ToLower(strings.TrimSpace(want))
		if w != "" && strings.Contains(titleLower, w) {
			titleMatch = true
			break
		}
	}

	if procBaseLower != "" {
		if (procBaseLower == "applicationframehost.exe" || procBaseLower == "robloxplayerlauncher.exe") && len(targetTitles) > 0 {
			return titleMatch
		}
		if len(targetProcs) > 0 {
			for _, wantProc := range targetProcs {
				p := strings.ToLower(strings.TrimSpace(wantProc))
				if p != "" && procBaseLower == p {
					// If a title list is configured, still require title match for generic hosts.
					if (p == "windows10universal.exe" || p == "applicationframehost.exe") && len(targetTitles) > 0 {
						return titleMatch
					}
					return true
				}
			}
		}
	}

	return titleMatch && len(targetTitles) > 0 && procBaseLower == ""
}

// ClampClientRect clamps a physical client rect (including negative multi-monitor origins)
// against virtual desktop bounds.
func ClampClientRect(x, y, w, h, vx, vy, vw, vh int) (cx, cy, cw, ch int) {
	if w <= 0 || h <= 0 || vw <= 0 || vh <= 0 {
		return 0, 0, 0, 0
	}
	left := max(x, vx)
	top := max(y, vy)
	right := min(x+w, vx+vw)
	bottom := min(y+h, vy+vh)
	if right <= left || bottom <= top {
		return 0, 0, 0, 0
	}
	return left, top, right - left, bottom - top
}
