# 1020 Devonshire Road (`devonshire_1020`, OSM way/544174662): massing notes

**Ownership: not CMU.** Use `"cmu": false` in the manifest so the maps draw it gold. Public listing and tax records
show the house privately owned by individuals. Their names are left out on purpose and must never go in the repo. The
CMU parcel research of 2026-12-09 listed the CMU-owned Devonshire houses (1004, 1008, 1011, 1016, 1019, 1021, 1026,
1033) but not 1020. OSM tags: `building=detached`, `building:levels=2`, `roof:levels=1`, footprint 132 m². The
build year and architect are unpublished, and no published photos or drawings were found. Style and date are a guess:
an inter-war (1920s-30s) French-Provincial / Colonial Revival house, which fits the rest of the street.

The house stands on the W side of Devonshire Rd and faces E. 1016 Devonshire (way/544174660, hero `devonshire_1016`)
is to the N across 1016's lawn and shrub/fence line, and 1026 Devonshire (way/544174668, hero `devonshire_1026`) is to the
S. 1020's own driveway runs W from the street to the garage on the S wing's E face.

It has five parts (Street View Sep 2023, head-on from the driveway mouth; Google 3D from 8 headings and top-down):
- **Main block (N)**: two storeys in white-painted brick, with raised quoins on the front corners. Hipped roof at 45°
  with a short E-W ridge. On the E front, two shuttered windows a floor (dark burgundy-brown shutters). A small white
  gabled vent dormer (louvred) sits on the E hip. A flat-topped shed dormer sits on the N slope. A white ridge chimney
  carries a TV antenna, and a white exterior chimney stack runs up the W wall from grade.
- **Link (middle)**: two storeys between the wing and the main block, under a 42° hipped cross roof. Its ridge runs S
  from the main roof and ends in a hip above the wing. On the E side the link's upper wall shows one narrow window over
  the porch. A shed dormer sits on its W slope.
- **S wing (garage)**: one-storey eaves (z 12.5) under a steep 45° gable roof with a S gable end. The E face is a white
  double sectional garage door with a lantern. Above it a gabled dormer with one window faces the street. A wide shed
  dormer sits on the W slope.
- **Front porch**: in the corner between the wing and the main block. A low shed roof in light standing-seam metal sits
  on white wrought-iron lattice posts. Under it are the front door (dark green/black, sidelights unclear) and a stoop.
- **W addition**: one storey with a near-flat dark roof against the wing's W wall. From the W and NW it reads as a
  sunroom with a row of windows on the W face. W of it is a walled garden terrace with a curved parapet. That terrace is
  not a building and is not modelled.

## Frames and lines

- World: X east, Y north, Z = NAVD88 − 272 m. Ground (DEM): 8.7-9.15 around the house, median 8.94. The front lawn and
  driveway sit at 8.9-9.1. All wall bases are at z 8.21, 0.5 m under the lowest DEM cell near the house (8.71).
- Grid G (all numbers below): rotated +0.9° about O = (125, 180), so u ≈ x and v ≈ y here:
  `u = (x−125)cos + (y−180)sin + 125`, `v = −(x−125)sin + (y−180)cos + 180`. +u = E (street front), +v = N.
  The OSM outline is drawn at 0.92°, and the roof planes ascend within 1-2° of these axes.
- **OSM is ~0.5 m off and undersized.** Its N wall is at v 187.3 but the lidar N wall is at 186.77. Its E wall is at
  u 130.8 against the E eave at 131.55, and its W wall at u 120.3 against the W eave at 119.85. The lidar wins.
- Wall corners (world):
  - main block: SE (131.31, 179.25), NE (131.19, 186.87), NW (119.99, 186.69), SW (120.11, 179.07);
  - wing S wall: SE (128.60, 170.26), SW (121.60, 170.15);
  - porch SE post line: (131.02, 175.64);
  - W addition: SW (118.48, 171.80), NW (118.36, 179.05).

## Massing objects (`DEVONSHIRE_1020_MASSING`, src/massing.py, 15 objects, 200 tris)

