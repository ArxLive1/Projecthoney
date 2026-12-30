// Projecthoney Desktop — Embedded GUI Assets
// Created & Credited to ARX
// SPDX-License-Identifier: MIT

package uiassets

import (
	"embed"
	"fmt"
	"io/fs"
	"strings"
)

const (
	nativeStylesPlaceholder = `<link rel="stylesheet" href="/styles.css">`
	nativeScriptPlaceholder = `<script src="/app.js" defer></script>`
)

// StaticFS embeds the desktop GUI static files under static/.
//
//go:embed static/*
var StaticFS embed.FS

// SubFS returns an fs.FS rooted at the embedded static directory.
func SubFS() (fs.FS, error) {
	return fs.Sub(StaticFS, "static")
}

// BuildNativeHTML returns a self-contained HTML document with styles.css and
// app.js inlined for native desktop WebView2 rendering via SetHtml.
func BuildNativeHTML() (string, error) {
	htmlBytes, err := StaticFS.ReadFile("static/index.html")
	if err != nil {
		return "", fmt.Errorf("uiassets: read static/index.html: %w", err)
	}
	cssBytes, err := StaticFS.ReadFile("static/styles.css")
	if err != nil {
		return "", fmt.Errorf("uiassets: read static/styles.css: %w", err)
	}
	jsBytes, err := StaticFS.ReadFile("static/app.js")
	if err != nil {
		return "", fmt.Errorf("uiassets: read static/app.js: %w", err)
	}

	html := string(htmlBytes)
	css := string(cssBytes)
	js := string(jsBytes)

	if strings.Contains(strings.ToLower(css), "</style") {
		return "", fmt.Errorf("uiassets: static/styles.css contains a literal closing style tag")
	}
	if strings.Contains(strings.ToLower(js), "</script") {
		return "", fmt.Errorf("uiassets: static/app.js contains a literal closing script tag")
	}
	if !strings.Contains(html, nativeStylesPlaceholder) {
		return "", fmt.Errorf("uiassets: static/index.html missing %s", nativeStylesPlaceholder)
	}
	if !strings.Contains(html, nativeScriptPlaceholder) {
		return "", fmt.Errorf("uiassets: static/index.html missing %s", nativeScriptPlaceholder)
	}

	out := strings.Replace(html, nativeStylesPlaceholder, "<style>\n"+css+"\n</style>", 1)
	out = strings.Replace(out, nativeScriptPlaceholder, "<script>\nwindow.__PH_NATIVE_APP = true;\n"+js+"\n</script>", 1)
	return out, nil
}
