# 1021 Devonshire Road (`devonshire_1021`, OSM way/544174666): massing notes for the facade pass

CMU-owned house (workflow brief: 1940, brick, about 157 m²). It is part of the row of CMU houses on the **E side of
Devonshire Rd**, between 1019 (N, way/544174655, already a hero) and the driveway / 1027 side to the S. The front
faces the road (W), and WQED is across the road. OSM tags: `building=detached`, `building:levels=2`,
`roof:levels=1`. I found no architect or drawings.

The house is a **red-brick Georgian Colonial Revival** house with:
- a two-storey hipped main block (all four planes 33.5-34 deg) and a projecting centre pavilion under a brick
  pediment with an oculus;
- exterior end chimneys on the S and N walls;
- a 1.5-storey brick rear (E) wing with an E-W gable (39.5 deg), with the garage door in its S wall, a gable wall
  dormer on the S slope and a shed dormer on the N slope;
- a one-storey, low-pitched rear addition on the wing's E gable;
- a small white hood over a side door in the SE inside corner.

Sources: USGS 3DEP 2024 lidar (ref.json), Google Street View (Sep 2023, from Devonshire Rd: head-on, from the SW
and from the NW), and Google Maps 3D (top-down plus obliques from N, S, E and W). The house is under heavy tree
cover: a big front-lawn tree stands SW of the facade (crowns to z 30), with the street tree, and a tree line runs E
of the addition (to z 24). Google imagery is reference only.

## Frame

Grid **G** is rotated +0.9 deg CCW about O = (160, 165):
`u = (x-160)cos + (y-165)sin + 160`, `v = -(x-160)sin + (y-165)cos + 165`, so u ≈ x and v ≈ y here.
- **+u is east**, away from the street, so the front faces -u. **+v is north**, toward 1019.
- All ten fitted roof planes ascend within 0.6 deg of the grid axes.
- `src/massing.py` has `G()` (grid → world).
- The probes `src/grid.py`, `sec.py`, `fit.py`, `edges.py` and `walls.py` are plain python on `src/_pts.npy`.
- `src/ptcheck.py` and `src/audit.py` run in Blender and are read-only.

Ground (DEM, NAVD88 − 272): 9.3-9.5 along the front, 9.6-9.8 around the wing and the back. The lot rises about
0.4 m from the front to the back. `z_base` = 8.82 (the lowest DEM within 1.5 m of the main block, minus 0.5).

World corners of the main walls: SW (158.57, 157.48), NW (158.38, 169.63), SE (166.02, 157.59), NE (165.83, 169.74).
Pavilion front: (157.16, 160.85) to (157.09, 165.85). Wing E gable wall: (175.52, 160.61) to (175.42, 166.96).
Addition E wall: (178.42, 161.94) to (178.36, 165.71).

**OSM vs measured.** The OSM outline is rough:
- Its S wall is drawn at v 159.38, but the hip eave is at v 157.09, the S chimney stands at v 156.7-157.85 and the S
  wall is at **157.50**. The house is 12.15 m long, not 10.6 m.
- Its front line, u 157.45, is the pavilion face. The main front wall is at u 158.45.
- Its rear wing (v 161.37-167.27) is about 0.9 m too far N. The measured wing is v 160.37-166.72.
- It misses the rear addition, u 175.45-178.37.

## Measured volumes (`DEVONSHIRE_1021_MASSING`, src/massing.py: 13 objects, 164 tris)

Roof planes are robust least-squares fits to the lidar returns, with median |residual| 0.008-0.045 m. Edges are the
p0.5 / p99.5 of the plane inliers (edges.py).

