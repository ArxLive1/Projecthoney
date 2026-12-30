// Projecthoney Desktop - Password-Protected Remote Progress Dashboard
// MIT License - Copyright (c) 2026 ARX

package remotedash

import (
	"context"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"net/http"
	"strconv"
	"strings"
	"sync"
	"time"
)

const (
	sessionCookieName = "ph_remote_sess"
	sessionTTL        = 12 * time.Hour
	maxBodyBytes      = 8192
	maxFailedAttempts = 5
	baseBackoff       = 15 * time.Second
	maxBackoff        = 5 * time.Minute
)

// Summary is the safe read-only telemetry payload returned by GET /api/remote/summary.
type Summary struct {
	App              string     `json:"app"`
	Version          string     `json:"version"`
	Credits          string     `json:"credits"`
	State            string     `json:"state"`
	StateReason      string     `json:"state_reason"`
	EmergencyStopped bool       `json:"emergency_stopped"`
	HiveMode         string     `json:"hive_mode"`
	Field            string     `json:"field"`
	BagFillPct       float64    `json:"bag_fill_pct"`
	VisionConnected  bool       `json:"vision_connected"`
	VisionFPS        float64    `json:"vision_fps"`
	DetectionCount   int        `json:"detection_count"`
	ActiveTask       string     `json:"active_task"`
	PlantersStatus   string     `json:"planters_status"`
	BeesmasStatus    string     `json:"beesmas_status"`
	DoctorPassed     int        `json:"doctor_passed"`
	DoctorTotal      int        `json:"doctor_total"`
	DoctorStatus     string     `json:"doctor_status"`
	RecentLogs       []LogEntry `json:"recent_logs"`
	UpdatedAt        string     `json:"updated_at"`
}

// LogEntry mirrors a timestamped log row shown on the remote dashboard.
type LogEntry struct {
	TS    string `json:"ts"`
	Level string `json:"level"`
	Msg   string `json:"msg"`
}

// Status reports the listener lifecycle state of the remote dashboard server.
type Status struct {
	Running   bool   `json:"running"`
	BindHost  string `json:"bind_host"`
	Port      int    `json:"port"`
	URL       string `json:"url"`
	LastError string `json:"error,omitempty"`
}

// Options wires credential verification, summary reading, and safe controls into Server.
type Options struct {
	VerifyCredentials func(username, password string) error
	GetSummary        func() Summary
	Control           func(action string) error
}

type ipFailState struct {
	fails        int
	blockedUntil time.Time
}

// Server exposes a self-contained, password-protected remote monitoring dashboard.
type Server struct {
	verifyFn  func(username, password string) error
	summaryFn func() Summary
	controlFn func(action string) error
	hmacKey   [32]byte
	mux       *http.ServeMux

	rateMu sync.Mutex
	fails  map[string]*ipFailState

	mu       sync.Mutex
	httpSrv  *http.Server
	ln       net.Listener
	running  bool
	bindHost string
	port     int
	url      string
	lastErr  string
}

// NewServer constructs a remote dashboard server using a fresh per-process 32-byte HMAC key.
func NewServer(opts Options) *Server {
	s := &Server{
		verifyFn:  opts.VerifyCredentials,
		summaryFn: opts.GetSummary,
		controlFn: opts.Control,
		mux:       http.NewServeMux(),
		fails:     make(map[string]*ipFailState),
	}
	if _, err := rand.Read(s.hmacKey[:]); err != nil {
		// Fallback to mixed entropy is avoided; panic only if OS CSPRNG completely fails.
		panic("remotedash: failed to generate session signing key: " + err.Error())
	}
	s.registerRoutes()
	return s
}

func (s *Server) registerRoutes() {
	s.mux.HandleFunc("GET /", s.handleIndex)
	s.mux.HandleFunc("POST /api/remote/login", s.handleLogin)
	s.mux.HandleFunc("POST /api/remote/logout", s.handleLogout)
	s.mux.HandleFunc("GET /api/remote/summary", s.handleSummary)
	s.mux.HandleFunc("POST /api/remote/control", s.handleControl)
}

// Handler returns the HTTP handler for unit tests or embedding.
func (s *Server) Handler() http.Handler {
	return s.mux
}

