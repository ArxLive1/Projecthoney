// Projecthoney Desktop - Thread-Safe IPC State Hub & WebSocket Fanout
// MIT License - Copyright (c) 2026 ARX

package ipc

import (
	"bufio"
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"sort"
	"strings"
	"sync"
	"time"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/diagnostics"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/input"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/localauth"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/remotedash"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/wikisync"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/window"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/ws"
)

const (
	StateIdle             = "idle"
	StateRunning          = "running"
	StatePaused           = "paused"
	StatePausedFocusLoss  = "paused_focus_loss"
	StateEmergencyStopped = "emergency_stopped"

	maxLogEntries            = 200
	uiChannelCap             = 1
	visionChanCap            = 8
	uiBroadcastInt           = 250 * time.Millisecond
	detUIThrottleInt         = 200 * time.Millisecond
	maxPreviewFrameLen       = 200 * 1024
	maxUIBackgroundRawBytes  = 8 << 20
	maxUIBackgroundBytes     = 11 << 20
	maxUISprites             = 4
	maxUISpriteRawBytes      = 512 * 1024
	maxUISpriteDataURILen    = (maxUISpriteRawBytes*4)/3 + 128
	previewFrameDataURI      = "data:image/jpeg;base64,"
	uiBackgroundFileName     = "ui_background.json"
	uiBackgroundBinFileName  = "ui_background.bin"
	uiBackgroundMetaFileName = "ui_background_meta.json"
	uiSpritesFileName        = "ui_sprites.json"

	pipeScannerInitBuf = 64 * 1024
	pipeScannerMaxBuf  = 2 * 1024 * 1024
)

// Detection mirrors the normalized + pixel bounding-box contract from Python vision workers.
type Detection struct {
	Label      string  `json:"label"`
	Confidence float64 `json:"confidence"`
	NX         float64 `json:"nx"`
	NY         float64 `json:"ny"`
	NW         float64 `json:"nw"`
	NH         float64 `json:"nh"`
	PX         int     `json:"px"`
	PY         int     `json:"py"`
	PW         int     `json:"pw"`
	PH         int     `json:"ph"`
	Region     string  `json:"region"`
	Source     string  `json:"source"`
}

// LogEntry represents a timestamped runtime event shown in the UI dashboard.
type LogEntry struct {
	TS    string `json:"ts"`
	Level string `json:"level"`
	Msg   string `json:"msg"`
}

// StatusSnapshot matches the exact JSON payload returned by GET /api/status, /ws/ui, and native bridge.
type StatusSnapshot struct {
	App              string              `json:"app"`
	Version          string              `json:"version"`
	Credits          string              `json:"credits"`
	State            string              `json:"state"`
	StateReason      string              `json:"state_reason"`
	EmergencyStopped bool                `json:"emergency_stopped"`
	AlwaysOnTop      bool                `json:"always_on_top"`
	VisionConnected  bool                `json:"vision_connected"`
	VisionBackend    string              `json:"vision_backend"`
	VisionFPS        float64             `json:"vision_fps"`
	InferenceMs      float64             `json:"inference_ms"`
	FrameSeq         uint64              `json:"frame_seq"`
	OverlayActive    bool                `json:"overlay_active"`
	ONNXLoaded       bool                `json:"onnx_loaded"`
	LoadedModels     []string            `json:"loaded_models"`
	OpenCVVersion    string              `json:"opencv_version"`
	Gameplay         map[string]any      `json:"gameplay,omitempty"`
	VisionHealth     map[string]any      `json:"vision_health,omitempty"`
	PreviewFrame     string              `json:"preview_frame,omitempty"`
	Models           []map[string]any    `json:"models"`
	UpdateStatus     map[string]any      `json:"update_status,omitempty"`
	WikiSync         *wikisync.Report    `json:"wiki_sync,omitempty"`
	RemoteDash       map[string]any      `json:"remote_dash,omitempty"`
	AuthStatus       localauth.Status    `json:"auth_status"`
	Diagnostics      diagnostics.Report  `json:"diagnostics"`
	HotkeyConflicts  []string            `json:"hotkey_conflicts"`
	Window           window.WindowInfo   `json:"window"`
	Input            input.StatsSnapshot `json:"input"`
	Detections       []Detection         `json:"detections"`
	Logs             []LogEntry          `json:"logs"`
	ConfigPath       string              `json:"config_path"`
}

type visionClient struct {
	writeMu   sync.Mutex
	writeLine func([]byte) error
	sendCh    chan []byte
	closedCh  chan struct{}
}

func (vc *visionClient) send(payload []byte) error {
	vc.writeMu.Lock()
	defer vc.writeMu.Unlock()
	return vc.writeLine(payload)
}

type uiClient struct {
	conn   *ws.Conn
	sendCh chan []byte // size-1 drop-stale channel so slow browsers never stall input/vision
}

type nativeUISub struct {
	ch chan StatusSnapshot // size-1 drop-stale channel so slow WebView UI never stalls input/vision
}

// Hub coordinates config, safety state machine, input controller, Roblox window state, and IPC clients.
type Hub struct {
	configPath  string
	bgPath      string
	bgBinPath   string
	bgMetaPath  string
	spritesPath string
	inputCtrl   *input.Controller
	shutdownFn  func()
	locateFn    func(titles, procs []string) window.WindowInfo
	focusFn     func(titles, procs []string) bool

	authMu sync.RWMutex
	auth   *localauth.Manager

	wikiMu   sync.Mutex
	wikiSync *wikisync.Client

	remoteMu   sync.Mutex
	remoteDash *remotedash.Server

	mediaMu      sync.RWMutex
	uiBgMime     string
	uiBgSize     int
	uiBgMemRaw   []byte   // in-memory fallback only when dataDir == ""
	uiSpritesMem []string // in-memory fallback only when dataDir == ""

	mu               sync.RWMutex
	cfg              config.Config
	state            string
	stateReason      string
	emergencyStopped bool
	armedFocusLaunch bool
	focusOverride    *bool
	topmostFn        func(bool)
	minimizeFn       func(bool)
	keybindsFn       func(config.KeybindsConfig)
	hotkeyConflicts  []string
	lastDetUIPush    time.Time

	visionConnected  bool
	visionBackend    string
	visionFPS        float64
	inferenceMs      float64
	frameSeq         uint64
	overlayActive    bool
	onnxLoaded       bool
	loadedModels     []string
	openCVVersion    string
	overlaySupported bool
	shiftLockStuck   bool
	gameplay         map[string]any
	visionHealth     map[string]any
	previewFrame     string
	models           []map[string]any
	updateStatus     map[string]any
	wikiReport       *wikisync.Report

	lastWindow window.WindowInfo
	detections []Detection
	logs       []LogEntry

	clientsMu     sync.RWMutex
	visionClients map[*visionClient]struct{}
	uiClients     map[*uiClient]struct{}
	nativeUISubs  map[*nativeUISub]struct{}
}

func resolveDataDir(configPath string) string {
	trimmed := strings.TrimSpace(configPath)
	if trimmed == "" {
		return ""
	}
	absCfg, errCfg := filepath.Abs(trimmed)
	absTmp, errTmp := filepath.Abs(os.TempDir())
	if errCfg == nil && errTmp == nil {
		sep := string(os.PathSeparator)
		cleanTmp := strings.TrimRight(absTmp, sep) + sep
		if strings.HasPrefix(absCfg, cleanTmp) {
			return filepath.Dir(absCfg)
		}
	}
	return filepath.Dir(localauth.DefaultAccountPath())
}

func newDefaultAuthManager(configPath string) *localauth.Manager {
	dir := resolveDataDir(configPath)
	if dir == "" {
		return localauth.NewInMemoryManager()
	}
	return localauth.NewManager(filepath.Join(dir, "local_account.json"))
}

// NewHub initializes a state hub wired to an input controller and config file path.
func NewHub(cfg config.Config, configPath string, inputCtrl *input.Controller) *Hub {
	cfg.Normalize()
	if inputCtrl == nil {
		inputCtrl = input.NewController(input.NewBackend(), cfg)
	}
	dataDir := resolveDataDir(configPath)
	wikiCachePath := ""
	bgPath := ""
	bgBinPath := ""
	bgMetaPath := ""
	spritesPath := ""
	if dataDir != "" {
		wikiCachePath = filepath.Join(dataDir, wikisync.DefaultCacheFileName)
		bgPath = filepath.Join(dataDir, uiBackgroundFileName)
		bgBinPath = filepath.Join(dataDir, uiBackgroundBinFileName)
		bgMetaPath = filepath.Join(dataDir, uiBackgroundMetaFileName)
		spritesPath = filepath.Join(dataDir, uiSpritesFileName)
	}
	wikiClient := wikisync.NewClient(wikiCachePath)
	cachedWiki := wikiClient.LoadCached()

	h := &Hub{
		configPath:      configPath,
		bgPath:          bgPath,
		bgBinPath:       bgBinPath,
		bgMetaPath:      bgMetaPath,
		spritesPath:     spritesPath,
		inputCtrl:       inputCtrl,
		locateFn:        window.LocateRobloxWindow,
		focusFn:         window.FocusWindow,
		auth:            newDefaultAuthManager(configPath),
		wikiSync:        wikiClient,
		cfg:             cfg.Clone(),
		state:           StateIdle,
		stateReason:     "Ready",
		overlayActive:   cfg.Vision.OverlayEnabled,
		loadedModels:    []string{},
		models:          []map[string]any{},
		wikiReport:      &cachedWiki,
		lastWindow:      window.EmptyWindowInfo(),
		detections:      []Detection{},
		hotkeyConflicts: []string{},
		logs:            make([]LogEntry, 0, 32),
		visionClients:   make(map[*visionClient]struct{}),
		uiClients:       make(map[*uiClient]struct{}),
		nativeUISubs:    make(map[*nativeUISub]struct{}),
	}
	h.loadUIBackground()
	h.remoteDash = remotedash.NewServer(remotedash.Options{
		VerifyCredentials: func(username, password string) error {
			mgr := h.AuthManager()
			if mgr == nil {
				return fmt.Errorf("local account manager unavailable")
			}
			return mgr.VerifyCredentials(username, password)
		},
		GetSummary: h.buildRemoteSummary,
		Control:    h.handleRemoteControlAction,
	})
	h.AddLog("info", "Projecthoney Desktop initialized (ARX)")
	return h
}

// AppRootDir returns the base directory for local update staging and rollback snapshots.
func (h *Hub) AppRootDir() string {
	if trimmed := strings.TrimSpace(h.configPath); trimmed != "" {
		if abs, err := filepath.Abs(trimmed); err == nil {
			return filepath.Dir(abs)
		}
		return filepath.Dir(trimmed)
	}
	if exe, err := os.Executable(); err == nil {
		return filepath.Dir(exe)
	}
	return "."
}

