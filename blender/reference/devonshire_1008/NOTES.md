# 1008 Devonshire Road (`devonshire_1008`, OSM way/544174649): massing notes for the facade pass

CMU-owned house. The workflow brief gives 1960, brick, about 95 m² footprint; OSM tags are `building=detached`,
`building:levels=2`. It stands on the **W side of Devonshire Rd** and faces E toward the street. Neighbours:
1004 Devonshire to the N (white painted house with a black arched door canopy), 1016 Devonshire to the S (red-brick
Colonial with black shutters, way/544174660), and the WQED parking lot behind it to the W. I found no architect or
drawings.

The house is a **mid-century modern two-storey house in orange-red brick and rust-brown vertical wood boards**:
- **S part:** a street-facing gable (ridge E-W, 28 deg). Brick up to about the 2nd-floor window heads, then vertical
  wood boards in the gable triangle. An exterior brick chimney stands on the S wall near the front.
- **N part:** a wood-clad block under a **shed roof rising to the N** (19.5 deg) to a high, flush N wall. It meets
  the gable's N slope in a valley. Under the top front corner is a sloped, parallelogram clerestory window. The
  **garage door** is in its brick base, below lawn level: the driveway drops to it from the NE.
- **Entry:** a projecting brick vestibule / porch with a low shingle roof over a dark wood fascia band, in front of
  the red door. You reach it by concrete / stone steps with black iron rails from the front walk.

Sources: USGS 3DEP 2024 lidar (ref.json) and Google Street View, Sep 2023. I used the head-on view from Devonshire
Rd (pano at 40.44694, -79.94385, heading 270), the view from the NE in front of 1004 (heading 240) and the view from
the SE in front of 1016 (heading 300). Google satellite top-down is also used. Google 3D obliques add nothing here:
canopy covers the yard. Google imagery is reference only. Unlike the neighbours, the roof is almost free of trees,
so the lidar covers the whole roof cleanly.

## Frame

Grid **G** is rotated +0.9 deg CCW about O = (124, 215):
`u = (x-124)cos + (y-215)sin + 124`, `v = -(x-124)sin + (y-215)cos + 215`, so u ≈ x and v ≈ y here.
- **+u is east**, toward the street, so the front faces +u. **+v is north**, toward 1004.
- All four fitted roof planes ascend within 0.6 deg of the grid axes.
- `src/massing.py` has `G()` (grid → world).
- The probes `src/grid.py` (z / count maps), `fit.py` (plane fits and edge percentiles) and `walls.py` (wall
  returns) are plain python on `src/_pts.npy`. `src/audit.py` runs in Blender and is read-only.

Ground (DEM, NAVD88 − 272): the front lawn and walk are at 9.2-9.35 and the back yard at 8.9-9.1. The **driveway
drops along the N side to 7.5-7.8** at x 129-133, y 218-221, in front of the garage door. `z_base` is 7.60 (the
lowest DEM within 1.5 m of the walls, 8.10, minus 0.5).

World corners of the main walls: SW (118.54, 209.26), SE (127.49, 209.40), NE (127.31, 220.55), NW (118.36, 220.41).
The vestibule front is at (129.77, 213.51) to (129.72, 217.07). The chimney centre is at about (125.65, 209.03).

**OSM vs measured.** The OSM outline (x 119.5-128.0, y 209.7-221.4) is close. Its S line is about 0.4 m too far N
(the S eave is at v 209.09 and the wall at about 209.35), and its E line is the rake line rather than the wall.
OSM misses the entry vestibule.

## Measured volumes (`DEVONSHIRE_1008_MASSING`, src/massing.py: 7 objects, 84 tris)

Roof planes are robust least-squares fits (fit.py) with median |residual| 0.015-0.031 m. Edges are the p0.5 / p99.5
of the plane inliers.

