// Projecthoney Desktop - Wiki Sync Unit Tests
// MIT License - Copyright (c) 2026 ARX

package wikisync

import (
	"context"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"strings"
	"testing"
)

func TestWikiSyncLiveMockCacheAndOfflineFallback(t *testing.T) {
	wikiSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{
			"query": {
				"pages": {
					"1": {"title":"Updates","revisions":[{"timestamp":"2026-12-28T18:00:00Z","comment":"Beesmas 2026 patch hotfix and menu note"}]},
					"2": {"title":"Beesmas","revisions":[{"timestamp":"2026-12-27T12:00:00Z","comment":"Active Beesmas quests updated"}]}
				}
			}
		}`))
	}))
	defer wikiSrv.Close()

	ghSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		switch r.URL.Path {
		case "/repos/nosyliam/revolution-macro/releases/latest":
			_, _ = w.Write([]byte(`{"tag_name":"v2.1.0","name":"Revo 2.1","published_at":"2026-12-27T00:00:00Z","body":"## Notes\n- Updated AI field paths","html_url":"https://github.com/nosyliam/revolution-macro/releases/tag/v2.1.0"}`))
		case "/repos/NatroTeam/NatroMacro/releases/latest":
			_, _ = w.Write([]byte(`{"tag_name":"v1.9.4","name":"Natro 1.9.4","published_at":"2026-12-26T00:00:00Z","body":"Beesmas stations tweak","html_url":"https://github.com/NatroTeam/NatroMacro/releases/tag/v1.9.4"}`))
		default:
			http.NotFound(w, r)
		}
	}))
	defer ghSrv.Close()

	cachePath := filepath.Join(t.TempDir(), DefaultCacheFileName)
	client := NewClient(cachePath)
	client.WikiURL = wikiSrv.URL
	client.GitHubBaseURL = ghSrv.URL

	// 1. Live sync populates fields, detects "hotfix" -> review_recommended, and writes cache.
	rep := client.Sync(context.Background())
	if !rep.OK || !rep.LiveSource || !rep.BeesmasActive {
		t.Fatalf("expected live beesmas report, got %+v", rep)
	}
	if !strings.Contains(rep.LatestBSSPatch, "2026-12-28") {
		t.Fatalf("unexpected latest BSS patch: %q", rep.LatestBSSPatch)
	}
	if rep.CompatibilityStatus != "review_recommended" {
		t.Fatalf("expected review_recommended for hotfix comment, got %q", rep.CompatibilityStatus)
	}
	if len(rep.CrossMacroRefs) != 2 || rep.CrossMacroRefs[0].LatestTag != "v2.1.0" || rep.CrossMacroRefs[1].LatestTag != "v1.9.4" {
		t.Fatalf("unexpected cross macro refs: %+v", rep.CrossMacroRefs)
	}

	// 2. LoadCached returns the persisted live report.
	cached := client.LoadCached()
	if !cached.OK || cached.LatestBSSPatch != rep.LatestBSSPatch || cached.CrossMacroRefs[0].LatestTag != "v2.1.0" {
		t.Fatalf("LoadCached mismatch: %+v", cached)
	}

	// 3. Offline fallback preserves cached patch metadata instead of overwriting it.
	wikiSrv.Close()
	ghSrv.Close()
	offline := client.Sync(context.Background())
	if !offline.OK || offline.LiveSource {
		t.Fatalf("expected OK=true LiveSource=false offline fallback, got %+v", offline)
	}
	if offline.LatestBSSPatch != rep.LatestBSSPatch {
		t.Fatalf("expected offline fallback to retain cached patch %q, got %q", rep.LatestBSSPatch, offline.LatestBSSPatch)
	}
	if !strings.Contains(strings.ToLower(offline.Summary), "offline fallback") {
		t.Fatalf("expected offline fallback summary, got %q", offline.Summary)
	}

	// 4. Fresh client with no cache returns bundled baseline report cleanly.
	fresh := NewClient(filepath.Join(t.TempDir(), "missing.json"))
	fresh.WikiURL = wikiSrv.URL
	fresh.GitHubBaseURL = ghSrv.URL
	base := fresh.Sync(context.Background())
	if !base.OK || base.LiveSource || !base.BeesmasActive || base.CompatibilityStatus != "aligned" {
		t.Fatalf("unexpected baseline offline report: %+v", base)
	}
	if len(base.CrossMacroRefs) != 2 {
		t.Fatalf("expected 2 baseline cross-macro refs, got %+v", base.CrossMacroRefs)
	}
}