| Object | Plan (G) | z | Notes |
|---|---|---|---|
| `M_Main_Walls` | u 158.45..165.90, v 157.32..169.47 (review fix; was 157.50..169.65) | 8.82..15.21 | N wall from a sheet of wall returns at v 169.45-169.70 under the eave. The other walls are hidden by shrubs and take a 0.40 m overhang from the eaves |
| `M_Main_Roof` | eaves u 158.05 / 166.31, v 157.09 / 170.00 | eave 15.21, ridge 17.98 at u 162.18, v 161.22..165.87 | hipped, slope 0.67 on all four sides. The real ridge returns are 0.05-0.15 lower (rounded ridge cap). Underside (soffit) flat at 15.21, material slot 1 = MAT_TrimWhite |
| `M_Pavilion_Walls` | u 157.10..158.55, v 160.90..165.90 | 8.82..15.21 | centre pavilion, projecting 1.35 m. Its face is 0.2 m behind the pediment front; returns at z 12-14 just N of v 165.9 set the side walls (symmetric about v 163.40) |
| `M_Pediment` | u 156.90..160.35, rakes v 160.63 / 166.17 | rake ends 15.35, apex 16.70 at v 163.40 | 26 deg (slope 0.488), ridge along u, dying into the main W slope at u 160.27. Front cap = brick tympanum |
| `M_Chimney_S` | u 161.45..163.20, v 156.70..157.85 | 8.82..18.68 | exterior end chimney from grade on the S wall (26 returns, p50 18.66) |
| `M_Chimney_N` | u 161.35..163.30, v 169.20..170.35 | 8.82..18.95 | exterior end chimney on the N wall (25 returns, p50 18.95), 0.27 m taller than the S stack |
| `M_Wing_Walls` | u 165.80..175.45, v 160.37..166.72 | 8.82..13.10 | 1.5 storeys. The N wall comes from wall returns at v 166.62-166.77; the S wall is mirrored (0.37 m overhang) |
| `M_Wing_Roof` | u 165.00..175.65, eaves v 160.00 / 167.09 | eave 13.10, ridge 16.02 at v 163.545 | 39.5 deg. The W end is buried in the main roof. The E rake is at u 175.65: the addition roof shows under it out to there. Ridge returns run 0.1 lower |
| `M_Dormer_S` | u 172.55..174.15, face v 160.37 (on the wall line) | ridge 15.25, eaves 14.55 | gable wall dormer that breaks the wing eave. Its ridge runs along v back into the S slope at v 162.70 |
| `M_Dormer_N` | u 167.95..170.40, face v 166.25, roof edge 166.45 | 15.16 at the back, 14.94 at the edge | shed dormer (plane slope 0.13), set 0.47 m back from the N wall. It meets the wing N slope at v 164.50 |
| `M_Addition_Walls` | u 175.35..178.37, v 161.65..165.42 | 8.82..12.71 | one-storey rear addition. Its walls are not seen (trees), so they are set 0.2 m in from the roof edges |
| `M_Addition_Roof` | u 175.45..178.57, v 161.45..165.62 | 12.94 (W) .. 12.71 (E), 0.2 thick | lean-to falling E at 4.4 deg (measured plane, 112 inliers) |
| `M_SideHood` | u 165.90..167.35, v 157.90..160.37 | 12.85 at the wall .. 12.15 | white lean-to hood over a side door in the main E wall, S of the wing (22 sparse returns) |

Materials (shared names): `MAT_Brick` (0.42/0.17/0.13) on all walls, the chimneys, the pediment tympanum and the
dormer fronts; `MAT_RoofShingle` (0.30/0.29/0.28) on all roofs; `MAT_TrimWhite` on soffits, the hood and the
dormer-N cheeks / fascia.

## Elevations (Street View Sep 2023, Google 3D: reference only)

Estimated floor levels (±0.2 m):
- The ground floor is at about z 10.0, two or three brick steps above the walk at 9.4.
- The 2nd floor is at about z 12.9.
- The eave / soffit is at 15.21.
- In the wing, the garage floor is at about 9.7 (driveway level), and the half-storey room above has its floor at
  about 12.4, lit by the dormers.

- **W (front, Devonshire Rd), 12.15 m, symmetric, three bays.**
  - **Centre bay (pavilion, v 160.90-165.90, centre 163.40).**
    - Ground floor: a blue panelled front door in a white classical surround with a small pediment, sidelights and
      a lantern overhead, about 1.0 m door plus surround to about 2.2 m wide.
    - Steps: brick/stone, three to four risers, with black iron handrails.
    - 2nd floor: a single 6-over-6 sash (about 1.0 x 1.6 m) over the door.
    - Pediment: a round **oculus** with a white surround and radial muntins, centred at about z 16.0.
  - **Outer bays.** Outer bay windows centre at about v 159.0 (S) and v 167.9 (N). On each floor there is one
    6-over-6 double-hung window with **black louvred shutters**, about 1.0 m wide. Ground-floor sill is at about 10.6
    and head at about 12.3. 2nd-floor sill is at about 13.3 and head at about 14.9, tight under the cornice.
  - **Cornice.** A shallow boxed cornice runs at 15.21. Street View reads it dark (brown/grey) rather than white;
    check this in the facades pass. The pediment's raking cornice follows the same trim.
  - Foundation shrubs line the front. A lamp post stands by the walk, and the flagstone walk runs from the
    sidewalk to the steps.
