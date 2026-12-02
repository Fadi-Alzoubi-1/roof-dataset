#!/usr/bin/env python3
"""Compute a sample's measurements from its drawn polygons and write them
into sections.json.

Always computed (from the drawing + the sample's scale):
  plan_area_sqft    flat projection of each polygon
  edge_lengths_ft   one length per polygon edge, in order

With --pitch (e.g. --pitch 8/12), also computed and clearly labeled suggested:
  suggested_pitch, suggested_area_sqft = plan_area_sqft x slope multiplier
  M = sqrt(1 + (rise/12)^2), and a top-level "suggested" block with the
  suggested total and the total with waste material.

Waste is never hardcoded (repo rule): give --waste-factors PATH (the
standards waste_factors.json) plus --waste-class NAME, or --waste-percent N.

Usage:
  python3 tools/measure_sample.py SAMPLE_DIR [--pitch 8/12
      --waste-factors ../AI-ground-roof/standards/waste_factors.json
      --waste-class complex_cut_up] [--dry-run]
"""
import argparse
import json
import math
import sys
from pathlib import Path


def poly_area_px(poly):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2)
                   in zip(poly, poly[1:] + poly[:1]))) / 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("--pitch", help="predominant pitch to suggest, e.g. 8/12")
    ap.add_argument("--waste-factors", help="path to waste_factors.json")
    ap.add_argument("--waste-class", help="class key in waste_factors.json")
    ap.add_argument("--waste-percent", type=float,
                    help="waste percent (only if no standards file is used)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    d = Path(args.sample)
    p = d / "sections.json"
    data = json.loads(p.read_text())
    mpp = data.get("meters_per_pixel")
    if not mpp:
        sys.exit(f"{data['sample_id']}: meters_per_pixel is not set - cannot measure.")
    ft = mpp * 3.28084
    ft2 = ft ** 2

    total_plan = 0.0
    for s in data["sections"]:
        poly = s["polygon_xy"]
        s["plan_area_sqft"] = round(poly_area_px(poly) * ft2, 1)
        s["edge_lengths_ft"] = [
            round(math.hypot(x2 - x1, y2 - y1) * ft, 1)
            for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1])]
        total_plan += s["plan_area_sqft"]
    data["measurements_method"] = (
        "plan_area_sqft and edge_lengths_ft are computed from the drawn polygons and "
        f"meters_per_pixel ({mpp}, uncertainty +/-{int(data.get('scale_uncertainty', 0.05) * 100)}% - "
        "see scale_method). Plan area is the flat projection. area_sqft (slope area) stays "
        "null until a pitch is measured for that section; it is never derived by assuming a pitch.")
    print(f"{data['sample_id']}: plan total {total_plan:,.1f} sq ft over "
          f"{len(data['sections'])} sections")

    if args.pitch:
        rise = float(args.pitch.split("/")[0])
        M = math.sqrt(1 + (rise / 12) ** 2)
        if args.waste_factors and args.waste_class:
            wf = json.loads(Path(args.waste_factors).read_text())
            waste_pct = round(wf[args.waste_class] * 100, 1)
            waste_basis = (f"standards/waste_factors.json, class {args.waste_class} = "
                           f"{wf[args.waste_class]}. Pulled from the standards file, never hardcoded.")
        elif args.waste_percent is not None:
            waste_pct = args.waste_percent
            waste_basis = f"Waste percent {waste_pct} given on the command line."
        else:
            sys.exit("suggested areas need a waste source: --waste-factors + --waste-class, "
                     "or --waste-percent.")
        total_slope = 0.0
        for s in data["sections"]:
            s["suggested_pitch"] = args.pitch
            s["suggested_area_sqft"] = round(s["plan_area_sqft"] * M, 1)
            total_slope += s["suggested_area_sqft"]
        total_slope = round(total_slope, 1)
        with_waste = round(total_slope * (1 + waste_pct / 100), 1)
        block = {
            "pitch_applied_to_all_sections": args.pitch,
            "pitch_basis": (f"Pitch {args.pitch} applied to all sections at the owner's direction. "
                            "Suggested areas are estimates, not measurements: suggested_area_sqft = "
                            f"plan_area_sqft x slope multiplier M = sqrt(1 + ({rise:g}/12)^2) = {M:.4f} "
                            "(standard formula). Measured pitch/area_sqft stay null."),
            "waste_percent": waste_pct,
            "waste_basis": waste_basis,
            "slope_area_total_sqft": total_slope,
            "suggested_total_with_waste_sqft": with_waste,
        }
        gt_file = d / "ground_truth.json"
        if gt_file.exists():
            gt = json.loads(gt_file.read_text())
            block["ground_truth_total_sqft"] = gt["roof_area_sqft"]
            diff = (total_slope / gt["roof_area_sqft"] - 1) * 100
            block["note"] = (f"The suggested slope total runs {diff:+.1f}% vs ground truth "
                             f"({gt['roof_area_sqft']} sq ft), because the suggestion applies one "
                             "pitch throughout while the real roof may mix pitches. Order material "
                             "from the suggested total with waste; check measurements against ground truth.")
        data["suggested"] = block
        print(f"suggested: {total_slope:,.1f} sq ft @ {args.pitch}, "
              f"+{waste_pct}% waste = {with_waste:,.1f} sq ft")

    if args.dry_run:
        print("dry run - sections.json not written")
    else:
        p.write_text(json.dumps(data, indent=1))
        print(f"wrote {p}")


if __name__ == "__main__":
    main()
