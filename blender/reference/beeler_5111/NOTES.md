# 5111 Beeler Street (OSM way/544174442), massing notes for the facade pass

CMU-owned single house, built 1951, two storeys over a tuck-under garage, red-orange brick, hipped grey shingle roof.
It stands on the NW side of Beeler St (its front faces SE, toward the street), between the empty lot NE of the
Forbes-Beeler Apartments (SW) and 5117 Beeler (NE). The B1/B2/B3 buildings across Beeler are private and stay
procedural; nothing here hides them.

Script: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Helpers: `src/prof.py` (writes
`src/_pts.npy` in grid G, prints the 0.5 m z-max map), `src/prof2.py u0 u1 v0 v1 step` (fine z-max maps),
`src/walls2.py` (wall-return histograms), `src/pointcheck.py` (raw-return roof fit, read-only),
`src/iou_cells.py` (lidar-only cell classes for the IoU waiver).

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m.
- Grid G: origin O = (597.25, -79.822) (OSM rectangle centre), rotated 30.5 deg (the OSM rectangle and the lidar wall
  stacks agree to < 0.3 deg). `u = dx cos + dy sin` (+u = NE, along Beeler St), `v = -dx sin + dy cos` (+v = NW,
  away from the street). **Front = -v (SE), rear = +v (NW), SW side = -u (empty lot / apartments), NE side = +u (5117).**
- `G(u, v)` in massing.py converts to world xy. All Z below are absolute.

## Plan (walls, from the wall-return stacks under the eaves)

| element | u | v | evidence |
|---|---|---|---|
| full-depth block | -3.70 .. 4.01 | -3.47 .. 4.17 | NE wall 45 returns (median abs res 0.04), rear wall 59 (0.05), SW wall of the rear half 15 returns at -3.8..-3.6, front wall 26 (0.06) |
| front half, 2.1 m wider to the SW | -5.78 .. -3.5 | -3.47 .. 0.48 | SW wall 22 returns at u -5.78 (0.02); rear wall under the rear eave (v 0.82) |
| front-gable bay (NE half of the front) | 0.30 .. 4.01 | -3.84 .. (-3.47) | bay face 45 returns at v -3.84 over u 0.25..4.0; 0.37 m proud of the front wall |
| exterior chimney | -3.95 .. -3.21 | 0.35 .. 1.50 | 16 returns, cap 31.03-31.22 |

So the plan is an L: the front half (v < 0.48) runs from u -5.78 to 4.01 (9.8 m of street front), the rear half
(v > 0.48) from u -3.70 to 4.01 (7.7 m). The chimney stands on the SW wall of the rear half, right behind the step.
Footprint ~68.5 m2 (OSM 67.8 m2; the OSM rectangle is u -4.26..4.26, v -3.98..3.98 and misses the SW step).

## Heights

| level | Z | note |
|---|---|---|
| model base | 19.82 | 0.3 m under the lowest bare earth within 1 m (drive at the garage, 20.12) |
| drive / garage floor | ~20.3-20.4 | DEM at the bay front 20.3-20.4; ground rises to ~21.0 at u -2 and 21.6-21.7 along the SW side |
| rear and SW yard | 21.6-22.1 | DEM; rear yard 22.1 |
| main floor (estimate) | ~22.7 +- 0.3 | Street View: picture windows of the bay and of the SW part share a sill level one storey above the garage door head |
| upper floor (estimate) | ~25.4 +- 0.3 | |
| soffit | 27.28 | eave edge 27.50, fascia 0.22 deep |
| main ridge | 30.46 | v 0.35, from u 0.30 to the NE gable |
| front-half ridge | 29.14 | v -1.53, from u -3.70 NE into the main roof |
| bay ridge | 29.00 | u 2.15 |
| chimney cap | 31.15 | |

Floor-to-floor about 2.7 m; the front reads as three levels at the bay (garage, main, upper) and two at the SW part,
whose ground is ~1.3 m higher.

## Roof (plane fits over raw returns)

