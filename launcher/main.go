// Open Revolution Macro v0.3.0 — Standalone Cross-Platform WebInstaller & Launcher
// Credits: ARX
//
// Operates 100% externally (screen capture + OS input via Python revmacro).
// Zero Roblox client injection, zero DLL hooking, zero paid cloud API keys.

package main

import (
	"archive/zip"
	"bufio"
	"bytes"
	_ "embed"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"runtime"
	"strings"
	"sync/atomic"
	"syscall"
	"time"
)

//go:embed payload.zip
var embeddedPayload []byte

const (
	appName       = "Open Revolution Macro"
	appVersion    = "0.3.0"
	appCredits    = "ARX"
	uvWinZipURL   = "https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip"
	maxUvZipBytes = 200 << 20 // 200 MiB safety cap
)

var (
	selfTestMode       bool
	nonInteractiveMode bool
)

var requiredPayloadFiles = []string{
	"pyproject.toml",
	"revmacro/server.py",
	"revmacro/web/index.html",
	"profiles/blue_pine_meta.json",
}

type selfTestResult struct {
	App           string `json:"app"`
	Version       string `json:"version"`
	Credits       string `json:"credits"`
	EmbeddedFiles int    `json:"embedded_files"`
	Status        string `json:"status"`
}

func runSelfTest() int {
	zr, err := zip.NewReader(bytes.NewReader(embeddedPayload), int64(len(embeddedPayload)))
	if err != nil {
		fmt.Fprintf(os.Stderr, "self-test failed: cannot read embedded payload: %v\n", err)
		return 1
	}
	present := make(map[string]bool, len(zr.File))
	for _, f := range zr.File {
		present[filepath.ToSlash(f.Name)] = true
	}
	for _, req := range requiredPayloadFiles {
		if !present[req] {
			fmt.Fprintf(os.Stderr, "self-test failed: missing required file %s\n", req)
			return 1
		}
	}
	res := selfTestResult{
		App:           appName,
		Version:       appVersion,
		Credits:       appCredits,
		EmbeddedFiles: len(zr.File),
		Status:        "ok",
	}
	enc, _ := json.Marshal(res)
	fmt.Println(string(enc))
	return 0
}

func fileExists(p string) bool {
	st, err := os.Stat(p)
	return err == nil && !st.IsDir()
}

func fatalExit(baseDir, msg string) {
	if baseDir == "" {
		baseDir = os.TempDir()
	}
	_ = os.MkdirAll(baseDir, 0o755)
	logPath := filepath.Join(baseDir, "launcher.log")
	entry := fmt.Sprintf("[%s] ERROR: %s\n", time.Now().Format(time.RFC3339), msg)
	if f, err := os.OpenFile(logPath, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o644); err == nil {
		_, _ = f.WriteString(entry)
		_ = f.Close()
	}
	fmt.Fprintf(os.Stderr, "\n[error] %s\n[log] Details saved to: %s\n", msg, logPath)
	if runtime.GOOS == "windows" && !selfTestMode && !nonInteractiveMode {
		fmt.Fprint(os.Stderr, "\nPress Enter to close...")
		_, _ = bufio.NewReader(os.Stdin).ReadBytes('\n')
	}
	os.Exit(1)
}

func userDataBaseDir() (string, error) {
	switch runtime.GOOS {
	case "windows":
		base := os.Getenv("LOCALAPPDATA")
		if base == "" {
			home, err := os.UserHomeDir()
			if err != nil {
				return "", err
			}
			base = filepath.Join(home, "AppData", "Local")
		}
		return filepath.Join(base, "OpenRevolutionMacro"), nil
	case "darwin":
		home, err := os.UserHomeDir()
		if err != nil {
			return "", err
		}
		return filepath.Join(home, "Library", "Application Support", "OpenRevolutionMacro"), nil
	default:
		base := os.Getenv("XDG_DATA_HOME")
		if base == "" {
			home, err := os.UserHomeDir()
			if err != nil {
				return "", err
			}
			base = filepath.Join(home, ".local", "share")
		}
		return filepath.Join(base, "open-revolution-macro"), nil
	}
}

