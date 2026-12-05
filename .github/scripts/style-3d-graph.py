"""Match the generated 3D contribution SVG to the profile's style.

1. Recolor the language donut (always painted in GitHub's language colors) into the
   profile's single steel-blue palette.
2. Turn the flat background into a rounded card with the same light edge as the
   other README cards.
Safe to run more than once on the same file.
usage: python3 style-3d-graph.py <svg> [<svg> ...]
"""
import re
import sys
from pathlib import Path

# largest language first: a calm mid-blue, then alternating light/dark so slices stay distinct
SHADES = ["#3d6aa3", "#a9c5ea", "#284a78", "#79a6dc", "#2c4066", "#22314d"]
LEGEND = re.compile(r'fill="(#[0-9a-fA-F]{3,8})" class="stroke-bg"')
SLICE = re.compile(r'style="fill: (#[0-9a-fA-F]{3,8});" class="stroke-bg"')
BACKGROUND = re.compile(r'<rect x="0" y="0" width="(\d+(?:\.\d+)?)" height="(\d+(?:\.\d+)?)" class="fill-bg"></rect>')
EDGE = ('<defs><linearGradient id="card-edge" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#a9c5ea" stop-opacity=".75"/>'
        '<stop offset=".5" stop-color="#79a6dc" stop-opacity=".42"/>'
        '<stop offset="1" stop-color="#79a6dc" stop-opacity=".28"/></linearGradient></defs>')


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
    def card(m):
        w, h = float(m.group(1)), float(m.group(2))
        return (f'{EDGE}<rect x="1" y="1" width="{w - 2:g}" height="{h - 2:g}" rx="18" class="fill-bg" '
                f'stroke="url(#card-edge)" stroke-width="2"></rect>')
    return BACKGROUND.subn(card, svg, count=1)


for name in sys.argv[1:]:
    path = Path(name)
    svg, n_lang = tint(path.read_text(encoding="utf-8"))
    svg, framed = frame(svg)
    path.write_text(svg, encoding="utf-8")
    print(f"{name}: tinted {n_lang} language colors, framed={bool(framed)}")
