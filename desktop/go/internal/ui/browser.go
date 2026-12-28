// Projecthoney Desktop - Browser Launcher (Non-Windows Headless Dev Only)
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"errors"
	"fmt"
	"os/exec"
	"runtime"
)

// OpenBrowser opens the local dashboard URL on non-Windows headless dev hosts.
// On Windows, Projecthoney Desktop runs inside its own native WebView2 window and refuses browser tabs.
func OpenBrowser(url string) error {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "windows":
		return errors.New("browser launch is disabled on Windows; use the native WebView2 desktop window")
	case "darwin":
		cmd = exec.Command("open", url)
	default:
		cmd = exec.Command("xdg-open", url)
	}
	if err := cmd.Start(); err != nil {
		return fmt.Errorf("open browser: %w", err)
	}
	go func() { _ = cmd.Wait() }()
	return nil
}
