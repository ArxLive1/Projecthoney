// Projecthoney Desktop - Bee Swarm Simulator Wiki & Cross-Macro Sync
// MIT License - Copyright (c) 2026 ARX

package wikisync

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"time"
)

const (
	// DefaultWikiURL queries the Bee Swarm Simulator Fandom MediaWiki API for Updates & Beesmas pages.
	DefaultWikiURL = "https://bee-swarm-simulator.fandom.com/api.php?action=query&titles=Updates|Beesmas&prop=revisions&rvprop=timestamp|comment&format=json"
	// DefaultGitHubBaseURL is the public GitHub REST API origin.
	DefaultGitHubBaseURL = "https://api.github.com"
	// DefaultCacheFileName is the local JSON cache filename stored alongside local_account.json.
	DefaultCacheFileName = "wiki_sync_cache.json"

	defaultTimeout     = 5 * time.Second
	maxWikiRespBytes   = 1 << 20 // 1 MiB
	maxGitHubRespBytes = 512 << 10
)

// MacroRepo defines a public reference macro repository tracked for BSS patch alignment.
type MacroRepo struct {
	Name string
	Repo string
}

// MacroRef records the latest published release metadata for a cross-macro reference.
type MacroRef struct {
	Name        string `json:"name"`
	Repo        string `json:"repo"`
	LatestTag   string `json:"latest_tag"`
	PublishedAt string `json:"published_at"`
	Summary     string `json:"summary"`
	URL         string `json:"url"`
}

// Report describes the latest live or cached BSS Wiki + cross-macro compatibility snapshot.
type Report struct {
	OK                  bool       `json:"ok"`
	SyncedAt            string     `json:"synced_at"`
	LiveSource          bool       `json:"live_source"`
	LatestBSSPatch      string     `json:"latest_bss_patch"`
	BeesmasActive       bool       `json:"beesmas_active"`
	CrossMacroRefs      []MacroRef `json:"cross_macro_refs"`
	CompatibilityStatus string     `json:"compatibility_status"`
	Notes               []string   `json:"notes"`
	Summary             string     `json:"summary"`
}

// Client fetches read-only BSS Wiki and cross-macro release metadata with offline fallback.
type Client struct {
	WikiURL       string
	GitHubBaseURL string
	MacroRepos    []MacroRepo
	CachePath     string
	HTTPClient    *http.Client
}

// DefaultMacroRepos returns the tracked public Bee Swarm macro reference repos.
func DefaultMacroRepos() []MacroRepo {
	return []MacroRepo{
		{Name: "Revolution Macro", Repo: "nosyliam/revolution-macro"},
		{Name: "Natro Macro", Repo: "NatroTeam/NatroMacro"},
	}
}

// NewClient constructs a read-only wiki sync client backed by cachePath (empty for in-memory only).
func NewClient(cachePath string) *Client {
	return &Client{
		WikiURL:       DefaultWikiURL,
		GitHubBaseURL: DefaultGitHubBaseURL,
		MacroRepos:    DefaultMacroRepos(),
		CachePath:     strings.TrimSpace(cachePath),
		HTTPClient: &http.Client{
			Timeout: defaultTimeout,
		},
	}
}

// DefaultBaselineReport returns the bundled offline 2026 Beesmas/BSS compatibility baseline.
func DefaultBaselineReport() Report {
	return Report{
		OK:             true,
		SyncedAt:       "2026-12-25T00:00:00Z",
		LiveSource:     false,
		LatestBSSPatch: "2026-12-25 (Beesmas 2026 Baseline)",
		BeesmasActive:  true,
		CrossMacroRefs: []MacroRef{
			{
				Name:        "Revolution Macro",
				Repo:        "nosyliam/revolution-macro",
				LatestTag:   "baseline-2026",
				PublishedAt: "2026-12-25T00:00:00Z",
				Summary:     "Baseline reference for Beesmas 2026 field patterns and AI token gathering.",
				URL:         "https://github.com/nosyliam/revolution-macro/releases",
			},
			{
				Name:        "Natro Macro",
				Repo:        "NatroTeam/NatroMacro",
				LatestTag:   "baseline-2026",
				PublishedAt: "2026-12-25T00:00:00Z",
				Summary:     "Baseline reference for planter nectar cycles and Beesmas station timers.",
				URL:         "https://github.com/NatroTeam/NatroMacro/releases",
			},
		},
		CompatibilityStatus: "aligned",
		Notes: []string{
			"Bundled 2026 Beesmas baseline loaded (offline-ready).",
			"Beesmas 2026 stations, Bloom/Snowflake detection, and classic gather patterns aligned.",
		},
		Summary: "Using bundled Beesmas 2026 baseline (aligned). Click Sync Now when online to check live BSS Wiki & release updates.",
	}
}

