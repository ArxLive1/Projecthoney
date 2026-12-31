//go:build !windows

// Projecthoney Desktop - Virtual Input Backend (Non-Windows)
// MIT License - Copyright (c) 2026 ARX

package input

import (
	"sort"
	"strings"
	"sync"
)

// VirtualBackend tracks held keys, mouse state, and cursor actions in memory on Linux/macOS and tests.
type VirtualBackend struct {
	mu        sync.Mutex
	heldKeys  map[string]bool
	mouseDown map[string]bool
	cursorX   int
	cursorY   int
}

// NewBackend returns the safe virtual backend on non-Windows platforms.
func NewBackend() Backend {
	return &VirtualBackend{
		heldKeys:  make(map[string]bool),
		mouseDown: make(map[string]bool),
	}
}

func (b *VirtualBackend) KeyDown(key string) error {
	key = strings.TrimSpace(key)
	if key == "" {
		return nil
	}
	b.mu.Lock()
	b.heldKeys[key] = true
	b.mu.Unlock()
	return nil
}

func (b *VirtualBackend) KeyUp(key string) error {
	key = strings.TrimSpace(key)
	if key == "" {
		return nil
	}
	b.mu.Lock()
	delete(b.heldKeys, key)
	b.mu.Unlock()
	return nil
}

func (b *VirtualBackend) MouseDown(button string) error {
	btn := strings.ToLower(strings.TrimSpace(button))
	if btn == "" {
		btn = "left"
	}
	b.mu.Lock()
	b.mouseDown[btn] = true
	b.mu.Unlock()
	return nil
}

func (b *VirtualBackend) MouseUp(button string) error {
	btn := strings.ToLower(strings.TrimSpace(button))
	if btn == "" {
		btn = "left"
	}
	b.mu.Lock()
	delete(b.mouseDown, btn)
	b.mu.Unlock()
	return nil
}

func (b *VirtualBackend) MoveCursor(x, y int) error {
	b.mu.Lock()
	b.cursorX = x
	b.cursorY = y
	b.mu.Unlock()
	return nil
}

func (b *VirtualBackend) ClickAt(x, y int, button string, _ int) error {
	if x >= 0 && y >= 0 {
		_ = b.MoveCursor(x, y)
	}
	if err := b.MouseDown(button); err != nil {
		return err
	}
	return b.MouseUp(button)
}

func (b *VirtualBackend) ReleaseAll() error {
	b.mu.Lock()
	clear(b.heldKeys)
	clear(b.mouseDown)
	b.mu.Unlock()
	return nil
}

func (b *VirtualBackend) HeldKeys() []string {
	b.mu.Lock()
	defer b.mu.Unlock()
	out := make([]string, 0, len(b.heldKeys))
	for k := range b.heldKeys {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}

func (b *VirtualBackend) MouseDownState() bool {
	b.mu.Lock()
	defer b.mu.Unlock()
	return len(b.mouseDown) > 0
}
