# Greek Quad house way/27630031 (Delta Delta Delta + Alpha Chi Omega): massing notes (for the facade pass)

OSM way/27630031 (`building=yes`, no name or address tags). Collection `GREEK_HOUSE_27630031`, massing in
`GREEK_HOUSE_27630031_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630031.blend --python blender/reference/greek_house_27630031/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were made fresh with
`hero.mjs ref` / `hero.mjs blend` at the start of this pass.

Analysis scripts (all in `src/`, numpy on `ref.json`, grid G below): `look.py` (1 m z grid, writes `_pts.npy`),
`orient.py` (frame fit), `edges.py` (roof edge extremes per strip), `pick.py` (stats / list of raw points in a box),
`zgrid.py` (max-z grid of any box, any step), `lidar_only.py` (classifies every lidar-only cell of the IoU check).

## Identity (put this in the manifest name)

- Google Maps pins **two sorority chapters on this one building**: "Delta Delta Delta" over the W / middle part and
  "Alpha Chi Omega" over the E end (both seen in top-down and obliques; no sign was readable in Street View, Nov 2020).
- CMU Fraternity & Sorority Life history: Delta Delta Delta moved onto the Greek Quad on 1 Aug 2009, into Kappa Delta
  Rho's vacated facility at **1071 Morewood Ave**. The CMU housing Greek Quad page lists 1069 Morewood Ave among the Quad
  addresses; a Foursquare listing (unverified) puts Alpha Chi Omega at **1069 Morewood Ave**. So this is the
  1069 / 1071 Morewood Ave duplex chapter house. Which half belongs to which chapter is only from the pin positions
  (Tri Delta W, Alpha Chi Omega E): treat it as likely, not confirmed.
- Suggested manifest name: **"Delta Delta Delta & Alpha Chi Omega (Greek Quad)"**.
- No architect / year found. Style: plain late-1950s / 1960s-type dormitory block (flat roof, red brick, punched
  aluminium windows), like the neighbouring Kappa Alpha Theta and Sigma Nu houses on the Quad.
- Sources (published, for the manifest):
  - https://www.cmu.edu/fsl/about/history.html (Tri Delta into 1071 Morewood Ave, 2009)
  - https://cmu.edu/housing/our-communities/greek-housing/greek-quad.html (Greek Quad addresses incl. 1069 / 1071)

## Site

North of Alumni House (way/27630034, hero), between Kappa Alpha Theta (way/27630033, W, across a service gap) and
Morewood Place (E). The long **front (S-SW) faces a gravel / mulch parking lot** with reserved-parking signs, reached
from Morewood Pl; the **back (N-NE) faces the Greek Quad lawn**. On the E side, along Morewood Pl, a paved plaza with
brick planter walls, a picnic table and steps leads to the entrance under a canopy in the rear block's E recess.

## Google Maps survey (one render-lock burst, viewed only)

Top-down, obliques from headings 23, 113, 203 and 338 (68 and 293 would not load), Street View from the front lot
(heading 23, Nov 2020) and from Morewood Pl at the SE corner (headings 293 / 315 / 15, Nov 2020).

- **Front (S-SW, the lot), Street View:** red / orange-red **common-bond brick**, flat roof with a thin **light
  metal coping**. Three full storeys of punched windows over a **basement half out of the ground** (small low windows,
  louvres, AC units, an electrical box, conduit). Windows are single aluminium sliders / hoppers, about 1.2 x 1.0 m,
  many with window AC units. Layout W to E: the **W end bay** (steps 0.4 m forward) with one narrow tall window per
  floor near its W edge; then 4 window columns (paired: 2 + 2); the **brick chimney stack** (about 2.1 m wide, 1 m
  proud, full height, rising 1.5 m over the coping, with a dark vertical conduit beside it); then 4 window columns
  (2 + 2 with a wider gap); then the **E end bay** (steps forward) with one window per floor plus a narrow window near
  its E edge. A **white exhaust duct** comes over the coping at each end bay (u 270.5-272 W, 295.8-297.3 E) and drops
  down the face with an elbow and a round cap at about the 2nd-floor head (z ~23.5-24.5): model as facade detail.
- **E end wall (Morewood Pl):** almost blank brick, **one small window on the 2nd and on the 3rd floor** in the S third
  of the wall, a stone / concrete plaque at about z 20.5 near the middle, metal coping. The **E lean-to** (`M_Shed_E`)
  against its S part: brick walls, mono-pitch **dark red roofing**, a vertical-board timber gate facing S, a wall light.
  A blue recycling bin stands at the wall.
- **Rear block E face (in the recess N of the main bar):** **cream / beige panels** (precast or painted block) between
  windows on the 2nd and 3rd floors, brick piers either side, a full-height **narrow vertical glass strip** (stair) at
  the N end of the recess, a **glazed aluminium entrance** at ground level under a **dark flat canopy**
  (`M_Canopy_E`). Steps with steel handrails rise from the plaza to the entrance.
- **W end:** brick, the **W lean-to** (`M_Shed_W`, mono-pitch red roof, white door facing S) between this house and
  Kappa Alpha Theta's E wall.
- **Back (N-NE, the quad), obliques 203:** the rear block in the middle with brick and windows on 3 floors; the main bar
  N face either side with punched windows; trees close in on the NW and NE corners.
- **Roof:** light grey membrane, streaked dark round the middle; two exhaust fans (`M_RTU_W` / `M_RTU_E`) with their
  white ducts, two small vents near the rear block (z 28.9-29.0, not modelled), the chimney top.

## Frame

Grid G: TH = **-24.3 deg** (clockwise from east).
- u = x cos + y sin runs **along** the front (ESE). Larger u is east (Morewood Pl).
- v = -x sin + y cos runs **from the front lot to the quad** (NNE). Larger v is the back.
- Inverse: x = u cos - v sin, y = u sin + v cos.

The OSM outline is at -23.0 deg; at -24.3 the lidar roof edges are straightest (`orient.py`: S edge sd 0.04 m, W 0.06,
E 0.08 vs 0.17 / 0.10 / 0.10 at -23.0). The OSM rear block is also offset about 3.5 m W of the lidar one.

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Main` | u 268.30..299.40, v 126.35..138.45 (31.10 x 12.10 m) | ground-1 (16.26) → **28.42** | `edges.py`: W edge u 268.30-268.46 (v 126-138, ~580 returns per m), E 299.2-299.4, S face of the middle (u 272-295) v 126.26-126.43, N face v 138.2-138.6. Roof membrane 28.37 (p25-p75 28.35-28.40 over 5,100 points), coping 28.45-28.6. |
| `M_Bay_W` / `M_Bay_E` | u 268.30..271.95 / 295.45..299.40, v 125.95..126.40 | same | the end bays step 0.4 m forward: S edge v 125.80-126.03 over u 268.3-271.75 and 295.5-299.25. |
| `M_Rear` | u 276.85..290.65, v 138.35..143.95 | ground-1 (16.26) → 28.42 | neck: W edge 276.78-276.99, E 290.58-290.80 over v 138.5-143.5. |
| `M_Rear_N` | u 276.25..291.35, v 143.90..147.80 | same | wider N part: W 276.15-276.40, E 291.23-291.43 over v 144-147.5; N edge 147.6-147.8, coping there 28.65. |
| `M_Canopy_E` | u 290.60..292.50, v 143.00..147.60 | 21.05 → 21.42 | 141 points z 20.98-21.45 (p50 21.28) E of the rear block; the entrance canopy (Street View). |
| `M_Chimney` | u 282.85..284.95, v 125.10..127.00 | ground-1 → **29.88** | 77 points z 29.3-29.94 (p50 29.80), S edge v 125.04-125.28 (1.05 m proud of the front). |
| `M_RTU_W` / `M_RTU_E` | u 271.00..273.00 / 294.50..296.50, v 129.6/129.8..133.25 | 28.32 → 29.72 | `zgrid.py` 0.5 m: boxes at 29.55-29.72, fan hoods to 29.96 / 30.10. |
| `M_Duct_W` / `M_Duct_E` | u 270.55..272.00 / 295.80..297.25, v 126.25..129.6/129.8 | 28.32 → 29.30 | ducts from the fans to the front coping, 29.1-29.4 (the E one runs diagonally, one box). |
| `M_Shed_W` | u 262.70..268.35, v 125.80..130.95 | ground-0.5 (15.09) → 19.95 (outer) / **20.45** (at the wall) | 367 returns, roof rising from 20.0 at u 263 to 20.4 at u 266.5; mono-pitch toward the W. |
| `M_Shed_E` | u 299.35..301.95, v 125.90..132.05 | 18.47 → 21.85 (at the wall) / 21.15 (outer) | 192 returns falling 21.8 → 21.15 eastward. |