| Object | Plan (G) | z | Notes |
|---|---|---|---|
| `M_Main_Walls` | u 118.45..127.40, v 209.35..220.50 | 7.60..15.24 | One box to the S eave level. The facade pass splits it into brick and wood by elevation (below). The W and S walls are hidden by shrubs, so they are set from the eaves (0.15 m rake overhang, 0.26 m S eave overhang). The N wall is flush with the shed edge: wall returns at v 220.37-220.77 (z 11.9-14.7) sit right under it |
| `M_Gable_Roof` | u 118.30..127.56 (rakes), S eave v 209.09 | eave 15.24, ridge **17.47** at v 213.25, valley 15.50 at v 216.88 | S plane 28.2 deg (slope 0.536, 284 inliers), N plane 28.5 deg (0.543, 314 inliers). Flat underside at 15.24. Caps (the gable triangles, 0.16 m proud of the wall) are slot 1 = MAT_WoodRedBrown |
| `M_North_Upper` | u 118.45..127.40, v 216.88..220.50 | 15.24 .. shed − 0.15 | wood-clad upper walls of the N block, rising with the shed roof |
| `M_Shed_Roof` | u 118.30..127.56, v 216.88..220.55 | 15.50 (valley) .. **16.82** (N edge), 0.20 m slab | shed plane 19.5 deg (slope 0.355, 283 inliers), rising N. The lidar edge stops dead at v 220.55, so there is no N slope and no N overhang |
| `M_Chimney_S` | u 124.98..126.15, v 208.72..209.45 | 7.60..17.45 | exterior S chimney from 13 returns (u 125.02-126.11, v 208.75-209.55, p50 17.45). It stands 0.6 m proud of the wall and passes through the eave |
| `M_Porch_Walls` | u 127.30..129.75, v 213.42..216.98 | 8.22 .. roof − 0.25 | entry vestibule, brick |
| `M_Porch_Roof` | u 127.35..129.93, v 213.26..217.14 | 13.40 at the wall .. 12.67 at the front edge, 0.25 m slab | lean-to plane falling E at 17 deg (slope 0.308, 61 inliers). Its front edge u 129.93 is the p99.5 of the inliers |

Materials (shared names):
- `MAT_Brick` (0.46/0.20/0.14, orange-red) on the walls, chimney and vestibule.
- `MAT_WoodRedBrown` (0.36/0.17/0.10, rust-brown boards) on the gable caps and the N upper block.
- `MAT_RoofShingle` (0.30/0.29/0.28) on all roofs.
- `MAT_TrimDark` on the soffits / fascias.

## Elevations (Street View Sep 2023: reference only)

Estimated levels (±0.2 m):
- The front walk is at 9.3. The ground floor is at about z 10.0-10.2: the vestibule is reached by about 4-5 risers
  from the walk.
- The 2nd floor is at about z 12.9.
- The S eave is at 15.24.
- The garage floor (N block, below the ground floor) is at about 7.7, at driveway level. Above it the N block has
  the ground-floor room at about 10.1 and the upper floor at about 12.9.

- **E (front, u 127.40), 11.15 m, asymmetric.**
  - **S gable bay** (v 209.35 to about 213.4), brick to about z 14.0:
    - ground floor: one wide picture window (3-light, dark frames), centred at about v 211.3, sill at about 10.6,
      head at about 11.9, about 2.0 m wide;
    - 2nd floor: one window centred at about v 211.3 (about 0.9 m wide, sill 13.0, head 14.1);
    - above about 14.0, vertical rust-brown boards fill the gable triangle up to the ridge (17.47). A thin dark rake
      board runs along the 0.16 m rake overhang. A small square vent sits just under the apex.
  - **Entry vestibule** (v 213.42-216.98, projecting to u 129.75):
    - brick piers / side walls, with a small square window on its front, S of the door;
    - the red panelled door, recessed, at about v 214.6-215.6, with the house number `1008` on the brick beside it
      and a coach light;
    - a dark wood fascia band at about z 12.4-12.7 under the shingle roof;
    - concrete / stone steps with black iron rails come up from the walk to the S. The vestibule may be an open
      recessed porch rather than an enclosed room (see Uncertainties).
  - **Middle strip** (v about 213.4-216.9, above the vestibule roof):
    - 2nd floor: one window centred at about v 215.0 (about 0.9 m, like the S one), in brick to about z 14.0;
    - then wood boards up to the valley, with a downspout down the valley line at v 216.9.
  - **N block** (v 216.88-220.50), wood boards from about z 10.0 up to the shed roof:
    - ground floor: a wide horizontal ribbon window (about 2.2 m, 3 lights) at about v 217.6-219.8, sill about
      10.6, head about 11.6;
    - top: the **sloped parallelogram clerestory**, at about v 218.6-220.2, under the rising roof edge, about
      0.6 m tall, its top following the roof slope;
    - below about z 10.0: the brick base with a single **garage door** (dark red / brown panelled), about
      v 217.4-220.0, from the driveway (7.7) to about 9.8.
