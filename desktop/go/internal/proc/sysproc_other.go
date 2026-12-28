//go:build !windows

// Projecthoney Desktop - Non-Windows Subprocess Attributes
// MIT License - Copyright (c) 2026 ARX

package proc

import (
	"os/exec"
	"syscall"
)

// HiddenSysProcAttr returns nil on non-Windows platforms.
func HiddenSysProcAttr() *syscall.SysProcAttr {
	return nil
}

func terminateProcess(cmd *exec.Cmd) {
	if cmd != nil && cmd.Process != nil {
		_ = cmd.Process.Signal(syscall.SIGTERM)
	}
}
