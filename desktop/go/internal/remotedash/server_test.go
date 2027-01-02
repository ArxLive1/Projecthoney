// Projecthoney Desktop - Remote Dashboard Unit Tests
// MIT License - Copyright (c) 2026 ARX

package remotedash

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestRemoteDashboardAuthCookieControlRateLimitAndShutdown(t *testing.T) {
	var lastAction string
	srv := NewServer(Options{
		VerifyCredentials: func(user, pass string) error {
			if strings.EqualFold(strings.TrimSpace(user), "arx") && pass == "SecretPass123!" {
				return nil
			}
			return errors.New("bad creds")
		},
		GetSummary: func() Summary {
			return Summary{
				App:            "Projecthoney Desktop",
				Version:        "0.10.0-alpha",
				Credits:        "ARX",
				State:          "running",
				HiveMode:       "blue",
				Field:          "Pine Tree",
				BagFillPct:     62.5,
				VisionFPS:      29.4,
				DetectionCount: 4,
				PlantersStatus: "active",
				BeesmasStatus:  "active",
				DoctorPassed:   12,
				DoctorTotal:    12,
				DoctorStatus:   "healthy",
				RecentLogs:     []LogEntry{{TS: "2026-12-30T00:00:00Z", Level: "info", Msg: "hello"}},
			}
		},
		Control: func(action string) error {
			lastAction = action
			return nil
		},
	})

	if err := srv.Start("127.0.0.1", 0); err != nil {
		t.Fatalf("Start failed: %v", err)
	}
	st := srv.Status()
	if !st.Running || st.Port == 0 || !strings.HasPrefix(st.URL, "http://127.0.0.1:") {
		t.Fatalf("unexpected running status: %+v", st)
	}
	defer func() {
		ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()
		if err := srv.Stop(ctx); err != nil {
			t.Fatalf("Stop failed: %v", err)
		}
		if srv.Status().Running {
			t.Fatalf("expected Running=false after Stop")
		}
	}()

	// 1. GET / serves mobile HTML with zero innerHTML/outerHTML.
	resp, err := http.Get(st.URL + "/")
	if err != nil {
		t.Fatalf("GET / failed: %v", err)
	}
	htmlBytes, _ := io.ReadAll(resp.Body)
	_ = resp.Body.Close()
	htmlStr := string(htmlBytes)
	if resp.StatusCode != http.StatusOK || !strings.Contains(htmlStr, "Projecthoney Remote") {
		t.Fatalf("unexpected GET / response: status=%d", resp.StatusCode)
	}
	if strings.Contains(strings.ToLower(htmlStr), "innerhtml") || strings.Contains(strings.ToLower(htmlStr), "outerhtml") {
		t.Fatalf("remote dashboard HTML must not use innerHTML/outerHTML")
	}

	// 2. Unauthenticated summary & control return 401.
	h := srv.Handler()
	req := httptest.NewRequest(http.MethodGet, "/api/remote/summary", nil)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusUnauthorized {
		t.Fatalf("expected 401 unauthenticated summary, got %d", rec.Code)
	}
	req = httptest.NewRequest(http.MethodPost, "/api/remote/control", bytes.NewBufferString(`{"action":"pause"}`))
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusUnauthorized {
		t.Fatalf("expected 401 unauthenticated control, got %d", rec.Code)
	}

	// 3. Tampered cookie returns 401.
	req = httptest.NewRequest(http.MethodGet, "/api/remote/summary", nil)
	req.AddCookie(&http.Cookie{Name: sessionCookieName, Value: "ZmFrZQ.invalidsig"})
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusUnauthorized {
		t.Fatalf("expected 401 tampered cookie, got %d", rec.Code)
	}

	// 4. Rate limit after 5 failures from same IP -> 429.
	for i := 0; i < maxFailedAttempts; i++ {
		req = httptest.NewRequest(http.MethodPost, "/api/remote/login", bytes.NewBufferString(`{"username":"arx","password":"wrong"}`))
		req.RemoteAddr = "10.0.0.5:1234"
		rec = httptest.NewRecorder()
		h.ServeHTTP(rec, req)
		if rec.Code != http.StatusUnauthorized {
			t.Fatalf("expected 401 on failure %d, got %d", i+1, rec.Code)
		}
	}
	req = httptest.NewRequest(http.MethodPost, "/api/remote/login", bytes.NewBufferString(`{"username":"arx","password":"SecretPass123!"}`))
	req.RemoteAddr = "10.0.0.5:1234"
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusTooManyRequests {
		t.Fatalf("expected 429 rate-limit response, got %d", rec.Code)
	}

	// 5. Valid login from fresh IP sets HttpOnly SameSite=Strict cookie.
	req = httptest.NewRequest(http.MethodPost, "/api/remote/login", bytes.NewBufferString(`{"username":"ARX","password":"SecretPass123!"}`))
	req.RemoteAddr = "127.0.0.1:4321"
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 login, got %d: %s", rec.Code, rec.Body.String())
	}
	var sessCookie *http.Cookie
	for _, c := range rec.Result().Cookies() {
		if c.Name == sessionCookieName {
			sessCookie = c
		}
	}
	if sessCookie == nil || !sessCookie.HttpOnly || sessCookie.SameSite != http.SameSiteStrictMode {
		t.Fatalf("unexpected session cookie: %+v", sessCookie)
	}

	// 6. Authenticated summary returns live data.
	req = httptest.NewRequest(http.MethodGet, "/api/remote/summary", nil)
	req.AddCookie(sessCookie)
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 summary, got %d", rec.Code)
	}
	var sum Summary
	if err := json.Unmarshal(rec.Body.Bytes(), &sum); err != nil {
		t.Fatalf("decode summary: %v", err)
	}
	if sum.HiveMode != "blue" || sum.Field != "Pine Tree" || sum.DoctorPassed != 12 {
		t.Fatalf("unexpected summary: %+v", sum)
	}

	// 7. Authenticated control supports pause, resume, emergency_stop and rejects bad action.
	for _, act := range []string{"pause", "resume", "emergency_stop"} {
		req = httptest.NewRequest(http.MethodPost, "/api/remote/control", bytes.NewBufferString(`{"action":"`+act+`"}`))
		req.AddCookie(sessCookie)
		rec = httptest.NewRecorder()
		h.ServeHTTP(rec, req)
		if rec.Code != http.StatusOK || lastAction != act {
			t.Fatalf("control %s failed: code=%d lastAction=%q body=%s", act, rec.Code, lastAction, rec.Body.String())
		}
	}
	req = httptest.NewRequest(http.MethodPost, "/api/remote/control", bytes.NewBufferString(`{"action":"shutdown"}`))
	req.AddCookie(sessCookie)
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 unsupported remote action, got %d", rec.Code)
	}

	// 8. Logout clears cookie.
	req = httptest.NewRequest(http.MethodPost, "/api/remote/logout", nil)
	req.AddCookie(sessCookie)
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusOK {
		t.Fatalf("logout failed: %d", rec.Code)
	}
	cleared := false
	for _, c := range rec.Result().Cookies() {
		if c.Name == sessionCookieName && c.MaxAge < 0 {
			cleared = true
		}
	}
	if !cleared {
		t.Fatalf("expected logout to clear session cookie")
	}
}
