//go:build windows

// Projecthoney Desktop - Win32 Per-Monitor DPI V2 Window Locator
// MIT License - Copyright (c) 2026 ARX

package window

import (
	"fmt"
	"path/filepath"
	"sync"
	"syscall"
	"unsafe"
)

const (
	processQueryLimitedInformation = 0x1000
	dpiAwarenessPerMonitorV2       = ^uintptr(3) // (DPI_AWARENESS_CONTEXT)-4
	processPerMonitorDPIAware      = 2
	swRestore                      = 9
)

type winRect struct {
	Left   int32
	Top    int32
	Right  int32
	Bottom int32
}

type winPoint struct {
	X int32
	Y int32
}

var (
	user32DLL                      = syscall.NewLazyDLL("user32.dll")
	shcoreDLL                      = syscall.NewLazyDLL("shcore.dll")
	kernel32DLL                    = syscall.NewLazyDLL("kernel32.dll")
	procSetProcessDpiAwarenessCtx  = user32DLL.NewProc("SetProcessDpiAwarenessContext")
	procSetProcessDpiAwareness     = shcoreDLL.NewProc("SetProcessDpiAwareness")
	procSetProcessDPIAware         = user32DLL.NewProc("SetProcessDPIAware")
	procEnumWindows                = user32DLL.NewProc("EnumWindows")
	procIsWindowVisible            = user32DLL.NewProc("IsWindowVisible")
	procIsIconic                   = user32DLL.NewProc("IsIconic")
	procShowWindow                 = user32DLL.NewProc("ShowWindow")
	procSetForegroundWindow        = user32DLL.NewProc("SetForegroundWindow")
	procGetWindowTextW             = user32DLL.NewProc("GetWindowTextW")
	procGetWindowTextLengthW       = user32DLL.NewProc("GetWindowTextLengthW")
	procGetClassNameW              = user32DLL.NewProc("GetClassNameW")
	procGetWindowThreadProcessId   = user32DLL.NewProc("GetWindowThreadProcessId")
	procGetClientRect              = user32DLL.NewProc("GetClientRect")
	procGetWindowRect              = user32DLL.NewProc("GetWindowRect")
	procClientToScreen             = user32DLL.NewProc("ClientToScreen")
	procGetForegroundWindow        = user32DLL.NewProc("GetForegroundWindow")
	procGetDpiForWindow            = user32DLL.NewProc("GetDpiForWindow")
	procOpenProcess                = kernel32DLL.NewProc("OpenProcess")
	procQueryFullProcessImageNameW = kernel32DLL.NewProc("QueryFullProcessImageNameW")
	procCloseHandle                = kernel32DLL.NewProc("CloseHandle")
	procGetCurrentProcessId        = kernel32DLL.NewProc("GetCurrentProcessId")
	procProcessIdToSessionId       = kernel32DLL.NewProc("ProcessIdToSessionId")

	dpiOnce sync.Once
	dpiErr  error

	// Allocate EnumWindows callback ONCE at package scope to avoid Go's Win32 callback slot limit.
	enumMu          sync.Mutex
	enumWindowsProc = syscall.NewCallback(enumWindowsCallback)
	activeSearch    enumSearchState
)

type enumSearchState struct {
	titles            []string
	procs             []string
	foreground        uintptr
	currentSessionID  uint32
	hasCurrentSession bool
	best              WindowInfo
	bestHWND          uintptr
	bestScore         int
}

// EnableDPIAwareness enables Per-Monitor V2 DPI awareness once per process,
// falling back gracefully on older Windows builds.
func EnableDPIAwareness() error {
	dpiOnce.Do(func() {
		if procSetProcessDpiAwarenessCtx.Find() == nil {
			r1, _, _ := procSetProcessDpiAwarenessCtx.Call(dpiAwarenessPerMonitorV2)
			if r1 != 0 {
				return
			}
		}
		if procSetProcessDpiAwareness.Find() == nil {
			hr, _, _ := procSetProcessDpiAwareness.Call(processPerMonitorDPIAware)
			if hr == 0 {
				return
			}
		}
		if procSetProcessDPIAware.Find() == nil {
			r1, _, err := procSetProcessDPIAware.Call()
			if r1 == 0 {
				dpiErr = err
			}
		}
	})
	return dpiErr
}

