# 5216 Forbes Avenue (`forbes_5216`, OSM way/544174416): massing notes for the facade pass

This is a CMU-owned house built in 1930, about 96 m² on plan. It stands on the W side of Forbes Ave, just N of 5220
Forbes, and its street front faces **E (ENE)** toward Forbes.

- **Main block:** red brick, two storeys, with a side-gabled roof whose ridge runs parallel to the street. The upper
  storey of both long eave walls (E and W) is clad in **white siding**. A **pent roof** runs the full length of the
  rear (W) wall at the floor line.
- **Front wing:** one-and-a-half storeys, projecting toward Forbes, with a **steep front-facing gable**. It is red
  brick with a wide white four-light window (with transoms) on the ground floor, a small square attic window in the
  gable and white rake boards.
- **Chimney:** one brick chimney where the wing ridge meets the main block.
- **Entrance hood:** a **shed hood** in the angle S of the wing, on the main E wall. Street View shows a wall
  lantern and the house-number plaque on the brick under it.

The lot rises from Forbes. A concrete retaining wall and hedges line the sidewalk, and two flights of concrete steps
run up through the lawn. The ground falls about 2.5 m from the rear yard (W) to the front (E). A concrete drive /
walk runs along the N side to a rear parking pad. There is a round concrete patio and a walk W of the rear wall.

Neighbours:
- S: 5220 Forbes (way/544173747, orange-brown roof), 2.8 m off the S gable wall.
- N: 5210 Forbes (way/544174407), about 4 m off across the drive.
- Further N: Woodlawn Apartments.

The OSM outline is about 1.3 m too far N on the S side and has no overhangs. The model follows the lidar.

Script: `src/massing.py` is re-runnable. It rebuilds `FORBES_5216_MASSING`, runs the lidar check and saves.
Helpers (all read `ref.json` or `src/_pts.npy`):
- `src/prof.py` writes `_pts.npy` and prints a 1 m height map plus the neighbours in G.
- `src/map.py u0 u1 v0 v1 [cell] [p50|max|min]` prints a height map in dm.
- `src/plot.py top|sec ...` draws point plots into `renders/` (`top.png`, `sec_v_2_4.png` main gable,
  `sec_u_2_6.png` main N/S gable walls, `sec_u_10_13.png` wing gable).
- `src/fit.py` gives the robust roof-plane fits.
- `src/edges.py` gives the wall, eave and rake extents.
- `src/iou_cells.py` runs in Blender. It classifies the lidar-only verify cells and recomputes the roof residual
  with the model's max surface per DSM cell.

## Frame

- World: X east, Y north, Z = NAVD88 − 272.
- Grid G: origin O = (670.333, −313.623), the OSM SW corner, rotated TH = 30.82°, the OSM S-wall bearing.
  - u = dx·cos + dy·sin: **+u = ENE, toward Forbes Ave**. The Forbes centreline runs along v at u ≈ 30.
  - v = −dx·sin + dy·cos: **+v = NNW, toward 5210 Forbes**.
  - `G(u, v)` in massing.py converts to world.
- Heights: h = Z − 19.76, the median bare earth of ref.json. Grade 1 m outside the walls runs from Z 17.93 (front,
  E) to 21.02 (rear, W). `Z_BASE` = 17.63 (h −2.13), so the rear walls are buried about 3 m into the slope.
- Elevations:
  - **E = Forbes front:** the wing gable at u 13.23, and the main E wall at u 8.06 on either side of the wing.
  - **N = drive side:** main N gable wall at v 6.82, wing N wall at v 6.64 (almost flush).
  - **S = toward 5220:** main S gable wall at v −1.33, wing S wall at v 0.05 behind the entrance hood.
  - **W = rear yard:** wall at u 0.90 with the pent roof.

## Objects (`FORBES_5216_MASSING`, 108 tris, all closed)

