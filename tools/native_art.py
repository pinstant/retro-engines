#!/usr/bin/env python3
"""Render code-native Pinstant packaging templates and optional SVG examples.

The original artwork is embedded unchanged. SVG performs the final layout;
the platform strip has its own space rather than covering the game title.
Requires fonttools; no installed fonts, remote services or generated logos.
"""
from pathlib import Path
import argparse
import base64
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "artwork/native/brand"


def data_url(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def lockup(x, y, width):
    font = instantiateVariableFont(TTFont(BRAND / "PlusJakartaSans-Italic.ttf"), {"wght": 800})
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = 40 / font["head"].unitsPerEm
    advance, paths = 0, []
    for char in "pinstant":
        name = cmap[ord(char)]
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        paths.append(f'<path d="{pen.getCommands()}" transform="translate({advance:.4f},0)"/>')
        advance += font["hmtx"][name][0] - font["head"].unitsPerEm * .06
    natural = 60 + advance * scale + 3
    factor = width / natural
    return (f'<g transform="translate({x},{y}) scale({factor:.6f})">'
            f'<image href="{data_url(BRAND / "pinstant-icon.png")}" x="0" y="0" width="44" height="44"/>'
            f'<g fill="#fff" transform="translate(60,34) scale({scale:.7f},-{scale:.7f})">'
            + ''.join(paths) + '</g></g>')


def render(kind, art=None, hero=None, logo=None, focus=(.5, .5)):
    w, h, strip = (600, 900, 84) if kind == 'cover' else (1280, 720, 144)
    if kind == 'cover':
        ax, ay, aw, ah = 0, strip, w, h - strip
        chrome = f'<rect width="{w}" height="78" fill="#0d0b10"/><rect y="78" width="{w}" height="6" fill="#a32258"/>'
        chrome += lockup(24, 16, 210)
    else:
        ax, ay, aw, ah = strip, 0, w - strip, h
        chrome = f'<rect width="138" height="{h}" fill="#0d0b10"/><rect x="138" width="6" height="{h}" fill="#a32258"/>'
        # Keep the supplied symbol and the lockup upright, as the brand requires.
        chrome += lockup(9, 28, 120)
    image = ''
    if hero:
        with Image.open(hero) as source:
            iw, ih = source.size
        scale = max(aw / iw, ah / ih)
        dw, dh = iw * scale, ih * scale
        dx, dy = -(dw - aw) * focus[0], -(dh - ah) * focus[1]
        image = (f'<svg x="{ax}" y="{ay}" width="{aw}" height="{ah}" overflow="hidden">'
                 f'<image href="{data_url(hero)}" x="{dx}" y="{dy}" width="{dw}" height="{dh}"/></svg>')
        if logo:
            # Title is separate from the illustration and always stays inside its safe area.
            lw, lh = (540, 340) if kind == 'cover' else (500, 300)
            lx = ax + (aw - lw) / 2 if kind == 'cover' else ax + 32
            image += (f'<image href="{data_url(logo)}" x="{lx}" y="{h-lh-28}" width="{lw}" height="{lh}" '
                      'preserveAspectRatio="xMidYMax meet"/>')
    elif art:
        # Finished artwork may contain a title: never crop its edges.
        image = (f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="#0d0b10"/>'
                 f'<image href="{data_url(art)}" x="{ax}" y="{ay}" width="{aw}" height="{ah}" '
                 'preserveAspectRatio="xMidYMid meet"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<title>Pinstant native game {kind}</title>{image}{chrome}</svg>')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=ROOT / 'artwork/native/templates')
    p.add_argument('--cover', type=Path, help='Unbranded portrait art; keep titles inside the art area')
    p.add_argument('--card', type=Path, help='Unbranded landscape art; keep titles inside the art area')
    p.add_argument('--hero', type=Path, help='Text-free key illustration, composed inside the artwork area')
    p.add_argument('--logo', type=Path, help='Original transparent title, placed safely over --hero')
    p.add_argument('--focus-x', type=float, default=.5, help='Illustration crop alignment, 0 left to 1 right')
    p.add_argument('--focus-y', type=float, default=.5, help='Illustration crop alignment, 0 top to 1 bottom')
    a = p.parse_args()
    if not 0 <= a.focus_x <= 1 or not 0 <= a.focus_y <= 1:
        p.error('Focus coordinates must be between 0 and 1')
    if a.logo and not a.hero:
        p.error('--logo requires --hero')
    for path in (a.hero, a.logo):
        if path and not path.is_file():
            p.error(f'Cannot read {path}')
    a.out.mkdir(parents=True, exist_ok=True)
    for kind in ('cover', 'card'):
        art = getattr(a, kind)
        if art and not art.is_file():
            p.error(f'Cannot read {art}')
        (a.out / f'{kind}.svg').write_text(render(kind, art, a.hero, a.logo, (a.focus_x, a.focus_y)), encoding='utf-8')


if __name__ == '__main__':
    main()