func init() {
	_ = EnableDPIAwareness()
}

func getCurrentSessionID() (uint32, bool) {
	if procGetCurrentProcessId.Find() != nil || procProcessIdToSessionId.Find() != nil {
		return 0, false
	}
	pid, _, _ := procGetCurrentProcessId.Call()
	if pid == 0 {
		return 0, false
	}
	var sessionID uint32
	r1, _, _ := procProcessIdToSessionId.Call(pid, uintptr(unsafe.Pointer(&sessionID)))
	if r1 == 0 {
		return 0, false
	}
	return sessionID, true
}

func getWindowText(hwnd uintptr) string {
	length, _, _ := procGetWindowTextLengthW.Call(hwnd)
	if length == 0 {
		return ""
	}
	buf := make([]uint16, length+1)
	ret, _, _ := procGetWindowTextW.Call(hwnd, uintptr(unsafe.Pointer(&buf[0])), uintptr(len(buf)))
	if ret == 0 {
		return ""
	}
	return syscall.UTF16ToString(buf[:ret])
}

func getClassName(hwnd uintptr) string {
	var buf [256]uint16
	ret, _, _ := procGetClassNameW.Call(hwnd, uintptr(unsafe.Pointer(&buf[0])), uintptr(len(buf)))
	if ret == 0 {
		return ""
	}
	return syscall.UTF16ToString(buf[:ret])
}

func getProcessInfo(hwnd uintptr) (procName string, pid uint32, sessionID uint32, sessionOK bool) {
	procGetWindowThreadProcessId.Call(hwnd, uintptr(unsafe.Pointer(&pid)))
	if pid == 0 {
		return "", 0, 0, false
	}
	if procProcessIdToSessionId.Find() == nil {
		var sess uint32
		r1, _, _ := procProcessIdToSessionId.Call(uintptr(pid), uintptr(unsafe.Pointer(&sess)))
		if r1 != 0 {
			sessionID = sess
			sessionOK = true
		}
	}
	handle, _, _ := procOpenProcess.Call(processQueryLimitedInformation, 0, uintptr(pid))
	if handle == 0 {
		return "", pid, sessionID, sessionOK
	}
	defer procCloseHandle.Call(handle)

	var buf [512]uint16
	size := uint32(len(buf))
	r1, _, _ := procQueryFullProcessImageNameW.Call(handle, 0, uintptr(unsafe.Pointer(&buf[0])), uintptr(unsafe.Pointer(&size)))
	if r1 == 0 || size == 0 {
		return "", pid, sessionID, sessionOK
	}
	full := syscall.UTF16ToString(buf[:size])
	return filepath.Base(full), pid, sessionID, sessionOK
}

func getClientRectScreen(hwnd uintptr) (x, y, w, h int, ok bool) {
	var rc winRect
	if r1, _, _ := procGetClientRect.Call(hwnd, uintptr(unsafe.Pointer(&rc))); r1 != 0 {
		pt := winPoint{X: 0, Y: 0}
		if r2, _, _ := procClientToScreen.Call(hwnd, uintptr(unsafe.Pointer(&pt))); r2 != 0 {
			cw := int(rc.Right - rc.Left)
			ch := int(rc.Bottom - rc.Top)
			if cw > 0 && ch > 0 {
				return int(pt.X), int(pt.Y), cw, ch, true
			}
		}
	}
	// Fallback for borderless fullscreen / UWP windows where GetClientRect returns 0x0.
	if procGetWindowRect.Find() == nil {
		var wrc winRect
		if r3, _, _ := procGetWindowRect.Call(hwnd, uintptr(unsafe.Pointer(&wrc))); r3 != 0 {
			ww := int(wrc.Right - wrc.Left)
			wh := int(wrc.Bottom - wrc.Top)
			if ww > 0 && wh > 0 {
				return int(wrc.Left), int(wrc.Top), ww, wh, true
			}
		}
	}
	return 0, 0, 0, 0, false
}

func getDPIForWindow(hwnd uintptr) int {
	if procGetDpiForWindow.Find() == nil {
		dpi, _, _ := procGetDpiForWindow.Call(hwnd)
		if dpi > 0 {
			return int(dpi)
		}
	}
	return 96
}

