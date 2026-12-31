// Projecthoney Desktop - Browser Launcher (Non-Windows Headless Dev Only)
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"errors"
	"fmt"
	"os/exec"
	"runtime"
)

var openBrowserFn = defaultOpenBrowser

// OpenBrowser opens an allowlisted URL on non-Windows hosts (hookable in tests).
// On Windows, Projecthoney Desktop runs inside its own native WebView2 window and refuses browser tabs.
func OpenBrowser(url string) error {
	return openBrowserFn(url)
}

func defaultOpenBrowser(rawURL string) error {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "windows":
		safeURL, ok := isAllowedExternalURL(rawURL)
		if !ok {
			return errors.New("browser launch is disabled on Windows except for allowlisted Projecthoney GitHub URLs")
		}
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", safeURL)
	case "darwin":
		cmd = exec.Command("open", rawURL)
	default:
		cmd = exec.Command("xdg-open", rawURL)
	}
	if err := cmd.Start(); err != nil {
		return fmt.Errorf("open browser: %w", err)
	}
	go func() { _ = cmd.Wait() }()
	return nil
}