// SetShutdownHandler registers the callback invoked on /api/control {"action":"shutdown"}.
func (h *Hub) SetShutdownHandler(fn func()) {
	h.mu.Lock()
	h.shutdownFn = fn
	h.mu.Unlock()
}

// SetWindowTopmostHandler registers the native window callback for Always-on-Top changes.
func (h *Hub) SetWindowTopmostHandler(fn func(bool)) {
	h.mu.Lock()
	h.topmostFn = fn
	h.mu.Unlock()
}

// SetWindowMinimizeHandler registers the native window callback to minimize/restore on macro start/E-Stop.
func (h *Hub) SetWindowMinimizeHandler(fn func(minimize bool)) {
	h.mu.Lock()
	h.minimizeFn = fn
	h.mu.Unlock()
}

// SetKeybindsHandler registers the callback invoked whenever keybinds change in UpdateConfig.
func (h *Hub) SetKeybindsHandler(fn func(config.KeybindsConfig)) {
	h.mu.Lock()
	h.keybindsFn = fn
	h.mu.Unlock()
}

// SetHotkeyConflicts stores OS global hotkey registration conflict notices and pushes UI status.
func (h *Hub) SetHotkeyConflicts(conflicts []string) {
	clean := make([]string, 0, len(conflicts))
	for _, c := range conflicts {
		if trimmed := strings.TrimSpace(c); trimmed != "" {
			clean = append(clean, trimmed)
		}
	}
	h.mu.Lock()
	h.hotkeyConflicts = clean
	h.mu.Unlock()
	if len(clean) > 0 {
		h.AddLog("warn", "Hotkey conflicts: "+strings.Join(clean, "; "))
	}
	h.pushUIStatus()
}

// SetAlwaysOnTop persists app.always_on_top, notifies the native window handler, and pushes UI status.
func (h *Hub) SetAlwaysOnTop(enabled bool) StatusSnapshot {
	h.mu.Lock()
	h.cfg.App.AlwaysOnTop = enabled
	cfg := h.cfg.Clone()
	fn := h.topmostFn
	h.mu.Unlock()

	if h.configPath != "" {
		_ = config.SaveAtomic(h.configPath, cfg)
	}
	if fn != nil {
		fn(enabled)
	}
	h.AddLog("info", fmt.Sprintf("Always-on-top set to %v", enabled))
	h.pushUIStatus()
	return h.Status()
}

// SetWindowLocator overrides the window probe function (used by unit tests).
func (h *Hub) SetWindowLocator(fn func(titles, procs []string) window.WindowInfo) {
	h.mu.Lock()
	if fn != nil {
		h.locateFn = fn
	}
	h.mu.Unlock()
}

// SetFocusWindowFunc overrides the window focus helper (used by unit tests).
func (h *Hub) SetFocusWindowFunc(fn func(titles, procs []string) bool) {
	h.mu.Lock()
	if fn != nil {
		h.focusFn = fn
	}
	h.mu.Unlock()
}

// SetAuthManager overrides the on-device local account manager (used by tests or host wiring).
func (h *Hub) SetAuthManager(m *localauth.Manager) {
	if m == nil {
		return
	}
	h.authMu.Lock()
	h.auth = m
	h.authMu.Unlock()
	h.pushUIStatus()
}

// SetWikiSyncClient overrides the BSS wiki sync client (used by unit tests).
func (h *Hub) SetWikiSyncClient(c *wikisync.Client) {
	if c == nil {
		return
	}
	h.wikiMu.Lock()
	h.wikiSync = c
	rep := c.LoadCached()
	h.wikiMu.Unlock()

	h.mu.Lock()
	h.wikiReport = &rep
	h.mu.Unlock()
	h.pushUIStatus()
}

// WikiSyncStatus returns the latest cached or synced BSS Wiki report.
func (h *Hub) WikiSyncStatus() wikisync.Report {
	h.mu.RLock()
	rep := h.wikiReport
	h.mu.RUnlock()
	if rep != nil {
		return cloneWikiReport(*rep)
	}
	return wikisync.DefaultBaselineReport()
}

// SyncWiki runs a live BSS Wiki + cross-macro check (falling back offline cleanly), caches it, and pushes status.
func (h *Hub) SyncWiki(ctx context.Context) wikisync.Report {
	h.wikiMu.Lock()
	client := h.wikiSync
	if client == nil {
		client = wikisync.NewClient("")
		h.wikiSync = client
	}
	rep := client.Sync(ctx)
	h.wikiMu.Unlock()

	cp := cloneWikiReport(rep)
	h.mu.Lock()
	h.wikiReport = &cp
	h.mu.Unlock()
	h.AddLog("info", "Wiki sync: "+rep.Summary)
	h.pushUIStatus()
	return rep
}

func cloneWikiReport(in wikisync.Report) wikisync.Report {
	out := in
	if in.CrossMacroRefs != nil {
		out.CrossMacroRefs = append([]wikisync.MacroRef(nil), in.CrossMacroRefs...)
	}
	if in.Notes != nil {
		out.Notes = append([]string(nil), in.Notes...)
	}
	return out
}

type uiBgRecord struct {
	DataURI   string `json:"data_uri"`
	UpdatedAt string `json:"updated_at"`
}

type uiBgMeta struct {
	Mime      string `json:"mime"`
	Size      int    `json:"size"`
	UpdatedAt string `json:"updated_at"`
}

type uiSpritesRecord struct {
	Sprites   []string `json:"sprites"`
	UpdatedAt string   `json:"updated_at"`
}

var allowedUIBackgroundPrefixes = map[string]string{
	"data:image/gif;base64,":  "image/gif",
	"data:image/webp;base64,": "image/webp",
	"data:image/png;base64,":  "image/png",
	"data:image/jpeg;base64,": "image/jpeg",
	"data:image/jpg;base64,":  "image/jpeg",
	"data:video/webm;base64,": "video/webm",
	"data:video/mp4;base64,":  "video/mp4",
}

var allowedUISpritePrefixes = map[string]string{
	"data:image/png;base64,":  "image/png",
	"data:image/gif;base64,":  "image/gif",
	"data:image/webp;base64,": "image/webp",
	"data:image/jpeg;base64,": "image/jpeg",
	"data:image/jpg;base64,":  "image/jpeg",
}

func isAllowedUIBackgroundMime(mime string) bool {
	switch mime {
	case "image/gif", "image/webp", "image/png", "image/jpeg", "video/webm", "video/mp4":
		return true
	default:
		return false
	}
}

func canonicalUIBackgroundMime(mime string) string {
	norm := strings.ToLower(strings.TrimSpace(mime))
	if norm == "image/jpg" {
		return "image/jpeg"
	}
	return norm
}

func parseAllowlistedDataURI(dataURI string, allowlist map[string]string, maxStringLen, maxRawBytes int, label string) (string, []byte, error) {
	trimmed := strings.TrimSpace(dataURI)
	if trimmed == "" {
		return "", nil, fmt.Errorf("%s data URI is empty", label)
	}
	if len(trimmed) > maxStringLen {
		return "", nil, fmt.Errorf("%s exceeds %d byte encoded limit (%d bytes)", label, maxStringLen, len(trimmed))
	}
	commaIdx := strings.IndexByte(trimmed, ',')
	if commaIdx < 0 {
		return "", nil, fmt.Errorf("%s must be an allowlisted base64 data URI", label)
	}
	prefix := strings.ToLower(trimmed[:commaIdx+1])
	canonMime, ok := allowlist[prefix]
	if !ok {
		return "", nil, fmt.Errorf("%s MIME type or encoding is not allowed (must be allowlisted base64 data URI)", label)
	}
	b64 := strings.TrimSpace(trimmed[commaIdx+1:])
	if b64 == "" {
		return "", nil, fmt.Errorf("%s base64 payload is empty", label)
	}
	raw, err := base64.StdEncoding.DecodeString(b64)
	if err != nil {
		return "", nil, fmt.Errorf("%s contains invalid base64 payload: %w", label, err)
	}
	if len(raw) == 0 {
		return "", nil, fmt.Errorf("%s decoded payload is empty", label)
	}
	if len(raw) > maxRawBytes {
		return "", nil, fmt.Errorf("%s decoded size exceeds %d byte limit (%d bytes)", label, maxRawBytes, len(raw))
	}
	return canonMime, raw, nil
}

func (h *Hub) loadUIBackground() {
	if h.bgMetaPath == "" || h.bgBinPath == "" {
		return
	}
	// Primary format: ui_background_meta.json + ui_background.bin (metadata only in RAM).
	if metaBytes, err := os.ReadFile(h.bgMetaPath); err == nil {
		var meta uiBgMeta
		if json.Unmarshal(metaBytes, &meta) == nil {
			canonMime := canonicalUIBackgroundMime(meta.Mime)
			if isAllowedUIBackgroundMime(canonMime) {
				if info, statErr := os.Stat(h.bgBinPath); statErr == nil && !info.IsDir() && info.Size() > 0 && info.Size() <= maxUIBackgroundRawBytes {
					h.mediaMu.Lock()
					h.uiBgMime = canonMime
					h.uiBgSize = int(info.Size())
					h.uiBgMemRaw = nil
					h.mediaMu.Unlock()
					return
				}
			}
		}
	}

	// Legacy migration: ui_background.json -> ui_background.bin + ui_background_meta.json.
	if h.bgPath == "" {
		return
	}
	legacyBytes, err := os.ReadFile(h.bgPath)
	if err != nil {
		return
	}
	var rec uiBgRecord
	if err := json.Unmarshal(legacyBytes, &rec); err != nil {
		return
	}
	canonMime, raw, err := parseAllowlistedDataURI(rec.DataURI, allowedUIBackgroundPrefixes, maxUIBackgroundBytes, maxUIBackgroundRawBytes, "background media")
	if err != nil {
		return
	}
	updatedAt := strings.TrimSpace(rec.UpdatedAt)
	if updatedAt == "" {
		updatedAt = time.Now().UTC().Format(time.RFC3339)
	}
	if err := saveAtomicPrivateBytes(h.bgBinPath, raw); err != nil {
		return
	}
	meta := uiBgMeta{
		Mime:      canonMime,
		Size:      len(raw),
		UpdatedAt: updatedAt,
	}
	if err := saveAtomicPrivateJSON(h.bgMetaPath, meta); err != nil {
		return
	}
	_ = os.Remove(h.bgPath)
	h.mediaMu.Lock()
	h.uiBgMime = canonMime
	h.uiBgSize = len(raw)
	h.uiBgMemRaw = nil
	h.mediaMu.Unlock()
}

// UIBackgroundMeta returns the saved custom UI background MIME type and raw byte size without reading media bytes.
func (h *Hub) UIBackgroundMeta() (mime string, size int) {
	h.mediaMu.RLock()
	defer h.mediaMu.RUnlock()
	return h.uiBgMime, h.uiBgSize
}

