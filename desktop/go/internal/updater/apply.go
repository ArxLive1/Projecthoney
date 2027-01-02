// Projecthoney Desktop - Transactional Auto-Update Runner & Rollback
// MIT License - Copyright (c) 2026 ARX

package updater

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"time"
)

const (
	transactionFileName = "update_transaction.json"
	txPrevSubdirName    = "tx_prev"
	runnerSubdirName    = "runner"
	backupConfigFile    = "backup_config.json"
	backupManifestFile  = "backup_manifest.json"
	postVerifyTimeout   = 12 * time.Second
)

// ApplyResult summarizes a staged/applied transactional update request.
type ApplyResult struct {
	OK            bool   `json:"ok"`
	Version       string `json:"version"`
	Mode          string `json:"mode"`
	TXPath        string `json:"tx_path"`
	RunnerPath    string `json:"runner_path,omitempty"`
	StagedDir     string `json:"staged_dir"`
	BackupDir     string `json:"backup_dir"`
	FilesStaged   int    `json:"files_staged"`
	FilesBackedUp int    `json:"files_backed_up"`
	ShouldExit    bool   `json:"should_exit"`
	AppliedAt     string `json:"applied_at"`
	Message       string `json:"message"`
}

// UpdateTransaction persists state across the detached updater swap and --post-update-verify relaunch.
type UpdateTransaction struct {
	Version          string `json:"version"`
	AppRootDir       string `json:"app_root_dir"`
	StagedDir        string `json:"staged_dir"`
	BackupDir        string `json:"backup_dir"`
	PrevDir          string `json:"prev_dir"`
	BackupConfigPath string `json:"backup_config_path,omitempty"`
	TargetPID        int    `json:"target_pid"`
	ExeName          string `json:"exe_name"`
	Phase            string `json:"phase"`
	StartedAt        string `json:"started_at"`
	UpdatedAt        string `json:"updated_at"`
	LastError        string `json:"last_error,omitempty"`
}

func findDesktopExe(dir string) string {
	candidates := []string{
		"projecthoney-desktop-windows-amd64.exe",
		"projecthoney-desktop.exe",
		"projecthoney-desktop-linux-amd64",
		"projecthoney-desktop",
	}
	for _, name := range candidates {
		p := filepath.Join(dir, name)
		if info, err := os.Stat(p); err == nil && !info.IsDir() {
			return p
		}
	}
	return ""
}

func isHostRunnableBinary(path string) bool {
	lower := strings.ToLower(path)
	if runtime.GOOS == "windows" {
		return strings.HasSuffix(lower, ".exe")
	}
	return !strings.HasSuffix(lower, ".exe")
}

// VerifyStagedSelfTest executes `--self-test` on the staged binary when compatible with the host OS.
func VerifyStagedSelfTest(stagedDir string) error {
	exe := findDesktopExe(stagedDir)
	if exe == "" {
		return nil
	}
	if !isHostRunnableBinary(exe) {
		return nil
	}
	if runtime.GOOS != "windows" {
		_ = os.Chmod(exe, 0o755)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, exe, "--self-test")
	out, err := cmd.Output()
	if err != nil {
		return fmt.Errorf("staged binary --self-test failed: %w", err)
	}
	var parsed map[string]any
	if err := json.Unmarshal(bytes.TrimSpace(out), &parsed); err != nil {
		return fmt.Errorf("staged binary --self-test returned invalid JSON: %w", err)
	}
	if st, _ := parsed["status"].(string); st != "ok" {
		return fmt.Errorf("staged binary --self-test reported status=%q", st)
	}
	return nil
}

// MarkTransactionCommitted records post-update launch health so the detached runner finalizes cleanly.
func MarkTransactionCommitted(appRootDir string) error {
	txPath := filepath.Join(appRootDir, updatesDirName, transactionFileName)
	data, err := os.ReadFile(txPath)
	if err != nil {
		return err
	}
	var tx UpdateTransaction
	if err := json.Unmarshal(data, &tx); err != nil {
		return err
	}
	tx.Phase = "committed"
	tx.UpdatedAt = time.Now().UTC().Format(time.RFC3339)
	tx.LastError = ""
	return writeJSONAtomic(txPath, tx)
}