| object | what | grid extents / heights |
|---|---|---|
| `M_Main_Walls` | main block walls, painted brick | u 120.10-131.30, v 179.15-186.77, top 14.59 (soffit) |
| `M_Main_Roof` | hipped roof, 4 slopes; 0.18 m fascia, flat white soffit | eaves u 119.85 / 131.55, v 178.90 / 186.95 at z 14.75. Ridge E-W at v 182.95, z 18.85, u 123.81-127.66 |
| `M_Link_Walls` | link, two storeys, painted brick | u 121.45-128.45, v 176.50-179.20, top 14.59 |
| `M_Link_Roof` | hipped cross roof, 42° sides, 46° S hip | eaves u 121.00 / 128.60, S v 176.25 at z 14.75. Ridge N-S at u 124.90, z 18.30, from the S hip apex v 179.60 N to v 182.50 (closing face buried in the main roof) |
| `M_Link_DormerW` | shed dormer on the link's W slope | face u 122.05, v 178.35-180.70. Top plane z = −11.848 + 0.2342u (16.74 at the face, 17.04 at u 123.35). Back end buried |
| `M_Wing_Walls` | S wing (garage), one storey, painted brick | u 121.45-128.45, v 170.20-179.20, top 12.34 |
| `M_Wing_Roof` | steep gable, 45°; S gable end with a 0.25 m rake; painted gable triangle | eaves u 121.20 / 128.70 at z 12.50. Ridge N-S at u 124.95, z 16.25, from v 169.95 to v 178.00 (N end buried in the link roof) |
| `M_Wing_DormerW` | wide shed dormer on the wing's W slope | face u 121.35, v 172.80-176.30. Roof falls W at 11.5°, z 14.25 at the face to 14.85 at u 124.2 (buried) |
| `M_Wing_DormerE` | gabled dormer over the garage, window faces E | face u 128.20, back u 125.90 (buried). Cheeks v 172.85 / 174.75 at z 14.15, ridge along u at v 173.80, z 14.60 |
| `M_Main_DormerN` | flat-topped shed dormer on the main N slope | u 123.85-127.15, face v 186.20 (z 16.99). Top plane z = 64.139 − 0.2532v, back end buried at v 184.0 |
| `M_Main_DormerE` | gabled vent dormer on the E hip | face u 130.60, back u 128.60 (buried). Cheeks v 182.00 / 183.70 at z 16.60, ridge along u at v 182.85, z 17.05 |
| `M_Chimney_W` | exterior chimney stack on the W wall, from grade | u 119.45-120.45 (0.65 m proud of the wall), v 182.30-183.60, top 19.55 |
| `M_Chimney_Ridge` | ridge chimney, just N of the E ridge end | u 126.95-127.95, v 183.35-184.40, z 17.20 (buried)-19.50 |
| `M_Porch` | front porch, closed box for the massing | u 128.45-130.95, v 175.55-179.20. Shed top falling E from 12.42 to 11.90 |
| `M_WestAddition` | one-storey W addition | u 118.35-121.50, v 171.90-179.20. Top falling W from 12.12 (at the wing) to 11.62 |

Materials (massing): `MAT_PaintedMasonry` (white paint, rgb 0.84/0.83/0.79) on all walls and both chimneys;
`MAT_RoofShingleBrown` on every pitched roof and dormer roof; `MAT_TrimWhite` on fascias and soffits; `MAT_MetalRoof` on
the porch; `MAT_RoofMembraneDark` on the W addition.

## Elevations for the facade pass

Floor levels are estimated from Street View and scaled to the 5.85 m grade-to-eave height:
- ground floor ≈ z 9.25 (two low risers up from the walk at 8.95);
- second floor ≈ z 12.05;
- main eave 14.75, soffit 14.57.
The wing is one storey: its garage-door head is ≈ 11.3 and its eave 12.5.

**E front, main block (u 131.30, v 179.15-186.77)**:
- White-painted brick with raised quoins on both front corners (alternating long/short blocks).
- Two bays, symmetric about the ridge centre v ≈ 182.95: windows at v ≈ 181.3 and 184.6 (±0.3).
- Ground: tall double-hung windows (6/6 or 8/8) with dark burgundy-brown louvred shutters, sill ≈ 9.9, head ≈ 11.5.
- Upper: 6/6 double-hung with the same shutters, sill ≈ 12.6, head ≈ 14.0, just under the soffit.
- Foundation shrubs (hydrangea, boxwood) hide the base. The hip dormer (vent) is centred on the front above the eave.

