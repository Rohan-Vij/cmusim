# The Fence: reference notes

The Fence stands in the middle of the Cut, south-west of the Cohon University Center, between the UC lawn and
the path to the College of Fine Arts. Students paint it, by hand and only between midnight and sunrise, and then
guard it for as long as they want their message to stay up. The original wooden fence (fir and locust, built by
the class of 1923) collapsed under its paint in 1993 and was replaced by a steel-reinforced concrete one in the
same place, which has been painted ever since.

The model is procedural (`src/fence/geometry.ts`), not a Blender export: it is simple, and its UVs must match
the paint atlas layout in `src/fence/core.ts` exactly. This folder holds the notes and the lidar check.

## Position (verified against the 2024 USGS lidar)

`blender/fence/src/measure_lidar.py` (run from `pipeline/` with `CMUSIM_RAW=<main>/data/raw`) pulls every return
within 22 m of the OSM line (way 39545443, "The Fence", barrier=fence) and fits the low returns (0.3–2.5 m above
the DEM):

| | value |
|---|---|
| OSM line | (166.69, −303.58) → (182.72, −307.93), 16.6 m, bearing 105.2° |
| lidar returns on the line | 488 (266 after dropping a 2.2 m shrub at the west end), perpendicular spread σ 0.20 m |
| lidar axis | bearing 105.2° (same as OSM), about 1.0–1.3 m south of the OSM line |
| lidar extent | rail-height returns from t ≈ −9.5 m to +7 m about (175.68, −307.07): ~16.5 m |
| heights | rails: median 0.9–1.1 m, max 1.1–1.3 m; peaks of 1.3–1.4 m about every 3 m (posts) |
| ground (DEM) | 20.0 m at the west end, 19.85 m at the east end (local z) |

Placement used (`data/fence/placement.json`): centre **(174.45, −306.75)**, bearing **105.2°**, length **16.5 m**
between end-post centres, ground from `terrain.heightAt` per post (19.9 m fallback). The south face (+z in the
fence frame) faces the picnic tables and the Adirondack chairs on the gravel.

## Dimensions (Street View 2013 and 2017, lidar)

- **Posts**: 7 (6 bays of 2.75 m). Fat, rounded, roughly square posts about 0.44 m across, 1.2 m tall to the
  shoulder with a domed top (~1.26 m at the apex); the foot flares out into a paint puddle (~1.3×). The lidar's
  post peaks suggest ~3 m spacing, Street View shows 6–7 bays; 7 posts is the better fit to the 16.5 m length.
- **Rails**: two per bay, thick slabs of paint, ~0.30 m tall and ~0.34 m deep, centres at 0.47 m and 0.82 m, so
  the top of the top rail is ~0.97–1.0 m and a dark groove separates the two rails. The bottom rail sits ~0.3 m off
  the gravel.
- **Paint cake**: about four inches (10 cm) of paint by 2017 (six inches on the old fence when it collapsed). Every
  edge is rounded and blobby; paint pools where rails meet posts and sags on the undersides; drips and runs
  everywhere; chipped layers show in places. The model uses superellipse sections with low-frequency lumps,
  thicker rails near the posts, saggy undersides and flared post feet.
- **Ground**: gravel / packed dirt around the fence, littered with paint chips.
- **Colours**: whole-fence repaints in one or two flat coats with large hand-painted lettering: 2013 an all-green
  fence; 2017 blue rails with white lettering and green posts. Typical: CMU red, white, black, gold, blues, greens,
  purples. The default base coat is the 2017 scheme (blue rails, green posts); the server cycles through a few
  schemes on an admin repaint.

## Sources

- CMU 125th anniversary, history of the Fence: https://www.cmu.edu/125/stories/fence-history.html
- Wikipedia, Carnegie Mellon University traditions (the Fence; paint thickness, 1993 replacement):
  https://en.wikipedia.org/wiki/Carnegie_Mellon_University_traditions
- Pittsburgh Post-Gazette, "The Fence on CMU campus" (painting rules, collapse):
  https://newsinteractive.post-gazette.com/thedigs/2014/09/19/the-fence-on-cmu-campus/
- CMU Student Government, Fence rules: https://www.cmu.edu/stugov/fence/index.html
- Google Street View at 40.44218, −79.94342 (Nov 2017, looking NNE at the south face) and 40.44219, −79.94332
  (Jun 2013, from the east end looking west); OpenStreetMap way 39545443. Imagery was used as reference only.
- USGS 3DEP 2024 lidar, tiles 17TNE589477 / 17TNE590477 (`measure_lidar.py`).
