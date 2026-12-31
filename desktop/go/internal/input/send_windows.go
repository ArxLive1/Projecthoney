//go:build windows

// Projecthoney Desktop - Win32 SendInput 64-bit Hardware Scan-Code Backend
// MIT License - Copyright (c) 2026 ARX

package input

import (
	"encoding/binary"
	"fmt"
	"sort"
	"strings"
	"sync"
	"syscall"
	"time"
	"unsafe"
)

const (
	inputMouse    = 0
	inputKeyboard = 1

	keyEventExtendedKey = 0x0001
	keyEventKeyUp       = 0x0002
	keyEventScanCode    = 0x0008

	mouseEventLeftDown  = 0x0002
	mouseEventLeftUp    = 0x0004
	mouseEventRightDown = 0x0008
	mouseEventRightUp   = 0x0010

	mapVKToVSC = 0
)

// rawInput matches Win32 INPUT on windows/amd64: 4-byte type + 4-byte pad + 32-byte union = 40 bytes.
type rawInput struct {
	inputType uint32
	_         uint32
	union     [32]byte
}

// Compile-time ABI assertion required for SendInput on 64-bit Windows.
var _ [40]byte = [unsafe.Sizeof(rawInput{})]byte{}

var (
	user32DLL         = syscall.NewLazyDLL("user32.dll")
	procSendInput     = user32DLL.NewProc("SendInput")
	procMapVirtualKey = user32DLL.NewProc("MapVirtualKeyW")
	procSetCursorPos  = user32DLL.NewProc("SetCursorPos")
)

type keyTrack struct {
	vk       uint16
	scan     uint16
	extended bool
}

// Win32Backend sends hardware scan-code keyboard and mouse events via SendInput.
type Win32Backend struct {
	mu        sync.Mutex
	heldKeys  map[string]keyTrack
	mouseDown map[string]bool
}

// NewBackend returns the Win32 SendInput backend on Windows.
func NewBackend() Backend {
	return &Win32Backend{
		heldKeys:  make(map[string]keyTrack),
		mouseDown: make(map[string]bool),
	}
}

func makeKeyboardInput(scan uint16, vk uint16, flags uint32) rawInput {
	var in rawInput
	in.inputType = inputKeyboard
	binary.LittleEndian.PutUint16(in.union[0:2], vk)
	binary.LittleEndian.PutUint16(in.union[2:4], scan)
	binary.LittleEndian.PutUint32(in.union[4:8], flags)
	return in
}

func makeMouseInput(flags uint32) rawInput {
	var in rawInput
	in.inputType = inputMouse
	binary.LittleEndian.PutUint32(in.union[12:16], flags)
	return in
}

func sendInputs(inputs []rawInput) error {
	if len(inputs) == 0 {
		return nil
	}
	ret, _, err := procSendInput.Call(
		uintptr(len(inputs)),
		uintptr(unsafe.Pointer(&inputs[0])),
		unsafe.Sizeof(rawInput{}),
	)
	if ret == 0 {
		return fmt.Errorf("SendInput failed: %w", err)
	}
	return nil
}

func resolveKeyTrack(name string) (keyTrack, bool) {
	vk, ext, ok := parseKeyToVK(name)
	if !ok {
		return keyTrack{}, false
	}
	scan, _, _ := procMapVirtualKey.Call(uintptr(vk), mapVKToVSC)
	return keyTrack{
		vk:       vk,
		scan:     uint16(scan),
		extended: ext,
	}, true
}

func (b *Win32Backend) KeyDown(key string) error {
	key = strings.TrimSpace(key)
	if key == "" {
		return nil
	}
	track, ok := resolveKeyTrack(key)
	if !ok {
		return fmt.Errorf("unsupported key %q", key)
	}
	flags := uint32(0)
	if track.scan != 0 {
		flags |= keyEventScanCode
	}
	if track.extended {
		flags |= keyEventExtendedKey
	}

	b.mu.Lock()
	b.heldKeys[key] = track
	b.mu.Unlock()

	vk := track.vk
	if track.scan != 0 {
		vk = 0
	}
	return sendInputs([]rawInput{makeKeyboardInput(track.scan, vk, flags)})
}

func (b *Win32Backend) KeyUp(key string) error {
	key = strings.TrimSpace(key)
	if key == "" {
		return nil
	}
	b.mu.Lock()
	track, tracked := b.heldKeys[key]
	delete(b.heldKeys, key)
	b.mu.Unlock()

	if !tracked {
		var ok bool
		track, ok = resolveKeyTrack(key)
		if !ok {
			return nil
		}
	}
	flags := uint32(keyEventKeyUp)
	if track.scan != 0 {
		flags |= keyEventScanCode
	}
	if track.extended {
		flags |= keyEventExtendedKey
	}
	vk := track.vk
	if track.scan != 0 {
		vk = 0
	}
	return sendInputs([]rawInput{makeKeyboardInput(track.scan, vk, flags)})
}