func extractPayload(targetDir string) error {
	zr, err := zip.NewReader(bytes.NewReader(embeddedPayload), int64(len(embeddedPayload)))
	if err != nil {
		return err
	}
	if err := os.MkdirAll(targetDir, 0o755); err != nil {
		return err
	}
	cleanTarget := filepath.Clean(targetDir) + string(os.PathSeparator)
	for _, f := range zr.File {
		dest := filepath.Join(targetDir, filepath.FromSlash(f.Name))
		// Zip-slip guard
		if !strings.HasPrefix(filepath.Clean(dest)+string(os.PathSeparator), cleanTarget) &&
			filepath.Clean(dest) != filepath.Clean(targetDir) {
			return fmt.Errorf("unsafe zip path: %s", f.Name)
		}
		if f.FileInfo().IsDir() {
			if err := os.MkdirAll(dest, 0o755); err != nil {
				return err
			}
			continue
		}
		if err := os.MkdirAll(filepath.Dir(dest), 0o755); err != nil {
			return err
		}
		rc, err := f.Open()
		if err != nil {
			return err
		}
		out, err := os.OpenFile(dest, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0o644)
		if err != nil {
			rc.Close()
			return err
		}
		if _, err := io.Copy(out, rc); err != nil {
			rc.Close()
			out.Close()
			return err
		}
		rc.Close()
		out.Close()
	}
	return nil
}

func findPython() (string, []string) {
	candidates := [][]string{
		{"python3"},
		{"python"},
	}
	if runtime.GOOS == "windows" {
		candidates = [][]string{
			{"py", "-3"},
			{"python"},
			{"python3"},
		}
	}
	const probe = "import sys, venv; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
	for _, cand := range candidates {
		path, err := exec.LookPath(cand[0])
		if err != nil {
			continue
		}
		args := append(append([]string{}, cand[1:]...), "-c", probe)
		cmd := exec.Command(path, args...)
		cmd.Stdout = io.Discard
		cmd.Stderr = io.Discard
		err = cmd.Run()
		if err != nil || cmd.ProcessState == nil || !cmd.ProcessState.Success() {
			// Broken Windows Store python.exe alias stubs fail the probe (often exit 9009)
			// and live under WindowsApps; skip them cleanly.
			if strings.Contains(strings.ToLower(path), "windowsapps") {
				continue
			}
			continue
		}
		return path, append([]string{}, cand[1:]...)
	}
	return "", nil
}

