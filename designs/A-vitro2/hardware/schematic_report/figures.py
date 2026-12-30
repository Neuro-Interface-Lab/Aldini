"""Export each framed window of the KiCad schematic as a vector PDF figure.

Usage: python3 figures.py SCHEMATIC OUTPUT_DIR
Requires kicad-cli (path in $KICAD_CLI) and rsvg-convert.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KICAD = os.environ.get("KICAD_CLI", "kicad-cli")
GRID = 1.27  # mm
# Window frames (x0, y0, x1, y1) in 1.27 mm grid units, with a small margin.
WINDOWS = {
    "sheet": (0, 0, 467.7, 401.6),
    "window1": (9, 9, 161, 93),
    "window2": (9, 95, 161, 207),
    "window3": (9, 209, 161, 323),
    "window4": (163, 9, 299, 215),
    "window5": (163, 217, 299, 323),
    "window6": (301, 9, 459, 153),
    "window7": (301, 155, 459, 292),
    "window8": (9, 322, 299, 387),
}


def main(schematic, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([KICAD, "sch", "export", "svg", "-o", tmp, schematic],
                       check=True, stdout=subprocess.DEVNULL)
        svg = next(Path(tmp).glob("*.svg")).read_text()
        for name, box in WINDOWS.items():
            trim = 0 if name == "sheet" else 0.6  # hides the sheet border
            x0, y0, x1, y1 = (v * GRID for v in (
                box[0] + trim, box[1] + trim, box[2] - trim, box[3] - trim))
            w, h = x1 - x0, y1 - y0
            head = (rf'<svg\g<1>width="{w:.2f}mm" height="{h:.2f}mm" '
                    rf'viewBox="{x0:.3f} {y0:.3f} {w:.3f} {h:.3f}"')
            crop, n = re.subn(
                r'<svg([^>]*?)width="[^"]*" height="[^"]*" viewBox="[^"]*"',
                head, svg, count=1)
            if n != 1:
                sys.exit("unexpected SVG header")
            src = Path(tmp, name + ".crop")
            src.write_text(crop)
            subprocess.run(["rsvg-convert", "-f", "pdf", "-o",
                            str(out / f"{name}.pdf"), str(src)], check=True,
                           stderr=subprocess.DEVNULL)


main(*sys.argv[1:3])