**E face, link (u 128.45, v 176.5-179.15)**: behind the porch.
- Ground: the front door (dark, panelled) with a small lantern beside it. The door sits at v ≈ 177.4 (±0.4).
- Upper: one narrow 1/1 or 4/4 window at v ≈ 177.8 over the porch roof.

**Porch**: the roof is a shed in light standing-seam metal (copper-patina or silver-grey, unclear) on two white
wrought-iron lattice posts at the E edge (u ≈ 130.85, v ≈ 175.7 and ≈ 179.0). It has a thin white fascia, a concrete
stoop one riser up, and potted plants. The massing box is closed; open it on posts in the facade pass and keep the
roof slab (top 12.42 → 11.90).

**E face, S wing (u 128.45, v 170.2-175.55)**:
- A white panelled double sectional garage door ≈ 4.9 m wide, v ≈ 170.6-175.4 (it fills nearly the whole face), head ≈ 11.3.
- A black lantern above its N end. The painted wall above the door runs up to the eave at 12.5.
- The driveway (concrete slabs) meets the door. The E gable dormer sits above, with a 6/6 window and a white gable.

**S (wing S gable, v 170.20)**: painted brick, gable triangle up to the ridge at 16.25. It was seen only obliquely
from the S in Google 3D (a white gable face behind trees). ASSUMED: one small window in the gable, plus one
ground-floor window.

**N (main block, v 186.77)**: white. Google 3D from the N shows three windows upstairs and two or three on the ground
floor, unevenly spaced, without shutters (±0.5 m). The N shed dormer above has a wide window or band of windows facing N
(Google 3D: a light box with a dark face).

**W (back)**:
- The exterior chimney stack rises from grade at v 182.3-183.6, wider at the base (Google 3D from the NW; ASSUMED
  shoulders at ≈ 12 m).
- The main block's W wall has windows either side of the stack (positions unseen, ASSUMED one a floor each side).
- The W addition shows a row of windows / French doors on its W face (Google 3D from the W/NW). Its N face toward the
  terrace is ASSUMED glazed too.
- The wing's W shed dormer has two windows (ASSUMED) and the link's W dormer one.

**Roofs**:
- Weathered brown-grey shingle everywhere (Street View; the top-down shows red-brown on sunlit S slopes, grey on N
  slopes). Could be wood shake: the facade pass may keep `MAT_RoofShingleBrown`.
- Boxed white eaves and K-style gutters on all eaves.
- The ridge chimney is white with a cap. A TV antenna mast rises from it to ≈ 21.4 (lidar hits its 1 m crossbar);
  the antenna is not modelled.
- The W chimney is white with a cap (flue to 19.88).

## Lidar evidence (USGS 3DEP 2024, src/)

Tools: `fit.py` (robust plane fit), `prof.py` (sections), `grid.py` (z maps), `walls.py` (returns under the eaves),
`ransac.py` (plane search), `audit.py` (lidar-only cells), `ptcheck.py` and `resmap.py` (model vs raw returns, run in
Blender).

**Main block planes**:

| plane | equation | inliers |
|---|---|---|
| N slope | z = 211.336 + 0.0154u − 1.0622v | 151, mad 0.028 |
| S slope (E of the link) | z = −152.557 − 0.0512u + 0.9721v | 41 |
| W hip | z = −114.146 + 1.0383u + 0.0242v | 68 |
| E hip | z = 154.662 − 1.0530u − 0.0073v | 125 |

The ridge's raw maxima are 18.77-18.95 at v 182.9-183.1. The N wall has 80 returns under its eave at v 186.68-186.92
(median 186.77). The other walls are set 0.25 m in from the eaves.

**Link**:
- S hip z = −163.390 − 0.0148u + 1.0210v (13 inliers W of the wing ridge, mad 0.028) → S eave v 176.25.
- E slope z = 137.927 − 0.9839u + 0.0190v.
- The raw ridge is 18.0-18.4 at u 124.6-125.0 over v 179.3-181.5.
- The W dormer top is z = −11.848 + 0.2342u (19 inliers, mad 0.014).

**S wing**:
- W plane z = −110.169 + 1.0003u + 0.0083v (54); E plane z = 149.440 − 1.0492u − 0.0119v (66). Ridge 16.16-16.30.
- The gable end holds 16.2 to v 170.0, and the last returns are at v 169.8.
- W shed dormer z = −12.822 + 0.2022u + 0.0147v (54, 11.5°, z 14.25-14.72).
- The E dormer's ridge returns are 14.5-14.6 at v 173.4-174.2.

