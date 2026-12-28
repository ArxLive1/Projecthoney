// Projecthoney Desktop - Python Vision Worker Supervisor
// MIT License - Copyright (c) 2026 ARX

package proc

import (
	"bufio"
	"context"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"time"
)

// Options configures how Supervisor launches the Python vision worker.
type Options struct {
	WSURL         string
	UsePipe       bool
	PipeHandler   func(r io.Reader, w io.WriteCloser)
	ConfigPath    string
	CaptureSource string
	Overlay       bool
	LogFn         func(level, msg string)
}

// Supervisor launches, monitors, logs, and cleanly stops the Python vision worker.
type Supervisor struct {
	opts Options

	mu     sync.Mutex
	cmd    *exec.Cmd
	stdin  io.WriteCloser
	cancel context.CancelFunc
	doneCh chan struct{}
}

// NewSupervisor constructs a Python vision worker supervisor.
func NewSupervisor(opts Options) *Supervisor {
	return &Supervisor{opts: opts}
}

func (s *Supervisor) log(level, msg string) {
	if s.opts.LogFn != nil {
		s.opts.LogFn(level, msg)
	}
}

// Start spawns the supervisor loop in the background with restart backoff.
func (s *Supervisor) Start(parentCtx context.Context) {
	s.mu.Lock()
	if s.cancel != nil {
		s.mu.Unlock()
		return
	}
	ctx, cancel := context.WithCancel(parentCtx)
	s.cancel = cancel
	s.doneCh = make(chan struct{})
	doneCh := s.doneCh
	s.mu.Unlock()

	go func() {
		defer close(doneCh)
		backoff := time.Second
		for {
			if ctx.Err() != nil {
				return
			}
			pyExe, repoRoot, workerScript, err := s.discoverPaths()
			if err != nil {
				s.log("warn", fmt.Sprintf("Vision worker not started: %v", err))
				select {
				case <-ctx.Done():
					return
				case <-time.After(5 * time.Second):
					continue
				}
			}
			started := time.Now()
			err = s.runOnce(ctx, pyExe, repoRoot, workerScript)
			if ctx.Err() != nil {
				return
			}
			if time.Since(started) > 15*time.Second {
				backoff = time.Second
			}
			if err != nil {
				s.log("warn", fmt.Sprintf("Vision worker exited: %v (restarting in %v)", err, backoff))
			} else {
				s.log("info", "Vision worker exited cleanly")
				return
			}
			select {
			case <-ctx.Done():
				return
			case <-time.After(backoff):
			}
			if backoff < 10*time.Second {
				backoff *= 2
			}
		}
	}()
}

// Stop terminates the running vision worker cleanly and waits briefly for exit.
func (s *Supervisor) Stop() {
	s.mu.Lock()
	cancel := s.cancel
	cmd := s.cmd
	stdin := s.stdin
	doneCh := s.doneCh
	s.mu.Unlock()

	if cancel != nil {
		cancel()
	}
	if stdin != nil {
		_ = stdin.Close()
	}
	if cmd != nil {
		terminateProcess(cmd)
	}
	if doneCh == nil {
		return
	}
	select {
	case <-doneCh:
	case <-time.After(2 * time.Second):
		s.mu.Lock()
		activeCmd := s.cmd
		s.mu.Unlock()
		if activeCmd != nil && activeCmd.Process != nil {
			_ = activeCmd.Process.Kill()
		}
		select {
		case <-doneCh:
		case <-time.After(500 * time.Millisecond):
		}
	}
}

