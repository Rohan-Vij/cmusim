# 1033 Devonshire Road (OSM way/544174651), `devonshire_1033`: massing notes

CMU-owned detached house, 1939, red brick Colonial Revival, ~166 m2 footprint (OSM). OSM tags: building=detached,
building:levels=2, roof:levels=1. Street front faces west onto Devonshire Rd; 1021 Devonshire is the next house north
(way/544174666), the WQED / Fifth Ave side is south.

Massing: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Probes: `src/probe.py` (writes
`src/_pts.npy`), `src/grid.py` (height grids in G: `python src/grid.py 0.9 0.5 max|min|med|rng|n u0 u1 v0 v1`),
`src/fit.py` (plane fits and edges), `src/ends.py` (gable-end bins), `src/stacks.py` (chimneys, dormer, canopy),
`src/audit.py` / `src/audit_above.py` (Blender, read-only: lidar-only cell classes, raw-point roof check, where the
model sits above returns).

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. Ground around the house 9.41..10.21 (DEM ring 1.5 m out): 9.6 at the
  W front, 9.75-9.9 at the E side. `Z_BASE` 9.11 (0.3 m below the lowest ring ground).
- Grid G = world rotated +0.9 deg CCW (the OSM outline's long edges): `u = x cos + y sin`, `v = -x sin + y cos`;
  `x = u cos - v sin`, `y = u sin + v cos`. +u = east (rear), -u = the street front, +v = north. Near the house
  u ~ x + 2.2, v ~ y - 2.6. All tables below are in G.
- OSM outline is off: the main block ~0.5 m east, and the rear part ~2.5 m north of where the lidar puts the wing
  (OSM rear part y 141.3..149.8; lidar wing v 136.75..144.25 = world y ~139.4..146.9, with the lean-to S of it).
  The model follows the lidar.

## Measured (USGS 3DEP 2024 lidar, 24,838 returns in ref.json)

| Part | Plane / edge | Returns, fit |
|---|---|---|
| main W slope | z = -120.533 + 0.8339 u (39.8 deg) | 371, med abs res 0.029 |
| main E slope | z = 154.360 - 0.8145 u (39.2 deg); S of the cross gable 156.469 - 0.8266 u agrees | 150 / 60, 0.024 / 0.029 |
| main ridge | u 166.77, z 18.53 (ridge along v) | |
| main eaves | W u 162.22 (z 14.74), E u 171.25 (z 14.88) | on-plane bins |
| main gable rakes | S v 133.15, N v 145.45 | on-plane bins (ends.py) |
| N gable wall | v 145.38 (22 returns at v 145.3-145.5, z 11.3-14.4) -> rakes ~flush (0.07 m) | |
| rear cross gable | S slope z = -35.501 + 0.3903 v, N slope z = 76.235 - 0.4169 v (21-23 deg); ridge v 138.43 z 18.53, level along u | 62 / 93, 0.022 / 0.013 |
| cross gable edges | eaves v 135.3 (z 17.31) / 141.1 (z 17.41); E face/rake u 171.1-171.2 | |
| wing | S slope z = -98.447 + 0.8148 v, N slope z = 131.235 - 0.8199 v (39 deg); ridge v 140.50 z 16.03 | 81 / 257, 0.034 / 0.021 |
| wing edges | S eave v 136.75, N eave v 144.25 (both z 12.97), E rake u 178.0 | |
| SE lean-to | E part z = 48.576 - 0.2178 u + 0.0099 v (12 deg, falls E); S hip z = -1.518 - 0.0469 u + 0.1641 v (9 deg, falls S) | 145 / 77, 0.010 / 0.040 |
| lean-to edges | u 170.95 (main E wall) .. 175.7 (E eave, z 11.65); v 131.0 .. 137.05; S strip W to u 168.0 | |
| NE canopy | z = 55.240 - 0.2956 v (16.5 deg, falls N), u 170.9-172.45, v 142.3-146.05 | 56, 0.028 |
| S chimney | u 166.15-167.63, v 132.75-133.67, z p50 19.28, max 20.20 (pot) | 16 |
| N chimney | u 165.75-167.75, v 145.15-145.92, z p50 19.30, max 19.41; breast returns on the N wall v 145.72-145.91, z 11.6-13.8 | 20 + 12 |
| wing dormer | u 174.0-175.83, v 137.07-138.95, z max 15.43 | 40 |
| wing stack | u 171.74-172.40, v 137.98-138.72, z 14.95-15.05 | 9 |

## Objects (collection `DEVONSHIRE_1033_MASSING`, 24 meshes, 312 triangles)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| `M_Main_Walls` | u 162.50-170.95, v 133.22-145.38 | 9.11-14.54 | eave walls 0.30 m inside the measured eaves (no clean wall returns: front tree, shrubs); S wall mirrored from the N one (0.07 m inside the rake) |
| `M_Main_Roof` (+ `_Rake0W/E`, `_Rake1W/E`) | eaves u 162.22 / 171.25, rakes v 133.15 / 145.45 | 14.54-18.54 | `MAT_Slate`; boxed fascia 0.20 m (white); brick gable caps |
| `M_XGable_Walls` | u 168.26-170.95, v 135.50-140.90 | 14.39-17.11 | brick cheek walls of the rear cross gable (wall dormer) rising out of the main E slope; E face flush with the main E wall |
| `M_XGable_Roof` (+ `_Rake1S/N`) | v 135.30-141.10, u 166.77 (main ridge) - 171.20 | 17.11-18.53 | low-pitched gable, ridge level with the main ridge, `MAT_RoofShingleBrown` |
| `M_Wing_Walls` | u 172.30-177.75, v 137.05-143.95 | 9.11-12.76 | one-and-a-half-storey wing |
| `M_Wing_Roof` (+ `_Rake1S/N`) | u 172.30-178.00 | 12.76-16.04 | ridge v 140.50; E rake 0.25 m; brick W cap faces the recess |
| `M_Wing_WBay_Walls`, `_Recess`, `_Roof` | u 170.95-172.30, v 137.05-142.30 | to 16.04 | W bay of the wing, N wall stepped back to v 142.3 over the recessed NE entry (the lidar has no wing N slope there, only the canopy at 12.9-13.3) |
| `M_Dormer_WingS` | centre u 174.90, 1.80 wide, face v 137.05 | ridge 15.43 | 45 deg gable dormer on the wing's S slope (Google 3D: white, one window) |
| `M_LeanTo` | u 170.95-175.70, v 131.00-137.05 | 9.11-12.70 | one-storey SE addition, hipped S end (convex hull of the two planes), `MAT_RoofMembrane` (light grey in Google 3D) |
| `M_LeanTo_S` | u 168.00-171.05, v 131.00-133.32 | 9.11-12.48 | S strip of the same addition along the main S wall (S hip plane only) |
| `M_Chimney_S` | u 166.10-167.60, v 132.75-133.32 | to 19.45 | exterior end chimney, 0.47 m proud of the S gable (from the base) |
| `M_Chimney_N` | u 165.95-167.60, v 145.28-145.88 | to 19.40 | exterior end chimney on the N gable (breast returns confirm it runs down the wall) |
| `M_Stack_Wing` | u 171.70-172.45, v 138.00-138.75 | 13.60-15.05 | small stack / flue at the wing / cross-gable junction (uncertain, 9 returns) |
| `M_Canopy_NE` | u 170.95-172.45, v 142.30-146.05 | 11.85-13.18 | lean-to entry canopy over the recessed NE door, 0.22 m slab, brown top, white sides |

Materials (shared names): `MAT_BrickRed` (0.42, 0.18, 0.13), `MAT_Slate` (0.33, 0.35, 0.37) main roof,
`MAT_TrimWhite` (0.86, 0.85, 0.81) fascias/soffits/rakes/dormer face, `MAT_RoofShingleBrown` (0.36, 0.23, 0.18)
cross gable, wing, dormer and canopy roofs, `MAT_RoofMembrane` (0.82, 0.82, 0.80) lean-to.

## Elevations (Google Maps 3D obliques + top-down, Dec 2026 session; Street View Sep 2023: reference only)

- **Roofs.** Top-down and the S/SE/NE obliques: the main roof is dark grey (both slopes), the rear cross gable, the
  wing and the NE canopy are red-brown, the SE lean-to is light grey. Chimneys at both main gables, at the ridge line.
- **S gable (from the S oblique):** brick gable with the exterior chimney at its centre; the lean-to's S strip and a
  hedge / tree row in front of it.
- **E side (SE oblique):** the cross gable's brick E face above the wing ridge, the wing's brick E gable (window(s)),
  the white gable dormer on the wing's S slope, the light lean-to in front.
- **N side (NE oblique):** the wing's N slope, the NE canopy in the corner (red-brown), the N gable chimney.
- **W front:** completely hidden behind the big front-lawn tree in every Street View pano (Sep 2023, heading 40-110
  from 40.4462608,-79.9437319) and in the W-facing 3D views. No lidar evidence of a front porch / portico (all
  returns W of u 162.2 are tree). The facade pass should try other Street View dates or a N/S oblique pano for the
  door and window layout; a centred door with a small entry surround is the period default.

Floor estimates (not measured): ground floor ~10.1 (one or two steps above the W lawn at 9.6), 2nd floor ~12.9,
main eaves 14.74-14.88 (so 2nd-floor window heads sit just under the cornice), rear attic floor in the cross gable
~15.6 (cross-gable eaves 17.31-17.41), wing eaves 12.97 (one storey, attic room lit by the S dormer).

## Lidar check (`node scripts/hero.mjs verify devonshire_1033`, `hero/verify.json`)

- `roof_residual_median_abs` 0.129, `roof_residual_p95_abs` 0.213 (26 DSM cells; bias -0.124 = the 1 m max-surface
  DSM sitting on the ridges): targets met.
- `iou_lidar_tolerant` 0.5904 (target 0.97), `cells_lidar_only_beyond_1m` 169, `cells_model_only_beyond_1m` 1.
  `src/audit.py`: none of the 169 lidar-only cells is inside the OSM outline or under the model: 113 multi-return tree
  crowns, 29 crown tops > 6 m and 27 shrub / low-canopy cells (the big front-lawn tree W/NW, the S-side hedge and
  trees at v 127-132, the SE shrubs at u 173-177, v 128-131). The flat-ish 14.0-14.6 returns S of the main gable
  (u 158-166, v 127.5-132.5) extend W past the facade and read as trees in Google top-down / S oblique, so they are
  not a sun porch. The one model-only cell (world 173, 137 = G 175.13, 134.27) is the lean-to's E eave: 6 returns
  at 11.73-11.87 on its fitted plane, but only 2.19 m above the DEM, under the 2.5 m structure mask. Verified with
  `--accept-iou` and that reason.
- Raw-point roof check (1,853 returns over the model, `src/audit.py`): median |r| 0.030 m, p95 0.366 m, bias 0.000.
  41 returns lie > 0.3 m below the model top (`src/audit_above.py`): eave and rake edges (W eave S end, N rake, the
  cross-gable eaves, the lean-to / wing junction) and the N chimney cap edge.

## Uncertainties for the facade pass

- Front (W) elevation unseen: door, windows, any entry surround are unknown (tree). No dormers on the W slope
  (lidar: nothing above the W plane).
- Eave-wall positions are 0.30 m inside the measured fascia lines (no wall returns). The cross gable's E face is
  set flush with the main E wall.
- `M_Stack_Wing` may be a vent or flue rather than a brick chimney.
- The lean-to's S strip W of the main E wall (u 168-171) sits under a tree (returns at a consistent 12.2-12.3 m
  under tree crowns); it may be an open porch rather than an enclosed room.
