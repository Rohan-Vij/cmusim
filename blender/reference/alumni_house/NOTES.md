# Alumni House: massing notes (for the facade pass)

OSM way/27630034 (`building=yes`, `name=Alumni House`, GNIS 2103437, `ele=291`). Collection `ALUMNI_HOUSE`, massing in
`ALUMNI_HOUSE_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/alumni_house.blend --python blender/reference/alumni_house/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were made fresh with
`hero.mjs ref` / `hero.mjs blend` at the start of this pass.

Analysis scripts (all in `src/`, numpy on `ref.json`, grid G below): `look.py` (z grid, also writes `_pts.npy`),
`zgrid.py` (max-z grid of any box), `pick.py` (list raw points in a box), `walls.py` (wall-face return histograms),
`profile.py` (roof profiles), `fit.py` (gambrel + gable least-squares fits, points standing above the roofs),
`lidar_only.py` (classifies every lidar-only cell of the IoU check).

## Facts

- CMU's Alumni House, on the north side of **Forbes Ave** between Morewood Ave and Morewood Pl, opposite the Cohon
  University Center's Forbes front (Street View labels the spot 5000 Forbes Ave). Morewood Pl and a parking lot run
  along the E side; a parking lot and the Delta Gamma house are W; fraternity houses (Sigma Nu, Kappa Alpha Theta) N.
- History: the former **Theta Xi fraternity house**, "known in more recent years as Alumni House" (CMU, *Heart & Home*,
  2014). That article mentions a basement with original fireplaces and brick walls, a main floor (entry hall with a
  black-and-white tile floor, party room), an upper floor and a third floor (former bunk room), and outside steps. No
  architect or construction year found. Style: Colonial Revival (gambrel, wall dormers, end chimneys, porch).
- Sources (published, for the manifest):
  - https://www.cmu.edu/homepage/society/2014/winter/heart-home.shtml (former Theta Xi house, floors, interior)

## Google Maps survey (one render-lock burst, viewed only)

Top-down plus obliques from headings 0, 45, 90, 135, 180, 225 and 315 (270 was not taken; 135 and 225 needed long
waits), and one Street View pano from Forbes Ave (Nov 2024, heading 20).

- **Street (S) front, Street View:** 2 1/2 storeys, **3 bays**, symmetric. Walls **tan / buff brick** (warm,
  slightly orange), **white wood box cornice** across the front, **dark shutters** on every window, **three gabled
  dormers** (white, each with one window) on the street slope, grey **slate** roof, brick **end chimneys** at both
  gambrel ends. A **full-width one-storey porch** with a flat roof on white round columns (about 6 across the front,
  paired at the corners), a white railing between the columns, and a **red front door** in the centre bay behind it;
  the porch is reached by steps up from the Forbes sidewalk through clipped hedges (the house stands about 1.5 m above
  the walk). Second floor: three windows over the porch roof, centred on the three bays.
- **W side (heading 90):** the W gambrel end with its chimney flush in the wall, a paired window in the gambrel end,
  and windows on two floors below; the W slope of the rear wing carries a tall chimney at the eave. The walls on the W
  and N read **greyer** than the street front in the 3D mesh (grey-tan brick or painted brick; decide from Street
  View on Morewood Pl / the back lot).
- **N side (heading 180):** the rear wing's N **gable** with three floors of windows (2 + 2 + 2, plus a small attic
  window), an E chimney against this wall, a red steel stair / landing on the E half of the N face, and the
  **one-storey addition** in front of it with a low hipped dark roof and a small white box on its E part. HVAC units
  and a dumpster stand on the ground N of the addition.
- **E side (headings 225, 315):** the E gambrel end with its chimney, two windows per floor; the rear wing's E slope
  has one **gabled dormer** and a chimney near the N end. Cars park along the E wall (Morewood Pl lot).
- **Trees:** a big tree at the SW corner overhangs the porch and the SW roof corner; trees / shrubs along the W wall
  and NE of the addition; hedges and a small tree in the front yard.

## Frame

Grid G: TH = **-11.76 deg** (clockwise from east).
- u = x cos + y sin runs **along** Forbes Ave (ENE). Larger u is east.
- v = -x sin + y cos runs **away** from Forbes (NNW). Larger v is north (the back).
- Inverse: x = u cos - v sin, y = u sin + v cos.

At -11.76 deg the OSM S and E edges are exactly axis-parallel, the main gambrel residual drifts < 0.07 m along u and
the wing gable residual < 0.03 m along v.

## Massing (all heights Z = NAVD88 - 272)

House axis: u **288.75** (walls, porch and the front dormers are symmetric about it).

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Walls` | u 281.85..295.65, v 24.85..40.2 (13.80 x 15.35 m) | ground-1 (15.54) → 25.0 | `walls.py` wall-face returns: S v 24.8-24.9 peak (90 returns above the porch roof), W 281.7-282.0, E 295.5-295.8, N 40.0-40.3 (93 returns over u 282.3-295.3). One rectangle: the rear wing is as wide as the main block (its eaves run on in line with the main rakes; Google top-down shows straight W and E sides). |
| `M_Attic_Main` | u 281.85..295.65, v 24.85..35.15 | 24.95 → under the gambrel | gambrel end walls (W and E) between the cornice and the roof. |
| `M_Attic_Wing` | u 281.85..295.65, v 30.0..40.2 | 24.95 → under the wing gable (30.44) | the N gable triangle. |
| `M_Cornice` | u 281.40..296.30, v 24.25..40.2 | 24.55 → **25.0** | box cornice on S, W and E: the DSM is flat at 24.9-25.05 over v 24.2-24.7 (S) and u 281.45-281.95 / 295.76-296.35 (wing sides); every slope springs from z 25.0. |
| `M_Roof_Main_*` (4 slabs) | rakes u 281.30 / 296.20; eaves v 24.67 (S) / 35.40 (N) at z 25.0; breaks v 27.68 / 32.39 at z 29.36; ridge v 30.035 | ridge **31.11**; slab 0.25 thick | **Gambrel**, `fit.py` on 610 raw points (between the dormers and on the W/E ends of the back slope, soft-l1): ridge v 30.035 z 31.106, upper slopes 0.740 (36.5 deg) for 2.354 m each side, lower slopes 1.451 (55.4 deg); rms 0.087, median abs 0.052. S-only / N-only fits agree to 0.08 m. Rake overhang 0.55 m (DSM edges). |
| `M_Roof_Wing_W`, `_E` | springs at the walls (u 281.94 / 295.76, z 25.0), ridge u 288.943; from v 30.2 (inside the gambrel) to the N rake v 40.9 | ridge **30.64** | Plain **gable**, `fit.py` on 1031 points: W slope 0.806 (38.9 deg), E 0.828 (39.6 deg), rms 0.063. The ridge meets the gambrel's N upper slope at v 30.55. N rake overhang 0.7 m (DSM edge 40.75-41.0). |
| `M_Dormer_S1..S3` | centres u 284.70 / 288.75 / 292.80 (4.05 m apart), 1.85 wide; front in the wall plane v 24.80, back buried at v ~27.0 | sit on the cornice (25.0); cheek eave 27.15, ridge 27.88 (ridge along v) | `zgrid.py` 0.25 m: u 283.75-285.5, 287.75-289.6, 291.75-293.6; ridge returns 27.80-27.95, cheeks 27.1-27.3; tops start at v 24.80. Wall dormers: their fronts stand on the cornice line, not set back. |
| `M_Dormer_E` | wing E slope, front u 295.45, v 36.21..38.16 (centre 37.18, 1.95 wide), back buried at u ~292.2 | 25.0 → eave 27.12, ridge 27.66 (ridge along u) | DSM 27.55-27.70 over v 36.5-37.75, 27.1-27.2 at the cheeks; last returns at u 295.25-295.5. Gabled, facing E (Google 225 / 315). |
| `M_Chimney_W` | u 281.85..282.75, v 27.15..28.80 | top **32.18** | 33 points at 31.9-32.2, flush with the W wall (returns from 281.81). |
| `M_Chimney_E` | u 294.80..295.65, v 27.00..28.40 | top **32.12** | 38 points at 32.0-32.2, flush with the E wall. |
| `M_Chimney_WingW` | u 282.00..283.25, v 36.75..38.45 | top **30.27** | tops 30.1-30.3; rises from the wing's W eave. |
| `M_Chimney_Ridge` | u 287.75..288.60, v 38.30..39.25 | top **31.08** | small stack just W of the wing ridge, 30.9-31.1. |
| `M_Chimney_WingE` | u 291.45..293.05, v 39.20..40.25 | top **31.00** | against the inside of the N gable wall on the E slope; returns 30.7-31.25. |
| `M_Porch_Roof` (+ `_Centre`) | u 282.70..294.80, v 21.00..24.85; centre bay u 287.15..290.35 out to v 20.55 | 20.92 → **21.27** (flat) | 548 points, p5 / p50 / p95 21.07 / 21.25 / 21.43. Front edge v 21.0 over most of the width (`pick`: minima 20.97-21.05), the centre 3.2 m (the entrance) reaches 20.43-20.63. W edge 282.7 (the SW tree hides it; taken symmetric with E 294.8 about the axis). Only the roof slab is massing: the porch is open (columns, deck, rail, steps are the facade pass's). |
| `M_Addition_Walls` | u 280.70..288.30, v 40.15..46.70 | ground-1 (15.35) → 20.65 | one storey; N wall returns peak v 46.7 (22 pts). W/E walls assumed 0.5 inside the DSM eave edges (few returns). Projects 1.15 m W of the house's W wall. |
| `M_Addition_Roof` | eaves u 280.2 / 288.8, v 47.3 | eave 20.65, ridge **21.6** at u 284.5 from the house wall (v 40.2) to v 43.1, then a N hip | low hip, 0.22 m/m on W, E and N (12.4 deg). DSM: 21.55-21.6 along u 284.5 for v 41-43, 21.39 / 21.23 / 21.05 / 20.81 at v 44 / 45 / 46 / 47; 20.64-20.8 on the W and E eaves. |
| `M_Addition_Vent` | u 287.95..288.55, v 43.90..44.90 | top 22.70 | the small white box on the addition roof (DSM 22.6-22.7). |

24 objects, 324 triangles. Materials: `MAT_BuffBrick` (walls, attic, chimneys, dormer cheeks), `MAT_Slate`
(gambrel, wing and dormer roofs), `MAT_WhitePanel` (cornice, porch roof, addition fascia), `MAT_RoofShingle`
(addition roof), `MAT_MetalPanel` (vent box).

**Grade** (DEM): front (S) 16.6 (W) to 17.35 (E); W side 16.6; E side 17.3-17.4 (Morewood Pl lot); N 16.3-16.7.
The Forbes sidewalk in front of the porch is about 16.75.

**Floor levels (estimate, for the facade pass to check against Street View).** Porch deck / main floor about **18.35**
(flat returns at z 18.3 over v 19.5-20.5, u 290.5-294: the top of the porch steps / deck lip, 1.6 m above the walk).
Upper floor about **21.85** (the porch roof at 21.27 sits just under its window sills), third floor (the dormer
storey) about **25.3** (the dormers rise from the cornice at 25.0 to 27.9). Basement under the main floor (CMU article),
probably with small windows above grade on the W and E sides.

Key world points (x, y):

| Point | x, y |
|---|---|
| Wall corners SW / SE / NE / NW | 281.00, -33.12 / 294.51, -35.93 / 297.64, -20.90 / 284.13, -18.09 |
| Gambrel ridge ends W / E (at the rakes) | 281.52, -27.93 / 296.10, -30.96 |
| Wing ridge N end (rake) | 291.21, -18.85 |
| Front dormer faces S1 / S2 / S3 | 283.78, -33.75 / 287.74, -34.57 / 291.71, -35.40 |
| Wing E dormer face | 296.83, -23.82 |
| Porch centre front edge | 286.88, -38.73 |
| Addition N wall corners NW / NE | 284.33, -11.49 / 291.77, -13.04 |
| House centre | 289.31, -27.03 |

## Lidar check (`hero.mjs verify`, report `hero/verify.json`)

- `roof_residual_median_abs` **0.109** (target 0.15), `roof_residual_p95_abs` **0.247** (target 1.0),
  `cells_model_only_beyond_1m` **0**, bias -0.11 (the 1 m max-surface DSM reads ridges and the porch edge high).
  Only 27 cells qualify for residuals (small house, steep slopes).
- `iou_lidar_tolerant` **0.768**, waived with `--accept-iou`: all 124 lidar-only cells are vegetation or ground
  equipment (`lidar_only.py`, raw points per cell): the SW tree (u 276-282, v 19-30, crown to z 30.8, point spread
  2-4 m), shrubs and small trees along the W wall (u 276-280, v 30-38, z 20-28), a small tree in the SE front yard
  (u 295-301, v 19-23, z 21-23.6, spread 0.3-0.9), the tree / stair cluster NE of the addition (u 290-296, v 42-46,
  z 21-24), a tree N-W of the addition, and a flat 2.5 m pad 4 m N of the addition (z 19.3, the HVAC units / dumpster
  enclosure). With those excluded the model covers every building cell.

## Not modelled (facade pass / landscape)

- Porch columns, deck, rail, steps and the hedged front steps from Forbes; the red front door.
- The red steel stair / landing on the E half of the N gable wall (lidar cluster u 289-295, v 41-46, z 20-24.6 mixed
  with a tree; confirm in Street View from the back lot before modelling it).
- Shutters, window trim, the white cornice profile and dormer trim, gutters and downspouts.
- Something attached at the N wall just E of the addition (u 288.8-290.2, v 40.3-41.6, z 21.7-22.6): a small canopy or
  the stair's top; check in Street View.

## Uncertainties

- Wall material on the W, E and N: tan brick like the front, or painted / greyer brick (3D mesh reads greyer).
- The gambrel: the lidar break is clear (55 / 36 deg, rms 0.09) but Street View from the front shows it as one steep
  plane; keep the lidar profile.
- Addition wall lines (W/E) and its roof covering; the porch's W end (hidden by the SW tree).
- Exact window counts per side (W / E / N) were read from 3D obliques only.

## Integration note (from the lane brief)

After integration run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero alumni_house --fix`, then
`uv run python build_landscape.py` in `pipeline/`, re-check, and commit the tree fix. The SW tree crown overhangs the
roof corner and porch (a real tree; shrink its `r` rather than remove it), and the W-wall shrubs / NE tree stand
close to the walls.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/alumni_house.blend --python
blender/reference/alumni_house/src/facades.py`. It re-execs `massing.py` (no verify / save), rebuilds every other child
collection of `ALUMNI_HOUSE`, adds box UVs (1 unit = 1 m), runs the lidar check and saves. Comparison renders
(WORKBENCH, `--hide-ref`, eye 1.6 m over the DEM at each pano's position, lens from the pano's vertical fov):
`renders/facades/{front,east,east_up,north,west}.png`.

**Evidence** (one render-lock burst; viewed only, nothing saved or traced). Street View URLs take `fov` as the
VERTICAL field of view (lens = 18 / (tan(fov/2) x 2.21) at the 1536 x 695 screenshot aspect).
- Forbes Ave pano (Nov 2024) at 40.444468, -79.942125, heading 10, fov 35 / 80: the S front (world eye 286.35, -59.08).
- Morewood Pl pano (Nov 2020) at 40.444729, -79.941940, headings 282 (fov 75) and 300 (pitch 28, fov 100): the E side,
  about 6.5 m from the wall (world eye 302.05, -30.14).
- Back-lot pano (Nov 2020) at 40.444939, -79.942037, heading 200, fov 90: the N gable, fire escape and addition.
- W-lot pano (Nov 2020) at 40.444814, -79.942365, heading 102, fov 90: the W side, mostly behind the SW tree.
- A Jun 2015 user photosphere from the SE (not placed: its position is unreliable) shows the shutters RED then; the 2024
  pano shows them dark brown, which is what is modelled.

**Massing changes made in this pass (`massing.py`, lidar fit unchanged: median 0.109, p95 0.247, 0 model-only):**
- `M_Cornice` split into the S strip (front + the two S returns, v 24.25-25.55) and `M_Cornice_W` / `_E` (v 34.40-40.2:
  the N returns + the wing eaves). On the gambrel ends the cornice is only a return at each eave and the brick runs up to
  the raking cornice (E pano); the old full-length strip made a 0.65 m ledge across both end walls.
- Dormer prisms are `MAT_WhitePanel` (white painted fronts and cheeks, Forbes pano), roofs still `MAT_Slate`.
- The wing roof's E slab stops at the E wall (u 295.65, was 295.757): under the gambrel its edge poked through the E end
  wall's brick skin as a grey strip.

**What was built** (all walls are brick skins 0.10 proud of the massing with recessed openings; glass 0.03 proud):
- **Levels:** main floor / porch deck 18.35, upper-floor sills 22.05 (heads 23.85), attic sills 25.45, stone base to 17.70
  (cap 17.70-17.80), stone belt course 20.64-21.44 on the gambrel ends only, white frieze 24.20-24.55 + dentil course
  under the box cornice (24.55-25.0).
- **S front (`FACADE_S`):** 3 bays under the dormers (u 284.70 / 288.75 / 292.80). Upper floor: three 1.15 m 6/6 windows
  with stone lintels and dark shutters. Ground floor behind the porch: 1.30 m 6/6 windows in the outer bays, red glazed
  double doors (1.50 m) in a white pilaster surround in the centre. `SIGN_1` "Alumni House" (cream panel over the door),
  `SIGN_2` "5017" (dark plaque W of the door). Toothed quoins (0.60 / 0.35, 0.28 courses) at both corners.
- **E / W gambrel ends (`FACADE_E`, `FACADE_W`):** brick to the gambrel's underside with a white boxed raking cornice
  (fascia, closed soffit, dentils) and short returns; attic: a pair of round-headed windows with stone arch rings
  (v 29.33 / 30.73) and a small window under the apex; upper floor 3 windows (v 26.70 / 30.39 / 34.05) with stone lintels;
  ground floor a tall window at the S end (E; a normal one on the W) and a pair at the N end (v 32.65 / 34.05), heads in
  the belt course with flat-arch keystones. Quoins at the S corner, the main block's N corner (v 35.40, in the plane)
  and the wing's N corner; a white downspout at v 35.58. Wing bay on the E: one window per floor (lintels).
  W side: mirrored from the E (assumed, the SW tree hides it) except the wing bay, left blank (its chimney flue, unseen),
  and two basement windows where the W lot exposes the base (grade ~16.6).
- **N gable (`FACADE_N`):** three round-headed attic openings centred on the wing ridge (the middle one a glazed door onto
  the fire-escape landing), a small apex window, white raking cornice with dentils and returns; upper floor: a window
  (u 291.2), a door onto the middle landing (u 289.2), a small window over the addition (u 286.6); ground floor: the back
  door (u 289.5) with a concrete landing, 9 steps N to the lot and pipe rails, a window at the E end (u 294.1); a short
  brick stack on the wall over the addition (u 287.0-288.05, top 23.0). W of the addition's E wall the skin starts at the
  addition roof.
- **Fire escape (`FIRE_ESCAPE_DETAIL`, red, no collision):** landing A at 25.30 (u 288.3-291.7) in front of the attic door,
  flight 1 (inner) E down to landing B at 23.60 (u 293.5-294.6), flight 2 (outer) W down to landing C at 21.85
  (u 288.4-291.7, the lidar's 21.7-22.6 cluster), flight 3 (inner) E down to a hung end at 20.10. Rails, posts, brackets.
- **N addition:** brick skins with quoins and stone base under the massing's white fascia; two 1.0 m windows on the N face
  (u 285.85 / 283.35), two small high windows on the W face (v 45.05 / 42.80), plain E face and S return, a white
  downspout at the NW corner.
- **Porch (`PORCH`, collides):** brick plinth with a cast-stone deck at 18.35 (and the centre bay), white entablature beam
  20.55-20.92 under the massing slab, six round white columns (pairs at the front corners u 282.85 / 283.45 and
  294.05 / 294.65, one each side of the entrance u 287.30 / 290.20 on the projecting centre bay), wall pilasters, red
  railings (0.93 m, balusters at ~0.11 m) on the front and both ends, 9 centre steps (2.2 m wide) down to grade 16.71
  with red handrails.
- **Dormers / roof (`ROOF_DETAIL`):** each front dormer gets a 6/6 window with casing, sill and a pedimented gable trim;
  the wing's E dormer an arched window. Chimneys get a brick corbel band, a stone cap (1 cm over the lidar top) and a dark
  flue. No ridge caps: a 3 cm cap raised the ridge cells 0.08-0.10 m over the lidar (median 0.109 -> 0.152).
- **Materials (8 visual, the pack limit):** `MAT_BuffBrick`, `MAT_Slate`, `MAT_WhitePanel`, `MAT_RoofShingle` (also the
  shutters and flues), `MAT_MetalPanel` (vent box, pipe rails, door pulls), `MAT_GlassDark`, `MAT_CastStone` (base, belt,
  lintels, sills, steps, porch deck), `MAT_PaintRed` (porch rails, front doors, fire escape). Signs: `MAT_SignCream`,
  `MAT_SignPanel` (sign nodes only).

**Numbers:** 11,614 triangles (`hero.mjs stats`: ok; shadow proxy 332, collider 6,062). `hero.mjs verify` (with the IoU
waiver): median 0.109, p95 0.247, model-only 0, iou_lidar_tolerant 0.7776 (was 0.7682; the fire escape and porch now cover
a few cells), iou_osm 0.745, model_max_z 32.19.

**Uncertain / left out:**
- The W face below the attic and the W wing bay are not visible in any pano (SW tree); mirrored from the E / blank.
- The porch's bowed centre entablature is a straight box; the porch E end's link to the red accessibility ramp along the
  E wall is not modelled (ramp, front-walk steps through the hedge, hedges: landscape).
- The W pano shows white posts at the addition's N end under its fascia (possibly a small covered area); the lidar puts
  the N wall at v 46.7 and the eave at 47.3, so only a downspout is modelled there.
- HVAC condensers in a chain-link pen N of the addition and the dumpster: site equipment (landscape).
- Shutter colour: dark brown (2024) is modelled with the dark grey-brown `MAT_RoofShingle` to stay within 8 materials.