**N shed dormer**: z = 63.323 + 0.0065u − 0.2532v (64, mad 0.012).

**E hip dormer**: returns 16.9-17.0 at u 129.8-130.5, v 182.2-183.5. They drop to 15.6 at u 130.8.

**Chimneys**:
- W: cap returns 19.50-19.69 over u 119.51-120.43, v 182.32-183.58, and one flue at 19.88.
- Ridge: cap returns 19.47-19.66 over u 126.96-127.95, v 183.35-184.40. Five returns at 21.33-21.42 lie on a 1 m line from
  (126.2, 183.7) to (127.2, 183.35): the antenna crossbar.

**Low parts**:
- Porch: returns 12.36 → 11.88 falling E over u 129.0-130.5, v 175.5-178.6.
- W addition: returns 12.11 → 11.60 falling W over u 118.4-121.0, v 171.9-179.2.

**Model vs raw returns** (`ptcheck.py`, 1,790 scored returns inside the plan): median |r| 0.059 m, p90 0.186, p95 0.249,
bias +0.003, 96.7 % within 0.3 m. Separately counted:
- 144 returns > 1 m below the model: wall faces under the eaves, the porch and W-addition roofs under the main and wing
  eaves, and the front shrubs.
- 105 returns > 1.5 m above the model: tree crowns over the wing's SE corner and the W yard.

`resmap.py show` prints the per-0.5 m residual map. The only cells off by more than 0.3 m are crowns over the wing's SE
corner (u 127-128.5, v 169.5-171.5) and the W terrace trees (u 118, v 171-173).

## Verify (`hero.mjs verify`, waiver)

| metric | value |
|---|---|
| cells_compared | 6 (most roof cells sit under or next to tree crowns or within the edge mask) |
| roof_residual_median_abs | 0.06 m (target ≤ 0.15) |
| roof_residual_p95_abs | 0.171 m (target ≤ 1.0) |
| roof_bias_median | +0.037 m |
| cells_model_only_beyond_1m | 0 |
| iou_lidar_tolerant | 0.5657 (waived) |
| iou_osm | 0.618 |

`--accept-iou` waives the IoU gate; the reason is stored in verify.json `iou_waiver`. `src/audit.py` sorts the 185
lidar-only cells in the 6 m window:
- 46 tree crowns: the front-lawn tree E, the back-yard trees W/SW/NW, and crowns to z 35 SE over the 1026 side.
- 139 cells within 2.5 m of the 1016 (70) and 1026 (97) outlines (78 of them multi-return crowns).

None are unexplained. Building-only, the tolerant IoU is 1.0.

`hero.mjs stats`: 200 triangles, 15 objects, 5 materials, SHADOW 200 tris, all ok.

## Uncertainties

- **Wall lines** other than N: 0.25 m in from the measured eaves (±0.2). The W chimney's projection depends on the W
  wall (u 120.10).
- **S gable wall** v 170.20: from OSM shifted by its −0.5 m N error and a 0.25 m rake (±0.3).
- **W addition**: enclosed sunroom (Google 3D shows windows) vs a screened porch. Its S end v 171.9 is the last
  return; a tree hides its SW corner. Its walls run to the roof edge (no overhang measured).
- **Porch** depth and post positions (±0.2). The roof colour (copper vs grey metal) is uncertain.
- **Link W dormer** and **wing W dormer**: their window counts are unseen (trees on the W).
- **Front door** v ≈ 177.4 (±0.4), and whether it has sidelights.
- **Roof material**: asphalt shingle vs wood shake, both brown-grey.
- No build year, architect or published photo (private house).

## Sources

- OSM way/544174662 (outline, address, levels).
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1), via ref.json.
- Google Street View, Devonshire Rd, Sep 2023: pano `fTR7OptvncF3b8640nxy4g` at 40.4465888,-79.9438131 (≈ world
  (142.9, 176.4)), heading 270, the front head-on from the driveway mouth.
- Google Maps 3D obliques from 8 headings and top-down. The camera URLs are `@lat,lon,50a,35y,<h>h,45t`, where `@lat,lon`
  is the camera position 50 m from the house opposite the heading (not the target).
