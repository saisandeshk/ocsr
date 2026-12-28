#!/usr/bin/env python3
"""Draws the pictures of a page. Each one carries its program in a comment at its top; it runs after the solution.

    python content/problems/draw.py NAME…                 # the pictures of these pages again
    python content/problems/draw.py NAME/picture.svg      # a new one: the program comes from the standard input

A page shows it with ![what it shows](picture.svg). The desk redraws the colors for its dark theme, so the paper stays transparent.
"""

import io
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
WIDTH = 560  # how wide it stands on the page
LOOK = {
    "figure.figsize": (5.2, 3.1),
    "figure.constrained_layout.use": True,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.transparent": True,
    "svg.fonttype": "path",
    "svg.hashsalt": "ocsr",
}


def draw(file: Path, program: str) -> None:
    """The last figure that the program makes, as a small file that says how it was made."""
    space: dict = {"__name__": "solution", "plt": plt, "BLUE": "#1f6fb2", "ORANGE": "#c2500c"}
    with matplotlib.rc_context(LOOK):
        exec(compile((file.parent / "solution.py").read_text(), "solution.py", "exec"), space)
        exec(compile(program, file.name, "exec"), space)
        out = io.StringIO()
        plt.gcf().savefig(out, format="svg", metadata={"Date": None})
        plt.close("all")
    svg = re.sub(r"^.*?(?=<svg)|<metadata>.*?</metadata>\s*|<!--.*?-->\s*", "", out.getvalue(), flags=re.S)
    svg = re.sub(r'(?<= d=")[^"]*', lambda m: re.sub(r"\s+", " ", re.sub(r"(\.\d\d)\d+", r"\1", m[0])).strip(), svg)
    w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    svg = re.sub(r'(<svg\b[^>]*?) width="[^"]*"', r"\1", re.sub(r'(<svg\b[^>]*?) height="[^"]*"', r"\1", svg, count=1), count=1)
    svg = svg.replace("<svg ", f'<svg width="{WIDTH}" height="{round(h * WIDTH / w)}" ', 1)
    svg = re.sub(r">\s+<", ">\n<", svg).strip()
    file.write_text(f"<!-- drawn with:\n{program.strip()}\n-->\n{svg}\n")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        if name.endswith(".svg"):
            draw(HERE / name, sys.stdin.read())
            continue
        for file in sorted((HERE / name).glob("*.svg")):
            draw(file, re.match(r"<!-- drawn with:\n(.*?)\n-->", file.read_text(), re.S)[1])
