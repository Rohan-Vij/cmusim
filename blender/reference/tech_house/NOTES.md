# Tech House (OSM way/27591602), slug `tech_house`

## Identity

- OSM tags: `building=residential`, `residential=university`, `operator=Carnegie Mellon University`,
  `name=Tech House`, GNIS 2430810. The task notes give 31 Roselawn Terrace, built 1940, 2 storeys, masonry,
  part of the Roselawn Houses, about 292 m2 and about 9 m tall. Ground 24.3 + 9 = 33.3, which matches the lidar ridge
  (33.36).
- It is a detached house at the E end of Roselawn Terrace, past the end of the Roselawn rows. Its W front faces the
  street's turning area, and the drive and parking court are on the N. Google labels it "Tech House".
- A web search found no published page about Tech House itself. The CMU housing and conferences pages cover only the
  Roselawn rows. Sources for the manifest:
  - https://www.cmu.edu/housing/our-communities/residences/roselawn.html (context only)
- No sign or lettering was seen, so there are no `SIGN_` panels yet.

## Frames

- W (world): X east, Y north, Z = NAVD88 - 272.
- G (grid): rotated +28.55 deg, the same grid as the Roselawn rows (`mm_house_27591588`).
  - u = x cos + y sin, v = -x sin + y cos.
  - +u = ENE, toward the garage. +v = NNW, toward the parking court.
  - All edges below are in G. `src/massing.py` has the `G(u, v)` helper.
- The OSM outline is an L: u 397.1-409.0 x v -615.7..-604.15, plus an E arm u 409-416.2 x v -609.75..-604.2. It sits
  about 0.5-1 m E of the lidar and is too short on the garage. Every edge below comes from raw lidar returns.

## Massing (TECH_HOUSE_MASSING, 8 objects, 104 tris)

| Object | Extent (G) | z | Evidence |
|---|---|---|---|
| `M_Main_Walls` | u 397.10..405.60, v -614.80..-605.15 (8.5 x 9.65 m) | 22.98 -> 30.62 | W and N walls from oblique wall returns. E: the wing roof is seen under the main eave down to u 405.64. S assumed (canopy). |
| `M_Main_Roof` | eaves u 396.35..406.85, v -615.30..-604.50; ridge along v at u 401.60, v -610.32..-609.77 | soffit 30.60, eave 30.82, ridge 33.36 | Four hip planes (`src/planes.py`), 25.7-26.5 deg, 228-491 inliers each, median abs res 0.024-0.034 m. A near-pyramid. |
| `M_Dormer_W` | u 396.88..400.70, v -611.15..-609.05 | face top 32.45 -> back 32.92 | Shed dormer on the W slope: 64 returns 1.0-1.5 m over the plane. Face edge at u 396.9; it dies into the slope at u ~400.6. |
| `M_Chimney` | u 402.20..402.90, v -611.25..-610.05 | -> 34.15 | 14 returns z 33.4-34.2, just SE of the apex. Brick (assumed). |
| `M_Wing_Walls` | u 405.55..409.25, v -614.75..-604.70 | 22.98 -> 27.67 | One storey along the whole E wall. Walls 0.35 m in from the wing eaves (assumed). |
| `M_Wing_Roof` | eaves u 405.60..409.60, v -615.10..-604.35; level ridge against the main E wall, v -610.35..-608.53 | soffit 27.65, eave 27.85, ridge 28.64 | Low hip, about 11 deg E and 10 deg N/S (`src/wing.py`, 560 returns, median abs res 0.027). |
| `M_Garage` | u 409.20..417.05, v -611.00..-604.05 (7.85 x 6.95 m) | 22.98 -> 26.36 | Flat roof: 771 returns, p10/50/90 26.24/26.34/26.49, slightly crowned. Its W end runs in under the wing eave to the wing wall. |
| `M_Entry_Hood` | u 396.10..397.10, v -614.30..-611.50 | 27.95 -> 28.60 | 13 returns z 28.0-28.65 just under and outside the W eave, the hood over the W front door. |

- Base 22.98 = lowest DEM within 1.5 m of the garage (23.28) - 0.3.
- Grade:
  - Main block: 23.9 (E side) to 24.8 (W side). Grade falls to the E.
  - Wing: 23.7-23.9.
  - Garage: 23.3-23.8. The drive to its N door is at about 23.4-23.7.
  - The yard S of the house rises to 25-27 (bank).
