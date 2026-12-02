#!/usr/bin/env python3
"""Validate the roof dataset against the README spec. Usage: python3 tools/validate_dataset.py"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUSES = {"approved", "draft"}
errors = []

samples = [json.loads(l) for l in (ROOT / "samples.jsonl").read_text().splitlines() if l.strip()]
print(f"manifest: {len(samples)} sample(s)")
for s in samples:
    sid = s["sample_id"]
    d = ROOT / "samples" / sid
    for f in ["photo.png", "sections.json", "traps.json", "mask.png", "overlay.png"]:
        if not (d / f).exists():
            errors.append(f"{sid}: missing {f}")
    if errors:
        continue
    data = json.loads((d / "sections.json").read_text())
    W, H = data["image_width"], data["image_height"]
    secs = data["sections"]
    if len(secs) != s["section_count"]:
        errors.append(f"{sid}: manifest section_count {s['section_count']} != {len(secs)}")
    approved = sum(1 for x in secs if x["status"] == "approved")
    if approved != s["sections_approved"]:
        errors.append(f"{sid}: manifest sections_approved {s['sections_approved']} != {approved}")
    for sec in secs:
        if sec["status"] not in STATUSES:
            errors.append(f"{sid}/{sec['id']}: bad status {sec['status']}")
        poly = sec["polygon_xy"]
        if len(poly) < 3:
            errors.append(f"{sid}/{sec['id']}: polygon has <3 points")
        for x, y in poly:
            if not (0 <= x <= W and 0 <= y <= H):
                errors.append(f"{sid}/{sec['id']}: point {(x, y)} outside image")
        pa = sec.get("plan_area_sqft")
        if pa is not None and not (isinstance(pa, (int, float)) and pa > 0):
            errors.append(f"{sid}/{sec['id']}: plan_area_sqft must be a positive number")
        el = sec.get("edge_lengths_ft")
        if el is not None and len(el) != len(poly):
            errors.append(f"{sid}/{sec['id']}: edge_lengths_ft has {len(el)} entries for {len(poly)} polygon points")
        sa = sec.get("suggested_area_sqft")
        if sa is not None and not (isinstance(sa, (int, float)) and sa > 0):
            errors.append(f"{sid}/{sec['id']}: suggested_area_sqft must be a positive number")
    sg = data.get("suggested")
    if sg:
        ssum = sum(x["suggested_area_sqft"] for x in secs if x.get("suggested_area_sqft"))
        if abs(ssum - sg["slope_area_total_sqft"]) > 0.6:
            errors.append(f"{sid}: suggested areas sum {ssum:.1f} != slope_area_total_sqft {sg['slope_area_total_sqft']}")
        expect = sg["slope_area_total_sqft"] * (1 + sg["waste_percent"] / 100)
        if abs(expect - sg["suggested_total_with_waste_sqft"]) > 1.5:
            errors.append(f"{sid}: suggested total with waste {sg['suggested_total_with_waste_sqft']} != {expect:.1f}")
        print(f"{sid}: suggested total {sg['slope_area_total_sqft']} sq ft @ {sg['pitch_applied_to_all_sections']}, "
              f"+{sg['waste_percent']}% waste = {sg['suggested_total_with_waste_sqft']} sq ft")
    traps = json.loads((d / "traps.json").read_text())["traps"]
    for t in traps:
        if len(t["polygon_xy"]) < 3:
            errors.append(f"{sid}/{t['id']}: trap polygon has <3 points")
    print(f"{sid}: {len(secs)} sections ({approved} approved), {len(traps)} traps, status={data['status']}")
    cfile = d / "corrections.json"
    if cfile.exists():
        cdata = json.loads(cfile.read_text())
        if cdata.get("sample_id") != sid:
            errors.append(f"{sid}: corrections.json sample_id mismatch")
        corrs = cdata["corrections"]
        if "correction_count" in s and s["correction_count"] != len(corrs):
            errors.append(f"{sid}: manifest correction_count {s['correction_count']} != {len(corrs)}")
        for c in corrs:
            for field in ["id", "date", "what_was_wrong", "lesson"]:
                if not c.get(field):
                    errors.append(f"{sid}/{c.get('id')}: correction missing {field}")
            for side in ["before", "after"]:
                for label, poly in c[side].items():
                    if poly is None:
                        continue
                    if len(poly) < 3:
                        errors.append(f"{sid}/{c['id']}: {side} polygon for {label} has <3 points")
                    for x, y in poly:
                        if not (0 <= x <= W and 0 <= y <= H):
                            errors.append(f"{sid}/{c['id']}: {side} point {(x, y)} for {label} outside image")
        print(f"{sid}: {len(corrs)} corrections")
    gfile = d / "ground_truth.json"
    if gfile.exists():
        gdata = json.loads(gfile.read_text())
        if gdata.get("sample_id") != sid:
            errors.append(f"{sid}: ground_truth.json sample_id mismatch")
        pb = gdata.get("pitch_breakdown_sqft", [])
        if pb and sum(x["area_sqft"] for x in pb) != gdata.get("roof_area_sqft"):
            errors.append(f"{sid}: ground_truth pitch breakdown does not sum to roof_area_sqft")
        print(f"{sid}: ground truth {gdata.get('roof_area_sqft')} sq ft, {gdata.get('facet_count')} facets")

if errors:
    print("\nERRORS:")
    [print(" -", e) for e in errors]
    sys.exit(1)
print("\nOK — dataset is valid.")