- **S side (the driveway, toward the next house).** Brick, with the **exterior chimney** centred at about
  u 162.3. It is about 1.75 m wide, rises from grade and narrows little, and stands 0.4 m proud of the wall. There
  is one shuttered 6-over-6 window per floor each side of the chimney (Street View from the SW). The hip eave runs
  across the full width.
- **N side (toward 1019).** Same scheme as the S side: an exterior chimney centred at about u 162.3 rising from
  grade, with windows each side. A white wood fence and gate run from the NE corner of the main block toward 1019,
  and a paved patio N of the wing (patio furniture in Google 3D) has no returns above 1.5 m.
- **E (back) of the main block.** Mostly hidden by the wing. The side-door hood sits S of the wing (white, on two
  brackets or posts).
- **Wing S face (driveway court).**
  - A **white double-width garage door** (sectional) sits at the E part, about u 170.5-175.0, head at about 12.1.
  - Two shuttered 6-over-6 windows are at the W part (u 166.5-170).
  - The **gable wall dormer** above (u 172.55-174.15) has a single 6-over-6 sash with a white frame.
  - A concrete driveway / parking court lies in front (u 166-178, v 150-160).
- **Wing N face.** Three small windows on the ground floor. The **shed dormer** above has a pair of windows
  (white trim, Google 3D N oblique).
- **Wing E gable and addition.** The addition is a low one-storey room or enclosed porch on the E gable. Its walls
  and openings are hidden by trees, so treat its material as brick (same as the wing) with windows facing E and S.

## Lidar check (`hero.mjs verify`, `src/audit.py`, `src/ptcheck.py`)

- `iou_lidar_tolerant` **0.6025**, which fails the 0.95 gate, so the export needs `--accept-iou`.
  `cells_model_only_beyond_1m` **0**, `cells_lidar_only_beyond_1m` 161.
- Roof fit: `roof_residual_median_abs` **0.088**, `roof_residual_p95_abs` **0.30**, `roof_bias_median` −0.076
  (`cells_compared` is only 24: most roof cells are under canopy).
  The 1 m DSM max-surface smear explains the bias. The worst cells are model 0.1-0.3 m below the DSM on cells
  that straddle the ridge or an eave.
- **Raw-point roof check** (audit.py, all 1961 returns over the model within 1.5 m of its top): median |res|
  **0.035 m**, p95 **0.144 m**, bias +0.004.
- **None of the 161 lidar-only cells is inside the OSM outline or the model** (audit.py, `src/_audit.json`):
  112 multi-return tree crowns, 17 crown tops more than 6 m above ground, and 32 shrub / low-canopy cells. They
  sit in the front-lawn tree W/SW of the facade, the street tree, the tree line E and SE of the addition, and the
  foundation shrubs along the front (z 11-14.7 at u 153-157: irregular, not a porch roof).
- ptcheck.py, returns more than 0.3 m below the model top: these are wall-face or chimney-face hits under the
  eaves:
  - the N wall sheet at v 169.4-169.7;
  - the chimneys' sides;
  - shrub hits at the pavilion front;
  - addition-roof returns under the wing's E rake.
- Returns more than 1.5 m above the model are tree crowns over the roofs, the addition and the hood.

## Uncertainties

- **Pavilion projection (1.35 m).** The pediment ridge returns reach u 156.89, and the main W eave is at 158.05 in
  the open N part. The wall offsets assume 0.2 m rake and 0.4 m eave overhangs. If the front cornice is deeper
  (1019 has 0.6 m), the main wall moves to 158.65 and the projection grows. Street View head-on can't resolve depth.
