#!/usr/bin/env python3
"""Deterministic 3-honeycomb icon, SVG, PNG, ICO, and manifest generator.

Projecthoney Desktop - Brand & Windows Resource Assets
MIT License - Copyright (c) 2026 ARX
"""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw

ASSETS_DIR = Path(__file__).resolve().parent

VIEWBOX = 64.0
MASTER_SCALE = 32  # 64 * 32 = 2048x2048 (4x supersampling over 512x512 output)
MASTER_SIZE = int(VIEWBOX * MASTER_SCALE)
PNG_SIZE = 512
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]

# Obsidian & Honey Amber palette
BADGE_FILL = "#141311"
BADGE_STROKE = "#332e27"
BADGE_STROKE_W = 1.5
BADGE_INSET = BADGE_STROKE_W / 2.0
BADGE_RX = 14.0

AMBER = "#e6a937"
AMBER_LIGHT = "#f5be4f"
BOTTOM_FILL_OPACITY = 0.22
TOP_FACET_OPACITY = 0.24

# Triad centers matching ui-brand-v05 viewBox="0 0 32 32" scaled 2x.
# Top cell is solid amber with a 1.4px highlight border; bottom cells use a
# 3.0px stroke. Matching outer apothems (11.27 vs 11.29) yield uniform visual
# cell weight and crisp ~3.4px gaps between all three pairs (readable at 16px).
TOP_CENTER = (32.0, 20.4)
TOP_RADIUS = 12.2
TOP_STROKE_W = 1.4

BOTTOM_LEFT_CENTER = (19.0, 43.0)
BOTTOM_RIGHT_CENTER = (45.0, 43.0)
BOTTOM_RADIUS = 11.3
BOTTOM_STROKE_W = 3.0