- First-floor level is not measured. With grade at 24.6-24.8 on the W front, a door sill around 25.0-25.2 (one or two
  steps) is likely.
- Floor heights (estimated): two storeys between FF about 25.1 and the soffit at 30.60, so about 2.75 m each. The
  garage and wing are one storey.

World corners of the main walls:

| Corner | World (x, y) |
|---|---|
| SW | 642.64, -350.26 |
| SE | 650.11, -346.19 |
| NE | 645.50, -337.72 |
| NW | 638.03, -341.78 |
| House centre | 644.30, -343.89 |
| Garage NE | 655.03, -331.28 |
| Garage SE | 658.35, -337.38 |
| W door | about 641.29, -348.83 |

## Verify (hero/verify.json, IoU waiver passed)

- Roof residual against the DSM:
  - median abs 0.19, p95 0.30, bias -0.156, over only 22 cells (the canopy and the 1 m step mask hide the rest).
  - Both misses are DSM artefacts. The 1 m max-surface DSM takes the highest point in each cell. On the 26 deg hip that
    sits 0.33 m (median, `src/resid.py`) above the plane at the cell centre, where verify casts its ray.
  - The flat garage roof reads 26.55-26.60 in the DSM against a point median of 26.34 and p90 of 26.49.
  - Against the raw points (`src/resid.py`):
    - main roof: 1,569 returns, median abs 0.046, p95 0.14, bias +0.007;
    - wing roof: 451 returns, median abs 0.029, p95 0.09.
  - Don't raise the roof to chase the DSM. Earlier pitched-roof heroes (Boss, McGill, Henderson) have the same -0.15 to
    -0.2 bias.
- `iou_lidar_tolerant` 0.588 and `cells_model_only_beyond_1m` 0.
  - `src/iou_cells.py` reproduces verify's 171 lidar-only cells exactly. None is inside OSM:
    - 135 multi-return crowns: the closed tree belt S and SE (crowns to z 49) and the spruce W of the entry.
    - 12 solid crown tops over 35.8.
    - 17 sparse low-branch or shrub cells: W of the hood at u 392-395; SE of the garage under the canopy (open yard
      below, no returns at 25-28); the shrub mass N of the garage.
    - 6 low cells: shrubs and the basketball hoop by the drive.
    - 1 cell in a neighbour's OSM outline.
  - Re-run `verify` with the same `--accept-iou` reason after any massing change. The reason is in
    `hero/verify.json` (`iou_waiver`).
- `hero.mjs stats`: 104 triangles, 5 materials. Shadow 104, collider 104. All ok.

## For the facade pass

Evidence (reference only; nothing saved or traced):
- Street View, Jul 2007, pano "12 Roselawn Terrace" (40.4418478, -79.9380508, about u 386.7, v -601.2), headings
  60-100: the W front and the NW corner, partly behind a large tree.
- Street View, Jul 2007, pano "6 Roselawn Terrace" (40.4419805, -79.9381621), heading 125: the NW corner, the wing
  and the garage beyond.
- Google 3D obliques from N / NNE / NW / NE (the only open sides) and top-down. From S, SW, W and E the house is under
  the canopy.
- There is no newer Street View down the private street.

**W front (-u, faces Roselawn Terrace)**
- Cream / ivory horizontal clapboard on both storeys (2007). Use `MAT_SidingCream`.
- White trim, corner boards and a moderate boxed eave with a white soffit and fascia.
- Ground floor:
  - a group of three double-hung windows near the middle;
  - the front door near the S corner (v about -612.9) under a small white arched (barrel or segmental) hood on two
    slim columns. `M_Entry_Hood` marks its extent; the arch, the columns and one or two steps are facade work.
- Upper floor: three or four double-hung windows. A pair sits over the ground-floor group and a single sits over the
  door.
- The shed dormer `M_Dormer_W` (2.1 m wide) sits on the slope centre-left. It has a small window: Street View shows a
  window high in the middle of the W front.

**N side (+v, faces the drive and court)**
- Google 3D (recent) shows a **red-brown brick ground floor** with two wide multi-light window groups, and a light
  upper floor with two or three windows. The 2007 pano looked all cream.
- So either the ground floor is brick and the W front differs, or it was re-clad. Check again before choosing. The
  3D mesh colour is not reliable under shade.
