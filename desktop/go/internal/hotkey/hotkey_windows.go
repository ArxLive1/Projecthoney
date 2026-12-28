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
	"unsafe"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
)

const (
	wmHotkey    = 0x0312
	wmQuit      = 0x0012
	modNoRepeat = 0x4000

	hotkeyIDPause   = 1
	hotkeyIDOverlay = 2
	hotkeyIDStop    = 3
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
	procGetMessageW       = user32DLL.NewProc("GetMessageW")
	procPostThreadMessage = user32DLL.NewProc("PostThreadMessageW")
	procGetCurrentThread  = kernel32DLL.NewProc("GetCurrentThreadId")
)

// Listener registers global Win32 hotkeys on a dedicated locked OS thread.
type Listener struct {
	kb config.KeybindsConfig
	cb Callbacks

	mu       sync.Mutex
	threadID uint32
	running  bool
	doneCh   chan struct{}
}

// NewListener creates a global hotkey listener bound to the configured keys.
func NewListener(kb config.KeybindsConfig, cb Callbacks) *Listener {
	return &Listener{kb: kb, cb: cb}
}

func (l *Listener) log(level, msg string) {
	if l.cb.OnLog != nil {
		l.cb.OnLog(level, msg)
	}
}

// Start registers F3/F1/F2 globally and pumps the Win32 message queue until ctx ends or Stop is called.
func (l *Listener) Start(ctx context.Context) error {
	l.mu.Lock()
	if l.running {
		l.mu.Unlock()
		return nil
	}
	l.running = true
	l.doneCh = make(chan struct{})
	doneCh := l.doneCh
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

		vkStop, vkPause, vkOverlay := resolveBindings(l.kb)
		registered := make([]uintptr, 0, 3)
		for _, item := range []struct {
			id    uintptr
			vk    uint32
			label string
		}{
			{hotkeyIDStop, vkStop, l.kb.EmergencyStop},
			{hotkeyIDPause, vkPause, l.kb.TogglePause},
			{hotkeyIDOverlay, vkOverlay, l.kb.ToggleOverlay},
		} {
			r1, _, err := procRegisterHotKey.Call(0, item.id, modNoRepeat, uintptr(item.vk))
			if r1 == 0 {
				l.log("warn", fmt.Sprintf("Failed to register global hotkey %s: %v", item.label, err))
			} else {
				registered = append(registered, item.id)
				l.log("info", fmt.Sprintf("Registered global hotkey %s", item.label))
			}
		}
		defer func() {
			for _, id := range registered {
				procUnregisterHotKey.Call(0, id)
			}
		}()

		var msg winMsg
		for {
			ret, _, _ := procGetMessageW.Call(uintptr(unsafe.Pointer(&msg)), 0, 0, 0)
			// 0 = WM_QUIT, ^uintptr(0) (-1) = error
			if ret == 0 || ret == ^uintptr(0) {
				return
			}
			if msg.Message == wmHotkey {
				switch msg.WParam {
				case hotkeyIDStop:
					if l.cb.OnEmergencyStop != nil {
						l.cb.OnEmergencyStop()
					}
				case hotkeyIDPause:
					if l.cb.OnTogglePause != nil {
						l.cb.OnTogglePause()
					}
				case hotkeyIDOverlay:
					if l.cb.OnToggleOverlay != nil {
						l.cb.OnToggleOverlay()
					}
				}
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

// Stop posts WM_QUIT to the locked OS thread and waits for unregister cleanup.
func (l *Listener) Stop() {
	l.mu.Lock()
	tid := l.threadID
	doneCh := l.doneCh
	l.mu.Unlock()
	if tid != 0 {
		procPostThreadMessage.Call(uintptr(tid), wmQuit, 0, 0)
	}
	if doneCh != nil {
		<-doneCh
	}
}