// LoadCached reads the cached wiki sync report from CachePath or falls back to DefaultBaselineReport().
func (c *Client) LoadCached() Report {
	if c != nil && c.CachePath != "" {
		if data, err := os.ReadFile(c.CachePath); err == nil {
			var rep Report
			if json.Unmarshal(data, &rep) == nil && rep.SyncedAt != "" {
				rep.OK = true
				if rep.CrossMacroRefs == nil {
					rep.CrossMacroRefs = []MacroRef{}
				}
				if rep.Notes == nil {
					rep.Notes = []string{}
				}
				return rep
			}
		}
	}
	return DefaultBaselineReport()
}

// Sync queries the BSS Wiki MediaWiki API and tracked public GitHub macro releases.
// Falls back cleanly to the local cache or bundled 2026 baseline when offline.
func (c *Client) Sync(ctx context.Context) Report {
	if ctx == nil {
		ctx = context.Background()
	}
	httpClient := c.HTTPClient
	if httpClient == nil {
		httpClient = &http.Client{Timeout: defaultTimeout}
	}
	wikiURL := strings.TrimSpace(c.WikiURL)
	if wikiURL == "" {
		wikiURL = DefaultWikiURL
	}
	ghBase := strings.TrimRight(strings.TrimSpace(c.GitHubBaseURL), "/")
	if ghBase == "" {
		ghBase = DefaultGitHubBaseURL
	}
	repos := c.MacroRepos
	if len(repos) == 0 {
		repos = DefaultMacroRepos()
	}

	now := time.Now().UTC().Format(time.RFC3339)
	rep := Report{
		OK:                  true,
		SyncedAt:            now,
		LiveSource:          false,
		LatestBSSPatch:      "2026-12-25 (Beesmas 2026 Baseline)",
		BeesmasActive:       true,
		CrossMacroRefs:      make([]MacroRef, 0, len(repos)),
		CompatibilityStatus: "aligned",
		Notes:               make([]string, 0, 6),
	}

	liveOK := false
	reviewNeeded := false

	// 1. Query BSS Wiki Updates & Beesmas revisions.
	if patchLabel, beesmasActive, comment, err := fetchWikiInfo(ctx, httpClient, wikiURL); err == nil {
		liveOK = true
		if patchLabel != "" {
			rep.LatestBSSPatch = patchLabel
		}
		rep.BeesmasActive = beesmasActive
		if comment != "" {
			rep.Notes = append(rep.Notes, "Wiki revision: "+truncateText(comment, 140))
			if needsReview(comment) {
				reviewNeeded = true
			}
		} else {
			rep.Notes = append(rep.Notes, "BSS Wiki revision metadata synced.")
		}
	} else {
		rep.Notes = append(rep.Notes, "BSS Wiki unreachable ("+truncateText(err.Error(), 90)+"); keeping baseline patch info.")
	}

	// 2. Query cross-macro latest releases.
	for _, mr := range repos {
		ref, body, err := fetchMacroRelease(ctx, httpClient, ghBase, mr)
		if err == nil {
			liveOK = true
			rep.CrossMacroRefs = append(rep.CrossMacroRefs, ref)
			if needsReview(ref.LatestTag + " " + body) {
				reviewNeeded = true
			}
		} else {
			rep.CrossMacroRefs = append(rep.CrossMacroRefs, fallbackMacroRef(mr))
			rep.Notes = append(rep.Notes, mr.Name+" release check unavailable; showing baseline reference.")
		}
	}

	if !liveOK {
		cached := c.LoadCached()
		cached.OK = true
		cached.LiveSource = false
		if cached.Notes == nil {
			cached.Notes = []string{}
		}
		offlineNote := "Offline fallback active — using cached/baseline BSS intelligence."
		hasNote := false
		for _, n := range cached.Notes {
			if n == offlineNote {
				hasNote = true
				break
			}
		}
		if !hasNote {
			cached.Notes = append(cached.Notes, offlineNote)
		}
		cached.Summary = fmt.Sprintf("Offline fallback (%s) — %s.", cached.LatestBSSPatch, cached.CompatibilityStatus)
		return cached
	}

	rep.LiveSource = true
	if reviewNeeded {
		rep.CompatibilityStatus = "review_recommended"
		rep.Summary = fmt.Sprintf("Live sync complete (%s): review recommended after recent game/macro changes.", rep.LatestBSSPatch)
	} else {
		rep.CompatibilityStatus = "aligned"
		rep.Summary = fmt.Sprintf("Live sync complete (%s): Projecthoney config and patterns look aligned.", rep.LatestBSSPatch)
	}

	if c.CachePath != "" {
		_ = saveAtomicJSON(c.CachePath, rep)
	}
	return rep
}

