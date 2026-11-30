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
    traps = json.loads((d / "traps.json").read_text())["traps"]
    for t in traps:
        if len(t["polygon_xy"]) < 3:
            errors.append(f"{sid}/{t['id']}: trap polygon has <3 points")
    print(f"{sid}: {len(secs)} sections ({approved} approved), {len(traps)} traps, status={data['status']}")

if errors:
    print("\nERRORS:")
    [print(" -", e) for e in errors]
    sys.exit(1)
print("\nOK — dataset is valid.")
