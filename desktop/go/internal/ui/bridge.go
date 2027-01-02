// Projecthoney Desktop - In-Memory Native WebView Bridge Dispatcher
// MIT License - Copyright (c) 2026 ARX

package ui

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
)

type bridgeResponseWriter struct {
	header      http.Header
	buf         bytes.Buffer
	status      int
	wroteHeader bool
}

func newBridgeResponseWriter() *bridgeResponseWriter {
	return &bridgeResponseWriter{
		header: make(http.Header),
		status: http.StatusOK,
	}
}

func (w *bridgeResponseWriter) Header() http.Header {
	return w.header
}

func (w *bridgeResponseWriter) WriteHeader(code int) {
	if w.wroteHeader {
		return
	}
	w.status = code
	w.wroteHeader = true
}

func (w *bridgeResponseWriter) Write(p []byte) (int, error) {
	if !w.wroteHeader {
		w.WriteHeader(http.StatusOK)
	}
	return w.buf.Write(p)
}

func (w *bridgeResponseWriter) Flush() {}

var allowedBridgeRoutes = map[string]map[string]bool{
	"/api/status": {
		http.MethodGet: true,
	},
	"/api/config": {
		http.MethodGet:  true,
		http.MethodPost: true,
	},
	"/api/config/reset": {
		http.MethodPost: true,
	},
	"/api/control": {
		http.MethodPost: true,
	},
	"/api/emergency-stop": {
		http.MethodPost: true,
	},
	"/api/window/locate": {
		http.MethodGet: true,
	},
	"/api/presets": {
		http.MethodGet:  true,
		http.MethodPost: true,
	},
	"/api/gameplay/action": {
		http.MethodPost: true,
	},
	"/api/updates/check": {
		http.MethodGet:  true,
		http.MethodPost: true,
	},
	"/api/updates/stage": {
		http.MethodPost: true,
	},
	"/api/updates/apply": {
		http.MethodPost: true,
	},
	"/api/updates/rollback": {
		http.MethodPost: true,
	},
	"/api/wikisync/status": {
		http.MethodGet: true,
	},
	"/api/wikisync/sync": {
		http.MethodPost: true,
	},
	"/api/ui/background": {
		http.MethodGet:  true,
		http.MethodPost: true,
	},
	"/api/ui/sprites": {
		http.MethodGet:  true,
		http.MethodPost: true,
	},
	"/api/ui/open-url": {
		http.MethodPost: true,
	},
	"/api/remote/status": {
		http.MethodGet: true,
	},
	"/api/remote/toggle": {
		http.MethodPost: true,
	},
	"/api/diagnostics/run": {
		http.MethodGet:  true,
		http.MethodPost: true,
	},
	"/api/diagnostics/autofix": {
		http.MethodPost: true,
	},
	"/api/diagnostics/bundle": {
		http.MethodGet: true,
	},
	"/api/diagnostics/decode": {
		http.MethodPost: true,
	},
	"/api/auth/status": {
		http.MethodGet: true,
	},
	"/api/auth/setup": {
		http.MethodPost: true,
	},
	"/api/auth/login": {
		http.MethodPost: true,
	},
	"/api/auth/lock": {
		http.MethodPost: true,
	},
	"/api/auth/toggle-startup-lock": {
		http.MethodPost: true,
	},
	"/api/auth/reset-local": {
		http.MethodPost: true,
	},
}

// BridgeCall dispatches REST API routes directly in memory without opening any TCP socket.
// It is bound to window.__phBridgeCall in the native Windows WebView2 shell.
func (s *Server) BridgeCall(route, method, bodyJSON string) (any, error) {
	if s == nil || s.mux == nil {
		return nil, errors.New("bridge server not initialized")
	}

	rawRoute := strings.TrimSpace(route)
	if !strings.HasPrefix(rawRoute, "/") {
		return nil, fmt.Errorf("invalid bridge route: %q", route)
	}
	parsedURL, err := url.ParseRequestURI(rawRoute)
	if err != nil || parsedURL.Scheme != "" || parsedURL.Host != "" {
		return nil, fmt.Errorf("invalid bridge route: %q", route)
	}

	normMethod := strings.ToUpper(strings.TrimSpace(method))
	if normMethod == "" {
		normMethod = http.MethodGet
	}

	methods, ok := allowedBridgeRoutes[parsedURL.Path]
	if !ok {
		return nil, fmt.Errorf("unsupported bridge route: %s", parsedURL.Path)
	}
	if !methods[normMethod] {
		return nil, fmt.Errorf("method %s not allowed for %s", normMethod, parsedURL.Path)
	}

	var bodyReader io.Reader
	hasBody := strings.TrimSpace(bodyJSON) != ""
	if hasBody {
		bodyReader = strings.NewReader(bodyJSON)
	}

	req, err := http.NewRequest(normMethod, parsedURL.RequestURI(), bodyReader)
	if err != nil {
		return nil, fmt.Errorf("build bridge request: %w", err)
	}
	if hasBody {
		req.Header.Set("Content-Type", "application/json")
	}

	rec := newBridgeResponseWriter()
	s.mux.ServeHTTP(rec, req)

	respBytes := bytes.TrimSpace(rec.buf.Bytes())
	if rec.status >= 200 && rec.status < 300 {
		if len(respBytes) == 0 {
			return map[string]any{"ok": true}, nil
		}
		var out any
		if err := json.Unmarshal(respBytes, &out); err != nil {
			return nil, fmt.Errorf("decode bridge response for %s %s: %w", normMethod, parsedURL.Path, err)
		}
		return out, nil
	}

	var errPayload struct {
		Error string `json:"error"`
	}
	if len(respBytes) > 0 && json.Unmarshal(respBytes, &errPayload) == nil && strings.TrimSpace(errPayload.Error) != "" {
		return nil, errors.New(errPayload.Error)
	}
	return nil, fmt.Errorf("%s %s failed with status %d", normMethod, parsedURL.Path, rec.status)
}
