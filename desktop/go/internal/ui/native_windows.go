//go:build windows

// Projecthoney Desktop - Native Windows WebView2 Shell
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"sync"
	"sync/atomic"
	"syscall"
	"unsafe"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/ipc"
	webview2 "github.com/jchv/go-webview2"
)

const (
	mbOKIconError               = 0x00000010
	dwmwaUseImmersiveDarkMode   = 20
	dwmwaUseImmersiveDarkMode19 = 19
	appIconResourceID           = 2
	imageIcon                   = 1
	lrShared                    = 0x8000
	wmSetIcon                   = 0x0080
	iconSmall                   = 0
	iconBig                     = 1
	smCxIcon                    = 11
	smCyIcon                    = 12
	smCxSmIcon                  = 49
	smCySmIcon                  = 50
	swpNoSize                   = 0x0001
	swpNoMove                   = 0x0002
	swpNoActivate               = 0x0010
	hwndTopmost                 = ^uintptr(0)
	hwndNoTopmost               = ^uintptr(1)
	swMinimize                  = 6
	swRestore                   = 9
	webView2MissingMessage      = "Projecthoney Desktop requires the Microsoft Edge WebView2 Runtime included with Windows 10/11."
)

var (
	kernel32NativeDLL    = syscall.NewLazyDLL("kernel32.dll")
	procGetModuleHandle  = kernel32NativeDLL.NewProc("GetModuleHandleW")
	user32NativeDLL      = syscall.NewLazyDLL("user32.dll")
	procMessageBoxW      = user32NativeDLL.NewProc("MessageBoxW")
	procGetSystemMetric  = user32NativeDLL.NewProc("GetSystemMetrics")
	procLoadImageW       = user32NativeDLL.NewProc("LoadImageW")
	procSendMessageW     = user32NativeDLL.NewProc("SendMessageW")
	procSetWindowPos     = user32NativeDLL.NewProc("SetWindowPos")
	procShowWindowNative = user32NativeDLL.NewProc("ShowWindow")
	dwmapiDLL            = syscall.NewLazyDLL("dwmapi.dll")
	procDwmSetAttr       = dwmapiDLL.NewProc("DwmSetWindowAttribute")
)

func setWindowTopmost(hwnd uintptr, topmost bool) {
	if hwnd == 0 {
		return
	}
	if err := procSetWindowPos.Find(); err != nil {
		return
	}
	insertAfter := hwndNoTopmost
	if topmost {
		insertAfter = hwndTopmost
	}
	_, _, _ = procSetWindowPos.Call(hwnd, insertAfter, 0, 0, 0, 0, swpNoMove|swpNoSize|swpNoActivate)
}

func setWindowMinimized(hwnd uintptr, minimize bool) {
	if hwnd == 0 {
		return
	}
	if err := procShowWindowNative.Find(); err != nil {
		return
	}
	cmd := uintptr(swRestore)
	if minimize {
		cmd = uintptr(swMinimize)
	}
	_, _, _ = procShowWindowNative.Call(hwnd, cmd)
}

func showNativeErrorBox(title, message string) {
	if err := procMessageBoxW.Find(); err != nil {
		return
	}
	tPtr, err := syscall.UTF16PtrFromString(title)
	if err != nil {
		return
	}
	mPtr, err := syscall.UTF16PtrFromString(message)
	if err != nil {
		return
	}
	_, _, _ = procMessageBoxW.Call(0, uintptr(unsafe.Pointer(mPtr)), uintptr(unsafe.Pointer(tPtr)), mbOKIconError)
}

func enableDarkTitleBar(hwnd uintptr) {
	if hwnd == 0 {
		return
	}
	if err := procDwmSetAttr.Find(); err != nil {
		return
	}
	var one uint32 = 1
	hr, _, _ := procDwmSetAttr.Call(hwnd, dwmwaUseImmersiveDarkMode, uintptr(unsafe.Pointer(&one)), unsafe.Sizeof(one))
	if hr != 0 {
		_, _, _ = procDwmSetAttr.Call(hwnd, dwmwaUseImmersiveDarkMode19, uintptr(unsafe.Pointer(&one)), unsafe.Sizeof(one))
	}
}

func applyWindowIcons(hwnd uintptr) {
	if hwnd == 0 {
		return
	}
	if err := procGetModuleHandle.Find(); err != nil {
		return
	}
	if err := procGetSystemMetric.Find(); err != nil {
		return
	}
	if err := procLoadImageW.Find(); err != nil {
		return
	}
	if err := procSendMessageW.Find(); err != nil {
		return
	}
	hInst, _, _ := procGetModuleHandle.Call(0)
	if hInst == 0 {
		return
	}
	bigW, _, _ := procGetSystemMetric.Call(smCxIcon)
	bigH, _, _ := procGetSystemMetric.Call(smCyIcon)
	bigIcon, _, _ := procLoadImageW.Call(hInst, appIconResourceID, imageIcon, bigW, bigH, lrShared)
	if bigIcon != 0 {
		_, _, _ = procSendMessageW.Call(hwnd, wmSetIcon, iconBig, bigIcon)
	}
	smallW, _, _ := procGetSystemMetric.Call(smCxSmIcon)
	smallH, _, _ := procGetSystemMetric.Call(smCySmIcon)
	smallIcon, _, _ := procLoadImageW.Call(hInst, appIconResourceID, imageIcon, smallW, smallH, lrShared)
	if smallIcon != 0 {
		_, _, _ = procSendMessageW.Call(hwnd, wmSetIcon, iconSmall, smallIcon)
	}
}