| Object | Extent in G | Heights h (Z = 19.76 + h) | Material |
|---|---|---|---|
| `M_Main` | u 0.90..8.06, v −1.33..6.82 | base −2.13; gable-topped walls, the top 0.12 m inside the roof slab | `MAT_BrickRed` (upper eave walls become white siding in the facade pass) |
| `M_MainRoof` | u 0.38..8.58 (eaves), v −1.53..6.97 (rakes) | eaves 6.44 (W) / 6.41 (E), ridge u 4.48 / h 8.48, 0.25 m slab | `MAT_RoofShingle` slopes, `MAT_TrimWhite` fascia / soffit / rake ends |
| `M_Wing` | u 7.90..13.23, v 0.05..6.64 | gable-topped walls, ridge v 3.38 | `MAT_BrickRed` |
| `M_WingRoof` | u 7.90..13.40 (E rake), v −0.25..6.94 (eaves) | eaves 3.80 (S) / 3.85 (N), ridge 6.44, 0.25 m slab | `MAT_RoofShingle` / `MAT_TrimWhite` |
| `M_PentW` | u −0.18..1.00, v −1.33..6.82 | 3.66 (drip) → 4.52 at the wall, 0.15 m slab | `MAT_RoofShingle` top, `MAT_TrimWhite` edges |
| `M_EntryHood` | u 7.96..9.75, v −1.55..0.10 | 4.48 (wall) → 3.82 (drip), 0.20 m slab | `MAT_RoofShingle` top, `MAT_TrimWhite` edges |
| `M_Chimney` | u 8.00..9.12, v 2.90..4.02 | top 7.52 | `MAT_BrickRed` |

World corners:
- Main block: SW (671.79, −314.30), SE (677.94, −310.64), NE (673.76, −303.64), NW (667.61, −307.31).
- Wing front: SE (681.67, −306.80), NE (678.29, −301.14). Front gable centre (679.96, −303.94).
- Main ridge from (674.96, −312.64) to (670.61, −305.34).
- Chimney centre (675.91, −306.27). Entrance hood centre (678.36, −309.71).

## Lidar measurements (USGS 3DEP 2024 QL1; `fit.py` robust lstsq, median |res|)

- **Main W slope:** h = 6.252 + 0.5083u − 0.0185v (455 returns, 0.021; 27.0°).
- **Main E slope:** h = 10.838 − 0.5163u + 0.0147v (327, 0.018; 27.3°).
- **Main ridge:** u 4.48, h 8.48.
- **Main eaves** (min / max u of on-plane returns per 0.5 m strip): W 0.31–0.65, E 8.38–8.66. Modelled as u 0.38 /
  8.58, symmetric about the ridge.
- **Main walls:**
  - S gable wall: 52 wall-face returns at v −1.55..−1.01 (median −1.31).
  - N gable wall: 122 returns at v 6.63..7.02 (median 6.84).
  - Rakes reach v −1.53 / 6.88–7.10, so the gable overhang is only about 0.2 m.
  - E wall at u 8.06: the hood's top returns start at u 8.04–8.07, and 3 wall-face returns sit at 7.60–8.06.
  - W wall at u 0.90 by symmetry. The pent's returns also stop there (max u 0.93). Eave overhang about 0.52 m.
- **Front wing:**
  - Symmetric gable h = 6.471 − 0.0035u − 0.7283|v − 3.38| (391, 0.024; 36.1°). Ridge level at about 6.44 along
    its length.
  - Walls: N v 6.64 (35 wall-face returns, 6.52–6.74), S v 0.05 (9 returns, −0.02..0.39), E gable u 13.23 (41,
    12.89–13.52).
  - Eaves v −0.25 / 6.94 (returns to −0.36 / 6.94). E rake u 13.40.
- **W pent:** h = 3.798 + 0.8036u (54 returns seen under the main eave, 0.059; 38.8°). Drip edge u −0.18, about 3.66.
  It spans the full wall length (returns v −1.2..6.7).
- **Entrance hood:** h = 7.573 − 0.3846u − 0.0204v (34, 0.033; 21°). Drip edge u 9.75 (returns to 9.74), v −1.55
  (returns to −1.58) up to the wing.
- **Chimney:** 15 returns at u 8.03–9.04, v 2.98–3.94, h p50 7.43, max 7.56. It sits on the wing ridge against the
  main E wall.
- DSM registration check: the contractor DSM equals the max of the returns in the **centred** 1 m cell (median
  DSM − max −0.04 m over 134 cells; corner-registered −0.06 with twice the spread).

## Imagery survey (reference only, nothing saved)