- Main rear slope `z = 30.716 - 0.707 v` (232 returns, median abs res 0.025). Main front slope `z = 30.212 + 0.718 v`
  (0.013); the front half's front slope is the same plane (`z = 30.255 + 0.705 v`, 94 returns), so the front slope
  runs unbroken from the SW hip to the NE gable. Model: ridge v 0.35 / z 30.46, eaves v -3.88 and 4.45 at 27.50.
- NE end: a **gable** (full ridge profile at u 4.0; roof returns end at u 4.16). Brick gable wall at u 4.01, rake board
  out to u 4.18 (`M_Rake_NE`).
- SW end of the rear half: hip, eave edge u -4.05, ridge starts at u 0.30 (slope 0.68).
- Front half: own hip at the SW (`z = 31.664 + 0.674 u`, 69 returns, 0.03), eave edge u -6.15; its rear slope falls NW
  to an eave at v 0.82; its ridge (v -1.53, z 29.14) lies on the main front plane and runs into the main roof,
  forming a valley with the main SW hip behind the chimney.
- Bay: front gable, ridge u 2.15 z 29.0, SW slope 0.66 (`z = 28.30 + 0.66 (u - 1)`) to u -0.10, NE slope 0.75 to u 4.14;
  gable face at v -3.84, rake to v -4.02 (`M_Rake_Bay`). Its ridge dies into the main front slope at v ~-1.7.
- Raw-return fit of the model roof (`src/pointcheck.py`, returns >= 0.3 m inside roof edges): main front slope median
  abs 0.028 (bias +0.015), rear slopes 0.064 (bias -0.06), SW hips 0.031 (0.0), bay 0.06-0.07 (bias -0.045),
  chimney cap 0.12; all 1377 returns 0.042 median, 0.15 p95. 18 outliers > 1.5 m are crown returns over the edges.

## Objects (collection BEELER_5111_MASSING)

| object | what | materials |
|---|---|---|
| `M_Body` | all walls as one closed L + bay prism, Z 19.82 .. 27.36 | MAT_BrickRed |
| `M_Roof` | main roof + front-half roof, one closed solid (exact union), soffit 27.28 | MAT_RoofShingle (slopes), MAT_TrimWhite (soffit, fascia), MAT_BrickRed (NE gable triangle, plane u 4.01) |
| `M_Bay_Roof` | bay front-gable solid, soffit 27.25 | MAT_RoofShingle, MAT_TrimWhite, MAT_SidingSalmon (gable triangle, plane v -3.84) |
| `M_Rake_NE`, `M_Rake_Bay` | rake boards, 0.22 deep, 2 cm proud of the shingles | MAT_TrimWhite / MAT_RoofShingle top |
| `M_Chimney` | exterior chimney box, base to 31.15 | MAT_BrickRed |

126 triangles. All six objects are closed and manifold.

## Elevations (Street View Nov 2024 from Beeler St, headings 330 and 20; Google 3D obliques from 8 headings)

- **Front (SE, -v).** Red-orange brick, white trim.
  - Bay (u 0.30..4.01): single white sectional garage door at drive level, centred (~2.4 m wide, head ~2.1 m above
    the drive); a wide picture window on the main floor centred over it; one double-hung window on the upper floor;
    gable above the soffit clad in salmon/red horizontal siding with red-painted rake trim (`MAT_SidingSalmon`). A
    white downspout runs down the bay's SW corner.
  - SW part (u -5.78..0.30): the front door (white door with a storm door) roughly mid-way along this part
    (u ~ -3.0 +- 0.5), reached by stone steps up from the front walk on the left of the drive; a triple
    picture window between the door and the bay (u ~ -1.6 .. 0.0); upper floor two double-hung windows, one over the
    door and one over the picture window. A tall evergreen hides the SW end of this front from the street.
- **SW side (-u).** Two planes: the front half's wall at u -5.78 (v -3.47..0.48) with one main-floor window seen
  from Beeler, and set back 2.1 m the rear half's wall at u -3.70 carrying the exterior brick chimney (v 0.35..1.50,
  straight shaft, no shoulders seen, cap ~0.7 m above the hip). A beige vinyl privacy fence encloses the SW / rear
  yard (landscape, not modelled).
