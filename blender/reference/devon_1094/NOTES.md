# 1094 Devon Road (`devon_1094`, OSM way/27643505): massing notes for the facade pass

CMU-owned house. The workflow brief gives 1912, two storeys, brick, about 161 m² footprint, about 10 m tall. OSM tags
are only `building=yes`, `name=1094 Devon`. Devon Rd is not in our OSM extract. It is the cobbled street that runs
NNE-SSW along the **ESE side** of the house (DEM z 28.3-29.8 at x 390-398). The house **faces ESE onto Devon Rd**. The
Greek Quad / Morewood Pl is behind it to the W and NW. Street View (Jun 2019) labels the pano in front "1094 Devon Rd".
The neighbours across and along Devon Rd are private houses. I found no architect or drawings.

The house is a **red-brick American Foursquare / Prairie house**:
- a broad **hipped roof** (salmon-red, about 30 deg) with **deep bracketed eaves** (0.9 m, white soffit and fascia,
  white scroll brackets). The roof is cut off by a **low white membrane deck** (a 7-8 deg hip with a short ridge);
- a **semicircular white columned entrance portico** with a flat roof, left of centre on the front;
- three small hipped dormers (S, W, N slopes) and five chimney stacks;
- a one-storey flat-roofed rear projection on the W side;
- a **detached brick garage** with a front gable just N of the NW corner. It is not in OSM, but the lidar shows it
  clearly and it is modelled here as well (see Uncertainties).

Sources:
- USGS 3DEP 2024 lidar (ref.json).
- Google Street View, Jun 2019: head-on from Devon Rd (pano near 40.44520, -79.94084, heading 290), from the SE in
  front of 1091 (heading 310-320) and from the NE in front of 1085 (heading 230).
- Google top-down and 3D obliques. The 3D mesh is coarse, but it shows the red hip, the white deck, the dormers, the
  stacks and the garage.

Google imagery is reference only.

## Frame

Grid **G** is rotated **-23.55 deg** (CW) about O = (380, 22.7):
`u = (x-380)cos + (y-22.7)sin + 380`, `v = -(x-380)sin + (y-22.7)cos + 22.7`.
- **+u is ESE (the front, toward Devon Rd)** and **+v is NNE (toward the garage)**. World direction of +u =
  (0.917, -0.400). The front faces compass heading ~114 deg.
- All four hip planes ascend within 0.9 deg of the grid axes.
- The garage uses its own grid **GG**, rotated **-27.45 deg** about the same O. Its roof planes ascend at 86.1 / -93.9
  deg in G.
- `src/massing.py` has `G()` and `GG()` (grid to world).
- The probes `src/grid.py` (z-max maps), `src/fit.py` (plane fits) and `src/walls.py` (wall returns) are plain python
  on `src/_pts.npy`. `src/audit.py` runs in Blender and is read-only.

**Ground** (DEM, NAVD88 − 272) slopes down to the S and W:
- N side 30.6-30.7;
- front lawn / portico 30.4-30.6;
- S wall from 29.4 (E end) to 28.5 (W end);
- SW corner 28.4;
- rear (W) from 28.6 (S) to 30.6 (N).

`z_base` is **27.87** (the lowest DEM within 1.5 m, 28.37, minus 0.5). Devon Rd is at about 28.3-29.0, and the front
yard is retained by two tiers of rough stone walls with concrete steps up the middle.

World corners of the main walls (G → world):

| Corner | u, v (G) | World |
|---|---|---|
| SW | 374.72, 16.00 | (372.48, 18.67) |
| SE | 385.65, 16.00 | (382.50, 14.30) |
| NE | 385.65, 28.12 | (387.34, 25.41) |
| NW | 374.72, 28.12 | (377.33, 29.78) |

**OSM vs measured.** The OSM outline (u 373.91-386.17, v 16.09-29.25) is roughly the roof outline shifted about
0.25 m N: its E and W lines are near the eaves, its S line is on the S wall, and its N line is 0.2 m beyond the N
eave. The measured walls enclose 10.93 × 12.12 = 132 m²; the eaves enclose 12.80 × 13.95 = 179 m².

## Measured volumes (`DEVON_1094_MASSING`, src/massing.py: 16 objects, 420 tris)

Hip planes are robust least-squares fits with median |residual| 0.017-0.028 m. The deck facets have median |res|
0.013-0.015. Edges are the last fascia returns and the p0.5 / p99.5 of the inliers.