func ensureUv(baseDir string) (string, error) {
	binDir := filepath.Join(baseDir, "bin")
	uvName := "uv"
	if runtime.GOOS == "windows" {
		uvName = "uv.exe"
	}
	uvPath := filepath.Join(binDir, uvName)
	if fileExists(uvPath) {
		return uvPath, nil
	}

	if runtime.GOOS != "windows" || runtime.GOARCH != "amd64" {
		return "", fmt.Errorf(
			"neither uv nor Python 3.11+ (with venv) was found on PATH.\n" +
				"Install Python 3.11+ from https://www.python.org/downloads/ " +
				"(on Debian/Ubuntu also install python3-venv), or install uv via:\n" +
				"  curl -LsSf https://astral.sh/uv/install.sh | sh\n" +
				"Then run this launcher again.",
		)
	}

	if err := os.MkdirAll(binDir, 0o755); err != nil {
		return "", fmt.Errorf("failed creating %s: %w", binDir, err)
	}

	fmt.Println("[setup] Python 3.11+ not found — downloading standalone uv bootstrapper...")
	client := &http.Client{Timeout: 120 * time.Second}
	req, err := http.NewRequest(http.MethodGet, uvWinZipURL, nil)
	if err != nil {
		return "", fmt.Errorf("failed creating uv download request: %w", err)
	}
	req.Header.Set("User-Agent", "OpenRevolutionMacro-WebInstaller/"+appVersion)

	resp, err := client.Do(req)
	if err != nil {
		return "", fmt.Errorf("failed downloading uv from %s: %w", uvWinZipURL, err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return "", fmt.Errorf("failed downloading uv: HTTP %s", resp.Status)
	}

	tmpZip, err := os.CreateTemp(binDir, "uv-download-*.zip")
	if err != nil {
		return "", fmt.Errorf("failed creating temp archive: %w", err)
	}
	tmpZipPath := tmpZip.Name()
	defer os.Remove(tmpZipPath)

	n, err := io.Copy(tmpZip, io.LimitReader(resp.Body, maxUvZipBytes+1))
	closeErr := tmpZip.Close()
	if err != nil {
		return "", fmt.Errorf("failed saving uv archive: %w", err)
	}
	if closeErr != nil {
		return "", fmt.Errorf("failed closing uv archive: %w", closeErr)
	}
	if n > maxUvZipBytes {
		return "", fmt.Errorf("uv archive exceeded maximum allowed size (%d bytes)", maxUvZipBytes)
	}

	zr, err := zip.OpenReader(tmpZipPath)
	if err != nil {
		return "", fmt.Errorf("failed opening uv zip archive: %w", err)
	}
	defer zr.Close()

	cleanBinDir := filepath.Clean(binDir) + string(os.PathSeparator)
	found := false
	for _, f := range zr.File {
		destCheck := filepath.Join(binDir, filepath.FromSlash(f.Name))
		// Zip-slip guard on every archive entry
		if !strings.HasPrefix(filepath.Clean(destCheck)+string(os.PathSeparator), cleanBinDir) &&
			filepath.Clean(destCheck) != filepath.Clean(binDir) {
			return "", fmt.Errorf("unsafe zip path in uv archive: %s", f.Name)
		}
		if f.FileInfo().IsDir() {
			continue
		}
		if !strings.EqualFold(filepath.Base(f.Name), "uv.exe") {
			continue
		}
		rc, err := f.Open()
		if err != nil {
			return "", fmt.Errorf("failed reading uv.exe from archive: %w", err)
		}
		tmpExe, err := os.CreateTemp(binDir, "uv-tmp-*.exe")
		if err != nil {
			rc.Close()
			return "", fmt.Errorf("failed creating temp uv.exe: %w", err)
		}
		tmpExePath := tmpExe.Name()
		_, copyErr := io.Copy(tmpExe, rc)
		rc.Close()
		exeCloseErr := tmpExe.Close()
		if copyErr != nil || exeCloseErr != nil {
			_ = os.Remove(tmpExePath)
			if copyErr != nil {
				return "", fmt.Errorf("failed extracting uv.exe: %w", copyErr)
			}
			return "", fmt.Errorf("failed closing extracted uv.exe: %w", exeCloseErr)
		}
		if err := os.Chmod(tmpExePath, 0o755); err != nil {
			_ = os.Remove(tmpExePath)
			return "", fmt.Errorf("failed setting permissions on uv.exe: %w", err)
		}
		if err := os.Rename(tmpExePath, uvPath); err != nil {
			_ = os.Remove(tmpExePath)
			return "", fmt.Errorf("failed finalizing uv.exe: %w", err)
		}
		found = true
		break
	}
	if !found {
		return "", fmt.Errorf("uv.exe not found inside downloaded archive")
	}
	fmt.Printf("[setup] Downloaded standalone uv to %s\n", uvPath)
	return uvPath, nil
}

func venvPaths(appDir string) (pythonPath, pipPath string) {
	if runtime.GOOS == "windows" {
		return filepath.Join(appDir, ".venv", "Scripts", "python.exe"),
			filepath.Join(appDir, ".venv", "Scripts", "pip.exe")
	}
	return filepath.Join(appDir, ".venv", "bin", "python"),
		filepath.Join(appDir, ".venv", "bin", "pip")
}

func runStream(cwd string, name string, args ...string) error {
	cmd := exec.Command(name, args...)
	cmd.Dir = cwd
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	cmd.Stdin = os.Stdin
	return cmd.Run()
}

func bootstrapWithUv(appDir, uvPath, vpy, target string) error {
	if !fileExists(vpy) {
		fmt.Println("[setup] Creating Python 3.12 virtual environment with uv...")
		if err := runStream(appDir, uvPath, "venv", "--python", "3.12", ".venv"); err != nil {
			return err
		}
	}
	fmt.Printf("[setup] Installing Open Revolution Macro (%s) with uv...\n", target)
	return runStream(appDir, uvPath, "pip", "install", "--python", vpy, "-e", target)
}

func bootstrapEnv(baseDir, appDir string, desktop bool) (string, error) {
	vpy, vpip := venvPaths(appDir)
	marker := filepath.Join(appDir, ".bootstrapped-"+appVersion)
	if desktop {
		marker = filepath.Join(appDir, ".bootstrapped-"+appVersion+"-desktop")
	}
	if fileExists(vpy) && fileExists(marker) {
		return vpy, nil
	}

	target := ".[desktop]"
	if runtime.GOOS == "linux" && !desktop {
		target = ".[dev]"
	}

	uvName := "uv"
	if runtime.GOOS == "windows" {
		uvName = "uv.exe"
	}
	cachedUv := filepath.Join(baseDir, "bin", uvName)

	var uvPath string
	if found, err := exec.LookPath("uv"); err == nil {
		uvPath = found
	} else if fileExists(cachedUv) {
		uvPath = cachedUv
	}

	if uvPath != "" {
		if err := bootstrapWithUv(appDir, uvPath, vpy, target); err != nil {
			return "", err
		}
	} else if sysPy, pyArgs := findPython(); sysPy != "" {
		if !fileExists(vpy) {
			fmt.Println("[setup] Creating virtual environment...")
			args := append(append([]string{}, pyArgs...), "-m", "venv", ".venv")
			if err := runStream(appDir, sysPy, args...); err != nil {
				return "", err
			}
		}
		fmt.Printf("[setup] Installing Open Revolution Macro (%s) via pip (first run only)...\n", target)
		if err := runStream(appDir, vpip, "install", "--upgrade", "pip"); err != nil {
			// non-fatal if offline/restricted
			fmt.Printf("[setup] Note: pip upgrade skipped (%v)\n", err)
		}
		if err := runStream(appDir, vpip, "install", "-e", target); err != nil {
			return "", err
		}
	} else {
		bootUv, err := ensureUv(baseDir)
		if err != nil {
			return "", err
		}
		if err := bootstrapWithUv(appDir, bootUv, vpy, target); err != nil {
			return "", err
		}
	}

	_ = os.WriteFile(marker, []byte(appVersion+"\n"), 0o644)
	return vpy, nil
}

func main() {
	selfTest := flag.Bool("self-test", false, "Verify embedded payload integrity and exit")
	host := flag.String("host", "127.0.0.1", "Bind host")
	port := flag.Int("port", 8765, "Preferred bind port")
	desktop := flag.Bool("desktop", false, "Install desktop extras (mss/pynput/pywebview) and open native window")
	noBrowser := flag.Bool("no-browser", false, "Do not auto-open browser on startup")
	nonInteractive := flag.Bool("non-interactive", false, "Do not prompt for Enter before exiting on error")
	flag.Parse()

	selfTestMode = *selfTest
	nonInteractiveMode = *nonInteractive

	if *selfTest {
		os.Exit(runSelfTest())
	}

	fmt.Println("============================================================")
	fmt.Printf("  %s v%s — WebInstaller & Launcher\n", appName, appVersion)
	fmt.Printf("  Credits: %s | 100%% Local External Automation\n", appCredits)
	fmt.Println("============================================================")

	exePath, err := os.Executable()
	if err != nil {
		fatalExit("", fmt.Sprintf("Error resolving executable path: %v", err))
	}
	exeDir := filepath.Dir(exePath)

	baseDir, err := userDataBaseDir()
	if err != nil {
		baseDir = exeDir
		fatalExit(baseDir, fmt.Sprintf("Error locating app data dir: %v", err))
	}

	var appDir string
	var profilesDir string

	if fileExists(filepath.Join(exeDir, "pyproject.toml")) && fileExists(filepath.Join(exeDir, "revmacro", "server.py")) {
		appDir = exeDir
		profilesDir = filepath.Join(exeDir, "profiles")
		fmt.Printf("[mode] Running in-place from %s\n", appDir)
	} else {
		appDir = filepath.Join(baseDir, "app-v"+appVersion)
		profilesDir = filepath.Join(baseDir, "userdata", "profiles")
		if !fileExists(filepath.Join(appDir, "revmacro", "server.py")) {
			fmt.Printf("[setup] Extracting Open Revolution Macro to %s...\n", appDir)
			if err := extractPayload(appDir); err != nil {
				fatalExit(baseDir, fmt.Sprintf("Error extracting payload: %v", err))
			}
		}
	}

	vpy, err := bootstrapEnv(baseDir, appDir, *desktop)
	if err != nil {
		fatalExit(baseDir, err.Error())
	}

	cliArgs := []string{"-m", "revmacro.cli", "--host", *host, "--port", fmt.Sprintf("%d", *port)}
	if *desktop {
		cliArgs = append(cliArgs, "--desktop")
	}
	if *noBrowser {
		cliArgs = append(cliArgs, "--no-browser")
	}
	if *nonInteractive {
		cliArgs = append(cliArgs, "--non-interactive")
	}

	cmd := exec.Command(vpy, cliArgs...)
	cmd.Dir = appDir
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	cmd.Stdin = os.Stdin
	cmd.Env = append(os.Environ(), "REVMACRO_PROFILES_DIR="+profilesDir)

	if err := cmd.Start(); err != nil {
		fatalExit(baseDir, fmt.Sprintf("Failed to start Open Revolution Macro: %v", err))
	}

	fmt.Println("[launch] Starting Open Revolution Macro Studio (Press Ctrl+C to quit)...")

	var interrupted atomic.Bool
	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, os.Interrupt, syscall.SIGTERM)
	go func() {
		<-sigCh
		interrupted.Store(true)
		if cmd.Process != nil {
			_ = cmd.Process.Signal(os.Interrupt)
			time.Sleep(500 * time.Millisecond)
			_ = cmd.Process.Kill()
		}
	}()

	if err := cmd.Wait(); err != nil {
		if interrupted.Load() {
			return
		}
		if exitErr, ok := err.(*exec.ExitError); ok {
			fatalExit(baseDir, fmt.Sprintf("Open Revolution Macro exited with code %d", exitErr.ExitCode()))
		}
		fatalExit(baseDir, fmt.Sprintf("Process error: %v", err))
	}
}