// UIBackgroundRaw reads the raw custom UI background bytes and canonical MIME type on demand from disk (or memory fallback).
func (h *Hub) UIBackgroundRaw() ([]byte, string, error) {
	h.mediaMu.RLock()
	defer h.mediaMu.RUnlock()
	if h.uiBgSize == 0 || h.uiBgMime == "" {
		return nil, "", os.ErrNotExist
	}
	if h.bgBinPath == "" {
		if len(h.uiBgMemRaw) == 0 {
			return nil, "", os.ErrNotExist
		}
		cp := make([]byte, len(h.uiBgMemRaw))
		copy(cp, h.uiBgMemRaw)
		return cp, h.uiBgMime, nil
	}
	data, err := os.ReadFile(h.bgBinPath)
	if err != nil {
		return nil, "", err
	}
	if len(data) == 0 {
		return nil, "", os.ErrNotExist
	}
	return data, h.uiBgMime, nil
}

// UIBackground reads the saved custom UI background media on demand and returns a canonical data URI (or empty string).
func (h *Hub) UIBackground() string {
	raw, mime, err := h.UIBackgroundRaw()
	if err != nil || len(raw) == 0 || mime == "" {
		return ""
	}
	return "data:" + mime + ";base64," + base64.StdEncoding.EncodeToString(raw)
}

// SetUIBackground validates (allowlisted image/video base64 data URI, <= 8 MiB decoded) and persists or clears backdrop media.
func (h *Hub) SetUIBackground(dataURI string) error {
	trimmed := strings.TrimSpace(dataURI)
	if trimmed == "" {
		h.mediaMu.Lock()
		if h.bgBinPath != "" {
			if err := os.Remove(h.bgBinPath); err != nil && !os.IsNotExist(err) {
				h.mediaMu.Unlock()
				return fmt.Errorf("remove ui background bin: %w", err)
			}
		}
		if h.bgMetaPath != "" {
			if err := os.Remove(h.bgMetaPath); err != nil && !os.IsNotExist(err) {
				h.mediaMu.Unlock()
				return fmt.Errorf("remove ui background meta: %w", err)
			}
		}
		if h.bgPath != "" {
			if err := os.Remove(h.bgPath); err != nil && !os.IsNotExist(err) {
				h.mediaMu.Unlock()
				return fmt.Errorf("remove legacy ui background: %w", err)
			}
		}
		h.uiBgMime = ""
		h.uiBgSize = 0
		h.uiBgMemRaw = nil
		h.mediaMu.Unlock()
		h.AddLog("info", "Custom UI background cleared")
		return nil
	}

	canonMime, raw, err := parseAllowlistedDataURI(trimmed, allowedUIBackgroundPrefixes, maxUIBackgroundBytes, maxUIBackgroundRawBytes, "background media")
	if err != nil {
		return err
	}

	h.mediaMu.Lock()
	if h.bgBinPath != "" && h.bgMetaPath != "" {
		if err := saveAtomicPrivateBytes(h.bgBinPath, raw); err != nil {
			h.mediaMu.Unlock()
			return fmt.Errorf("save ui background bin: %w", err)
		}
		meta := uiBgMeta{
			Mime:      canonMime,
			Size:      len(raw),
			UpdatedAt: time.Now().UTC().Format(time.RFC3339),
		}
		if err := saveAtomicPrivateJSON(h.bgMetaPath, meta); err != nil {
			h.mediaMu.Unlock()
			return fmt.Errorf("save ui background meta: %w", err)
		}
		if h.bgPath != "" {
			_ = os.Remove(h.bgPath)
		}
		h.uiBgMime = canonMime
		h.uiBgSize = len(raw)
		h.uiBgMemRaw = nil
	} else {
		h.uiBgMime = canonMime
		h.uiBgSize = len(raw)
		h.uiBgMemRaw = raw
	}
	h.mediaMu.Unlock()
	h.AddLog("info", "Custom UI background updated")
	return nil
}

// UISprites reads custom floating sprites on demand from disk (or memory fallback), always returning a non-nil slice.
func (h *Hub) UISprites() []string {
	h.mediaMu.RLock()
	defer h.mediaMu.RUnlock()
	if h.spritesPath == "" {
		if len(h.uiSpritesMem) == 0 {
			return []string{}
		}
		out := make([]string, len(h.uiSpritesMem))
		copy(out, h.uiSpritesMem)
		return out
	}
	data, err := os.ReadFile(h.spritesPath)
	if err != nil {
		return []string{}
	}
	var rec uiSpritesRecord
	if err := json.Unmarshal(data, &rec); err != nil || len(rec.Sprites) == 0 {
		return []string{}
	}
	out := make([]string, 0, len(rec.Sprites))
	for _, s := range rec.Sprites {
		if len(out) >= maxUISprites {
			break
		}
		canonMime, raw, err := parseAllowlistedDataURI(s, allowedUISpritePrefixes, maxUISpriteDataURILen, maxUISpriteRawBytes, "custom sprite")
		if err != nil {
			continue
		}
		out = append(out, "data:"+canonMime+";base64,"+base64.StdEncoding.EncodeToString(raw))
	}
	return out
}

// SetUISprites validates (up to 4 image sprites, <= 512 KiB decoded each, no SVG) and persists or clears ui_sprites.json.
func (h *Hub) SetUISprites(sprites []string) ([]string, error) {
	if len(sprites) == 0 {
		h.mediaMu.Lock()
		if h.spritesPath != "" {
			if err := os.Remove(h.spritesPath); err != nil && !os.IsNotExist(err) {
				h.mediaMu.Unlock()
				return nil, fmt.Errorf("remove ui sprites: %w", err)
			}
		}
		h.uiSpritesMem = nil
		h.mediaMu.Unlock()
		h.AddLog("info", "Custom UI sprites cleared")
		return []string{}, nil
	}
	if len(sprites) > maxUISprites {
		return nil, fmt.Errorf("maximum of %d custom sprites allowed (got %d)", maxUISprites, len(sprites))
	}
	clean := make([]string, 0, len(sprites))
	for i, s := range sprites {
		canonMime, raw, err := parseAllowlistedDataURI(s, allowedUISpritePrefixes, maxUISpriteDataURILen, maxUISpriteRawBytes, fmt.Sprintf("custom sprite %d", i+1))
		if err != nil {
			return nil, err
		}
		clean = append(clean, "data:"+canonMime+";base64,"+base64.StdEncoding.EncodeToString(raw))
	}

	h.mediaMu.Lock()
	if h.spritesPath != "" {
		rec := uiSpritesRecord{
			Sprites:   clean,
			UpdatedAt: time.Now().UTC().Format(time.RFC3339),
		}
		if err := saveAtomicPrivateJSON(h.spritesPath, rec); err != nil {
			h.mediaMu.Unlock()
			return nil, fmt.Errorf("save ui sprites: %w", err)
		}
		h.uiSpritesMem = nil
	} else {
		cp := make([]string, len(clean))
		copy(cp, clean)
		h.uiSpritesMem = cp
	}
	h.mediaMu.Unlock()
	h.AddLog("info", fmt.Sprintf("Custom UI sprites updated (%d)", len(clean)))
	out := make([]string, len(clean))
	copy(out, clean)
	return out, nil
}

func saveAtomicPrivateBytes(path string, payload []byte) error {
	dir := filepath.Dir(path)
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return err
	}
	tmp, err := os.CreateTemp(dir, ".ph-data-*.tmp")
	if err != nil {
		return err
	}
	tmpPath := tmp.Name()
	cleanup := true
	defer func() {
		if cleanup {
			_ = os.Remove(tmpPath)
		}
	}()
	if _, err := tmp.Write(payload); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Sync(); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	_ = os.Chmod(tmpPath, 0o600)
	if err := os.Rename(tmpPath, path); err != nil {
		return err
	}
	cleanup = false
	return nil
}

func saveAtomicPrivateJSON(path string, v any) error {
	payload, err := json.MarshalIndent(v, "", "  ")
	if err != nil {
		return err
	}
	payload = append(payload, '\n')
	return saveAtomicPrivateBytes(path, payload)
}

func (h *Hub) buildRemoteSummary() remotedash.Summary {
	snap := h.Status()
	cfg := h.Config()
	activeTask := snap.Input.ActiveStep
	plantersStatus := "disabled"
	if cfg.Gameplay.Planters.Enabled {
		plantersStatus = "enabled"
	}
	beesmasStatus := "disabled"
	if cfg.Gameplay.Beesmas.Enabled {
		beesmasStatus = "enabled"
	}
	if snap.Gameplay != nil {
		if t, ok := snap.Gameplay["active_task"].(string); ok && strings.TrimSpace(t) != "" {
			activeTask = t
		}
		if ps, ok := snap.Gameplay["planters_status"].(string); ok && strings.TrimSpace(ps) != "" {
			plantersStatus = ps
		}
		if bs, ok := snap.Gameplay["beesmas_status"].(string); ok && strings.TrimSpace(bs) != "" {
			beesmasStatus = bs
		}
	}
	startIdx := 0
	if len(snap.Logs) > 15 {
		startIdx = len(snap.Logs) - 15
	}
	recent := make([]remotedash.LogEntry, 0, len(snap.Logs)-startIdx)
	for _, entry := range snap.Logs[startIdx:] {
		recent = append(recent, remotedash.LogEntry{
			TS:    entry.TS,
			Level: entry.Level,
			Msg:   entry.Msg,
		})
	}
	return remotedash.Summary{
		App:              snap.App,
		Version:          snap.Version,
		Credits:          snap.Credits,
		State:            snap.State,
		StateReason:      snap.StateReason,
		EmergencyStopped: snap.EmergencyStopped,
		HiveMode:         snap.Input.ActiveHiveMode,
		Field:            cfg.Automation.Field,
		BagFillPct:       snap.Input.BagFillPct,
		VisionConnected:  snap.VisionConnected,
		VisionFPS:        snap.VisionFPS,
		DetectionCount:   len(snap.Detections),
		ActiveTask:       activeTask,
		PlantersStatus:   plantersStatus,
		BeesmasStatus:    beesmasStatus,
		DoctorPassed:     snap.Diagnostics.ScorePassed,
		DoctorTotal:      snap.Diagnostics.TotalChecks,
		DoctorStatus:     snap.Diagnostics.OverallStatus,
		RecentLogs:       recent,
		UpdatedAt:        time.Now().UTC().Format(time.RFC3339),
	}
}

func (h *Hub) handleRemoteControlAction(action string) error {
	switch strings.ToLower(strings.TrimSpace(action)) {
	case "pause":
		h.Pause("Paused from remote dashboard")
		return nil
	case "resume":
		h.StartOrResume()
		return nil
	case "emergency_stop":
		h.EmergencyStop("Emergency stop triggered from remote dashboard (F3)")
		return nil
	default:
		return fmt.Errorf("unsupported remote action: %q", action)
	}
}