func webView2DataPath() (string, error) {
	base := os.Getenv("LOCALAPPDATA")
	if base == "" {
		if cacheDir, err := os.UserCacheDir(); err == nil && cacheDir != "" {
			base = cacheDir
		} else {
			base = os.TempDir()
		}
	}
	dataPath := filepath.Join(base, "Projecthoney", "webview2")
	if err := os.MkdirAll(dataPath, 0o755); err != nil {
		return "", fmt.Errorf("create WebView2 data directory %s: %w", dataPath, err)
	}
	return dataPath, nil
}

// RunNativeWindow runs Projecthoney Desktop inside a native Windows WebView2 window
// with zero TCP ports and in-memory JS-to-Go bridge bindings.
func RunNativeWindow(ctx context.Context, cfg config.Config, hub *ipc.Hub, srv *Server, htmlDoc string, requestQuit func()) error {
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()

	dataPath, err := webView2DataPath()
	if err != nil {
		return err
	}

	winW := cfg.App.WindowWidth
	if winW < 520 {
		winW = 720
	}
	winH := cfg.App.WindowHeight
	if winH < 380 {
		winH = 500
	}

	title := fmt.Sprintf("%s v%s — by %s", cfg.App.Name, cfg.App.Version, cfg.App.Credits)
	w := webview2.NewWithOptions(webview2.WebViewOptions{
		Debug:     false,
		AutoFocus: true,
		DataPath:  dataPath,
		WindowOptions: webview2.WindowOptions{
			Title:  title,
			Width:  uint(winW),
			Height: uint(winH),
			IconId: appIconResourceID,
			Center: true,
		},
	})
	if w == nil {
		showNativeErrorBox(cfg.App.Name, webView2MissingMessage)
		return errors.New(webView2MissingMessage)
	}
	defer w.Destroy()

	hwnd := uintptr(w.Window())
	enableDarkTitleBar(hwnd)
	applyWindowIcons(hwnd)
	w.SetSize(560, 400, webview2.HintMin)
	w.SetSize(winW, winH, webview2.HintNone)
	setWindowTopmost(hwnd, cfg.App.AlwaysOnTop)

	// Note: go-webview2's msgcb invokes bound callbacks synchronously on the UI thread;
	// network routes (updater & wikisync) keep strict <= 5s HTTP timeouts so the UI never hangs.
	w.Init("window.__PH_NATIVE_APP = true;")
	if err := w.Bind("__phBridgeCall", srv.BridgeCall); err != nil {
		return fmt.Errorf("bind __phBridgeCall: %w", err)
	}
	w.SetHtml(htmlDoc)

	uiCtx, uiCancel := context.WithCancel(ctx)
	var (
		guardMu     sync.Mutex
		closed      bool
		closedState atomic.Bool
	)

	hub.SetWindowTopmostHandler(func(top bool) {
		guardMu.Lock()
		if !closed {
			w.Dispatch(func() {
				if !closedState.Load() {
					setWindowTopmost(hwnd, top)
				}
			})
		}
		guardMu.Unlock()
	})
	defer hub.SetWindowTopmostHandler(nil)

	hub.SetWindowMinimizeHandler(func(minimize bool) {
		guardMu.Lock()
		if !closed {
			w.Dispatch(func() {
				if !closedState.Load() {
					setWindowMinimized(hwnd, minimize)
				}
			})
		}
		guardMu.Unlock()
	})
	defer hub.SetWindowMinimizeHandler(nil)

	watchDone := make(chan struct{})
	go func() {
		defer close(watchDone)
		<-uiCtx.Done()
		guardMu.Lock()
		if !closed {
			w.Terminate()
		}
		guardMu.Unlock()
	}()

	subDone := make(chan struct{})
	go func() {
		defer close(subDone)
		hub.SubscribeNativeUI(uiCtx, func(snap ipc.StatusSnapshot) {
			b, err := json.Marshal(snap)
			if err != nil {
				return
			}
			js := "if(window.__phReceiveStatus){window.__phReceiveStatus(" + string(b) + ");}"
			guardMu.Lock()
			if !closed {
				w.Dispatch(func() {
					if closedState.Load() {
						return
					}
					w.Eval(js)
				})
			}
			guardMu.Unlock()
		})
	}()

	w.Run()

	guardMu.Lock()
	closed = true
	closedState.Store(true)
	guardMu.Unlock()
	uiCancel()
	<-subDone
	<-watchDone

	if requestQuit != nil {
		requestQuit()
	}
	return nil
}
