// Projecthoney Desktop - On-Device Local Account Lock (PBKDF2-HMAC-SHA256)
// MIT License - Copyright (c) 2026 ARX

package localauth

import (
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/base64"
	"encoding/binary"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"time"
)

const (
	accountRecordVersion = 1
	pbkdf2Iterations     = 210000
	saltByteLen          = 16
	derivedByteLen       = 32
	minUsernameLen       = 2
	maxUsernameLen       = 40
	minPasswordLen       = 6
	maxPasswordLen       = 256
)

// Status describes the safe public state of the on-device local account lock.
// Plaintext passwords and password hashes are never included.
type Status struct {
	Configured    bool   `json:"configured"`
	Unlocked      bool   `json:"unlocked"`
	Username      string `json:"username"`
	LockOnStartup bool   `json:"lock_on_startup"`
	UpdatedAt     string `json:"updated_at"`
	StoragePath   string `json:"storage_path"`
}

type accountRecord struct {
	Version       int    `json:"version"`
	Username      string `json:"username"`
	SaltB64       string `json:"salt_b64"`
	HashB64       string `json:"hash_b64"`
	Iterations    int    `json:"iterations"`
	LockOnStartup bool   `json:"lock_on_startup"`
	UpdatedAt     string `json:"updated_at"`
}

// DefaultAccountPath resolves the per-user local storage path outside the app/repo folder.
func DefaultAccountPath() string {
	if runtime.GOOS == "windows" {
		if localAppData := strings.TrimSpace(os.Getenv("LOCALAPPDATA")); localAppData != "" {
			return filepath.Join(localAppData, "Projecthoney", "local_account.json")
		}
	}
	if cfgDir, err := os.UserConfigDir(); err == nil && strings.TrimSpace(cfgDir) != "" {
		return filepath.Join(cfgDir, "Projecthoney", "local_account.json")
	}
	return filepath.Join(os.TempDir(), "Projecthoney", "local_account.json")
}

// derivePBKDF2SHA256 implements RFC 2898 PBKDF2-HMAC-SHA256 using only Go stdlib.
func derivePBKDF2SHA256(password, salt []byte, iter, keyLen int) []byte {
	const hashLen = sha256.Size
	numBlocks := (keyLen + hashLen - 1) / hashLen
	dk := make([]byte, 0, numBlocks*hashLen)
	var blockIdx [4]byte

	u := make([]byte, hashLen)
	t := make([]byte, hashLen)
	for block := 1; block <= numBlocks; block++ {
		binary.BigEndian.PutUint32(blockIdx[:], uint32(block))
		mac := hmac.New(sha256.New, password)
		mac.Write(salt)
		mac.Write(blockIdx[:])
		u = mac.Sum(u[:0])
		copy(t, u)

		for j := 2; j <= iter; j++ {
			mac.Reset()
			mac.Write(u)
			u = mac.Sum(u[:0])
			for k := 0; k < hashLen; k++ {
				t[k] ^= u[k]
			}
		}
		dk = append(dk, t...)
	}
	return dk[:keyLen]
}

// Manager persists and verifies an optional on-device username/password lock.
type Manager struct {
	mu         sync.RWMutex
	path       string
	ephemeral  bool
	configured bool
	unlocked   bool
	record     accountRecord
}

// NewManager creates an auth manager backed by path (or DefaultAccountPath when empty).
func NewManager(path string) *Manager {
	resolved := strings.TrimSpace(path)
	if resolved == "" {
		resolved = DefaultAccountPath()
	}
	m := &Manager{
		path:     resolved,
		unlocked: true,
	}
	m.loadFromDisk()
	return m
}

// NewInMemoryManager creates a non-persisting manager for isolated unit tests with no config path.
func NewInMemoryManager() *Manager {
	return &Manager{
		path:      "memory://local_account.json",
		ephemeral: true,
		unlocked:  true,
	}
}