func (h *Hub) remoteDashStatusLocked(cfg config.Config, authConfigured bool) map[string]any {
	var st remotedash.Status
	if h.remoteDash != nil {
		st = h.remoteDash.Status()
	}
	bindHost := cfg.RemoteDashboard.BindHost
	if bindHost == "" {
		bindHost = "127.0.0.1"
	}
	port := cfg.RemoteDashboard.Port
	if st.Running && st.Port > 0 {
		port = st.Port
	}
	if port == 0 {
		port = 8790
	}
	return map[string]any{
		"running":         st.Running,
		"enabled":         cfg.RemoteDashboard.Enabled,
		"bind_host":       bindHost,
		"port":            port,
		"url":             st.URL,
		"auth_configured": authConfigured,
		"error":           st.LastError,
	}
}

// RemoteDashStatus returns a safe JSON-serializable map of remote dashboard runtime state.
func (h *Hub) RemoteDashStatus() map[string]any {
	cfg := h.Config()
	authConfigured := h.AuthStatus().Configured
	h.remoteMu.Lock()
	defer h.remoteMu.Unlock()
	return h.remoteDashStatusLocked(cfg, authConfigured)
}

func (h *Hub) syncRemoteDashWithConfig(cfg config.Config) error {
	authConfigured := h.AuthStatus().Configured
	h.remoteMu.Lock()
	defer h.remoteMu.Unlock()
	if h.remoteDash == nil {
		return nil
	}
	if cfg.RemoteDashboard.Enabled && authConfigured {
		if err := h.remoteDash.Start(cfg.RemoteDashboard.BindHost, cfg.RemoteDashboard.Port); err != nil {
			h.AddLog("warn", "Remote dashboard start failed: "+err.Error())
			return err
		}
		st := h.remoteDash.Status()
		h.AddLog("info", "Remote dashboard listening on "+st.URL)
		return nil
	}
	if h.remoteDash.Status().Running {
		ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		_ = h.remoteDash.Stop(ctx)
		cancel()
		h.AddLog("info", "Remote dashboard stopped")
	}
	return nil
}

// SyncRemoteDash aligns the remote dashboard listener with active config and local auth configuration.
func (h *Hub) SyncRemoteDash() {
	_ = h.syncRemoteDashWithConfig(h.Config())
	h.pushUIStatus()
}

// ToggleRemoteDash validates credentials requirement, updates config, and starts/stops the remote dashboard.
func (h *Hub) ToggleRemoteDash(enabled bool, bindHost string, port int) (config.Config, map[string]any, error) {
	cfg := h.Config()
	if strings.TrimSpace(bindHost) != "" {
		cfg.RemoteDashboard.BindHost = strings.TrimSpace(bindHost)
	}
	if port > 0 {
		cfg.RemoteDashboard.Port = port
	}
	cfg.RemoteDashboard.Enabled = enabled
	cfg.Normalize()
	if err := cfg.Validate(); err != nil {
		return config.Config{}, nil, err
	}
	if enabled && !h.AuthStatus().Configured {
		return config.Config{}, nil, fmt.Errorf("configure an on-device local username and password in Settings before enabling the remote dashboard")
	}
	if err := h.syncRemoteDashWithConfig(cfg); err != nil {
		return config.Config{}, h.RemoteDashStatus(), err
	}
	saved, err := h.UpdateConfig(cfg)
	if err != nil {
		return config.Config{}, h.RemoteDashStatus(), err
	}
	return saved, h.RemoteDashStatus(), nil
}

// Close gracefully stops background listeners (such as the optional remote dashboard).
func (h *Hub) Close() {
	h.remoteMu.Lock()
	srv := h.remoteDash
	h.remoteMu.Unlock()
	if srv != nil {
		ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		_ = srv.Stop(ctx)
		cancel()
	}
}

// AuthManager returns the active local account lock manager.
func (h *Hub) AuthManager() *localauth.Manager {
	h.authMu.RLock()
	defer h.authMu.RUnlock()
	return h.auth
}

// AuthStatus returns the safe public snapshot of the local account lock state.
func (h *Hub) AuthStatus() localauth.Status {
	mgr := h.AuthManager()
	if mgr == nil {
		return localauth.Status{Unlocked: true}
	}
	return mgr.Status()
}

// IsAuthLocked reports whether a configured local account currently locks mutating controls.
func (h *Hub) IsAuthLocked() bool {
	mgr := h.AuthManager()
	if mgr == nil {
		return false
	}
	return mgr.IsLocked()
}

// NotifyStatusChanged pushes an updated status snapshot to WS and native UI subscribers.
func (h *Hub) NotifyStatusChanged() {
	h.pushUIStatus()
}

func (h *Hub) diagnosticInput(authSt localauth.Status) diagnostics.Input {
	h.mu.RLock()
	cfg := h.cfg.Clone()
	loaded := append([]string(nil), h.loadedModels...)
	in := diagnostics.Input{
		Config:           cfg,
		ConfigPath:       h.configPath,
		VisionConnected:  h.visionConnected,
		VisionBackend:    h.visionBackend,
		VisionFPS:        h.visionFPS,
		ONNXLoaded:       h.onnxLoaded,
		LoadedModels:     loaded,
		OverlayActive:    h.overlayActive,
		EmergencyStopped: h.emergencyStopped,
		ShiftLockStuck:   h.shiftLockStuck,
		VisionHealth:     cloneMapAny(h.visionHealth),
		Window:           h.lastWindow,
		AuthStatus:       authSt,
	}
	h.mu.RUnlock()
	return in
}

// Diagnostics runs the 12-check beginner Auto-Doctor against current live state.
func (h *Hub) Diagnostics() diagnostics.Report {
	return diagnostics.Evaluate(h.diagnosticInput(h.AuthStatus()))
}

// TroubleshootBundle builds a sanitized, compressed diagnostic bundle and pre-filled GitHub issue URL.
func (h *Hub) TroubleshootBundle() (diagnostics.Bundle, error) {
	inStats := h.inputCtrl.Stats()
	diagIn := h.diagnosticInput(h.AuthStatus())
	h.mu.RLock()
	macroState := h.state
	stateReason := h.stateReason
	logsCopy := make([]string, len(h.logs))
	for i, entry := range h.logs {
		logsCopy[i] = fmt.Sprintf("[%s] %s: %s", entry.TS, entry.Level, entry.Msg)
	}
	h.mu.RUnlock()
	statsMap := map[string]any{
		"held_keys":          inStats.HeldKeys,
		"mouse_down":         inStats.MouseDown,
		"active_step":        inStats.ActiveStep,
		"macro_phase":        inStats.MacroPhase,
		"player_zone":        inStats.PlayerZone,
		"sprinkler_placed":   inStats.SprinklerPlaced,
		"sprinkler_detected": inStats.SprinklerDetected,
		"bag_fill_pct":       inStats.BagFillPct,
	}
	return diagnostics.BuildTroubleshootBundle(diagIn, macroState, stateReason, statsMap, logsCopy)
}

// ApplyDiagnosticFix applies one safe Auto-Doctor fix (or "fix_all"), persists config, and optionally clears F3 latch.
func (h *Hub) ApplyDiagnosticFix(fixID string) (config.Config, string, bool, diagnostics.Report, error) {
	in := h.diagnosticInput(h.AuthStatus())
	nextCfg, msg, wantClearEstop, err := diagnostics.ApplyAutoFix(fixID, in.Config)
	if err != nil {
		return config.Config{}, "", false, diagnostics.Report{}, err
	}
	// When running fix_all during an active black-frame condition, also switch capture mode to window_direct.
	if strings.EqualFold(strings.TrimSpace(fixID), "fix_all") {
		if isBlack, ok := in.VisionHealth["is_black_frame"].(bool); ok && isBlack {
			nextCfg.Vision.CaptureMode = "window_direct"
			if !strings.Contains(msg, "window_direct") {
				msg = strings.TrimSuffix(msg, ".") + " Also switched capture mode to window_direct."
			}
		}
	}

	var saved config.Config
	if strings.EqualFold(strings.TrimSpace(fixID), "clear_estop_latch") {
		saved = h.Config()
	} else {
		saved, err = h.UpdateConfig(nextCfg)
		if err != nil {
			return config.Config{}, "", false, diagnostics.Report{}, err
		}
	}

	clearedEstop := false
	if wantClearEstop {
		h.mu.Lock()
		if h.emergencyStopped {
			h.emergencyStopped = false
			h.armedFocusLaunch = false
			h.state = StateIdle
			h.stateReason = "Emergency stop latch cleared by Auto-Doctor"
			clearedEstop = true
		}
		win := h.lastWindow
		h.mu.Unlock()
		if clearedEstop {
			h.inputCtrl.SetState(StateIdle, false)
			h.broadcastStateUpdate(StateIdle, false, win)
		}
	}

	h.AddLog("info", "Auto-Doctor: "+msg)
	h.pushUIStatus()
	return saved, msg, clearedEstop, h.Diagnostics(), nil
}

// RequestShutdown broadcasts shutdown to vision workers and triggers the host shutdown handler.
func (h *Hub) RequestShutdown() {
	h.AddLog("info", "Shutdown requested")
	h.BroadcastShutdown()
	h.mu.RLock()
	fn := h.shutdownFn
	h.mu.RUnlock()
	if fn != nil {
		fn()
	}
}

// AddLog appends a bounded timestamped event entry.
func (h *Hub) AddLog(level, msg string) {
	entry := LogEntry{
		TS:    time.Now().UTC().Format(time.RFC3339),
		Level: level,
		Msg:   msg,
	}
	h.mu.Lock()
	if len(h.logs) >= maxLogEntries {
		copy(h.logs, h.logs[1:])
		h.logs[len(h.logs)-1] = entry
	} else {
		h.logs = append(h.logs, entry)
	}
	h.mu.Unlock()
}

// Config returns a deep copy of the active runtime configuration.
func (h *Hub) Config() config.Config {
	h.mu.RLock()
	defer h.mu.RUnlock()
	return h.cfg.Clone()
}

// UpdateConfig validates, atomically writes config.json, updates input/runtime state, and broadcasts updates.
func (h *Hub) UpdateConfig(next config.Config) (config.Config, error) {
	next.Normalize()
	if err := next.Validate(); err != nil {
		return config.Config{}, err
	}
	if h.configPath != "" {
		if err := config.SaveAtomic(h.configPath, next); err != nil {
			return config.Config{}, err
		}
	}
	h.mu.Lock()
	prevTopmost := h.cfg.App.AlwaysOnTop
	topmostFn := h.topmostFn
	prevKeybinds := h.cfg.Keybinds
	keybindsFn := h.keybindsFn
	h.cfg = next.Clone()
	h.overlayActive = next.Vision.OverlayEnabled
	state := h.state
	win := h.lastWindow
	h.mu.Unlock()

	if prevTopmost != next.App.AlwaysOnTop && topmostFn != nil {
		topmostFn(next.App.AlwaysOnTop)
	}
	if prevKeybinds != next.Keybinds && keybindsFn != nil {
		keybindsFn(next.Keybinds)
	}
	_ = h.syncRemoteDashWithConfig(next)

	h.inputCtrl.UpdateConfig(next)
	h.AddLog("info", "Configuration saved and broadcast")
	h.broadcastVision(map[string]any{
		"type":   "config_update",
		"config": next,
		"state":  state,
		"window": win,
	})
	h.pushUIStatus()
	return next.Clone(), nil
}

