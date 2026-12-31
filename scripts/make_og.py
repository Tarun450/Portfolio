"""Render the 1200x630 Open Graph cover as a PNG.

Social platforms ignore SVG for og:image, so this mirrors
static/img/og-cover.svg with system fonts and writes a PNG next to it.

Run:  python scripts/make_og.py
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from palette import GREEN, INK, LINE, MUTED, PAPER  # noqa: E402

OUT = ROOT / "static" / "img" / "og-cover.png"

W, H = 1200, 630

FONTS = Path("C:/Windows/Fonts")
GEORGIA = FONTS / "georgia.ttf"
GEORGIA_ITALIC = FONTS / "georgiai.ttf"
CONSOLAS = FONTS / "consola.ttf"
SEGOE = FONTS / "segoeui.ttf"


def draw_spaced(draw, xy, text, font, fill, spacing=0.0):
    """Draw text with manual letter-spacing (PIL has none)."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + spacing
    return x


def main():
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)

    # graph-paper grid
    for y in range(105, H, 105):
        draw.line([(0, y), (W, y)], fill=LINE, width=1)
    for x in range(100, W, 200):
        draw.line([(x, 0), (x, H)], fill=LINE, width=1)

    # soft accent halo: GREEN_SOFT (#D8EEE4 = 216, 238, 228) as a translucent overlay
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([910, 20, 1150, 260], fill=(216, 238, 228, 180))
    img = Image.alpha_composite(img.convert("RGBA"), halo).convert("RGB")
    draw = ImageDraw.Draw(img)

    mono = ImageFont.truetype(str(CONSOLAS), 19)
    display = ImageFont.truetype(str(GEORGIA), 94)
    display_italic = ImageFont.truetype(str(GEORGIA_ITALIC), 94)
    sans = ImageFont.truetype(str(SEGOE), 25)
    mono_small = ImageFont.truetype(str(CONSOLAS), 17)

    draw_spaced(draw, (90, 124), "PORTFOLIO — 2026", mono, GREEN, 3.5)
    draw.text((84, 190), "Tarun", font=display, fill=INK)
    draw.text((84, 284), "Tripuragiri", font=display_italic, fill=INK)
    draw.text((88, 446), "Developer · CS student · AI tooling & automation", font=sans, fill=MUTED)
    draw_spaced(draw, (90, 542), "github.com/Tarun450", mono_small, INK, 1.8)

    img.save(OUT, "PNG", optimize=True)
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
