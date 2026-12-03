# Scobell House: massing notes (for the facade pass)

OSM way/27591482 (5120 Margaret Morrison St, `building=dormitory`, `building:levels=3`, GNIS 2103471). Collection
`SCOBELL_HOUSE`, massing in `SCOBELL_HOUSE_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/scobell_house.blend --python blender/reference/scobell_house/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were made fresh
with `hero.mjs ref` / `hero.mjs blend` at the start of this pass.

## Facts

- CMU Housing: first-year residence, part of the **WHeSco** community with Welch and Henderson Houses. 88
  residents in traditional singles and doubles, 3 RAs. Floor plans list **Ground, First, Second and Third**
  floors (four levels; OSM's `building:levels=3` counts the floors above the ground floor). TV lounge, shared
  kitchen, laundry, recreation space, central air (so no window AC boxes expected).
- No architect or construction year in the published CMU pages. Henderson (same community, same orientation,
  same narrow gabled-bar type) is a Hornbostel-era Carnegie Tech dorm; Scobell likely belongs to the same group,
  but that is not confirmed. A search summary mentions a 1999 full renovation; the CMU page itself does not.
- Sources (published, for the manifest):
  - https://www.cmu.edu/housing/our-communities/residences/scobell.html (floors, capacity, room types, amenities)
- **Neighbours:** Welch House 9-10 m south-east (parallel bar, across a paved court / Skibo Dr service lane);
  Boss House 10 m east of the E gable (its long axis perpendicular); Henderson beyond Welch. **North:** a lawn
  with large trees, a curved path, steps and a small pond running up to Margaret Morrison St. **West:** the Skibo
  Dr footpath runs down past the W gable; the ground falls away west of it (DEM 26-28 on the bank).

## Google Maps 3D survey (two short render-lock bursts, viewed only)

The 3D tiles loaded very slowly (several navigations hung the tab for > 1 min), so the survey is partial:
top-down, heading 0 (S face, oblique), heading 180 (N face, mostly behind the big tree), heading 75 (along the
bar from the W, showing the W gable and S slope). Headings 45/135/225/315 and Street View were not taken. The
facade pass should do Street View from the Skibo Dr path (W gable + fire escape), the court between Scobell
and Welch (S face, entrances) and the N lawn path (N face, the object at the E end).

- **Walls:** light buff-grey masonry on all four sides in the 3D mesh (not red brick like Boss): ashlar stone or
  stucco, decide from Street View. Massing material `MAT_Stone` (0.62, 0.59, 0.53).
- **Long faces:** about **4 rows of punched windows** (a low Ground-floor row plus three), in pairs. The S face reads
  as three sections (W, centre, E) split by two vertical lines (downspouts, pilaster strips or slight
  projections, < 0.15 m in the lidar), with larger windows in the centre section (stair / lounge). The N face
  shows the same vertical splits.
- **Gables (W and E):** plain light masonry, a window column per floor, plus the gable triangle. The W gable
  carries a **steel fire escape** (below).
- **Roof:** one broad grey **asphalt-shingle** gable (`MAT_RoofShingle`), no dormers or chimneys. On the S slope just
  below the ridge: two small white vent boxes and one flush glazed hatch / skylight (lidar positions below).

## Frame

Grid G: TH = +28.96 deg (CCW from east).
- u = x cos + y sin runs **along** the bar (ENE). Larger u is east.
- v = -x sin + y cos runs **across** it. Larger v is north (NNW, the lawn side).
- Inverse: x = u cos - v sin, y = u sin + v cos.

At 28.96 deg the free 3D plane fits of both roof slopes have dz/du = -0.0002 (at 29.1 they had -0.001 / +0.0014),
so the ridge, both eaves and both wall faces are parallel to u.

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Walls` | u 221.75..257.10, v -602.05..-592.15 (35.35 x 9.90 m) | ground-1 (23.64) → roof underside +0.05 (34.92 N / 34.94 S at the long walls, 37.90 under the ridge) | `src/walls.py`, wall-face returns z 26.5-34.6 under the eaves: N v -592.3..-592.1 peak (595 returns) → -592.15; S -602.2..-601.9 (601) → -602.05; W u 221.5-221.9 (fire-escape returns at 220.3-221.5 excluded) → 221.75; E 256.9-257.2 → 257.10. One pentagonal prism: the gable walls run up to the roof underside, so the gable triangles are wall, not roof. |
| `M_Roof_S`, `M_Roof_N` | eaves v -603.06 (S) / -591.15 (N), rakes u 220.85 / 258.02; ridge v -597.10 | top: eave 35.17 (S) / 35.14 (N), ridge 38.13; slab 0.28 thick (vertical) | `src/roofplanes.py`: planes on raw points (N-eave crown excluded, 0.25 m trim): N -0.5018 (26.6 deg, rms 0.031, 3525 pts), S +0.4969 (26.4 deg, rms 0.036, 2896 pts), meeting at v -597.10, z 38.16. Raw ridge p50 38.04 / p95 38.12; ridge p95 per 4 m along u 38.08-38.12 (level). Eave extremes (`fit.py edge u`): N -591.09..-591.32 where no crown hangs over, S -602.93..-603.26; rakes W 220.75-220.96, E 257.78-258.07. Eaves are symmetric about the ridge. **Overhangs:** 1.00 m (N), 1.01 m (S), 0.90 m (W rake), 0.92 m (E rake). Closed slabs: shingle top, `MAT_Soffit` underside, fascia and rake ends. |