type wikiAPIResponse struct {
	Query struct {
		Pages map[string]struct {
			Title     string `json:"title"`
			Revisions []struct {
				Timestamp string `json:"timestamp"`
				Comment   string `json:"comment"`
			} `json:"revisions"`
		} `json:"pages"`
	} `json:"query"`
}

func fetchWikiInfo(ctx context.Context, client *http.Client, url string) (patchLabel string, beesmasActive bool, latestComment string, err error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
	if err != nil {
		return "", true, "", err
	}
	req.Header.Set("User-Agent", "Projecthoney-Desktop/0.8 (ARX)")
	req.Header.Set("Accept", "application/json")

	resp, err := client.Do(req)
	if err != nil {
		return "", true, "", err
	}
	defer resp.Body.Close()

	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return "", true, "", fmt.Errorf("HTTP %d", resp.StatusCode)
	}
	data, err := io.ReadAll(io.LimitReader(resp.Body, maxWikiRespBytes))
	if err != nil {
		return "", true, "", err
	}

	var parsed wikiAPIResponse
	if err := json.Unmarshal(data, &parsed); err != nil {
		return "", true, "", fmt.Errorf("invalid wiki JSON: %w", err)
	}

	latestTS := ""
	beesmasActive = true
	for _, page := range parsed.Query.Pages {
		if len(page.Revisions) == 0 {
			continue
		}
		rev := page.Revisions[0]
		if rev.Timestamp > latestTS {
			latestTS = rev.Timestamp
			latestComment = strings.TrimSpace(rev.Comment)
			datePart := rev.Timestamp
			if len(datePart) >= 10 {
				datePart = datePart[:10]
			}
			patchLabel = fmt.Sprintf("%s (%s)", datePart, strings.TrimSpace(page.Title))
		}
		if strings.EqualFold(strings.TrimSpace(page.Title), "Beesmas") {
			commentLower := strings.ToLower(rev.Comment)
			if strings.Contains(commentLower, "ended") || strings.Contains(commentLower, "over") {
				beesmasActive = false
			} else {
				beesmasActive = true
			}
		}
	}
	if patchLabel == "" {
		return "", beesmasActive, "", fmt.Errorf("wiki response contained no revisions")
	}
	return patchLabel, beesmasActive, latestComment, nil
}

type githubLatestRelease struct {
	TagName     string `json:"tag_name"`
	Name        string `json:"name"`
	PublishedAt string `json:"published_at"`
	Body        string `json:"body"`
	HTMLURL     string `json:"html_url"`
}