// ResetConfig restores default configuration, writes it atomically, and notifies all clients.
func (h *Hub) ResetConfig() (config.Config, error) {
	def := config.Default()
	res, err := h.UpdateConfig(def)
	if err != nil {
		return config.Config{}, err
	}
	h.AddLog("info", "Configuration reset to defaults")
	h.pushUIStatus()
	return res, nil
}

// LocateWindow probes the Roblox window + DPI immediately and updates cached telemetry.
func (h *Hub) LocateWindow() window.WindowInfo {
	h.mu.RLock()
	titles := append([]string(nil), h.cfg.Safety.RobloxWindowTitles...)
	procs := append([]string(nil), h.cfg.Safety.RobloxProcessNames...)
	override := h.focusOverride
	locate := h.locateFn
	h.mu.RUnlock()

	win := locate(titles, procs)
	win.NormalizeDPI()
	if override != nil {
		win.IsFocused = *override
	}
	h.mu.Lock()
	h.lastWindow = win
	h.mu.Unlock()
	h.inputCtrl.UpdateWindowRect(win.ClientX, win.ClientY, win.ClientW, win.ClientH, win.IsFocused)
	return win
}

// StartOrResume clears emergency stop, focuses Roblox when possible, and enters running (or arms focus auto-launch).
func (h *Hub) StartOrResume() StatusSnapshot {
	h.mu.RLock()
	cfg := h.cfg.Clone()
	override := h.focusOverride
	win := h.lastWindow
	locate := h.locateFn
	focus := h.focusFn
	minimizeFn := h.minimizeFn
	h.mu.RUnlock()

	if cfg.App.MinimizeOnStart && minimizeFn != nil && strings.EqualFold(cfg.Vision.CaptureSource, "roblox") {
		minimizeFn(true)
	}

	if override == nil && runtime.GOOS == "windows" && strings.EqualFold(cfg.Vision.CaptureSource, "roblox") {
		win = locate(cfg.Safety.RobloxWindowTitles, cfg.Safety.RobloxProcessNames)
		win.NormalizeDPI()
		if win.Found && !win.IsFocused && focus != nil {
			_ = focus(cfg.Safety.RobloxWindowTitles, cfg.Safety.RobloxProcessNames)
			time.Sleep(80 * time.Millisecond)
			win = locate(cfg.Safety.RobloxWindowTitles, cfg.Safety.RobloxProcessNames)
			win.NormalizeDPI()
		}
	}

	shouldPauseFocus := false
	reason := "Running"
	if cfg.Safety.PauseOnFocusLoss {
		if override != nil && !*override {
			shouldPauseFocus = true
			reason = "Armed & Ready — switch to Roblox (or press F1) to start!"
		} else if override == nil && runtime.GOOS == "windows" && strings.EqualFold(cfg.Vision.CaptureSource, "roblox") && !win.IsFocused {
			shouldPauseFocus = true
			reason = "Armed & Ready — switch to Roblox (or press F1) to start!"
		}
	}

	newState := StateRunning
	if shouldPauseFocus {
		newState = StatePausedFocusLoss
	}

	h.mu.Lock()
	h.emergencyStopped = false
	h.armedFocusLaunch = shouldPauseFocus
	h.state = newState
	h.stateReason = reason
	h.lastWindow = win
	if override != nil {
		h.lastWindow.IsFocused = *override
	}
	winOut := h.lastWindow
	h.mu.Unlock()

	h.inputCtrl.UpdateWindowRect(winOut.ClientX, winOut.ClientY, winOut.ClientW, winOut.ClientH, winOut.IsFocused)
	h.inputCtrl.SetState(newState, false)
	if shouldPauseFocus {
		_ = h.inputCtrl.ReleaseAll()
		h.AddLog("warn", reason)
	} else {
		h.AddLog("info", "Automation running")
	}

	h.broadcastStateUpdate(newState, false, winOut)
	h.pushUIStatus()
	return h.Status()
}

// Pause halts automation and releases inputs when configured.
func (h *Hub) Pause(reason string) StatusSnapshot {
	if reason == "" {
		reason = "Paused by user"
	}
	h.mu.Lock()
	cfg := h.cfg.Clone()
	h.armedFocusLaunch = false
	h.state = StatePaused
	h.stateReason = reason
	win := h.lastWindow
	estop := h.emergencyStopped
	h.mu.Unlock()

	h.inputCtrl.SetState(StatePaused, estop)
	if cfg.Safety.ReleaseInputsOnPause {
		_ = h.inputCtrl.ReleaseAll()
	}
	h.AddLog("info", reason)
	h.broadcastStateUpdate(StatePaused, estop, win)
	h.pushUIStatus()
	return h.Status()
}

// TogglePause toggles between running and paused, clearing any active F3 emergency stop latch to relaunch cleanly.
func (h *Hub) TogglePause() StatusSnapshot {
	h.mu.RLock()
	state := h.state
	estop := h.emergencyStopped
	h.mu.RUnlock()

	if estop || state == StateEmergencyStopped {
		h.AddLog("info", "Cleared F3 Emergency Stop and relaunched automation")
		return h.StartOrResume()
	}
	if state == StateRunning {
		return h.Pause("Paused by toggle")
	}
	return h.StartOrResume()
}

// SetOverlay updates overlay_enabled in runtime config and notifies vision workers.
func (h *Hub) SetOverlay(enabled bool) StatusSnapshot {
	h.mu.Lock()
	h.cfg.Vision.OverlayEnabled = enabled
	h.overlayActive = enabled
	cfg := h.cfg.Clone()
	state := h.state
	win := h.lastWindow
	h.mu.Unlock()

	if h.configPath != "" {
		_ = config.SaveAtomic(h.configPath, cfg)
	}
	h.AddLog("info", fmt.Sprintf("Overlay enabled set to %v", enabled))
	h.broadcastVision(map[string]any{
		"type":   "config_update",
		"config": cfg,
		"state":  state,
		"window": win,
	})
	h.pushUIStatus()
	return h.Status()
}

// ToggleOverlay flips the transparent overlay enabled flag.
func (h *Hub) ToggleOverlay() StatusSnapshot {
	h.mu.RLock()
	cur := h.cfg.Vision.OverlayEnabled
	h.mu.RUnlock()
	return h.SetOverlay(!cur)
}

// SimulateFocus sets an explicit focus override for deterministic focus-loss testing and safety checks.
func (h *Hub) SimulateFocus(focused bool) StatusSnapshot {
	val := focused
	h.mu.Lock()
	h.focusOverride = &val
	h.lastWindow.IsFocused = focused
	cfg := h.cfg.Clone()
	state := h.state
	win := h.lastWindow
	estop := h.emergencyStopped
	armed := h.armedFocusLaunch
	h.mu.Unlock()

	h.inputCtrl.UpdateWindowRect(win.ClientX, win.ClientY, win.ClientW, win.ClientH, win.IsFocused)

	if !focused && cfg.Safety.PauseOnFocusLoss && state == StateRunning {
		h.mu.Lock()
		h.state = StatePausedFocusLoss
		h.stateReason = "Focus lost (simulated)"
		h.mu.Unlock()

		h.inputCtrl.SetState(StatePausedFocusLoss, estop)
		_ = h.inputCtrl.ReleaseAll()
		h.AddLog("warn", "Auto-paused due to simulated focus loss; all inputs released")
		h.broadcastStateUpdate(StatePausedFocusLoss, estop, win)
	} else if focused && state == StatePausedFocusLoss && !estop && (cfg.Safety.AutoResumeOnFocus || armed) {
		h.mu.Lock()
		h.armedFocusLaunch = false
		h.mu.Unlock()
		return h.StartOrResume()
	} else {
		h.AddLog("info", fmt.Sprintf("Simulated focus state set to %v", focused))
	}
	h.pushUIStatus()
	return h.Status()
}

// EmergencyStop triggers the instant F3 kill-switch: flushes queue, releases all inputs, and notifies clients.
func (h *Hub) EmergencyStop(reason string) StatusSnapshot {
	if strings.TrimSpace(reason) == "" {
		reason = "Emergency stop triggered (F3)"
	}
	h.mu.Lock()
	h.state = StateEmergencyStopped
	h.emergencyStopped = true
	h.armedFocusLaunch = false
	h.stateReason = reason
	minOnStart := h.cfg.App.MinimizeOnStart
	minimizeFn := h.minimizeFn
	h.mu.Unlock()

	h.inputCtrl.SetState(StateEmergencyStopped, true)
	_ = h.inputCtrl.ReleaseAll()
	if minOnStart && minimizeFn != nil {
		minimizeFn(false)
	}
	h.AddLog("error", reason)
	h.broadcastVision(map[string]any{
		"type":   "emergency_stop",
		"reason": reason,
	})
	h.pushUIStatus()
	return h.Status()
}

// DispatchGameplayAction broadcasts a gameplay action command to connected vision workers.
func (h *Hub) DispatchGameplayAction(action string, payload map[string]any) StatusSnapshot {
	act := strings.TrimSpace(action)
	var safePayload map[string]any
	if payload == nil {
		safePayload = map[string]any{}
	} else {
		safePayload = cloneMapJSON(payload)
		if safePayload == nil {
			safePayload = map[string]any{}
		}
	}
	h.AddLog("info", fmt.Sprintf("Gameplay action dispatched: %s", act))
	h.broadcastVision(map[string]any{
		"type":    "gameplay_action",
		"action":  act,
		"payload": safePayload,
	})
	h.pushUIStatus()
	return h.Status()
}

// SetUpdateStatus caches the latest read-only update check result and notifies UI subscribers.
func (h *Hub) SetUpdateStatus(info map[string]any) {
	safe := cloneMapJSON(info)
	h.mu.Lock()
	h.updateStatus = safe
	h.mu.Unlock()
	if safe != nil {
		if msg, ok := safe["message"].(string); ok && strings.TrimSpace(msg) != "" {
			level := "info"
			if okVal, hasOK := safe["ok"].(bool); hasOK && !okVal {
				level = "warn"
			}
			h.AddLog(level, "Update check: "+msg)
		}
	}
	h.pushUIStatus()
}

func sanitizePresetID(raw string) string {
	lower := strings.ToLower(strings.TrimSpace(raw))
	var b strings.Builder
	prevSep := false
	for i := 0; i < len(lower); i++ {
		ch := lower[i]
		if (ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9') {
			b.WriteByte(ch)
			prevSep = false
		} else if ch == '_' || ch == '-' || ch == ' ' {
			if !prevSep && b.Len() > 0 {
				b.WriteByte('_')
				prevSep = true
			}
		}
	}
	return strings.Trim(b.String(), "_-")
}

