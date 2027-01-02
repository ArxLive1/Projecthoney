// Projecthoney Desktop - Main Entrypoint (Native WebView2 & Headless IPC)
// MIT License - Copyright (c) 2026 ARX

package main

import (
	"context"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"runtime"
	"strconv"
	"sync"
	"syscall"
	"time"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/hotkey"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/input"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/ipc"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/proc"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/ui"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/updater"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/window"
	"github.com/ArxLive1/Projecthoney/desktop/go/uiassets"
)

func resolveDefaultConfigPath() string {
	candidates := []string{}
	if exe, err := os.Executable(); err == nil {
		exeDir := filepath.Dir(exe)
		candidates = append(candidates,
			filepath.Join(exeDir, "config.json"),
			filepath.Join(exeDir, "..", "config.json"),
		)
	}
	candidates = append(candidates,
		filepath.Join("config.json"),
		filepath.Join("desktop", "config.json"),
	)
	for _, c := range candidates {
		if st, err := os.Stat(c); err == nil && !st.IsDir() {
			if abs, absErr := filepath.Abs(c); absErr == nil {
				return abs
			}
			return c
		}
	}
	if exe, err := os.Executable(); err == nil {
		return filepath.Join(filepath.Dir(exe), "..", "config.json")
	}
	abs, err := filepath.Abs("config.json")
	if err != nil {
		return "config.json"
	}
	return abs
}

