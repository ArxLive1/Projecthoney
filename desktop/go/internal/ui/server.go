// Projecthoney Desktop - Embedded Web UI HTTP & WebSocket Server
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"encoding/json"
	"errors"
	"io"
	"io/fs"
	"mime"
	"net/http"
	"net/url"
	"path"
	"strings"
	"time"

	"github.com/ArxLive1/Projecthoney/desktop/go/internal/config"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/diagnostics"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/ipc"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/updater"
	"github.com/ArxLive1/Projecthoney/desktop/go/internal/ws"
)

const (
	maxJSONBodyBytes            = 1 << 20  // 1 MiB
	maxUIBackgroundRequestBytes = 12 << 20 // 12 MiB
	maxUISpritesRequestBytes    = 4 << 20  // 4 MiB
)

const fallbackIndexHTML = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="color-scheme" content="light dark">
<title>Projecthoney Desktop — ARX</title>
</head>
<body>
<h1>Projecthoney Desktop</h1>
<p>Created &amp; Credited to ARX — API active (static UI assets not injected).</p>
</body>
</html>
`

// Server serves the static dashboard FS and all REST/WebSocket control endpoints.
type Server struct {
	hub     *ipc.Hub
	webFS   fs.FS
	mux     *http.ServeMux
	updater *updater.Client
}

// NewServer constructs the Projecthoney Desktop HTTP/WS handler.
// When webFS is nil, a minimal inline HTML fallback is served for GET /.
func NewServer(hub *ipc.Hub, webFS fs.FS) *Server {
	s := &Server{
		hub:     hub,
		webFS:   webFS,
		mux:     http.NewServeMux(),
		updater: updater.NewClient(updater.DefaultBaseURL),
	}
	s.registerRoutes()
	return s
}

// SetUpdaterBaseURL overrides the GitHub Releases API base URL (used by unit tests).
func (s *Server) SetUpdaterBaseURL(baseURL string) {
	s.updater = updater.NewClient(baseURL)
}

// Handler returns the root http.Handler.
func (s *Server) Handler() http.Handler {
	return s.mux
}

func (s *Server) registerRoutes() {
	s.mux.HandleFunc("GET /api/status", s.handleStatus)
	s.mux.HandleFunc("GET /api/config", s.handleGetConfig)
	s.mux.HandleFunc("POST /api/config", s.handlePostConfig)
	s.mux.HandleFunc("POST /api/config/reset", s.handleResetConfig)
	s.mux.HandleFunc("POST /api/control", s.handleControl)
	s.mux.HandleFunc("POST /api/emergency-stop", s.handleEmergencyStop)
	s.mux.HandleFunc("GET /api/window/locate", s.handleLocateWindow)
	s.mux.HandleFunc("GET /api/presets", s.handleGetPresets)
	s.mux.HandleFunc("POST /api/presets", s.handlePostPresets)
	s.mux.HandleFunc("POST /api/gameplay/action", s.handleGameplayAction)
	s.mux.HandleFunc("GET /api/updates/check", s.handleCheckUpdates)
	s.mux.HandleFunc("POST /api/updates/check", s.handleCheckUpdates)
	s.mux.HandleFunc("POST /api/updates/stage", s.handleStageUpdate)
	s.mux.HandleFunc("POST /api/updates/apply", s.handleApplyUpdate)
	s.mux.HandleFunc("POST /api/updates/rollback", s.handleRollbackUpdate)
	s.mux.HandleFunc("GET /api/wikisync/status", s.handleWikiSyncStatus)
	s.mux.HandleFunc("POST /api/wikisync/sync", s.handleWikiSyncRun)
	s.mux.HandleFunc("GET /api/ui/background", s.handleGetUIBackground)
	s.mux.HandleFunc("POST /api/ui/background", s.handleSetUIBackground)
	s.mux.HandleFunc("GET /api/ui/background/raw", s.handleGetUIBackgroundRaw)
	s.mux.HandleFunc("GET /api/ui/sprites", s.handleGetUISprites)
	s.mux.HandleFunc("POST /api/ui/sprites", s.handleSetUISprites)
	s.mux.HandleFunc("POST /api/ui/open-url", s.handleOpenURL)
	s.mux.HandleFunc("GET /api/remote/status", s.handleRemoteStatus)
	s.mux.HandleFunc("POST /api/remote/toggle", s.handleRemoteToggle)
	s.mux.HandleFunc("GET /api/diagnostics/run", s.handleDiagnosticsRun)
	s.mux.HandleFunc("POST /api/diagnostics/run", s.handleDiagnosticsRun)
	s.mux.HandleFunc("POST /api/diagnostics/autofix", s.handleDiagnosticsAutoFix)
	s.mux.HandleFunc("GET /api/diagnostics/bundle", s.handleDiagnosticsBundle)
	s.mux.HandleFunc("POST /api/diagnostics/decode", s.handleDiagnosticsDecode)
	s.mux.HandleFunc("GET /api/auth/status", s.handleAuthStatus)
	s.mux.HandleFunc("POST /api/auth/setup", s.handleAuthSetup)
	s.mux.HandleFunc("POST /api/auth/login", s.handleAuthLogin)
	s.mux.HandleFunc("POST /api/auth/lock", s.handleAuthLock)
	s.mux.HandleFunc("POST /api/auth/toggle-startup-lock", s.handleAuthToggleStartupLock)
	s.mux.HandleFunc("POST /api/auth/reset-local", s.handleAuthResetLocal)

	s.mux.HandleFunc("GET /ws/vision", s.handleVisionWS)
	s.mux.HandleFunc("GET /ws/ui", s.handleUIWS)

	s.mux.HandleFunc("GET /", s.handleStatic)
}

func (s *Server) requireUnlocked(w http.ResponseWriter) bool {
	if s.hub.IsAuthLocked() {
		writeJSON(w, http.StatusLocked, map[string]any{
			"ok":     false,
			"locked": true,
			"error":  "App is locked. Enter your local password to unlock.",
		})
		return false
	}
	return true
}

func writeJSON(w http.ResponseWriter, status int, payload any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(payload)
}

func writeError(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]any{"ok": false, "error": msg})
}

func (s *Server) handleStatus(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, s.hub.Status())
}

func (s *Server) handleGetConfig(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, s.hub.Config())
}

func (s *Server) handlePostConfig(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, maxJSONBodyBytes)
	body, err := io.ReadAll(r.Body)
	if err != nil {
		writeError(w, http.StatusBadRequest, "failed to read config body")
		return
	}
	parsed, err := config.ParseJSON(body)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	saved, err := s.hub.UpdateConfig(parsed)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":     true,
		"config": saved,
	})
}

func (s *Server) handleResetConfig(w http.ResponseWriter, _ *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	saved, err := s.hub.ResetConfig()
	if err != nil {
		writeError(w, http.StatusInternalServerError, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":     true,
		"config": saved,
	})
}

type controlRequest struct {
	Action         string `json:"action"`
	OverlayEnabled *bool  `json:"overlay_enabled"`
	AlwaysOnTop    *bool  `json:"always_on_top"`
	Focused        *bool  `json:"focused"`
}

func (s *Server) handleControl(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, maxJSONBodyBytes)
	var req controlRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid control JSON")
		return
	}

	action := strings.ToLower(strings.TrimSpace(req.Action))
	if action != "shutdown" && !s.requireUnlocked(w) {
		return
	}

	switch action {
	case "start", "resume", "relaunch":
		st := s.hub.StartOrResume()
		writeJSON(w, http.StatusOK, map[string]any{"ok": true, "state": st.State, "status": st})
	case "pause":
		st := s.hub.Pause("Paused via API")
		writeJSON(w, http.StatusOK, map[string]any{"ok": true, "state": st.State, "status": st})
	case "toggle_pause":
		st := s.hub.TogglePause()
		writeJSON(w, http.StatusOK, map[string]any{"ok": true, "state": st.State, "status": st})
	case "set_overlay":
		if req.OverlayEnabled == nil {
			writeError(w, http.StatusBadRequest, "overlay_enabled is required for set_overlay")
			return
		}
		st := s.hub.SetOverlay(*req.OverlayEnabled)
		writeJSON(w, http.StatusOK, map[string]any{"ok": true, "overlay_active": st.OverlayActive, "status": st})
	case "set_always_on_top":
		if req.AlwaysOnTop == nil {
			writeError(w, http.StatusBadRequest, "always_on_top is required for set_always_on_top")
			return
		}
		st := s.hub.SetAlwaysOnTop(*req.AlwaysOnTop)
		writeJSON(w, http.StatusOK, map[string]any{"ok": true, "always_on_top": st.AlwaysOnTop, "status": st})
	case "simulate_focus":
		if req.Focused == nil {
			writeError(w, http.StatusBadRequest, "focused is required for simulate_focus")
			return
		}
		st := s.hub.SimulateFocus(*req.Focused)
		writeJSON(w, http.StatusOK, map[string]any{"ok": true, "state": st.State, "focused": st.Window.IsFocused, "status": st})
	case "shutdown":
		writeJSON(w, http.StatusOK, map[string]any{"ok": true, "state": "shutting_down"})
		if f, ok := w.(http.Flusher); ok {
			f.Flush()
		}
		go func() {
			time.Sleep(50 * time.Millisecond)
			s.hub.RequestShutdown()
		}()
	default:
		writeError(w, http.StatusBadRequest, "unsupported control action")
	}
}

func (s *Server) handleEmergencyStop(w http.ResponseWriter, r *http.Request) {
	reason := "Emergency stop triggered via API (F3)"
	if r.Body != nil && r.ContentLength != 0 {
		var body struct {
			Reason string `json:"reason"`
		}
		if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 4096)).Decode(&body); err == nil && strings.TrimSpace(body.Reason) != "" {
			reason = body.Reason
		}
	}
	s.hub.EmergencyStop(reason)
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":    true,
		"state": ipc.StateEmergencyStopped,
	})
}

func (s *Server) handleLocateWindow(w http.ResponseWriter, _ *http.Request) {
	win := s.hub.LocateWindow()
	writeJSON(w, http.StatusOK, win)
}

func (s *Server) handleGetPresets(w http.ResponseWriter, _ *http.Request) {
	cfg := s.hub.Config()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":          true,
		"active":      cfg.Presets.Active,
		"builtin_ids": config.BuiltinPresetIDs(),
		"saved":       cfg.Presets.Saved,
	})
}

type presetRequest struct {
	Op         string              `json:"op"`
	Action     string              `json:"action"`
	ID         string              `json:"id"`
	TargetName string              `json:"target_name"`
	Name       string              `json:"name"`
	Preset     *config.PresetEntry `json:"preset"`
}

func (s *Server) handlePostPresets(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, maxJSONBodyBytes)
	var req presetRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid preset JSON")
		return
	}
	op := strings.TrimSpace(req.Op)
	if op == "" {
		op = strings.TrimSpace(req.Action)
	}
	if op == "" {
		writeError(w, http.StatusBadRequest, "preset op is required")
		return
	}
	targetName := strings.TrimSpace(req.TargetName)
	if targetName == "" {
		targetName = strings.TrimSpace(req.Name)
	}
	saved, res, err := s.hub.ManagePreset(op, req.ID, targetName, req.Preset)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":          true,
		"op":          strings.ToLower(op),
		"result":      res,
		"active":      saved.Presets.Active,
		"builtin_ids": config.BuiltinPresetIDs(),
		"presets":     saved.Presets,
		"config":      saved,
	})
}

type gameplayActionRequest struct {
	Action  string         `json:"action"`
	Payload map[string]any `json:"payload"`
}

func (s *Server) handleGameplayAction(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, maxJSONBodyBytes)
	var req gameplayActionRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid gameplay action JSON")
		return
	}
	action := strings.TrimSpace(req.Action)
	if action == "" {
		writeError(w, http.StatusBadRequest, "action is required")
		return
	}
	st := s.hub.DispatchGameplayAction(action, req.Payload)
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":     true,
		"action": action,
		"status": st,
	})
}

func (s *Server) handleDiagnosticsRun(w http.ResponseWriter, _ *http.Request) {
	report := s.hub.Diagnostics()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":                    true,
		"diagnostics":           report,
		"overall_status":        report.OverallStatus,
		"score_passed":          report.ScorePassed,
		"total_checks":          report.TotalChecks,
		"summary_plain_english": report.SummaryPlainEnglish,
		"fixable_count":         report.FixableCount,
		"checks":                report.Checks,
	})
}

func (s *Server) handleDiagnosticsAutoFix(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, 4096)
	var req struct {
		FixID string `json:"fix_id"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid autofix JSON")
		return
	}
	fixID := strings.TrimSpace(req.FixID)
	if fixID == "" {
		writeError(w, http.StatusBadRequest, "fix_id is required")
		return
	}
	saved, msg, clearedEstop, report, err := s.hub.ApplyDiagnosticFix(fixID)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":            true,
		"fix_id":        strings.ToLower(fixID),
		"message":       msg,
		"cleared_estop": clearedEstop,
		"config":        saved,
		"diagnostics":   report,
		"status":        s.hub.Status(),
	})
}