The OSM outline (u 220.9..257.9, v -601.85..-590.3) traces the roof edge, not the walls.

**Grade** (DEM, `src/demgrid.py`): nearly flat, falling gently to the north.
- S wall: 25.4-25.7. N wall: 24.6-24.8. W gable: 24.9 (N) to 25.5 (S). E gable: 24.8 (N) to 25.3 (S).
- The bank west of the Skibo Dr path rises to 26-28 within 8-12 m of the W gable.
- Wall height to the eave: about 10.4 m (N) and 9.6 m (S).

**Floor levels (estimate, for the facade pass to check against the window rows).** The fire-escape landings
on the W gable are at z **26.9, 29.8 and 32.7**, a regular 2.9 m step; take them as the exit-door floor levels of
the First, Second and Third floors. The Ground floor is then about 24.0, roughly 0.6-1.6 m below grade: a
half-sunk storey with short windows, matching the low fourth window row in Google 3D. The Third floor ceiling
(about 35.3) meets the eave line, so the top window row sits just under the soffit.

Key world points (x, y):

| Point | x, y |
|---|---|
| Wall corners NW / NE / SE / SW | 480.74, -410.74 / 511.67, -393.62 / 516.46, -402.28 / 485.53, -419.40 |
| Roof corners NW / SE | 479.47, -410.30 / 517.76, -402.72 |
| Ridge ends W / E | 482.35, -415.50 / 514.87, -397.50 |
| N wall centre (lawn) / S wall centre (court) | 496.21, -402.17 / 501.00, -410.84 |
| W gable centre / E gable centre | 483.14, -415.07 / 514.07, -397.95 |
| Building centre | 498.61, -406.51 |
| Fire escape (W gable, landing centre) | 482.82, -416.15 |
| Object at the N wall's E end | 508.02, -393.64 |
| Roof vent 1 / vent 2 / glazed hatch (S slope) | 491.03, -411.78 / 495.88, -409.27 / 498.93, -407.47 |

## Details for the facade pass (lidar-measured, not in the massing)

- **W-gable fire escape** (steel, open): landings at z 26.9 / 29.8 / 32.7, u 220.4..221.5 (0.25-1.35 m out from the
  wall), v -596.3..-597.9 (1.6 m wide, about on the ridge line); stair flights alongside at v -598.0..-599.6
  (points rising 28.3 → 32.3). Model as detail (`SCOBELL_HOUSE_FIRE_ESCAPE_DETAIL`, `cm_collide = 0`, or let the
  landings collide). Its lowest flight probably reaches grade on the S side.
- **Roof vents** (`src/roofbumps.py`, points > 0.2 m above the planes), all on the S slope just below the ridge:
  - vent 1: u 229.9..230.6, v -598.6..-597.5, top 38.6 (about 1.0 m above the slope);
  - vent 2: u 234.9..236.5, v -598.6..-597.8, top 38.5 (about 1.0 m; 1.5 m long, maybe two boxes);
  - glazed hatch / skylight: u 239.0..239.6, v -598.3..-597.9, only 0.2 m proud.
  Google 3D shows them as two white boxes and one greenish glass panel.