- **NE side (+u, 5117).** Plain brick wall, gable end to the ridge (brick to the rake); double-hung windows on both
  floors (two per floor in the 225-heading oblique). The drive runs along this side.
- **Rear (NW, +v).** Plain brick, hipped eave line; two upper windows and lower windows / a back door into the
  fenced yard (detail unclear in the obliques).
- Roof: dark grey asphalt shingle, white aluminium fascia and soffit, white gutters.

## Not modelled / for the landscape pass

The concrete drive from Beeler St to the garage between dry-stone retaining walls; the stone steps and front walk to
the door; the front lawn; the evergreen at the SW front corner and the maple by the drive (lidar crowns 4-6 m above
grade); the vinyl fence along the SW lot line and around the rear yard; the tree between 5111 and 5117.

## Lidar check (`node scripts/hero.mjs verify beeler_5111`)

`iou_lidar_tolerant` 0.540 with a waiver; `roof_residual_median_abs` 0.130, p95 0.231 (only 5 DSM cells lie inside
the OSM ring and 1.5 m from its edge; the DSM is the cell maximum, hence the -0.13 bias); `cells_model_only_beyond_1m`
0; 97 lidar-only cells, none of them this house (`src/iou_cells.py`): 43 multi-return tree crowns (the evergreen
at the SW front corner, the maple and the tree over the NE drive), 39 smooth 3-5 m returns in the front yard and along
the NE drive (dense evergreen / shrub tops; the low roof on 5117's SW side outside its OSM ring at u 5-7), 14 in or
within 1 m of 5117 (way/544174140), 1 DSM-only.

## Uncertainties

- Floor levels (+-0.3 m) and the exact door position are estimated from Street View, not measured.
- The front half's rear wall (v 0.48) has few returns; placed 0.34 m inside its rear eave like the other walls.
- Bay SW wall (u 0.30) from 3 face returns at u 0.25 and the centred bay ridge; +-0.2 m.
- The NE gable wall was taken as brick to the apex (obliques); the bay gable as siding (Street View, clear).

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1), via `ref.json`.
- OSM way/544174442 (footprint), neighbours from OSM.
- Year built 1951, two storeys, brick: lane brief (Allegheny County property record summary).
- Google Street View (Nov 2024) and Google Maps 3D obliques: reference only, nothing saved or traced.

## Facades (pass 2, `src/facades.py`)

Re-runnable: re-execs `massing.py`, rebuilds every other child of `BEELER_5111`, box UVs (1 unit = 1 m), runs the
lidar check and saves. Every brick wall is a skin 0.10 m proud of its massing face with recessed openings (glass
0.015 m out), so the massing stays the shadow / collider source. Inside corners (front / bay side, rear-half SW
wall / front-half rear wall) stop at the other skin's plane.

**Evidence** (Street View Nov 2024; reference only, nothing saved or traced):
- A. Pano at G (3.9, -20.4), heading 325, pitch +9, 40 deg vfov, 16.6 m from the bay face. Heights were read through
  a pinhole model (f 955 px, eye Z 21.65). That model puts the soffit at y 183 (seen at 182) and the drive at 570-578.
  - Garage door: Z 20.33-22.18, 2.45 m wide. White, 4 sections, set in a tan concrete-block base that runs across the
    bay up to the door head, with a dark steel lintel and a black lantern over it (Z 22.7).
  - Bay main window: a white twin slider, 1.80 x 1.29 m (Z 23.26-24.55), on a stone sill.
  - Bay upper window: 0.80 m wide (Z 25.87-27.12), right under the gable.
  - Bay gable: salmon lap siding with red-painted rakes.
  - White downspout and a floodlight on the bay's NE corner.
  - All the bay openings are centred at u 2.05-2.10.