| Object | Plan (G) | z | Notes |
|---|---|---|---|
| `M_Main_Walls` | u 374.72..385.65, v 16.00..28.12 | 27.87..36.16 | Brick box to the soffit. E wall from returns at u 385.42-385.69, W from 374.72-374.97, S from the v 15.92-16.35 cluster. N wall at v 28.12 by the 0.93 m overhang of the other sides (the N returns at v 28.26-28.46 are the chimney breasts, below) |
| `M_Main_Roof` | eave u 373.72..386.52, v 15.10..29.05 | soffit 36.17, fascia top **36.42**, deck curb **38.44**, ridge **38.80** | Hips: E 29.9, W 30.6, S 30.8, N 29.6 deg. They cross 38.44 at u 377.24 / 383.06, v 18.51 / 25.55. The deck facets (E 8.2, W 6.9, S 7.8, N 7.1 deg) meet in a ridge along v at u 380.15, v 21.40..22.65. Slots: 0 MAT_RoofTileRed hips, 1 MAT_RoofMembrane deck, 2 MAT_TrimWhite soffit / fascia (0.25 m) |
| `M_Dormer_S` | u 378.62..380.45, front v 16.00, back to v 17.93 | eave 37.70, top **38.05** | Small hipped dormer, roof 0.15 m overhang. Returns u 378.59-380.37, v 16.01-17.20, p90 38.03 |
| `M_Dormer_N` | u 378.45..380.60, front v 28.12 | top **38.08** | Returns u 378.53-380.50, v 26.92-28.23, p90 38.04, max 38.24. Google top-down shows a whitish face: probably a louvred vent or window |
| `M_Dormer_W` | v 21.12..23.30, front u 374.72 | top **38.05** | Returns u 374.58-375.88, v 21.22-23.21 |
| `M_Chimney_NW` | stack u 374.75..376.33, v 27.50..28.45; breast u 374.75..377.12, v 28.00..28.42 | stack top **39.70**; breast z_base..36.12 | Exterior breast on the N wall: returns at v 28.29-28.46, z 32.5-34.3, only at u 374.8-377.1 |
| `M_Chimney_NE` | stack u 381.31..383.03, v 27.45..28.45; breast u 381.40..383.55, v 28.00..28.42 | top **39.92** | Same, with returns at u 381.46-383.51. The tallest stack (Street View SE: right-hand stack behind the ridge) |
| `M_Chimney_SA` | u 377.72..378.58, v 16.05..16.85 | 35.57..**39.62** | Interior stack at the S wall line |
| `M_Chimney_SB` | stack u 380.45..381.57, v 15.58..16.50; breast u 380.50..382.60, v 15.58..16.10 | top **39.80** | Exterior breast on the S wall: returns at v 15.56-15.87, u 380.87-382.55. This is the tall chimney in the front Street View, on the left above the S eave |
| `M_Chimney_SC` | u 382.78..383.84, v 15.95..16.65 | 35.57..**39.55** | Interior stack at the S wall line, near the front |
| `M_Portico_Roof` | rectangle u 385.60..386.46 + half circle centre (386.46, **22.00**), r **1.80** (front at u 388.26, v 20.20..23.80). Moved by the facade pass from the lidar-only centre (386.39, 22.42), r 1.87: see Facades | 33.77..**34.32** | Flat-roofed entablature slab (white, 0.55 m). Roof returns z 34.06-34.45 |
| `M_Portico_Floor` | same plan | 30.11..31.05 | Raised floor / top step |
| `M_Rear_Wing` | u 373.15..374.77, v 20.60..27.00 | 29.26..**33.88** | One-storey rear projection. Flat roof returns z 33.70-34.00 (median 33.85) at u 373.21-374.73. Roof slot = MAT_RoofMembrane |
| `M_Garage_Walls` | GG u 371.80..377.40, v 29.28..34.04 | 30.17..33.34 | Detached garage, brick |
| `M_Garage_Gables` | same, triangles to the ridge | 33.33..35.97 | Brick gable infill, E (front, toward Devon Rd) and W |
| `M_Garage_Roof` | GG u 371.55..377.67 (rakes), v 28.98..34.34 | eave **33.50**, ridge **36.12** at v 31.66 | 44 deg gable, ridge along u. N plane 186 inliers (|res| 0.027). The S eave is hidden under the house's N eave and mirrored from the N eave. MAT_RoofShingle (dark grey), fascia MAT_TrimWhite |

