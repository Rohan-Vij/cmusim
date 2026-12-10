# 1011 Devonshire Road (OSM way/544174667), `devonshire_1011`: massing notes

CMU-owned detached house, 1930, red brick, ~136 m2 footprint (OSM). OSM tags: building=detached, building:levels=2,
roof:levels=1. East side of Devonshire Rd: the street front faces west. 4914 Fifth Ave is the next house north, 1019
Devonshire the next south (its driveway runs along this house's S side). The lot is almost completely under tree
canopy: a big front-lawn tree W, a dense crown over the N side, and a big tree E of the rear wing.

Massing: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Probes, all read-only:
- `src/grid.py`: height grids in G. Usage: `python src/grid.py 0.9 0.5 min|max|med|rng|n u0 u1 v0 v1`.
- `src/fit.py`: plane fits and edge extents.
- `src/edges.py`: on-plane return counts per 0.25 m bin, to find the eaves and rakes.
- `src/stacks.py`: returns above the roof envelope (chimneys, dormers).
- `src/audit.py`: run in Blender. Classifies the lidar-only cells and does a raw-point roof check.
- `src/_pts.npy`: the lidar points from ref.json.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. DEM ring 1.5 m out: 8.79-9.29. W front ~9.0-9.15, S side
  (driveway) 8.8-9.1, E ~9.2-9.3, N ~9.05-9.15. `Z_BASE` is 8.49, 0.3 m below the lowest ring ground.
- Grid G = world rotated +0.9 deg CCW (the OSM outline's long edges):
  - `u = x cos + y sin`, `v = -x sin + y cos`
  - `x = u cos - v sin`, `y = u sin + v cos`
  - +u = east (rear), -u = the street front, +v = north. Near the house u ~ x + 3.2 and v ~ y - 2.6.
  - All tables below are in G.
- OSM vs lidar:
  - The OSM W edge (u 158.32) and main S edge (v 198.39) match the measured roof edges, so OSM traced the roof.
  - OSM's rear part (v 198.4-202.8) only matches the wing's N wall. The lidar wing is symmetric about its ridge
    (v 199.52), with walls at v 196.0-202.8, so it projects 2.8 m south of the main body.
  - OSM has no S bay, N porch or portico. Its N edge (207.17) is 0.8 m N of the front block's measured N rake.
  - The model follows the lidar.

## Measured (USGS 3DEP 2024 lidar, 25,980 returns in ref.json)

Every pitched roof is 45 deg red clay tile.

| Part | Plane / edge | Returns, fit |
|---|---|---|
| front W slope | z = -146.964 + 1.0199 u (45.6 deg) | 225, med abs res 0.038 |
| front E slope | z = 188.831 - 1.0454 u (46.3 deg); N of the main ridge 186.742 - 1.0330 u agrees | 67 / 24, 0.031 / 0.048 |
| front ridge | u 162.57-162.59, z 18.86 from the planes (raw returns peak at 18.77-18.81: rounded ridge cap) | |
| front edges | W eave u 158.40 (z 14.59); E eave 166.74 (symmetric; the E slope shows to u 166.6 S of the main body); S rake v 197.20; N rake v 206.40 | edges.py |
| main S slope | z = -180.050 + 0.9805 v (44.4 deg) | 102, 0.031 |
| main N slope | z = 221.182 - 0.9997 v (45.0 deg) | 116, 0.028 |
| main ridge | v 202.62, z 18.62 (raw peak 18.53-18.56), 0.24 m below the front ridge | |
| main edges | S eave v 198.50 (z 14.58); E rake u 170.75; N eave: last returns v 205.75-206.0 under a tree crown, set 206.40 (see uncertainties) | edges.py |
| wing S slope | z = -183.375 + 0.9968 v (44.9 deg) | 102, 0.035 |
| wing N slope | z = 214.680 - 0.9983 v (45.0 deg) | 178, 0.026 |
| wing ridge | v 199.52, z 15.50 (raw peak 15.38-15.44) | |
| wing edges | S eave v 195.70 (z 11.70), N eave v 203.10 (z 11.93); E rake: N-slope returns to u 176.75-177.5, then tree; set 177.40 (OSM 177.7); W rake u 170.35 (S of the main body only) | edges.py |
| S bay roof | z = -51.39 - 0.0063 u + 0.3262 v (18 deg, falls S), u 166.6-170.3, v 196.9-198.0, z 11.7-12.6 | 42 / 25, 0.035 |
| N porch roof | z = 36.752 + 0.0115 u - 0.1274 v (7 deg, falls N), u 159.3-163.4, v 206.0-208.5, z ~12.05-12.35 | 43, 0.026 |
| portico roof | u 156.6-158.4, v 198.6-200.95, z 11.5-12.6 (p50 12.45), under the front tree | 25 |
| N chimney | u 161.67-163.50, v 205.72-206.56, flat top z 19.55-19.92 (p50 19.83) | 17 |
| S chimney | u 165.91-166.90, v 198.80-199.95, flat top z 19.50-19.61 | 17 |
| W dormers | A: u 159.25-160.9, v 203.2-204.4, top 17.4-17.7; B: u 159.75-160.9, v 199.0-200.4, top 17.3-17.6 (front partly hidden by tree); symmetric about v 201.8 (front block centre) | 24 / 14 |
| wing dormer | u 173.3-174.4, v 196.8-198.2, top 14.46-14.77 | ~15 |

## Objects (collection `DEVONSHIRE_1011_MASSING`, 24 meshes, 316 triangles)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| `M_Front_Walls` | u 158.70-166.45, v 197.40-206.20 | 8.49-14.32 | two-storey front block; eave walls 0.30 m inside the eaves, gable walls 0.20 m inside the rakes (no clean wall returns) |
| `M_Front_Roof` (+ `_Rake0W/E`, `_Rake1W/E`) | eaves u 158.40 / 166.74, rakes v 197.20 / 206.40 | 14.32-18.86 | ridge along v at u 162.59; brick gable caps (S gable faces the 1019 driveway, N gable carries the chimney) |
| `M_Main_Walls` | u 162.80-170.55, v 198.80-206.10 | 8.49-14.38 | main body; W end buried in the front block (the front E slope is above the main ridge for u <= 162.82) |
| `M_Main_Roof` (+ `_Rake1S/N`) | eaves v 198.50 / 206.40, E rake u 170.75 | 14.38-18.62 | ridge along u at v 202.62; brick E gable cap above the wing |
| `M_Wing_Walls` | u 170.55-177.20, v 196.00-202.80 | 8.49-11.50 | one-and-a-half-storey rear wing; its W face S of the main body (v 196.0-198.8) faces the S bay |
| `M_Wing_Roof` (+ `_Rake0S/N`, `_Rake1S/N`) | eaves v 195.70 / 203.10, rakes u 170.35 / 177.40 | 11.50-15.50 | ridge v 199.52; the W rake plate only shows S of the main body |
| `M_SBay` | u 166.45-170.55, v 196.90-198.80 | 8.49-12.40 | one-storey bay / porch in the S re-entrant corner; lean-to falling S to 11.80; `MAT_RoofMembrane` top |
| `M_NPorch` | u 159.30-163.40, v 206.20-208.45 | 8.49-12.35 | one-storey flat-ish (7 deg, falls N) porch / sun room on the N gable; `MAT_RoofMembrane` top |
| `M_Portico` | u 156.95-158.70, v 199.15-200.95 | 11.85-12.65 | entry portico ROOF ONLY (open below: soffit 11.85 = 2.7-2.8 m over the W ground). Small pediment facing W, ridge along u at v 200.05. Columns and steps belong to the facade pass |
| `M_Dormer_FrontS`, `M_Dormer_FrontN` | face u 159.25, centres v 199.75 / 203.80, 1.20 wide | ridge 17.65 | 45 deg gable dormers on the front W slope |
| `M_Dormer_Wing` | face v 196.80, centre u 173.85, 1.20 wide | ridge 14.78 | 45 deg gable dormer on the wing's S slope (Google 3D: white, one window) |
| `M_Chimney_N` | u 161.65-163.55, v 205.70-206.60 | to 19.85 | wide stack centred on the front ridge, straddling the N gable wall (0.40 m proud), down to the base (inside the N porch at the bottom) |
| `M_Chimney_S` | u 165.90-166.90, v 198.80-199.95 | 14.00-19.62 | rises through the main S slope beside the valley with the front block; S face on the main S wall line |

Materials:
- `MAT_BrickRed` (0.42, 0.18, 0.13): the walls and chimneys. Shared value with the other Devonshire heroes.
- `MAT_RoofTileRed` (0.50, 0.24, 0.17): every pitched roof, the dormer roofs and the portico roof. This is a new name
  for red clay tile.
- `MAT_TrimWhite` (0.86, 0.85, 0.81): fascias, soffits, rake boards, the dormer faces and the portico soffit.
- `MAT_RoofMembrane` (0.82, 0.82, 0.80): the S bay and N porch tops. Their real colour is unseen because of the trees.

## Elevations (Google Maps 3D obliques at 8 headings + top-down, Street View Sep 2023; reference only)

- **Roofs.** The top-down view and every oblique show red / terracotta clay tile on all the pitched roofs. There is no
  slate or shingle. There is a tall chimney at the N end of the front block and a second stack S of the main ridge.
  The wing has one white gable dormer on its S slope.
- **S side (looking N, heading 0, and the SE oblique, heading 315):**
  - The front block's steep S gable is on the left.
  - The main body's S slope and the S chimney are in the middle.
  - The lower wing with its white dormer is on the right.
  - A low roof sits in the corner between them (the S bay).
- **W front (Street View Sep 2023, 40.4468281,-79.9438026 heading 90-95 and 40.4467290,-79.9438026 heading 60):**
  - Red brick, two storeys, eaves just above the 2nd-floor window heads. The front lawn is behind a low stone
    retaining wall.
  - The entry is S of centre, in a small white portico with columns and a pediment (pediment facing W).
  - A white multi-pane French door / bay window sits N of the entry, under the lawn tree.
  - The 2nd floor has dark shutters.
  - The S gable shows as a steep brick gable above the 1019 driveway.
  - The tree hides most of the front from every pano. The facade pass should try other Street View dates (pre-2010)
    for the layout.
- **N and E sides:** never seen. They are under tree canopy in every 3D view.

Floor estimates (not measured):
- Ground floor ~9.5, a step or two above the W lawn at ~9.1.
- 2nd floor ~12.4.
- Front and main eaves 14.5-14.8: the 2nd-floor heads sit just under the soffit, and the attic is lit by the W dormers.
- Wing eaves 11.7-11.9: one storey plus an attic room lit by the S dormer.
- S bay, N porch and portico roofs at 11.8-12.65: one storey.

## Lidar check (`node scripts/hero.mjs verify devonshire_1011`, `hero/verify.json`)

**DSM check: misses the targets.**
- `iou_lidar_tolerant` 0.4545 (gate 0.95, target 0.97); `iou_lidar` 0.3346; `iou_osm` 0.7062.
- `cells_lidar_only_beyond_1m` 282, `cells_model_only_beyond_1m` 0.
- `src/audit.py` puts every lidar-only cell in a tree class: 204 multi-return tree crowns, 32 crown tops > 6 m off the
  house, and 46 shrub / low-canopy cells. None of the 282 is inside the OSM outline.
- The lot is under canopy on all sides. The export pass will need `--accept-iou` with that reason.

**Roof residuals: also miss the targets.**
- `roof_residual_median_abs` 0.192 and `roof_residual_p95_abs` 3.745 (target 0.15 / 1.0). Bias -0.166.
- Only 8 DSM cells qualify, because the 45 deg slopes fail the flat-neighbourhood test everywhere except near the ridges.
- Seven of the 8 sit on the front ridge, where the 1 m max-surface DSM holds the ridge height while the model is
  sampled at the cell centre, on the slope. The model reads 0.15-0.26 m low there.
- The 8th cell (world 173, 204) is a tree crown over the wing's N slope: model 13.76 against DSM 17.51. That cell is
  the whole p95.

**Raw-point roof check (`src/audit.py`): fits.**
- 1,502 returns over the model: median |r| 0.042 m, p95 0.201 m, bias +0.002.
- Only 8 returns lie > 0.3 m below the model top.
- So the roof planes, edges and heights match the lidar itself, and the DSM misses are sampling and tree artifacts.
- The plane-intersection ridges sit 0.06-0.12 m above the highest ridge returns (the ridge caps are rounded). They
  were kept at the plane intersections.

`hero.mjs stats`: ok.
- 316 triangles, 4 materials.
- `SHADOW_DEVONSHIRE_1011`: 306 tris. `COLLIDER_DEVONSHIRE_1011`: 306 tris.

Check renders: `renders/massing/se.png` and `sw.png`.

## Uncertainties for the facade pass

- **Main body N eave and N wall (206.40 / 206.10).** A tree crown hides them; nothing in the lidar shows below the
  plane anywhere N of v 205.75. Symmetric about the ridge would put the eave at 206.75. The front block's N rake
  (206.40) is well measured.
- **Wing E end (rake 177.40, wall 177.20).** The big tree E of the house covers it. OSM has 177.7.
- **Wall lines.** No wall returns anywhere. Walls are set 0.30 m inside the eaves and 0.20 m inside the rakes.
- **S bay.** It could be an enclosed one-storey bay or a covered side porch (it is 1.9 m deep, under the main S eave).
  The colour of its low roof is unknown.
- **N porch.** It could be a sun room or an open porch; it was modelled closed. Its N edge (208.45) may be clipped by
  the tree.
- **Portico.** The size comes from 25 returns under the front tree; the pediment orientation comes from Street View.
- **W dormers.** B's face is hidden by the front tree, so both faces are set at u 159.25 (A's measured face). Their
  type (gable vs shed) is not resolvable at this point density: the tops read flat at 17.3-17.7.
- **Walls.** Possible Tudor half-timbering or stucco in the gables was not confirmed. Google 3D shows plain brick gables.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1), via `ref.json`.
- OSM way/544174667 (outline differences as noted).
- Google Maps 3D obliques (headings 0-315 by 45) and top-down, December 2026 session. Reference only, never saved or
  traced.