Google Maps 3D obliques from 8 headings plus top-down; Street View, Nov 2024, from Forbes Ave at the house (heading
239), N of it (214) and S of it (264).

- **E (Forbes) front, wing gable:**
  - Red brick (`MAT_BrickRed`).
  - One **wide white window**, about 2.2 m wide, of four lights with transoms, on a stone sill. It is centred on
    the gable, roughly h 1.5–3.2 (estimate).
  - A **small square attic window** high in the gable, h ≈ 5.0.
  - **White rake boards / bargeboards**, about 0.2 m, with a short return at the eaves.
- **Main E wall, S of the wing (entrance):**
  - The white-sided upper storey with one window shows above the hood.
  - Under the hood there is brick, a **wall lantern** and a **house-number plaque**. The entrance door is
    presumably here, facing E under the hood (it is hidden by a conifer in every frame).
  - The front walk / steps from Forbes run up to this corner.
- **Main E wall, N of the wing:** the white-sided upper storey with a window shows above the wing roof by the
  chimney.
- **N side (drive):**
  - Main N gable wall: brick, with sash windows on both floors (two on the ground floor, one or two above), a
    white **side door** near the rear (W) end at drive level, and a white downpipe at the NE corner.
  - The gable apex has white rake trim.
  - Wing N wall: brick, with one window.
- **W rear:**
  - Upper storey in white siding with **two small windows**.
  - A dark **pent roof** at the floor line along the full width.
  - A brick ground floor with a **rear door** (centre-S) and windows, opening onto the round concrete patio.
- **S gable (toward 5220):** brick, partly hidden by trees. The obliques show windows on both floors and a
  brick gable.
- **Roofs:** dark brown-grey asphalt shingle, the same on the main roof, wing, pent and hood (`MAT_RoofShingle`).
- **Floor heights (estimate):**
  - Ground floor ≈ h +0.8, which is about 1.5 m above the front walk and level with the rear patio (h ≈ 1.0–1.2).
  - Second floor ≈ h +3.9, at the pent line.
  - Main eave 6.44. Attic in the wing gable only.

## Verify (`node scripts/hero.mjs verify forbes_5216 --accept-iou "..."` → `hero/verify.json`, ok)

- `cells_model_only_beyond_1m` **0**. `model_max_z` 28.29 (ridge), `dsm_max_in_footprint` 28.24.
- `roof_residual_median_abs` **0.174** (target ≤ 0.15, gate ≤ 0.3, **target missed**). `roof_residual_p95_abs`
  0.405 (≤ 1.0). `roof_bias_median` −0.153. Only 14 cells qualify, all on 27–36° slopes near the ridges.
  - Cause: the DSM is the max of the returns in each centred 1 m cell (checked above), while verify casts one ray at
    the cell centre. On a 27–36° roof the cell max sits 0.15–0.3 m above the centre value.
  - `src/iou_cells.py` casts 5 × 5 rays per cell and compares the model's cell max with the DSM. It gives median
    |r| **0.091**, p95 0.155, bias +0.091.
  - The planes themselves fit the raw returns to a median |res| of 0.018–0.024 m. The miss is a sampling artefact,
    not a model error.
- `iou_lidar_tolerant` **0.629**, **waived** (reason in verify.json). `src/iou_cells.py` labels all 82 lidar-only
  cells:
  - 42 tree canopy: the trees between this house and 5220 (crowns h 7–11.8, point sd 0.6–3.6), the rear-yard tree
    NW of the house and the front-yard tree by the sidewalk.
  - 21 the S neighbour 5220 Forbes, way/544173747 (roof h 4–11.8, sd ≤ 0.5).
  - 15 shrubs and hedges.
  - 4 other: one DSM-only cell between the houses, and the front-yard tree at u 19–20.
  - The tolerant IoU with those cells masked is **0.972**.
- `iou_osm` 0.795: the OSM ring stops 1.3 m short of the S wall and has no eaves.

## Garage way/544174118 (NOTES asked about it): not modelled

The OSM outline is u −21.3..−14.8, v 6.7..12.4, about 15 m W of the rear wall: world (645.9..654.0,
−318.5..−310.8).
- There is **no lidar return ≥ 1.5 m above bare earth** over v 8..12.4, and the DSM equals the DEM within 0.1–0.2 m
  there.
