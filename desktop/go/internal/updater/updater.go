// Projecthoney Desktop - Read-Only GitHub Releases Update Checker
// MIT License - Copyright (c) 2026 ARX

package updater

import (
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"strconv"
	"strings"
	"time"
)

const (
	// DefaultBaseURL is the public GitHub REST API origin.
	DefaultBaseURL = "https://api.github.com"
	// DefaultRepo is the canonical Projecthoney repository slug.
	DefaultRepo = "ArxLive1/Projecthoney"
	// ExpectedAssetName is the sole shipped native Windows desktop archive.
	ExpectedAssetName = "Projecthoney-Desktop-Windows-x64.zip"
	// ExpectedChecksumName is the SHA-256 manifest paired with releases.
	ExpectedChecksumName = "SHA256SUMS.txt"

	maxReleaseBodyBytes = 4 << 20 // 4 MiB
)

// Result represents a structured, read-only release update check response.
type Result struct {
	OK              bool   `json:"ok"`
	Channel         string `json:"channel"`
	CurrentVersion  string `json:"current_version"`
	LatestVersion   string `json:"latest_version"`
	UpdateAvailable bool   `json:"update_available"`
	AssetName       string `json:"asset_name"`
	AssetURL        string `json:"asset_url"`
	ChecksumURL     string `json:"checksum_url"`
	CheckedAt       string `json:"checked_at"`
	Message         string `json:"message"`
}

// Client queries GitHub Releases without modifying local binaries or requiring credentials.
type Client struct {
	BaseURL    string
	Repo       string
	HTTPClient *http.Client
}

// NewClient constructs a read-only update checker against baseURL (defaults to DefaultBaseURL).
func NewClient(baseURL string) *Client {
	trimmed := strings.TrimRight(strings.TrimSpace(baseURL), "/")
	if trimmed == "" {
		trimmed = DefaultBaseURL
	}
	return &Client{
		BaseURL: trimmed,
		Repo:    DefaultRepo,
		HTTPClient: &http.Client{
			Timeout: 10 * time.Second,
		},
	}
}

// CheckUpdate performs a read-only release check against GitHub Releases.
func CheckUpdate(ctx context.Context, currentVersion, channel string) Result {
	return NewClient(DefaultBaseURL).CheckUpdate(ctx, currentVersion, channel)
}

type githubAsset struct {
	Name               string `json:"name"`
	BrowserDownloadURL string `json:"browser_download_url"`
}

type githubRelease struct {
	TagName    string        `json:"tag_name"`
	Name       string        `json:"name"`
	Body       string        `json:"body"`
	Draft      bool          `json:"draft"`
	Prerelease bool          `json:"prerelease"`
	Assets     []githubAsset `json:"assets"`
}