func (b *Win32Backend) MouseDown(button string) error {
	btn := strings.ToLower(strings.TrimSpace(button))
	var flag uint32
	switch btn {
	case "", "left":
		btn = "left"
		flag = mouseEventLeftDown
	case "right":
		flag = mouseEventRightDown
	default:
		return fmt.Errorf("unsupported mouse button %q", button)
	}
	b.mu.Lock()
	b.mouseDown[btn] = true
	b.mu.Unlock()
	return sendInputs([]rawInput{makeMouseInput(flag)})
}

func (b *Win32Backend) MouseUp(button string) error {
	btn := strings.ToLower(strings.TrimSpace(button))
	var flag uint32
	switch btn {
	case "", "left":
		btn = "left"
		flag = mouseEventLeftUp
	case "right":
		flag = mouseEventRightUp
	default:
		return fmt.Errorf("unsupported mouse button %q", button)
	}
	b.mu.Lock()
	delete(b.mouseDown, btn)
	b.mu.Unlock()
	return sendInputs([]rawInput{makeMouseInput(flag)})
}

func (b *Win32Backend) MoveCursor(x, y int) error {
	r1, _, err := procSetCursorPos.Call(uintptr(int32(x)), uintptr(int32(y)))
	if r1 == 0 {
		return fmt.Errorf("SetCursorPos failed: %w", err)
	}
	return nil
}

func (b *Win32Backend) ClickAt(x, y int, button string, holdMS int) error {
	if x >= 0 && y >= 0 {
		if err := b.MoveCursor(x, y); err != nil {
			return err
		}
	}
	if err := b.MouseDown(button); err != nil {
		return err
	}
	time.Sleep(time.Duration(clampInt(holdMS, 15, 120)) * time.Millisecond)
	return b.MouseUp(button)
}

func (b *Win32Backend) ReleaseAll() error {
	b.mu.Lock()
	if len(b.heldKeys) == 0 && len(b.mouseDown) == 0 {
		b.mu.Unlock()
		return nil
	}
	batch := make([]rawInput, 0, len(b.heldKeys)+len(b.mouseDown))
	for _, track := range b.heldKeys {
		flags := uint32(keyEventKeyUp)
		vk := track.vk
		if track.scan != 0 {
			flags |= keyEventScanCode
			vk = 0
		}
		if track.extended {
			flags |= keyEventExtendedKey
		}
		batch = append(batch, makeKeyboardInput(track.scan, vk, flags))
	}
	for btn := range b.mouseDown {
		switch btn {
		case "left":
			batch = append(batch, makeMouseInput(mouseEventLeftUp))
		case "right":
			batch = append(batch, makeMouseInput(mouseEventRightUp))
		}
	}
	clear(b.heldKeys)
	clear(b.mouseDown)
	b.mu.Unlock()
	return sendInputs(batch)
}

func (b *Win32Backend) HeldKeys() []string {
	b.mu.Lock()
	defer b.mu.Unlock()
	out := make([]string, 0, len(b.heldKeys))
	for k := range b.heldKeys {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}

func (b *Win32Backend) MouseDownState() bool {
	b.mu.Lock()
	defer b.mu.Unlock()
	return len(b.mouseDown) > 0
}

func parseKeyToVK(name string) (vk uint16, extended bool, ok bool) {
	upper := strings.ToUpper(strings.TrimSpace(name))
	if len(upper) == 1 {
		ch := upper[0]
		if (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') {
			return uint16(ch), false, true
		}
	}
	switch upper {
	case "SPACE", " ":
		return 0x20, false, true
	case "ENTER", "RETURN":
		return 0x0D, false, true
	case "TAB":
		return 0x09, false, true
	case "ESC", "ESCAPE":
		return 0x1B, false, true
	case "SHIFT", "LSHIFT":
		return 0xA0, false, true
	case "RSHIFT":
		return 0xA1, true, true
	case "CTRL", "CONTROL", "LCTRL":
		return 0xA2, false, true
	case "RCTRL":
		return 0xA3, true, true
	case "ALT", "LALT":
		return 0xA4, false, true
	case "RALT":
		return 0xA5, true, true
	case ",", "COMMA":
		return 0xBC, false, true
	case ".", "PERIOD":
		return 0xBE, false, true
	case "/", "SLASH":
		return 0xBF, false, true
	case ";", "SEMICOLON":
		return 0xBA, false, true
	case "-", "MINUS":
		return 0xBD, false, true
	case "=", "EQUAL":
		return 0xBB, false, true
	case "UP", "ARROWUP":
		return 0x26, true, true
	case "DOWN", "ARROWDOWN":
		return 0x28, true, true
	case "LEFT", "ARROWLEFT":
		return 0x25, true, true
	case "RIGHT", "ARROWRIGHT":
		return 0x27, true, true
	case "BACKSPACE":
		return 0x08, false, true
	}
	if strings.HasPrefix(upper, "F") && len(upper) >= 2 && len(upper) <= 3 {
		var n int
		if _, err := fmt.Sscanf(upper[1:], "%d", &n); err == nil && n >= 1 && n <= 24 {
			return uint16(0x6F + n), false, true
		}
	}
	return 0, false, false
}