- The only returns are a 4 × 1.5 m object 1.6–2 m tall at its S edge (u −21..−17, v 6..7.5), which is a parked
  vehicle on the rear parking pad that the obliques show.

So no standing garage existed in 2024, and the outline is the parking pad. Hide `way/544174118` in the manifest
(`--hide way/544174118`) so the procedural box does not appear. Nothing needs to be built for it.

## Not modelled in the massing (for the facade pass)

- All openings, the white siding on the upper E / W eave walls (from the pent / hood line, about h 4.5, to the
  eave), rake boards and returns, gutters and downpipes.
- The entrance door, lantern and number plaque under the hood. The hood may need slim brackets or posts; none are
  visible in the imagery.
- Front steps, retaining wall, hedges, patio and walks (landscape).

## Uncertainties

- The W wall position (u 0.90) is inferred from symmetry with the E wall and the end of the pent's returns. The
  wall itself is hidden under the eave in the lidar. ±0.15 m.
- The front door location is inferred from the hood, lantern and walk. A conifer hides it in every Street View
  frame.
- Window counts on the S gable and the rear ground floor come only from 3D obliques.

## Facades (`src/facades.py`)

`src/facades.py` is re-runnable. It re-execs `massing.py` without verifying or saving, then rebuilds every other child
collection of `FORBES_5216`: `FACADE_E`, `FACADE_N`, `FACADE_S`, `FACADE_W`, `ENTRY`, `ROOFS`, `TRIM_DETAIL` and
`SIGN_DETAIL`. It adds box UVs (1 unit = 1 m), runs the lidar check and saves.

- Each wall gets a skin 0.06 m outside its massing face, with the openings recessed to the glass plane (0.015 m). The
  massing stays the shadow and collider source, so the lidar fit is unchanged.
- The skins run up to the underside of the roof slabs: `main_top − 0.25` on the gables and eave walls, and
  `wing_top − 0.25` on the wing.
- Sashes, sills, heads, gutters, the downpipe, meters and lanterns are `TRIM_DETAIL` objects with `cm_collide = 0`.

**Evidence** (Street View Nov 2024, reference only, nothing saved). `src/svfit.py` fits a screenshot camera (heading,
pitch, focal length and height, with a prior on the pano position and the camera 2.5 m over the DEM). It then
intersects pixel rays with the wall planes. The picks are in `src/sv_views.json`.
- **`E30`**, pano `Kvb2eamxpuOesZNKtoicgg` at G (29.7, 2.1), heading about 238. It sees the wing gable head-on.
  - Fitted on the wing eave corners and the gable apex. rms 4 px. Pitch 12.5 against the URL's 13, which checks the
    fit.
  - Picture window v 2.31..4.64, h 1.56..3.36. Attic window v 3.09..3.69, h 4.98..5.62. "5216" plaque at the S
    corner, h 1.87..2.07.
  - Small window on the main E wall under the hood: v −1.45..−0.91, h 1.99..3.17.
  - Hood drip edge at h 3.62. The massing has 3.62, which is an independent check.
- **`N22`**, pano `z1ghJ7Hj0GbOMMCjrzXdTQ` at G (29.0, 12.6), heading about 222. It sees the whole N (drive) side.
  - Fitted on the wing N fascia ends and the main NW corner. rms 3 px, with pitch matching the URL. One pick (the
    rake end at the NW corner) was misidentified and dropped.
  - Wing N wall: basement door u 10.71..11.61 at the drive (sill h −1.62) with a lamp over it, a basement window
    u 8.53..9.84 (h −0.67..0.54), and one high ground-floor window u 10.0..10.89 (h 2.32..3.27).
  - Main N gable: two columns of windows on three floors.
    - Basement: u 5.5..6.9 and 2.4..3.5, h about −0.45..0.36.
    - Ground floor: a pair at u 5.33..7.06 (h 1.58..2.77) and a single at u 2.44..3.24 (h 2.00..3.01).
    - Second floor, in the gable: u 5.23..6.36 and 2.88..3.68, h about 4.95..5.90.
  - Meters on the wing E face near the NE corner (v 6.24 / 5.86), and a downpipe at that corner.