- All Google imagery is reference only: nothing was saved or traced.
- Ownership: public property-listing / tax records (private individual owners, names intentionally not recorded) and
  the CMU parcel list of 2026-12-09, which does not include this address.

## Facades (src/facades.py, facade pass 2026-12-13)

`facades.py` re-runs massing.py, rebuilds every other child collection of `DEVONSHIRE_1020`, adds box UVs, runs the
lidar check and saves. Every wall gets a painted-brick skin 0.10 m proud of its massing face with the openings
recessed to the glass (0.03 m), so the massing stays the shadow source and the lidar fit is unchanged. One massing
change: the closed `M_Porch` box is replaced by `M_Porch_Roof`, an open canopy with the same lidar-fitted top
(12.42 at the wall to 11.90 at the E edge, a gentle flare), a flat white ceiling at 11.62 and a 0.28 m white fascia beam,
so the front door can be reached.

Evidence (reference only, nothing saved or traced):
- Street View Sep 2023, pano `fTR7OptvncF3b8640nxy4g`, heading 270 (the front head-on from the driveway mouth).
- Street View Sep 2023, pano `BFR7Jaqn-nftC1xxLv6EtQ` (40.4466785,-79.9438183, world ~(141.4, 188.3)), heading 278
  (the NE oblique of the main block, used to scale the bays and heights).
- Google Maps 3D (massing pass) for the N, W and roof sides.

Corrections to the massing notes from the closer look:
- The quoins are **rusticated strips of equal stacked blocks** (~0.60 m wide on the front, 0.45 m returns, sunk joints every
  0.30 m), not alternating long/short blocks.
- All visible windows are **1/1 double-hung** (no muntins), not 6/6.
- The shutters are dark **plum / aubergine** (`MAT_ShutterPlum`, rgb 0.22/0.12/0.14).
- The E hip dormer has a **small 4-light window**, not a louvred vent.
- The wing's E dormer has a **pair of 1/1 windows**.
- The porch canopy is **light grey standing-seam metal** (`MAT_MetalRoof` recoloured 0.60/0.60/0.58), slightly flared.
- There is a **narrow 1/1 window on the main block's S wall** (u 129.75, upstairs, over the porch), seen obliquely.
- The gutters are **dark brown** (they share `MAT_RoofShingleBrown`). The downspouts are white.
- The house number **"1020"** is legible on the porch fascia beam: `SIGN_1`.

What is modelled, per side (grid G; heights Z = NAVD88 − 272):
- **E front, main block (u 131.30)**:
  - two bays at v 181.45 / 184.65 with 1.00 m 1/1 sashes: ground 9.80-11.25, upper 12.75-14.15;
  - 0.45 m louvred plum shutters with iron shutter dogs, and painted rowlock sills;
  - rusticated quoin strips on both corners from grade to the soffit.
- **Link + wing E face (u 128.45)**:
  - white 4 x 8 raised-panel double garage door, v 170.60-175.40, head 11.25, with white casing; black lantern above at v 173.05;
  - under the porch: the front door (v 177.45, 0.92 m, sill 9.20, head 11.25), a dark leaf behind a full-glass storm door with a dark casing;
  - a small 4-light window at v 176.05 and a lantern between it and the door;
  - upstairs on the link: a narrow 1/1 window at v 177.80;
  - downspouts at the wing SE corner (ASSUMED) and from the link eave to the canopy.
- **Porch**:
  - concrete floor at 9.17 (one 0.19 m riser from the walk at ~8.98), u 128.55-131.05, v 175.55-179.05;
  - two white scrolled-iron lattice posts, modelled as stiles, rails and diamond lattice (no collision), at u 130.80, v 175.73 / 179.00;
  - standing seams on the canopy;
  - `SIGN_1` "1020" on the beam's E face over the door.
