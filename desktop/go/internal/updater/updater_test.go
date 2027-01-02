// Projecthoney Desktop - Updater Unit Tests
// MIT License - Copyright (c) 2026 ARX

package updater

import (
	"archive/zip"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func mockReleasesServer(t *testing.T, releases []githubRelease) *httptest.Server {
	t.Helper()
	return httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/repos/ArxLive1/Projecthoney/releases" {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(releases)
	}))
}

func buildZipBytes(t *testing.T, files map[string]string) []byte {
	t.Helper()
	var buf bytes.Buffer
	zw := zip.NewWriter(&buf)
	for name, content := range files {
		w, err := zw.Create(name)
		if err != nil {
			t.Fatalf("zip create %q: %v", name, err)
		}
		if _, err := w.Write([]byte(content)); err != nil {
			t.Fatalf("zip write %q: %v", name, err)
		}
	}
	if err := zw.Close(); err != nil {
		t.Fatalf("zip close: %v", err)
	}
	return buf.Bytes()
}

func sha256Hex(data []byte) string {
	sum := sha256.Sum256(data)
	return hex.EncodeToString(sum[:])
}

func TestCheckUpdateFiltersDraftNotReadyAndChannels(t *testing.T) {
	releases := []githubRelease{
		{
			TagName:    "v9.9.9",
			Name:       "Future Draft",
			Draft:      true,
			Prerelease: false,
		},
		{
			TagName:    "v8.8.8",
			Name:       "[NOT READY — WORK IN PROGRESS] Projecthoney",
			Body:       "Still testing",
			Draft:      false,
			Prerelease: false,
		},
		{
			TagName:    "v7.7.7-beta.1",
			Name:       "Projecthoney Beta",
			Body:       "Warning: not ready for daily use",
			Draft:      false,
			Prerelease: true,
		},
		{
			TagName:    "v0.6.0-alpha",
			Name:       "Projecthoney v0.6.0-alpha",
			Draft:      false,
			Prerelease: true,
			Assets: []githubAsset{
				{Name: ExpectedAssetName, BrowserDownloadURL: "https://example.test/0.6.0-alpha.zip"},
				{Name: ExpectedChecksumName, BrowserDownloadURL: "https://example.test/0.6.0-alpha.sums"},
			},
		},
		{
			TagName:    "v0.6.0-beta.1",
			Name:       "Projecthoney v0.6.0-beta.1",
			Body:       "# Highlights\n- Fixed critical click freeze in WebView2\n- Added compact layout",
			Draft:      false,
			Prerelease: true,
			Assets: []githubAsset{
				{Name: ExpectedAssetName, BrowserDownloadURL: "https://example.test/0.6.0-beta.1.zip"},
				{Name: ExpectedChecksumName, BrowserDownloadURL: "https://example.test/0.6.0-beta.1.sums"},
			},
		},
		{
			TagName:    "v0.5.0",
			Name:       "Projecthoney v0.5.0 Stable",
			Body:       "- Beesmas 2026 patch support",
			Draft:      false,
			Prerelease: false,
			Assets: []githubAsset{
				{Name: ExpectedAssetName, BrowserDownloadURL: "https://example.test/0.5.0.zip"},
				{Name: ExpectedChecksumName, BrowserDownloadURL: "https://example.test/0.5.0.sums"},
			},
		},
	}

	srv := mockReleasesServer(t, releases)
	defer srv.Close()
	client := NewClient(srv.URL)

	// Alpha channel sees v0.6.0-beta.1 as newer than v0.6.0-alpha (beta > alpha) and classifies critical_fix.
	res := client.CheckUpdate(context.Background(), "0.6.0-alpha", "alpha")
	if !res.OK || !res.UpdateAvailable || res.LatestVersion != "0.6.0-beta.1" {
		t.Fatalf("unexpected alpha result: %+v", res)
	}
	if res.Urgency != "critical_fix" || !strings.Contains(res.Summary, "click freeze") {
		t.Fatalf("expected critical_fix urgency and summary, got urgency=%q summary=%q", res.Urgency, res.Summary)
	}
	if res.AssetURL != "https://example.test/0.6.0-beta.1.zip" || res.ChecksumURL != "https://example.test/0.6.0-beta.1.sums" {
		t.Fatalf("unexpected asset/checksum URLs: %+v", res)
	}

	// Beta channel skips alpha, picks v0.6.0-beta.1 (up to date -> urgency none).
	res = client.CheckUpdate(context.Background(), "0.6.0-beta.1", "beta")
	if !res.OK || res.UpdateAvailable || res.LatestVersion != "0.6.0-beta.1" || res.Urgency != "none" {
		t.Fatalf("unexpected beta result: %+v", res)
	}

	// Stable channel ignores prereleases and draft/NOT READY, picks v0.5.0 (game_patch).
	res = client.CheckUpdate(context.Background(), "0.4.9", "stable")
	if !res.OK || !res.UpdateAvailable || res.LatestVersion != "0.5.0" || res.Urgency != "game_patch" {
		t.Fatalf("unexpected stable result: %+v", res)
	}
	if res.AssetURL != "https://example.test/0.5.0.zip" {
		t.Fatalf("expected stable asset URL, got %q", res.AssetURL)
	}
}