- B. Pano at G (-6.3, -23.2), heading 341-347.
  - Front door: centred at u -4.05, opening 1.0 x 2.03 m. A white storm door over a red door, red-painted casing,
    and cream cast-stone quoins on both sides.
  - A black iron rail runs round a stoop at the door and on to the NE.
  - Dark "5111" numerals on the brick 1 m SW of the door (Z ~23.9).
  - Upper windows: u -4.57 (small, 0.6 m) and u -2.90 (0.8 m). The door sill sets the main floor at **Z 22.45**
    (was estimated at 22.7 +- 0.3).
- C. Pano at G (-14, -21), heading 5.
  - The front's picture window: u -2.45..-0.37, a centre light and two sidelights, the same head as the bay window.
  - An upper window at u -0.8 (u -1.23..-0.37 in A).
  - The front-half SW wall: one main-floor window near its rear end, a meter box, and a white downspout on its
    front corner.
  - The tall, straight chimney.
- Not seen: the NE wall (trees over the drive) and the rear (fenced yard). Their windows follow the massing lane's 3D
  obliques: two per floor on the NE wall; two upper windows, a kitchen window, a back door and one more window at
  the rear. The SW wall of the rear half gets one window per floor beyond the chimney, which is typical but not seen.

**Levels:** main floor / door sill 22.45; main-floor windows 23.26-24.55; upper windows 25.87-27.12 (heads 0.16 m
under the soffit); garage 20.33-22.18; concrete band to 21.85 (to 22.25 at the rear, to the garage head on the bay);
front stoop landing at 22.40 with 3 treads down to the yard (21.65).

**Objects:**
- FACADE_SE/NE/NW/SW: brick skins with recessed glass and reveals, the garage door, the front door (red door, then
  the white storm door with glass), and the back door.
- TRIM_DETAIL (`cm_collide = 0`): white window frames, mullions and meeting rails; stone sills; red casing and cream
  quoins round the front door; lanterns; the floodlight; the garage-door joints and lintel; downspouts; salmon lap
  lines on the bay gable; gutters on every eave; shingle caps on the main ridge, the rear SW hip, the front half's
  two SW hips and the bay ridge; and a clay flue.
- ROOFS: the chimney cap.
- ENTRANCE: the concrete front stoop and steps, and the rear step.
- RAIL_DETAIL: the black iron stoop rail (posts, pickets, rails).
- SIGN_DETAIL: `SIGN_1`, text "5111".
- M_Rake_Bay's trim slot is recoloured to MAT_SidingSalmon (red-painted rakes).

1769 triangles, 8 materials (MAT_BrickRed, MAT_RoofShingle, MAT_TrimWhite, MAT_SidingSalmon, MAT_GlassDark,
MAT_Concrete, MAT_CastStone, MAT_RailSteel). The red door casing and the bay rakes use MAT_SidingSalmon to stay
within the 8-primitive budget.

**For integrate:** the real numerals are dark on brick, but the hero default draws light text. Add a `data/signs.json`
entry for beeler_5111 `SIGN_1` with something like `{"font": "sans", "colour": "#1e1e1e", "background": "none",
"effect": "raised"}`. data/signs.json is a shared file, so the lane did not edit it.

**Renders:** `renders/fac_A.png`, `fac_B.png`, `fac_C.png` (EEVEE, eye 1.6 m above REF_terrain at the three pano
spots). They match the Street View rhythm: window positions, the door quoins and stoop, the block base round the
garage, the bay gable and the chimney.

**Lidar check** (`hero.mjs verify --accept-iou`): ok, gate_missed []. iou_lidar_tolerant 0.545 (0.540 after the
massing; waived), iou_lidar 0.389, roof median 0.130, p95 0.231, model-only cells 0, lidar-only cells 96,
model_max_z 31.35 (flue top). Stats ok: SHADOW 124 tris, COLLIDER 1044 tris.

**Uncertainties:**
- Door position u -4.05 +- 0.15 (from an oblique view).
- The stoop's step direction (NE, toward the drive steps) is inferred from where the rail runs.
- The NE / rear / rear-half SW windows are typical placements, not seen.
- The picture window's SW edge is +- 0.2 m (behind the evergreen).
