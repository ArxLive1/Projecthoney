"""Tests verifying offline bundled fonts, HUD status bar, Theme Studio, and UI guardrails."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from revmacro.core.security import scan_directory_for_secrets
from revmacro.server import app

REPO_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = REPO_ROOT / "revmacro" / "web"

EXPECTED_FONT_FAMILIES = (
    "Fira Code",
    "Share Tech Mono",
    "JetBrains Mono",
    "Inter",
    "Fredoka",
    "Pacifico",
    "Orbitron",
    "Press Start 2P",
)

EXPECTED_THEME_IDS = (
    "monokai",
    "hacker",
    "dev",
    "sans",
    "bubbly",
    "cursive",
    "cyber",
    "pixel",
)

EXPECTED_ANIM_IDS = (
    "honeycomb_pulse",
    "golden_particles",
    "pollen_bees",
    "nectar_aurora",
    "noob_squad",
    "obby_tiles",
    "stud_matrix",
    "studio_grid",
    "logo_rain",
    "custom_sprites",
    "solar_system",
    "saturn_rings",
    "earth_horizon",
    "earth_night_30s",
    "nebula_drift",
    "eclipse_corona",
    "warp_field",
    "monokai_stream",
    "matrix_rain",
    "circuit_nodes",
    "binary_pulse",
    "lanterns_petals",
    "river_lanterns",
    "sky_lanterns",
    "string_lights",
    "bamboo_glow",
    "shrine_path",
)


def test_offline_fonts_bundled_valid_and_served() -> None:
    fonts_css = (WEB_DIR / "fonts.css").read_text(encoding="utf-8")
    assert "fonts.googleapis.com" not in fonts_css
    assert "fonts.gstatic.com" not in fonts_css

    for family in EXPECTED_FONT_FAMILIES:
        assert f'font-family: "{family}"' in fonts_css, f"Missing @font-face for {family}"

    rel_paths = re.findall(r'url\("\./(fonts/[^"]+\.woff2)"\)', fonts_css)
    assert len(rel_paths) >= 14, f"Expected >= 14 woff2 font files, found {len(rel_paths)}"

    with TestClient(app) as client:
        r_css = client.get("/static/fonts.css")
        assert r_css.status_code == 200
        for rel in rel_paths:
            disk_path = WEB_DIR / rel
            assert disk_path.is_file(), f"Missing font file on disk: {disk_path}"
            data = disk_path.read_bytes()
            assert len(data) > 1000, f"Font file unexpectedly tiny: {disk_path}"
            assert data[:4] == b"wOF2", f"Invalid WOFF2 magic bytes in {disk_path}: {data[:4]!r}"

            resp = client.get(f"/static/{rel}")
            assert resp.status_code == 200, f"Server failed to serve /static/{rel}"
            assert "font/woff2" in resp.headers.get("content-type", "").lower()
            assert resp.content == data


def test_index_html_offline_hud_and_user_friendly_layout() -> None:
    with TestClient(app) as client:
        resp = client.get("/")
        assert resp.status_code == 200
        html = resp.text

        # Zero external font requests
        assert "fonts.googleapis.com" not in html
        assert "fonts.gstatic.com" not in html
        assert 'href="/static/fonts.css"' in html

        # Upgraded Live HUD Status Bar & Show/Hide toggle
        for needle in (
            'id="hud-badge"',
            'id="cli-typewriter"',
            'python run_macro.py --watch',
            'class="block-cursor"',
            'id="cli-status-line"',
            '[OK]',
            'id="fps-pill"',
            'id="btn-toggle-hud"',
            'id="toggle-hud-btn"',
            'Hide HUD',
        ):
            assert needle in html, f"Missing HUD element/label: {needle}"

        # Upfront Theme Studio & collapsed-by-default Advanced Visuals & CLI FX
        assert 'id="theme-cards-grid"' in html
        assert 'id="font-preset-grid"' in html
        details_match = re.search(r'<details\s+[^>]*id="advanced-visuals-details"[^>]*>', html)
        assert details_match is not None, "Missing <details id='advanced-visuals-details'>"
        assert "open" not in details_match.group(0).lower().split(), "Advanced section must start collapsed"

        for adv_label in (
            "Advanced Visuals &amp; CLI FX",
            "Auto-apply font color theme",
            "Label CLI FX",
            "Speed Multiplier",
            "Intensity / Density",
            "Menu Opacity",
            "Custom Sprites",
            "Media Backdrop",
            "SH:BASH",
            'id="accent-picker"',
            'id="cli-form"',
            'id="cli-input"',
            'id="profile-io-dialog"',
        ):
            assert adv_label in html, f"Missing control/label in index.html: {adv_label}"


def test_visuals_js_exports_all_themes_categories_and_animations() -> None:
    with TestClient(app) as client:
        resp = client.get("/static/visuals.js")
        assert resp.status_code == 200
        js = resp.text

        for tid in EXPECTED_THEME_IDS:
            assert f"id: '{tid}'" in js, f"Missing theme preset '{tid}'"

        for cat_name in ("Bee Swarm", "Roblox", "Galaxy", "Coding", "Lanterns"):
            assert f"name: '{cat_name}'" in js, f"Missing category card '{cat_name}'"

        for aid in EXPECTED_ANIM_IDS:
            assert f"id: '{aid}'" in js, f"Missing animation '{aid}'"

        assert "fonts.googleapis.com" not in js
        assert "innerHTML = html" not in js  # ensure XSS-safe CLI logging


def test_repo_secret_scan_clean_after_ui_changes() -> None:
    assert scan_directory_for_secrets(REPO_ROOT) == []
