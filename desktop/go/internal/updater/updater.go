// Projecthoney Desktop - Release Update Checker, Local Staging & Rollback
// MIT License - Copyright (c) 2026 ARX

package updater

import (
	"archive/zip"
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"path"
	"path/filepath"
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

	defaultHTTPTimeout           = 8 * time.Second
	defaultDownloadTimeout       = 10 * time.Minute
	defaultResponseHeaderTimeout = 15 * time.Second
	maxReleaseBodyBytes          = 4 << 20   // 4 MiB
	maxChecksumBytes             = 256 << 10 // 256 KiB
	maxZipDownloadBytes          = 256 << 20 // 256 MiB
	maxUncompressedBytes         = 512 << 20 // 512 MiB
	updatesDirName               = "updates"
	stagedSubdirName             = "staged"
	backupSubdirName             = "backup"
	downloadsSubdirName          = "downloads"
	stagedManifestFile           = "staged_manifest.json"
	applyStagedScriptFile        = "apply-staged-update.bat"
)

// Result represents a structured, read-only release update check response.
type Result struct {
	OK              bool   `json:"ok"`
	Channel         string `json:"channel"`
	CurrentVersion  string `json:"current_version"`
	LatestVersion   string `json:"latest_version"`
	UpdateAvailable bool   `json:"update_available"`
	Urgency         string `json:"urgency"`
	Recommendation  string `json:"recommendation"`
	Summary         string `json:"summary"`
	StagedVersion   string `json:"staged_version,omitempty"`
	CanRollback     bool   `json:"can_rollback"`
	AssetName       string `json:"asset_name"`
	AssetURL        string `json:"asset_url"`
	ChecksumURL     string `json:"checksum_url"`
	CheckedAt       string `json:"checked_at"`
	Message         string `json:"message"`
}

// StageResult describes a verified, locally staged release update and backup snapshot.
type StageResult struct {
	OK            bool     `json:"ok"`
	Version       string   `json:"version"`
	Channel       string   `json:"channel"`
	Urgency       string   `json:"urgency"`
	StagedDir     string   `json:"staged_dir"`
	BackupDir     string   `json:"backup_dir"`
	ApplyScript   string   `json:"apply_script"`
	ManifestPath  string   `json:"manifest_path"`
	SHA256        string   `json:"sha256"`
	FilesStaged   int      `json:"files_staged"`
	FilesBackedUp int      `json:"files_backed_up"`
	SkippedFiles  []string `json:"skipped_files,omitempty"`
	StagedAt      string   `json:"staged_at"`
	Message       string   `json:"message"`
}

// RollbackResult describes restoring the prior backup snapshot while preserving config.json.
type RollbackResult struct {
	OK            bool   `json:"ok"`
	RestoredFiles int    `json:"restored_files"`
	BackupDir     string `json:"backup_dir"`
	RolledBackAt  string `json:"rolled_back_at"`
	Message       string `json:"message"`
}

type stagedManifest struct {
	Version      string   `json:"version"`
	Channel      string   `json:"channel"`
	Urgency      string   `json:"urgency"`
	SHA256       string   `json:"sha256"`
	StagedDir    string   `json:"staged_dir"`
	BackupDir    string   `json:"backup_dir"`
	ApplyScript  string   `json:"apply_script"`
	FilesStaged  int      `json:"files_staged"`
	SkippedFiles []string `json:"skipped_files,omitempty"`
	StagedAt     string   `json:"staged_at"`
}

// Client queries GitHub Releases and stages SHA-256-verified archives locally.
type Client struct {
	BaseURL        string
	Repo           string
	HTTPClient     *http.Client
	TransferClient *http.Client
}

