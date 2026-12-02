# Roof Dataset — drawn the way roofs are built

Satellite roof photos with hand-drawn roof sections, built so AI agents can learn
how a real roof is drawn: simple straight lines, one closed polygon per section,
the traps labeled, and every sample's verification status kept honest.

## The drawing rules (the annotation standard)

1. Draw with simple geometric shapes — straight lines only.
2. Every boundary sits on the OUTER edge of a roof face, checked against the photo.
3. A roof section has the SAME COLOR as the current roof. Bright concrete is a
   sidewalk or driveway, never a roof. Dark bands are usually shadows.
4. Shapes follow construction: on a hip roof the ridge ends sit about half the
   short side in from each end, and hips run from the corners to the ridge ends.
   Where the photo shows no line, geometry decides — then verify against the photo.
5. Ground between buildings is not roof. A bridge (breezeway) roof between two
   buildings IS roof, and it is the same color as the roofs it connects.
6. Compare every drawing with the real photo before calling it done.

## Repository layout

```
samples.jsonl                 one line per sample (the manifest — read this first)
samples/000-template/         empty sample to copy when adding a roof
samples/001-stone-creek-montgomery-tx/
  photo.png                   the satellite photo (real file, no Git LFS)
  sections.json               all sections + sample metadata (see format below)
  traps.json                  labeled NON-roof polygons, with the evidence for each
  corrections.json            drawing mistakes: before/after polygons + the lesson
  ground_truth.json           independent measured totals to check against (see format below)
  mask.png                    binary mask: white = roof, black = not roof
  overlay.png                 photo + drawn section lines, for human checking
  areas.png                   report-style areas diagram (only once areas are measured - see below)
references/
  areas-diagram-example.png   the target style for areas.png (a real report page)
tools/validate_dataset.py     checks every sample against this spec
tools/render_areas.py         renders areas.png from sections.json areas
tools/measure_sample.py       computes plan areas, edge lengths and suggested areas into sections.json
examples/load_sample.py       loads a sample, prints areas, redraws it (start here to consume the format)
```

## Coordinate system

All polygons use IMAGE PIXEL coordinates of that sample's `photo.png`:
origin at the top-left corner, x to the right, y down. Points are [x, y] pairs
listed in order around the polygon. The field is named `polygon_xy`.

## sections.json format

One file per sample carrying the metadata and every section:

```json
{ "sample_id": "001-stone-creek-montgomery-tx",
  "address": "Montgomery, TX (street address withheld for publication)",
  "image_width": 1280, "image_height": 1280,
  "coordinate_system": "Pixel coordinates on photo.png, origin top-left, x right, y down.",
  "status": "draft",
  "buildings": ["main house", "garage"],
  "meters_per_pixel": 0.0322,
  "scale_method": "how the scale was derived",
  "scale_uncertainty": 0.05,
  "sections": [
    { "id": "sec7_garage_west", "label": "Garage — west face",
      "status": "draft",
      "polygon_xy": [[788,445],[924,581],[924,732],[800,868]],
      "area_sqft": null, "pitch": null,
      "plan_area_sqft": 416.4, "edge_lengths_ft": [20.3, 16.0, 19.4, 44.7],
      "notes": "Ridge corrected by the half-short-side rule, 2026-11-29." } ] }
```

Section `status` is per-section and honest: `approved` only when the reviewer
approved that section, otherwise `draft`. `area_sqft` and `pitch` stay null
until they are measured — never invent them.

Two measurements ARE computed from the drawing itself, and say so in the
file's `measurements_method`: `plan_area_sqft` (the flat projection of the
polygon, from `meters_per_pixel`) and `edge_lengths_ft` (one length per
polygon edge, in order). They carry the scale's uncertainty. Slope area is
never derived by assuming a pitch. Both are computed by
`tools/measure_sample.py` — run it on a sample instead of editing numbers
by hand.

## traps.json format

```json
{ "sample_id": "001-stone-creek-montgomery-tx",
  "traps": [ { "id": "trap-sidewalk-bright-rectangle", "label": "Sidewalk",
               "polygon_xy": [[732,480],[790,482],[790,562],[732,560]],
               "evidence": "Measured brightness 220; the roof measures ~116-152." } ] }
```

