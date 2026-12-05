"""Recolor the language donut of a 3D contribution SVG into the profile's blue palette.

The generator always paints languages in GitHub's language colors; this keeps the
graph in the same single-accent palette as the rest of the README.
usage: python3 tint-languages.py <svg> [<svg> ...]
"""
import re
import sys
from pathlib import Path

# largest language first: a calm mid-blue, then alternating light/dark so slices stay distinct
SHADES = ["#3d6aa3", "#a9c5ea", "#284a78", "#79a6dc", "#2c4066", "#22314d"]
LEGEND = re.compile(r'fill="(#[0-9a-fA-F]{3,8})" class="stroke-bg"')
SLICE = re.compile(r'style="fill: (#[0-9a-fA-F]{3,8});" class="stroke-bg"')

for name in sys.argv[1:]:
    path = Path(name)
    svg = path.read_text(encoding="utf-8")
    order = []
    for m in [*LEGEND.finditer(svg), *SLICE.finditer(svg)]:
        if m.group(1).lower() not in order:
            order.append(m.group(1).lower())
    shade = {c: SHADES[min(i, len(SHADES) - 1)] for i, c in enumerate(order)}
    svg = LEGEND.sub(lambda m: f'fill="{shade[m.group(1).lower()]}" class="stroke-bg"', svg)
    svg = SLICE.sub(lambda m: f'style="fill: {shade[m.group(1).lower()]};" class="stroke-bg"', svg)
    path.write_text(svg, encoding="utf-8")
    print(f"{name}: tinted {len(order)} language colors")