- **Object against the N wall at the E end**: u 252.1..255.7, v -592.1..-588.8, z 26.2-27.4 (2.7 m over grade
  24.6). Domed (highest at u 253.4, falling to all sides), rms 0.37 m to a plane: either a shrub mass or a small
  gabled entrance canopy with its ridge perpendicular to the wall. Not modelled; check Street View. If it is a
  canopy, the N-side entrance is under it (u ~253.9).

## Not modelled (lidar-checked)

- **Tree crowns over the N lawn**: one big crown at u 235-247, v -583..-590.5, tops to 43.0, hanging over the N
  eave at u 236-247 (raw points to 39.3 over the eave line); a lower crown at u 243-250, v -585..-588.5, z 29.8-31.8;
  more crowns at u 249-258 north of the E end (z 34-37). Spread p90-p10 up to 8 m per cell.
- Low returns 5 m E of the E gable (u 262-263.5, v -592..-595, z 26.3-26.9, 1.5 m over grade): fence or shrubs.
- The bank W of the Skibo Dr path (u 208-211, v -601.5..-605.5, z 29-31, 1-3 m over the DEM): shrubs.
- One DSM cell S of the S wall (u 243.1, v -607.7, DSM 28.1, no raw points): interpolation artefact.
- Nothing in the lidar south of the S eave (the court toward Welch is open).

## Lidar check (hero.py verify)

```
iou_lidar_tolerant 0.8447 (gate 0.95: MISSED, waiver needed)    roof_residual_median_abs 0.199 (target 0.15: missed)
roof_residual_p95_abs 0.325                                       roof_bias_median -0.194
cells_lidar_only_beyond_1m 98                                     cells_model_only_beyond_1m 0
model_max_z 38.13 vs dsm_max_in_footprint 39.28 (tree crown over the N eave)
cells_compared 86        triangles 40 (shadow 38, collider 38)
```

**IoU.** Scobell is small (86 compared cells), so the N-lawn crowns weigh heavily. `src/iou_cells.py -v`
(approximation, 97 of the 98 cells) classes the lidar-only cells:
- **78 TREE**: raw-point spread p90-p10 > 1 m, all in the N-lawn crowns (u 235-258, v -584..-590).
- **19 FLAT**: 13 are cells under those same crowns with 0-8 raw points (crown tops or interpolated DSM; the
  "flat" 30.1-31.8 cells at u 245-249 are the lower crown, too sparse for the spread test). One is the N-wall object
  at u 253.3, v -589.3 (2.5 m over grade). One is the empty-cell artefact S of the S wall. The rest are sparse cells
  at the crown edges (u 256-258, v -584.6..-585.5).

None is Scobell House structure. The model has no model-only cells.

Suggested `--accept-iou` reason: "lidar-only cells are the tree crowns on the north lawn (78 rough cells plus
19 sparse/interpolated cells under and around them, src/iou_cells.py), one 2.5 m object against the north wall
and one empty DSM cell; the building has only 86 compared cells; 0 model-only cells".

**The roof median 0.199 is the DSM's max-of-cell bias on 26.5 deg slopes, not a geometry error.**
`src/dsmcheck.py` shows, on 324 slope cells (ridge band and the N-eave crown excluded):
- The DSM equals the maximum of the raw points in the centred 1 m cell (median difference 0.000).
- That maximum sits +0.288 above the model planes. On a 0.50 slope, the upslope corner of a cell rotated
  28.96 deg is about 0.34 m above its centre.
- The DSM sits +0.289 above the model.

The planes fit the raw points to rms 0.03-0.04 m. As on Boss, Henderson, Newell-Simon and Tepper, the roof stays
on the points and is not lifted to chase the DSM.

## Helper scripts (`src/`, run from `blender/reference/scobell_house` with `uv run --project ../../../pipeline python ...`)

- `fit.py edge|level ...`: edge extremes and level percentiles on raw points in G (TH 28.96, env `TH`).
- `zgrid.py u0 u1 v0 v1 step [TH] [max|p50|min|n]`, `demgrid.py ... [dem|dsm]` (TH from env, default 28.96).
- `walls.py`: wall-face return histograms for the four walls.
- `roofplanes.py`: the slope-plane / ridge fit (3D fits give the TH check).
- `roofbumps.py`: vents and hatch above the roof planes.
- `dsmcheck.py`, `iou_cells.py [-v]`: the two verify explanations above.
- `_pts.npy`: the ref.json points as an array (regenerated from ref.json; not source).

