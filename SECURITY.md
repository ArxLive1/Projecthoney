# Security & Privacy Policy

**Credits: ARX**

Open Revolution Macro is designed so you can safely share your code and hive profiles publicly without exposing personal credentials, webhooks, or billing keys.

## Zero Paid Cloud APIs

- Computer vision (`revmacro/vision/`) runs **100% locally** using NumPy/Pillow and optional local `.onnx` weights.
- Utility-curve gathering, haste-compensated patterns, A\* pathfinding, Smart Planters+, and Vic Hop run **100% locally** with zero external AI/cloud API calls and zero billing credentials.

## Automatic Secret Isolation

- Optional Discord webhook URLs are **automatically stripped** from git-tracked `profiles/*.json` files and exported profile JSON whenever you save a profile (`ProfileStore.save`).
- Secrets entered in the Studio UI are masked (`type="password"`), cleared after submission, and stored solely in `.revmacro_secrets.json` (git-ignored, `0600` owner-only file permissions) or read from environment variables (`REVMACRO_DISCORD_WEBHOOK_URL`).
- `.gitignore` strictly blocks `.env`, `.env.*` (except `.env.example`), `.revmacro_secrets.json`, private keys (`*.pem`, `*.key`, `*.p12`, `*.pfx`), and files matching `*secret*`, `*apikey*`, or `*credentials*`.
- Helper utilities in `revmacro/core/security.py` provide `redact_secrets()` and `scan_directory_for_secrets()`.

## Automated Pre-Push Audit

Before sharing or pushing edits, run the built-in security & anti-leak test suite:

```bash
pytest tests/test_security.py -v
```

This scans the repository for Google API keys, OpenAI/`sk-` keys, GitHub tokens, AWS keys, Discord webhook URLs, private key headers, and Roblox `.ROBLOSECURITY` cookies.

## Safe Usage Tips

- Never paste your personal `.env`, `.revmacro_secrets.json`, or Discord webhook URL into public issues, screenshots, or commits.
- Only commit `profiles/*.json` exported through Open Revolution Macro (which always have `webhook_url` stripped to `""`).
