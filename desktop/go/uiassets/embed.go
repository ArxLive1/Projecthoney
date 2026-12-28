// Projecthoney Desktop — Embedded GUI Assets
// Created & Credited to ARX
// SPDX-License-Identifier: MIT

package uiassets

import (
	"embed"
	"io/fs"
)

// StaticFS embeds the desktop GUI static files under static/.
//
//go:embed static/*
var StaticFS embed.FS

// SubFS returns an fs.FS rooted at the embedded static directory.
func SubFS() (fs.FS, error) {
	return fs.Sub(StaticFS, "static")
}
