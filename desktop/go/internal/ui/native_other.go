//go:build !windows

// Projecthoney Desktop - Non-Windows Native Window Stub
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"context"
	"errors"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/ipc"
)

// RunNativeWindow returns an error on non-Windows hosts where WebView2 is unavailable.
func RunNativeWindow(_ context.Context, _ config.Config, _ *ipc.Hub, _ *Server, _ string, _ func()) error {
	return errors.New("native WebView2 window is only supported on Windows; use --headless-server on Linux/macOS")
}