- **Pano `8mIFbtbK5kZGCuzsFVlYpA`** (in front of 5220), heading 275. It sees the entrance corner from the SE: the shed
  hood, white siding with one window above it, and a black post lantern at the top of the front steps. It is not
  fitted. The "wall lantern" in the massing notes is this post lantern.
- **Not seen:** a drive-level pano does not exist, and the 3D obliques of the rear are hidden by trees.

**Floors** (h):
- Ground floor 0.95. The stoop grade under the hood is 0.52–0.74, so the stoop needs one riser. The N ground-floor
  sills and the front sill sit 0.6–1.4 m above this floor.
- Second floor about 3.95, at the W pent line.
- Basement floor −1.60, at the N drive. The basement is exposed on the N side and partly on the E front (grade −1.7
  at the NE corner).

**Elevations**:
- **E, wing gable (Forbes):**
  - Brick.
  - Picture window 2.30 × 1.80, centred at v 3.48. It has four white lights, a transom bar at h 2.88, a projecting
    white head and a stone sill.
  - Attic window 0.58 × 0.60 on the ridge line.
  - `SIGN_1` "5216", a white plaque 0.34 × 0.20.
  - Two meters and the downpipe, with an elbow to the N gutter.
- **E, main wall:**
  - S of the wing: brick under the hood. The entrance door (0.76 m, sill at the floor) is in the corner against the
    wing, with the small window (0.38 m) S of it. White siding runs from the hood to the eave, with one cased
    window.
  - Over the wing roof: white siding from the wing roof to the eave, with one cased window N of the chimney (seen in
    the N views).
  - The 0.18 m return N of the wing is brick up to the wing eave line, with siding above.
- **N, drive side:** the openings measured in `N22` (above), with white double-hung sashes and stone sills.
- **W, rear:**
  - Brick under the pent, white siding from the pent to the eave.
  - Two small cased windows upstairs. A door, a pair and a single on the ground floor.
  - The door sill is `max(floor, grade + 0.05)`, which gives 1.32. **All positions ASSUMED.**
- **S, gable toward 5220:**
  - Brick, two windows per floor mirroring the N columns. **ASSUMED.**
  - No basement windows, because the grade here is h 0.8–1.2.
- **S wall of the wing:** one ASSUMED window. A conifer hides this wall.

**Roofs and entry:**
- White K-style gutters on every eave: main E and W, the wing's N and S, and the W pent drip.
  - The main E gutter breaks at v 2.85..4.07, where the wing ridge and the chimney pass through the eave line.
  - The wing's S gutter starts at the hood's drip edge.
- Concrete cap on the chimney.
- Concrete stoop under the hood at the floor level (u 8.12..9.45), with one step down to the E at h 0.78. The front
  steps up from Forbes belong to the landscape pass.
- Black post lantern by the stoop's SE corner.

**Materials:** `MAT_BrickRed`, `MAT_SidingWhite` (shared value 0.80/0.80/0.77), `MAT_TrimWhite`, `MAT_RoofShingle`,
`MAT_Glass` (dark residential, shared), `MAT_Concrete` and `MAT_RailSteel`.

**Renders** in `renders/facades/` (EEVEE, eye 1.6 m over the DEM at each pano's spot and heading):
- `E30.png`: the picture window, attic window, plaque, downpipe, hood, siding and post lantern sit where the Street
  View shows them.
- `N22.png`: the three window rows, the basement door and lamp, and the meters match.
- `SE35.png`: the entrance corner.
- `NW_air.png`: an overview.

**Result:**
- Verify unchanged: `ok: true`, `gate_missed []`.
- `iou_lidar_tolerant` 0.629 (waived), `roof_residual_median_abs` 0.174, `cells_model_only_beyond_1m` 0,
  `model_max_z` 28.29.
- Stats `ok`: 1,852 triangles, 29 meshes, 7 materials, `SHADOW` 108 / 3000, `COLLIDER` 1,190 / 16,000, `SIGN_1`.

**Open points for the review:**
- The entrance door's position. It is hidden in every frame and is placed in the corner against the wing, in the
  only space left beside the measured small window. It may instead face S in the wing's S wall under the hood.
- All S and W openings are ASSUMED.
- The picture window's transom height is an estimate.
