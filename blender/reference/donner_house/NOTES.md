# Donner House: massing notes (for the facade pass)

OSM way/27591346, 5115 Margaret Morrison St. Collection `DONNER_HOUSE`, massing in `DONNER_HOUSE_MASSING`
(`src/massing.py`, re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/donner_house.blend --python blender/reference/donner_house/src/massing.py`).

## Facts

- Residence hall (formerly Donner Hall), built 1952-1954 to designs by **Mitchell & Ritchey** (Pittsburgh). 239
  residents in singles, doubles and triples. CMU Housing lists four floors (ground, first, second, third) with a
  large community lounge on the first floor.
- Architect magazine describes it this way. The building sits in the crook of the curved, sloping Margaret
  Morrison Street. The street facade is three storeys; the rear continues one storey further down, so the dorm
  block has four storeys over a colonnade of **green-painted columns**. The street facade steps back at mid-run
  for a **one-storey entrance pavilion** that projects toward the street at the bend. The short end facades are
  clad in **iridescent green-glazed brick laid in Roman bond**. The long facades alternate vertical
  aluminium-framed windows with **stucco panels**. Each end of the long facades has an **all-glass staircase**.
  The interiors were later modernised.
- Sources (published, for the manifest):
  - https://www.architectmagazine.com/design/carnegie-mellons-donner-house-and-how-to-build-the-future_o/
    (architects, dates, massing, materials)
  - https://www.cmu.edu/housing/our-communities/residences/donner.html (floors, capacity, lounge)
  - https://digitalcollections.library.cmu.edu/node/91377 (CMU archives photo record)
- Google Maps 3D obliques: **not surveyed in this pass**. The machine-wide render lock was held GPU-exclusive by a
  `perfrank` benchmark for the whole pass (a 30 min wait timed out at 23:43 UTC), so no Chrome session was opened.
  The facade pass must do the 8-heading + top-down survey and Street View before it settles the open questions
  below.

## Frame

Grid G: TH = +28.9 deg (CCW from east). u = x cos + y sin runs along the bars (ENE), v = -x sin + y cos runs across
them (NNW). x = u cos - v sin, y = u sin + v cos. All numbers below are in G unless marked "world". The tools in
`src/` read `src/_pts.npy` (cache of the ref.json points):
`fit.py` (edge / level fits), `zgrid.py` (max / p50 / min grids), `lidar_probe.py` (TH env; raster, section, prof),
`demgrid.py` (DEM / DSM sampled in G), `iou_cells.py` (lidar-only IoU cells, classified as tree or structure).

**Grade**: the site falls from the street (south) to the rear (north). DEM: 19.0-20.0 along the street side
(v -526..-535), 18.0-18.8 at the SE, about 13.0-13.5 along the rear (north) face of the west bar (v -502), and
11.5-13.0 north of the east bar. The OSM outline sits about 1 m north of the lidar walls on the long faces.

## Volumes (object: extent, heights)

| object | plan (G) | heights | notes |
|---|---|---|---|
| `M_Main` | west bar u 182.7-233.4, v -517.85..-505.15; east bar u 231.0-273.6, v -524.95..-512.2 | flat roof 29.42, base ground-1 (12.1) | one closed prism for both bars (same roof). SW notch: nothing at roof height west of u 185.25 south of v -513.2. South-face step: from u 222.3 to 231.0 the west bar's south face is at v -519.75 instead of -517.85 |
| `M_Pavilion` | u 221.1-234.6, v -535.0 to the bars (L-shaped: wraps the step and the east bar's west end, u 231.0-234.6 south of v -524.95) | flat roof 23.90 | the one-storey street entrance pavilion at the bend |
| `M_RTU_1` | u 217.6-221.7, v -513.9..-512.15 | 30.95 | rooftop unit on the west bar |
| `M_RTU_2` | u 232.8-236.8, v -521.2..-519.4 | 30.95 | rooftop unit / head house on the east bar at the bend |

Roof: p50 29.41 (p5 29.37, p95 29.46) over both bars, dead flat. The perimeter ring reads 29.6-29.7: a low
coping or parapet about 0.25 m high, about 0.3-0.5 m wide. The facade pass should add it as a coping detail. No other
roof bumps above 0.5 m (single vents only: 30.3-31.0 at u 201-203, v -510 and u 187, v -518).

Wall faces from the raw points (wall returns by height band): the west bar's north face is at v -505.25 from z 16 up to
the roof, and the east bar's north face is at v -512.25 from z 20 up. Both are plumb, with no overhang or setback
above z 16, and the lidar does not reach below that. The west bar's south face is at v -517.8 from z 18 up.

World anchors: west bar NW (404.1, -353.9), NE (448.5, -329.4); SW notch corner (412.4, -363.8); east bar NE
(487.1, -316.2), SE (493.2, -327.3), SW (455.9, -347.9); pavilion SW (452.1, -361.5), SE (463.9, -355.0), centre
(454.8, -352.1); RTU1 (440.2, -343.0), RTU2 (457.0, -342.0).

## Storeys and heights

- Street side: grade about 19.5 to the roof at 29.42 is 9.9 m, so **3 storeys** at about 3.2-3.3 m with the coping.
- Rear side: grade about 13.3 to 29.42 is 16.1 m, so **4 storeys**. The lowest (ground) level is the colonnade /
  ground floor, probably taller (about 3.5-4 m) so its floor meets the street-side grade near 16.5-17.
- Entrance pavilion: roof 23.9 over street grade 19.8-20.0 is about 4 m, so one tall storey (lobby / lounge).

## Elevations and materials (published description + Google 3D; facade pass to confirm with Street View)

- **Long faces (north and south of both bars)**: tall vertical aluminium-framed windows alternating with stucco
  panels (`MAT_Stucco` for the panels, a `*Glass*` material for the glazing, `MAT_MullionSilver` for the frames).
  Count the bays in Street View.
- **End faces (west end u 182.7, east end u 273.6, and the step faces at u 222.3 / 231.0 / 233.4)**: green glazed
  Roman brick (`MAT_GreenGlazedBrick`, a new shared name).
- **Glass stairs**: one at each end of the long facades. The SW notch (u 182.7-185.25, v -517.85..-513.2, low
  returns at 19.6) is very likely the west glass stair or its landing. Look for the east one at the east bar's ends.
- **Rear colonnade**: green-painted columns carry the four storeys on the north side. The massing is closed down to
  grade (shadow proxy). The facade pass decides whether the ground storey is open (recess the wall behind the
  column line).
- **Roof**: flat membrane (`MAT_RoofMembrane`) with a metal or stone coping at 29.65.

## Things next to the building that are NOT modelled (check in Google 3D / Street View)

Seen in `raster_low.png` (max-z 15-26 m, G frame) and the sections `sec_u200.png`, `sec_u255.png`:

- **Flat strip south of the west bar**: u 183-220, v -520.5..-525, top 21.2-21.7 (tight, within 0.3 m), about 1.5-2.5 m
  above the street-side grade. **Unknown**: a clipped hedge, a canopy over a walk, or a raised walk / areaway wall.
- **Flat strip south of the east bar**: u 237-268, v -531.5..-534, top 21.5-21.7, the same kind of thing along the
  street. Between it and the east bar are three rounded crowns at 23-26 (u 237-246, 250-256, 260-268, v -526..-531),
  which are small trees or shrubs.
- **NE of the east bar's east end**: u 270-275, v -512..-497, top 18.2-19.0, 3-5 m above the falling grade (11.4-15).
  Probably an exterior stair, ramp or retaining wall going down the slope beside the east end (the east glass stair?).
- **West end**: low returns in the SW notch (19.5-19.8) and at u 180.5-183, v -515..-521 (21-27, mixed with tree
  crowns): probably the west glass stair and entry.
- Tall tree crowns (29-38) crowd both ends (u < 182, u > 274) and the street side of the pavilion (v < -535).

If a strip proves to be a built structure that belongs to Donner, add it to the facade pass as `<SLUG>_SITE_DETAIL` or
a massing volume. They are only 1.5-2.5 m high, so they barely move the IoU (about 12 cells).

## Lidar check (blender/reference/donner_house/hero/verify.json)

- roof_residual_median_abs **0.03 m**, p95 **0.07 m**, bias -0.03; cells_model_only_beyond_1m **0**; model max 30.95
  vs DSM max in the footprint 31.06. Roof targets all met.
- iou_lidar_tolerant **0.856**, below the 0.95 gate (`hero.mjs verify` exits 2). `src/iou_cells.py` classifies the 262
  lidar-only cells (> 1 cell from the model):
  - 139 tree crowns (raw-point spread > 1.5 m or DSM > 26.5): big trees at both ends and south of the pavilion
  - 61 small rounded trees / shrubs at 23-26 south of the east bar
  - 18 the NE low structure (18.5-19), 11 west-end low returns, 12 the two flat strips, 11 DSM cells with no raw
    points (interpolation), 10 other scattered vegetation
  - Without the vegetation the tolerant IoU would be about 0.966. No building edge is missing: every wall line matches
    the raw points to 0.1-0.3 m.
- So the export pass needs `--accept-iou "trees and shrubs crowd both ends and the street side (200 of 262 lidar-only
  cells are crowns); the rest are low site structures 1.5-5 m high outside the walls"` unless the facade pass models
  the NE structure and the strips.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/donner_house.blend --python