// CheckUpdate queries /repos/ArxLive1/Projecthoney/releases, filters draft and "NOT READY"
// releases, applies channel selection (alpha, beta, stable), and compares semver+prerelease.
func (c *Client) CheckUpdate(ctx context.Context, currentVersion, channel string) Result {
	now := time.Now().UTC().Format(time.RFC3339)
	ch := strings.ToLower(strings.TrimSpace(channel))
	if ch == "" {
		ch = "alpha"
	}
	cur := strings.TrimSpace(currentVersion)
	res := Result{
		OK:             false,
		Channel:        ch,
		CurrentVersion: cur,
		AssetName:      ExpectedAssetName,
		CheckedAt:      now,
	}

	switch ch {
	case "alpha", "beta", "stable":
	default:
		res.Message = fmt.Sprintf("Unsupported update channel %q (expected alpha, beta, or stable).", ch)
		return res
	}

	if ctx == nil {
		ctx = context.Background()
	}
	baseURL := strings.TrimRight(strings.TrimSpace(c.BaseURL), "/")
	if baseURL == "" {
		baseURL = DefaultBaseURL
	}
	repo := strings.Trim(strings.TrimSpace(c.Repo), "/")
	if repo == "" {
		repo = DefaultRepo
	}
	httpClient := c.HTTPClient
	if httpClient == nil {
		httpClient = &http.Client{Timeout: 10 * time.Second}
	}

	endpoint := fmt.Sprintf("%s/repos/%s/releases", baseURL, repo)
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, endpoint, nil)
	if err != nil {
		res.Message = fmt.Sprintf("Could not build update request: %v", err)
		return res
	}
	req.Header.Set("Accept", "application/vnd.github+json")
	req.Header.Set("User-Agent", "Projecthoney-Desktop")

	resp, err := httpClient.Do(req)
	if err != nil {
		res.Message = fmt.Sprintf("Update check unreachable: %v", err)
		return res
	}
	defer resp.Body.Close()

	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		res.Message = fmt.Sprintf("GitHub Releases returned HTTP %d.", resp.StatusCode)
		return res
	}

	body, err := io.ReadAll(io.LimitReader(resp.Body, maxReleaseBodyBytes))
	if err != nil {
		res.Message = fmt.Sprintf("Could not read releases response: %v", err)
		return res
	}

	var releases []githubRelease
	if err := json.Unmarshal(body, &releases); err != nil {
		res.Message = fmt.Sprintf("Could not parse releases response: %v", err)
		return res
	}

	var bestRel *githubRelease
	var bestVer parsedVersion
	for i := range releases {
		rel := &releases[i]
		if rel.Draft {
			continue
		}
		if strings.Contains(strings.ToUpper(rel.Name), "NOT READY") ||
			strings.Contains(strings.ToUpper(rel.Body), "NOT READY") {
			continue
		}
		pv, ok := parseVersion(rel.TagName)
		if !ok {
			continue
		}
		if !releaseMatchesChannel(rel, pv, ch) {
			continue
		}
		if bestRel == nil || compareParsedVersions(pv, bestVer) > 0 {
			bestRel = rel
			bestVer = pv
		}
	}

	if bestRel == nil {
		res.OK = true
		res.Message = fmt.Sprintf("No published %s releases are currently available.", ch)
		return res
	}

	res.OK = true
	res.LatestVersion = strings.TrimPrefix(strings.TrimPrefix(strings.TrimSpace(bestRel.TagName), "v"), "V")
	for _, a := range bestRel.Assets {
		switch strings.TrimSpace(a.Name) {
		case ExpectedAssetName:
			res.AssetName = a.Name
			res.AssetURL = a.BrowserDownloadURL
		case ExpectedChecksumName:
			res.ChecksumURL = a.BrowserDownloadURL
		}
	}

	curVer, curOK := parseVersion(cur)
	if !curOK {
		res.UpdateAvailable = true
		res.Message = fmt.Sprintf("Latest %s release is %s.", ch, res.LatestVersion)
		return res
	}

	cmp := compareParsedVersions(bestVer, curVer)
	res.UpdateAvailable = cmp > 0
	if res.UpdateAvailable {
		res.Message = fmt.Sprintf("Update available on %s channel: %s (current: %s).", ch, res.LatestVersion, cur)
	} else {
		res.Message = fmt.Sprintf("You are up to date on the %s channel (%s).", ch, cur)
	}
	return res
}

type parsedVersion struct {
	major int
	minor int
	patch int
	pre   string
	tier  int // stable=4, rc=3, beta=2, alpha=1, other=0
}

func parseVersion(raw string) (parsedVersion, bool) {
	s := strings.TrimSpace(raw)
	s = strings.TrimPrefix(s, "v")
	s = strings.TrimPrefix(s, "V")
	if s == "" {
		return parsedVersion{}, false
	}
	// Strip optional build metadata (+build).
	if idx := strings.IndexByte(s, '+'); idx >= 0 {
		s = s[:idx]
	}
	var pre string
	if idx := strings.IndexByte(s, '-'); idx >= 0 {
		pre = strings.TrimSpace(s[idx+1:])
		s = s[:idx]
	}
	parts := strings.Split(s, ".")
	if len(parts) < 2 || len(parts) > 3 {
		return parsedVersion{}, false
	}
	nums := [3]int{}
	for i, part := range parts {
		n, err := strconv.Atoi(part)
		if err != nil || n < 0 {
			return parsedVersion{}, false
		}
		nums[i] = n
	}
	return parsedVersion{
		major: nums[0],
		minor: nums[1],
		patch: nums[2],
		pre:   pre,
		tier:  prereleaseTier(pre),
	}, true
}