func fetchMacroRelease(ctx context.Context, client *http.Client, ghBase string, mr MacroRepo) (MacroRef, string, error) {
	endpoint := fmt.Sprintf("%s/repos/%s/releases/latest", ghBase, strings.Trim(strings.TrimSpace(mr.Repo), "/"))
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, endpoint, nil)
	if err != nil {
		return MacroRef{}, "", err
	}
	req.Header.Set("Accept", "application/vnd.github+json")
	req.Header.Set("User-Agent", "Projecthoney-Desktop/0.8 (ARX)")

	resp, err := client.Do(req)
	if err != nil {
		return MacroRef{}, "", err
	}
	defer resp.Body.Close()
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return MacroRef{}, "", fmt.Errorf("HTTP %d", resp.StatusCode)
	}
	data, err := io.ReadAll(io.LimitReader(resp.Body, maxGitHubRespBytes))
	if err != nil {
		return MacroRef{}, "", err
	}
	var rel githubLatestRelease
	if err := json.Unmarshal(data, &rel); err != nil {
		return MacroRef{}, "", fmt.Errorf("invalid release JSON: %w", err)
	}
	summary := firstLineSummary(rel.Body, rel.Name)
	url := strings.TrimSpace(rel.HTMLURL)
	if url == "" {
		url = fmt.Sprintf("https://github.com/%s/releases", mr.Repo)
	}
	return MacroRef{
		Name:        mr.Name,
		Repo:        mr.Repo,
		LatestTag:   strings.TrimSpace(rel.TagName),
		PublishedAt: strings.TrimSpace(rel.PublishedAt),
		Summary:     summary,
		URL:         url,
	}, rel.Body, nil
}

func fallbackMacroRef(mr MacroRepo) MacroRef {
	return MacroRef{
		Name:        mr.Name,
		Repo:        mr.Repo,
		LatestTag:   "offline-baseline",
		PublishedAt: "2026-12-25T00:00:00Z",
		Summary:     "Using offline baseline reference (live GitHub release unreachable).",
		URL:         fmt.Sprintf("https://github.com/%s/releases", mr.Repo),
	}
}

func needsReview(text string) bool {
	lower := strings.ToLower(text)
	for _, kw := range []string{"breaking", "layout", "redesign", "menu change", "ui change", "hotfix", "major patch"} {
		if strings.Contains(lower, kw) {
			return true
		}
	}
	return false
}

func firstLineSummary(body, fallback string) string {
	for _, raw := range strings.Split(strings.ReplaceAll(body, "\r\n", "\n"), "\n") {
		line := strings.TrimSpace(raw)
		if line == "" || line == "---" || strings.HasPrefix(line, "```") {
			continue
		}
		line = strings.TrimLeft(line, "#*-• ")
		line = strings.TrimSpace(line)
		if line != "" {
			return truncateText(line, 160)
		}
	}
	if strings.TrimSpace(fallback) != "" {
		return truncateText(strings.TrimSpace(fallback), 160)
	}
	return "Latest release metadata synced."
}

func truncateText(s string, maxLen int) string {
	if len(s) <= maxLen {
		return s
	}
	return strings.TrimSpace(s[:maxLen-1]) + "…"
}

func saveAtomicJSON(path string, v any) error {
	payload, err := json.MarshalIndent(v, "", "  ")
	if err != nil {
		return err
	}
	payload = append(payload, '\n')
	dir := filepath.Dir(path)
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return err
	}
	tmp, err := os.CreateTemp(dir, ".wiki-sync-*.tmp")
	if err != nil {
		return err
	}
	tmpPath := tmp.Name()
	cleanup := true
	defer func() {
		if cleanup {
			_ = os.Remove(tmpPath)
		}
	}()
	if _, err := tmp.Write(payload); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Sync(); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	_ = os.Chmod(tmpPath, 0o600)
	if err := os.Rename(tmpPath, path); err != nil {
		return err
	}
	cleanup = false
	return nil
}