Materials (shared names / colours):
- `MAT_BrickRed` (0.45/0.20/0.15): deep red brick on the walls, chimneys, dormer cheeks and garage;
- `MAT_RoofTileRed` (0.50/0.24/0.17): salmon-red roof. It could be clay tile or red asphalt shingle: check close up;
- `MAT_RoofMembrane` (0.82/0.82/0.80): white top deck, portico roof and rear wing roof;
- `MAT_TrimWhite` (0.86/0.86/0.83): soffits, fascias, brackets and the portico;
- `MAT_RoofShingle` (0.30/0.29/0.28): garage roof.

## Elevations (Street View Jun 2019: reference only)

Estimated levels (±0.2 m):
- front walk / lawn at the house 30.5;
- **ground floor about 31.2** (portico floor 31.05, one step up to the door);
- **2nd floor about 34.4**: the three small 2nd-floor windows sit just above the portico roof (34.32);
- soffit 36.17, fascia top 36.42.

The floor-to-floor height is about 3.2 m. A basement is probably exposed along the S and W walls, where the ground
falls to 28.5. That is unseen, so add a few small basement windows at most.

**E (front, u 385.65, v 16.00..28.12, 12.1 m), red brick, three bays, roughly symmetric about the portico.**

Listed S to N, i.e. left to right as seen from the street. The v positions are estimates (±0.3 m).
- **2nd floor:**
  - a wide double-hung window (white frame, about 1.3 m wide) at about v 17.2-18.6. Sill about 35.0, head about 36.0
    under the soffit;
  - centre: **three small round/segmental-arched windows** (about 0.6 × 0.9 m each) in a row over the portico, at
    about v 21.3-23.5. Their sill is a white band course just above the portico roof, at about 34.6;
  - a double-hung window like the S one at about v 25.4-26.8.
- **Ground floor:**
  - a paired double-hung window at about v 17.2-19.0, sill about 31.9, head about 33.6;
  - centre: the **entrance** behind the portico, at about v 21.7-23.1. It has a white door with **sidelights** and an
    **arched fanlight** above, in a white surround;
  - a **triple window group** (three tall white casements with transoms, almost French doors) at about v 24.4-27.0.
    Its head is about 33.6.
- **Portico:**
  - two white Tuscan columns at the front of the half circle, at about ±50 deg, and two engaged columns / pilasters
    at the wall;
  - a plain white entablature, 33.77-34.32, with the house number `1094` on its front face;
  - the floor at 31.05. Steps come straight down the front to the walk, then concrete steps with a black iron
    handrail go down through two tiers of stone retaining walls to the Devon Rd sidewalk. The retaining walls and steps
    are landscaping.
- **Eaves:** white scroll brackets, about 6-7 across the front and paired at the corners, under a white soffit. A
  downspout runs at each front corner.

**S (v 16.00).** Mostly hidden by trees in Street View (SE view).
- The **exterior chimney breast** (u 380.5-382.6) runs from the ground up through the eave. It is the tall chimney
  seen above the S eave from the street.
- Assume two double-hung windows per floor on each side of the breast, like the front.
- The basement is probably exposed (ground 28.5-29.4).

**N (v 28.12).** Distant Street View from the NE: two storeys of double-hung windows, about three per floor, and a
downspout near the front.
- Two exterior chimney breasts (u 374.75-377.12 and 381.40-383.55) stand 0.3 m proud of the wall. Put the windows
  between them, at about u 378-380.5 and 384-385.
- The side door probably faces the driveway / garage.

**W (rear, u 374.72).** Never seen. The **rear wing** (v 20.60-27.00, 1.6 m deep, flat roof 33.88) is probably a
kitchen / sunroom or an enclosed porch. Give it windows on its W face and a back door. Above it, put 2nd-floor
windows like the front.

**Garage (GG).** Red brick, like the house:
- front gable facing Devon Rd (E end, u 377.40), with a **white panel garage door** about 2.6 m wide and 2.2 m high,
  in a white frame;
- white fascia / rake boards and a dark grey shingle roof;
- its floor is at about 30.7 (the driveway from the NE).

## Roof elements

- **Main hip:** red, with white fascia and soffit. Hip lines run from the eave corners to the deck curb corners. The
  hip ridges could carry ridge caps in the roof colour.
- **Deck:** white membrane, a 7-8 deg low hip with a short ridge (v 21.40-22.65 at u 380.15, z 38.80). Google
  top-down shows the faint hip "X" on it. Give its edge a thin white or metal coping.
- **Dormers** (S, W, N): small hipped dormers with red roofs. Each faces out with a small window or louvred vent,
  about 0.9 × 0.6 m, sill about 37.0, in brick or white-trimmed cheeks.