## Integration note (from the workflow)

After integration run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero scobell_house --fix`,
then `uv run python build_landscape.py` in `pipeline/`, re-check, and commit the tree fix. Expect clashes with
the big N-lawn crown, whose canopy hangs over the N eave at u 236-247 (world about 490-500, -398..-403); its crown
centre is at about u 240, v -586.5 (world 494.0, -397.0), 5-6 m north of the wall (trunk not measured), so a crown
shrink is more likely than a removal.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/scobell_house.blend --python blender/reference/scobell_house/src/facades.py`. It
re-execs massing.py without saving and rebuilds these collections:
- `SCOBELL_HOUSE_FACADE_{N,S,E,W}`, `SCOBELL_HOUSE_ROOFS`
- `SCOBELL_HOUSE_TRIM_DETAIL` and `SCOBELL_HOUSE_FIRE_ESCAPE_DETAIL` (every detail object has `cm_collide = 0`)
- `SIGN_1`, in `FACADE_S`

It then adds box UVs, runs the lidar check and saves. Every wall gets a skin proud of its massing face with recessed
openings: fieldstone 0.10 m, brick 0.06 m, glass plane 0.03 m. All of it sits under the 0.9-1.0 m eaves, so the
footprint the lidar sees doesn't change.

**Massing change:** `M_Walls` now uses `MAT_BuffBrick` (0.80, 0.72, 0.56, the same name and colour as Baker) in
place of `MAT_Stone`. The geometry is unchanged. Street View shows that the light masonry is buff brick, not stone or
stucco.

### Evidence (viewed only, nothing saved)

- **Street View, Sep 2022** (one Chrome burst inside the render lock):
  - Pano A in the court, about 2.7 m S of the S wall (world 500.2, -414.4): headings 300, 331 (tilted up), 340 and 20.
  - Pano B at the court's E end (518.4, -405.6): headings 230, 262 and 320.
  - Pano C on the Skibo Dr path W of the W gable (474.4, -415.0): heading 75, plus a zoom on the gable.
- **No outdoor coverage on the N side.** The pano requests there snap to an indoor "Scobell House" sphere (a lounge).
- **Google 3D:** the obliques at headings 331 and 45 landed on Donner House and Gesling Stadium instead (the tiles are
  unreliable here, as in the massing pass), so they are not used.

### What was modelled

- **Walls:** buff / tan brick over a rubble fieldstone base (`MAT_Fieldstone`, shared with Henderson and Boss). The
  base has a cast-stone water table at 26.60-26.80, the First-floor line. In the W-gable view the First-floor door sits
  right on it. Brick quoin strips (0.55 m) run up every corner.
- **Window rows (sill-head):**
  - Ground 26.45 head, sill at grade + 0.12. These sit low in the stone, almost at the walk, as in Street View. A
    window is left out where less than 0.4 m remains above grade.
  - First 27.75-29.30, Second 30.65-32.20, Third 33.55-35.00 (tight under the 35.37 soffit).
  - Each window is a double-hung sash in `MAT_WindowFrameGreen` with `MAT_GlassDark` glass and a cast-stone sill.
- **S face (court), seen.** Columns, symmetric about u 239.43:
  - End pairs at u 223.16 + 224.56 and 254.30 + 255.70.
  - Singles at 228.36, 231.46 and 234.56, mirrored at 244.30, 247.40 and 250.50.
  - The centre bay: 2.3 m green multi-pane lounge windows on the First and Second floors (27.55-29.55, 30.45-32.45;
    transom at 70 % with small upper lights) and a 1.5 m window on the Third. Small square windows (0.55 m) at
    u 239.43 ± 2.3 on all three floors, inside outlined brick panels.
  - **The lidar places the centre bay:** the S wall returns have a 2 m gap at u 238.5-240.5 on both upper rows, so
    the bay is centred on the building. The pano GPS alone put it about 1.3 m further west.
  - Downspouts at u 226.30, 233.40, 245.45 and 252.55, with goosenecks to dark gutters on both eaves.
  - `SIGN_1` on the brick just over the water table under the SE pair's E window (u 255.7, z 26.95-27.27), yellow
    panel: "ALL DRIVERS / TURN OFF ENGINES / BUILDING AIR INTAKE / LOCATED NEARBY". The text is dark on yellow in
    reality. If the default sign style draws light text, add a style in `data/signs.json` at integrate (a shared file
    the lane may not edit).