func (s *Supervisor) runOnce(ctx context.Context, exePath, workDir, workerScript string) error {
	if s.opts.UsePipe && s.opts.PipeHandler == nil {
		return fmt.Errorf("PipeHandler is required when UsePipe is enabled")
	}

	args := make([]string, 0, 8)
	if workerScript != "" {
		args = append(args, workerScript)
	}
	if s.opts.UsePipe {
		args = append(args, "--pipe")
	} else {
		args = append(args, "--ws-url", s.opts.WSURL)
	}
	if s.opts.ConfigPath != "" {
		args = append(args, "--config", s.opts.ConfigPath)
	}
	if s.opts.CaptureSource != "" {
		args = append(args, "--source", s.opts.CaptureSource)
	}
	if !s.opts.Overlay {
		args = append(args, "--no-overlay")
	}

	cmd := exec.CommandContext(ctx, exePath, args...)
	if workDir != "" {
		cmd.Dir = workDir
	}
	cmd.SysProcAttr = HiddenSysProcAttr()

	var stdinPipe io.WriteCloser
	var err error
	if s.opts.UsePipe {
		stdinPipe, err = cmd.StdinPipe()
		if err != nil {
			return err
		}
	}

	cmd.Cancel = func() error {
		if stdinPipe != nil {
			_ = stdinPipe.Close()
		}
		terminateProcess(cmd)
		return nil
	}
	cmd.WaitDelay = 2 * time.Second
	env := os.Environ()
	if workerScript != "" && workDir != "" {
		env = setEnv(env, "PYTHONPATH", prependPath(os.Getenv("PYTHONPATH"), workDir))
	}
	env = setEnv(env, "PYTHONUNBUFFERED", "1")
	cmd.Env = env

	stdout, err := cmd.StdoutPipe()
	if err != nil {
		if stdinPipe != nil {
			_ = stdinPipe.Close()
		}
		return err
	}
	stderr, err := cmd.StderrPipe()
	if err != nil {
		if stdinPipe != nil {
			_ = stdinPipe.Close()
		}
		return err
	}

	mode := "ws"
	if s.opts.UsePipe {
		mode = "pipe"
	}
	if workerScript == "" {
		s.log("info", fmt.Sprintf("Starting vision worker: %s (%s)", filepath.Base(exePath), mode))
	} else {
		s.log("info", fmt.Sprintf("Starting vision worker: %s %s (%s)", filepath.Base(exePath), filepath.Base(workerScript), mode))
	}
	if err := cmd.Start(); err != nil {
		if stdinPipe != nil {
			_ = stdinPipe.Close()
		}
		return err
	}

	s.mu.Lock()
	s.cmd = cmd
	s.stdin = stdinPipe
	s.mu.Unlock()

	var wg sync.WaitGroup
	wg.Add(2)
	if s.opts.UsePipe {
		go func() {
			defer wg.Done()
			s.opts.PipeHandler(stdout, stdinPipe)
		}()
	} else {
		go func() {
			defer wg.Done()
			s.streamLines(stdout, "info")
		}()
	}
	go func() {
		defer wg.Done()
		s.streamLines(stderr, "warn")
	}()

	waitErr := cmd.Wait()
	wg.Wait()

	s.mu.Lock()
	s.cmd = nil
	s.stdin = nil
	s.mu.Unlock()
	return waitErr
}

func (s *Supervisor) streamLines(r io.Reader, level string) {
	sc := bufio.NewScanner(r)
	buf := make([]byte, 0, 16*1024)
	sc.Buffer(buf, 64*1024)
	for sc.Scan() {
		line := strings.TrimSpace(sc.Text())
		if line != "" {
			s.log(level, "[vision] "+line)
		}
	}
}

func (s *Supervisor) findFrozenVisionBinary() (string, string) {
	binName := "projecthoney-vision"
	if runtime.GOOS == "windows" {
		binName = "projecthoney-vision.exe"
	}
	var candidates []string
	addDir := func(dir string) {
		if dir == "" {
			return
		}
		candidates = append(candidates,
			filepath.Join(dir, binName),
			filepath.Join(dir, "dist", binName),
		)
	}
	if exe, err := os.Executable(); err == nil {
		exeDir := filepath.Dir(exe)
		addDir(exeDir)
		addDir(filepath.Dir(exeDir))
	}
	if s.opts.ConfigPath != "" {
		addDir(filepath.Dir(s.opts.ConfigPath))
	}
	for _, cand := range candidates {
		st, statErr := os.Stat(cand)
		if statErr != nil || st.IsDir() {
			continue
		}
		if runtime.GOOS != "windows" && st.Mode()&0o111 == 0 {
			continue
		}
		if abs, absErr := filepath.Abs(cand); absErr == nil {
			cand = abs
		}
		return cand, filepath.Dir(cand)
	}
	return "", ""
}