13 objects, 156 triangles. Materials: `MAT_BrickRed` (all walls, chimney, lean-to walls), `MAT_RoofMembrane` (roof tops),
`MAT_MetalPanel` (fans, ducts), `MAT_RoofShingle` (dark red lean-to roofs), `MAT_MetalDark` (entrance canopy). The
facade pass should add the coping as its own light metal strip (top 28.5-28.6, about 0.3 m deep) on every roof edge.

**Grade** (DEM): front lot 17.2 (W end) / 17.9 (middle) / 19.0 (E end); E side along Morewood Pl 19.1; N (quad) 18.0 (W)
/ 17.7 (rear block) / 18.8 (rear block E, at the entrance). W gap 18.1.

**Floor levels (estimate from Street View proportions, for the facade pass to check).** Basement floor about 16.8 (its
windows sit just above the front grade), 1st floor about **19.4**, 2nd about **22.4**, 3rd about **25.3**, roof 28.42:
floor-to-floor about 3.0 m, parapet about 0.5 m above the 3rd-floor ceiling. Window heads about 0.5 m under the next
floor; the top row's heads are about 1.0 m under the coping.

Key world points (x, y):

| Point | x, y |
|---|---|
| Main bar corners SW / SE / NE / NW | 296.36, 4.38 / 324.70, -8.42 / 329.85, 2.98 / 301.50, 15.77 |
| Rear block N corners NW / NE | 312.60, 21.02 / 326.36, 14.81 |
| Chimney front face centre | 310.23, -2.81 |
| Entrance canopy centre | 325.83, 12.31 |
| W / E lean-to centres | 294.82, 7.77 / 327.14, -6.17 |
| Roof centre | 313.84, 5.32 |

