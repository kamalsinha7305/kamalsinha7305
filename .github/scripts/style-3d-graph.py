"""Match the generated 3D contribution SVG to the profile's style.

1. Recolor the language donut (always painted in GitHub's language colors) into the
   profile's muted accent palette: sky, gold, mint, coral, teal, rose.
2. Turn the flat background into a rounded card with the same light edge and
   sky-to-gold top highlight as the other README cards.
Safe to run more than once on the same file, and upgrades a card framed by an older version.
usage: python3 style-3d-graph.py <svg> [<svg> ...]
"""
import re
import sys
from pathlib import Path

# largest language first
SHADES = ["#7cc4ec", "#e8c46a", "#86d4b0", "#ec9a7f", "#6dcdcf", "#e98fa6"]
LEGEND = re.compile(r'fill="(#[0-9a-fA-F]{3,8})" class="stroke-bg"')
SLICE = re.compile(r'style="fill: (#[0-9a-fA-F]{3,8});" class="stroke-bg"')
SIZE = re.compile(r'<svg[^>]*\bwidth="(\d+(?:\.\d+)?)"[^>]*\bheight="(\d+(?:\.\d+)?)"')
BACKGROUND = re.compile(
    r'<defs><linearGradient id="card-edge".*?</rect>(?:<line id="card-top"[^>]*/>)?'  # framed by this script before
    r'|<rect x="0" y="0" width="\d+(?:\.\d+)?" height="\d+(?:\.\d+)?" class="fill-bg"></rect>',  # fresh from the action
    re.S)


def tint(svg):
    order = []
    for m in [*LEGEND.finditer(svg), *SLICE.finditer(svg)]:
        if m.group(1).lower() not in order:
            order.append(m.group(1).lower())
    shade = {c: SHADES[min(i, len(SHADES) - 1)] for i, c in enumerate(order)}
    svg = LEGEND.sub(lambda m: f'fill="{shade[m.group(1).lower()]}" class="stroke-bg"', svg)
    svg = SLICE.sub(lambda m: f'style="fill: {shade[m.group(1).lower()]};" class="stroke-bg"', svg)
    return svg, len(order)


def frame(svg):
    w, h = (float(v) for v in SIZE.search(svg).groups())
    card = ('<defs><linearGradient id="card-edge" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#a9c5ea" stop-opacity=".7"/>'
            '<stop offset=".5" stop-color="#79a6dc" stop-opacity=".4"/>'
            '<stop offset="1" stop-color="#79a6dc" stop-opacity=".26"/></linearGradient>'
            f'<linearGradient id="card-topline" x1="0" y1="0" x2="{w:g}" y2="0" gradientUnits="userSpaceOnUse">'
            '<stop offset=".08" stop-color="#7cc4ec" stop-opacity="0"/><stop offset=".38" stop-color="#7cc4ec" stop-opacity=".85"/>'
            '<stop offset=".62" stop-color="#e8c46a" stop-opacity=".85"/><stop offset=".92" stop-color="#e8c46a" stop-opacity="0"/>'
            '</linearGradient></defs>'
            f'<rect x="1" y="1" width="{w - 2:g}" height="{h - 2:g}" rx="18" class="fill-bg" '
            'stroke="url(#card-edge)" stroke-width="2"></rect>'
            f'<line id="card-top" x1="18" y1="1.2" x2="{w - 18:g}" y2="1.2" stroke="url(#card-topline)" stroke-width="1.6"/>')
    return BACKGROUND.subn(lambda m: card, svg, count=1)


for name in sys.argv[1:]:
    path = Path(name)
    svg, n_lang = tint(path.read_text(encoding="utf-8"))
    svg, framed = frame(svg)
    path.write_text(svg, encoding="utf-8")
    print(f"{name}: tinted {n_lang} language colors, framed={bool(framed)}")