func readTransaction(txPath string) (UpdateTransaction, error) {
	data, err := os.ReadFile(txPath)
	if err != nil {
		return UpdateTransaction{}, err
	}
	var tx UpdateTransaction
	if err := json.Unmarshal(data, &tx); err != nil {
		return UpdateTransaction{}, err
	}
	return tx, nil
}

func writeTransaction(txPath string, tx UpdateTransaction) error {
	tx.UpdatedAt = time.Now().UTC().Format(time.RFC3339)
	return writeJSONAtomic(txPath, tx)
}

// ApplyUpdate stages (if needed), verifies --self-test, writes update_transaction.json,
// and optionally launches a detached updater runner copy to swap files safely after exit.
func (c *Client) ApplyUpdate(ctx context.Context, currentVersion, channel, appRootDir string, detach bool) (ApplyResult, error) {
	if ctx == nil {
		ctx = context.Background()
	}
	root := strings.TrimSpace(appRootDir)
	if root == "" {
		return ApplyResult{}, errors.New("app root directory is required")
	}
	absRoot, err := filepath.Abs(root)
	if err != nil {
		return ApplyResult{}, fmt.Errorf("resolve app root directory: %w", err)
	}

	updatesDir := filepath.Join(absRoot, updatesDirName)
	manifestPath := filepath.Join(updatesDir, stagedManifestFile)
	var stageRes StageResult
	if data, readErr := os.ReadFile(manifestPath); readErr == nil {
		var m stagedManifest
		if json.Unmarshal(data, &m) == nil && m.StagedDir != "" {
			if st, statErr := os.Stat(m.StagedDir); statErr == nil && st.IsDir() {
				stageRes = StageResult{
					OK:          true,
					Version:     m.Version,
					Channel:     m.Channel,
					Urgency:     m.Urgency,
					StagedDir:   m.StagedDir,
					BackupDir:   m.BackupDir,
					FilesStaged: m.FilesStaged,
				}
			}
		}
	}
	if !stageRes.OK {
		stageRes, err = c.StageUpdate(ctx, currentVersion, channel, absRoot)
		if err != nil {
			return ApplyResult{}, err
		}
	}

	if err := VerifyStagedSelfTest(stageRes.StagedDir); err != nil {
		return ApplyResult{}, err
	}

	exeName := "projecthoney-desktop-windows-amd64.exe"
	if curExe, exeErr := os.Executable(); exeErr == nil {
		exeName = filepath.Base(curExe)
	} else if existing := findDesktopExe(absRoot); existing != "" {
		exeName = filepath.Base(existing)
	}

	now := time.Now().UTC().Format(time.RFC3339)
	txPath := filepath.Join(updatesDir, transactionFileName)
	prevDir := filepath.Join(updatesDir, txPrevSubdirName)
	backupCfg := filepath.Join(updatesDir, backupConfigFile)
	tx := UpdateTransaction{
		Version:          stageRes.Version,
		AppRootDir:       absRoot,
		StagedDir:        stageRes.StagedDir,
		BackupDir:        stageRes.BackupDir,
		PrevDir:          prevDir,
		BackupConfigPath: backupCfg,
		TargetPID:        os.Getpid(),
		ExeName:          exeName,
		Phase:            "prepared",
		StartedAt:        now,
		UpdatedAt:        now,
	}
	if err := writeTransaction(txPath, tx); err != nil {
		return ApplyResult{}, fmt.Errorf("write update transaction: %w", err)
	}

	res := ApplyResult{
		OK:            true,
		Version:       stageRes.Version,
		Mode:          "prepared",
		TXPath:        txPath,
		StagedDir:     stageRes.StagedDir,
		BackupDir:     stageRes.BackupDir,
		FilesStaged:   stageRes.FilesStaged,
		FilesBackedUp: stageRes.FilesBackedUp,
		ShouldExit:    false,
		AppliedAt:     now,
		Message:       fmt.Sprintf("Update v%s verified and prepared for transactional swap.", stageRes.Version),
	}

	if detach {
		curExe, exeErr := os.Executable()
		if exeErr != nil {
			return res, fmt.Errorf("locate current executable for detached runner: %w", exeErr)
		}
		runnerName := "projecthoney-updater"
		if runtime.GOOS == "windows" {
			runnerName += ".exe"
		}
		runnerPath := filepath.Join(updatesDir, runnerSubdirName, runnerName)
		if err := copyFile(curExe, runnerPath); err != nil {
			return res, fmt.Errorf("copy updater runner: %w", err)
		}
		if runtime.GOOS != "windows" {
			_ = os.Chmod(runnerPath, 0o755)
		}
		cmd := exec.Command(runnerPath, "--apply-update-tx", txPath)
		cmd.Dir = absRoot
		if err := cmd.Start(); err != nil {
			return res, fmt.Errorf("launch detached updater runner: %w", err)
		}
		_ = cmd.Process.Release()
		res.Mode = "detached_runner"
		res.RunnerPath = runnerPath
		res.ShouldExit = true
		res.Message = fmt.Sprintf("Applying v%s via detached updater runner; app will restart automatically.", stageRes.Version)
	}
	return res, nil
}