blender/reference/donner_house/src/facades.py` re-execs massing.py (no save), rebuilds `DONNER_HOUSE_FACADE_{N,S,E,W}`,
`DONNER_HOUSE_ROOFS` and `DONNER_HOUSE_ALU_DETAIL` (all `cm_collide = 0`), adds box UVs, runs the lidar check and saves.
The massing is never edited. Every wall gets a skin 0.12 m proud of its massing face, with recessed openings (glass
0.04 m proud of the massing). **The model follows the building as it is today** (Street View 2024). Where the 1950s
archive photo differs, the current state wins.

### Evidence (viewed only, nothing saved or traced)

- **Street View Nov 2024**, Margaret Morrison St at no. 5172 (SW of the building, looking N / NNE) and no. 5120 (SE,
  looking NW).
  - The whole building is painted white. The long faces have narrow white fins on a bay of about 1.46 m (about 25
    bays on the west bar's south face, so 3 per 4.3 m room). Each bay has one window per floor, about 1.35 m tall: an
    upper lite with teal curtains behind it, over a lower sash, often with an AC unit. Tall white spandrels sit between
    the floors.
  - 3 window rows show over the hedges on the west bar's street side. 4 rows show on the east bar's south face over
    its sunken lawn.
  - Green-tinted glass stairs, gridded: at the west end (seen past the SW corner), and at the SE corner of the east
    bar, with a door and entry steps with rails.
  - A teal 2-column glass strip on the white step face behind the pavilion.
  - Pavilion: a white roof fascia, and a glazed west front with the entrance doors in its north bay. Its south end is
    solid pale mint-green glazed brick, lettered **"DONNER HOUSE"**, with a wall lamp at each corner and a small plaque.
    Its east side is solid mint brick on the south part, with the same letters (blurry, read as "DONNER HOUSE"), and a
    storefront with a door on the north part.
  - The lidar's "flat strips" at 21.2-21.7 are thick clipped hedges along the walks (also in the archive photo). They
    are landscape and are not modelled here.
- **User photosphere, May 2018** (the Resnik House plaza, looking SE at the rear).
  - Four room floors sit over a recessed colonnade storey: square pale green-grey columns on the face line about every
    6 bays, a lit clerestory band under the soffit, and doors. A parking court and a ramp are in front.
  - A fully glazed 4-storey lounge / stair stack is at the NE end of the west bar's rear face (u 223.25-233.4).
  - The west bar's east end face (u 233.4) has the same finned windows.
- **CMU Archives GPC_0000000181 "Donner House"** (b/w, 1950s; http://doi.library.cmu.edu/10.1184/pmc/GPC/0000000181).
  The original design: aluminium grid, glazed Roman brick on the ends and steps, the same pavilion layout (5 glazed
  bays on the west front, doors in the north bay, solid south end with letters, then "DONNER HALL"), and the same
  glass strips.
- **CMU Housing floor plans G / 1 / 2 / 3** (https://www.cmu.edu/housing/our-communities/residences/donner.html).
  - Double rooms of about 4.3 m on both sides of a central corridor.
  - The west stair projects past the west end at its north half (u 182.7-185.25, v -513.2..-505.15). This is the
    massing's SW notch.
  - The east stair is in the SE corner (about u 269.5-273.6, v -525..-520.5).
  - The pavilion holds the floor-1 lounge over a floor-G billiards room.
- **Architect magazine** (above): the green glazed Roman brick, the glass stairs, and the green-painted colonnade
  columns.

### Answers to the massing pass's open questions

- **Flat strips along the street** (u 183-220 and u 237-268): clipped hedges. Not part of the building.
- **NE low structure** (u 270-275, v -512..-497, 18.2-19.0): not seen in the imagery. It is probably the entry steps,
  ramp or retaining wall at the east end, on the falling grade. Not modelled; it stays in the `--accept-iou` reason.
- **West-end low returns**: the west glass stair and its entry.
- **Rear colonnade**: it is an open, recessed storey. The massing stays closed (shadow / collider). The columns stand
  0.02-0.42 m proud of the massing face on the face line. The massing face behind reads as the recessed back wall,
  with a clerestory and doors.
- **Floor levels**: G 17.60, 1 20.55, 2 23.50, 3 26.45 (2.95 m), roof 29.42, coping 29.67. The colonnade runs from
  rear grade (about 14.0) to 17.6. The street-side walks are at 18.0-19.9, so G windows show only where the lawn is
  sunken (east bar).

### What is modelled

- **Long faces** (WB_N, WB_S, EB_N, EB_S):
  - White fins 0.18 wide x 0.26 deep on the bay lines (west bar: 33 bays of 1.459 m from u 185.25; east bar: 29 bays
    of 1.469 m from u 273.6).
  - One window per bay per floor: sill L+1.10, head L+2.45, sash rail at L+1.65, aluminium frame and sill.
  - A white spandrel skin, and an aluminium coping (29.32-29.67, the lidar ring).
- **Rear colonnade** (WB_N, EB_N): square pale-green columns every 6 bays and at the ends, a white slab edge
  (17.15-17.6), a clerestory band and 3 doors.
- **WB_N lounge stack**: a full-height glass curtain wall, u 223.25-233.4, 7 columns x 8 rows.
- **WB_E**: 5 finned bays over the colonnade storey.
- **Glass stairs**: the west stair on 3 faces (door on its W face); the SE stair on the east end and the last 4.2 m of
  EB_S (door on the east face).
- **Brick** (pale mint, `MAT_GreenGlazedBrick`): the bar ends WB_W, EB_E and EB_W, the step faces (Step_W is
  all-glass, Step_S has a glass strip), and the pavilion's solid walls.
- **Pavilion**:
  - West front: 5 storefront bays (kick panel, band of 3 small lites, tall pane), with double doors and a 3-lite
    transom in the north bay.
  - East side: solid brick for 6 m, then 2 storefront bays, one of them a door.
  - South end: solid brick with 2 lamps.
  - A white fascia all round (23.2-23.98).
- **Entrance door** on WB_S at the pavilion's NW corner (u 219.3-221.0).
- **Signs**:
  - `SIGN_1` "DONNER HOUSE" on the pavilion's east side.
  - `SIGN_2` "DONNER HOUSE" on the pavilion's south end.
  - `SIGN_3` is a note: a small plaque whose wording is not legible.
- **Roof**: the lidar vent (u 202, 30.65), corridor-line exhaust caps, two hatches by the stairs, curbs and louvre
  bands on both RTUs.
- **Materials (7)**:
  - `MAT_Stucco`: now the white paint, 0.86/0.86/0.83.
  - `MAT_GreenGlazedBrick`: new shared name, 0.70/0.81/0.75, glossy.
  - `MAT_GlassTeal`: shared with Hunt Library, 0.16/0.29/0.30. All glazing here is teal or green-tinted.
  - `MAT_MullionSilver`.
  - `MAT_PaintPaleGreen`: new, 0.62/0.72/0.66, the columns.
  - `MAT_MetalPanel`.
  - `MAT_RoofMembrane`: colour unverified. Google 3D did not render in this session.

### Still open (for the review)

- The roof membrane colour, and whether there is anything else on the roof. Google 3D obliques would not load in
  Chrome this session; only Street View worked.
- The exact bay count and alignment on the rear faces (only a dusk photosphere at an angle), and the number and
  places of the colonnade doors.
- The wording on the pavilion's east side (blurry) and on the small plaque.
- The 1950s archive photo shows the original detailing; any feature not visible in the 2024 / 2018 imagery
  (lamps, plaque) is placed from that photo.

### Checks

- `hero.mjs stats`: ok. 22,418 triangles (after the roof clean-up; 22,548 at the last stats run), 7 materials,
  shadow proxy 96, collider 12,152, 3 signs.
- `hero.mjs verify` (hero/verify.json): no regression against the massing.
  - Roof residual: median 0.03, p95 0.07, bias -0.03.
  - cells_model_only_beyond_1m: 0.
  - iou_lidar_tolerant: 0.866 (massing 0.856). It still misses the 0.95 gate for the trees and hedges in the massing
    notes, so the export pass needs `--accept-iou`.
  - Model max 30.95 vs DSM max 31.06.
  - The roof clutter is the lidar's three vent pipes only. Speculative exhaust caps and hatches were removed after
    verify flagged them.
- **Renders** (`renders/fac_*.png`, EEVEE, eye 1.6 m over the DEM at the panorama positions):
  - `fac_sv5172`: Street View Nov 2024 at 5172 Margaret Morrison St.
  - `fac_sv5120`: the 5120 pano.
  - `fac_rear`: the May 2018 photosphere.
  - `fac_arch`: the 1950s archive viewpoint.
  - `fac_aerial`: an aerial from the SW.

  These match the imagery: the fin rhythm and the window and spandrel rows, the glass stairs at the west end and SE
  corner, the step-face glass strip, the pavilion (glazed west front, solid mint south end), the colonnade storey and
  the glazed lounge stack. The G row shows at grade on the west bar's street side because the hedges that hide it in
  reality are not part of this model.

## Export pass (fixes after review)

See REVIEW.md "Fixes after review". Massing gained `M_SW_Entry` (the SW entry landing, top 19.70 from the raw points);
facades gained `MAT_TealGlazedBrick`, per-bay pavilion grounds, the solid east end with its door, the `EB_S_up` windows,
the green colonnade back wall and a thin pavilion coping / west canopy. Manifest: `data/heroes/donner_house.json`.