// Start binds and serves the remote dashboard on bindHost:port (port may be 0 in tests).
func (s *Server) Start(bindHost string, port int) error {
	host := strings.TrimSpace(bindHost)
	if host == "" {
		host = "127.0.0.1"
	}
	if host != "127.0.0.1" && host != "0.0.0.0" {
		err := fmt.Errorf("bind_host must be 127.0.0.1 or 0.0.0.0, got %q", host)
		s.mu.Lock()
		s.lastErr = err.Error()
		s.mu.Unlock()
		return err
	}
	if port < 0 || port > 65535 {
		err := fmt.Errorf("invalid port %d", port)
		s.mu.Lock()
		s.lastErr = err.Error()
		s.mu.Unlock()
		return err
	}

	s.mu.Lock()
	if s.running && s.bindHost == host && (port == 0 || s.port == port) {
		s.mu.Unlock()
		return nil
	}
	oldSrv := s.httpSrv
	s.running = false
	s.httpSrv = nil
	s.ln = nil
	s.mu.Unlock()

	if oldSrv != nil {
		ctx, cancel := context.WithTimeout(context.Background(), time.Second)
		_ = oldSrv.Shutdown(ctx)
		cancel()
	}

	addr := net.JoinHostPort(host, strconv.Itoa(port))
	ln, err := net.Listen("tcp", addr)
	if err != nil {
		s.mu.Lock()
		s.lastErr = err.Error()
		s.running = false
		s.bindHost = host
		s.port = port
		s.url = ""
		s.mu.Unlock()
		return err
	}

	actualPort := port
	if tcpAddr, ok := ln.Addr().(*net.TCPAddr); ok {
		actualPort = tcpAddr.Port
	}
	displayHost := host
	if host == "0.0.0.0" {
		if ip := detectLANIPv4(); ip != "" {
			displayHost = ip
		}
	}
	displayURL := fmt.Sprintf("http://%s", net.JoinHostPort(displayHost, strconv.Itoa(actualPort)))

	httpSrv := &http.Server{
		Handler:           s.mux,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      10 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	s.mu.Lock()
	s.httpSrv = httpSrv
	s.ln = ln
	s.running = true
	s.bindHost = host
	s.port = actualPort
	s.url = displayURL
	s.lastErr = ""
	s.mu.Unlock()

	go func() {
		err := httpSrv.Serve(ln)
		s.mu.Lock()
		if s.httpSrv == httpSrv {
			s.running = false
			s.httpSrv = nil
			s.ln = nil
			if err != nil && !errors.Is(err, http.ErrServerClosed) {
				s.lastErr = err.Error()
			}
		}
		s.mu.Unlock()
	}()
	return nil
}

// Stop gracefully closes the remote dashboard HTTP listener.
func (s *Server) Stop(ctx context.Context) error {
	s.mu.Lock()
	srv := s.httpSrv
	ln := s.ln
	s.httpSrv = nil
	s.ln = nil
	s.running = false
	s.url = ""
	s.mu.Unlock()

	if srv != nil {
		if ctx == nil {
			var cancel context.CancelFunc
			ctx, cancel = context.WithTimeout(context.Background(), 2*time.Second)
			defer cancel()
		}
		return srv.Shutdown(ctx)
	}
	if ln != nil {
		return ln.Close()
	}
	return nil
}

// Status returns the current runtime state of the remote dashboard listener.
func (s *Server) Status() Status {
	s.mu.Lock()
	defer s.mu.Unlock()
	return Status{
		Running:   s.running,
		BindHost:  s.bindHost,
		Port:      s.port,
		URL:       s.url,
		LastError: s.lastErr,
	}
}

func detectLANIPv4() string {
	addrs, err := net.InterfaceAddrs()
	if err != nil {
		return ""
	}
	for _, a := range addrs {
		ipNet, ok := a.(*net.IPNet)
		if !ok || ipNet.IP == nil || ipNet.IP.IsLoopback() {
			continue
		}
		if ip4 := ipNet.IP.To4(); ip4 != nil {
			return ip4.String()
		}
	}
	return ""
}

func setCommonSecurityHeaders(w http.ResponseWriter) {
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("X-Frame-Options", "DENY")
	w.Header().Set("Referrer-Policy", "no-referrer")
}

func writeJSON(w http.ResponseWriter, status int, payload any) {
	setCommonSecurityHeaders(w)
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(payload)
}

func clientIP(r *http.Request) string {
	host, _, err := net.SplitHostPort(strings.TrimSpace(r.RemoteAddr))
	if err == nil && host != "" {
		return host
	}
	if strings.TrimSpace(r.RemoteAddr) != "" {
		return strings.TrimSpace(r.RemoteAddr)
	}
	return "unknown"
}

func (s *Server) checkRateLimit(ip string, now time.Time) (blocked bool, retryAfter int) {
	s.rateMu.Lock()
	defer s.rateMu.Unlock()
	st, ok := s.fails[ip]
	if !ok {
		return false, 0
	}
	if now.Before(st.blockedUntil) {
		secs := int(st.blockedUntil.Sub(now).Seconds()) + 1
		if secs < 1 {
			secs = 1
		}
		return true, secs
	}
	return false, 0
}

func (s *Server) recordLoginFailure(ip string, now time.Time) {
	s.rateMu.Lock()
	defer s.rateMu.Unlock()
	st, ok := s.fails[ip]
	if !ok {
		st = &ipFailState{}
		s.fails[ip] = st
	}
	st.fails++
	if st.fails >= maxFailedAttempts {
		shift := st.fails - maxFailedAttempts
		if shift > 6 {
			shift = 6
		}
		delay := baseBackoff * time.Duration(1<<shift)
		if delay > maxBackoff {
			delay = maxBackoff
		}
		st.blockedUntil = now.Add(delay)
	}
}

func (s *Server) clearLoginFailures(ip string) {
	s.rateMu.Lock()
	delete(s.fails, ip)
	s.rateMu.Unlock()
}

func (s *Server) signSessionToken(username string, exp time.Time) string {
	payload := base64.RawURLEncoding.EncodeToString([]byte(fmt.Sprintf("%s|%d", username, exp.Unix())))
	mac := hmac.New(sha256.New, s.hmacKey[:])
	mac.Write([]byte(payload))
	sig := base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
	return payload + "." + sig
}

func (s *Server) verifySessionRequest(r *http.Request) (string, bool) {
	c, err := r.Cookie(sessionCookieName)
	if err != nil || c == nil || c.Value == "" {
		return "", false
	}
	parts := strings.Split(c.Value, ".")
	if len(parts) != 2 {
		return "", false
	}
	payload, gotSigStr := parts[0], parts[1]
	gotSig, err := base64.RawURLEncoding.DecodeString(gotSigStr)
	if err != nil || len(gotSig) != sha256.Size {
		return "", false
	}
	mac := hmac.New(sha256.New, s.hmacKey[:])
	mac.Write([]byte(payload))
	wantSig := mac.Sum(nil)
	if !hmac.Equal(gotSig, wantSig) {
		return "", false
	}
	raw, err := base64.RawURLEncoding.DecodeString(payload)
	if err != nil {
		return "", false
	}
	sep := strings.LastIndexByte(string(raw), '|')
	if sep <= 0 {
		return "", false
	}
	user := string(raw[:sep])
	expUnix, err := strconv.ParseInt(string(raw[sep+1:]), 10, 64)
	if err != nil || time.Now().Unix() > expUnix {
		return "", false
	}
	return user, true
}

func (s *Server) handleLogin(w http.ResponseWriter, r *http.Request) {
	if s.verifyFn == nil {
		writeJSON(w, http.StatusServiceUnavailable, map[string]any{
			"ok":    false,
			"error": "No local account verifier configured.",
		})
		return
	}
	ip := clientIP(r)
	now := time.Now()
	if blocked, retry := s.checkRateLimit(ip, now); blocked {
		w.Header().Set("Retry-After", strconv.Itoa(retry))
		writeJSON(w, http.StatusTooManyRequests, map[string]any{
			"ok":    false,
			"error": fmt.Sprintf("Too many failed attempts. Retry in %ds.", retry),
		})
		return
	}

	r.Body = http.MaxBytesReader(w, r.Body, maxBodyBytes)
	var req struct {
		Username string `json:"username"`
		Password string `json:"password"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]any{"ok": false, "error": "Invalid login JSON."})
		return
	}

	if err := s.verifyFn(req.Username, req.Password); err != nil {
		s.recordLoginFailure(ip, now)
		writeJSON(w, http.StatusUnauthorized, map[string]any{"ok": false, "error": "Invalid username or password."})
		return
	}

	s.clearLoginFailures(ip)
	exp := now.Add(sessionTTL)
	cleanUser := strings.TrimSpace(req.Username)
	token := s.signSessionToken(cleanUser, exp)
	http.SetCookie(w, &http.Cookie{
		Name:     sessionCookieName,
		Value:    token,
		Path:     "/",
		Expires:  exp,
		MaxAge:   int(sessionTTL.Seconds()),
		HttpOnly: true,
		SameSite: http.SameSiteStrictMode,
	})
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":       true,
		"username": cleanUser,
	})
}

func (s *Server) handleLogout(w http.ResponseWriter, _ *http.Request) {
	http.SetCookie(w, &http.Cookie{
		Name:     sessionCookieName,
		Value:    "",
		Path:     "/",
		MaxAge:   -1,
		HttpOnly: true,
		SameSite: http.SameSiteStrictMode,
	})
	writeJSON(w, http.StatusOK, map[string]any{"ok": true})
}

func (s *Server) handleSummary(w http.ResponseWriter, r *http.Request) {
	if _, ok := s.verifySessionRequest(r); !ok {
		writeJSON(w, http.StatusUnauthorized, map[string]any{"ok": false, "error": "Authentication required."})
		return
	}
	var sum Summary
	if s.summaryFn != nil {
		sum = s.summaryFn()
	}
	if sum.RecentLogs == nil {
		sum.RecentLogs = []LogEntry{}
	}
	if sum.UpdatedAt == "" {
		sum.UpdatedAt = time.Now().UTC().Format(time.RFC3339)
	}
	writeJSON(w, http.StatusOK, sum)
}

func (s *Server) handleControl(w http.ResponseWriter, r *http.Request) {
	if _, ok := s.verifySessionRequest(r); !ok {
		writeJSON(w, http.StatusUnauthorized, map[string]any{"ok": false, "error": "Authentication required."})
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, maxBodyBytes)
	var req struct {
		Action string `json:"action"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]any{"ok": false, "error": "Invalid control JSON."})
		return
	}
	action := strings.ToLower(strings.TrimSpace(req.Action))
	switch action {
	case "pause", "resume", "emergency_stop":
	default:
		writeJSON(w, http.StatusBadRequest, map[string]any{"ok": false, "error": "Unsupported remote action."})
		return
	}
	if s.controlFn != nil {
		if err := s.controlFn(action); err != nil {
			writeJSON(w, http.StatusInternalServerError, map[string]any{"ok": false, "error": err.Error()})
			return
		}
	}
	var sum Summary
	if s.summaryFn != nil {
		sum = s.summaryFn()
	}
	if sum.RecentLogs == nil {
		sum.RecentLogs = []LogEntry{}
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"ok":      true,
		"action":  action,
		"summary": sum,
	})
}

