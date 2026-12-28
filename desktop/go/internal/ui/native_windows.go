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
	webView2MissingMessage      = "Projecthoney Desktop requires the Microsoft Edge WebView2 Runtime included with Windows 10/11."
)

var (
	user32NativeDLL = syscall.NewLazyDLL("user32.dll")
	procMessageBoxW = user32NativeDLL.NewProc("MessageBoxW")
	dwmapiDLL       = syscall.NewLazyDLL("dwmapi.dll")
	procDwmSetAttr  = dwmapiDLL.NewProc("DwmSetWindowAttribute")
)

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

	title := fmt.Sprintf("%s v%s — by %s", cfg.App.Name, cfg.App.Version, cfg.App.Credits)
	w := webview2.NewWithOptions(webview2.WebViewOptions{
		Debug:     false,
		AutoFocus: true,
		DataPath:  dataPath,
		WindowOptions: webview2.WindowOptions{
			Title:  title,
			Width:  1280,
			Height: 840,
			Center: true,
		},
	})
	if w == nil {
		showNativeErrorBox(cfg.App.Name, webView2MissingMessage)
		return errors.New(webView2MissingMessage)
	}
	defer w.Destroy()

	enableDarkTitleBar(uintptr(w.Window()))
	w.SetSize(960, 640, webview2.HintMin)
	w.SetSize(1280, 840, webview2.HintNone)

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