func (s *Server) handleDiagnosticsBundle(w http.ResponseWriter, _ *http.Request) {
	bundle, err := s.hub.TroubleshootBundle()
	if err != nil {
		writeError(w, http.StatusInternalServerError, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":               true,
		"code":             bundle.Code,
		"github_issue_url": bundle.GitHubIssueURL,
		"summary":          bundle.PlainSummary,
		"bundle":           bundle,
	})
}

func (s *Server) handleDiagnosticsDecode(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 256<<10)
	var req struct {
		Code string `json:"code"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		var maxErr *http.MaxBytesError
		if errors.As(err, &maxErr) {
			writeError(w, http.StatusBadRequest, "troubleshoot code payload too large (max 256 KiB)")
			return
		}
		writeError(w, http.StatusBadRequest, "invalid decode JSON")
		return
	}
	decoded, err := diagnostics.DecodeTroubleshootCode(req.Code)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":      true,
		"decoded": decoded,
	})
}

func (s *Server) handleAuthStatus(w http.ResponseWriter, _ *http.Request) {
	st := s.hub.AuthStatus()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":              true,
		"auth_status":     st,
		"configured":      st.Configured,
		"unlocked":        st.Unlocked,
		"username":        st.Username,
		"lock_on_startup": st.LockOnStartup,
		"updated_at":      st.UpdatedAt,
		"storage_path":    st.StoragePath,
	})
}

func (s *Server) handleAuthSetup(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 8192)
	var req struct {
		Username        string `json:"username"`
		CurrentPassword string `json:"current_password"`
		NewPassword     string `json:"new_password"`
		Password        string `json:"password"`
		LockOnStartup   bool   `json:"lock_on_startup"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid auth setup JSON")
		return
	}
	newPw := req.NewPassword
	if newPw == "" {
		newPw = req.Password
	}
	authSt, err := s.hub.AuthManager().Setup(req.Username, req.CurrentPassword, newPw, req.LockOnStartup)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	s.hub.AddLog("info", "On-device local account updated")
	s.hub.NotifyStatusChanged()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":          true,
		"auth_status": authSt,
		"status":      s.hub.Status(),
	})
}

