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


def test_gitignore_hides_dotenv_variants_but_tracks_example():
    import subprocess

    ignored_paths = [".env", ".env.local", ".env.production", "my_personal.env", "nested/.env"]
    for rel in ignored_paths:
        res = subprocess.run(
            ["git", "check-ignore", "-q", rel],
            cwd=REPO_ROOT,
            check=False,
        )
        assert res.returncode == 0, f"Expected .gitignore to hide {rel!r}"

    example_res = subprocess.run(
        ["git", "check-ignore", "-q", ".env.example"],
        cwd=REPO_ROOT,
        check=False,
    )
    assert example_res.returncode != 0, ".env.example must remain trackable as a safe template"


def test_dotenv_api_key_vault_and_masked_endpoint(tmp_path: Path, monkeypatch):
    from fastapi.testclient import TestClient

    import revmacro.server as srv
    from revmacro.core.security import LocalSecretVault, parse_dotenv

    for var in (
        "PROJECTHONEY_API_KEY",
        "REVMACRO_API_KEY",
        "PROJECTHONEY_DISCORD_WEBHOOK_URL",
        "REVMACRO_DISCORD_WEBHOOK_URL",
    ):
        monkeypatch.delenv(var, raising=False)

    dotenv_file = tmp_path / ".env"
    vault_file = tmp_path / ".projecthoney_secrets.json"
    fake_hook = "https://" + "discord.com" + "/api/webhooks/111/test_hook"
    dotenv_file.write_text(
        f"# comment preserved\nexport PROJECTHONEY_DISCORD_WEBHOOK_URL='{fake_hook}'\n",
        encoding="utf-8",
    )

    vault = LocalSecretVault(vault_path=vault_file, dotenv_paths=(dotenv_file,))
    assert vault.has_api_key() is False
    assert vault.get_webhook_url() == fake_hook

    sample_key = "test_local_only_key_" + ("X" * 18)
    written_path = vault.set_api_key(sample_key)
    assert written_path == dotenv_file
    assert stat.S_IMODE(dotenv_file.stat().st_mode) == 0o600
    assert vault.has_api_key() is True
    assert vault.get_api_key() == sample_key
    # Existing .env entries and comments remain intact
    parsed = parse_dotenv(dotenv_file)
    assert parsed["PROJECTHONEY_API_KEY"] == sample_key
    assert parsed["PROJECTHONEY_DISCORD_WEBHOOK_URL"] == fake_hook
    assert "# comment preserved" in dotenv_file.read_text(encoding="utf-8")

    # Verify HTTP API saves and clears .env without ever echoing the raw key
    monkeypatch.setattr(srv.orchestrator.store, "vault", vault)
    with TestClient(srv.app) as client:
        clear_resp = client.post("/api/secrets/apikey", json={"api_key": ""})
        assert clear_resp.status_code == 200
        assert clear_resp.json()["api_key_configured"] is False

        save_resp = client.post("/api/secrets/apikey", json={"api_key": sample_key})
        assert save_resp.status_code == 200
        body = save_resp.json()
        assert body["saved"] is True
        assert body["api_key_configured"] is True
        assert sample_key not in json.dumps(body)

        status_resp = client.get("/api/status")
        assert status_resp.status_code == 200
        status_body = status_resp.json()
        assert status_body["api_key_configured"] is True
        assert sample_key not in json.dumps(status_body)


def test_executable_payload_excludes_dotenv_and_secret_vault():
    import scripts.build_executables as be

    assert ".env" not in be.TOP_LEVEL_FILES
    assert ".projecthoney_secrets.json" not in be.TOP_LEVEL_FILES
    assert ".revmacro_secrets.json" not in be.TOP_LEVEL_FILES
    assert ".env.example" in be.TOP_LEVEL_FILES