// NewClient constructs an update client with split metadata (8s) and archive transfer (10m) timeouts.
func NewClient(baseURL string) *Client {
	trimmed := strings.TrimRight(strings.TrimSpace(baseURL), "/")
	if trimmed == "" {
		trimmed = DefaultBaseURL
	}
	transferTransport := &http.Transport{
		ResponseHeaderTimeout: defaultResponseHeaderTimeout,
	}
	return &Client{
		BaseURL: trimmed,
		Repo:    DefaultRepo,
		HTTPClient: &http.Client{
			Timeout: defaultHTTPTimeout,
		},
		TransferClient: &http.Client{
			Timeout:   defaultDownloadTimeout,
			Transport: transferTransport,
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

func (c *Client) httpClient() *http.Client {
	if c.HTTPClient != nil {
		return c.HTTPClient
	}
	return &http.Client{Timeout: defaultHTTPTimeout}
}

func (c *Client) transferHTTPClient() *http.Client {
	if c.TransferClient != nil {
		return c.TransferClient
	}
	if c.HTTPClient != nil {
		return c.HTTPClient
	}
	return &http.Client{
		Timeout:   defaultDownloadTimeout,
		Transport: &http.Transport{ResponseHeaderTimeout: defaultResponseHeaderTimeout},
	}
}

// ReadStagedState checks <appRootDir>/updates for staged_manifest.json and backup files.
func ReadStagedState(appRootDir string) (stagedVersion string, canRollback bool) {
	root := strings.TrimSpace(appRootDir)
	if root == "" {
		return "", false
	}
	updatesDir := filepath.Join(root, updatesDirName)
	manifestPath := filepath.Join(updatesDir, stagedManifestFile)
	if data, err := os.ReadFile(manifestPath); err == nil {
		var m stagedManifest
		if json.Unmarshal(data, &m) == nil {
			stagedVersion = strings.TrimSpace(m.Version)
		}
	}
	backupDir := filepath.Join(updatesDir, backupSubdirName)
	if hasRegularFile(backupDir) {
		canRollback = true
	}
	return stagedVersion, canRollback
}

// PopulateLocalState annotates res with locally staged version and rollback availability.
func PopulateLocalState(res *Result, appRootDir string) {
	if res == nil {
		return
	}
	stagedVer, canRollback := ReadStagedState(appRootDir)
	res.StagedVersion = stagedVer
	res.CanRollback = canRollback
}

// CheckUpdate queries /repos/ArxLive1/Projecthoney/releases, filters draft and "NOT READY"
// releases, applies channel selection (alpha, beta, stable), classifies urgency, and compares semver+prerelease.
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
		Urgency:        "none",
		Recommendation: "Up to date — no action needed.",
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

	endpoint := fmt.Sprintf("%s/repos/%s/releases", baseURL, repo)
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, endpoint, nil)
	if err != nil {
		res.Message = fmt.Sprintf("Could not build update request: %v", err)
		return res
	}
	req.Header.Set("Accept", "application/vnd.github+json")
	req.Header.Set("User-Agent", "Projecthoney-Desktop")

	resp, err := c.httpClient().Do(req)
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
	res.Summary = extractSummary(bestRel.Body, bestRel.Name)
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
		res.Urgency, res.Recommendation = classifyUrgency(true, bestRel.Name, bestRel.Body)
		res.Message = fmt.Sprintf("Latest %s release is %s.", ch, res.LatestVersion)
		return res
	}

	cmp := compareParsedVersions(bestVer, curVer)
	res.UpdateAvailable = cmp > 0
	res.Urgency, res.Recommendation = classifyUrgency(res.UpdateAvailable, bestRel.Name, bestRel.Body)
	if res.UpdateAvailable {
		res.Message = fmt.Sprintf("Update available on %s channel: %s (current: %s).", ch, res.LatestVersion, cur)
	} else {
		res.Message = fmt.Sprintf("You are up to date on the %s channel (%s).", ch, cur)
	}
	return res
}

func classifyUrgency(updateAvailable bool, title, body string) (urgency, recommendation string) {
	if !updateAvailable {
		return "none", "Up to date — no action needed."
	}
	combined := strings.ToLower(title + " " + body)
	for _, kw := range []string{"critical", "security", "click", "freeze", "crash"} {
		if strings.Contains(combined, kw) {
			return "critical_fix", "Install soon — includes critical stability, security, or click fixes."
		}
	}
	for _, kw := range []string{"beesmas", "roblox", "patch", "update", "compat"} {
		if strings.Contains(combined, kw) {
			return "game_patch", "Recommended — aligns with recent Roblox/Beesmas patches."
		}
	}
	return "optional", "Optional update — stage locally whenever convenient."
}