def hex_to_rgba(hex_color: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
    """Convert #rrggbb string and 0..1 opacity into an RGBA tuple."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (r, g, b, int(round(max(0.0, min(1.0, alpha)) * 255)))


def hex_vertices(cx: float, cy: float, radius: float) -> list[tuple[float, float]]:
    """Return 6 pointed-top regular hexagon vertices starting at top (-90 deg)."""
    pts: list[tuple[float, float]] = []
    for i in range(6):
        angle = math.radians(-90.0 + 60.0 * i)
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return pts


def fmt_points(pts: list[tuple[float, float]]) -> str:
    """Format SVG polygon points concisely and deterministically."""
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def generate_svg() -> str:
    """Build the clean simplistic 3-honeycomb triad SVG markup."""
    top_pts = hex_vertices(*TOP_CENTER, TOP_RADIUS)
    # Upper facet: upper-left, top, upper-right, center
    top_facet = [top_pts[5], top_pts[0], top_pts[1], TOP_CENTER]
    bl_pts = hex_vertices(*BOTTOM_LEFT_CENTER, BOTTOM_RADIUS)
    br_pts = hex_vertices(*BOTTOM_RIGHT_CENTER, BOTTOM_RADIUS)
    badge_size = VIEWBOX - 2.0 * BADGE_INSET

    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            "<!-- Projecthoney Desktop 3-Honeycomb Logo - MIT License - Copyright (c) 2026 ARX -->",
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {int(VIEWBOX)} {int(VIEWBOX)}" width="64" height="64" role="img" aria-label="Projecthoney">',
            "  <title>Projecthoney</title>",
            f'  <rect x="{BADGE_INSET:.2f}" y="{BADGE_INSET:.2f}" width="{badge_size:.2f}" height="{badge_size:.2f}" rx="{BADGE_RX:.2f}" fill="{BADGE_FILL}" stroke="{BADGE_STROKE}" stroke-width="{BADGE_STROKE_W:.2f}"/>',
            f'  <polygon points="{fmt_points(bl_pts)}" fill="{AMBER}" fill-opacity="{BOTTOM_FILL_OPACITY:.2f}" stroke="{AMBER}" stroke-width="{BOTTOM_STROKE_W:.2f}" stroke-linejoin="round"/>',
            f'  <polygon points="{fmt_points(br_pts)}" fill="{AMBER}" fill-opacity="{BOTTOM_FILL_OPACITY:.2f}" stroke="{AMBER}" stroke-width="{BOTTOM_STROKE_W:.2f}" stroke-linejoin="round"/>',
            f'  <polygon points="{fmt_points(top_pts)}" fill="{AMBER}" stroke="{AMBER_LIGHT}" stroke-width="{TOP_STROKE_W:.2f}" stroke-linejoin="round"/>',
            f'  <polygon points="{fmt_points(top_facet)}" fill="{AMBER_LIGHT}" fill-opacity="{TOP_FACET_OPACITY:.2f}"/>',
            "</svg>",
            "",
        ]
    )


def composite_polygon(
    canvas: Image.Image,
    pts: list[tuple[float, float]],
    fill_rgba: tuple[int, int, int, int],
) -> None:
    """Alpha-composite a filled polygon onto an RGBA canvas."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.polygon(pts, fill=fill_rgba)
    canvas.alpha_composite(layer)


def composite_round_join_stroke(
    canvas: Image.Image,
    pts: list[tuple[float, float]],
    stroke_rgba: tuple[int, int, int, int],
    stroke_width: float,
) -> None:
    """Alpha-composite a closed polygon stroke with exact round joins."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    w = max(1, int(round(stroke_width)))
    r = stroke_width / 2.0
    n = len(pts)
    for i in range(n):
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        draw.line([p1, p2], fill=stroke_rgba, width=w)
    for x, y in pts:
        draw.ellipse([x - r, y - r, x + r, y + r], fill=stroke_rgba)
    canvas.alpha_composite(layer)


def render_master() -> Image.Image:
    """Render the 2048x2048 RGBA master image matching the SVG geometry."""
    s = MASTER_SCALE
    img = Image.new("RGBA", (MASTER_SIZE, MASTER_SIZE), (0, 0, 0, 0))

    # Rounded-squircle badge with transparent exterior and crisp #332e27 border.
    # Drawing outer + inner filled rounded rectangles avoids stroke corner artifacts.
    badge_draw = ImageDraw.Draw(img)
    outer_r = (BADGE_RX + BADGE_STROKE_W / 2.0) * s
    inner_inset = BADGE_STROKE_W * s
    inner_r = max(0.0, (BADGE_RX - BADGE_STROKE_W / 2.0) * s)
    badge_draw.rounded_rectangle(
        [0, 0, MASTER_SIZE - 1, MASTER_SIZE - 1],
        radius=outer_r,
        fill=hex_to_rgba(BADGE_STROKE, 1.0),
    )
    badge_draw.rounded_rectangle(
        [inner_inset, inner_inset, MASTER_SIZE - 1 - inner_inset, MASTER_SIZE - 1 - inner_inset],
        radius=inner_r,
        fill=hex_to_rgba(BADGE_FILL, 1.0),
    )

    def scaled_hex(center: tuple[float, float], radius: float) -> list[tuple[float, float]]:
        return [(x * s, y * s) for x, y in hex_vertices(center[0], center[1], radius)]

    # Bottom-left and bottom-right translucent honeycomb cells
    for center in (BOTTOM_LEFT_CENTER, BOTTOM_RIGHT_CENTER):
        pts = scaled_hex(center, BOTTOM_RADIUS)
        composite_polygon(img, pts, hex_to_rgba(AMBER, BOTTOM_FILL_OPACITY))
        composite_round_join_stroke(img, pts, hex_to_rgba(AMBER, 1.0), BOTTOM_STROKE_W * s)

    # Top-center solid honeycomb cell + subtle upper facet + crisp light bevel stroke
    top_pts = scaled_hex(TOP_CENTER, TOP_RADIUS)
    top_facet = [top_pts[5], top_pts[0], top_pts[1], (TOP_CENTER[0] * s, TOP_CENTER[1] * s)]
    composite_polygon(img, top_pts, hex_to_rgba(AMBER, 1.0))
    composite_polygon(img, top_facet, hex_to_rgba(AMBER_LIGHT, TOP_FACET_OPACITY))
    composite_round_join_stroke(img, top_pts, hex_to_rgba(AMBER_LIGHT, 1.0), TOP_STROKE_W * s)

    return img


def generate_manifest() -> str:
    """Build valid UTF-8 Win32 manifest with Common Controls v6 and PerMonitorV2 DPI."""
    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            "<!-- Projecthoney Desktop Windows Manifest - MIT License - Copyright (c) 2026 ARX -->",
            '<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">',
            '  <assemblyIdentity version="0.5.0.0" processorArchitecture="amd64" name="ARX.Projecthoney.Desktop" type="win32"/>',
            "  <description>Projecthoney Desktop by ARX</description>",
            "  <dependency>",
            "    <dependentAssembly>",
            '      <assemblyIdentity type="win32" name="Microsoft.Windows.Common-Controls" version="6.0.0.0" processorArchitecture="*" publicKeyToken="6595b64144ccf1df" language="*"/>',
            "    </dependentAssembly>",
            "  </dependency>",
            '  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3">',
            "    <security>",
            "      <requestedPrivileges>",
            '        <requestedExecutionLevel level="asInvoker" uiAccess="false"/>',
            "      </requestedPrivileges>",
            "    </security>",
            "  </trustInfo>",
            '  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">',
            "    <application>",
            '      <supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/>',
            "    </application>",
            "  </compatibility>",
            '  <application xmlns="urn:schemas-microsoft-com:asm.v3">',
            "    <windowsSettings>",
            '      <dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true/pm</dpiAware>',
            '      <dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2</dpiAwareness>',
            "    </windowsSettings>",
            "  </application>",
            "</assembly>",
            "",
        ]
    )


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    svg_path = ASSETS_DIR / "projecthoney-logo.svg"
    png_path = ASSETS_DIR / "projecthoney-logo.png"
    ico_path = ASSETS_DIR / "projecthoney.ico"
    manifest_path = ASSETS_DIR / "projecthoney.exe.manifest"

    svg_path.write_text(generate_svg(), encoding="utf-8", newline="\n")
    manifest_path.write_text(generate_manifest(), encoding="utf-8", newline="\n")

    master = render_master()
    png_img = master.resize((PNG_SIZE, PNG_SIZE), Image.Resampling.LANCZOS)
    png_img.save(png_path, format="PNG", optimize=True)

    # Save multi-resolution ICO with explicit LANCZOS downsamples for every size.
    ico_frames = [master.resize(sz, Image.Resampling.LANCZOS) for sz in ICO_SIZES]
    ico_frames[-1].save(
        ico_path,
        format="ICO",
        sizes=ICO_SIZES,
        append_images=ico_frames[:-1],
    )

    for path in (svg_path, png_path, ico_path, manifest_path):
        print(f"wrote {path.name}: {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
