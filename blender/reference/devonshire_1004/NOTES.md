# 1004 Devonshire Road (`devonshire_1004`, OSM way/544174669): massing notes

This is a CMU-owned single-family house, 1940 (workflow brief: brick, ~92 m² OSM footprint; OSM tags: detached, 2 levels).
It stands on the W side of Devonshire Rd at the corner of Fifth Ave and faces E toward the street. Its neighbour to the
S is 1008 Devonshire (way/544174649; hero devonshire_1008), across 1004's driveway and lawn. To the N a terraced bank with a stone retaining
wall falls to Fifth Ave.

The house is a small **Tudor-revival cottage** over a raised basement. The walls are painted white and the roofs are
dark grey shingle. It has four parts (Street View Sep 2023 from Devonshire Rd, heading ~265; Sep 2026 from Fifth Ave,
heading 180; Google 3D):
- **S block**: a street-facing gable (ridge E-W, 28°), with gable ends E (front) and W. On the front it has one upstairs
  window (black shutters) in the gable and a wide ground-floor window.
- **N wing**: a cross gable (ridge N-S, 27°). Its gable end faces N toward Fifth Ave, in **white lap siding** with one
  centred attic window (Sep 2026). Its ridge dies into the S block's N slope.
- **Entry gable**: a steep (54°), narrow front gable on the E face just N of the S block's centre. It has an arched
  front door under a **black half-round awning**, and its eaves sweep low to z 11.35, about 2 m above the main floor.
- **Garage projection** (NE corner): a basement-level white panel garage door opens onto the driveway, which drops to
  DEM ~6.5 toward the NE. Above it is one storey with a shuttered window under a low shed roof (22°) that falls E. Above
  that, the N wing's E wall shows a second shuttered upstairs window (siding) under the N wing's E eave.
- **Exterior chimney** on the W side where the N wing meets the S block.

Trees: the front lawn and street trees E (crowns z 19-25) hide the NE corner in Google 3D, and there are W-yard trees
(z 18-24). An evergreen hedge / arborvitae row and shrubs grow on the N bank, with a green privacy screen on the fence
N-E. The whole roof is clear in the lidar except the garage shed roof N of v 236, which a crown covers.

## Frames and lines

- World: X east, Y north, Z = NAVD88 − 272 m. Ground (DEM): 8.4-8.6 S and W of the house, ~8.0-8.2 along the N wall,
  7.5-7.8 on the N bank, and falling to 4.8 at Fifth Ave (v 248+). The driveway NE of the house falls to 6.4-6.9
  (garage apron). The front walk climbs stairs from the Devonshire sidewalk (SE).
- Grid G (all numbers below): rotated +0.9° about O = (122.5, 233), so u ≈ x and v ≈ y here:
  `u = (x−122.5)cos + (y−233)sin + 122.5`, `v = −(x−122.5)sin + (y−233)cos + 233`. +u = E (street front), +v = N.
  The roof planes' cross terms are < 0.01 in this grid (src/edges.py), and the OSM outline is drawn at 0.94°.
- OSM is off: its S edge is **1.7 m too far N** (OSM y 227.7, lidar S eave v 226.0, with one clean 28° plane of 300
  inliers from v 226.0 to the ridge). Its N, E and W edges agree to ~0.3 m. The lidar wins, so the model is ~11.7 m
  N-S against OSM's 10.1 m.
- Wall corners (world): S block SE (127.01, 226.32), SW (118.51, 226.19), NE (126.88, 234.24); N wing NW
  (117.97, 237.45), NE (125.05, 237.56); entry gable front SE (128.89, 230.35), NE (128.83, 234.33); garage NE
  (127.23, 237.54).

## Massing objects (`DEVONSHIRE_1004_MASSING`, src/massing.py, 9 objects, 120 tris)

All wall bases sit at z 6.06, 0.5 m under the lowest DEM cell near the house (the garage apron). Every roof has a
0.18 m fascia with a flat soffit underneath (slot 1 = white).