## Lidar check (`hero.mjs verify`, report `hero/verify.json`)

- `roof_residual_median_abs` **0.02** (target 0.15), `roof_residual_p95_abs` **0.08** (target 1.0), bias +0.01; 271
  cells compared.
- `iou_lidar_tolerant` **0.809**, waived with `--accept-iou` (reason stored in verify.json `iou_waiver`): all 152
  lidar-only cells are vegetation (`lidar_only.py`): 129 are tree crowns with a median point spread of 5.6 m and median
  top 31.5 (the two big trees off the NW and NE corners of the rear block, u 263-300, v 140-153, to z 34), the rest are
  canopy-edge cells with no or low returns, a tree / shrub in front of the entrance plaza (u 293-301, v 141-143,
  z 23-25.3), a small tree N of the rear block (u 282-286, v 151-152, z 24), and wall-face returns of the W duct drop.
- `cells_model_only_beyond_1m` **2** (target 0): both are the outer half of the E lean-to (DSM - DEM 1.8-2.4 m, under the
  2.5 m structure mask). The lean-to is real (Street View, 192 returns), so it stays.

## Uncertainties

- Which chapter is in which half (see Identity). The interior party wall between the halves is not visible outside.
- The N (quad) elevation and the W end wall were only seen in Google 3D obliques, not Street View: window counts there
  are the facade pass's best reading of the mesh.
