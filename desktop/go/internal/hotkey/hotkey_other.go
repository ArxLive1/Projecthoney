//go:build !windows

// Projecthoney Desktop - Non-Windows Global Hotkey Stub
// MIT License - Copyright (c) 2026 ARX

package hotkey

import (
	"context"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
)

// Listener is a safe no-op stub on non-Windows platforms.
type Listener struct {
	kb config.KeybindsConfig
	cb Callbacks
}

// NewListener creates a stub hotkey listener.
func NewListener(kb config.KeybindsConfig, cb Callbacks) *Listener {
	return &Listener{kb: kb, cb: cb}
}

// Start is a no-op on non-Windows hosts; use UI or HTTP/WS controls instead.
func (l *Listener) Start(_ context.Context) error {
	if l.cb.OnLog != nil {
		l.cb.OnLog("info", "Global OS hotkeys are active on Windows; web UI & API controls enabled")
	}
	return nil
}

// Stop is a no-op on non-Windows hosts.
func (l *Listener) Stop() {}