func (s *Server) handleAuthLogin(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 8192)
	var req struct {
		Username string `json:"username"`
		Password string `json:"password"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid login JSON")
		return
	}
	authSt, err := s.hub.AuthManager().Login(req.Username, req.Password)
	if err != nil {
		writeError(w, http.StatusUnauthorized, err.Error())
		return
	}
	s.hub.AddLog("info", "Local account unlocked")
	s.hub.NotifyStatusChanged()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":          true,
		"auth_status": authSt,
		"status":      s.hub.Status(),
	})
}

func (s *Server) handleAuthLock(w http.ResponseWriter, _ *http.Request) {
	authSt := s.hub.AuthManager().Lock()
	if authSt.Configured {
		s.hub.AddLog("info", "App locked manually")
	}
	s.hub.NotifyStatusChanged()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":          true,
		"auth_status": authSt,
		"status":      s.hub.Status(),
	})
}

func (s *Server) handleAuthToggleStartupLock(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 4096)
	var req struct {
		LockOnStartup *bool `json:"lock_on_startup"`
		Enabled       *bool `json:"enabled"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid startup lock JSON")
		return
	}
	val := req.LockOnStartup
	if val == nil {
		val = req.Enabled
	}
	if val == nil {
		writeError(w, http.StatusBadRequest, "lock_on_startup is required")
		return
	}
	if s.hub.IsAuthLocked() {
		writeJSON(w, http.StatusLocked, map[string]any{
			"ok":     false,
			"locked": true,
			"error":  "Unlock with your local password before changing startup lock.",
		})
		return
	}
	authSt, err := s.hub.AuthManager().SetLockOnStartup(*val)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	s.hub.NotifyStatusChanged()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":          true,
		"auth_status": authSt,
		"status":      s.hub.Status(),
	})
}