- 8 returns at z 12.3 just N of the main N wall (u 169-170.5) hint that the NE canopy wraps the corner; not
  modelled.
- Roof colours from Google 3D only; the main roof could be slate or dark asphalt shingle.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1), via `ref.json`.
- OSM way/544174651 (outline offset as noted).
- Google Maps 3D obliques (headings 0, 225, 315) and top-down, Street View Sep 2023 at 40.4462608,-79.9437319
  (headings 40, 90): reference only, never saved or traced.

## Facades (src/facades.py, facade pass 2026-12-10)

`src/facades.py` re-runs `massing.py` (no verify / save; the massing is unchanged), rebuilds every other child
collection of `DEVONSHIRE_1033` (`_FACADE_W/N/S/E`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL`, `_SIGN_DETAIL`), adds box
UVs (1 unit = 1 m), runs the lidar check and saves. Walls with openings get a brick skin 0.10 m proud of the massing
face (0.045 m on the main N/S gables, whose rakes overhang the walls by only 0.07 m), with the openings revealed back
to the glass. The massing stays the shadow source. Old .blend: `src/_pre_facades.blend.bak`.
3,881 triangles (massing 312), 8 materials: `MAT_BrickRed`, `MAT_Slate`, `MAT_TrimWhite`, `MAT_RoofShingleBrown`,
`MAT_RoofMembrane` (massing), `MAT_Glass` (0.09, 0.11, 0.13; shared value), `MAT_WindowFrameGreen` (0.10, 0.22, 0.17;
shared value: shutters, gutters, downspouts, lantern) and the new `MAT_TrimTaupe` (0.55, 0.52, 0.45: giant pilasters and
door surround). The door leaf reuses `MAT_RoofShingleBrown` (stained wood) to stay at 8 materials.

**Street View used (reference only, nothing saved or traced):**
- **May 2008**, pano `0GLNuZL-EkysXk7aedYdUA` at 40.4462645,-79.9438174 (world 142.7, 140.4), heading 85, vfov 40:
  the W front almost head-on, from before the front-lawn tree grew. This is the key view. Positions were read off with
  a pinhole model intersected with the wall plane u 162.6. The yaw was corrected by +2.6° so the NW corner lands on the
  lidar N wall (v 145.38), and zcam is 11.4 (road + 2.5). The eave then reads 14.6, against 14.54 to 14.74 measured.
  Earlier "See more dates" panos: Nov 2020 (through the bare tree, same layout, slate roof) and Jul 2007.
- **Sep 2023**, pano at 40.4464105,-79.9438038, heading 110: the front from the NW. The giant pilasters and the door
  surround are taupe now (white in 2008); the shutters are dark green; the N wall has a ground window between the front
  corner and the chimney.
- **Nov 2017**, pano at 40.4460062,-79.9437228, heading 60: the S gable from the SW. Two 2nd-floor windows and two
  small attic lights flank the exterior chimney. White cornice returns sit at the corners. The SE addition's light
  roof covers a dark (open or glazed) S strip, and a white-framed window is in the S end of its E part.

**W front (u 162.50), symmetric about v 139.50** (head-on: door 139.55, pilasters 139.57, side windows 139.61):
- Three bays. The side bays at v 139.50 ± 3.33 have 6/6 windows 1.05 wide with 0.50 m dark green louvred shutters:
  ground floor 9.83–11.62, 2nd floor 13.02–14.34. Rowlock brick sills.
- Two-storey giant pilasters at v 139.50 ± 1.17: 0.30 wide, fluted, with a plinth and a capital under the frieze.
  They frame the centre bay.
- Door: wood leaf 0.80 wide, 9.72–11.68, with a small light high up. Pilastered surround 1.28 wide, entablature
  11.72–12.10, triangular pediment to 12.48.
- House number on the entablature frieze: `SIGN_1`, text `1033`, z 11.79–11.97.
- Coach lantern 12.58–13.12 over the pediment. Centre window 0.75 wide, 13.30–14.30, with 0.36 m shutters.
- White frieze board 14.36 to the soffit (14.54) under the boxed cornice. Dark green K gutter on the fascia. Green
  downspouts at both front corners.
- Brick landing at the door (grade 9.72), 1.9 × 1.05 m, with a slate-coloured cap.

**S gable (v 133.22):**
- 2nd-floor windows at u 165.23 / 168.47 (0.90 wide).
- Attic lights at 165.78 / 167.92 (0.55 × 0.95, 15.55–16.50), hard against the chimney.
- Cornice returns at both corners.
- ASSUMED: one ground window at 165.23 (behind the hedge). The E bay's ground floor is behind the addition's S strip.

**N gable (v 145.38):**
- Seen: a ground window at u 164.10.
- ASSUMED, mirroring the S gable: a ground window at 169.30, 2nd-floor windows at 164.85 / 168.60, and attic lights at
  165.55 / 168.10.

**E side and wing (never seen from the street; layouts ASSUMED, positions fitted to the massing):**
- Main E wall: a 2nd-floor window S of the cross gable (v 134.35) and a 2nd-floor window in the cross gable (136.05).
  An attic light sits in the cross-gable face at its ridge line (138.42, 16.15–16.90). There is a window above the NE
  canopy (143.85) and one under it (144.25).
- Wing: two ground windows and one attic light in the E gable (v 138.55 / 142.45 / 140.50); two windows on the N side
  (u 176.30 / 173.70); one window on the S side E of the addition (176.75); a 6/6 window in the white S dormer face.
- The NE entry door is on the wing W bay's recessed N wall (u 171.62, sill 9.93), facing the N driveway. It has a brick
  step. One white post at the canopy's free NE corner.
- SE addition: three dark porch openings with white frames along the S strip (u 168.55 / 169.50 / 170.45) and one on
  its W end. One 6-light window in the E part's S end (173.30) and two on its E face (ASSUMED). There is a white fascia
  band along its roof edges, since the massing has no overhang there. Its walls are only about 1.8 m high at the E eave.

**Roofs:**
- Chimney caps: a corbelled brick course 0.30–0.42 m below the top and a slate-grey stone cap. The S stack carries a
  terracotta flue pot to 20.10 (lidar max 20.20). The N stack has two low flues.
- Green K gutters along both main eaves (broken at the cross gable) and both wing eaves.
- Not modelled: the snow guards on the slate roof (rows of small dots in Street View 2023).

**Lidar check after this pass** (`hero.mjs verify --accept-iou`, reason updated to the new cell count):
- Roof residuals are unchanged: median 0.129, p95 0.213, bias −0.124.
- `iou_lidar_tolerant` rose from 0.5904 to 0.6048, `iou_lidar` is 0.4747 and `iou_osm` is 0.630.
- `cells_lidar_only_beyond_1m` fell from 169 to 163 because the wall skins cover 6 more cells.
- `cells_model_only_beyond_1m` is still 1 (the lean-to E eave, as before).
- `model_max_z` is 20.10 (the S flue pot).
- `hero.mjs stats`: ok. 3,881 triangles; `SHADOW` 304 tris; `COLLIDER` 1,993 tris.

**Check renders** are in `renders/facades/`: `front.png` (the 2008 head-on camera), `nw.png` (the 2023 camera),
`sw.png` (the 2017 camera), `se.png` and `ne.png` (rear, no street reference). The front composition matches the 2008
view bay for bay.

**Open items for review:**
- The front ground-window sills sit only about 0.25 m above the grade at the wall. That is as measured, but check it.
- The pilaster colour (taupe in 2023) is judged from one overcast pano.
- Everything marked ASSUMED on the E, N and rear.
- The exterior chimneys read flat against the gables in flat light. No shoulders or weatherings are modelled, because
  the 2017 view is too far away to read them.