func builtinPresetSet() map[string]bool {
	ids := config.BuiltinPresetIDs()
	set := make(map[string]bool, len(ids))
	for _, id := range ids {
		set[id] = true
	}
	return set
}

func uniquePresetID(base string, existing map[string]config.PresetEntry, builtins map[string]bool) string {
	if base == "" {
		base = "custom_preset"
	}
	candidate := base
	for n := 2; ; n++ {
		if _, exists := existing[candidate]; !exists && !builtins[candidate] {
			return candidate
		}
		candidate = fmt.Sprintf("%s_%d", base, n)
	}
}

func fillPresetDefaults(p config.PresetEntry, fallbackName string) config.PresetEntry {
	if strings.TrimSpace(p.Name) == "" {
		p.Name = fallbackName
	}
	if strings.TrimSpace(p.HiveColor) == "" {
		p.HiveColor = "mixed"
	}
	if strings.TrimSpace(p.Field) == "" {
		p.Field = "Pine Tree"
	}
	if strings.TrimSpace(p.Pattern) == "" {
		p.Pattern = "e_lol"
	}
	if p.PatternWidth == 0 {
		p.PatternWidth = 5
	}
	if p.MoveSpeed == 0 {
		p.MoveSpeed = 28.0
	}
	if strings.TrimSpace(p.UpdatedAt) == "" {
		p.UpdatedAt = time.Now().UTC().Format(time.RFC3339)
	}
	return p
}

func applyPresetToAutomation(cfg *config.Config, p config.PresetEntry) {
	if hc := strings.ToLower(strings.TrimSpace(p.HiveColor)); hc == "blue" || hc == "red" || hc == "white" || hc == "mixed" {
		cfg.Automation.HiveColor = hc
	}
	if strings.TrimSpace(p.Field) != "" {
		cfg.Automation.Field = p.Field
	}
	if strings.TrimSpace(p.Pattern) != "" {
		cfg.Automation.Pattern = p.Pattern
	}
	if p.PatternWidth > 0 {
		cfg.Automation.PatternWidth = p.PatternWidth
	}
	if p.MoveSpeed > 0 {
		cfg.Automation.MoveSpeed = p.MoveSpeed
	}
	cfg.Automation.BeeCount = p.BeeCount
}

// ManagePreset handles activate, duplicate, rename, delete, import, and export operations atomically.
func (h *Hub) ManagePreset(op, id, targetName string, preset *config.PresetEntry) (config.Config, any, error) {
	normOp := strings.ToLower(strings.TrimSpace(op))
	normID := strings.TrimSpace(id)
	normTarget := strings.TrimSpace(targetName)
	builtins := builtinPresetSet()

	cfg := h.Config()
	if cfg.Presets.Saved == nil {
		cfg.Presets.Saved = config.Default().Presets.Saved
	}

	now := time.Now().UTC().Format(time.RFC3339)

	switch normOp {
	case "activate":
		entry, ok := cfg.Presets.Saved[normID]
		if !ok {
			return config.Config{}, nil, fmt.Errorf("preset not found: %q", normID)
		}
		cfg.Presets.Active = normID
		applyPresetToAutomation(&cfg, entry)
		saved, err := h.UpdateConfig(cfg)
		if err != nil {
			return config.Config{}, nil, err
		}
		h.AddLog("info", fmt.Sprintf("Activated preset %s", entry.Name))
		return saved, map[string]any{"active": normID, "preset": entry}, nil

	case "duplicate":
		src, ok := cfg.Presets.Saved[normID]
		if !ok {
			return config.Config{}, nil, fmt.Errorf("preset not found: %q", normID)
		}
		newName := normTarget
		if newName == "" {
			newName = src.Name + " Copy"
		}
		baseID := sanitizePresetID(newName)
		if baseID == "" {
			baseID = normID + "_copy"
		}
		newID := uniquePresetID(baseID, cfg.Presets.Saved, builtins)
		dup := src
		dup.Name = newName
		dup.UpdatedAt = now
		cfg.Presets.Saved[newID] = dup
		saved, err := h.UpdateConfig(cfg)
		if err != nil {
			return config.Config{}, nil, err
		}
		h.AddLog("info", fmt.Sprintf("Duplicated preset %s as %s", normID, newID))
		return saved, map[string]any{"id": newID, "preset": dup}, nil

	case "rename":
		entry, ok := cfg.Presets.Saved[normID]
		if !ok {
			return config.Config{}, nil, fmt.Errorf("preset not found: %q", normID)
		}
		if normTarget == "" {
			return config.Config{}, nil, fmt.Errorf("target_name is required for rename")
		}
		entry.Name = normTarget
		entry.UpdatedAt = now
		cfg.Presets.Saved[normID] = entry
		saved, err := h.UpdateConfig(cfg)
		if err != nil {
			return config.Config{}, nil, err
		}
		h.AddLog("info", fmt.Sprintf("Renamed preset %s to %s", normID, normTarget))
		return saved, map[string]any{"id": normID, "preset": entry}, nil

	case "delete":
		if _, ok := cfg.Presets.Saved[normID]; !ok {
			return config.Config{}, nil, fmt.Errorf("preset not found: %q", normID)
		}
		if builtins[normID] {
			return config.Config{}, nil, fmt.Errorf("cannot delete built-in preset %q", normID)
		}
		if len(cfg.Presets.Saved) <= 1 {
			return config.Config{}, nil, fmt.Errorf("cannot delete the last preset")
		}
		delete(cfg.Presets.Saved, normID)
		if cfg.Presets.Active == normID {
			if _, hasBlue := cfg.Presets.Saved["blue_pine_meta"]; hasBlue {
				cfg.Presets.Active = "blue_pine_meta"
			} else {
				keys := make([]string, 0, len(cfg.Presets.Saved))
				for k := range cfg.Presets.Saved {
					keys = append(keys, k)
				}
				sort.Strings(keys)
				cfg.Presets.Active = keys[0]
			}
			applyPresetToAutomation(&cfg, cfg.Presets.Saved[cfg.Presets.Active])
		}
		saved, err := h.UpdateConfig(cfg)
		if err != nil {
			return config.Config{}, nil, err
		}
		h.AddLog("info", fmt.Sprintf("Deleted custom preset %s", normID))
		return saved, map[string]any{"deleted": normID, "active": saved.Presets.Active}, nil

	case "import":
		if preset == nil {
			return config.Config{}, nil, fmt.Errorf("preset payload is required for import")
		}
		fallback := normTarget
		if fallback == "" {
			fallback = normID
		}
		if fallback == "" {
			fallback = "Imported Preset"
		}
		imported := *preset
		if normTarget != "" && strings.TrimSpace(imported.Name) == "" {
			imported.Name = normTarget
		}
		imported = fillPresetDefaults(imported, fallback)
		var newID string
		if normID != "" {
			sanitized := sanitizePresetID(normID)
			if sanitized == "" {
				return config.Config{}, nil, fmt.Errorf("invalid preset id %q", normID)
			}
			if builtins[sanitized] {
				return config.Config{}, nil, fmt.Errorf("cannot overwrite built-in preset %q", sanitized)
			}
			newID = sanitized
		} else {
			newID = uniquePresetID(sanitizePresetID(imported.Name), cfg.Presets.Saved, builtins)
		}
		cfg.Presets.Saved[newID] = imported
		saved, err := h.UpdateConfig(cfg)
		if err != nil {
			return config.Config{}, nil, err
		}
		h.AddLog("info", fmt.Sprintf("Imported preset %s", newID))
		return saved, map[string]any{"id": newID, "preset": imported}, nil

	case "export":
		targetID := normID
		if targetID == "" {
			targetID = cfg.Presets.Active
		}
		entry, ok := cfg.Presets.Saved[targetID]
		if !ok {
			return config.Config{}, nil, fmt.Errorf("preset not found: %q", targetID)
		}
		return cfg, map[string]any{"id": targetID, "preset": entry}, nil

	default:
		return config.Config{}, nil, fmt.Errorf("unsupported preset operation: %q", op)
	}
}

func deepCopyAny(v any) any {
	switch val := v.(type) {
	case map[string]any:
		out := make(map[string]any, len(val))
		for k, item := range val {
			out[k] = deepCopyAny(item)
		}
		return out
	case []map[string]any:
		out := make([]map[string]any, len(val))
		for i, item := range val {
			out[i] = cloneMapAny(item)
		}
		return out
	case []any:
		out := make([]any, len(val))
		for i, item := range val {
			out[i] = deepCopyAny(item)
		}
		return out
	default:
		return val
	}
}

func cloneMapAny(src map[string]any) map[string]any {
	if src == nil {
		return nil
	}
	out := make(map[string]any, len(src))
	for k, v := range src {
		out[k] = deepCopyAny(v)
	}
	return out
}

func cloneSliceMapAny(src []map[string]any) []map[string]any {
	if len(src) == 0 {
		return []map[string]any{}
	}
	out := make([]map[string]any, len(src))
	for i, item := range src {
		out[i] = cloneMapAny(item)
	}
	return out
}

func cloneMapJSON(src map[string]any) map[string]any {
	if src == nil {
		return nil
	}
	b, err := json.Marshal(src)
	if err != nil {
		return nil
	}
	var dst map[string]any
	if err := json.Unmarshal(b, &dst); err != nil {
		return nil
	}
	return dst
}