- The wing's N end shows a single window under its low hip eave.
- The garage N face is the garage door(s) onto the drive. It is white and about 2.6 m tall, with a dark flat roof and
  a thin white coping.

**E side**
- The wing's E wall (u 409.25) faces the garage's W end, so it is mostly hidden. The S part, v -611..-614.75, is open
  to the side yard: use windows or a back door (ASSUMED).
- The garage E wall (u 417.05) is blank (ASSUMED).

**S side**
- Under the tree belt, with no imagery. Use a regular window pattern matching the W front (ASSUMED). The wing's S end
  is the same.

**Roof**
- Grey asphalt-shingle hip with white or grey gutters.
- One brick chimney just SE of the apex (0.7 x 1.2 m, top 34.15). Add a cap.
- The wing hip is also grey shingle. Its high edge runs into the main E wall under the 1.25 m main eave.

**Not modelled / site**
- A flat 25.4-25.5 band (1.5 m over grade) under the N eave at u 403-407.5. It is probably a clipped hedge along the N
  wall; it could also be a cellar bulkhead. Leave it to the landscape spec unless a pano shows a structure.
- Shrubs and the hoop N of the garage, the spruce W of the entry and the tree belt S belong to the landscape and tree
  specs.

**Uncertainties**
- The E main wall position (u 405.6) gives an unusually deep 1.25 m E eave. The S wall (-614.80) is assumed.
- The wing wall positions are assumed: 0.35 m in from its eaves.
- Ground-floor material on the N side: brick or clapboard.
- The hood shape, and the window layout on the S and E sides.
- The garage door count. It is about 7 m wide, so probably two doors or one wide door.

## Scripts (`src/`)

- `massing.py`: re-runnable. Rebuilds `TECH_HOUSE_MASSING`, prints verify and saves.
- `an.py`: writes `_pts.npy` / `_uv.npy` and prints the 0.5 m map.
- `zmap.py`: 0.5 m max / min / count map of any G window.
- `dem.py`: prints the DEM / DSM in G.
- `planes.py`: fits the main hip planes and writes `_planes.npy`.
- `wing.py`: fits the wing's low hip.
- `resid.py`: raw-point residuals of the roof faces, plus the DSM max-cell bias.
- `iou_cells.py`: lidar-only cell classifier.

## Facades (`src/facades.py`, 2026-12-09)

Re-runnable. It re-execs `massing.py` (no verify / save), rebuilds every non-massing child collection of `TECH_HOUSE`,
box-projects UVs (1 unit = 1 m), runs the lidar check and saves. Skins sit `OFF` = 0.10 m proud of the massing walls
and glass / doors sit at w = 0.015, so the massing stays the shadow / collider source.

**Evidence** (reference only; nothing saved or traced):
- Street View Jul 2007, pano "12 Roselawn Terrace" (40.4419085, -79.93811), heading 80: the W front. Cream lap siding
  on both floors, white corner boards. Ground floor: three grouped double-hungs (narrow / wide / narrow) N of centre,
  and the red-brown front door near the S corner under a white arched hood on slim columns. Upper floor: three single
  double-hungs (N, middle, over the door). The dormer is above.
- Street View Jul 2007, pano "6 Roselawn Terrace" (40.4419805, -79.9381621), heading 125: the NW corner, the N face
  (light in 2007), the wing's low hip with one N window, and the white garage.
- Google 3D (recent), camera 40.44226, -79.93805, heading 160, and 40.44222, -79.93775, heading 200: the N face has a
  **red-brown brick ground floor** with two wide multi-light groups (about 4 x 2 lites) and a light upper floor with
  two windows. The main E upper wall shows windows over the wing roof.