func (s *Server) handleAuthResetLocal(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 4096)
	var req struct {
		ConfirmPhrase string `json:"confirm_phrase"`
		Confirm       string `json:"confirm"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid reset JSON")
		return
	}
	phrase := req.ConfirmPhrase
	if phrase == "" {
		phrase = req.Confirm
	}
	authSt, err := s.hub.AuthManager().ResetLocal(phrase)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	s.hub.SyncRemoteDash()
	s.hub.AddLog("warn", "On-device local account lock reset")
	s.hub.NotifyStatusChanged()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":          true,
		"auth_status": authSt,
		"status":      s.hub.Status(),
	})
}

func (s *Server) readUpdateChannel(w http.ResponseWriter, r *http.Request) (string, bool) {
	cfg := s.hub.Config()
	channel := strings.TrimSpace(r.URL.Query().Get("channel"))
	if r.Method == http.MethodPost && r.Body != nil {
		r.Body = http.MaxBytesReader(w, r.Body, 4096)
		body, err := io.ReadAll(r.Body)
		if err != nil {
			writeError(w, http.StatusBadRequest, "failed to read update request body")
			return "", false
		}
		if len(strings.TrimSpace(string(body))) > 0 {
			var req struct {
				Channel string `json:"channel"`
			}
			if err := json.Unmarshal(body, &req); err != nil {
				writeError(w, http.StatusBadRequest, "invalid update JSON")
				return "", false
			}
			if strings.TrimSpace(req.Channel) != "" {
				channel = strings.TrimSpace(req.Channel)
			}
		}
	}
	if channel == "" {
		channel = cfg.Updates.Channel
	}
	return channel, true
}

func (s *Server) handleCheckUpdates(w http.ResponseWriter, r *http.Request) {
	channel, ok := s.readUpdateChannel(w, r)
	if !ok {
		return
	}
	cfg := s.hub.Config()
	curVersion := cfg.App.Version
	if strings.TrimSpace(curVersion) == "" {
		curVersion = config.DefaultVersion
	}

	client := s.updater
	if client == nil {
		client = updater.NewClient(updater.DefaultBaseURL)
	}
	res := client.CheckUpdate(r.Context(), curVersion, channel)
	updater.PopulateLocalState(&res, s.hub.AppRootDir())
	if encoded, err := json.Marshal(res); err == nil {
		var cached map[string]any
		if json.Unmarshal(encoded, &cached) == nil {
			s.hub.SetUpdateStatus(cached)
		}
	}
	writeJSON(w, http.StatusOK, res)
}

func (s *Server) handleStageUpdate(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	channel, ok := s.readUpdateChannel(w, r)
	if !ok {
		return
	}
	cfg := s.hub.Config()
	curVersion := cfg.App.Version
	if strings.TrimSpace(curVersion) == "" {
		curVersion = config.DefaultVersion
	}
	client := s.updater
	if client == nil {
		client = updater.NewClient(updater.DefaultBaseURL)
	}
	res, err := client.StageUpdate(r.Context(), curVersion, channel, s.hub.AppRootDir())
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	s.hub.AddLog("info", res.Message)
	st := s.hub.Status().UpdateStatus
	if st == nil {
		st = map[string]any{}
	}
	st["staged_version"] = res.Version
	st["can_rollback"] = true
	st["message"] = res.Message
	st["ok"] = true
	s.hub.SetUpdateStatus(st)
	writeJSON(w, http.StatusOK, res)
}

func (s *Server) handleApplyUpdate(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	var req struct {
		Channel string `json:"channel"`
		Detach  *bool  `json:"detach"`
	}
	if r.Body != nil {
		dec := json.NewDecoder(io.LimitReader(r.Body, 64<<10))
		if err := dec.Decode(&req); err != nil && !errors.Is(err, io.EOF) {
			writeError(w, http.StatusBadRequest, "invalid JSON payload")
			return
		}
	}
	cfg := s.hub.Config()
	channel := strings.ToLower(strings.TrimSpace(req.Channel))
	if channel == "" {
		channel = strings.ToLower(strings.TrimSpace(cfg.Updates.Channel))
	}
	if channel == "" {
		channel = "alpha"
	}
	detach := true
	if req.Detach != nil {
		detach = *req.Detach
	}
	curVersion := cfg.App.Version
	if strings.TrimSpace(curVersion) == "" {
		curVersion = config.DefaultVersion
	}
	client := s.updater
	if client == nil {
		client = updater.NewClient(updater.DefaultBaseURL)
	}
	res, err := client.ApplyUpdate(r.Context(), curVersion, channel, s.hub.AppRootDir(), detach)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	s.hub.AddLog("info", res.Message)
	st := s.hub.Status().UpdateStatus
	if st == nil {
		st = map[string]any{}
	}
	st["staged_version"] = res.Version
	st["can_rollback"] = true
	st["message"] = res.Message
	st["ok"] = true
	s.hub.SetUpdateStatus(st)
	writeJSON(w, http.StatusOK, res)
	if res.ShouldExit {
		go func() {
			time.Sleep(450 * time.Millisecond)
			s.hub.BroadcastShutdown()
			s.hub.RequestShutdown()
		}()
	}
}

func (s *Server) handleRollbackUpdate(w http.ResponseWriter, _ *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	res, err := updater.RollbackUpdate(s.hub.AppRootDir())
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	s.hub.AddLog("warn", res.Message)
	s.hub.NotifyStatusChanged()
	writeJSON(w, http.StatusOK, res)
}

func (s *Server) handleWikiSyncStatus(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, s.hub.WikiSyncStatus())
}

func (s *Server) handleWikiSyncRun(w http.ResponseWriter, r *http.Request) {
	rep := s.hub.SyncWiki(r.Context())
	writeJSON(w, http.StatusOK, rep)
}

func (s *Server) handleGetUIBackground(w http.ResponseWriter, _ *http.Request) {
	mimeType, size := s.hub.UIBackgroundMeta()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":        true,
		"has_media": size > 0,
		"mime":      mimeType,
		"size":      size,
		"data_uri":  s.hub.UIBackground(),
	})
}

func (s *Server) handleSetUIBackground(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, maxUIBackgroundRequestBytes)
	var req struct {
		DataURI string `json:"data_uri"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		var maxErr *http.MaxBytesError
		if errors.As(err, &maxErr) {
			writeError(w, http.StatusBadRequest, "background payload too large (max 12 MiB)")
			return
		}
		writeError(w, http.StatusBadRequest, "invalid background JSON")
		return
	}
	if err := s.hub.SetUIBackground(req.DataURI); err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	mimeType, size := s.hub.UIBackgroundMeta()
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":        true,
		"has_media": size > 0,
		"mime":      mimeType,
		"size":      size,
		"data_uri":  s.hub.UIBackground(),
	})
}

