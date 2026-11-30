#!/usr/bin/env python3
"""Load a roof-dataset sample and redraw it - proof the format is machine-readable.

Usage:
    python3 examples/load_sample.py [SAMPLE_DIR] [--correction c2] [--out FILE.png]

SAMPLE_DIR defaults to samples/001-stone-creek-montgomery-tx.
Without --correction, draws the sample overlay (sections + traps) and prints a
summary with each section's plan area. With --correction cN, draws that
correction's before polygons in red and after polygons in green instead.
Requires Pillow (pip install pillow). Coordinates are pixels, origin top-left.
"""
import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def poly_area_px(poly):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2)
                   in zip(poly, poly[1:] + poly[:1]))) / 2


def centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def draw_poly(dr, poly, color, width=3):
    pts = [tuple(p) for p in poly]
    dr.line(pts + [pts[0]], fill=color, width=width)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample", nargs="?",
                    default="samples/001-stone-creek-montgomery-tx")
    ap.add_argument("--correction", help="correction id, e.g. c2")
    ap.add_argument("--out", help="output PNG path")
    args = ap.parse_args()

    d = Path(args.sample)
    sdata = json.loads((d / "sections.json").read_text())
    img = Image.open(d / sdata["photo_file"]).convert("RGB")
    dr = ImageDraw.Draw(img)
    mpp = sdata.get("meters_per_pixel")
    ft2_per_px2 = (mpp * 3.28084) ** 2 if mpp else None

    print(f"sample: {sdata['sample_id']}  status: {sdata['status']}  "
          f"photo: {img.size[0]}x{img.size[1]}")
    total = 0.0
    for s in sdata["sections"]:
        a = poly_area_px(s["polygon_xy"])
        total += a
        msg = f"  section {s['id']:>3} ({s['status']:<8}) {a:>9,.0f} px^2"
        if ft2_per_px2:
            msg += f"  plan area ~{a * ft2_per_px2:>7,.0f} sq ft"
        if s.get("area_sqft"):
            msg += f"  measured: {s['area_sqft']} sq ft"
        print(msg)
        color = (40, 220, 40) if s["status"] == "approved" else (255, 210, 0)
        draw_poly(dr, s["polygon_xy"], color)
        cx, cy = centroid(s["polygon_xy"])
        dr.text((cx - 6, cy - 6), f"S{s['id']}", fill=(255, 30, 30))
    if ft2_per_px2:
        print(f"  TOTAL plan area ~{total * ft2_per_px2:,.0f} sq ft "
              f"(flat projection; multiply by the slope factor once pitch is known)")

    traps_file = d / "traps.json"
    if traps_file.exists():
        traps = json.loads(traps_file.read_text())["traps"]
        print(f"traps: {len(traps)}")
        for t in traps:
            print(f"  - {t['label']}: {t['evidence'][:70]}")
            draw_poly(dr, t["polygon_xy"], (255, 60, 60), width=2)

    corr_file = d / "corrections.json"
    corrections = []
    if corr_file.exists():
        corrections = json.loads(corr_file.read_text())["corrections"]
        print(f"corrections: {len(corrections)} "
              f"({', '.join(c['id'] for c in corrections)})")

    if args.correction:
        match = [c for c in corrections if c["id"] == args.correction]
        if not match:
            sys.exit(f"no correction {args.correction} in this sample")
        c = match[0]
        img2 = Image.open(d / sdata["photo_file"]).convert("RGB")
        dr2 = ImageDraw.Draw(img2)
        for poly in c["before"].values():
            if poly:
                draw_poly(dr2, poly, (255, 40, 40), width=4)
        for poly in c["after"].values():
            if poly:
                draw_poly(dr2, poly, (40, 220, 40), width=3)
        out = args.out or f"correction-{c['id']}.png"
        img2.save(out)
        print(f"\ncorrection {c['id']}: {c['what_was_wrong']}")
        print(f"lesson: {c['lesson']}")
        print(f"wrote {out} (red = before, green = after)")
    else:
        out = args.out or "overlay-check.png"
        img.save(out)
        print(f"wrote {out} (green = approved, yellow = draft, red outline = trap)")


if __name__ == "__main__":
    main()
