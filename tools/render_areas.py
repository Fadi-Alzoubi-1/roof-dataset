#!/usr/bin/env python3
"""Render a report-style areas diagram for a sample, in the style of
references/areas-diagram-example.png: clean outline on white, the square
feet on each section, and a Total Roof Area box.

Usage:
    python3 tools/render_areas.py SAMPLE_DIR [--out FILE.png] [--stamp TEXT]

Only sections whose area_sqft is set in sections.json are drawn - this tool
never invents an area. If no section has a measured area yet, it says so and
writes nothing. --stamp prints a large notice across the diagram (use it for
previews that must not be mistaken for measured output).
Requires Pillow (pip install pillow).
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RED = (200, 30, 30)
FILL = (232, 232, 232)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_PLAIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("--out")
    ap.add_argument("--stamp")
    args = ap.parse_args()

    d = Path(args.sample)
    sdata = json.loads((d / "sections.json").read_text())
    secs = [s for s in sdata["sections"] if s.get("area_sqft")]
    if not secs:
        print(f"{sdata['sample_id']}: no section has a measured area_sqft yet - "
              "nothing to render. Areas are never invented.")
        return 2

    pts = [p for s in secs for p in s["polygon_xy"]]
    minx = min(p[0] for p in pts); maxx = max(p[0] for p in pts)
    miny = min(p[1] for p in pts); maxy = max(p[1] for p in pts)
    mx, my = 60, 60
    W = int(maxx - minx) + 2 * mx
    H = int(maxy - miny) + 2 * my + 90  # room for the total box
    img = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(img)

    def T(p):
        return (p[0] - minx + mx, p[1] - miny + my)

    total = 0.0
    for s in secs:
        poly = [T(p) for p in s["polygon_xy"]]
        dr.polygon(poly, fill=FILL)
        dr.line(poly + [poly[0]], fill=RED, width=3)
        total += s["area_sqft"]
    for s in secs:  # labels second, so they sit on top
        poly = [T(p) for p in s["polygon_xy"]]
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        bw = max(xs) - min(xs)
        cx, cy = T(centroid(s["polygon_xy"]))
        label = f"{s['area_sqft']:,.1f} ft²"
        size = 22
        while size > 12:
            f = font(FONT_BOLD, size)
            box = dr.textbbox((0, 0), label, font=f)
            if box[2] - box[0] <= bw * 0.96:
                break
            size -= 2
        f = font(FONT_BOLD, size)
        box = dr.textbbox((0, 0), label, font=f)
        dr.text((cx - (box[2] - box[0]) / 2, cy - (box[3] - box[1]) / 2),
                label, fill=RED, font=f, stroke_width=3, stroke_fill=(255, 255, 255))

    # total box, bottom right
    bw, bh = 300, 84
    x1, y1 = W - bw - 30, H - bh - 24
    dr.rectangle([x1, y1, x1 + bw, y1 + bh], outline=RED, width=3)
    dr.text((x1 + 18, y1 + 10), "Total Roof Area", fill=(60, 60, 60),
            font=font(FONT_PLAIN, 18))
    dr.text((x1 + 18, y1 + 36), f"{total:,.0f} ft²", fill=(20, 20, 20),
            font=font(FONT_BOLD, 30))

    if args.stamp:
        f = font(FONT_BOLD, 34)
        box = dr.textbbox((0, 0), args.stamp, font=f)
        dr.text(((W - (box[2] - box[0])) / 2, 12), args.stamp, fill=(255, 0, 0), font=f)

    out = args.out or str(d / "areas.png")
    img.save(out)
    print(f"{sdata['sample_id']}: drew {len(secs)} sections, total {total:,.1f} sq ft -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
