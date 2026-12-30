// Projecthoney Desktop - Local Account Auth Unit Tests
// MIT License - Copyright (c) 2026 ARX

package localauth

import (
	"encoding/hex"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestPBKDF2SHA256Vector(t *testing.T) {
	// Standard RFC 7914 / PBKDF2-HMAC-SHA256 vector: P="password", S="salt", c=1, dkLen=32.
	dk := derivePBKDF2SHA256([]byte("password"), []byte("salt"), 1, 32)
	want := "120fb6cffcf8b32c43e7225256c4f837a86548c92ccc35480805987cb70be17b"
	if got := hex.EncodeToString(dk); got != want {
		t.Fatalf("PBKDF2 vector mismatch: got %s, want %s", got, want)
	}
}

func TestSetupLoginLockUpdateAndReset(t *testing.T) {
	dir := t.TempDir()
	acctPath := filepath.Join(dir, "local_account.json")
	mgr := NewManager(acctPath)

	st := mgr.Status()
	if st.Configured || !st.Unlocked {
		t.Fatalf("expected unconfigured unlocked initial status, got %+v", st)
	}

	// Reject short username and short password.
	if _, err := mgr.Setup("a", "", "strongpass", false); err == nil {
		t.Fatalf("expected error for 1-char username")
	}
	if _, err := mgr.Setup("arx_tester", "", "12345", false); err == nil {
		t.Fatalf("expected error for 5-char password")
	}

	// Create local account with lock_on_startup=true.
	st, err := mgr.Setup("Beekeeper", "", "HoneyPass99!", true)
	if err != nil {
		t.Fatalf("Setup failed: %v", err)
	}
	if !st.Configured || !st.Unlocked || st.Username != "Beekeeper" || !st.LockOnStartup {
		t.Fatalf("unexpected status after setup: %+v", st)
	}

	// File must never contain plaintext password.
	raw, err := os.ReadFile(acctPath)
	if err != nil {
		t.Fatalf("read account file failed: %v", err)
	}
	if strings.Contains(string(raw), "HoneyPass99!") {
		t.Fatalf("account file leaked plaintext password")
	}

	// Reload from disk -> lock_on_startup=true must start locked.
	reloaded := NewManager(acctPath)
	if !reloaded.IsLocked() || reloaded.Status().Unlocked {
		t.Fatalf("expected reloaded manager to start locked when lock_on_startup=true")
	}

	// Wrong password fails; right password unlocks (username case-insensitive).
	if _, err := reloaded.Login("beekeeper", "wrongpass"); err == nil {
		t.Fatalf("expected Login error on wrong password")
	}
	if _, err := reloaded.Login("otheruser", "HoneyPass99!"); err == nil {
		t.Fatalf("expected Login error on wrong username")
	}
	st, err = reloaded.Login("beekeeper", "HoneyPass99!")
	if err != nil {
		t.Fatalf("Login failed with valid credentials: %v", err)
	}
	if !st.Unlocked || reloaded.IsLocked() {
		t.Fatalf("expected unlocked after valid login, got %+v", st)
	}

	// Updating account requires current password.
	if _, err := reloaded.Setup("Beekeeper2", "wrong", "NewHoneyPass!", false); err == nil {
		t.Fatalf("expected error updating account without valid current password")
	}
	st, err = reloaded.Setup("Beekeeper2", "HoneyPass99!", "NewHoneyPass!", false)
	if err != nil {
		t.Fatalf("Setup update failed: %v", err)
	}
	if st.Username != "Beekeeper2" || st.LockOnStartup {
		t.Fatalf("unexpected updated status: %+v", st)
	}

	// Manual lock & startup lock toggle.
	if locked := reloaded.Lock(); locked.Unlocked || !reloaded.IsLocked() {
		t.Fatalf("expected Lock() to lock configured account, got %+v", locked)
	}
	if _, err := reloaded.Login("Beekeeper2", "NewHoneyPass!"); err != nil {
		t.Fatalf("re-login failed: %v", err)
	}
	st, err = reloaded.SetLockOnStartup(true)
	if err != nil || !st.LockOnStartup {
		t.Fatalf("SetLockOnStartup failed: %+v err=%v", st, err)
	}

	// ResetLocal requires exact "RESET".
	if _, err := reloaded.ResetLocal("reset"); err == nil {
		t.Fatalf("expected error for lowercase reset phrase")
	}
	if _, err := reloaded.ResetLocal("YES"); err == nil {
		t.Fatalf("expected error for wrong reset phrase")
	}
	st, err = reloaded.ResetLocal("RESET")
	if err != nil {
		t.Fatalf("ResetLocal failed: %v", err)
	}
	if st.Configured || !st.Unlocked {
		t.Fatalf("expected unconfigured unlocked after reset, got %+v", st)
	}
	if _, err := os.Stat(acctPath); !os.IsNotExist(err) {
		t.Fatalf("expected account file removed after ResetLocal")
	}
}

func TestVerifyCredentialsDoesNotUnlock(t *testing.T) {
	acctPath := filepath.Join(t.TempDir(), "local_account.json")
	mgr := NewManager(acctPath)
	if err := mgr.VerifyCredentials("user", "password"); err == nil {
		t.Fatalf("expected error when no account configured")
	}
	if _, err := mgr.Setup("RemoteUser", "", "RemotePass99!", true); err != nil {
		t.Fatalf("Setup failed: %v", err)
	}
	mgr.Lock()
	if !mgr.IsLocked() {
		t.Fatalf("expected locked manager")
	}
	if err := mgr.VerifyCredentials("remoteuser", "wrongpass"); err == nil {
		t.Fatalf("expected error on wrong password")
	}
	if err := mgr.VerifyCredentials("other", "RemotePass99!"); err == nil {
		t.Fatalf("expected error on wrong username")
	}
	if err := mgr.VerifyCredentials("  remoteuser ", "RemotePass99!"); err != nil {
		t.Fatalf("VerifyCredentials failed on valid credentials: %v", err)
	}
	if !mgr.IsLocked() || mgr.Status().Unlocked {
		t.Fatalf("VerifyCredentials must NOT mutate unlocked state")
	}
}
