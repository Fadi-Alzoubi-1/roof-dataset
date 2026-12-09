# Drawing rules learned from the sample reports

Source: the 7 bought reports Fadi sent Dec 6, 2026 (GAF QuickMeasure for
Stone Creek + Dennis; Roofr for Cedar, Northaire, Fern, Blue Marlin,
Crestbourne, Stone Creek). These reports are EXAMPLES for the rules — the
goal is to draw like them for ANY address, not to trace one report at a time.

## The rules (all 7 diagrams agree)

1. **A roof is rectangular masses.** Every diagram decomposes into
   rectangles: one main rectangle, plus attached smaller rectangles
   (garage, porch, dormer, detached shed). Faces tile the outline exactly
   with straight lines — no blobs, no curves.
2. **Each rectangle is built by the ridge rule.** Ridge ends sit about
   half the short side in from each end; hips run from the ridge ends to
   the corners. Hip = 2 trapezoids + 2 triangles; gable = 2 rectangles;
   a single-slope mass = 1 rectangle. Which one comes from the measured
   planes' directions (azimuths): end-facing planes mean hip, no
   end-facing planes mean gable, one direction only means one face.
3. **A smaller mass attached to a bigger face splits that face.** A
   gable/dormer/porch sticking out of a face adds its own faces (a gable
   end = 2 triangles) and the split lines run from the attachment's
   corners. (Cedar: porch bump on the main hip. Fern: SW gable + valley
   strip on the main hip. Northaire: two gables out of the middle band.
   Stone Creek: dormers 199/186 and 38/38 out of the 903 north face,
   SW gable 209/168 out of the south face.)
4. **Areas come from the measurement, not the drawing.** Each constructed
   face takes the area of the measured planes facing its direction,
   balanced so the faces sum to the measured total. (Already live in the
   app's construction drawer, Dec 6, 2026.)

## What is proven

- One rectangle: PROVEN live. Cedar St draws a clean hip (4 faces,
  2,440 sq ft) from its footprint rectangle alone; the garage test
  matched the hand drawing at 94% overlap with an exact 16.0 ft ridge.
- Stone Creek (15 facets): the full hand-traced sample plan is live in
  the app for that roof only (commit d08bef3).

## What is NOT yet solved (tested Dec 6, 2026)

- The footprint alone does NOT give the masses for every roof:
  Stone Creek (11 pts) and Fern (9 pts) have stepped footprints that
  show the masses; Blue Marlin, Northaire and Crestbourne have a single
  rectangle footprint, but their report diagrams show several stacked
  bands / attached masses. The section outlines for those roofs must
  come from the measured planes (bounding boxes + directions), not the
  footprint alone.
- Blue Marlin test: the app measures 4 planes; the report has 9 facets.
  The planes' bounding boxes overlap and do not separate into the
  diagram's 4 bands by themselves. The mass-splitting rule from plane
  data is the open piece.
- The GAF diagram is a schematic: fitting it onto the app's house frame
  leaves up to 6.2 ft error (mean 3.9 ft), so a traced sample cannot be
  placed on the satellite photo accurately. Sample plans render in their
  own frame only.

## Next build step

Multi-mass constructor: footprint rectangles + plane-box masses, each
built by rules 2–4, tested against all 7 reports as answer keys
(facet count + layout match) before any claim that it works for every
address. No per-roof tracing: the samples are the test set, not the
product.

## Rule 5 — the map view is never a limit for the borders (Fadi, Dec 9, 2026)

Draw like an AutoCAD drafter who is given the satellite image: the photo is the
only source for the roof borders, drawn as clean engineering shapes (rectangles,
triangles, trapezoids) with straight lines. The map view (Microsoft building
footprint) is a hint, never a limit — it is 3–5 ft off the photo's true edges
and it merges separate masses into one polygon, so it must not constrain any
border. Corners are grounded on the photo itself and cleaned into true
rectangles (parallel sides, right angles) before the faces are built from them.