- **N (v 220.50), wood boards.** It rises to the roof edge at 16.82: the high wall of the shed. From the NE Street
  View:
  - a tall narrow window high up near the E end (upper floor), about u 125.5-126.5;
  - a small square window lower down, near the E end;
  - a brick base along the driveway.
  - A clipped hedge about 2 m tall stands off the NE corner (lidar z ~11.3 at u 126.5-128, v 220.3-221.7). It is
    landscaping, not part of the model.
- **S (v 209.35), the eave side.** Brick, with the exterior chimney at u 125.0-126.2. Hidden by the big conifer SE of
  the house and by shrubs, so assume a few windows on each floor (brick to about 14.0 with wood boards above, as on
  the front gable bay, or all brick).
- **W (rear, u 118.45).** Never seen (WQED lot side, trees). Mirror the front materials: a brick ground floor,
  wood boards in the gable and on the N block. Assume a back door and windows. A few low returns (z 10.7-11.0 at
  u 116.5-118.5, v 214-216) could be a small back-door hood or shrubs.

## Roof elements

- The ridge cap runs along u at v 213.25. The **valley gutter** runs along u at v 216.88 (z 15.50) and drains to a
  downspout at the front.
- The shed roof has a dark fascia on its N edge (16.82) and on the front / rear rakes. The gable has thin rake boards.
- Chimney top at 17.45, about 0.3 m above the roof surface at the eave's height.
- There are no dormers or skylights in the lidar. Every return over the roofs is within 0.12 m of the planes, apart
  from the chimney.

## Lidar check (`hero.mjs verify`, `src/audit.py`)

- `iou_lidar_tolerant` **0.4526** misses the 0.95 gate, so the export needs `--accept-iou`.
  `cells_model_only_beyond_1m` is **0**. `cells_lidar_only_beyond_1m` is 179.
- audit.py classifies all 179 lidar-only cells. **None is inside the model or the OSM outline.**

  | Class | Cells |
  |---|---|
  | multi-return tree crowns | 118 |
  | crown tops more than 6 m above ground, off the house | 30 |
  | shrub / low-canopy cells (most have no class-1 returns at all: DSM vegetation) | 22 |
  | the S neighbour way/544174660 (1016 Devonshire) | 9 |

  The crowns are the big conifer and the trees S and SE of the house (z 20-25), the tree over the NW corner (z 24)
  and the row along the WQED lot.
- Roof fit: `roof_residual_median_abs` **0.209**, under the 0.3 gate but missing the 0.15 target.
  `roof_residual_p95_abs` 0.357, `roof_bias_median` −0.209, `cells_compared` 33.
  The miss is the 1 m DSM max-surface smear. I checked the DSM cell by cell against the raw returns
  (`ref.json` dsm = max of the returns in a cell centred on the grid node). On a 28 deg plane, the max over a 1 m
  cell sits slope × 0.5 ≈ 0.27 m above the plane at the cell centre, which is exactly where the verify ray hits
  the model. The worst cells are the valley row (v 216-217, model 15.55 vs DSM 15.92) and ridge-adjacent cells.
- **Raw-point roof check** (audit.py, 1116 returns over the model within 1.5 m of its top): median |res| **0.022 m**,
  p95 **0.123 m**, bias −0.008. Only 8 returns are more than 0.3 m under the model top: they are hits on the
  chimney's side and the vestibule edge. Raising the roof to chase the DSM would put it 0.2 m above every real return.

## Uncertainties

- **Vestibule.** It is modelled as a closed brick box. Street View shows brick on both sides and a recessed red door
  under a dark fascia. It may be an open porch with two brick piers. Its roof (17 deg lean-to, measured) could be a
  small hip whose side slopes the lidar can't separate at 0.5 m.
