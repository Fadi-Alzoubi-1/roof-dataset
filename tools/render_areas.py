#!/usr/bin/env python3
"""Render a report-style areas diagram for a sample, in the style of
references/areas-diagram-example.png: clean outline on white, the square
feet on each section, and a Total Roof Area box.

Usage:
    python3 tools/render_areas.py SAMPLE_DIR [--out FILE.png] [--stamp TEXT] [--plan]

Only sections whose area_sqft is set in sections.json are drawn - this tool
never invents an area. With --plan it instead draws plan_area_sqft (the flat
projection, computed from the drawing and the sample's scale) and labels the
diagram as plan area, with every edge length in feet along its edge. If no
section has the chosen area yet, it says so and writes nothing.
--stamp prints a large notice across the top (use it for previews that must
not be mistaken for measured output).
Requires Pillow (pip install pillow).
"""
import argparse
import json
import math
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
    ap.add_argument("--plan", action="store_true",
                    help="draw plan_area_sqft + edge lengths instead of slope areas")
    ap.add_argument("--suggested", action="store_true",
                    help="draw suggested_area_sqft with pitch labels, suggested total and waste box")
    args = ap.parse_args()

    d = Path(args.sample)
    sdata = json.loads((d / "sections.json").read_text())
    if args.suggested:
        field = "suggested_area_sqft"
    elif args.plan:
        field = "plan_area_sqft"
    else:
        field = "area_sqft"
    secs = [s for s in sdata["sections"] if s.get(field)]
    if not secs:
        print(f"{sdata['sample_id']}: no section has a measured {field} yet - "
              "nothing to render. Areas are never invented.")
        return 2

    pts = [p for s in secs for p in s["polygon_xy"]]
    minx = min(p[0] for p in pts); maxx = max(p[0] for p in pts)
    miny = min(p[1] for p in pts); maxy = max(p[1] for p in pts)
    mx, my = 60, 60
    W = int(maxx - minx) + 2 * mx
    H = int(maxy - miny) + 2 * my + (200 if args.suggested else 90)  # room for the total box(es)
    img = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(img)

    def T(p):
        return (p[0] - minx + mx, p[1] - miny + my)

    total = 0.0
    for s in secs:
        poly = [T(p) for p in s["polygon_xy"]]
        dr.polygon(poly, fill=FILL)
        dr.line(poly + [poly[0]], fill=RED, width=3)
        total += s[field]

    if args.plan or args.suggested:
        # edge length labels, rotated along each edge, each shared edge once
        seen = set()
        ef = font(FONT_BOLD, 13)
        for s in secs:
            poly = [T(p) for p in s["polygon_xy"]]
            lengths = s.get("edge_lengths_ft") or []
            for i, (a, b) in enumerate(zip(poly, poly[1:] + poly[:1])):
                key = frozenset([(round(a[0]), round(a[1])), (round(b[0]), round(b[1]))])
                if key in seen or i >= len(lengths) or lengths[i] < 2.5:
                    continue
                seen.add(key)
                label = f"{lengths[i]:.1f} ft"
                tile = Image.new("RGBA", (90, 24), (0, 0, 0, 0))
                td = ImageDraw.Draw(tile)
                td.text((45, 12), label, fill=(20, 20, 20), font=ef,
                        anchor="mm", stroke_width=3, stroke_fill=(255, 255, 255))
                ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                if ang > 90:
                    ang -= 180
                elif ang < -90:
                    ang += 180
                tile = tile.rotate(-ang, expand=True, resample=Image.BICUBIC)
                mxp = (a[0] + b[0]) / 2; myp = (a[1] + b[1]) / 2
                img.paste(tile, (int(mxp - tile.size[0] / 2), int(myp - tile.size[1] / 2)), tile)

    for s in secs:  # labels second, so they sit on top
        poly = [T(p) for p in s["polygon_xy"]]
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        bw = max(xs) - min(xs)
        cx, cy = T(centroid(s["polygon_xy"]))
        label = f"{s[field]:,.1f} ft²"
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
        if args.suggested and s.get("suggested_pitch"):
            pf = font(FONT_BOLD, 14)
            pl = s["suggested_pitch"]
            pb = dr.textbbox((0, 0), pl, font=pf)
            dr.text((cx - (pb[2] - pb[0]) / 2, cy + (box[3] - box[1]) / 2 + 4),
                    pl, fill=(70, 70, 70), font=pf, stroke_width=3,
                    stroke_fill=(255, 255, 255))

    # total box, bottom right
    bw, bh = 300, 84
    x1, y1 = W - bw - 30, H - bh - 24
    title = ("Total Plan Area" if args.plan else
             "Suggested Total Area" if args.suggested else "Total Roof Area")
    dr.rectangle([x1, y1, x1 + bw, y1 + bh], outline=RED, width=3)
    dr.text((x1 + 18, y1 + 10), title,
            fill=(60, 60, 60), font=font(FONT_PLAIN, 18))
    dr.text((x1 + 18, y1 + 36), f"{total:,.0f} ft²", fill=(20, 20, 20),
            font=font(FONT_BOLD, 30))

    if args.suggested and sdata.get("suggested"):
        sg = sdata["suggested"]
        wy = y1 - bh - 12
        dr.rectangle([x1, wy, x1 + bw, wy + bh], outline=RED, width=3)
        dr.text((x1 + 18, wy + 10), f"With {sg['waste_percent']}% waste material",
                fill=(60, 60, 60), font=font(FONT_PLAIN, 18))
        dr.text((x1 + 18, wy + 36), f"{sg['suggested_total_with_waste_sqft']:,.0f} ft²",
                fill=(20, 20, 20), font=font(FONT_BOLD, 30))
        hdr = (f"SUGGESTED AREAS - PITCH {sg['pitch_applied_to_all_sections']} "
               f"(PREDOMINANT, ASSUMED FOR ALL SECTIONS)")
        f = font(FONT_BOLD, 19)
        box = dr.textbbox((0, 0), hdr, font=f)
        dr.text(((W - (box[2] - box[0])) / 2, 10), hdr, fill=(90, 90, 90), font=f)

    if args.plan:
        note = "PLAN AREA (FLAT) - MEASURED FROM DRAWING, +/-5%"
        f = font(FONT_BOLD, 20)
        box = dr.textbbox((0, 0), note, font=f)
        note_y = H - 30 if args.stamp else 10
        dr.text(((W - (box[2] - box[0])) / 2, note_y), note, fill=(90, 90, 90), font=f)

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