func (s *Server) handleGetUIBackgroundRaw(w http.ResponseWriter, r *http.Request) {
	data, mimeType, err := s.hub.UIBackgroundRaw()
	if err != nil || len(data) == 0 || mimeType == "" {
		http.NotFound(w, r)
		return
	}
	w.Header().Set("Content-Type", mimeType)
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.WriteHeader(http.StatusOK)
	_, _ = w.Write(data)
}

func (s *Server) handleGetUISprites(w http.ResponseWriter, _ *http.Request) {
	sprites := s.hub.UISprites()
	if sprites == nil {
		sprites = []string{}
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":      true,
		"count":   len(sprites),
		"sprites": sprites,
	})
}

func (s *Server) handleSetUISprites(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, maxUISpritesRequestBytes)
	var req struct {
		Sprites []string `json:"sprites"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		var maxErr *http.MaxBytesError
		if errors.As(err, &maxErr) {
			writeError(w, http.StatusBadRequest, "sprites payload too large (max 4 MiB)")
			return
		}
		writeError(w, http.StatusBadRequest, "invalid sprites JSON")
		return
	}
	saved, err := s.hub.SetUISprites(req.Sprites)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	if saved == nil {
		saved = []string{}
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":      true,
		"count":   len(saved),
		"sprites": saved,
	})
}

func isAllowedExternalURL(raw string) (string, bool) {
	trimmed := strings.TrimSpace(raw)
	if trimmed == "" || strings.ContainsAny(trimmed, " \t\r\n") {
		return "", false
	}
	u, err := url.Parse(trimmed)
	if err != nil {
		return "", false
	}
	if u.Opaque != "" || !strings.EqualFold(u.Scheme, "https") || !strings.EqualFold(u.Host, "github.com") || u.User != nil {
		return "", false
	}
	if !strings.HasPrefix(u.Path, "/ArxLive1/Projecthoney/") {
		return "", false
	}
	if !strings.HasPrefix(path.Clean(u.Path), "/ArxLive1/Projecthoney/") {
		return "", false
	}
	return u.String(), true
}

func (s *Server) handleOpenURL(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, 16<<10)
	var req struct {
		URL string `json:"url"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		var maxErr *http.MaxBytesError
		if errors.As(err, &maxErr) {
			writeError(w, http.StatusBadRequest, "URL payload too large (max 16 KiB)")
			return
		}
		writeError(w, http.StatusBadRequest, "invalid open-url JSON")
		return
	}
	safeURL, ok := isAllowedExternalURL(req.URL)
	if !ok {
		writeError(w, http.StatusBadRequest, "URL is not allowlisted (must be https://github.com/ArxLive1/Projecthoney/...)")
		return
	}
	if err := OpenBrowser(safeURL); err != nil {
		writeError(w, http.StatusInternalServerError, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":  true,
		"url": safeURL,
	})
}