func runSelfTest() {
	out := map[string]any{
		"app":     config.DefaultAppName,
		"version": config.DefaultVersion,
		"credits": config.DefaultCredits,
		"status":  "ok",
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(out); err != nil {
		fmt.Fprintf(os.Stderr, "self-test encode error: %v\n", err)
		os.Exit(1)
	}
}

func main() {
	var (
		configFlag       = flag.String("config", "", "Path to external config.json")
		portFlag         = flag.Int("port", 0, "Override listening port (1-65535; implies headless server mode)")
		noBrowser        = flag.Bool("no-browser", false, "Do not open dashboard browser automatically (implies headless server mode)")
		headlessServer   = flag.Bool("headless-server", false, "Run headless loopback IPC server instead of native desktop window (for CI/tests)")
		noSpawnVision    = flag.Bool("no-spawn-vision", false, "Do not spawn the Python vision worker")
		selfTest         = flag.Bool("self-test", false, "Print self-test JSON and exit 0")
		applyUpdateTX    = flag.String("apply-update-tx", "", "Run detached transactional update swap using transaction JSON path")
		postUpdateVerify = flag.Bool("post-update-verify", false, "Commit active update transaction once core subsystems initialize")
	)
	flag.Parse()

	if *selfTest {
		runSelfTest()
		return
	}
	if *applyUpdateTX != "" {
		if err := updater.RunUpdateTransaction(*applyUpdateTX); err != nil {
			fmt.Fprintf(os.Stderr, "update transaction failed: %v\n", err)
			os.Exit(1)
		}
		return
	}

	_ = window.EnableDPIAwareness()

	configPath := *configFlag
	if configPath == "" {
		configPath = resolveDefaultConfigPath()
	} else if abs, err := filepath.Abs(configPath); err == nil {
		configPath = abs
	}

	cfg, err := config.LoadOrCreate(configPath)
	if err != nil {
		log.Fatalf("failed to load config %s: %v", configPath, err)
	}
	if *portFlag > 0 {
		if *portFlag > 65535 {
			log.Fatalf("invalid --port %d (must be 1..65535)", *portFlag)
		}
		cfg.App.Port = *portFlag
	}

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	inputCtrl := input.NewController(input.NewBackend(), cfg)
	hub := ipc.NewHub(cfg, configPath, inputCtrl)
	hub.AddLog("info", fmt.Sprintf("Loaded config from %s", configPath))

	var shutdownOnce sync.Once
	triggerShutdown := func() {
		shutdownOnce.Do(cancel)
	}
	hub.SetShutdownHandler(triggerShutdown)

	// Start non-blocking input tick loop and window/UI monitor.
	go inputCtrl.Run(ctx)
	go hub.RunMonitor(ctx)

	// Start optional password-protected remote dashboard only when enabled + local account configured.
	hub.SyncRemoteDash()
	if cfg.Updates.AutoWikiSync {
		go hub.SyncWiki(ctx)
	}

	// Register global hotkeys (F3 emergency stop, F1 toggle pause, F2 toggle overlay) on Windows.
	hk := hotkey.NewListener(cfg.Keybinds, hotkey.Callbacks{
		OnEmergencyStop: func() {
			hub.EmergencyStop("Emergency stop triggered (F3 global hotkey)")
		},
		OnTogglePause: func() {
			hub.TogglePause()
		},
		OnToggleOverlay: func() {
			hub.ToggleOverlay()
		},
		OnConflicts: hub.SetHotkeyConflicts,
		OnLog:       hub.AddLog,
	})
	hub.SetKeybindsHandler(hk.UpdateKeybinds)
	_ = hk.Start(ctx)
	defer hk.Stop()

	sigCh := make(chan os.Signal, 2)
	signal.Notify(sigCh, os.Interrupt, syscall.SIGTERM)
	defer signal.Stop(sigCh)

	nativeMode := runtime.GOOS == "windows" && !*headlessServer && !*noBrowser && *portFlag == 0
	if nativeMode {
		go func() {
			select {
			case sig := <-sigCh:
				hub.AddLog("info", fmt.Sprintf("Received signal %s; shutting down", sig))
				hub.BroadcastShutdown()
				triggerShutdown()
			case <-ctx.Done():
			}
		}()

		var sup *proc.Supervisor
		if !*noSpawnVision {
			sup = proc.NewSupervisor(proc.Options{
				UsePipe:       true,
				PipeHandler:   hub.ServeVisionPipe,
				ConfigPath:    configPath,
				CaptureSource: cfg.Vision.CaptureSource,
				Overlay:       cfg.Vision.OverlayEnabled,
				LogFn:         hub.AddLog,
			})
			sup.Start(ctx)
		}

		htmlDoc, buildErr := uiassets.BuildNativeHTML()
		if buildErr != nil {
			_ = inputCtrl.ReleaseAll()
			if sup != nil {
				sup.Stop()
			}
			hub.Close()
			log.Fatalf("failed to build embedded native UI HTML: %v", buildErr)
		}

		uiSrv := ui.NewServer(hub, nil)
		hub.AddLog("info", fmt.Sprintf("%s v%s starting native desktop window (Credits: %s)", cfg.App.Name, cfg.App.Version, cfg.App.Credits))
		if *postUpdateVerify {
			if commitErr := updater.MarkTransactionCommitted(hub.AppRootDir()); commitErr != nil {
				hub.AddLog("warn", fmt.Sprintf("Could not commit update transaction: %v", commitErr))
			} else {
				hub.AddLog("info", "Post-update verification passed; update committed.")
			}
		}
		nativeErr := ui.RunNativeWindow(ctx, cfg, hub, uiSrv, htmlDoc, func() {
			hub.BroadcastShutdown()
			triggerShutdown()
		})

		hub.BroadcastShutdown()
		triggerShutdown()
		hub.Close()
		_ = inputCtrl.ReleaseAll()
		if sup != nil {
			sup.Stop()
		}
		_ = inputCtrl.ReleaseAll()
		if nativeErr != nil {
			log.Fatalf("native desktop window error: %v", nativeErr)
		}
		return
	}

	// Headless loopback IPC server mode (CI, E2E tests, Linux/macOS dev).
	webFS, err := uiassets.SubFS()
	if err != nil {
		hub.Close()
		log.Fatalf("failed to mount embedded uiassets: %v", err)
	}

	addr := net.JoinHostPort(cfg.App.Host, strconv.Itoa(cfg.App.Port))
	ln, err := net.Listen("tcp", addr)
	if err != nil {
		hub.Close()
		log.Fatalf("failed to bind %s: %v", addr, err)
	}
	baseURL := "http://" + ln.Addr().String()

	var sup *proc.Supervisor
	if !*noSpawnVision {
		sup = proc.NewSupervisor(proc.Options{
			UsePipe:       true,
			PipeHandler:   hub.ServeVisionPipe,
			ConfigPath:    configPath,
			CaptureSource: cfg.Vision.CaptureSource,
			Overlay:       cfg.Vision.OverlayEnabled,
			LogFn:         hub.AddLog,
		})
		sup.Start(ctx)
	}

	uiSrv := ui.NewServer(hub, webFS)
	httpSrv := &http.Server{
		Handler:           uiSrv.Handler(),
		ReadHeaderTimeout: 10 * time.Second,
	}

	go func() {
		if serveErr := httpSrv.Serve(ln); serveErr != nil && !errors.Is(serveErr, http.ErrServerClosed) {
			hub.AddLog("error", fmt.Sprintf("HTTP server error: %v", serveErr))
			triggerShutdown()
		}
	}()

	hub.AddLog("info", fmt.Sprintf("%s v%s headless IPC server listening on %s (Credits: %s)", cfg.App.Name, cfg.App.Version, baseURL, cfg.App.Credits))
	if *postUpdateVerify {
		if commitErr := updater.MarkTransactionCommitted(hub.AppRootDir()); commitErr != nil {
			hub.AddLog("warn", fmt.Sprintf("Could not commit update transaction: %v", commitErr))
		} else {
			hub.AddLog("info", "Post-update verification passed; update committed.")
		}
	}
	if runtime.GOOS != "windows" && !*headlessServer && !*noBrowser && cfg.App.OpenGUIOnStart {
		if openErr := ui.OpenBrowser(baseURL); openErr != nil {
			hub.AddLog("warn", fmt.Sprintf("Could not open browser automatically: %v", openErr))
		}
	}

	select {
	case sig := <-sigCh:
		hub.AddLog("info", fmt.Sprintf("Received signal %s; shutting down", sig))
		hub.BroadcastShutdown()
		triggerShutdown()
	case <-ctx.Done():
	}

	// Graceful teardown: stop input first, stop vision worker, close hub/remote dashboard & HTTP server.
	_ = inputCtrl.ReleaseAll()
	hub.Close()
	if sup != nil {
		sup.Stop()
	}
	shutdownCtx, shutdownCancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer shutdownCancel()
	_ = httpSrv.Shutdown(shutdownCtx)
	_ = inputCtrl.ReleaseAll()
}