func TestClassifyUrgencyOptional(t *testing.T) {
	u, rec := classifyUrgency(true, "Minor cosmetic polish", "Tweaked button padding")
	if u != "optional" || rec == "" {
		t.Fatalf("expected optional urgency, got %q (%q)", u, rec)
	}
}

func TestCheckUpdateSemverPrecedence(t *testing.T) {
	ordered := []string{
		"0.5.0-alpha",
		"0.6.0-alpha",
		"0.6.0-alpha.1",
		"0.6.0-alpha.2",
		"0.6.0-beta",
		"0.6.0-beta.1",
		"0.6.0-rc.1",
		"0.6.0",
		"0.6.1-alpha.1",
	}
	for i := 0; i < len(ordered); i++ {
		vi, ok := parseVersion(ordered[i])
		if !ok {
			t.Fatalf("failed to parse %q", ordered[i])
		}
		for j := i + 1; j < len(ordered); j++ {
			vj, ok := parseVersion(ordered[j])
			if !ok {
				t.Fatalf("failed to parse %q", ordered[j])
			}
			if cmp := compareParsedVersions(vi, vj); cmp >= 0 {
				t.Fatalf("expected %q < %q, got cmp=%d", ordered[i], ordered[j], cmp)
			}
		}
	}
}

func TestCheckUpdateNetworkAndChannelErrors(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		http.Error(w, "rate limited", http.StatusTooManyRequests)
	}))
	client := NewClient(srv.URL)
	res := client.CheckUpdate(context.Background(), "0.6.0-alpha", "alpha")
	if res.OK || !strings.Contains(res.Message, "429") {
		t.Fatalf("expected graceful HTTP 429 error, got %+v", res)
	}
	srv.Close()

	res = client.CheckUpdate(context.Background(), "0.6.0-alpha", "alpha")
	if res.OK || !strings.Contains(strings.ToLower(res.Message), "unreachable") {
		t.Fatalf("expected graceful unreachable error, got %+v", res)
	}

	res = client.CheckUpdate(context.Background(), "0.6.0-alpha", "nightly")
	if res.OK || !strings.Contains(strings.ToLower(res.Message), "unsupported") {
		t.Fatalf("expected unsupported channel error, got %+v", res)
	}
}