func extractSummary(body, title string) string {
	lines := make([]string, 0, 2)
	for _, raw := range strings.Split(strings.ReplaceAll(body, "\r\n", "\n"), "\n") {
		line := strings.TrimSpace(raw)
		if line == "" || line == "---" || strings.HasPrefix(line, "```") || strings.HasPrefix(line, "#") {
			continue
		}
		line = strings.TrimLeft(line, "*-• ")
		line = strings.TrimSpace(line)
		if line == "" {
			continue
		}
		lines = append(lines, line)
		if len(lines) >= 2 {
			break
		}
	}
	if len(lines) == 0 {
		if clean := strings.TrimSpace(title); clean != "" {
			return truncateSummary(clean, 220)
		}
		return ""
	}
	return truncateSummary(strings.Join(lines, " "), 220)
}

func truncateSummary(s string, maxLen int) string {
	if len(s) <= maxLen {
		return s
	}
	return strings.TrimSpace(s[:maxLen-1]) + "…"
}

func sanitizeVersionSegment(v string) (string, error) {
	clean := strings.TrimSpace(v)
	if clean == "" {
		return "", errors.New("empty release version")
	}
	var b strings.Builder
	for i := 0; i < len(clean); i++ {
		ch := clean[i]
		if (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') || ch == '.' || ch == '_' || ch == '-' {
			b.WriteByte(ch)
		} else {
			return "", fmt.Errorf("invalid character in release version %q", v)
		}
	}
	out := b.String()
	if out == "." || out == ".." || strings.Contains(out, "..") {
		return "", fmt.Errorf("unsafe release version %q", v)
	}
	return out, nil
}

func (c *Client) downloadBytes(ctx context.Context, rawURL string, maxBytes int64) ([]byte, error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, rawURL, nil)
	if err != nil {
		return nil, err
	}
	req.Header.Set("User-Agent", "Projecthoney-Desktop")
	resp, err := c.httpClient().Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return nil, fmt.Errorf("download returned HTTP %d", resp.StatusCode)
	}
	limited := io.LimitReader(resp.Body, maxBytes+1)
	data, err := io.ReadAll(limited)
	if err != nil {
		return nil, err
	}
	if int64(len(data)) > maxBytes {
		return nil, fmt.Errorf("download exceeded safety limit of %d bytes", maxBytes)
	}
	return data, nil
}

func (c *Client) downloadToFile(ctx context.Context, rawURL, destPath string, maxBytes int64) (string, int64, error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, rawURL, nil)
	if err != nil {
		return "", 0, err
	}
	req.Header.Set("User-Agent", "Projecthoney-Desktop")
	resp, err := c.transferHTTPClient().Do(req)
	if err != nil {
		return "", 0, err
	}
	defer resp.Body.Close()
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return "", 0, fmt.Errorf("download returned HTTP %d", resp.StatusCode)
	}
	if err := os.MkdirAll(filepath.Dir(destPath), 0o755); err != nil {
		return "", 0, err
	}
	partPath := destPath + ".part"
	out, err := os.OpenFile(partPath, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0o644)
	if err != nil {
		return "", 0, err
	}
	hasher := sha256.New()
	limited := io.LimitReader(resp.Body, maxBytes+1)
	tee := io.TeeReader(limited, hasher)
	buf := make([]byte, 64*1024)
	written, copyErr := io.CopyBuffer(out, tee, buf)
	closeErr := out.Close()
	if copyErr != nil {
		_ = os.Remove(partPath)
		return "", 0, copyErr
	}
	if closeErr != nil {
		_ = os.Remove(partPath)
		return "", 0, closeErr
	}
	if written > maxBytes {
		_ = os.Remove(partPath)
		return "", 0, fmt.Errorf("download exceeded safety limit of %d bytes", maxBytes)
	}
	if err := os.Rename(partPath, destPath); err != nil {
		_ = os.Remove(partPath)
		return "", 0, err
	}
	return hex.EncodeToString(hasher.Sum(nil)), written, nil
}

