//go:build windows

// Projecthoney Desktop - Win32 Global Hotkey Message Loop (F3/F1/F2)
// MIT License - Copyright (c) 2026 ARX

package hotkey

import (
	"context"
	"fmt"
	"runtime"
	"sync"
	"syscall"
	"time"
	"unsafe"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
)

const (
	wmHotkey    = 0x0312
	wmQuit      = 0x0012
	modNoRepeat = 0x4000
	pmRemove    = 0x0001

	hotkeyIDPause   = 1
	hotkeyIDOverlay = 2
	hotkeyIDStop    = 3

	hotkeyPollEvery = 25 * time.Millisecond
	hotkeyDebounce  = 220 * time.Millisecond
)

type winPoint struct {
	X int32
	Y int32
}

type winMsg struct {
	HWnd    uintptr
	Message uint32
	WParam  uintptr
	LParam  uintptr
	Time    uint32
	Pt      winPoint
}

var (
	user32DLL             = syscall.NewLazyDLL("user32.dll")
	kernel32DLL           = syscall.NewLazyDLL("kernel32.dll")
	procRegisterHotKey    = user32DLL.NewProc("RegisterHotKey")
	procUnregisterHotKey  = user32DLL.NewProc("UnregisterHotKey")
	procPeekMessageW      = user32DLL.NewProc("PeekMessageW")
	procPostThreadMessage = user32DLL.NewProc("PostThreadMessageW")
	procGetAsyncKeyState  = user32DLL.NewProc("GetAsyncKeyState")
	procGetCurrentThread  = kernel32DLL.NewProc("GetCurrentThreadId")
)

// Listener registers global Win32 hotkeys and polls GetAsyncKeyState on a dedicated locked OS thread.
type Listener struct {
	cb Callbacks

	mu        sync.Mutex
	kb        config.KeybindsConfig
	pendingKB *config.KeybindsConfig
	conflicts []string
	threadID  uint32
	running   bool
	doneCh    chan struct{}
	stopCh    chan struct{}

	debounceMu    sync.Mutex
	lastStopAt    time.Time
	lastPauseAt   time.Time
	lastOverlayAt time.Time
}

// NewListener creates a global hotkey listener bound to the configured keys.
func NewListener(kb config.KeybindsConfig, cb Callbacks) *Listener {
	return &Listener{kb: kb, cb: cb}
}

// Conflicts returns a copy of any OS global hotkey registration conflicts detected on the last register/rebind.
func (l *Listener) Conflicts() []string {
	l.mu.Lock()
	defer l.mu.Unlock()
	if len(l.conflicts) == 0 {
		return nil
	}
	return append([]string(nil), l.conflicts...)
}

func (l *Listener) log(level, msg string) {
	if l.cb.OnLog != nil {
		l.cb.OnLog(level, msg)
	}
}

// UpdateKeybinds updates active global key bindings safely; the running loop re-registers on its next tick.
func (l *Listener) UpdateKeybinds(kb config.KeybindsConfig) {
	l.mu.Lock()
	if l.kb == kb {
		l.mu.Unlock()
		return
	}
	l.kb = kb
	cp := kb
	l.pendingKB = &cp
	l.mu.Unlock()
}

func (l *Listener) fireAction(id uintptr, now time.Time) {
	var fn func()
	l.debounceMu.Lock()
	switch id {
	case hotkeyIDStop:
		if now.Sub(l.lastStopAt) >= hotkeyDebounce {
			l.lastStopAt = now
			fn = l.cb.OnEmergencyStop
		}
	case hotkeyIDPause:
		if now.Sub(l.lastPauseAt) >= hotkeyDebounce {
			l.lastPauseAt = now
			fn = l.cb.OnTogglePause
		}
	case hotkeyIDOverlay:
		if now.Sub(l.lastOverlayAt) >= hotkeyDebounce {
			l.lastOverlayAt = now
			fn = l.cb.OnToggleOverlay
		}
	}
	l.debounceMu.Unlock()
	if fn != nil {
		fn()
	}
}

func isVKDown(vk uint32) bool {
	if vk == 0 {
		return false
	}
	r1, _, _ := procGetAsyncKeyState.Call(uintptr(vk))
	return (uint16(r1) & 0x8000) != 0
}