func (m *Manager) loadFromDisk() {
	if m.ephemeral || m.path == "" {
		return
	}
	data, err := os.ReadFile(m.path)
	if err != nil {
		return
	}
	var rec accountRecord
	if err := json.Unmarshal(data, &rec); err != nil {
		return
	}
	if strings.TrimSpace(rec.Username) == "" || rec.SaltB64 == "" || rec.HashB64 == "" || rec.Iterations < 1000 {
		return
	}
	m.configured = true
	m.record = rec
	m.unlocked = !rec.LockOnStartup
}

func (m *Manager) statusLocked() Status {
	if !m.configured {
		return Status{
			Configured:    false,
			Unlocked:      true,
			Username:      "",
			LockOnStartup: false,
			UpdatedAt:     "",
			StoragePath:   m.path,
		}
	}
	return Status{
		Configured:    true,
		Unlocked:      m.unlocked,
		Username:      m.record.Username,
		LockOnStartup: m.record.LockOnStartup,
		UpdatedAt:     m.record.UpdatedAt,
		StoragePath:   m.path,
	}
}

// Status returns a safe snapshot of current local account lock state.
func (m *Manager) Status() Status {
	m.mu.RLock()
	defer m.mu.RUnlock()
	return m.statusLocked()
}

// IsLocked reports whether a local account is configured and currently locked.
func (m *Manager) IsLocked() bool {
	m.mu.RLock()
	defer m.mu.RUnlock()
	return m.configured && !m.unlocked
}

func verifyRecordPassword(rec accountRecord, password string) bool {
	salt, err := base64.StdEncoding.DecodeString(rec.SaltB64)
	if err != nil || len(salt) == 0 {
		return false
	}
	expectedHash, err := base64.StdEncoding.DecodeString(rec.HashB64)
	if err != nil || len(expectedHash) == 0 {
		return false
	}
	iters := rec.Iterations
	if iters < 1000 {
		return false
	}
	derived := derivePBKDF2SHA256([]byte(password), salt, iters, len(expectedHash))
	return subtle.ConstantTimeCompare(derived, expectedHash) == 1
}

// Setup creates or updates the on-device local account.
// If an account is already configured, currentPassword must match before updating.
func (m *Manager) Setup(username, currentPassword, newPassword string, lockOnStartup bool) (Status, error) {
	cleanUser := strings.TrimSpace(username)
	if len(cleanUser) < minUsernameLen || len(cleanUser) > maxUsernameLen {
		return m.Status(), fmt.Errorf("username must be between %d and %d characters", minUsernameLen, maxUsernameLen)
	}
	if len(newPassword) < minPasswordLen {
		return m.Status(), fmt.Errorf("new password must be at least %d characters", minPasswordLen)
	}
	if len(newPassword) > maxPasswordLen {
		return m.Status(), fmt.Errorf("new password must be at most %d characters", maxPasswordLen)
	}

	m.mu.Lock()
	defer m.mu.Unlock()

	if m.configured {
		if len(currentPassword) == 0 || len(currentPassword) > maxPasswordLen || !verifyRecordPassword(m.record, currentPassword) {
			return m.statusLocked(), errors.New("current password is incorrect")
		}
	}

	salt := make([]byte, saltByteLen)
	if _, err := rand.Read(salt); err != nil {
		return m.statusLocked(), fmt.Errorf("generate salt: %w", err)
	}
	derived := derivePBKDF2SHA256([]byte(newPassword), salt, pbkdf2Iterations, derivedByteLen)

	rec := accountRecord{
		Version:       accountRecordVersion,
		Username:      cleanUser,
		SaltB64:       base64.StdEncoding.EncodeToString(salt),
		HashB64:       base64.StdEncoding.EncodeToString(derived),
		Iterations:    pbkdf2Iterations,
		LockOnStartup: lockOnStartup,
		UpdatedAt:     time.Now().UTC().Format(time.RFC3339),
	}

	if err := m.saveAtomicLocked(rec); err != nil {
		return m.statusLocked(), err
	}
	m.record = rec
	m.configured = true
	m.unlocked = true
	return m.statusLocked(), nil
}