- **Chimneys:** five brick stacks with tops 39.55-39.92, 2.5-3.1 m above the roof. Each could have a stone or
  concrete cap and one or two clay pots. Street View shows a pot on the S stack.
- **Portico and rear wing roofs:** flat, white.

## Lidar check (`hero.mjs verify`, `src/audit.py`)

- `iou_lidar_tolerant` **0.631** misses the 0.95 gate, so the export needs `--accept-iou`.
  `cells_model_only_beyond_1m` is **0** and `cells_lidar_only_beyond_1m` is 169.
- audit.py classifies all 169 lidar-only cells. **None is inside the model or the OSM outline**, and none is in a
  neighbour.

  | Class | Cells |
  |---|---|
  | multi-return tree crowns | 141 |
  | crown tops more than 6 m above ground, off the house | 8 |
  | shrub / low-canopy cells | 20 |

  The crowns are the big trees S and SW of the house (z 40-42) and W / NW of it (z 42-47), plus the trees over the
  front yard. The shrub cells include an irregular band 4-5 m tall just W of the rear wing / S of the garage
  (u 369-373, v 27-29.5, mixed z 32.0-35.9). I read it as a hedge or shrubs, not a structure.
- Roof fit: `roof_residual_median_abs` **0.038**, `roof_residual_p95_abs` **0.236**, bias −0.037,
  `cells_compared` 66. All roof targets are met.
- **Raw-point roof check** (audit.py, 3958 returns over the model within 1.5 m of its top): median |res| **0.038 m**,
  p95 **0.178 m**, bias +0.017. The model is more than 0.3 m above 104 returns: hits on chimney sides and on the
  eave / portico edges.

- **Massing re-check, 2026-12-11 (workflow relaunch).** I reused the earlier massing without changing it. `hero.mjs verify`
  on the current blend gives the same numbers as the facade and review passes: iou_lidar_tolerant 0.6397, median 0.039,
  p95 0.236, 66 cells, 165 lidar-only cells, 0 model-only cells. `hero.mjs stats` passes: 3,786 tris, SHADOW 418,
  COLLIDER 2,824. I also checked the returns 0-2.5 m outside the eaves myself (leaving out the portico, rear wing and
  garage). They are all spread in z (std 1.2-2.2 m), and none is planar. The densest cluster is in front of the S half of
  the front (u 386.5-388.6, v 16-20, z 31.5-35, ground 30.4). Its plane fit has a median |res| of 0.5 m and there are no
  ground returns under it, so it is a dense shrub or small tree crown and not a porch roof. The `--accept-iou` waiver in
  REVIEW.md still applies.

## Uncertainties

- **Garage.** It is not part of the OSM way, but it is a real CMU-property structure that the lidar shows plainly.
  It is modelled as its own volume: there is no OSM building there to hide.
  - Its S eave sits under the house's N eave, so the S half is mirrored from the N plane.
  - The gap between the garage S wall and the house N wall is about 0.8-1.0 m in the model. Google top-down shows the
    roofs almost touching.
  - Drop the garage if the integrate step prefers one building per OSM way.
- **N wall line (v 28.12)** is inferred from the overhang on the other three sides. The only N returns are the two
  chimney breasts (outer face 28.42).
- **Rear wing:** its extent and use are from the flat-roof returns alone. It is never seen. It may be an open porch
  on posts rather than an enclosed room.
- **Chimney SA / SC** are interior stacks at the wall line, from roof returns only. Whether they have exterior
  breasts is unknown: no returns outside the S wall there.
- **Roof material:** red tile or red shingle. The colour is from Google imagery.
- Window and door positions are estimated from oblique Street View (±0.3 m in v, ±0.2 m in z).

## Facades (src/facades.py, facade pass 2026-12-10)