func TestStageUpdateVerifyZipSlipPreserveConfigAndRollback(t *testing.T) {
	appRoot := t.TempDir()
	// Seed existing files including user config.json.
	if err := os.WriteFile(filepath.Join(appRoot, "config.json"), []byte(`{"user":"keep-me"}`), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(appRoot, "app.txt"), []byte("old-binary-v07"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.MkdirAll(filepath.Join(appRoot, "sub"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(appRoot, "sub", "helper.txt"), []byte("old-helper"), 0o644); err != nil {
		t.Fatal(err)
	}

	goodZip := buildZipBytes(t, map[string]string{
		"app.txt":        "new-binary-v08",
		"sub/helper.txt": "new-helper-v08",
		"config.json":    `{"user":"OVERWRITE"}`,
	})
	goodSum := sha256Hex(goodZip)
	badSum := strings.Repeat("0", 64)

	var servedZip []byte
	var servedSums string
	var srvURL string
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/repos/ArxLive1/Projecthoney/releases":
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode([]githubRelease{
				{
					TagName:    "v0.8.0-alpha",
					Name:       "Projecthoney v0.8.0-alpha",
					Body:       "Critical click fix release",
					Prerelease: true,
					Assets: []githubAsset{
						{Name: ExpectedAssetName, BrowserDownloadURL: srvURL + "/dl/" + ExpectedAssetName},
						{Name: ExpectedChecksumName, BrowserDownloadURL: srvURL + "/dl/" + ExpectedChecksumName},
					},
				},
			})
		case "/dl/" + ExpectedChecksumName:
			_, _ = w.Write([]byte(servedSums))
		case "/dl/" + ExpectedAssetName:
			_, _ = w.Write(servedZip)
		default:
			http.NotFound(w, r)
		}
	}))
	defer srv.Close()
	srvURL = srv.URL

	client := NewClient(srv.URL)

	// 1. Checksum mismatch must be rejected BEFORE staging.
	servedZip = goodZip
	servedSums = badSum + "  " + ExpectedAssetName + "\n"
	if _, err := client.StageUpdate(context.Background(), "0.7.0-alpha", "alpha", appRoot); err == nil || !strings.Contains(strings.ToLower(err.Error()), "mismatch") {
		t.Fatalf("expected SHA-256 mismatch error, got %v", err)
	}
	if _, err := os.Stat(filepath.Join(appRoot, updatesDirName, stagedSubdirName)); !os.IsNotExist(err) {
		t.Fatalf("staged directory must not be created on checksum mismatch")
	}

	// 2. Missing checksum entry must be rejected.
	servedSums = goodSum + "  other-file.zip\n"
	if _, err := client.StageUpdate(context.Background(), "0.7.0-alpha", "alpha", appRoot); err == nil || !strings.Contains(err.Error(), ExpectedAssetName) {
		t.Fatalf("expected missing checksum entry error, got %v", err)
	}

	// 3. Zip-slip entries must be rejected strictly.
	for _, evilName := range []string{"../evil.txt", "/abs/evil.txt", `sub\..\..\evil.txt`} {
		evilZip := buildZipBytes(t, map[string]string{evilName: "pwn"})
		servedZip = evilZip
		servedSums = sha256Hex(evilZip) + "  " + ExpectedAssetName + "\n"
		if _, err := client.StageUpdate(context.Background(), "0.7.0-alpha", "alpha", appRoot); err == nil || !strings.Contains(strings.ToLower(err.Error()), "zip-slip") {
			t.Fatalf("expected zip-slip rejection for %q, got %v", evilName, err)
		}
	}

	// 4. Valid stage verifies SHA-256, extracts, skips existing config.json, writes backup + manifest + .bat.
	servedZip = goodZip
	servedSums = goodSum + "  " + ExpectedAssetName + "\n"
	sres, err := client.StageUpdate(context.Background(), "0.7.0-alpha", "alpha", appRoot)
	if err != nil {
		t.Fatalf("StageUpdate failed: %v", err)
	}
	if !sres.OK || sres.Version != "0.8.0-alpha" || sres.FilesStaged != 2 || sres.FilesBackedUp != 2 || sres.Urgency != "critical_fix" {
		t.Fatalf("unexpected StageResult: %+v", sres)
	}
	if len(sres.SkippedFiles) != 1 || sres.SkippedFiles[0] != "config.json" {
		t.Fatalf("expected config.json skipped, got %+v", sres.SkippedFiles)
	}
	if _, err := os.Stat(filepath.Join(sres.StagedDir, "config.json")); !os.IsNotExist(err) {
		t.Fatalf("existing config.json must not be staged for overwrite")
	}
	if got, _ := os.ReadFile(filepath.Join(sres.StagedDir, "app.txt")); string(got) != "new-binary-v08" {
		t.Fatalf("unexpected staged app.txt: %q", string(got))
	}
	if _, err := os.Stat(sres.ApplyScript); err != nil {
		t.Fatalf("expected apply script written: %v", err)
	}
	if _, err := os.Stat(sres.ManifestPath); err != nil {
		t.Fatalf("expected manifest written: %v", err)
	}
	stagedVer, canRollback := ReadStagedState(appRoot)
	if stagedVer != "0.8.0-alpha" || !canRollback {
		t.Fatalf("unexpected ReadStagedState: ver=%q rollback=%v", stagedVer, canRollback)
	}

	// 5. Simulate live overwrite + user config change, then RollbackUpdate -> restores old binaries, keeps config.json!
	_ = os.WriteFile(filepath.Join(appRoot, "app.txt"), []byte("new-binary-v08"), 0o644)
	_ = os.WriteFile(filepath.Join(appRoot, "config.json"), []byte(`{"user":"still-keep-me"}`), 0o644)
	rb, err := RollbackUpdate(appRoot)
	if err != nil {
		t.Fatalf("RollbackUpdate failed: %v", err)
	}
	if !rb.OK || rb.RestoredFiles != 2 {
		t.Fatalf("unexpected RollbackResult: %+v", rb)
	}
	if got, _ := os.ReadFile(filepath.Join(appRoot, "app.txt")); string(got) != "old-binary-v07" {
		t.Fatalf("rollback failed to restore app.txt: %q", string(got))
	}
	if got, _ := os.ReadFile(filepath.Join(appRoot, "config.json")); string(got) != `{"user":"still-keep-me"}` {
		t.Fatalf("rollback must preserve config.json: %q", string(got))
	}
}