func (m *Manager) verifyCredentialsLocked(username, password string) bool {
	if !m.configured || len(password) > maxPasswordLen {
		return false
	}
	gotUser := strings.ToLower(strings.TrimSpace(username))
	wantUser := strings.ToLower(strings.TrimSpace(m.record.Username))
	userMatch := subtle.ConstantTimeCompare([]byte(gotUser), []byte(wantUser)) == 1
	// Always run password verification so timing does not leak whether username matched.
	passMatch := verifyRecordPassword(m.record, password)
	return userMatch && passMatch
}

// VerifyCredentials checks username and password in constant time without mutating unlocked state.
func (m *Manager) VerifyCredentials(username, password string) error {
	m.mu.RLock()
	defer m.mu.RUnlock()

	if !m.configured {
		return errors.New("no local account is configured yet")
	}
	if !m.verifyCredentialsLocked(username, password) {
		return errors.New("invalid username or password")
	}
	return nil
}

// Login verifies username and password in constant time and unlocks the app on match.
func (m *Manager) Login(username, password string) (Status, error) {
	m.mu.Lock()
	defer m.mu.Unlock()

	if !m.configured {
		return m.statusLocked(), errors.New("no local account is configured yet")
	}
	if !m.verifyCredentialsLocked(username, password) {
		return m.statusLocked(), errors.New("invalid username or password")
	}
	m.unlocked = true
	return m.statusLocked(), nil
}

// Lock immediately locks the app if a local account is configured.
func (m *Manager) Lock() Status {
	m.mu.Lock()
	defer m.mu.Unlock()
	if m.configured {
		m.unlocked = false
	}
	return m.statusLocked()
}

// SetLockOnStartup updates whether the app starts locked on launch.
func (m *Manager) SetLockOnStartup(enabled bool) (Status, error) {
	m.mu.Lock()
	defer m.mu.Unlock()

	if !m.configured {
		return m.statusLocked(), errors.New("no local account is configured yet")
	}
	next := m.record
	next.LockOnStartup = enabled
	next.UpdatedAt = time.Now().UTC().Format(time.RFC3339)
	if err := m.saveAtomicLocked(next); err != nil {
		return m.statusLocked(), err
	}
	m.record = next
	return m.statusLocked(), nil
}

// ResetLocal removes the on-device local account file after exact "RESET" confirmation.
func (m *Manager) ResetLocal(confirmPhrase string) (Status, error) {
	if confirmPhrase != "RESET" {
		return m.Status(), errors.New("type exact word RESET to remove the local lock")
	}
	m.mu.Lock()
	defer m.mu.Unlock()

	if !m.ephemeral && m.path != "" {
		if err := os.Remove(m.path); err != nil && !errors.Is(err, os.ErrNotExist) {
			return m.statusLocked(), fmt.Errorf("remove local account file: %w", err)
		}
	}
	m.record = accountRecord{}
	m.configured = false
	m.unlocked = true
	return m.statusLocked(), nil
}

func (m *Manager) saveAtomicLocked(rec accountRecord) error {
	if m.ephemeral {
		return nil
	}
	payload, err := json.MarshalIndent(rec, "", "  ")
	if err != nil {
		return fmt.Errorf("marshal local account: %w", err)
	}
	payload = append(payload, '\n')

	dir := filepath.Dir(m.path)
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return fmt.Errorf("create local account dir: %w", err)
	}
	tmp, err := os.CreateTemp(dir, ".local-account-*.tmp")
	if err != nil {
		return fmt.Errorf("create temp account file: %w", err)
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
		return fmt.Errorf("write temp account file: %w", err)
	}
	if err := tmp.Sync(); err != nil {
		_ = tmp.Close()
		return fmt.Errorf("sync temp account file: %w", err)
	}
	if err := tmp.Close(); err != nil {
		return fmt.Errorf("close temp account file: %w", err)
	}
	_ = os.Chmod(tmpPath, 0o600)
	if err := os.Rename(tmpPath, m.path); err != nil {
		return fmt.Errorf("rename local account file: %w", err)
	}
	cleanup = false
	return nil
}
