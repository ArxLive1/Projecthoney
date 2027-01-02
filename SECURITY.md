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

## Windows Defender &amp; Chrome Safe Browsing False Positives

Unsigned open-source desktop automation bundles are frequently flagged or quarantined by **Microsoft Defender Real-Time Protection**, **Windows SmartScreen**, and **Chrome Safe Browsing**.

### Root Causes Diagnosed
1. **Unsigned PE binaries (`Unknown Publisher` reputation):** Releases built without an Authenticode code-signing certificate lack established publisher reputation in SmartScreen and Chrome Safe Browsing.
2. **PyInstaller `--onefile` extraction heuristics:** Single-file PyInstaller executables (`projecthoney-vision.exe`) extract bundled native `.pyd`/`.dll` binaries into `%TEMP%\_MEI*` at startup and execute them — a pattern that resembles common dropper heuristics.
3. **Stripped GUI Go binary calling OS input/capture APIs:** `Projecthoney-Desktop.exe` is compiled with `-ldflags="-H=windowsgui -s -w"` (hidden console, stripped symbols) while importing `SendInput`, `GetAsyncKeyState`, `RegisterHotKey`, and screen-capture GDI APIs.
4. **Missing PE version metadata on the vision worker:** Prior builds did not embed a `VS_VERSION_INFO` resource on `projecthoney-vision.exe` identifying publisher, product name, and version.

### Safe Fixes (Do NOT Disable Antivirus)
> **Never disable Windows Defender Real-Time Protection or Chrome Safe Browsing.** Keep your OS and browser protections turned ON at all times.

1. **Always verify integrity with `SHA256SUMS.txt`:**
   ```powershell
   Get-FileHash .\Projecthoney-Desktop-Windows-x64.zip -Algorithm SHA256
   Get-Content .\SHA256SUMS.txt
   ```
2. **Code signing (Authenticode / Azure Trusted Signing):** Release CI (`.github/workflows/release.yml`) supports optional SHA-256 Authenticode signing with RFC-3161 timestamping (`signtool.exe sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256`) whenever `WINDOWS_CERT_PFX_BASE64` and `WINDOWS_CERT_PASSWORD` repository secrets are configured.
3. **Embedded PE metadata &amp; manifest:** `projecthoney-vision.exe` embeds `desktop/assets/vision_version_info.txt` (`VS_VERSION_INFO`, `CompanyName: ARX`, `ProductName: Projecthoney Desktop Vision Worker`), and `Projecthoney-Desktop.exe` embeds `desktop/assets/projecthoney.exe.manifest` (`asInvoker`).
4. **Optional `--onedir` packaging:** Set `PROJECTHONEY_PYINSTALLER_MODE=onedir` when running `desktop/scripts/build_pyinstaller_vision.py` to avoid `%TEMP%\_MEI*` runtime self-extraction.
5. **Reproducible builds:** Go builds pass `-trimpath -buildvcs=false` and PyInstaller builds set `PYTHONHASHSEED=0` so hashes match audited source builds.
6. **Submit verified false positives to Microsoft:** Maintainers and users can submit hash-verified builds to the **Microsoft Defender Security Intelligence (WDSI)** portal (`https://www.microsoft.com/en-us/wdsi/filesubmission`) for official classification review.