// validateZipEntryPath rejects absolute paths, drive letters, backslashes escaping root, and "..".
func validateZipEntryPath(rawName string) (string, error) {
	if rawName == "" || strings.ContainsRune(rawName, '\x00') {
		return "", fmt.Errorf("invalid zip entry name %q", rawName)
	}
	if strings.HasPrefix(rawName, "/") || strings.HasPrefix(rawName, `\`) {
		return "", fmt.Errorf("zip-slip rejected (absolute path): %q", rawName)
	}
	if len(rawName) >= 2 && rawName[1] == ':' && ((rawName[0] >= 'a' && rawName[0] <= 'z') || (rawName[0] >= 'A' && rawName[0] <= 'Z')) {
		return "", fmt.Errorf("zip-slip rejected (drive prefix): %q", rawName)
	}
	slashName := strings.ReplaceAll(rawName, `\`, "/")
	for _, seg := range strings.Split(slashName, "/") {
		if seg == ".." {
			return "", fmt.Errorf("zip-slip rejected (parent traversal): %q", rawName)
		}
	}
	cleaned := path.Clean(slashName)
	if cleaned == "." || cleaned == ".." || strings.HasPrefix(cleaned, "../") || strings.HasPrefix(cleaned, "/") || filepath.IsAbs(cleaned) {
		return "", fmt.Errorf("zip-slip rejected: %q", rawName)
	}
	return cleaned, nil
}

// StageUpdate downloads the latest matching release archive and SHA256SUMS.txt,
// streams the archive directly to disk with SHA-256 verification before extraction,
// guards against zip-slip, snapshots existing files into <appRootDir>/updates/backup/
// (plus updates/backup_config.json), preserves live config.json, and emits
// staged_manifest.json + hardened apply-staged-update.bat.
func (c *Client) StageUpdate(ctx context.Context, currentVersion, channel, appRootDir string) (StageResult, error) {
	if ctx == nil {
		ctx = context.Background()
	}
	root := strings.TrimSpace(appRootDir)
	if root == "" {
		return StageResult{}, errors.New("app root directory is required")
	}
	absRoot, err := filepath.Abs(root)
	if err != nil {
		return StageResult{}, fmt.Errorf("resolve app root directory: %w", err)
	}

	check := c.CheckUpdate(ctx, currentVersion, channel)
	if !check.OK {
		return StageResult{}, errors.New(check.Message)
	}
	if check.LatestVersion == "" {
		return StageResult{}, errors.New("no matching release available to stage")
	}
	if strings.TrimSpace(check.ChecksumURL) == "" {
		return StageResult{}, fmt.Errorf("release %s is missing %s", check.LatestVersion, ExpectedChecksumName)
	}
	if strings.TrimSpace(check.AssetURL) == "" {
		return StageResult{}, fmt.Errorf("release %s is missing %s", check.LatestVersion, ExpectedAssetName)
	}

	verSeg, err := sanitizeVersionSegment(check.LatestVersion)
	if err != nil {
		return StageResult{}, err
	}

	sumsBytes, err := c.downloadBytes(ctx, check.ChecksumURL, maxChecksumBytes)
	if err != nil {
		return StageResult{}, fmt.Errorf("download %s: %w", ExpectedChecksumName, err)
	}
	sums := ParseSHA256Sums(string(sumsBytes))
	expectedHash, ok := sums[ExpectedAssetName]
	if !ok || expectedHash == "" {
		return StageResult{}, fmt.Errorf("%s does not contain a SHA-256 entry for %s", ExpectedChecksumName, ExpectedAssetName)
	}

	updatesDir := filepath.Join(absRoot, updatesDirName)
	downloadsDir := filepath.Join(updatesDir, downloadsSubdirName)
	zipPath := filepath.Join(downloadsDir, verSeg+".zip")
	actualHash, _, err := c.downloadToFile(ctx, check.AssetURL, zipPath, maxZipDownloadBytes)
	if err != nil {
		return StageResult{}, fmt.Errorf("download %s: %w", ExpectedAssetName, err)
	}
	if subtle.ConstantTimeCompare([]byte(strings.ToLower(actualHash)), []byte(strings.ToLower(expectedHash))) != 1 {
		_ = os.Remove(zipPath)
		return StageResult{}, fmt.Errorf("SHA-256 mismatch for %s (staging aborted)", ExpectedAssetName)
	}

	zrc, err := zip.OpenReader(zipPath)
	if err != nil {
		return StageResult{}, fmt.Errorf("open verified zip archive: %w", err)
	}
	defer zrc.Close()

	// Pass 1: validate EVERY zip entry before creating directories or writing files.
	type validatedEntry struct {
		file    *zip.File
		relPath string
		isDir   bool
	}
	entries := make([]validatedEntry, 0, len(zrc.File))
	var totalUncompressed uint64
	for _, f := range zrc.File {
		if f.Mode()&os.ModeSymlink != 0 {
			return StageResult{}, fmt.Errorf("zip archive contains unsupported symlink entry %q", f.Name)
		}
		isDir := f.FileInfo().IsDir() || strings.HasSuffix(f.Name, "/") || strings.HasSuffix(f.Name, `\`)
		raw := strings.TrimRight(f.Name, `/\`)
		if raw == "" && isDir {
			continue
		}
		rel, err := validateZipEntryPath(raw)
		if err != nil {
			return StageResult{}, err
		}
		if !isDir {
			totalUncompressed += f.UncompressedSize64
			if totalUncompressed > maxUncompressedBytes {
				return StageResult{}, errors.New("zip uncompressed size exceeded safety cap")
			}
		}
		entries = append(entries, validatedEntry{file: f, relPath: rel, isDir: isDir})
	}

	stagedDir := filepath.Join(updatesDir, stagedSubdirName, verSeg)
	backupDir := filepath.Join(updatesDir, backupSubdirName)

	// Extract verified entries into a clean staged/<version> directory.
	_ = os.RemoveAll(stagedDir)
	if err := os.MkdirAll(stagedDir, 0o755); err != nil {
		return StageResult{}, fmt.Errorf("create staged directory: %w", err)
	}

	filesStaged := 0
	var skippedFiles []string
	stagedCleanRoot := filepath.Clean(stagedDir) + string(os.PathSeparator)

	for _, e := range entries {
		if e.isDir {
			dirTarget := filepath.Join(stagedDir, filepath.FromSlash(e.relPath))
			if err := os.MkdirAll(dirTarget, 0o755); err != nil {
				_ = os.RemoveAll(stagedDir)
				return StageResult{}, fmt.Errorf("create staged subdir %s: %w", e.relPath, err)
			}
			continue
		}

		// Preserve existing user config.json!
		if strings.EqualFold(path.Base(e.relPath), "config.json") {
			existingCfg := filepath.Join(absRoot, filepath.FromSlash(e.relPath))
			if _, statErr := os.Stat(existingCfg); statErr == nil {
				skippedFiles = append(skippedFiles, e.relPath)
				continue
			}
		}

		dest := filepath.Clean(filepath.Join(stagedDir, filepath.FromSlash(e.relPath)))
		if !strings.HasPrefix(dest, stagedCleanRoot) {
			_ = os.RemoveAll(stagedDir)
			return StageResult{}, fmt.Errorf("zip-slip destination escape: %q", e.relPath)
		}
		if err := os.MkdirAll(filepath.Dir(dest), 0o755); err != nil {
			_ = os.RemoveAll(stagedDir)
			return StageResult{}, fmt.Errorf("create staged parent dir: %w", err)
		}
		if err := extractZipFile(e.file, dest, maxUncompressedBytes); err != nil {
			_ = os.RemoveAll(stagedDir)
			return StageResult{}, fmt.Errorf("extract %s: %w", e.relPath, err)
		}
		filesStaged++
	}

	// Snapshot existing files in appRootDir into updates/backup/ (plus config.json safety copy in updates/backup_config.json).
	filesBackedUp, err := backupExistingFiles(absRoot, backupDir)
	if err != nil {
		return StageResult{}, fmt.Errorf("backup existing files: %w", err)
	}

	now := time.Now().UTC().Format(time.RFC3339)
	manifestPath := filepath.Join(updatesDir, stagedManifestFile)
	applyScript := filepath.Join(updatesDir, applyStagedScriptFile)

	manifest := stagedManifest{
		Version:      verSeg,
		Channel:      check.Channel,
		Urgency:      check.Urgency,
		SHA256:       expectedHash,
		StagedDir:    stagedDir,
		BackupDir:    backupDir,
		ApplyScript:  applyScript,
		FilesStaged:  filesStaged,
		SkippedFiles: skippedFiles,
		StagedAt:     now,
	}
	if err := writeJSONAtomic(manifestPath, manifest); err != nil {
		return StageResult{}, fmt.Errorf("write staged manifest: %w", err)
	}

	batBody := buildApplyBatchScript(verSeg)
	if err := os.WriteFile(applyScript, []byte(batBody), 0o644); err != nil {
		return StageResult{}, fmt.Errorf("write apply script: %w", err)
	}

	return StageResult{
		OK:            true,
		Version:       verSeg,
		Channel:       check.Channel,
		Urgency:       check.Urgency,
		StagedDir:     stagedDir,
		BackupDir:     backupDir,
		ApplyScript:   applyScript,
		ManifestPath:  manifestPath,
		SHA256:        expectedHash,
		FilesStaged:   filesStaged,
		FilesBackedUp: filesBackedUp,
		SkippedFiles:  skippedFiles,
		StagedAt:      now,
		Message:       fmt.Sprintf("Verified & staged v%s (%d files; config.json backed up & preserved). Click Install & Restart or run updates\\%s.", verSeg, filesStaged, applyStagedScriptFile),
	}, nil
}

func extractZipFile(f *zip.File, dest string, maxBytes int64) error {
	rc, err := f.Open()
	if err != nil {
		return err
	}
	defer rc.Close()

	out, err := os.OpenFile(dest, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0o644)
	if err != nil {
		return err
	}
	_, copyErr := io.Copy(out, io.LimitReader(rc, maxBytes))
	closeErr := out.Close()
	if copyErr != nil {
		return copyErr
	}
	return closeErr
}

func backupExistingFiles(absRoot, backupDir string) (int, error) {
	_ = os.RemoveAll(backupDir)
	if err := os.MkdirAll(backupDir, 0o755); err != nil {
		return 0, err
	}
	updatesDir := filepath.Dir(backupDir)
	backedUpPaths := make([]string, 0, 16)
	configSnapSaved := false
	count := 0
	err := filepath.WalkDir(absRoot, func(p string, d os.DirEntry, walkErr error) error {
		if walkErr != nil {
			return walkErr
		}
		rel, err := filepath.Rel(absRoot, p)
		if err != nil {
			return err
		}
		if rel == "." {
			return nil
		}
		slashRel := filepath.ToSlash(rel)
		// Skip updates/ tree completely so we never recurse into backup/staged/downloads.
		if slashRel == updatesDirName || strings.HasPrefix(slashRel, updatesDirName+"/") {
			if d.IsDir() {
				return filepath.SkipDir
			}
			return nil
		}
		if d.IsDir() || !d.Type().IsRegular() {
			return nil
		}
		if strings.EqualFold(filepath.Base(p), "config.json") {
			// Save an isolated safety snapshot without placing config.json inside RollbackUpdate's overwrite tree.
			if err := copyFile(p, filepath.Join(updatesDir, backupConfigFile)); err == nil {
				configSnapSaved = true
			}
			return nil
		}
		target := filepath.Join(backupDir, rel)
		if err := copyFile(p, target); err != nil {
			return err
		}
		backedUpPaths = append(backedUpPaths, slashRel)
		count++
		return nil
	})
	if err == nil {
		manifest := map[string]any{
			"created_at":         time.Now().UTC().Format(time.RFC3339),
			"files_backed_up":    count,
			"config_backup_file": backupConfigFile,
			"config_snap_saved":  configSnapSaved,
			"files":              backedUpPaths,
		}
		_ = writeJSONAtomic(filepath.Join(updatesDir, backupManifestFile), manifest)
	}
	return count, err
}

// RollbackUpdate restores backed-up files from <appRootDir>/updates/backup/ into appRootDir,
// strictly preserving config.json and rejecting any path escaping appRootDir.
func RollbackUpdate(appRootDir string) (RollbackResult, error) {
	root := strings.TrimSpace(appRootDir)
	if root == "" {
		return RollbackResult{}, errors.New("app root directory is required")
	}
	absRoot, err := filepath.Abs(root)
	if err != nil {
		return RollbackResult{}, fmt.Errorf("resolve app root directory: %w", err)
	}
	backupDir := filepath.Join(absRoot, updatesDirName, backupSubdirName)
	info, err := os.Stat(backupDir)
	if err != nil || !info.IsDir() {
		return RollbackResult{}, errors.New("no backup snapshot is available for rollback")
	}

	rootPrefix := filepath.Clean(absRoot) + string(os.PathSeparator)
	restored := 0
	err = filepath.WalkDir(backupDir, func(p string, d os.DirEntry, walkErr error) error {
		if walkErr != nil {
			return walkErr
		}
		if d.IsDir() || !d.Type().IsRegular() {
			return nil
		}
		rel, err := filepath.Rel(backupDir, p)
		if err != nil {
			return err
		}
		if strings.EqualFold(filepath.Base(rel), "config.json") {
			return nil
		}
		dest := filepath.Clean(filepath.Join(absRoot, rel))
		if !strings.HasPrefix(dest, rootPrefix) {
			return fmt.Errorf("rollback path escapes app root: %q", rel)
		}
		if err := copyFile(p, dest); err != nil {
			return err
		}
		restored++
		return nil
	})
	if err != nil {
		return RollbackResult{}, fmt.Errorf("rollback failed: %w", err)
	}
	if restored == 0 {
		return RollbackResult{}, errors.New("backup directory contained no restorable files")
	}
	now := time.Now().UTC().Format(time.RFC3339)
	return RollbackResult{
		OK:            true,
		RestoredFiles: restored,
		BackupDir:     backupDir,
		RolledBackAt:  now,
		Message:       fmt.Sprintf("Restored %d backed-up file(s); config.json was preserved.", restored),
	}, nil
}

func hasRegularFile(dir string) bool {
	found := false
	_ = filepath.WalkDir(dir, func(_ string, d os.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if !d.IsDir() && d.Type().IsRegular() {
			found = true
			return io.EOF
		}
		return nil
	})
	return found
}

func copyFile(src, dst string) error {
	if err := os.MkdirAll(filepath.Dir(dst), 0o755); err != nil {
		return err
	}
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()

	out, err := os.OpenFile(dst, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0o644)
	if err != nil {
		return err
	}
	_, copyErr := io.Copy(out, in)
	closeErr := out.Close()
	if copyErr != nil {
		return copyErr
	}
	return closeErr
}

func writeJSONAtomic(target string, v any) error {
	payload, err := json.MarshalIndent(v, "", "  ")
	if err != nil {
		return err
	}
	payload = append(payload, '\n')
	dir := filepath.Dir(target)
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return err
	}
	tmp, err := os.CreateTemp(dir, ".ph-update-*.tmp")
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
	if err := os.Rename(tmpPath, target); err != nil {
		return err
	}
	cleanup = false
	return nil
}

func buildApplyBatchScript(version string) string {
	return strings.Join([]string{
		"@echo off",
		"setlocal enableextensions",
		"set \"APP_ROOT=%~dp0..\"",
		"set \"STAGED=%~dp0staged\\" + version + "\"",
		"set \"EXE_NAME=projecthoney-desktop-windows-amd64.exe\"",
		"echo Projecthoney Desktop - Applying staged update v" + version + " (ARX)",
		"if not exist \"%STAGED%\" (",
		"  echo ERROR: Staged folder not found: %STAGED%",
		"  exit /b 1",
		")",
		"set /a TRIES=0",
		":wait_loop",
		"tasklist /FI \"IMAGENAME eq %EXE_NAME%\" 2>nul | find /I \"%EXE_NAME%\" >nul",
		"if not errorlevel 1 (",
		"  set /a TRIES+=1",
		"  if %TRIES% GEQ 20 (",
		"    echo ERROR: Timed out waiting for %EXE_NAME% to close.",
		"    exit /b 2",
		"  )",
		"  timeout /t 1 /nobreak >nul",
		"  goto wait_loop",
		")",
		"robocopy \"%STAGED%\" \"%APP_ROOT%\" /E /R:5 /W:1 /XF config.json /XD updates profiles /NFL /NDL /NJH /NJS >nul",
		"if %ERRORLEVEL% GEQ 8 (",
		"  echo ERROR: File copy failed with robocopy exit code %ERRORLEVEL%.",
		"  exit /b %ERRORLEVEL%",
		")",
		"echo Update applied. User config.json and profiles preserved.",
		"if exist \"%APP_ROOT%\\%EXE_NAME%\" start \"\" \"%APP_ROOT%\\%EXE_NAME%\" --post-update-verify",
		"endlocal",
		"exit /b 0",
		"",
	}, "\r\n")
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
		return 4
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