func prereleaseTier(pre string) int {
	p := strings.ToLower(strings.TrimSpace(pre))
	if p == "" {
		return 4 // stable
	}
	first := strings.SplitN(p, ".", 2)[0]
	switch {
	case first == "rc" || strings.HasPrefix(first, "rc"):
		return 3
	case first == "beta" || strings.HasPrefix(first, "beta"):
		return 2
	case first == "alpha" || strings.HasPrefix(first, "alpha"):
		return 1
	default:
		return 0
	}
}

func releaseMatchesChannel(rel *githubRelease, pv parsedVersion, channel string) bool {
	isStable := !rel.Prerelease && pv.pre == ""
	switch channel {
	case "stable":
		return isStable
	case "beta":
		return isStable || pv.tier >= 2
	case "alpha":
		return true
	default:
		return false
	}
}

func compareParsedVersions(a, b parsedVersion) int {
	if a.major != b.major {
		return compareInt(a.major, b.major)
	}
	if a.minor != b.minor {
		return compareInt(a.minor, b.minor)
	}
	if a.patch != b.patch {
		return compareInt(a.patch, b.patch)
	}
	if a.tier != b.tier {
		return compareInt(a.tier, b.tier)
	}
	if a.pre == b.pre {
		return 0
	}
	aParts := strings.Split(strings.ToLower(a.pre), ".")
	bParts := strings.Split(strings.ToLower(b.pre), ".")
	limit := min(len(aParts), len(bParts))
	for i := 0; i < limit; i++ {
		if aParts[i] == bParts[i] {
			continue
		}
		ai, aErr := strconv.Atoi(aParts[i])
		bi, bErr := strconv.Atoi(bParts[i])
		if aErr == nil && bErr == nil {
			return compareInt(ai, bi)
		}
		if aErr == nil {
			return -1
		}
		if bErr == nil {
			return 1
		}
		if aParts[i] < bParts[i] {
			return -1
		}
		return 1
	}
	return compareInt(len(aParts), len(bParts))
}

func compareInt(a, b int) int {
	if a < b {
		return -1
	}
	if a > b {
		return 1
	}
	return 0
}

// ParseSHA256Sums parses sha256sum-formatted manifest text into a filename -> lowercase hex map.
func ParseSHA256Sums(text string) map[string]string {
	sums := make(map[string]string)
	for _, rawLine := range strings.Split(text, "\n") {
		line := strings.TrimSpace(rawLine)
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		fields := strings.Fields(line)
		if len(fields) < 2 {
			continue
		}
		digest := strings.ToLower(fields[0])
		if len(digest) != 64 {
			continue
		}
		if _, err := hex.DecodeString(digest); err != nil {
			continue
		}
		name := strings.TrimSpace(strings.TrimPrefix(fields[1], "*"))
		name = strings.TrimPrefix(name, "./")
		if name == "" {
			continue
		}
		sums[name] = digest
	}
	return sums
}

// VerifySHA256 checks data's SHA-256 digest against expectedHex in constant time.
func VerifySHA256(data []byte, expectedHex string) bool {
	want := strings.ToLower(strings.TrimSpace(expectedHex))
	if len(want) != 64 {
		return false
	}
	if _, err := hex.DecodeString(want); err != nil {
		return false
	}
	sum := sha256.Sum256(data)
	got := hex.EncodeToString(sum[:])
	return subtle.ConstantTimeCompare([]byte(got), []byte(want)) == 1
}