- Street View Sep 2023 at 40.4468281,-79.9438026 (heading 90-95) and 40.4467290,-79.9438026 (heading 60). Reference
  only.

## Facades (pass 2)

`src/facades.py` re-runs `massing.py` (no verify or save), rebuilds every other child collection of `DEVONSHIRE_1011`,
adds box UVs, runs the lidar check and saves the .blend. Backups from before this pass: `src/_pre_facades.blend.bak`
and `src/massing_prefacades.py.bak`. `massing.py` is unchanged.

Method: every wall gets a skin 0.10 m proud of its massing face. Openings are cut in the skin and revealed back to a
glass plane 0.03 m out, so the massing stays the shadow and collider source and the lidar fit does not move. Eave-side
skins stop at the sloped soffit line. Gable skins run up under the rake plates, which also closes the small wedge
the massing leaves between the wall box top and the gable cap. Helpers are the same as `devonshire_1021/src/facades.py`.

### Evidence (reference only, nothing saved or traced)

- **Street View May 2008, 40.4468808,-79.9438188, heading 92.** Taken in spring, before the front tree filled in. This
  is the only view that shows the whole W front. Scaled from the N end of the front wall to the portico centre
  (6.15 m), it shows:
  - one shuttered ground-floor window 2.44 m from the N end (v ~203.8, under dormer A);
  - 2nd-floor windows over it and over the portico (v ~200.05, under dormer B);
  - plain brick S of the portico.
  The 2008 roof is grey. The 2026 satellite shows red / terracotta, so the house was re-roofed and
  `MAT_RoofTileRed` stays.