// Status returns a consistent point-in-time snapshot for /api/status and /ws/ui.
func (h *Hub) Status() StatusSnapshot {
	inStats := h.inputCtrl.Stats()
	authStatus := h.AuthStatus()

	h.mu.RLock()
	cfgSnapshot := h.cfg.Clone()
	dets := make([]Detection, len(h.detections))
	copy(dets, h.detections)
	logs := make([]LogEntry, len(h.logs))
	copy(logs, h.logs)
	loadedModels := make([]string, len(h.loadedModels))
	copy(loadedModels, h.loadedModels)
	hotkeyConflicts := make([]string, len(h.hotkeyConflicts))
	copy(hotkeyConflicts, h.hotkeyConflicts)
	gameplay := cloneMapAny(h.gameplay)
	visionHealth := cloneMapAny(h.visionHealth)
	previewFrame := h.previewFrame
	models := cloneSliceMapAny(h.models)
	updateStatus := cloneMapAny(h.updateStatus)
	var wikiCopy *wikisync.Report
	if h.wikiReport != nil {
		cp := cloneWikiReport(*h.wikiReport)
		wikiCopy = &cp
	}
	diagIn := diagnostics.Input{
		Config:           cfgSnapshot.Clone(),
		ConfigPath:       h.configPath,
		VisionConnected:  h.visionConnected,
		VisionBackend:    h.visionBackend,
		VisionFPS:        h.visionFPS,
		ONNXLoaded:       h.onnxLoaded,
		LoadedModels:     append([]string(nil), h.loadedModels...),
		OverlayActive:    h.overlayActive,
		EmergencyStopped: h.emergencyStopped,
		ShiftLockStuck:   h.shiftLockStuck,
		VisionHealth:     cloneMapAny(h.visionHealth),
		Window:           h.lastWindow,
		AuthStatus:       authStatus,
	}
	snap := StatusSnapshot{
		App:              cfgSnapshot.App.Name,
		Version:          cfgSnapshot.App.Version,
		Credits:          cfgSnapshot.App.Credits,
		State:            h.state,
		StateReason:      h.stateReason,
		EmergencyStopped: h.emergencyStopped,
		AlwaysOnTop:      cfgSnapshot.App.AlwaysOnTop,
		VisionConnected:  h.visionConnected,
		VisionBackend:    h.visionBackend,
		VisionFPS:        h.visionFPS,
		InferenceMs:      h.inferenceMs,
		FrameSeq:         h.frameSeq,
		OverlayActive:    h.overlayActive,
		ONNXLoaded:       h.onnxLoaded,
		LoadedModels:     loadedModels,
		OpenCVVersion:    h.openCVVersion,
		Gameplay:         gameplay,
		VisionHealth:     visionHealth,
		PreviewFrame:     previewFrame,
		Models:           models,
		UpdateStatus:     updateStatus,
		WikiSync:         wikiCopy,
		AuthStatus:       authStatus,
		HotkeyConflicts:  hotkeyConflicts,
		Window:           h.lastWindow,
		Input:            inStats,
		Detections:       dets,
		Logs:             logs,
		ConfigPath:       h.configPath,
	}
	h.mu.RUnlock()
	h.remoteMu.Lock()
	snap.RemoteDash = h.remoteDashStatusLocked(cfgSnapshot, authStatus.Configured)
	h.remoteMu.Unlock()
	snap.Diagnostics = diagnostics.Evaluate(diagIn)
	if snap.Detections == nil {
		snap.Detections = []Detection{}
	}
	if snap.Logs == nil {
		snap.Logs = []LogEntry{}
	}
	if snap.LoadedModels == nil {
		snap.LoadedModels = []string{}
	}
	if snap.Models == nil {
		snap.Models = []map[string]any{}
	}
	return snap
}

// RunMonitor periodically updates window focus checks and pushes throttled /ws/ui status snapshots.
func (h *Hub) RunMonitor(ctx context.Context) {
	uiTicker := time.NewTicker(uiBroadcastInt)
	defer uiTicker.Stop()

	winEvery := time.Second
	if runtime.GOOS == "windows" {
		winEvery = 500 * time.Millisecond
	}
	winTicker := time.NewTicker(winEvery)
	defer winTicker.Stop()

	for {
		select {
		case <-ctx.Done():
			return
		case <-winTicker.C:
			h.checkLiveWindowFocus()
		case <-uiTicker.C:
			h.clientsMu.RLock()
			hasUI := len(h.uiClients) > 0 || len(h.nativeUISubs) > 0
			h.clientsMu.RUnlock()
			if hasUI {
				h.pushUIStatus()
			}
		}
	}
}

func (h *Hub) checkLiveWindowFocus() {
	h.mu.RLock()
	override := h.focusOverride
	cfg := h.cfg.Clone()
	state := h.state
	estop := h.emergencyStopped
	armed := h.armedFocusLaunch
	locate := h.locateFn
	h.mu.RUnlock()

	if override != nil {
		return
	}
	win := locate(cfg.Safety.RobloxWindowTitles, cfg.Safety.RobloxProcessNames)
	win.NormalizeDPI()

	updateRect := false
	h.mu.Lock()
	// Keep cached synthetic window dimensions if live host has no Roblox window.
	if win.Found || runtime.GOOS == "windows" {
		h.lastWindow = win
		updateRect = true
	}
	h.mu.Unlock()
	if updateRect {
		h.inputCtrl.UpdateWindowRect(win.ClientX, win.ClientY, win.ClientW, win.ClientH, win.IsFocused)
	}

	if runtime.GOOS == "windows" && strings.EqualFold(cfg.Vision.CaptureSource, "roblox") && cfg.Safety.PauseOnFocusLoss {
		if state == StateRunning && !win.IsFocused {
			h.mu.Lock()
			h.state = StatePausedFocusLoss
			h.stateReason = "Auto-paused: Roblox window lost focus"
			h.mu.Unlock()

			h.inputCtrl.SetState(StatePausedFocusLoss, estop)
			_ = h.inputCtrl.ReleaseAll()
			h.AddLog("warn", "Auto-paused: Roblox window lost focus; all inputs released")
			h.broadcastStateUpdate(StatePausedFocusLoss, estop, win)
			h.pushUIStatus()
		} else if state == StatePausedFocusLoss && win.IsFocused && !estop && (cfg.Safety.AutoResumeOnFocus || armed) {
			h.mu.Lock()
			h.armedFocusLaunch = false
			h.mu.Unlock()
			h.StartOrResume()
		}
	}
}

const shutdownFlushTimeout = 500 * time.Millisecond

// BroadcastShutdown asks connected vision workers to exit cleanly, flushing directly
// and waiting briefly for clean disconnect so callers do not tear down the socket first.
func (h *Hub) BroadcastShutdown() {
	data, err := json.Marshal(map[string]any{"type": "shutdown"})
	if err != nil {
		return
	}
	h.clientsMu.RLock()
	clients := make([]*visionClient, 0, len(h.visionClients))
	for vc := range h.visionClients {
		clients = append(clients, vc)
	}
	h.clientsMu.RUnlock()
	if len(clients) == 0 {
		return
	}

	ctx, cancel := context.WithTimeout(context.Background(), shutdownFlushTimeout)
	defer cancel()

	var wg sync.WaitGroup
	done := make(chan struct{})
	for _, vc := range clients {
		wg.Add(1)
		go func(c *visionClient) {
			defer wg.Done()
			if err := c.send(data); err != nil {
				return
			}
			if c.closedCh != nil {
				select {
				case <-c.closedCh:
				case <-ctx.Done():
				}
			}
		}(vc)
	}
	go func() {
		wg.Wait()
		close(done)
	}()

	select {
	case <-done:
	case <-ctx.Done():
	}
}

func (h *Hub) broadcastStateUpdate(state string, estop bool, win window.WindowInfo) {
	h.broadcastVision(map[string]any{
		"type":              "state_update",
		"state":             state,
		"emergency_stopped": estop,
		"window":            win,
	})
}

func (h *Hub) broadcastVision(msg any) {
	data, err := json.Marshal(msg)
	if err != nil {
		return
	}
	h.clientsMu.RLock()
	for vc := range h.visionClients {
		select {
		case vc.sendCh <- data:
		default:
			// Drop oldest queued message to keep latest control/config event.
			select {
			case <-vc.sendCh:
			default:
			}
			select {
			case vc.sendCh <- data:
			default:
			}
		}
	}
	h.clientsMu.RUnlock()
}

// SubscribeNativeUI streams throttled status snapshots to a native desktop UI callback
// using a size-1 drop-stale channel so a slow UI never stalls input or vision loops.
func (h *Hub) SubscribeNativeUI(ctx context.Context, onStatus func(StatusSnapshot)) {
	if onStatus == nil {
		return
	}
	sub := &nativeUISub{
		ch: make(chan StatusSnapshot, uiChannelCap),
	}
	h.clientsMu.Lock()
	h.nativeUISubs[sub] = struct{}{}
	h.clientsMu.Unlock()

	defer func() {
		h.clientsMu.Lock()
		delete(h.nativeUISubs, sub)
		h.clientsMu.Unlock()
	}()

	// Queue an immediate initial snapshot non-blockingly.
	select {
	case sub.ch <- h.Status():
	default:
	}

	var lastPreview string
	for {
		select {
		case <-ctx.Done():
			return
		case snap := <-sub.ch:
			if snap.PreviewFrame != "" {
				if snap.PreviewFrame == lastPreview {
					snap.PreviewFrame = ""
				} else {
					lastPreview = snap.PreviewFrame
				}
			}
			onStatus(snap)
		}
	}
}

func (h *Hub) pushUIStatus() {
	h.clientsMu.RLock()
	hasWS := len(h.uiClients) > 0
	hasNative := len(h.nativeUISubs) > 0
	h.clientsMu.RUnlock()
	if !hasWS && !hasNative {
		return
	}

	snap := h.Status()
	var data []byte
	if hasWS {
		msg := map[string]any{
			"type": "status",
			"data": snap,
		}
		if encoded, err := json.Marshal(msg); err == nil {
			data = encoded
		}
	}

	h.clientsMu.RLock()
	if data != nil {
		for uc := range h.uiClients {
			// Non-blocking size-1 channel: drop stale snapshot if browser is slow.
			select {
			case uc.sendCh <- data:
			default:
				select {
				case <-uc.sendCh:
				default:
				}
				select {
				case uc.sendCh <- data:
				default:
				}
			}
		}
	}
	for sub := range h.nativeUISubs {
		// Non-blocking size-1 channel: drop stale snapshot if native UI is slow.
		select {
		case sub.ch <- snap:
		default:
			select {
			case <-sub.ch:
			default:
			}
			select {
			case sub.ch <- snap:
			default:
			}
		}
	}
	h.clientsMu.RUnlock()
}

func (h *Hub) registerVisionClient(writeLine func([]byte) error, label string) (*visionClient, []byte) {
	vc := &visionClient{
		writeLine: writeLine,
		sendCh:    make(chan []byte, visionChanCap),
		closedCh:  make(chan struct{}),
	}
	h.clientsMu.Lock()
	h.visionClients[vc] = struct{}{}
	h.clientsMu.Unlock()

	h.mu.Lock()
	h.visionConnected = true
	cfg := h.cfg.Clone()
	state := h.state
	estop := h.emergencyStopped
	win := h.lastWindow
	h.mu.Unlock()
	h.AddLog("info", fmt.Sprintf("Vision worker connected on %s", label))

	initData, _ := json.Marshal(map[string]any{
		"type":              "config_update",
		"config":            cfg,
		"state":             state,
		"emergency_stopped": estop,
		"window":            win,
	})
	return vc, initData
}

func (h *Hub) unregisterVisionClient(vc *visionClient) int {
	h.clientsMu.Lock()
	if _, ok := h.visionClients[vc]; ok {
		delete(h.visionClients, vc)
		if vc.closedCh != nil {
			close(vc.closedCh)
		}
	}
	remaining := len(h.visionClients)
	h.clientsMu.Unlock()
	return remaining
}

func (h *Hub) finalizeVisionDisconnect(remaining int, label string) {
	h.mu.Lock()
	if remaining == 0 {
		h.visionConnected = false
	}
	h.mu.Unlock()
	h.AddLog("info", fmt.Sprintf("Vision worker disconnected from %s", label))
	h.pushUIStatus()
}

