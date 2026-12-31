//go:build !windows

// Projecthoney Desktop - Non-Windows Window Locator Stub
// MIT License - Copyright (c) 2026 ARX

package window

// EnableDPIAwareness is a safe no-op on non-Windows platforms.
func EnableDPIAwareness() error {
	return nil
}

// LocateRobloxWindow returns an empty WindowInfo with 96 DPI (1.0x) on non-Windows hosts.
func LocateRobloxWindow(_, _ []string) WindowInfo {
	return EmptyWindowInfo()
}

// FocusWindow is a no-op returning false on non-Windows hosts.
func FocusWindow(_, _ []string) bool {
	return false
}