- **Wall lines.** The S, W and E wall lines are set from the eaves and rakes (0.26 m eave and 0.15 m rake overhang).
  No wall returns get through the shrubs on those sides. The N wall is measured.
- **Brick / wood boundaries.** These are estimated from Street View: brick to about 14.0 on the S gable bay; wood on
  the N block from about 10.0 up.
- **Garage door and floor levels.** The garage door position is estimated from Street View. The floor levels are
  estimated from the grade and the window rows.
- **S and W elevations** have never been seen (conifer, trees, the rear lot).
- **The low surface at z ~11.3 off the NE corner** (u 126.5-128.3, v 220.3-221.7) is taken to be the clipped hedge seen
  in Street View. It could be a small canopy over a side door at the N wall's E end. It is outside the walls and
  not modelled.

## Facades (src/facades.py, facade pass 2026-12-10)

`src/facades.py` re-runs `massing.py` (no verify / save) and rebuilds every other child collection of
`DEVONSHIRE_1008`: `_FACADE_E/S/W/N`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL` and `_SIGN_DETAIL`. It then adds box UVs
(1 unit = 1 m), runs the lidar check and saves. Backups: `src/massing_prefacades.py.bak` (unchanged since) and
`src/_pre_facades.blend.bak`. The massing is untouched (84 tris) and stays the shadow / collider source.
- Every wall gets a skin proud of its massing face (0.10 m; 0.05 m on the N wall, which is flush with the shed edge;
  0.12 m on the vestibule front). Openings are recessed back to the glass at 0.03 m.
- **3210 triangles**, 32 objects, 7 materials: `MAT_Brick`, `MAT_WoodRedBrown`, `MAT_RoofShingle`, `MAT_TrimDark`
  (massing), plus `MAT_Glass` and `MAT_Concrete` (shared values) and the new `MAT_DoorRed` (0.55/0.20/0.17: the
  coral-red front door and the rust-red garage door).
- Frames, board battens, rails, sconces, gutters, rake boards, vents and the house number are `cm_collide = 0`
  detail. `hero.mjs stats`: ok; shadow 84 tris, collider 1028.

**Street View (Sep 2023, reference only)**:
- pano 40.4469499,-79.9438281 (local 141.83, 216.52, street z 7.4), heading 268: the front head-on. I calibrated it on
  the front face (v 209.35 .. 220.50 = 715 px, 64 px/m across; S eave 15.24 to the lawn 9.24 = 62 px/m up) and on
  the vestibule (measured walls 213.42 .. 216.98, roof front edge 12.67: ~80 px/m across, 74 px/m up).
- pano 40.447044,-79.9438304 (local 141.64, 226.97, in front of 1004), heading 235: the NE corner, the N wall and the
  vestibule's N side.
- pano 40.4468604,-79.9438264 (local 141.98, 206.59, in front of 1016), heading 305: the S side is behind the
  conifer. Only the board band under the S eave shows.
- Compared with `render_view.py` renders from the same spots, with the eye 1.6 m over the DEM. The cameras are in
  `renders/_views.txt`; the renders are `renders/fac_front.png`, `fac_front_up.png`, `fac_ne.png` and `fac_se.png`.
  Bay positions, window / door heights, the material split, the clerestory, the vestibule and the steps match the
  photos.

**Material split (head-on)**:
- On the S gable part (v 209.35 .. 216.88, all four sides of it), brick runs up to **14.85**, just over the
  2nd-floor window heads. Above that, vertical rust-brown boards run to the eave and fill the gable triangles.
- The N block is a brick base to **9.50** (the garage head), a dark sill board, then boards up to the shed roof.
- The boards are drawn as thin raised battens at a 0.30 m pitch (0.25 m on the vestibule band). They stop around the
  openings and fixtures.

**E front (u 127.40)**:
- **S bay**:
  - Picture window centred at v 211.30, 2.23 m wide, z 10.66-12.06. It has 3 lights: narrow / wide / narrow, with
    the mullions at 0.25 / 0.75 of the width.
  - 2-light window over it, centred at v 211.32, 1.28 m wide, z 13.48-14.80.
  - Brick rowlock sills.
- **Middle strip** above the vestibule roof: a 2-light window centred at v 215.57, 1.25 m wide, z 13.56-14.80. A dark
  downspout runs down the valley line (v 216.82) from the valley to the vestibule roof.
- **N block**:
  - Ribbon window v 217.32-219.90, z 10.85-12.06, with 3 lights (mullions at v 217.60 / 219.60) and a dark sill.
  - Sectional garage door v 217.44-219.90, from the driveway (7.70) to 9.40. It has 4 sections with raised panels and
    a dark head trim.
  - Small round light at v 218.50, z 10.45.
  - **Clerestory**: a parallelogram at v 218.10-219.85. Its sill is at 15.21, its top runs parallel to the shed roof
    0.30 m under it (15.70 .. 16.27), and its W edge leans 0.15 m N. It has a dark frame.
- **Gable triangle** (massing cap): battens, a louvred vent 0.28 x 0.40 m under the apex (z 16.32-16.72), and dark
  rake boards along both rakes. The rear gable is the same (ASSUMED).

**Entry vestibule**: a closed brick box (the NE view shows its N side solid brick), with a wood fascia band from 12.22
up to the roof on all three sides.
- Front:
  - Small single-light window at v 214.06-214.48, z 11.32-11.93.
  - **`SIGN_1`**: text `1008`. A black plaque at v 214.58-214.87, z 11.48-11.64; the numerals are white and legible
    head-on. There is a black mailbox under it.
  - Two square sconces at v 214.75 and 216.29, z 11.92.
  - Door recess at v 214.95-216.05, z 10.15-12.40, with a 0.10 m reveal (the massing box limits the depth). The red
    panelled leaf is at v 215.05-215.95, head 12.13, with a dark transom / jambs in the recess.
- Landing: stone base with a concrete cap at 10.10, in front of the vestibule (u to 131.05, v 214.25-217.06).
- Steps: three concrete steps falling S to the front walk (9.29), with 0.204 m risers.
- Black iron rails, a top and a mid rail on posts, along the landing edge and down the steps, with a return to the
  wall at the N end. The posts are 0.10 m in from the landing edge. Set at the edge, the 4 cm top rail fell exactly
  on a DSM cell point (u 131.02) and turned `cells_model_only_beyond_1m` to 1.

**N wall (v 220.55)**, from the NE view:
- Tall stair window, u 125.70-126.35, z 12.80-15.30, with a transom at 14.05.
- Small window under it, u 125.75-126.35, z 11.10-11.80.
- One 1.25 m window at u 121.5, z 13.48-14.80, ASSUMED (hidden by the hedge).
- Brick base, a dark sill board and a dark fascia on the shed's N edge.

**S wall** (behind the conifer, ASSUMED):
- Two bays a floor W of the chimney (u 120.30 / 122.90), each 1.25 m wide, ground z 10.66-12.06 and upper z
  13.48-14.80.
- The chimney gets a corbel course, a concrete cap and a flue tile.
- A dark fascia and K-gutter run along the S eave, broken at the chimney.

**W rear** (never seen, ASSUMED):
- S part: a ground window at v 211.40 (1.60 m), a back door at v 215.00 (0.90 m), and upper windows at v 211.30 /
  215.30.
- N block: a ground window and an upper window at v 218.70.
- A concrete stoop and one step at the back door (yard about 9.1).

**Roofs**: a valley gutter at v 216.88.

**Not modelled / for later**:
- The DEM runs up to about 8.9 against the garage door (the 1 m DEM smears the walls). The real driveway cut is at
  about 7.7, so `REF_terrain` buries the lower garage door in renders. That is a terrain / landscape issue.
- The lower garden rail and steps toward the driveway, the hedge, and the trees.
- The vestibule roof may be a shallow hip (head-on); it is still the measured lean-to.

**Lidar check after facades** (`hero.mjs verify`):
- `iou_lidar_tolerant` 0.474 (was 0.4526), `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 172.
- Roof: median 0.209, p95 0.357, bias −0.209 (unchanged).
- `iou_osm` 0.7097 (was 0.7586): the skins, the landing and the vestibule are not in the OSM outline.
- The gate miss is the same trees / shrubs / neighbour case as in the massing pass, so the export still needs
  `--accept-iou`.