func (s *Server) handleRemoteStatus(w http.ResponseWriter, _ *http.Request) {
	st := s.hub.RemoteDashStatus()
	resp := map[string]any{
		"ok":          true,
		"remote_dash": st,
	}
	for k, v := range st {
		resp[k] = v
	}
	writeJSON(w, http.StatusOK, resp)
}

func (s *Server) handleRemoteToggle(w http.ResponseWriter, r *http.Request) {
	if !s.requireUnlocked(w) {
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, 4096)
	var req struct {
		Enabled  *bool  `json:"enabled"`
		BindHost string `json:"bind_host"`
		Port     int    `json:"port"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid remote dashboard JSON")
		return
	}
	if req.Enabled == nil {
		writeError(w, http.StatusBadRequest, "enabled is required")
		return
	}
	if *req.Enabled && !s.hub.AuthStatus().Configured {
		writeError(w, http.StatusBadRequest, "configure an on-device local username and password in Settings before enabling the remote dashboard")
		return
	}
	saved, st, err := s.hub.ToggleRemoteDash(*req.Enabled, req.BindHost, req.Port)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":          true,
		"remote_dash": st,
		"config":      saved,
		"status":      s.hub.Status(),
	})
}

func (s *Server) handleVisionWS(w http.ResponseWriter, r *http.Request) {
	conn, err := ws.Upgrade(w, r)
	if err != nil {
		return
	}
	s.hub.ServeVisionWS(conn)
}

func (s *Server) handleUIWS(w http.ResponseWriter, r *http.Request) {
	conn, err := ws.Upgrade(w, r)
	if err != nil {
		return
	}
	s.hub.ServeUIWS(conn)
}

func (s *Server) handleStatic(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("X-Content-Type-Options", "nosniff")
	reqPath := path.Clean("/" + r.URL.Path)
	if reqPath == "/" {
		reqPath = "/index.html"
	}
	name := strings.TrimPrefix(reqPath, "/")

	if s.webFS == nil {
		if reqPath == "/index.html" {
			w.Header().Set("Content-Type", "text/html; charset=utf-8")
			w.WriteHeader(http.StatusOK)
			_, _ = io.WriteString(w, fallbackIndexHTML)
			return
		}
		http.NotFound(w, r)
		return
	}

	data, err := fs.ReadFile(s.webFS, name)
	if err != nil {
		http.NotFound(w, r)
		return
	}
	w.Header().Set("Content-Type", detectContentType(name))
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(http.StatusOK)
	_, _ = w.Write(data)
}

func detectContentType(name string) string {
	switch strings.ToLower(path.Ext(name)) {
	case ".html":
		return "text/html; charset=utf-8"
	case ".css":
		return "text/css; charset=utf-8"
	case ".js", ".mjs":
		return "application/javascript; charset=utf-8"
	case ".json":
		return "application/json; charset=utf-8"
	case ".svg":
		return "image/svg+xml"
	case ".png":
		return "image/png"
	case ".ico":
		return "image/x-icon"
	}
	if ct := mime.TypeByExtension(path.Ext(name)); ct != "" {
		return ct
	}
	return "application/octet-stream"
}