// ServeVisionWS manages one Python /ws/vision WebSocket connection until disconnect.
func (h *Hub) ServeVisionWS(conn *ws.Conn) {
	vc, initData := h.registerVisionClient(conn.WriteText, "/ws/vision")

	done := make(chan struct{})
	go func() {
		defer close(done)
		for payload := range vc.sendCh {
			if err := vc.send(payload); err != nil {
				return
			}
		}
	}()

	// Send initial config + state immediately upon connection.
	if len(initData) > 0 {
		select {
		case vc.sendCh <- initData:
		default:
		}
	}
	h.pushUIStatus()

	defer func() {
		remaining := h.unregisterVisionClient(vc)
		close(vc.sendCh)
		<-done
		_ = conn.Close(ws.CloseNormal, "bye")
		h.finalizeVisionDisconnect(remaining, "/ws/vision")
	}()

	for {
		op, payload, err := conn.ReadMessage()
		if err != nil {
			return
		}
		if op != ws.OpText {
			continue
		}
		h.handleVisionMessage(payload)
	}
}

// ServeVisionPipe manages one anonymous OS pipe (NDJSON over stdin/stdout) vision worker session.
func (h *Hub) ServeVisionPipe(r io.Reader, w io.WriteCloser) {
	var closeOnce sync.Once
	closeWriter := func() {
		if w != nil {
			closeOnce.Do(func() {
				_ = w.Close()
			})
		}
	}
	if r == nil {
		h.AddLog("warn", "Vision pipe started with nil reader")
		closeWriter()
		return
	}

	writeLine := func(payload []byte) error {
		if w == nil {
			return io.ErrClosedPipe
		}
		line := make([]byte, len(payload)+1)
		copy(line, payload)
		line[len(payload)] = '\n'
		n, err := w.Write(line)
		if err != nil {
			return err
		}
		if n != len(line) {
			return io.ErrShortWrite
		}
		return nil
	}

	vc, initData := h.registerVisionClient(writeLine, "stdio pipe")

	done := make(chan struct{})
	go func() {
		defer close(done)
		for payload := range vc.sendCh {
			if err := vc.send(payload); err != nil {
				return
			}
		}
	}()

	if len(initData) > 0 {
		select {
		case vc.sendCh <- initData:
		default:
		}
	}
	h.pushUIStatus()

	defer func() {
		remaining := h.unregisterVisionClient(vc)
		close(vc.sendCh)
		select {
		case <-done:
		case <-time.After(250 * time.Millisecond):
			closeWriter()
			<-done
		}
		closeWriter()
		h.finalizeVisionDisconnect(remaining, "stdio pipe")
	}()

	sc := bufio.NewScanner(r)
	sc.Buffer(make([]byte, pipeScannerInitBuf), pipeScannerMaxBuf)
	for sc.Scan() {
		line := bytes.TrimSpace(sc.Bytes())
		if len(line) == 0 {
			continue
		}
		h.handleVisionMessage(line)
	}
	if err := sc.Err(); err != nil {
		h.AddLog("warn", fmt.Sprintf("Vision pipe read error: %v", err))
	}
}

type visionEnvelope struct {
	Type             string             `json:"type"`
	Version          string             `json:"version"`
	Backend          string             `json:"backend"`
	ONNXLoaded       bool               `json:"onnx_loaded"`
	LoadedModels     []string           `json:"loaded_models"`
	OpenCVVersion    string             `json:"opencv_version"`
	OverlaySupported bool               `json:"overlay_supported"`
	Seq              uint64             `json:"seq"`
	FPS              float64            `json:"fps"`
	InferenceMs      float64            `json:"inference_ms"`
	OverlayActive    bool               `json:"overlay_active"`
	Window           *window.WindowInfo `json:"window"`
	Objects          []Detection        `json:"objects"`
	Gameplay         map[string]any     `json:"gameplay"`
	VisionHealth     map[string]any     `json:"vision_health"`
	PreviewFrame     string             `json:"preview_frame"`
	AIGuidance       *input.AIGuidance  `json:"ai_guidance"`
	Models           []map[string]any   `json:"models"`
	VisionLogs       []string           `json:"vision_logs"`
}

func sanitizePreviewFrame(raw string) string {
	trimmed := strings.TrimSpace(raw)
	if trimmed == "" || len(trimmed) > maxPreviewFrameLen {
		return ""
	}
	if !strings.HasPrefix(trimmed, previewFrameDataURI) {
		return ""
	}
	return trimmed
}

func (h *Hub) handleVisionMessage(payload []byte) {
	var env visionEnvelope
	if err := json.Unmarshal(payload, &env); err != nil {
		return
	}

	switch env.Type {
	case "vision_hello":
		h.mu.Lock()
		h.visionConnected = true
		if env.Backend != "" {
			h.visionBackend = env.Backend
		}
		h.onnxLoaded = env.ONNXLoaded
		h.loadedModels = append([]string(nil), env.LoadedModels...)
		h.openCVVersion = env.OpenCVVersion
		h.overlaySupported = env.OverlaySupported
		if env.Models != nil {
			h.models = cloneSliceMapAny(env.Models)
		}
		if env.Gameplay != nil {
			gp := cloneMapAny(env.Gameplay)
			delete(gp, "preview_frame")
			h.gameplay = gp
		}
		if env.VisionHealth != nil {
			h.visionHealth = cloneMapAny(env.VisionHealth)
			if stuck, ok := env.VisionHealth["shift_lock_stuck"].(bool); ok {
				h.shiftLockStuck = stuck
			}
		}
		h.mu.Unlock()
		h.AddLog("info", fmt.Sprintf("Vision hello: backend=%s onnx=%v cv=%s", env.Backend, env.ONNXLoaded, env.OpenCVVersion))
		h.pushUIStatus()

	case "detections":
		h.mu.Lock()
		h.visionConnected = true
		if env.Backend != "" {
			h.visionBackend = env.Backend
		}
		h.visionFPS = env.FPS
		h.inferenceMs = env.InferenceMs
		h.frameSeq = env.Seq
		h.overlayActive = env.OverlayActive
		var rectWin *window.WindowInfo
		if env.Window != nil && env.Window.Found {
			w := *env.Window
			w.NormalizeDPI()
			if h.focusOverride != nil {
				w.IsFocused = *h.focusOverride
			}
			h.lastWindow = w
			rectWin = &w
		}
		if env.Objects != nil {
			h.detections = env.Objects
		} else {
			h.detections = []Detection{}
		}
		rawPreview := env.PreviewFrame
		if rawPreview == "" && env.Gameplay != nil {
			if nestedPreview, ok := env.Gameplay["preview_frame"].(string); ok {
				rawPreview = nestedPreview
			}
		}
		if env.Gameplay != nil {
			gp := cloneMapAny(env.Gameplay)
			delete(gp, "preview_frame")
			h.gameplay = gp
		}
		var vh map[string]any
		if env.VisionHealth != nil {
			vh = env.VisionHealth
		} else if env.Gameplay != nil {
			if nested, ok := env.Gameplay["vision_health"].(map[string]any); ok {
				vh = nested
			}
		}
		if vh != nil {
			h.visionHealth = cloneMapAny(vh)
			if stuck, ok := vh["shift_lock_stuck"].(bool); ok {
				h.shiftLockStuck = stuck
			}
			if onnxOK, ok := vh["onnx_loaded"].(bool); ok {
				h.onnxLoaded = onnxOK
			}
		}
		if safePreview := sanitizePreviewFrame(rawPreview); safePreview != "" {
			h.previewFrame = safePreview
		}
		if env.Models != nil {
			h.models = cloneSliceMapAny(env.Models)
		}
		priorities := append([]string(nil), h.cfg.Automation.TargetPriority...)
		now := time.Now()
		shouldPushUI := now.Sub(h.lastDetUIPush) >= detUIThrottleInt
		if shouldPushUI {
			h.lastDetUIPush = now
		}
		h.mu.Unlock()

		if rectWin != nil {
			h.inputCtrl.UpdateWindowRect(rectWin.ClientX, rectWin.ClientY, rectWin.ClientW, rectWin.ClientH, rectWin.IsFocused)
		}
		if env.AIGuidance != nil {
			h.inputCtrl.EnqueueAIGuidance(*env.AIGuidance)
		}
		best := pickPriorityTarget(env.Objects, priorities)
		if best != nil {
			h.inputCtrl.EnqueueTarget(&input.DetectionRef{
				Label:      best.Label,
				Confidence: best.Confidence,
				NX:         best.NX,
				NY:         best.NY,
				NW:         best.NW,
				NH:         best.NH,
				Region:     best.Region,
			})
		}
		if shouldPushUI {
			h.pushUIStatus()
		}
		if len(env.VisionLogs) > 0 {
			limit := len(env.VisionLogs)
			if limit > 4 {
				limit = 4
			}
			for _, msg := range env.VisionLogs[:limit] {
				if trimmed := strings.TrimSpace(msg); trimmed != "" {
					h.AddLog("warn", trimmed)
				}
			}
		}
	}
}

func pickPriorityTarget(objects []Detection, priorities []string) *Detection {
	if len(objects) == 0 {
		return nil
	}
	rank := make(map[string]int, len(priorities))
	for i, lbl := range priorities {
		rank[strings.ToLower(strings.TrimSpace(lbl))] = i
	}
	var best *Detection
	bestRank := len(priorities) + 100
	for i := range objects {
		obj := &objects[i]
		r, ok := rank[strings.ToLower(strings.TrimSpace(obj.Label))]
		if !ok {
			r = len(priorities) + 10
		}
		if best == nil || r < bestRank || (r == bestRank && obj.Confidence > best.Confidence) {
			best = obj
			bestRank = r
		}
	}
	return best
}

// ServeUIWS manages one browser /ws/ui WebSocket connection with non-blocking size-1 fanout.
func (h *Hub) ServeUIWS(conn *ws.Conn) {
	uc := &uiClient{
		conn:   conn,
		sendCh: make(chan []byte, uiChannelCap),
	}
	h.clientsMu.Lock()
	h.uiClients[uc] = struct{}{}
	h.clientsMu.Unlock()

	done := make(chan struct{})
	go func() {
		defer close(done)
		for payload := range uc.sendCh {
			if err := conn.WriteText(payload); err != nil {
				return
			}
		}
	}()

	// Push immediate status snapshot on connect.
	h.pushUIStatus()

	defer func() {
		h.clientsMu.Lock()
		delete(h.uiClients, uc)
		h.clientsMu.Unlock()
		close(uc.sendCh)
		<-done
		_ = conn.Close(ws.CloseNormal, "bye")
	}()

	for {
		op, payload, err := conn.ReadMessage()
		if err != nil {
			return
		}
		if op != ws.OpText {
			continue
		}
		var cmd struct {
			Type string `json:"type"`
		}
		if err := json.Unmarshal(payload, &cmd); err != nil {
			continue
		}
		switch cmd.Type {
		case "emergency_stop":
			h.EmergencyStop("Emergency stop triggered from UI WebSocket")
		case "toggle_pause":
			h.TogglePause()
		}
	}
}