func enumWindowsCallback(hwnd, _ uintptr) uintptr {
	vis, _, _ := procIsWindowVisible.Call(hwnd)
	if vis == 0 {
		return 1
	}
	title := getWindowText(hwnd)
	if title == "" {
		return 1
	}
	procName, _, sessionID, sessionOK := getProcessInfo(hwnd)
	if activeSearch.hasCurrentSession && sessionOK && activeSearch.currentSessionID != sessionID {
		return 1
	}
	if !MatchesRobloxWindow(title, procName, activeSearch.titles, activeSearch.procs) {
		return 1
	}

	iconic, _, _ := procIsIconic.Call(hwnd)
	isMin := iconic != 0
	isFocused := activeSearch.foreground != 0 && activeSearch.foreground == hwnd
	cx, cy, cw, ch, ok := getClientRectScreen(hwnd)
	if !isMin && (!ok || cw <= 0 || ch <= 0) {
		return 1
	}
	dpi := getDPIForWindow(hwnd)
	info := WindowInfo{
		Found:       true,
		HWND:        fmt.Sprintf("0x%X", hwnd),
		Title:       title,
		ClassName:   getClassName(hwnd),
		ProcessName: procName,
		ClientX:     cx,
		ClientY:     cy,
		ClientW:     cw,
		ClientH:     ch,
		DPI:         dpi,
		ScaleFactor: ComputeScaleFactor(dpi),
		IsFocused:   isFocused,
		IsMinimized: isMin,
		SessionID:   sessionID,
	}

	score := 1
	if !isMin {
		score += 10
	}
	if isFocused {
		score += 100
	}
	area := cw * ch
	if area > 0 {
		score += 5
		areaBonus := area / 100000
		if areaBonus > 30 {
			areaBonus = 30
		}
		score += areaBonus
	}
	if score > activeSearch.bestScore {
		activeSearch.best = info
		activeSearch.bestHWND = hwnd
		activeSearch.bestScore = score
	}
	if isFocused && !isMin && area > 0 {
		return 0
	}
	return 1
}

// LocateRobloxWindow enumerates visible top-level windows to locate Roblox and query its physical DPI rect.
func LocateRobloxWindow(titles, processNames []string) WindowInfo {
	_ = EnableDPIAwareness()
	enumMu.Lock()
	defer enumMu.Unlock()

	curSess, hasCurSess := getCurrentSessionID()
	fg, _, _ := procGetForegroundWindow.Call()
	activeSearch = enumSearchState{
		titles:            titles,
		procs:             processNames,
		foreground:        fg,
		currentSessionID:  curSess,
		hasCurrentSession: hasCurSess,
		best:              EmptyWindowInfo(),
	}
	procEnumWindows.Call(enumWindowsProc, 0)
	result := activeSearch.best
	activeSearch = enumSearchState{}
	result.NormalizeDPI()
	return result
}

// FocusWindow finds the matching Roblox window, restores it if minimized, and brings it to the foreground.
func FocusWindow(titles, processNames []string) bool {
	_ = EnableDPIAwareness()
	enumMu.Lock()
	curSess, hasCurSess := getCurrentSessionID()
	fg, _, _ := procGetForegroundWindow.Call()
	activeSearch = enumSearchState{
		titles:            titles,
		procs:             processNames,
		foreground:        fg,
		currentSessionID:  curSess,
		hasCurrentSession: hasCurSess,
		best:              EmptyWindowInfo(),
	}
	procEnumWindows.Call(enumWindowsProc, 0)
	targetHWND := activeSearch.bestHWND
	isMin := activeSearch.best.IsMinimized
	activeSearch = enumSearchState{}
	enumMu.Unlock()

	if targetHWND == 0 {
		return false
	}
	if isMin {
		procShowWindow.Call(targetHWND, swRestore)
	} else if r1, _, _ := procIsIconic.Call(targetHWND); r1 != 0 {
		procShowWindow.Call(targetHWND, swRestore)
	}
	r1, _, _ := procSetForegroundWindow.Call(targetHWND)
	return r1 != 0
}