- **W gable, seen:**
  - A window column at v -594.6 (ground, First, Second, Third) and one Third-floor window at v -599.6 (S of the
    centre, behind the stairs).
  - Glazed doors (solid lower panel) at v -597.1 on the First, Second and Third floors, opening onto the landings.
  - A ground window in the stone under the landing.
  - A brick band at the eave line, and a fan-shaped louvred vent with a cast-stone arch ring under the apex
    (z 36.35, r 0.78).
- **Fire escape** (`F_FireEscape`, dark green steel = `MAT_WindowFrameGreen`, 918 tris, no collision):
  - Door landings at 26.9 / 29.8 / 32.7, u 220.35-221.67, v -598.0..-596.25 (lidar u 220.4-221.5, v -596.3..-597.9).
  - Mid-level platforms at the S end (v -600.65..-600.0) at 28.35 / 31.25.
  - Switchback flights: the outer half descends S to the mid platform, the inner half comes back N to the landing
    below. This matches the lidar flight returns at v -598..-599.6 and the Street View zig-zag.
  - The last flight runs from the First landing to grade at v -600.6.
  - Rails on the landings, the platforms and the outer flights, with brackets under the landings.
- **Roof:**
  - A ridge cap and dark gutters on both eaves.
  - Two white vent boxes with caps at the lidar positions (tops 38.60 / 38.50).
  - The glazed hatch (u 239.0-239.6): a white curb with a dark glass top 0.18 m over the slope.

### Assumed (not seen; the review should check if imagery turns up)

- **N face:** the S column module (end pairs, singles, quoins, downspouts), but no lounge bay. The centre has two
  singles at u 238.10 / 240.75. Trees hide the face in every 3D view, and there is no outdoor Street View.
- **N entrance:** a glazed door at grade (about 24.85) at u 253.9, under a white flat hood at about 27.1-27.3 on two
  brackets. **This is an assumption.** The lidar object there (u 252.1-255.7, out to v -588.8) is a single surface
  (0.1-0.3 m spread per cell) falling from 27.3 at the wall to 26.3 at 3 m out. That fits a hood / canopy or a block
  of clipped shrubs equally well. No entrance shows on the S face or the W gable, so the N side (lawn) or the E gable
  is where the main door must be. Only the 1.3 m hood is modelled; the rest of the object is left as planting.
- **E gable:** like the W gable without the fire escape. Window columns at v -594.6 / -599.6 on the ground through
  Third floors, plus the apex vent. It is unseen: Boss House stands 10 m E, and the court pano only shows the corner.

### Check

- Renders (EEVEE, in the render lock) in `renders/`, at the three pano spots with the eye 1.6 m over the DEM:
  - `f_s_court_w.png`, `f_s_court_e.png`, `f_s_centre_up.png`: pano A.
  - `f_s_east_end.png`, `f_se_corner.png`: pano B.
  - `f_w_gable.png`: pano C.
- These match the panos in:
  - the bay rhythm and the centre bay,
  - the stone base and water table,
  - the sign position,
  - the fire-escape switchbacks and the door / landing levels.
- Pano C's DEM grade is 24.25, lower than the path, so that render sits a little low.
- **`hero.mjs verify`** (no regression):
  - `iou_lidar_tolerant` 0.8479, up from 0.8447. The gate is still missed for the tree crowns, so the waiver above
    stands.
  - `iou_lidar` 0.7211; `iou_osm` 0.8295.
  - `roof_residual_median_abs` 0.199 (the DSM slope bias, unchanged); `p95` 0.325; `roof_bias_median` -0.194.
  - `cells_lidar_only_beyond_1m` 96, down from 98; `cells_model_only_beyond_1m` 0.
  - `model_max_z` 38.62 (the vent caps) vs DSM 39.28 (the crown over the N eave).
- **`hero.mjs stats`:** ok.
  - 6758 triangles; 10 materials (9 visual + `MAT_SignYellow` on the sign).
  - SHADOW 38 tris; COLLIDER 4716 tris (render-minus-relief).
  - Glass naming and the sign check are ok.