- **Brick vs clapboard decision.** The N ground floor (and the wing's N face) is brick, from the newer 3D. The W front
  keeps the 2007 clapboard on both floors, because no newer view of it exists (it is under the canopy in 3D). If the
  W ground floor was re-clad at the same time, it should be brick too. Review should look again if newer imagery turns up.

**Collections and objects**

| Collection | Contents |
|---|---|
| `_FACADE_W` | `F_W_skin`: a concrete foundation band to 24.95, a white water table, cream siding to the soffit, the triple (25.95-27.35), the front door (0.95 x 2.10 at FF 25.15, with a 4-lite transom to 27.63), three upper singles (28.55-30.05). `F_Dormer_skin`: the dormer face with a 2-lite casement (31.40-32.12) and a white fascia. |
| `_FACADE_N` | `F_N_skin`: brick to the belt at 27.90, a white belt board, cream siding above. Two 2.2 m casement groups (4 units, 25.85-27.30) at u 403.5 / 399.4 with concrete sills and soldier lintels. Upper singles at u 403.6 / 399.6. `F_Wing_N_skin`: brick, a 1.3 m 3-unit casement at u 407.4. Brick stub of the wing's W wall. `F_Garage_N_skin`: white, two 2.6 m sectional doors (u 410.22-412.82, 413.42-416.02), slab 23.62, head 25.77, with a strip of top-panel lites. White stub W of the garage. |
| `_FACADE_S` | Main S (ASSUMED): a ground twin (u 399.3) and single (403.5); upper singles at 399.3 / 403.5 and a small bathroom window at 401.55. Wing S (ASSUMED): a twin at u 407.4. Garage S: blank white. |
| `_FACADE_E` | Main E upper, from the wing ridge (28.66) to the soffit: three 0.80 m windows (28.95-30.05) at v -612.75 / -609.45 / -606.95. Wing E, S of the garage (ASSUMED): two singles. Garage E: blank white. |
| `_ENTRY` | Concrete landing at FF - 0.03 (u 396.00-397.10) and 2 risers of 0.215 down to 24.69. Two octagonal columns (r 0.085). A segmental arch (springing 27.50, crown 27.90) under the massing hood: front spandrel plate, barrel soffit to the wall, and solid ends over the columns. |
| `_ROOFS` | `F_Roof_caps`: white coping round the garage roof (N, E, S), a brick corbel course and a concrete cap on the chimney (top 34.19). |
| `_TRIM_DETAIL` (`cm_collide` = 0) | Sashes and meeting rails, casement frames and muntins, white casings with head caps and sills, lap-siding drip lines every 0.20 m (broken round the openings), corner boards, the frieze, door panels / knob / transom bars, garage-door joints and stiles, column bases / caps / pilasters, the hood's crown moulding, white fascias over the massing's cream fascia band, gutters on the main and wing eaves, flashing where the wing meets the main E wall, four downspouts (main NW and SW, wing SE, garage NE), and a flue tile (to 34.25). |

**Materials** (8, which meets the 8-mesh pack budget): `MAT_SidingCream`, `MAT_RoofShingle`, `MAT_BrickRed`,
`MAT_WhitePanel` (trim, sashes, hood, garage; also the garage doors), `MAT_RoofMembraneDark` (massing),
`MAT_Glass` (shared dark residential value), `MAT_Concrete` (shared), `MAT_WoodRedBrown` (the front door).

**Checks**
- `hero.mjs stats`: 3,766 triangles. Shadow 104. Collider 1,797. 8 materials. All ok.
- `hero.mjs verify`, re-run with the waiver (count updated to 170), is unchanged from massing or slightly better:
  - `iou_lidar_tolerant` 0.5904 (was 0.588);
  - 170 lidar-only cells (was 171);
  - 0 model-only cells;
  - roof median 0.19, p95 0.303, bias -0.156 (same, DSM max-cell artefact; see Verify above);
  - model max z 34.25 (the flue tile; chimney returns reach 34.23).

**Renders** (`renders/facades/`, EEVEE, eye 1.6 m over the DEM):
- `w_front_pano12.png` (pano 12 spot, heading 80) and `nw_pano6.png` (pano 6 spot, heading 125). The window
  grouping, door and hood position, dormer, wing and garage match the 2007 panos.
- `n_drive.png` (on the drive N of the house). It matches the 3D: brick ground floor, two wide multi-light groups,
  two upper singles.
- `ne_garage.png` (garage doors from the NE) and `sw_back.png` (assumed S side).

**Open points for review**
- Brick vs clapboard on the N ground floor (decided above), and whether the W ground floor is now brick too.
- The garage door count (2 x 2.6 m assumed), and the doors' colour (white assumed).
- The hood's top is the massing's flat box. Street View suggests a curved (barrel) top over the arch. The 13 hood
  returns (28.0-28.65) can't separate the two.
- The S, wing-E and wing-S layouts are ASSUMED. No back door is modelled: the yard grade on the E is 1.3 m below the
  first floor.
- No signage or house number was legible, so there are no `SIGN_` panels.