- **Street View Sep 2023, 40.4467691,-79.943823, heading 60-72 (close-up of the portico):**
  - two round white columns, white pilasters at the wall, and a pediment with a red roof;
  - a black lantern hung on the door axis, and a maroon six-panel door with a glazed sidelight each side;
  - a shuttered window over the portico and a white gutter on the front eave;
  - a dark downspout at the SW corner and a small white oval plaque S of the portico (not legible).
- **Street View Sep 2023 and May 2008, 40.4468281,-79.9438026, heading 92.** The white N sun room, set back from the
  front wall: corner posts, a pair of glazed French doors between two multi-pane windows, and transom lights over all.
- **Street View Sep 2023 and May 2008, 40.4466785,-79.9438183, heading 45-75 (the S side):**
  - one shuttered window high in the front block's S gable;
  - white W dormers with white cheeks, and both chimneys;
  - the low S bay: a white corner post and a dark glazed front under a low roof;
  - the wing with its white dormer.
  A garage with dark doors further along the drive shows its gable to the street, so it is a separate building at
  the end of the drive and not the wing (the wing's S side is an eave side).

### What was modelled

| Part | Where | Basis |
|---|---|---|
| W front | shuttered 6/6 windows: ground v 203.80, 2nd floor v 203.80 and 200.05 (1.00 wide, shutters 0.42); ground sashes 10.30-11.80, 2nd floor 12.95-14.15 | 2008 + 2023 |
| Entry | door opening 1.40 wide at v 200.05: maroon leaf 0.88 x 2.0 (`MAT_DoorMaroon`), 4-light sidelights, white pilasters, concrete threshold; portico columns r 0.10 on plinths at u 157.17, v 199.35 / 200.75 with capitals to the 11.85 soffit; concrete stoop to 9.52 (`FF` 9.55, walk 9.11) and one step; hanging lantern | 2023 |
| `SIGN_1` | oval plaque at v 198.83, z 11.20, text is a note (`(...)`) because the wording is not legible | 2023 |
| Front S gable | gable window 0.75 wide, 15.25-16.30, shutters 0.30 (seen); two shuttered windows per floor at u 160.40 / 164.70 (ASSUMED) | 2023 / ASSUMED |
| S bay | brick knee wall to 10.20, three glazed 6/6 bays between white posts, white frieze to the 11.80 roof edge; white 0.5 m W return | 2008 (enclosed is ASSUMED, as in the massing) |
| Main S wall over the S bay | one shuttered 2nd-floor window at u 168.50 | ASSUMED |
| N sun room | white. W: window / French doors (FF 9.40, concrete sill) / window, a 3-light transom over each, posts. N: four windows with transoms. E: one window. Brick plinth below 9.40, white crown trim round the roof | W seen, N and E ASSUMED |
| Front N gable | skin broken around the N stack; one ground and two 2nd-floor windows clear of the sun room roof | ASSUMED |
| Main body E / N | one window per floor (E at v 204.45, N at u 168.50); attic light in the E gable over the wing roof | ASSUMED |
| Rear wing | floor `FFW` 9.40. S: back door at u 171.55 (white, glazed top, step) and two windows; E gable: two windows and an attic light; N: two windows | ASSUMED |
| Dormers | one 4/4 sash with a sill and head casing on each massing dormer face (W at v 199.75 / 203.80, wing S at u 173.85) | 2023 |
| Roofs | white K-gutters on every eave; chimney caps (corbelled course, concrete cap, one flue tile on the S stack and two on the wide N stack); dark downspouts at the corners | gutter 2023, rest ASSUMED |

Collections: `DEVONSHIRE_1011_FACADE_W / S / E / N`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL` (sashes, shutters, muntins,
gutters, lantern, flue tiles; `cm_collide = 0`) and `_SIGN_DETAIL` (`SIGN_1`, `cm_collide = 0`).

Materials: 8 in all, the pack limit. The massing's four are unchanged. Four were added:
- `MAT_Glass` (0.09, 0.11, 0.13): the shared value for dark residential windows.
- `MAT_TrimDark` (0.12, 0.10, 0.09): shutters, downspouts and the lantern.
- `MAT_Concrete` (0.62, 0.61, 0.58): stoop, steps and chimney caps.
- `MAT_DoorMaroon` (0.26, 0.07, 0.09): a new name, for the front door.

### Checks

- `hero.mjs stats`: ok. 6,236 triangles, 8 materials, 63 objects. `SHADOW` 306 tris, `COLLIDER` 2,492 tris. Signs ok,
  glass naming ok.
- `hero.mjs verify`: no regression from the massing pass.
  - `iou_lidar_tolerant` 0.4565 (was 0.4545), `iou_lidar` 0.3366, `iou_osm` 0.7119.
  - Roof residuals: median 0.192, p95 3.745, bias -0.166 (8 cells, unchanged).
  - `cells_lidar_only_beyond_1m` 281 (was 282), `cells_model_only_beyond_1m` 0.
  - `model_max_z` 20.11 (the N stack's flue tiles).
  - It still fails the IoU gate for the tree reasons above, so the export pass needs `--accept-iou`.
- Street-level comparison: `render_view.py`, eye 1.6 m over the DEM, at the pano spots (Street View cameras are ~1 m
  higher). Cameras are listed in `renders/facades/_views.txt`.
  - `sv2008_front.png`, `sv2023_portico.png`, `sv2023_sw.png`: bay positions, portico, sun room and S gable window
    line up with the panos.
  - `se_back.png`, `ne_back.png`, `nw_sun.png`: the unseen sides.

### Open items for review

- Everything marked ASSUMED above. The N, E and wing walls were never seen, and the S walls below the gable are behind
  the driveway trees.
- The S bay could be an open side porch. 2008 shows a white post and a dark front; the model has it glazed.
- The wing's floor level (9.40) and use. Its eaves are only ~2.4 m above grade, so it may be a step-down room.
- The plaque wording is not legible, and the 1011 house number is not visible anywhere on the front.
- Renders: a relative `--out` path makes Blender write to `C:/blender/reference/...` (outside the repo). This pass's
  renders were moved back into `renders/facades/`. Use absolute paths.