func TestParseAndVerifySHA256(t *testing.T) {
	data := []byte("Projecthoney Desktop Archive")
	sum := sha256.Sum256(data)
	hexDigest := hex.EncodeToString(sum[:])

	manifest := "# generated manifest\n" +
		strings.ToUpper(hexDigest) + "  ./Projecthoney-Desktop-Windows-x64.zip\n" +
		"badhash  ignored.zip\n" +
		hexDigest + " *other.bin\n"

	parsed := ParseSHA256Sums(manifest)
	if len(parsed) != 2 {
		t.Fatalf("expected 2 parsed entries, got %+v", parsed)
	}
	if parsed[ExpectedAssetName] != hexDigest {
		t.Fatalf("expected lowercase digest %q, got %q", hexDigest, parsed[ExpectedAssetName])
	}
	if parsed["other.bin"] != hexDigest {
		t.Fatalf("expected binary-mode digest %q, got %q", hexDigest, parsed["other.bin"])
	}
	if !VerifySHA256(data, strings.ToUpper(hexDigest)) {
		t.Fatalf("expected VerifySHA256 true for matching uppercase digest")
	}
	if VerifySHA256([]byte("tampered"), hexDigest) {
		t.Fatalf("expected VerifySHA256 false for tampered data")
	}
	if VerifySHA256(data, "not-a-digest") {
		t.Fatalf("expected VerifySHA256 false for invalid digest")
	}
}