func (s *Supervisor) discoverPaths() (pyExe, repoRoot, workerScript string, err error) {
	if frozenBin, frozenDir := s.findFrozenVisionBinary(); frozenBin != "" {
		return frozenBin, frozenDir, "", nil
	}

	searchRoots := candidateDirs(s.opts.ConfigPath)

	for _, dir := range searchRoots {
		for _, rel := range []string{
			filepath.Join("desktop", "vision", "worker.py"),
			filepath.Join("vision", "worker.py"),
		} {
			cand := filepath.Join(dir, rel)
			if st, statErr := os.Stat(cand); statErr == nil && !st.IsDir() {
				workerScript = cand
				if strings.HasSuffix(rel, filepath.Join("desktop", "vision", "worker.py")) {
					repoRoot = dir
				} else {
					repoRoot = filepath.Dir(dir)
				}
				break
			}
		}
		if workerScript != "" {
			break
		}
	}
	if workerScript == "" {
		return "", "", "", fmt.Errorf("could not locate projecthoney-vision binary or desktop/vision/worker.py")
	}

	var pyCandidates []string
	for _, dir := range append([]string{repoRoot}, searchRoots...) {
		if dir == "" {
			continue
		}
		if runtime.GOOS == "windows" {
			pyCandidates = append(pyCandidates,
				filepath.Join(dir, ".venv", "Scripts", "pythonw.exe"),
				filepath.Join(dir, ".venv", "Scripts", "python.exe"),
				filepath.Join(dir, "python", "pythonw.exe"),
				filepath.Join(dir, "python", "python.exe"),
			)
		} else {
			pyCandidates = append(pyCandidates,
				filepath.Join(dir, ".venv", "bin", "python3"),
				filepath.Join(dir, ".venv", "bin", "python"),
			)
		}
	}
	for _, cand := range pyCandidates {
		if st, statErr := os.Stat(cand); statErr == nil && !st.IsDir() {
			pyExe = cand
			break
		}
	}
	if pyExe == "" {
		lookNames := []string{"python3", "python"}
		if runtime.GOOS == "windows" {
			lookNames = []string{"pythonw.exe", "python.exe", "python3.exe"}
		}
		for _, name := range lookNames {
			if p, lookErr := exec.LookPath(name); lookErr == nil {
				pyExe = p
				break
			}
		}
	}
	if pyExe == "" {
		return "", "", "", fmt.Errorf("python executable not found")
	}
	return pyExe, repoRoot, workerScript, nil
}

func candidateDirs(configPath string) []string {
	var out []string
	seen := make(map[string]bool)
	add := func(d string) {
		if d == "" {
			return
		}
		abs, err := filepath.Abs(d)
		if err != nil {
			abs = d
		}
		for i := 0; i < 4; i++ {
			if !seen[abs] {
				seen[abs] = true
				out = append(out, abs)
			}
			parent := filepath.Dir(abs)
			if parent == abs {
				break
			}
			abs = parent
		}
	}
	if configPath != "" {
		add(filepath.Dir(configPath))
	}
	if exe, err := os.Executable(); err == nil {
		add(filepath.Dir(exe))
	}
	if cwd, err := os.Getwd(); err == nil {
		add(cwd)
	}
	return out
}

func setEnv(env []string, key, value string) []string {
	prefix := key + "="
	for i, kv := range env {
		if strings.HasPrefix(kv, prefix) {
			env[i] = prefix + value
			return env
		}
	}
	return append(env, prefix+value)
}

func prependPath(existing, add string) string {
	if existing == "" {
		return add
	}
	return add + string(os.PathListSeparator) + existing
}
