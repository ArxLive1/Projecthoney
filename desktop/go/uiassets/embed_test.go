// Projecthoney Desktop — Embedded GUI Asset Tests
// Created & Credited to ARX
// SPDX-License-Identifier: MIT

package uiassets

import (
	"strings"
	"testing"
)

func TestBuildNativeHTML(t *testing.T) {
	doc, err := BuildNativeHTML()
	if err != nil {
		t.Fatalf("BuildNativeHTML() failed: %v", err)
	}

	if len(doc) == 0 {
		t.Fatal("BuildNativeHTML() returned empty document")
	}
	if len(doc) >= 750000 {
		t.Fatalf("BuildNativeHTML() document too large: %d bytes (limit < 750000)", len(doc))
	}

	forbiddenTags := []string{
		`/styles.css`,
		`/app.js`,
		`url("/fonts/`,
	}
	for _, tag := range forbiddenTags {
		if strings.Contains(doc, tag) {
			t.Errorf("BuildNativeHTML() still contains external asset reference %q", tag)
		}
	}

	lowerDoc := strings.ToLower(doc)
	if strings.Contains(lowerDoc, "vic hop") {
		t.Errorf("BuildNativeHTML() must not contain any 'vic hop' reference")
	}
	if strings.Contains(lowerDoc, "fonts.googleapis.com") {
		t.Errorf("BuildNativeHTML() must not reference fonts.googleapis.com")
	}
	if strings.Contains(lowerDoc, "innerhtml") || strings.Contains(lowerDoc, "outerhtml") {
		t.Errorf("BuildNativeHTML() must not use innerHTML or outerHTML")
	}

	requiredTokens := []string{
		"ARX",
		"0.10.0-alpha",
		"Dashboard",
		"Gather &amp; Presets",
		"Timers &amp; Beesmas",
		"Vision &amp; AI",
		"BSS Tools",
		"Settings",
		"Troubleshooting Guide",
		"headless-network-row",
		"local-auth-lock-dialog",
		"link-start-splash",
		"btn-autofix-all",
		"switch-state-pill",
		"data:font/woff2;base64,",
		"window.__PH_NATIVE_APP = true;",
		"__phBridgeCall",
		"__phReceiveStatus",
		"<style>",
		"</style>",
		"<script>",
		"</script>",
	}
	for _, tok := range requiredTokens {
		if !strings.Contains(doc, tok) {
			t.Errorf("BuildNativeHTML() missing required token %q", tok)
		}
	}

	// Ensure script block only closes once (at the end of the inlined app.js).
	if count := strings.Count(strings.ToLower(doc), "</script"); count != 1 {
		t.Errorf("BuildNativeHTML() expected exactly 1 closing script tag, got %d", count)
	}
}

func TestSubFS(t *testing.T) {
	sub, err := SubFS()
	if err != nil {
		t.Fatalf("SubFS() failed: %v", err)
	}
	for _, name := range []string{
		"index.html",
		"styles.css",
		"app.js",
		"fonts/fredoka-latin.woff2",
		"fonts/fira-code-latin.woff2",
		"fonts/jetbrains-mono-latin.woff2",
	} {
		f, err := sub.Open(name)
		if err != nil {
			t.Errorf("SubFS().Open(%q) failed: %v", name, err)
			continue
		}
		_ = f.Close()
	}
}