func TestApplyUpdateAndTransactionSwapRollback(t *testing.T) {
	appRoot := t.TempDir()
	if err := os.WriteFile(filepath.Join(appRoot, "config.json"), []byte(`{"user":"preserve-me"}`), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(appRoot, "app.bin"), []byte("v1-app"), 0o644); err != nil {
		t.Fatal(err)
	}
	// Fake binary script that exits non-zero during --post-update-verify to exercise crash rollback.
	fakeExeName := "projecthoney-desktop-linux-amd64"
	if err := os.WriteFile(filepath.Join(appRoot, fakeExeName), []byte("#!/bin/sh\nexit 0\n"), 0o755); err != nil {
		t.Fatal(err)
	}

	newZip := buildZipBytes(t, map[string]string{
		"app.bin":     "v2-app",
		"config.json": `{"user":"clobber"}`,
	})
	sumHex := sha256Hex(newZip)
	var srvURL string
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/repos/ArxLive1/Projecthoney/releases":
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode([]githubRelease{
				{
					TagName:    "v0.9.1-alpha",
					Name:       "Projecthoney v0.9.1-alpha",
					Body:       "Auto-updater transaction test",
					Prerelease: true,
					Assets: []githubAsset{
						{Name: ExpectedAssetName, BrowserDownloadURL: srvURL + "/dl/" + ExpectedAssetName},
						{Name: ExpectedChecksumName, BrowserDownloadURL: srvURL + "/dl/" + ExpectedChecksumName},
					},
				},
			})
		case "/dl/" + ExpectedChecksumName:
			_, _ = w.Write([]byte(sumHex + "  " + ExpectedAssetName + "\n"))
		case "/dl/" + ExpectedAssetName:
			_, _ = w.Write(newZip)
		default:
			http.NotFound(w, r)
		}
	}))
	defer srv.Close()
	srvURL = srv.URL

	client := NewClient(srv.URL)
	ares, err := client.ApplyUpdate(context.Background(), "0.9.0-alpha", "alpha", appRoot, false)
	if err != nil {
		t.Fatalf("ApplyUpdate(detach=false) failed: %v", err)
	}
	if !ares.OK || ares.Mode != "prepared" || ares.ShouldExit || ares.Version != "0.9.1-alpha" {
		t.Fatalf("unexpected ApplyResult: %+v", ares)
	}
	// Verify backup_config.json written outside backup/ overwrite tree.
	bcfg, err := os.ReadFile(filepath.Join(appRoot, updatesDirName, backupConfigFile))
	if err != nil || string(bcfg) != `{"user":"preserve-me"}` {
		t.Fatalf("expected backup_config.json preserved, got %q err=%v", string(bcfg), err)
	}

	// Execute swap without relaunch -> commits cleanly and preserves live config.json.
	if err := runUpdateTransactionWithOpts(ares.TXPath, false); err != nil {
		t.Fatalf("runUpdateTransactionWithOpts(relaunch=false) failed: %v", err)
	}
	if got, _ := os.ReadFile(filepath.Join(appRoot, "app.bin")); string(got) != "v2-app" {
		t.Fatalf("expected swapped app.bin=v2-app, got %q", string(got))
	}
	if got, _ := os.ReadFile(filepath.Join(appRoot, "config.json")); string(got) != `{"user":"preserve-me"}` {
		t.Fatalf("expected live config.json preserved, got %q", string(got))
	}
	tx, err := readTransaction(ares.TXPath)
	if err != nil || tx.Phase != "committed" {
		t.Fatalf("expected tx phase committed, got %+v err=%v", tx, err)
	}

	// Prepare a second transaction whose relaunched binary crashes before commit -> auto-rollback!
	crashStaged := filepath.Join(appRoot, updatesDirName, "staged_crash")
	if err := os.MkdirAll(crashStaged, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(crashStaged, "app.bin"), []byte("v3-broken"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(crashStaged, fakeExeName), []byte("#!/bin/sh\nexit 1\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	crashTXPath := filepath.Join(appRoot, updatesDirName, "crash_tx.json")
	if err := writeTransaction(crashTXPath, UpdateTransaction{
		Version:    "0.9.2-alpha",
		AppRootDir: appRoot,
		StagedDir:  crashStaged,
		ExeName:    fakeExeName,
		Phase:      "prepared",
	}); err != nil {
		t.Fatal(err)
	}
	if err := runUpdateTransactionWithOpts(crashTXPath, true); err == nil {
		t.Fatalf("expected crash during --post-update-verify to return error and roll back")
	}
	if got, _ := os.ReadFile(filepath.Join(appRoot, "app.bin")); string(got) != "v2-app" {
		t.Fatalf("expected app.bin rolled back to v2-app, got %q", string(got))
	}
	if got, _ := os.ReadFile(filepath.Join(appRoot, "config.json")); string(got) != `{"user":"preserve-me"}` {
		t.Fatalf("expected config.json preserved across crash rollback, got %q", string(got))
	}
	crashTX, err := readTransaction(crashTXPath)
	if err != nil || crashTX.Phase != "rolled_back" {
		t.Fatalf("expected crash tx phase rolled_back, got %+v err=%v", crashTX, err)
	}
}