func isProtectedTopLevel(rel string) bool {
	slash := filepath.ToSlash(rel)
	base := strings.ToLower(filepath.Base(slash))
	if base == "config.json" {
		return true
	}
	if slash == updatesDirName || strings.HasPrefix(slash, updatesDirName+"/") {
		return true
	}
	if slash == "profiles" || strings.HasPrefix(slash, "profiles/") {
		return true
	}
	return false
}

// RunUpdateTransaction performs the two-phase atomic swap with reverse-rename rollback
// and optional `--post-update-verify` relaunch health check.
func RunUpdateTransaction(txPath string) error {
	return runUpdateTransactionWithOpts(txPath, true)
}

func runUpdateTransactionWithOpts(txPath string, relaunch bool) error {
	tx, err := readTransaction(txPath)
	if err != nil {
		return fmt.Errorf("read transaction %s: %w", txPath, err)
	}
	if tx.AppRootDir == "" || tx.StagedDir == "" {
		return errors.New("update transaction missing app_root_dir or staged_dir")
	}

	absRoot, err := filepath.Abs(tx.AppRootDir)
	if err != nil {
		return err
	}
	absStaged, err := filepath.Abs(tx.StagedDir)
	if err != nil {
		return err
	}
	prevDir := tx.PrevDir
	if prevDir == "" {
		prevDir = filepath.Join(absRoot, updatesDirName, txPrevSubdirName)
	}
	if err := os.RemoveAll(prevDir); err != nil {
		return err
	}
	if err := os.MkdirAll(prevDir, 0o755); err != nil {
		return err
	}

	// Wait briefly for the launching process to release file locks on Windows.
	if tx.TargetPID > 0 && tx.TargetPID != os.Getpid() {
		waitForPIDExit(tx.TargetPID, 15*time.Second)
	}
	if runtime.GOOS == "windows" && tx.ExeName != "" {
		targetExe := filepath.Join(absRoot, tx.ExeName)
		waitForWritableFile(targetExe, 10*time.Second)
	}

	tx.Phase = "swapping"
	_ = writeTransaction(txPath, tx)

	var movedPrev []string
	var installedNew []string
	rootPrefix := filepath.Clean(absRoot) + string(os.PathSeparator)

	rollback := func(cause error) error {
		for i := len(installedNew) - 1; i >= 0; i-- {
			_ = os.Remove(filepath.Join(absRoot, filepath.FromSlash(installedNew[i])))
		}
		for i := len(movedPrev) - 1; i >= 0; i-- {
			rel := movedPrev[i]
			src := filepath.Join(prevDir, filepath.FromSlash(rel))
			dst := filepath.Join(absRoot, filepath.FromSlash(rel))
			_ = os.MkdirAll(filepath.Dir(dst), 0o755)
			if rerr := os.Rename(src, dst); rerr != nil {
				_ = copyFile(src, dst)
			}
		}
		tx.Phase = "rolled_back"
		tx.LastError = cause.Error()
		_ = writeTransaction(txPath, tx)
		return cause
	}

	err = filepath.WalkDir(absStaged, func(p string, d os.DirEntry, walkErr error) error {
		if walkErr != nil {
			return walkErr
		}
		if d.IsDir() || !d.Type().IsRegular() {
			return nil
		}
		rel, rerr := filepath.Rel(absStaged, p)
		if rerr != nil {
			return rerr
		}
		slashRel := filepath.ToSlash(rel)
		if isProtectedTopLevel(slashRel) {
			return nil
		}
		dest := filepath.Clean(filepath.Join(absRoot, rel))
		if !strings.HasPrefix(dest, rootPrefix) {
			return fmt.Errorf("staged path escapes app root: %q", slashRel)
		}
		if _, statErr := os.Stat(dest); statErr == nil {
			prevTarget := filepath.Join(prevDir, rel)
			if err := os.MkdirAll(filepath.Dir(prevTarget), 0o755); err != nil {
				return err
			}
			if err := os.Rename(dest, prevTarget); err != nil {
				return err
			}
			movedPrev = append(movedPrev, slashRel)
		}
		if err := os.MkdirAll(filepath.Dir(dest), 0o755); err != nil {
			return err
		}
		if err := os.Rename(p, dest); err != nil {
			if cerr := copyFile(p, dest); cerr != nil {
				return cerr
			}
		}
		installedNew = append(installedNew, slashRel)
		return nil
	})
	if err != nil {
		return rollback(fmt.Errorf("swap staged files failed: %w", err))
	}

	tx.Phase = "swapped"
	_ = writeTransaction(txPath, tx)

	if !relaunch {
		tx.Phase = "committed"
		return writeTransaction(txPath, tx)
	}

	exePath := filepath.Join(absRoot, tx.ExeName)
	if _, statErr := os.Stat(exePath); statErr != nil {
		exePath = findDesktopExe(absRoot)
	}
	if exePath == "" {
		tx.Phase = "committed"
		return writeTransaction(txPath, tx)
	}

	cmd := exec.Command(exePath, "--post-update-verify")
	cmd.Dir = absRoot
	if err := cmd.Start(); err != nil {
		return rollback(fmt.Errorf("relaunch updated app failed: %w", err))
	}

	exitCh := make(chan error, 1)
	go func() {
		exitCh <- cmd.Wait()
	}()

	deadline := time.NewTimer(postVerifyTimeout)
	defer deadline.Stop()
	ticker := time.NewTicker(150 * time.Millisecond)
	defer ticker.Stop()

	for {
		select {
		case waitErr := <-exitCh:
			cur, rerr := readTransaction(txPath)
			if rerr == nil && cur.Phase == "committed" {
				return nil
			}
			if waitErr == nil {
				waitErr = errors.New("updated binary exited before confirming commit")
			}
			return rollback(fmt.Errorf("post-update verification failed: %w", waitErr))
		case <-ticker.C:
			cur, rerr := readTransaction(txPath)
			if rerr == nil && cur.Phase == "committed" {
				return nil
			}
		case <-deadline.C:
			_ = cmd.Process.Kill()
			return rollback(errors.New("post-update verification timed out before commit"))
		}
	}
}

func waitForPIDExit(pid int, timeout time.Duration) {
	deadline := time.Now().Add(timeout)
	for time.Now().Before(deadline) {
		proc, err := os.FindProcess(pid)
		if err != nil {
			return
		}
		if runtime.GOOS != "windows" {
			// Signal 0 checks liveness on Unix.
			if err := proc.Signal(syscall.Signal(0)); err != nil {
				return
			}
		} else {
			return
		}
		time.Sleep(100 * time.Millisecond)
	}
}

func waitForWritableFile(path string, timeout time.Duration) {
	deadline := time.Now().Add(timeout)
	for time.Now().Before(deadline) {
		f, err := os.OpenFile(path, os.O_RDWR, 0)
		if err == nil {
			_ = f.Close()
			return
		}
		time.Sleep(200 * time.Millisecond)
	}
}
