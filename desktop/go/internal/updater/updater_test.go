// Projecthoney Desktop - Updater Unit Tests
// MIT License - Copyright (c) 2026 ARX

package updater

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/http/httptest"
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

	// Alpha channel sees v0.6.0-beta.1 as newer than v0.6.0-alpha (beta > alpha).
	res := client.CheckUpdate(context.Background(), "0.6.0-alpha", "alpha")
	if !res.OK || !res.UpdateAvailable || res.LatestVersion != "0.6.0-beta.1" {
		t.Fatalf("unexpected alpha result: %+v", res)
	}
	if res.AssetURL != "https://example.test/0.6.0-beta.1.zip" || res.ChecksumURL != "https://example.test/0.6.0-beta.1.sums" {
		t.Fatalf("unexpected asset/checksum URLs: %+v", res)
	}

	// Beta channel skips alpha, picks v0.6.0-beta.1.
	res = client.CheckUpdate(context.Background(), "0.6.0-beta.1", "beta")
	if !res.OK || res.UpdateAvailable || res.LatestVersion != "0.6.0-beta.1" {
		t.Fatalf("unexpected beta result: %+v", res)
	}

	// Stable channel ignores prereleases and draft/NOT READY, picks v0.5.0.
	res = client.CheckUpdate(context.Background(), "0.4.9", "stable")
	if !res.OK || !res.UpdateAvailable || res.LatestVersion != "0.5.0" {
		t.Fatalf("unexpected stable result: %+v", res)
	}
	if res.AssetURL != "https://example.test/0.5.0.zip" {
		t.Fatalf("expected stable asset URL, got %q", res.AssetURL)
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

	// Closed server simulates unreachable network.
	res = client.CheckUpdate(context.Background(), "0.6.0-alpha", "alpha")
	if res.OK || !strings.Contains(strings.ToLower(res.Message), "unreachable") {
		t.Fatalf("expected graceful unreachable error, got %+v", res)
	}

	// Unsupported channel.
	res = client.CheckUpdate(context.Background(), "0.6.0-alpha", "nightly")
	if res.OK || !strings.Contains(strings.ToLower(res.Message), "unsupported") {
		t.Fatalf("expected unsupported channel error, got %+v", res)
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
