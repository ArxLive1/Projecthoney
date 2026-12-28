//go:build windows

// Projecthoney Desktop - Windows Hidden Subprocess Attributes
// MIT License - Copyright (c) 2026 ARX

package proc

import (
	"os/exec"
	"syscall"
)

const createNoWindow = 0x08000000

// HiddenSysProcAttr returns SysProcAttr that prevents black console windows on Windows.
func HiddenSysProcAttr() *syscall.SysProcAttr {
	return &syscall.SysProcAttr{
		HideWindow:    true,
		CreationFlags: createNoWindow,
	}
}

func terminateProcess(cmd *exec.Cmd) {
	if cmd != nil && cmd.Process != nil {
		_ = cmd.Process.Kill()
	}
}
