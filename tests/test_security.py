"""Security & anti-leak tests ensuring zero exposed keys, tokens, or webhooks."""

from __future__ import annotations

import json
import stat
from pathlib import Path

from revmacro.core.config import ProfileStore
from revmacro.core.security import mask_secret, redact_secrets, scan_directory_for_secrets

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_repo_contains_no_secrets_or_personal_email():
    findings = scan_directory_for_secrets(REPO_ROOT)
    assert findings == [], f"Unexpected secret findings: {findings}"

    # Verify personal email does not appear anywhere in tracked source files
    needle = "54703ar" + "@gmail.com"
    for p in REPO_ROOT.rglob("*"):
        if not p.is_file():
            continue
        parts = p.relative_to(REPO_ROOT).parts
        if any(d in parts for d in (".venv", ".git", "__pycache__", ".pytest_cache")):
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        assert needle not in txt, f"Personal email leaked in {p}"


def test_redact_secrets_masks_all_known_formats():
    # Built dynamically so test source itself contains zero literal secret patterns
    g_key = "AI" + "za" + ("A" * 35)
    sk_key = "sk" + "-" + ("B" * 24)
    gh_tok = "gh" + "p_" + ("C" * 24)
    aws_key = "AK" + "IA" + ("D" * 16)
    wh_url = "https://" + "discord.com" + "/api/webhooks/123456789/abcdefGHIJKLMN_1234"

    sample = f"g={g_key} s={sk_key} gh={gh_tok} a={aws_key} w={wh_url}"
    redacted = redact_secrets(sample)

    for raw in (g_key, sk_key, gh_tok, aws_key, wh_url):
        assert raw not in redacted
    assert "[REDACTED:Google API Key]" in redacted
    assert "[REDACTED:OpenAI/Generic sk- Key]" in redacted
    assert "[REDACTED:GitHub Token]" in redacted
    assert "[REDACTED:AWS Access Key]" in redacted
    assert "[REDACTED:Discord Webhook]" in redacted
    assert mask_secret("") == ""
    assert "hidden" in mask_secret("something")


def test_profile_store_strips_webhook_into_local_vault(tmp_path: Path):
    profiles_dir = tmp_path / "profiles"
    vault_file = tmp_path / ".revmacro_secrets.json"
    store = ProfileStore(profiles_dir=profiles_dir, vault_path=vault_file)

    fake_wh = "https://" + "discord.com" + "/api/webhooks/999999999/SecretTestWebhookToken"
    profile = store.get_active()
    profile.webhook_url = fake_wh
    saved = store.save(profile)

    # Returned & persisted profile JSON must have webhook_url stripped
    assert saved.webhook_url == ""
    raw_disk = json.loads((profiles_dir / f"{saved.id}.json").read_text(encoding="utf-8"))
    assert raw_disk["webhook_url"] == ""
    assert fake_wh not in json.dumps(raw_disk)

    # Vault stores the webhook locally with owner-only permissions
    assert store.vault.has_webhook() is True
    assert store.vault.get_webhook_url() == fake_wh
    mode = stat.S_IMODE(vault_file.stat().st_mode)
    assert mode == 0o600