| object | what | grid extents / heights |
|---|---|---|
| `M_SouthBlock_Walls` | S block walls, painted (MAT_PaintedMasonry) | u 118.40–126.90, v 226.25–234.17, top 14.01 (soffit) |
| `M_SouthBlock_Roof` | gable, ridge E-W; the E/W gable triangles are slot 2 (painted wall) | eaves v 226.00 (z 14.17) / v 234.42 (z 14.18), rakes u 118.30 / 127.00 (0.10 m past the gable walls), ridge v 230.25 z 16.42 |
| `M_NorthWing_Walls` | N wing walls, white lap siding | u 118.04–125.12, v 231.20–237.52, top 13.97 |
| `M_NorthWing_Roof` | gable, ridge N-S; the N gable triangle is slot 1 (siding) | eaves u 117.79 / 125.37 at z 14.13, N rake v 237.70; ridge u 121.60 z 16.06 from v 230.80 (where it meets the S block's N slope) to the N gable. The eaves start at v 231.15 and the S closing face is buried in the S block roof, except a ~0.5 m sliver W of u 118.30 behind the chimney |
| `M_Entry_Walls` | entry gable walls, painted | u 126.85–128.85, v 230.25–234.23, top 11.19 |
| `M_Entry_Roof` | steep front gable (54°); the E gable triangle is slot 2 (painted wall) | eaves v 230.06 / 234.42 at z 11.35, ridge v 232.24 z 14.22, from u 126.80 (inside the S block) to the front rake u 128.95 |
| `M_Garage_Body` | garage projection, basement garage + 1 storey | u 125.10–127.30, v 234.12–237.50, top 12.39 (W) → 11.49 (E), under the shed |
| `M_Garage_Roof` | shed roof falling E (22°) | u 125.10 (z 12.54, against the N wing E wall) → eave u 127.45 (z 11.59), v 234.00 (under the S block's N eave) → 237.50 |
| `M_Chimney_W` | exterior chimney, W side, through the N wing's W eave | u 117.42–118.45, v 231.14–231.95, top 16.89 (returns 16.87–16.92; cap in facades.py tops out at 16.93). Review fixes 5 and 7: the S face sits 1 cm S of the N wing roof's S closing face so they are not coplanar |

## Lidar fit

From `node scripts/hero.mjs verify devonshire_1004` (hero/verify.json, ok with an IoU waiver):

- `roof_residual_median_abs` **0.147** (target ≤ 0.15), `roof_residual_p95_abs` **0.333**, `roof_bias_median` −0.147
  (this is the DSM max-per-cell smear on a 28° roof; the raw points below show no bias),
  `cells_model_only_beyond_1m` **0**, `iou_osm` 0.835.
- `iou_lidar_tolerant` 0.387 is waived (`--accept-iou`, reason in verify.json): src/audit.py classifies every DSM cell
  > 2.5 m above the DEM within 6 m of the outline that the model plan (+1 m) does not cover. The result is 277 tree
  (spread > 1.2 m, above the chimney, or a non-planar 3x3 m block), 4 shrub, 15 neighbour (1008) and **0 other**. The
  10 cells N of the house (u 117–123, v 239–243, z 11.6–14.3) are the evergreen hedge on the bank: a robust plane fits
  only 9–19 % of their returns (MAD 0.37–0.64 m), against 99 % on the S roof, and Street View from Fifth Ave shows only
  planting there.
- Raw-point check (src/ptcheck.py, down-casts at every return in the plan): **median |r| 0.028 m, p95 0.095 m, bias
  +0.012 m** over 1124 returns. Per part: S roof 0.027, N wing 0.031, entry 0.066, garage 0.016, chimney 0.070. 77
  tree returns > 1.5 m above the model. 72 returns > 1 m below it: N gable wall-face / hedge returns at v 237.4–237.8,
  chimney sides, the stoop and walk under the entry eaves, and the shed roof under the S block's N eave.

## For the facade pass

- **Floors** (estimate; no published drawings): garage / basement floor ~6.6 (driveway apron), main floor ~9.1 (front
  stoop and stairs from the SE walk), upper floor ~11.8, eaves 14.13–14.18. Under the entry gable's low eaves
  (11.35) the arched door is ~2.2 m high.
- **E front (Devonshire Rd)**, left to right (S → N): the S block gable (painted brick, one shuttered double-hung window
  upstairs under the apex, a wider window on the main floor), then the entry gable (arched door, black half-round
  awning, small window over it), then the garage projection (white panel garage door at the apron, a shuttered window
  above it, the shed roof) and the N wing's E wall (siding, a shuttered upstairs window). Shutters are black and
  window trim white.
- **N (Fifth Ave)**: the N wing gable in white lap siding, one centred attic window (shutters) and windows below that
  the hedge hides; the garage projection's N side shows to the left (E).
- **W / S**: not seen up close (trees and the neighbour). Use plain painted walls with windows on the same module.
- **Material uncertainty**: the brief says brick. The E front reads as smooth white-painted masonry (2023) and the N
  gable as lap siding (2026). Check whether the S block is painted brick and the N wing / garage upper storey siding,
  and split `MAT_PaintedMasonry` / `MAT_SidingWhite` per face accordingly.
- **Roof elements**: chimney top cap (no flue visible); a white roof vent and a small skylight-like square on the N
  wing's E slope in the top-down imagery (both small). No dormers.
- **Uncertainties**: the shed roof's N end (v 236–237.5) is under a tree crown, so its extent comes from the min-z map
  (roof returns to v 237.0, grade-level returns from v 237.5). The W face (chimney width and the step between the N
  wing W wall at u 118.04 and the S block W gable at 118.40) comes from the lidar only. The ground-floor height is
  estimated.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr–May 2024, QL1), via ref.json.
- Google Street View (Sep 2023, Devonshire Rd; Sep 2026, Fifth Ave) and Google Maps 3D / satellite top-down, used as
  reference only (not saved or traced).

## Scripts (src/)

- `massing.py`: builds `DEVONSHIRE_1004_MASSING`, runs the lidar check and saves (re-runnable).
- `edges.py`: robust roof-plane fits + edge percentiles in grid G. `grid.py`: z maps (p90/min/max/spread/n).
- `ptcheck.py` (Blender): raw-point roof residuals per part. `audit.py`: classifies the lidar-only cells (`_audit.json`).
- `_pts.npy`: the lidar points from ref.json.

## Facades (src/facades.py, facade pass 2026-12-10)

`src/facades.py` re-runs `massing.py` (no verify / save) and rebuilds every other child collection of
`DEVONSHIRE_1004`: `_FACADE_E/N/S/W`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL` and `_SIGN_DETAIL`. It then adds box UVs
(1 unit = 1 m), runs the lidar check and saves. Backups: `src/massing_prefacades.py.bak` (massing unchanged since) and
`src/_pre_facades.blend.bak`. The massing is untouched (120 tris, 9 objects) and stays the shadow / collider source.
- Every wall gets a skin 0.10 m proud of its massing face (0.18 m on the N face, flush with the N wing's gable
  triangle at the rake v 237.70). Openings are recessed back to the glass at 0.03 m.
- **4205 triangles** (4039 before the review fixes), 35 objects, 7 materials: `MAT_PaintedMasonry`, `MAT_SidingWhite`, `MAT_RoofShingle` (massing),
  `MAT_TrimWhite`, `MAT_Glass`, `MAT_MullionDark` (shared names / values), and the new `MAT_DoorSeafoam`
  (0.55/0.70/0.64, the pale sea-green front door).
- Window frames, shutters, lap-siding lines, trellises, downspouts, gutters, rake boards, cornice returns, the awning,
  quoins, railing and mailbox are `cm_collide = 0` detail. `hero.mjs stats`: ok; shadow 120 tris, collider 2390.

**Method.** Each Street View frame was solved as a pinhole camera (heading, pitch, focal, eye height, pano xy within
~1 m) on lidar-measured massing points: eave corners, apexes, wall edges. Residuals were 2-12 px. Every feature is a
pixel ray cast onto its wall plane, so positions are good to about ±0.1 m. The panos' own headings were 3° off.

**Street View (reference only)**:
- A: pano 40.4471391,-79.9438335 (local 141.38, 237.53), Sep 2023, straight in front of the house. A wide shot plus
  zooms at heading 268 and 252.
- B: pano 40.447044,-79.9438304 (141.64, 226.97), Sep 2023, heading 288, plus a 15° zoom. The SE oblique; the plaque
  reads "1004".
- C: pano 40.4472394,-79.9438363 (141.14, 248.67), Sep 2023, heading 232. The NE corner.
- D: pano 40.4472982,-79.9440837 (120.15, 255.2), Sep 2026, Fifth Ave, heading 180. The N gable.
- E: pano 40.4469499,-79.9438281 (141.83, 216.52), Sep 2023, heading 300. The S side.
- The matching renders are `renders/fac_*_wb.png`, with cameras in `renders/_views.txt`. Bay positions, window and
  door heights, the brick/siding split, the stoop, the awning and the garage door all match the photos.

**Material split** (resolves the massing pass's open question):
- `MAT_PaintedMasonry` (white-painted brick, with brick texture visible in A/B) covers the S block on all its sides,
  the entry gable, the garage projection's base up to **8.62**, and the chimney.
- `MAT_SidingWhite` (lap siding, 0.21 m exposure, drawn as shadow lines) covers:
  - the garage projection's upper storey on the E face, above 8.62;
  - the N wing's E wall above the shed roof;
  - the whole N face, above a painted base that ends at **8.25**;
  - the N wing's W wall.
- The siding has white corner boards and a water-table board at the base line.

**Floors**: the main floor is **8.90**, which is the door sill and stoop top (A: stoop 8.96, rail top 9.82). The
garage floor is the apron, at 6.5. Ground-floor window heads are at 10.9-11.0, and 2nd-floor windows at 12.3-13.8.

**E front (Devonshire Rd)**:
- **S block gable (u 127.00 skin)**:
  - 2nd floor: 2-light window at v 227.43-228.77, z 12.38-13.68.
  - Ground floor: 3-light window at v 226.86-229.30, z 9.80-10.98.
  - Both windows have 0.40 m black shutters and painted sills.
  - Louvred vent at the apex: 0.28 x 0.52 m, z 15.40-15.92.
  - The S block face above the entry roof is skinned up to the soffit.
  - A white downspout runs down the inner corner at v 230.09.
- **Entry gable (u 128.95 skin)**:
  - Arched door at v 232.20-233.05, from the sill at 8.90 to a crown at 10.95. The leaf is sea-green, with a 0.07 m
    painted intrados and spandrels.
  - Seven courses of black alternating quoins (0.44 / 0.30 m) on both sides of the door.
  - **Black dome awning** at v 231.54-233.46, valance at 10.83-10.95, crown 12.0, projecting 0.72 m. It is a
    double-sided quarter-ellipsoid.
  - Small single window at v 230.95-231.40, z 10.18-10.82.
  - **`SIGN_1`**, text `1004`: oval plaque (box panel, `MAT_TrimWhite`, the cream field) at v 230.45-230.75, z 10.39-10.62.
  - Black mailbox at v 231.43-231.61.
  - The entry's S side wall carries a dark diamond trellis (u 128.05-128.45, z 9.3-11.0).
- **Garage projection E face (u 127.40 skin)**:
  - White sectional garage door at v 234.50-236.85, from the apron (6.5) to 8.46. It has 4x4 raised panels and a
    white head casing.
  - Shuttered 3-light window at v 234.95-236.62, z 9.85-11.03.
  - A downspout runs in the corner by the door.
- **N wing E wall above the shed (u 125.22)**: shuttered 2-light window at v 235.05-236.35, z 12.68-13.80.
- **S block N wall above the shed (v 234.27)**: 2-light window, no shutters, 0.76 m wide, centred u 126.0, z 12.62-13.85
  (review defect 1: scaled in the C zoom on the garage projection's 3-light window).

**Stoop** (A, C):
- White-painted, at u 128.95-130.10, v 231.50-233.75, top 8.90.
- Four 0.178 m risers fall S to the walk (8.19).
- Black iron railing: posts, top and bottom rails, and pickets at 0.12 m, on the E and N edges and down the stair.

**N face (Fifth Ave, v 237.70)**:
- Centred 2-light attic window at u 121.19-122.23, z 12.33-13.66, with shutters (D).
- 3-light window at u 124.19-126.08, z 9.39-10.90, with shutters (C and D).
- Triangular louvred vent at the apex.
- Cornice returns at both eave corners.
- **ASSUMED**: a 3-light window, 1.60 m wide, E jamb at u 121.40 (centred u 120.60), with shutters. Only its E jamb
  shows in D; the C zoom shows shutter / three lights / shutter (review defect 3). The rest is hidden by the arborvitae.

**S face (v 226.15)**:
- Two shuttered 2-light 2nd-floor windows, 0.85 m wide, centred u 121.43 and 123.98, z 12.45-13.80 (E).
- Dark trellis at u 122.42-123.13, z 9.46-11.03.
- White downspout at the SE corner.
- No ground-floor openings: E shows plain wall at u ~120.9-122.4 between the fence and the shrubs.

**W side (never seen, ASSUMED)**:
- S block gable: a 2-light window on each floor, with shutters, and a gable vent.
- N wing: a white half-glazed back door at v 232.78-233.62 (sill 8.90). It has a painted stoop with four 0.172 m
  risers falling W.
- N wing windows: a 2-light ground window at v 235.2-236.4 and a 2nd-floor window at v 234.45-235.35.
- Chimney: a corbel course and a cap. Body top 16.89, cap top 16.93; the lidar returns are 16.87-16.92 (review defect 7).

**Roofs**:
- White fascias with K-gutters:
  - S block: the S eave, and the N eave E of the N wing.
  - N wing: the E and W eaves.
  - Entry: both eaves.
  - Garage: the shed's front eave.
- White rake boards on the E/W gables of the S block, the N gable and the entry gable.
- A white board caps the shed's N end, covering the N skin's top.
- Boxed cornice returns at the gable eave corners.
- Roof fixtures from the top-down imagery (review defect 2): a small white vent on the N wing's E slope at
  (122.2, 233.6); a flush skylight, 0.75 m square at (122.62, 232.72), just N of the valley (white curb, glass 0.03 m
  above the shingles); a white box vent 0.60 x 0.50 x 0.22 m on the S block's S slope under the ridge at u 122.0-122.6,
  v 229.5-230.0 (5 lidar returns 0.15-0.24 m above the plane).

**Lidar check after the facades** (`hero.mjs verify --accept-iou`, ok):
- `roof_residual_median_abs` 0.147, `roof_residual_p95_abs` 0.333, `roof_bias_median` −0.147. These are unchanged
  from the massing pass.
- `iou_lidar_tolerant` **0.401** (was 0.387), still waived for trees and hedge.
- `cells_model_only_beyond_1m` **0**, `model_max_z` 16.99.
- `iou_osm` fell from 0.835 to 0.774. The stoop, awning and eaves now stand > 2 m over the DEM outside the (too
  small) OSM outline. This metric is not a gate.

**Open points for review**:
- The W side layout is assumed.
- The second N window is assumed.
- The plaque panel is dark with the runtime's default light lettering. The real plaque has a dark rim, a cream field
  and dark numerals. A `data/signs.json` style (shared file, integrate step) could invert it.

## Massing re-check (2026-12-11 relaunch)

The massing from the earlier run was reused; it was not rebuilt. The blend already has the review fixes (chimney S face
v 231.14, body top 16.89). `hero.mjs verify --accept-iou` (same waiver) gives roof median 0.147, p95 0.333,
model-only cells 0, model_max_z 16.93, iou_lidar_tolerant 0.401 (waived: trees and hedge, see above).
`hero.mjs stats` is ok: 4205 tris, 35 objects, 7 materials, SHADOW 120, COLLIDER 2390.

## Facades re-check (2026-12-11 relaunch)

The facades from the earlier run were kept. `src/facades.py` already had every REVIEW.md fix: the N-wall window
(defect 1), the roof fixtures (2), the 3-light N window (3), the light plaque (4), the trellis laths 0.01 m off their
walls (5, with the chimney S face at v 231.14 in massing.py), the smooth-shaded awning dome with its inner shell 6 mm
inside (6) and the cap at 16.93 (7). The stale values in the Facades section above have been updated to match.
- The script was re-run headless on the blend (backup in the session scratchpad) and rebuilt it identically: 4205 tris,
  35 objects, 7 materials, the same lidar numbers. So the blend matches the script.
- `hero.mjs verify --accept-iou` (same waiver): ok, `gate_missed` []. Roof median 0.147, p95 0.333, bias -0.147;
  iou_lidar_tolerant 0.4014 (waived), iou_lidar 0.293, iou_osm 0.774; model-only cells 0, lidar-only 249;
  model_max_z 16.93. No regression.
- `hero.mjs stats`: ok. 4205 / 60k tris, SHADOW 120 / 3000, COLLIDER 2390 / 16000, glass naming and signs ok.
- New WORKBENCH renders, from the same Street View cameras as before (`renders/_views.txt`), are
  `renders/fac2_A_front_wb.png`, `fac2_B_entry_wb.png`, `fac2_C_ne_wb.png`, `fac2_D_north_wb.png` and the roof view
  `fac2_roof_top.png`. Bays, the entry, the garage tiers and the N gable all still match the A / B / C / D measurements.
  The fixes all show correctly.
- Still assumed: the W side layout and the second N ground window. Record both in the manifest note.
- The plaque needs a dark-lettering `data/signs.json` style at the integrate step, because that is a shared file.
