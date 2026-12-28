// Projecthoney Desktop - Browser Launcher (Zero Console Window on Windows)
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"fmt"
	"os/exec"
	"runtime"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/proc"
)

// OpenBrowser opens the local dashboard URL without flashing a console window on Windows.
func OpenBrowser(url string) error {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "windows":
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", url)
		cmd.SysProcAttr = proc.HiddenSysProcAttr()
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
