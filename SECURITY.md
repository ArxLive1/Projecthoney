# Security & Privacy Policy

**Credits: ARX**

**Projecthoney** is designed so you can safely share your code and hive profiles publicly without exposing personal credentials, webhooks, or billing keys.

## Zero Paid Cloud APIs

- Computer vision (`revmacro/vision/`) runs **100% locally** using NumPy/Pillow and optional local `.onnx` weights.
- Utility-curve gathering, haste-compensated patterns, A\* pathfinding, Smart Planters+, Beesmas 2026 automation, and Vic Hop run **100% locally** with zero external AI/cloud API calls and zero billing credentials.

## Automatic Secret Isolation

- Optional Discord webhook URLs are **automatically stripped** from git-tracked `profiles/*.json` files and exported profile JSON whenever you save a profile (`ProfileStore.save`).
- Optional personal API keys (`PROJECTHONEY_API_KEY`, with automatic fallback to legacy `REVMACRO_API_KEY`) and webhook URLs (`PROJECTHONEY_DISCORD_WEBHOOK_URL`) are loaded automatically from a local git-ignored `.env` file (`0600` owner-only permissions) or environment variables — and can also be saved directly to `.env` via the masked **Local `.env` API Key Vault** in the Studio UI (**Telemetry, Logs & Profiles** tab).
- Secrets entered in the Studio UI are masked (`type="password"`), cleared immediately after submission, and never echoed back by `/api/status` or `/api/secrets/apikey`.
- `.gitignore` strictly blocks `.env`, `.env.*`, and `*.env` (except `.env.example`), `.projecthoney_secrets.json`, `.revmacro_secrets.json`, private keys (`*.pem`, `*.key`, `*.p12`, `*.pfx`), and files matching `*secret*`, `*apikey*`, or `*credentials*`.
- Helper utilities in `revmacro/core/security.py` provide `parse_dotenv()`, `write_dotenv_var()`, `redact_secrets()`, and `scan_directory_for_secrets()`.

## Automated Pre-Push Audit

Before sharing or pushing edits, run the built-in security & anti-leak test suite:

```bash
pytest tests/test_security.py -v
```

This scans the repository for Google API keys, OpenAI/`sk-` keys, GitHub tokens, AWS keys, Discord webhook URLs, private key headers, and Roblox `.ROBLOSECURITY` cookies.

## Safe Usage Tips

- Never paste your personal `.env`, `.projecthoney_secrets.json`, or Discord webhook URL into public issues, screenshots, or commits.
- Only commit `profiles/*.json` exported through Projecthoney (which always have `webhook_url` stripped to `""`).