Traps are the areas an agent must NOT draw as roof: sidewalk, driveway, ground
between buildings, shadows, vegetation. Each trap carries the evidence that
proved it is not roof. Trap polygons may be approximate.

## corrections.json format

Corrections are the teaching core of this dataset: a real drawing mistake, the
wrong polygons, the fixed polygons, and the lesson. An agent learns more from
a mistake-and-fix than from a perfect drawing.

```json
{ "sample_id": "001-stone-creek-montgomery-tx",
  "corrections": [ { "id": "c2", "date": "2026-11-29",
                     "sections": ["7", "8", "9", "10"],
                     "source": "how the mistake was caught",
                     "before": { "7": [[788,445],[915,458],[925,750],[800,868]] },
                     "after":  { "7": [[788,445],[924,581],[924,732],[800,868]] },
                     "what_was_wrong": "The garage ridge was drawn almost the full depth of the roof.",
                     "lesson": "On a hip roof, ridge ends sit about half the short side in from each end." } ] }
```

`before` / `after` map a section number (or a free label for something that
was never a section) to a polygon in the same pixel coordinates. An `after`
value of `null` means the drawing was removed and not replaced.

## ground_truth.json format

Ground truth is the independent measurement a sample is checked against —
for Stone Creek, the GAF QuickMeasure report for the house. It records totals
only, never per-section numbers, because the report's facet split (15 facets)
does not match the drawing's section split (11 sections):

```json
{ "sample_id": "001-stone-creek-montgomery-tx",
  "source": "GAF QuickMeasure report, 2026-10-30, prepared for Rewy LLC",
  "roof_area_sqft": 4482, "facet_count": 15, "predominant_pitch": "8/12",
  "pitch_breakdown_sqft": [ {"pitch": "8/12", "area_sqft": 3490, "percent": 78} ],
  "lengths_ft": { "ridges_hips": 164, "valleys": 112, "rakes": 231, "eaves": 190 },
  "checks": { "plan_area_from_pitch_breakdown_sqft": 3835.4,
              "plan_area_note": "Slope area x cos(pitch), summed — must match the loader's plan-area total." },
  "not_included": { "per_facet_areas": "why they were left out rather than guessed" } }
```

The pitch breakdown must sum to `roof_area_sqft` (the validator checks this).
The plan-area check is the proof the totals and the sample's scale agree: the
report's slope areas reduced by their pitches must equal the plan area the
loader computes from the drawn polygons.

## Areas diagram

Every sample whose sections carry measured areas also gets an `areas.png`:
the report-style diagram in `references/areas-diagram-example.png` — clean
outline on white, the square feet on each section, a Total Roof Area box.
Generate it with `python3 tools/render_areas.py samples/<sample-id>`; the
tool draws only sections whose `area_sqft` is set and refuses to render
estimates, so a sample without measured areas has no slope-area diagram.
With `--plan` it renders the plan-area version instead — plan sq ft on each
section plus every edge length in feet — and the image itself is labeled
"PLAN AREA (FLAT) — MEASURED FROM DRAWING", so the two can never be confused.

### Suggested areas (estimates, clearly labeled)

At the owner's direction a sample may also carry a `suggested` block in
sections.json: the report's predominant pitch applied to every section
(`suggested_pitch`, `suggested_area_sqft = plan_area_sqft × slope multiplier`
from the standard formula), a waste percentage pulled from the waste-factor
standards for the roof's complexity class — never hardcoded — and the
suggested total with waste. Suggested numbers are estimates for ordering
material; measured `area_sqft` / `pitch` stay null, and the block states its
own basis and how it compares to ground truth. Computed by
`tools/measure_sample.py --pitch <predominant> --waste-factors <standards
file> --waste-class <class>`. Rendered as
`areas_suggested.png` via `tools/render_areas.py --suggested`, with the
assumption printed on the image.

## Scale

`meters_per_pixel` plus `scale_method` and `scale_uncertainty` (0.05 = ±5%).
A null value means the sample is not calibrated yet. An estimate must always
say it is an estimate.

## Adding a sample

1. Copy `samples/000-template/` to `samples/NNN-name/`.
2. Add the photo, draw the sections by the rules, label the traps.
3. Append one line to `samples.jsonl`.
4. Run `python3 tools/validate_dataset.py` — it must pass.

## License

MIT (see LICENSE). Change it before publishing if you want different terms.
