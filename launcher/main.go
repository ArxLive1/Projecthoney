// Open Revolution Macro v0.1.0 — Standalone Cross-Platform Executor & Launcher
// Credits: ARX
//
// Operates 100% externally (screen capture + OS input via Python revmacro).
// Zero Roblox client injection, zero DLL hooking, zero paid cloud API keys.

package main

import (
	"archive/zip"
	"bytes"
	_ "embed"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"time"
)

//go:embed payload.zip
var embeddedPayload []byte

const (
	appName    = "Open Revolution Macro"
	appVersion = "0.1.0"
	appCredits = "ARX"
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
	for _, cand := range candidates {
		path, err := exec.LookPath(cand[0])
		if err != nil {
			continue
		}
		args := append(cand[1:], "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)")
		cmd := exec.Command(path, args...)
		if err := cmd.Run(); err == nil {
			return path, cand[1:]
		}
	}
	return "", nil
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

func bootstrapEnv(appDir string, desktop bool) (string, error) {
	vpy, vpip := venvPaths(appDir)
	marker := filepath.Join(appDir, ".bootstrapped-"+appVersion)
	if desktop {
		marker = filepath.Join(appDir, ".bootstrapped-"+appVersion+"-desktop")
	}
	if fileExists(vpy) && fileExists(marker) {
		return vpy, nil
	}

	target := "."
	if desktop {
		target = ".[desktop]"
	}

	if uvPath, err := exec.LookPath("uv"); err == nil {
		if !fileExists(vpy) {
			fmt.Println("[setup] Creating virtual environment with uv...")
			if err := runStream(appDir, uvPath, "venv", ".venv"); err != nil {
				return "", err
			}
		}
		fmt.Printf("[setup] Installing Open Revolution Macro (%s) with uv...\n", target)
		if err := runStream(appDir, uvPath, "pip", "install", "--python", vpy, "-e", target); err != nil {
			return "", err
		}
	} else {
		sysPy, pyArgs := findPython()
		if sysPy == "" {
			return "", fmt.Errorf("Python 3.11+ was not found on PATH.\nInstall Python 3.11+ from https://www.python.org/downloads/ (check 'Add python.exe to PATH') and run this launcher again.")
		}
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
	}

	_ = os.WriteFile(marker, []byte(appVersion+"\n"), 0o644)
	return vpy, nil
}

func openBrowser(url string) {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "windows":
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", url)
	case "darwin":
		cmd = exec.Command("open", url)
	default:
		cmd = exec.Command("xdg-open", url)
	}
	_ = cmd.Start()
}

func waitAndOpenBrowser(host string, port int) {
	addr := fmt.Sprintf("%s:%d", host, port)
	url := fmt.Sprintf("http://%s", addr)
	for i := 0; i < 60; i++ {
		conn, err := net.DialTimeout("tcp", addr, 250*time.Millisecond)
		if err == nil {
			_ = conn.Close()
			openBrowser(url)
			return
		}
		time.Sleep(250 * time.Millisecond)
	}
}

func main() {
	selfTest := flag.Bool("self-test", false, "Verify embedded payload integrity and exit")
	host := flag.String("host", "127.0.0.1", "Bind host")
	port := flag.Int("port", 8765, "Bind port")
	desktop := flag.Bool("desktop", false, "Install desktop extras (mss/pynput/pywebview) and open native window")
	noBrowser := flag.Bool("no-browser", false, "Do not auto-open browser on startup")
	flag.Parse()

	if *selfTest {
		os.Exit(runSelfTest())
	}

	fmt.Println("============================================================")
	fmt.Printf("  %s v%s — Standalone Executor & Launcher\n", appName, appVersion)
	fmt.Printf("  Credits: %s | 100%% Local External Automation\n", appCredits)
	fmt.Println("============================================================")

	exePath, err := os.Executable()
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error resolving executable path: %v\n", err)
		os.Exit(1)
	}
	exeDir := filepath.Dir(exePath)

	var appDir string
	var profilesDir string

	if fileExists(filepath.Join(exeDir, "pyproject.toml")) && fileExists(filepath.Join(exeDir, "revmacro", "server.py")) {
		appDir = exeDir
		profilesDir = filepath.Join(exeDir, "profiles")
		fmt.Printf("[mode] Running in-place from %s\n", appDir)
	} else {
		baseDir, err := userDataBaseDir()
		if err != nil {
			fmt.Fprintf(os.Stderr, "Error locating app data dir: %v\n", err)
			os.Exit(1)
		}
		appDir = filepath.Join(baseDir, "app-v"+appVersion)
		profilesDir = filepath.Join(baseDir, "userdata", "profiles")
		if !fileExists(filepath.Join(appDir, "revmacro", "server.py")) {
			fmt.Printf("[setup] Extracting Open Revolution Macro to %s...\n", appDir)
			if err := extractPayload(appDir); err != nil {
				fmt.Fprintf(os.Stderr, "Error extracting payload: %v\n", err)
				os.Exit(1)
			}
		}
	}

	vpy, err := bootstrapEnv(appDir, *desktop)
	if err != nil {
		fmt.Fprintf(os.Stderr, "\n[error] %v\n", err)
		os.Exit(1)
	}

	cliArgs := []string{"-m", "revmacro.cli", "--host", *host, "--port", fmt.Sprintf("%d", *port)}
	if *desktop {
		cliArgs = append(cliArgs, "--desktop")
	}

	cmd := exec.Command(vpy, cliArgs...)
	cmd.Dir = appDir
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	cmd.Stdin = os.Stdin
	cmd.Env = append(os.Environ(), "REVMACRO_PROFILES_DIR="+profilesDir)

	if err := cmd.Start(); err != nil {
		fmt.Fprintf(os.Stderr, "[error] Failed to start Open Revolution Macro: %v\n", err)
		os.Exit(1)
	}

	fmt.Printf("[ready] Studio URL: http://%s:%d (Press Ctrl+C to quit)\n", *host, *port)
	if !*noBrowser && !*desktop {
		go waitAndOpenBrowser(*host, *port)
	}

	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, os.Interrupt, syscall.SIGTERM)
	go func() {
		<-sigCh
		if cmd.Process != nil {
			_ = cmd.Process.Signal(os.Interrupt)
			time.Sleep(500 * time.Millisecond)
			_ = cmd.Process.Kill()
		}
	}()

	if err := cmd.Wait(); err != nil {
		if exitErr, ok := err.(*exec.ExitError); ok {
			os.Exit(exitErr.ExitCode())
		}
		fmt.Fprintf(os.Stderr, "[exit] %v\n", err)
		os.Exit(1)
	}
}