func (l *Listener) registerAll(kb config.KeybindsConfig) ([]uintptr, uint32, uint32, uint32) {
	vkStop, vkPause, vkOverlay := resolveBindings(kb)
	registered := make([]uintptr, 0, 3)
	conflicts := make([]string, 0, 3)
	for _, item := range []struct {
		id    uintptr
		vk    uint32
		label string
	}{
		{hotkeyIDStop, vkStop, kb.EmergencyStop},
		{hotkeyIDPause, vkPause, kb.TogglePause},
		{hotkeyIDOverlay, vkOverlay, kb.ToggleOverlay},
	} {
		r1, _, err := procRegisterHotKey.Call(0, item.id, modNoRepeat, uintptr(item.vk))
		if r1 == 0 {
			conflicts = append(conflicts, fmt.Sprintf("%s global hotkey also used by another app (40Hz direct key poller active)", item.label))
			l.log("warn", fmt.Sprintf("Failed to register global hotkey %s (%v); 40 Hz async fallback active", item.label, err))
		} else {
			registered = append(registered, item.id)
			l.log("info", fmt.Sprintf("Registered global hotkey %s", item.label))
		}
	}
	l.mu.Lock()
	l.conflicts = append([]string(nil), conflicts...)
	l.mu.Unlock()
	if l.cb.OnConflicts != nil {
		l.cb.OnConflicts(append([]string(nil), conflicts...))
	}
	return registered, vkStop, vkPause, vkOverlay
}

func unregisterAll(registered []uintptr) {
	for _, id := range registered {
		procUnregisterHotKey.Call(0, id)
	}
}

// Start registers F3/F1/F2 globally, runs a 40 Hz GetAsyncKeyState edge poller alongside WM_HOTKEY,
// and cleanly re-registers when UpdateKeybinds is invoked.
func (l *Listener) Start(ctx context.Context) error {
	l.mu.Lock()
	if l.running {
		l.mu.Unlock()
		return nil
	}
	l.running = true
	l.doneCh = make(chan struct{})
	l.stopCh = make(chan struct{})
	initialKB := l.kb
	l.pendingKB = nil
	doneCh := l.doneCh
	stopCh := l.stopCh
	l.mu.Unlock()

	readyCh := make(chan uint32, 1)
	go func() {
		runtime.LockOSThread()
		defer runtime.UnlockOSThread()
		defer close(doneCh)
		defer func() {
			l.mu.Lock()
			l.running = false
			l.threadID = 0
			l.mu.Unlock()
		}()

		tidPtr, _, _ := procGetCurrentThread.Call()
		tid := uint32(tidPtr)
		l.mu.Lock()
		l.threadID = tid
		l.mu.Unlock()
		readyCh <- tid

		registered, vkStop, vkPause, vkOverlay := l.registerAll(initialKB)
		defer func() {
			unregisterAll(registered)
		}()

		prevStopDown := isVKDown(vkStop)
		prevPauseDown := isVKDown(vkPause)
		prevOverlayDown := isVKDown(vkOverlay)

		ticker := time.NewTicker(hotkeyPollEvery)
		defer ticker.Stop()

		var msg winMsg
		for {
			for {
				ret, _, _ := procPeekMessageW.Call(uintptr(unsafe.Pointer(&msg)), 0, 0, 0, pmRemove)
				if ret == 0 {
					break
				}
				if msg.Message == wmQuit {
					return
				}
				if msg.Message == wmHotkey {
					l.fireAction(msg.WParam, time.Now())
				}
			}

			l.mu.Lock()
			pending := l.pendingKB
			l.pendingKB = nil
			l.mu.Unlock()
			if pending != nil {
				unregisterAll(registered)
				registered, vkStop, vkPause, vkOverlay = l.registerAll(*pending)
				prevStopDown = isVKDown(vkStop)
				prevPauseDown = isVKDown(vkPause)
				prevOverlayDown = isVKDown(vkOverlay)
			}

			now := time.Now()
			stopDown := isVKDown(vkStop)
			if stopDown && !prevStopDown {
				l.fireAction(hotkeyIDStop, now)
			}
			prevStopDown = stopDown

			pauseDown := isVKDown(vkPause)
			if pauseDown && !prevPauseDown {
				l.fireAction(hotkeyIDPause, now)
			}
			prevPauseDown = pauseDown

			overlayDown := isVKDown(vkOverlay)
			if overlayDown && !prevOverlayDown {
				l.fireAction(hotkeyIDOverlay, now)
			}
			prevOverlayDown = overlayDown

			select {
			case <-ctx.Done():
				return
			case <-stopCh:
				return
			case <-ticker.C:
			}
		}
	}()

	tid := <-readyCh
	go func() {
		select {
		case <-ctx.Done():
			procPostThreadMessage.Call(uintptr(tid), wmQuit, 0, 0)
		case <-doneCh:
		}
	}()
	return nil
}

// Stop signals the loop to stop, posts WM_QUIT to the locked OS thread, and waits for unregister cleanup.
func (l *Listener) Stop() {
	l.mu.Lock()
	tid := l.threadID
	doneCh := l.doneCh
	stopCh := l.stopCh
	l.stopCh = nil
	l.mu.Unlock()
	if stopCh != nil {
		close(stopCh)
	}
	if tid != 0 {
		procPostThreadMessage.Call(uintptr(tid), wmQuit, 0, 0)
	}
	if doneCh != nil {
		<-doneCh
	}
}