`src/facades.py` re-runs `massing.py` (no verify / save) and rebuilds every other child collection of `DEVON_1094`:
`_FACADE_E/S/N/W`, `_FACADE_GARAGE`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL` and `_SIGN_DETAIL`. It then adds box UVs
(1 unit = 1 m), runs the lidar check and saves. Backups: `src/massing_prefacades.py.bak` and `src/_pre_facades.blend.bak`.
- Every house wall gets a brick skin 0.10 m proud of its massing face, split around the three exterior chimney
  breasts and the rear wing. Openings are recessed back to the glass at 0.03 m. The massing (420 tris) stays the
  shadow / collider source.
- **3786 triangles**, 40 objects, **8 materials** (the pack limit, one primitive per material): the five massing ones plus
  `MAT_Glass`, `MAT_Concrete` and `MAT_TrimDark` (shared names and values).
- Window frames, brackets, downspouts, gutters, hip caps, the deck coping, the portico cornice, the lantern, the
  dormer fronts and the garage trim are `cm_collide = 0` detail (`_TRIM_DETAIL`). `hero.mjs stats`: ok; shadow 418
  tris, collider 2824.

**Street View (Jun 2019, reference only).**
- Head-on, pano jXiAEaDBbpphP9Rr1_IFgw on Devon Rd. I solved its camera on the two front wall corners, the SE eave end
  and the two S chimney tops (residuals <= 2 px): eye (400.72, 15.85, 30.73), i.e. G (401.7, 24.7), heading 291.1,
  pitch 2, f 637 px on a 1536 px frame. Wall-plane positions are the image rays cut with the front wall (u 385.65);
  about +-0.1 m across, +-0.2 m up.
- SE, pano GVJBzfJLH3aQYmNfn0Y3AA in front of 1091, heading 320: the front obliquely, the SE downspout and brackets.
  The S wall is behind the trees.
- NE, pano -tY8Xc0eMGc_-jVG1U425A in front of 1085, heading 240: the N wall between the breasts, the N dormer, the NE
  downspout and the garage front.
- Compared with `render_view.py` renders from the same spots (`renders/facades/_views.txt`; `fac_front.png`,
  `fac_front_zoom.png`, `fac_se.png`, `fac_ne.png`). The solved head-on camera puts the model's corners, eave,
  chimneys, garage and every front opening on the photo's.

**Massing change: portico.** The front is symmetric about **v 22.0** (2nd-floor windows 18.54-19.82 / 24.23-25.48,
arched trio centred 22.0, door surround 21.08-22.57). The photo's columns sit about 0.5 m S of the lidar-centred
semicircle (v 22.42), whose N edge (24.28) runs under the big street tree. The portico is now centred at v 22.00, with
r 1.80 and uc 386.46, keeping the lidar front edge (u 388.26). The S edge 20.20 is 0.35 m past the lidar p0.5. The lidar
check is unchanged by it.

**E front (u 385.65)**:
- 2nd floor: two 1-over-1 double-hung windows at v 19.17 / 24.87, 1.26 m wide, z 34.45-36.00 (heads just under the
  soffit), white frames and stone sills.
- Three round-headed windows over the portico at v 20.73 / 22.00 / 23.27, 0.68 m wide, sill 35.20, crown 36.04. They
  have brick arch heads, white frames and a meeting rail.
- A white band course v 19.90-24.10, z 34.98-35.15, with six corbel blocks under it at the piers.
- Ground floor:
  - S window v 18.65-19.75, z 31.55-33.00, with a 3-light prairie transom over a bar at 32.58.
  - N triple window v 24.21-26.77, z 31.45-33.00, three lights with a 9-light transom row.
- Entrance at v 21.25-22.75. The opening is 31.20-32.63 with an arched fanlight to 33.38 and radial muntins. It has a
  white door with a large glass light under a wrought-iron grille, glazed sidelights over low panels, white
  pilasters, and a marble threshold one step above the portico floor (31.05).
- Downspouts at both front corners. Scroll brackets in pairs near the corners at v 16.30 / 17.60 (head-on) and
  symmetric at 26.40 / 27.82.

**Portico** (`_ENTRY`):
- Four Tuscan columns with plinth, tapered 12-sided shaft, echinus and abacus: two at the front (+-50 deg) and two at
  the sides by the wall.
- Cornice lip and architrave fillet rings on the massing entablature.
- A hanging lantern.
- **`SIGN_1`** text `1094` on the entablature front: a 0.34 x 0.14 m panel at z 33.98-34.12. The numerals are small and
  dark in the photo.
- Four concrete steps straight down the front to the walk (30.40), 0.162 m risers, 1.7 m wide. The long stair and
  the stone retaining walls down to Devon Rd are landscaping.

**N wall (v 28.12)**, NE view:
- Narrow 2nd-floor window (0.75 m) and a small ground window at u 384.60, between the NE corner and the NE breast.
- Between the breasts: two narrow 2nd-floor windows at u 380.65 / 379.05 (0.70 m), a small ground window at u
  380.70, and a 2-light window with a transom at u 378.40.
- White downspouts at both corners. Brackets at u 385.40 / 380.10 / 378.10; the NW corner has the breast.

**S wall (v 16.00)**: hidden by trees, **ASSUMED**.
- One window a floor at u 376.20 / 379.55 / 384.70, clear of the interior stacks SA / SC and the SB breast.
- Two basement lights (ground 28.6-29.0).
- Corner downspouts and brackets.

**W rear (u 374.72)**: never seen, **ASSUMED**.
- 2nd floor windows at v 18.30 / 22.10 / 25.60.
- A ground window and a basement light at v 18.30.
- A small window N of the wing.
- **Rear wing**: three 1.35 m windows on its W face, one on the S face, a glazed back door on the N face with a
  three-riser concrete stoop (yard 30.60), and a white fascia band round the flat roof.

**Roofs** (`_ROOFS` / detail):
- Chimneys: a brick corbel course 0.45 m under the top and a stone cap within the measured top; a clay pot on the SB
  stack (head-on).
- Hip caps in the roof colour, a white coping round the membrane deck, and a white K-gutter on all four eaves.
- Dormers: white painted fronts with a 2-light window (NE view: the N dormer; Google top-down: whitish fronts).

**Garage** (`_FACADE_GARAGE`, grid GG), NE view and head-on:
- White 4-section panel door at v 30.43-33.18, 2.25 m tall from the driveway (DEM), in a white casing.
- A square louvred vent under the E gable apex.

**Lidar check after facades** (`hero.mjs verify`):
- `iou_lidar_tolerant` **0.6397** (was 0.631) and `cells_lidar_only_beyond_1m` 165 (was 169); the gate is still
  missed, so it is still trees.
- `roof_residual_median_abs` **0.039** (was 0.038), p95 **0.236** (unchanged), bias -0.037.
- `cells_model_only_beyond_1m` **0**. `iou_osm` 0.7018 (was 0.7098), model_max_z 40.02 (the SB pot).
- The hip caps and coping first raised the median to 0.043. Lowering them into the surface brought it back to 0.039.
- `hero.mjs verify` still exits 2 on the IoU gate. Export needs `--accept-iou` with the tree reason above.

**Open for review**:
- S / W / rear-wing openings are assumed.
- Roof material (tile vs shingle).
- The portico shift (lidar vs photo).
- The dormer fronts may be louvred vents rather than windows.
- The garage S side is unseen.

### Facade re-run, 2026-12-11 (workflow relaunch)

I kept the facade pass above as it was and applied the REVIEW.md fixes that live in this lane's scripts, then re-ran
`src/facades.py` (which re-runs `massing.py`) and saved. Backups: `src/facades_prefix2.py.bak`,
`src/massing_prefix2.py.bak`, `src/_pre_fix2.blend.bak`.
- **#1 chimney caps (MEDIUM):** cap tops end at `stop + 0.01`, and the SB pot starts there too. No more z-fight with
  the stack tops (`renders/facades/fix2_chim.png`).
- **#3 garage door:** widened to GG v 30.28-33.33 (3.05 m, same centre and head). With its casing it is now about 67% of
  the 4.76 m gable front, as in both panos.
- **#4 coplanar slivers:** in `massing.py` the garage gable prism starts at the wall top (`z_eave - 0.16`). The
  rear-wing fascia bands no longer overlap: the S and N bands start at the wing's W face and the W band wraps both
  corners (`fix2_wing.png`).
- **#5 lantern:** it now hangs 0.08-0.40 m under the portico ceiling, so the fanlight's radial muntins are clear from the
  walk (`fix2_walk.png`).
- **#6 arched windows:** the reveal ring is white and there is a 0.06 m white archivolt round each head, so they read
  white-trimmed as in the head-on pano.
- **#2 `SIGN_1` colour** is still for the integrate step (shared `data/signs.json`; entry text in REVIEW.md).

Compared again with the solved head-on, SE and NE Street View cameras (`fix2_front`, `fix2_front_zoom`, `fix2_se`,
`fix2_ne`). Nothing moved apart from the parts listed above.

After the re-run (`hero.mjs verify` / `stats`), the lidar numbers are the same as before:
- iou_lidar_tolerant 0.6397 (the gate still needs the tree waiver), iou_lidar 0.4978, iou_osm 0.7018;
- roof median 0.039 m, p95 0.236 m, bias -0.037, 66 cells;
- 165 lidar-only cells, 0 model-only cells; model_max_z 40.02;
- stats ok: **3,834 tris** (was 3,786), 40 objects, 8 materials, SHADOW 418, COLLIDER 2,897.