- **The S, W and E main walls** are not seen directly. They are set 0.40 m in from the measured eaves; only the N
  wall is measured.
- **Garage door position and size** come from Google 3D only.
- **Rear addition.** Its walls, its openings, and whether it is enclosed are unknown (trees).
- **Surface S of the addition.** Sparse returns at z 13.0-13.5 over u 176-178.3, v 157.5-161 are not a clean plane
  (13 deg, mad 0.07, ragged outline). A red-leaved small tree shows there in Google top-down, so they are treated
  as vegetation and not modelled.
- **Ridge cap.** The plane intersections are 0.05-0.15 m above the highest ridge returns (main 17.98 vs 17.80-17.93,
  wing 16.02 vs 15.9). The ridge is probably rounded or capped.
- The main-block **roof covering** reads as dark grey asphalt shingle in Street View. The slate on 1019 next door is
  lighter grey.

## Facades (src/facades.py, facade pass 2026-12-10)

`src/facades.py` re-runs `massing.py` (no verify / save) and rebuilds every other child collection of
`DEVONSHIRE_1021`: `_FACADE_W/N/S/E`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL` and `_SIGN_DETAIL`. It then adds box UVs
(1 unit = 1 m), runs the lidar check and saves.
- Every wall gets a brick skin 0.10 m proud of its massing face, with the openings recessed back to the glass at
  0.03 m. The massing stays the shadow / collider source.
- **6523 triangles** and 7 materials: `MAT_Brick`, `MAT_RoofShingle`, `MAT_TrimWhite`, `MAT_TrimDark`, `MAT_Glass`,
  `MAT_DoorBlue` and `MAT_Concrete`. `MAT_DoorBlue` is the only new name. `MAT_TrimDark` uses the 4914 Fifth hero's
  name and value. The others use the same values as the 1026 hero.
- Sashes, shutters, rails, the oculus, the lantern and the fascias are `cm_collide = 0` detail.

**Massing change** (backups: `src/massing_prefacades.py.bak`, old .blend at `src/_pre_facades.blend.bak`): the
soffit / rake slot of `M_Main_Roof`, `M_Pediment` and `M_Wing_Roof` is now `MAT_TrimDark`, not white. Street View
head-on and NW show the boxed cornice, the soffit and the pediment rakes dark brown. `MAT_TrimWhite` took the shared
0.86/0.86/0.83 value. The geometry is unchanged (164 tris).

**Street View (Sep 2023, reference only)**:
- pano 40.4464998,-79.943808, heading 90, 40y: the front head-on. I calibrated it on the pavilion (5.00 m = 339 px)
  and the main front (12.15 m = 740 px): camera at G ~(145.2, 165.55), f ~810 px. That gives 67.8 px/m on the
  pavilion face and 60.9 px/m on the main face. Heights are taken from the eave / pediment base at 15.21.
- pano 40.4462308,-79.9437605 (in front of 1098/1030), heading 52, 35y: the S end wall past 1030's porch.
- pano 40.4465888,-79.9438131 (in front of 1020), heading 120, 45y: the NW corner, the N stack and the pavilion's
  N side wall.
- pano 40.4464105,-79.9438038 (in front of 1026), heading 70: the SW corner and the S stack cap.
- Compared with `blender/scripts/render_view.py` renders at the same spots, with the eye 1.6 m over the DEM. The
  cameras are in `renders/_views.txt` and the renders are `renders/fac_front/sw/nw/se.png`.
- The model matches the photos in bay positions, window and door heights, shutters, surround, steps and stacks.
  The renders sit lower because the Street View camera is about 1 m higher than the 1.6 m eye.

**W front (u 158.45, pavilion face u 157.10)**, as measured head-on:
- **Outer bays**:
  - Centres v 167.35 / 159.45. They are symmetric about the pediment axis 163.40, so 3.95 m out, not the 4.5 m the
    massing notes guessed.
  - 6/6 sashes 1.02 m wide: ground floor 10.75-12.25, 2nd floor 13.70-14.95 (heads two courses under the cornice).
  - Black louvred shutters 0.36 m each, brick rowlock sills.
- **Pavilion**:
  - 6/6 window over the door, 1.04 m, z 13.60-14.88. No shutters.
  - Front door:
    - Blue six-panel leaf, 0.90 m wide, 10.00-11.95, between two four-light sidelights.
    - White transom panel to 12.22.
    - White pedimented surround 2.28 m wide: fluted pilasters, entablature 12.22-12.50, pediment apex 13.11.
  - Black lantern hung in front of the frieze.
  - Brick projecting course under the tympanum.
  - Brick landing at 9.97 and two more brick risers to the walk (grade 9.31). Black iron rails on both sides.
- **Oculus** in the brick tympanum: glass r 0.30 at z 15.88, a white surround to r 0.45, a cross of muntins and an
  inner ring. Dark raking cornice boards along both rakes.
- **`SIGN_1`**: text `1021`, the white plaque on the door at z 11.02-11.13 (head-on). The digits are legible in
  Street View.
- **Pavilion side walls**: one narrow 2-light window a floor, 0.50 m, at u 157.78. The N one is seen in the NW
  oblique. The S one is ASSUMED by symmetry.

**S end wall (v 157.50)**, from the 1098 view:
- The stack rises plain from grade (massing) and gets a corbel course, a concrete cap, a flue tile and a black rain
  cap. The N stack gets the same.
- 6/6 windows 0.95 m at u 160.0 and 164.5 on both floors, shuttered. The ground window E of the stack has no
  shutters.
- Small two-light basement windows at grade under each bay.
- White downspouts at both corners.

**N end wall (v 169.65)**: ASSUMED to mirror the S wall (the NW oblique only shows the stack). Two bays, all
shuttered, with basement lights and white downspouts.

**Eaves**:
- Dark-brown fascia and K-gutter on all four main eaves. They break at the pediment, at both stacks, and where the
  wing roof rises through the E eave.
- Wing S / N eaves and the wing E rake board are dark.
- The addition has a white fascia and gutter on its E edge.

**Not seen from the street (all ASSUMED, from the massing notes' Google 3D reading)**:
- **Main E wall**: side door v 159.10 (white, glazed top) under the massing hood, with white knee brackets and a
  brick landing plus step (grade 9.66). One 2nd-floor window over it, and one bay on both floors N of the wing.
- **Wing S**:
  - Two shuttered 0.80 m windows at u 167.95 / 169.55 (10.65-12.00).
  - White sectional garage door u 170.55-174.95, from grade 9.69 to 12.10. It has four sections, raised panels and
    head / jamb trim.
- **S dormer**: one 6/6 sash, 0.70 m, 13.55-14.40, with a white sill and dark rake boards.
- **N shed dormer**: two 0.80 m windows (13.92-14.62) and a white frieze board. The dormer face is only about 1.0 m
  tall above the wing roof (13.78-14.78).
- **Wing N**: three 0.75 m windows (10.95-11.95).
- **Wing E gable**: attic window on the gable cap.
- **Addition**: two windows E, one S, one N (10.55-11.95).

**Lidar check after the facade pass** (`hero.mjs verify`):

| Metric | Before | After |
|---|---|---|
| `iou_lidar_tolerant` | 0.6025 | 0.6198 (the gate is still missed for the tree reasons above; the export needs `--accept-iou`) |
| `cells_lidar_only_beyond_1m` | 161 | 154 |
| `cells_model_only_beyond_1m` | 0 | 0 |

`roof_residual_median_abs` 0.088, `roof_residual_p95_abs` 0.30 and `cells_compared` 24 are unchanged. There is no
regression.

**`hero.mjs stats`**: ok. 6523 triangles, `SHADOW_DEVONSHIRE_1021` 164 (budget 3k) and `COLLIDER_DEVONSHIRE_1021`
2880 (budget 16k).

**Open points for the review**:
- The S wall position: the head-on view puts the main front 157.31-169.45 if it is centred on the pavilion axis.
  That is 0.2 m S of the massing's lidar N wall. I kept the massing.
- The S dormer face is on the wall line, so the wing eave slab still crosses its foot (0.3 m). The massing roof is
  continuous there.
- The shed dormer and the addition are clad in brick by assumption (it could be siding).
- The white fence / gate toward 1019, the lamp post and the walk are landscape and are not modelled here.