- Floor levels are estimates (no drawings found).

## Facades (`src/facades.py`)

Re-runnable: `"<blender.exe>" -b blender/greek_house_27630031.blend --python blender/reference/greek_house_27630031/src/facades.py`.
It re-execs `massing.py` (no verify / save), rebuilds every other child collection of `GREEK_HOUSE_27630031`, adds
box UVs (1 unit = 1 m), runs the lidar check and saves. Every elevation is a brick (or cream panel) skin 0.12 m proud of
its massing wall, walked round the 16-edge outline, with recessed openings (reveals back to the glass plane 0.03 m out),
so the massing stays the shadow / collider source and the lidar fit is unchanged.

- Collections: `_FACADE_S` (front + end-bay fronts and returns), `_FACADE_E` (E end wall, rear neck / N block E faces,
  `F_ShedE_screen`), `_FACADE_N`, `_FACADE_W`, `_ROOFS` (`F_Roof_detail`: duct hoods, chimney cap and conduit, roof
  vents, lean-to doors / gate, `cm_collide = 0`), `_TRIM_DETAIL` (window frames, sills, AC units, louvres, masts,
  exhaust caps, copings, door frames, `cm_collide = 0`).
- Levels from the front-lot Street View (Nov 2020, ~31 px/m): window rows (sill-head) 3rd 26.36-27.32, 2nd 23.65-24.68,
  1st 20.65-21.71, basement 18.07-18.94 (clipped to 0.08 over grade); end-bay stair half-landing windows 24.90-26.10 and
  22.10-23.40; rear neck rows ~0.4 m lower than the front (26.10-27.20, 23.20-24.30); end-wall windows 26.75-27.70,
  24.05-25.10.
- Front: upper floors 1 + pair + 1 per half (u 272.95, 276.45, 278.45, 282.05 | 285.75, 289.00, 291.00, 294.55), 1st floor
  3 per half plus a narrow window behind each round white wall exhaust cap (u 272.35 / 295.05, cap centre z 22.2), basement
  windows and dark louvres, 6 window AC units, two electrical service masts with meter boxes (u 273.6 / 293.8), the chimney
  with a dark conduit on its E edge. Aluminium sliders: white frames with one centre mullion, brick rowlock sills.
- E end wall: blank brick with one small window on the 2nd and 3rd floors at v 130.4. The E lean-to has its timber gate
  on its **E** face at the N end (v 130.7-131.9) and a free-standing brick screen wall continues N from it (v 132.05-133.7,
  ~1.9 m). W end wall: mirror of the E one; the W lean-to has a white door on its S face (u 265-266).
- Rear recesses (main-bar N faces either side of the rear block, and the neck E / W faces): brick to 21.6, cream panels
  (`MAT_CastStone`) above, two window columns on the N faces (u 294.30 / 297.40 E, 270.30 / 273.40 W), one window per floor
  on the neck faces, a dark-framed glazed storefront at grade (v 139.1-143.7). N block E / W faces: full-height stair
  glass strip (v 144.25-145.35, 21.75-27.90) with the entrance below: E glazed double door under `M_Canopy_E`, W single
  door (assumed mirror).
- Rear N face (quad): three window columns on three floors (u 279.5, 283.8, 288.1), assumed; it is behind trees.
- Copings: dark metal box 28.30-28.56 on every roof edge, 0.30 m in over the roof and 0.04 m past the skin.
- Materials: `MAT_BrickRed`, `MAT_CastStone`, `MAT_GlassDark` (double-sided), `MAT_MetalDark`, `MAT_MetalPanel`,
  `MAT_RoofMembrane`, `MAT_RoofShingle`, `MAT_WhiteMetal`: 8, the pack cap. No signage is readable on the building, so
  there are no `SIGN_` panels.
- Result: 47 mesh objects, 3,832 triangles; lidar check unchanged (roof median 0.02, p95 0.08, IoU tolerant 0.818
  waived for trees, 2 model-only cells = the E lean-to).