- **Main S wall E of the link**: a narrow 1/1 window upstairs at u 129.75, the SE quoin return, and a white downspout down the corner.
- **N (v 186.77)**: 1/1 windows without shutters, three up (u 129.10 / 125.60 / 122.20) and two down (129.10 / 122.20) (Google 3D, ±0.5 m); NE quoin return; downspouts at the NE and NW corners (ASSUMED).
- **W main (u 120.10)**: one window per floor either side of the stack (v 185.20 / 180.70, ASSUMED).
- **W stack**: a wider base with sloped shoulders at 11.70-12.05 (ASSUMED height), a corbel course, a concrete cap and a flue tile to 19.88 (raw return).
- **Ridge chimney**: corbel course and cap. The TV antenna is not modelled.
- **Wing S gable (v 170.20)**: one ground window (ASSUMED) and a small 1/1 in the gable (ASSUMED).
- **Link W wall** above the W addition: one window (ASSUMED).
- **W addition (sunroom)**:
  - W face: four 1/1 windows (9.85-11.10) and a pair of French doors (v 174.75-175.95, sill 9.24) with a concrete step (all ASSUMED count and layout);
  - one window each on the N and S faces (ASSUMED);
  - a white fascia band round the near-flat roof.
- **Dormers**: windows placed on the massing faces:
  - wing E: a pair of 1/1 under white rake boards;
  - hip E: a 4-light window;
  - N shed: a band of three windows (count ASSUMED);
  - link W shed: one window (ASSUMED);
  - wing W shed: two windows (ASSUMED).
- **Gutters**: K-style, dark brown, on the main E, N, W (split at the stack) and S-E eaves, the link E eave, the wing E eave (to the canopy) and the wing W eave S of its dormer.

Materials (8): `MAT_PaintedMasonry`, `MAT_RoofShingleBrown`, `MAT_TrimWhite`, `MAT_MetalRoof`, `MAT_RoofMembraneDark` (W addition roof, and also the black lanterns and dark door leaf so the count stays within the 8-mesh budget), `MAT_Glass`, `MAT_Concrete`, `MAT_ShutterPlum`.

### Entrances

| entrance | faces | world (x, y) | sill | notes |
|---|---|---|---|---|
| Front door | E, under the porch, reached from the driveway / front walk | (128.49, 177.50) | 9.20 | porch floor 9.17 over a single 0.19 m riser along the porch's E edge (131.09, 175.65-179.15); walk grade 8.97-8.98 |
| Garage (double) | E, onto the driveway | (128.60, 170.66)-(128.52, 175.45) | grade 8.98-9.01 | door sits at grade; driveway slabs meet it |
| W addition French doors (ASSUMED) | W, onto the walled garden terrace | (118.42, 175.25) | 9.24 | concrete step 0.6 m deep in front, part of ENTRY |

### Landscape hand-off

- The **driveway**: concrete slabs from the garage door (u 128.45) E to Devonshire Rd, about (128.6-139, 170.5-175.6).
- The **front walk**: from the porch's E edge (131.1, 175.7-179.1) to the driveway and the street (the pano shows pavers or flagstones at the porch and potted plants).
- The **foundation planting**: hydrangea and boxwood along the E front, v 179-187, and in front of the porch.
- The **walled garden terrace** W of the W addition, around (113-118, 172-179), with its curved parapet (massing notes).

### Facade-pass checks

- Renders `renders/f_front.png` (the head-on pano spot), `f_ne.png` (the NE pano spot), `f_se.png` (the driveway), `f_nw.png` (back) and `f_porch.png` (porch close-up). EEVEE, eye 1.6 m above `REF_terrain`. They match the Street View bays, porch and dormers.
- Known artefact: the lidar-fitted wing E eave (fascia bottom 12.32) and the canopy top (12.36 at u 128.7) intersect a few centimetres along v 175.55-178.0. The canopy covers it from the street.
- `hero.mjs verify --accept-iou` (same waiver): roof median 0.06 m, p95 0.171 m, bias +0.037 m, model-only cells 0. Tolerant IoU 0.5845 (up from 0.5657), iou_osm 0.655, ok true. The only missed target is the tolerant IoU (waived).
- `hero.mjs stats`: 4,878 triangles, 48 objects, 8 materials, SHADOW 220 tris (massing), COLLIDER 2,662 tris, all checks ok.

## Changes in the export pass (2026-12-13, see REVIEW.md "Fixes after review")

- `M_Wing_DormerE` and `M_Main_DormerE` are flat-topped box dormers (tops z 14.50 / 17.00) with dark caps, not gables.
- `M_Wing_Roof` is split at v 175.55 into `M_Wing_Roof` and `M_Wing_RoofN`; the N piece has no E overhang (it ends at
  the wall line under the porch hood). The massing now has 16 objects.
- The porch canopy (`M_Porch_Roof`, built by facades.py) is a concave hood from z 12.75 at the wall to 11.90 at the E edge.
