# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=11,<13", "resvg-py>=0.2,<1"]
# ///
"""Erzeugt Programmicon und Favicon aus icon.svg: uv run tools/installer/make_icon.py"""

import io
from pathlib import Path

import resvg_py
from PIL import Image

HERE = Path(__file__).parent
ICONS = {
    HERE / "finn-gewinnt.ico": (16, 24, 32, 48, 64, 128, 256),
    HERE.parents[1] / "src" / "finn_gewinnt" / "web" / "static" / "favicon.ico": (16, 32, 48),
}


def render(svg: str, size: int) -> Image.Image:
    png = resvg_py.svg_to_bytes(svg_string=svg, width=size, height=size)
    return Image.open(io.BytesIO(bytes(png))).convert("RGBA")


def main() -> None:
    svg = (HERE / "icon.svg").read_text(encoding="utf-8")
    for target, sizes in ICONS.items():
        images = [render(svg, size) for size in sorted(sizes, reverse=True)]
        images[0].save(target, sizes=[i.size for i in images], append_images=images[1:])


if __name__ == "__main__":
    main()
