// Projecthoney Desktop - Global Hotkey Definitions
// MIT License - Copyright (c) 2026 ARX

package hotkey

import (
	"fmt"
	"strings"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
)

// Callbacks receives instant global hotkey events (default F3/F1/F2).
type Callbacks struct {
	OnEmergencyStop func()
	OnTogglePause   func()
	OnToggleOverlay func()
	OnConflicts     func([]string)
	OnLog           func(level, msg string)
}

// ParseVirtualKey maps common keybind names (F1..F24, letters, digits) to Win32 VK codes.
func ParseVirtualKey(name string) (uint32, bool) {
	upper := strings.ToUpper(strings.TrimSpace(name))
	if strings.HasPrefix(upper, "F") && len(upper) >= 2 && len(upper) <= 3 {
		var n int
		if _, err := fmt.Sscanf(upper[1:], "%d", &n); err == nil && n >= 1 && n <= 24 {
			return uint32(0x6F + n), true
		}
	}
	if len(upper) == 1 {
		ch := upper[0]
		if (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') {
			return uint32(ch), true
		}
	}
	switch upper {
	case "PAUSE":
		return 0x13, true
	case "ESC", "ESCAPE":
		return 0x1B, true
	case "SPACE":
		return 0x20, true
	case "HOME":
		return 0x24, true
	case "END":
		return 0x23, true
	case "INSERT", "INS":
		return 0x2D, true
	case "DELETE", "DEL":
		return 0x2E, true
	}
	return 0, false
}

func resolveBindings(kb config.KeybindsConfig) (vkStop, vkPause, vkOverlay uint32) {
	vkStop, ok := ParseVirtualKey(kb.EmergencyStop)
	if !ok {
		vkStop = 0x72 // VK_F3
	}
	vkPause, ok = ParseVirtualKey(kb.TogglePause)
	if !ok {
		vkPause = 0x70 // VK_F1
	}
	vkOverlay, ok = ParseVirtualKey(kb.ToggleOverlay)
	if !ok {
		vkOverlay = 0x71 // VK_F2
	}
	return vkStop, vkPause, vkOverlay
}