func (s *Server) handleIndex(w http.ResponseWriter, _ *http.Request) {
	setCommonSecurityHeaders(w)
	w.Header().Set("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(http.StatusOK)
	_, _ = w.Write([]byte(remoteDashboardHTML))
}

const remoteDashboardHTML = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark">
<title>Projecthoney Remote Dashboard — ARX</title>
<style>
:root{--bg:#12100d;--card:#1b1712;--border:#3a3022;--text:#f5ead6;--muted:#b8a586;--amber:#f5a623;--ok:#2ecc71;--warn:#f39c12;--danger:#e74c3c}
*{box-sizing:border-box}
body{margin:0;padding:12px;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--text);font-size:14px;line-height:1.4}
.wrap{max-width:680px;margin:0 auto;display:flex;flex-direction:column;gap:10px}
.hdr{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:10px 12px;background:var(--card);border:1px solid var(--border);border-radius:10px}
.hdr h1{margin:0;font-size:16px;color:var(--amber)}
.sub{font-size:12px;color:var(--muted)}
.card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:10px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:8px}
.kpi{background:#14110e;border:1px solid var(--border);border-radius:8px;padding:8px 10px}
.kpi .lbl{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.kpi .val{font-size:15px;font-weight:700;margin-top:2px;word-break:break-word}
.bar{height:8px;background:#2a2218;border-radius:999px;overflow:hidden;margin-top:6px}
.bar-fill{height:100%;background:var(--amber);width:0%;transition:width .2s}
label{font-size:12px;color:var(--muted);display:flex;flex-direction:column;gap:4px}
input{padding:9px 10px;border-radius:8px;border:1px solid var(--border);background:#120f0c;color:var(--text);font-size:14px}
.btns{display:flex;flex-wrap:wrap;gap:8px}
button{padding:9px 13px;border-radius:8px;border:1px solid var(--border);background:#251f17;color:var(--text);font-weight:600;cursor:pointer;font-size:13px}
button.primary{background:var(--amber);color:#14110d;border-color:var(--amber)}
button.ok{background:#1f5e3b;border-color:#2ecc71;color:#eafff3}
button.danger{background:#6e1f19;border-color:#e74c3c;color:#ffeaea}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;background:#2a2218;color:var(--amber)}
.pill.ok{background:#163d28;color:#7ef2a9}
.pill.danger{background:#4f1713;color:#ffaba4}
.logs{max-height:220px;overflow:auto;display:flex;flex-direction:column;gap:4px;font-family:ui-monospace,Consolas,monospace;font-size:12px}
.log-row{padding:4px 6px;border-radius:6px;background:#14110e;border:1px solid #2b2319;word-break:break-word}
.err{color:#ff9b92;font-size:13px;min-height:18px}
[hidden]{display:none!important}
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div>
      <h1>Projecthoney Remote</h1>
      <div class="sub">Read-only progress &amp; safety controls — ARX</div>
    </div>
    <button id="btn-logout" type="button" hidden>Sign Out</button>
  </header>

  <section id="login-card" class="card">
    <form id="login-form" autocomplete="on" style="display:flex;flex-direction:column;gap:10px">
      <label for="u">Local Username
        <input id="u" name="username" type="text" autocomplete="username" autocorrect="off" autocapitalize="none" spellcheck="false" required>
      </label>
      <label for="p">Local Password
        <input id="p" name="password" type="password" autocomplete="current-password" required>
      </label>
      <div id="login-err" class="err" role="alert"></div>
      <button class="primary" type="submit">Sign In</button>
    </form>
  </section>

  <section id="dash-card" class="card" hidden>
    <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
      <div><span id="state-pill" class="pill">idle</span> <span id="state-reason" class="sub"></span></div>
      <div id="updated-at" class="sub"></div>
    </div>
    <div class="grid">
      <div class="kpi"><div class="lbl">Hive AI</div><div id="k-hive" class="val">-</div></div>
      <div class="kpi"><div class="lbl">Field</div><div id="k-field" class="val">-</div></div>
      <div class="kpi"><div class="lbl">Bag Fill</div><div id="k-bag" class="val">0%</div><div class="bar"><div id="bag-fill" class="bar-fill"></div></div></div>
      <div class="kpi"><div class="lbl">FPS / Detections</div><div id="k-fps" class="val">0 / 0</div></div>
      <div class="kpi"><div class="lbl">Planters</div><div id="k-planters" class="val">-</div></div>
      <div class="kpi"><div class="lbl">Beesmas</div><div id="k-beesmas" class="val">-</div></div>
      <div class="kpi"><div class="lbl">Auto-Doctor</div><div id="k-doctor" class="val">-</div></div>
      <div class="kpi"><div class="lbl">Active Task</div><div id="k-task" class="val">-</div></div>
    </div>
    <div class="btns">
      <button id="btn-resume" class="ok" type="button">Resume</button>
      <button id="btn-pause" type="button">Pause</button>
      <button id="btn-estop" class="danger" type="button">F3 Emergency Stop</button>
    </div>
    <div id="ctrl-err" class="err" role="alert"></div>
    <div>
      <div class="sub" style="margin-bottom:6px">Recent Logs</div>
      <div id="logs" class="logs"></div>
    </div>
  </section>
</div>
<script>
(function(){
  var pollTimer = null;
  function el(id){ return document.getElementById(id); }
  function showLogin(msg){
    if(pollTimer){ clearInterval(pollTimer); pollTimer = null; }
    el('login-card').hidden = false;
    el('dash-card').hidden = true;
    el('btn-logout').hidden = true;
    el('login-err').textContent = msg || '';
  }
  function showDash(){
    el('login-card').hidden = true;
    el('dash-card').hidden = false;
    el('btn-logout').hidden = false;
    el('login-err').textContent = '';
    if(!pollTimer){ pollTimer = setInterval(fetchSummary, 2000); }
    fetchSummary();
  }
  function renderSummary(s){
    var pill = el('state-pill');
    pill.textContent = s.state || 'idle';
    pill.className = 'pill' + (s.state === 'running' ? ' ok' : (s.emergency_stopped || s.state === 'emergency_stopped' ? ' danger' : ''));
    el('state-reason').textContent = s.state_reason || '';
    el('updated-at').textContent = s.updated_at ? ('Updated ' + s.updated_at) : '';
    el('k-hive').textContent = (s.hive_mode || '-').toUpperCase();
    el('k-field').textContent = s.field || '-';
    var bag = Number(s.bag_fill_pct || 0);
    if(bag < 0) bag = 0; if(bag > 100) bag = 100;
    el('k-bag').textContent = bag.toFixed(0) + '%';
    el('bag-fill').style.width = bag.toFixed(0) + '%';
    el('k-fps').textContent = Number(s.vision_fps || 0).toFixed(1) + ' / ' + String(s.detection_count || 0);
    el('k-planters').textContent = s.planters_status || '-';
    el('k-beesmas').textContent = s.beesmas_status || '-';
    el('k-doctor').textContent = String(s.doctor_passed || 0) + ' / ' + String(s.doctor_total || 0);
    el('k-task').textContent = s.active_task || '-';
    var logsBox = el('logs');
    while(logsBox.firstChild){ logsBox.removeChild(logsBox.firstChild); }
    var rows = Array.isArray(s.recent_logs) ? s.recent_logs : [];
    for(var i = rows.length - 1; i >= 0; i--){
      var r = rows[i];
      var div = document.createElement('div');
      div.className = 'log-row';
      div.textContent = '[' + (r.level || 'info') + '] ' + (r.msg || '');
      logsBox.appendChild(div);
    }
  }
  function fetchSummary(){
    fetch('/api/remote/summary', {credentials:'same-origin'})
      .then(function(r){
        if(r.status === 401){ showLogin(''); return null; }
        return r.json();
      })
      .then(function(d){ if(d) renderSummary(d); })
      .catch(function(){});
  }
  function sendControl(action){
    el('ctrl-err').textContent = '';
    fetch('/api/remote/control', {
      method:'POST',
      credentials:'same-origin',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({action:action})
    }).then(function(r){
      if(r.status === 401){ showLogin('Session expired.'); return null; }
      return r.json();
    }).then(function(d){
      if(!d) return;
      if(!d.ok){ el('ctrl-err').textContent = d.error || 'Action failed.'; return; }
      if(d.summary) renderSummary(d.summary);
    }).catch(function(){ el('ctrl-err').textContent = 'Connection error.'; });
  }
  el('login-form').addEventListener('submit', function(ev){
    ev.preventDefault();
    el('login-err').textContent = '';
    fetch('/api/remote/login', {
      method:'POST',
      credentials:'same-origin',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({username:el('u').value,password:el('p').value})
    }).then(function(r){ return r.json().then(function(d){ return {status:r.status, data:d}; }); })
      .then(function(res){
        if(res.status === 200 && res.data.ok){ el('p').value = ''; showDash(); }
        else { el('login-err').textContent = (res.data && res.data.error) || 'Sign in failed.'; }
      }).catch(function(){ el('login-err').textContent = 'Connection error.'; });
  });
  el('btn-logout').addEventListener('click', function(){
    fetch('/api/remote/logout', {method:'POST', credentials:'same-origin'}).finally(function(){ showLogin(''); });
  });
  el('btn-resume').addEventListener('click', function(){ sendControl('resume'); });
  el('btn-pause').addEventListener('click', function(){ sendControl('pause'); });
  el('btn-estop').addEventListener('click', function(){ sendControl('emergency_stop'); });
  fetch('/api/remote/summary', {credentials:'same-origin'})
    .then(function(r){ if(r.status === 200){ return r.json().then(function(d){ renderSummary(d); showDash(); }); } })
    .catch(function(){});
})();
</script>
</body>
</html>
`
