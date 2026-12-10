# Neville Apartments (`neville_apartments`, OSM way/545283419): massing notes

617 N Neville St. **CMU housing**: OSM `operator=Carnegie Mellon University`, `residential=university`,
`building:levels=2`. CMU Housing lists it as a two-storey building with eight three-person apartments (one single
and one double bedroom each, 24 residents), laundry, window AC in bedrooms only, and a backyard with a brick wall
(cmu.edu/housing/our-communities/residences/neville.html). Year and architect are not published; the style is
Prairie-School (c. 1910-20s): red brick, rough stone base, green standing-seam hipped roofs with deep dark soffits,
leaded art-glass windows. It is **not** part of the `fifth_neville` hero (4705 Fifth Ave, 4 m E of our E bay /
13 m E of the main block); the white Second Empire corner building to the S is Seoul Mart.

## Frame

Grid G is world rotated +5.71 deg CCW: `u = x cos + y sin`, `v = -x sin + y cos`; `G(u, v)` in `src/massing.py`
converts back. Same grid as `fifth_neville`. u runs E along the building (the W front faces N Neville St, which
runs NNW at ~18 deg off north, so the street is not parallel to the front), v runs N. Every OSM edge is
axis-aligned in G, but **the OSM outline is poor**: it sits 1.5-2 m inside the lidar on the S and E, 1 m
outside on the N, and draws the NW bay 3.8 m deep (lidar: 1.95 m). The massing uses the lidar only.

## Massing (collection `NEVILLE_APARTMENTS_MASSING`, `src/massing.py`, 188 tris, 10 objects)

| Object | What | G extent | z |
|---|---|---|---|
| `M_Body` | brick body, one closed prism: main block + NW bay + E bay; top = roof plane (material slot 1 = membrane) | main u -125.45..-102.10, v 279.90..295.30; NW bay u -127.40..-125.45, v 289.30..295.30; E bay u -102.10..-100.60, v 283.80..291.40 | 4.77 .. roof |
| `M_Crown` | green hipped crown: one swept section along the W front + N and S returns (path below) | eave 1.00 m outside the walls, top band 0.60..1.10 m inside | fascia 13.40, eave 13.64, top 15.03 |
| `M_Parapet_S_W/_E`, `M_Parapet_N_W/_E` | brick parapets 0.35 m thick inside the N / S wall line | u -119.70..-110.50 / -110.50..-102.10 | tops 13.88 / 13.45 |
| `M_Stack_SE/NE/Mid` | brick stacks | SE u -103.60..-102.10 v 281.90..283.30; NE u -103.10..-102.10 v 291.90..293.20; Mid u -105.60..-104.50 v 286.90..288.40 | tops 13.90 / 13.85 / 13.90 |
| `M_Skylight` | skylight curb (top = `MAT_GlassSkylight`) | u -111.20..-108.40, v 285.80..289.80 | top 13.65 |

- **Roof plane**: `z = 8.384 - 0.04198 u` (least squares on 1727 raw points, rms 0.039): flat membrane falling
  4.2 % to the E, level across v. 13.65 at the W wall, 13.41 at the crown ends, 12.61 at the E bay face. Both
  crown interiors (the flat roof inside the green ring) are on the same plane.
- **Crown path** (building on the right, eave outward): (-119.40, 279.90) → (-125.45, 279.90) → (-125.45, 289.30)
  → (-127.40, 289.30) → (-127.40, 295.30) → (-119.40, 295.30). Section (offset outward, z): (+1.00, 13.40) fascia
  bottom, (+1.00, 13.64) eave, (-0.60, 15.03) top outer, (-1.10, 15.03) top inner, (-1.10, 13.40); slope 0.88
  (41 deg; the four measured runs give 0.81-0.96). Measured eave lines: S v 278.95, S-section W u -126.40, NW bay
  W u -128.35, NW bay S v 288.35, N v 296.40. The N and S returns end at u -119.40 with a vertical end cap; the
  Google 3D obliques suggest a short hip at each end. The facade pass may hip them (lidar has no intermediate
  heights east of -119.4, so keep the hip within ~0.3 m).
- **Walls under the crowns are inferred**: the W walls (u -125.45 S section, -127.40 NW bay) and the recess wall
  (v 289.30) are 1.00 m inside the measured eave lines, which is the eave overhang measured on the N and S faces
  against the parapet walls (0.95-1.10 m).
- **No parapet on the E face**: the roof edge is at 12.6 there. The E bay roof is flush with the main roof.

### Verify (`hero/verify.json`)

`roof_residual_median_abs` 0.043, `p95` 0.222, bias -0.043, `cells_model_only_beyond_1m` 0,
`iou_lidar_tolerant` 0.938 (waived with `--accept-iou`). All 31 lidar-only cells are non-building (`src/iou_cells.py`):
street trees W of the front (u -134..-130, z 9.7-16.6, 15 cells), low planting returns 2-3.5 m W of the NW bay and
outside its eave (u -131..-129.6, z 7.8-8.6, 4), a box truck parked S of the building (u -111..-106,
v 276-277.4, z 9.0, 9), and the townhouse terrace N of the drive (v 303.5, z 10.0, 3). The export pass should
re-run `hero.mjs verify neville_apartments --accept-iou "<same reason>"`.

## Elevations (for the facade pass)

Evidence: Street View Mar 2025 from N Neville St (pano at about u -139, v 292; headings 45 / 90 / 135), Google
3D obliques from 8 headings + top-down (Dec 2026). Reference only; nothing saved or traced.

### Levels (estimates from the W front photo, scaled to sidewalk 5.3 → eave 13.64)

- Grade: W sidewalk 5.25-5.35 (DEM), rising to 5.7-5.9 along the N and S sides and at the E face.
- Rough-cut **stone base** (buff/grey sandstone), about 0.9 m tall on the W front (top ≈ 6.2), following grade.
- Floor 1 ≈ 6.4 (the entrance stair has 6-7 risers from the sidewalk); floor 2 ≈ 9.6; roof structure under the
  membrane 12.6-13.6. Windows: sill ≈ floor + 1.0, head ≈ floor + 2.4. Treat as ±0.3 m.
- Probably a partial basement (laundry); no basement windows are visible on the W front.

### W front (N Neville St), the main face

From N to S:
1. **NW bay** (v 289.30..295.30, wall u -127.40), 6.0 m wide: one wide 4-light window per floor, centred, with
   leaded / patterned art glass (light diamond ornament in each light), dark-brown frames, brick sills. Its own
   hipped green crown (part of `M_Crown`).
2. **Entrance** in the re-entrant corner S of the bay, under a small separate **green hipped canopy** (≈ 3.5 m wide,
   ≈ 1.2 m deep, eave ≈ floor 1 + 2.9) on brick piers; recessed porch with a dark door; concrete stair of 6-7
   risers down W to the sidewalk with black steel handrails on both sides and a centre rail. No lidar returns
   for the canopy (it is under the crown eaves), so place it from the photo: roughly v 286.5..289.3.
3. **S section** (v 279.90..289.30, wall u -125.45): upper floor = a pair of single windows next to the entrance
   bay, then a wide 4-light window; lower floor = a wide 4-light window right of the porch. Same leaded glazing.
   Small white sign panels on the wall right of the stair (wording not legible: use a `(...)` note).
- Planting bed with a small tree and edging stones in front of the bay and S section.

### S face (toward Seoul Mart / the drive), v 279.90

Plain red brick with the green crown return over the W 6 m and a brick parapet (13.88, stepping to 13.45 at
u -110.5) beyond. Two rows of regularly spaced single windows (Google 3D shows about 8-9 per floor; some with
window AC units). The stone base continues.

### N face (driveway side), v 295.30

Similar to the S face: two rows of windows, crown return over the W 8 m, parapet beyond. A paved walk runs along
the wall at grade, separated from the driveway (which ramps down E into the parking lot) by a low concrete wall
with a black railing; lidar line at z 7.88 along v 296.8 for u -121.8..-96.1.

### E face (rear, toward the parking lot and Fifth Neville)

E bay (u -100.60, v 283.80..291.40) 1.5 m proud of the corners. An exterior stair or rail falls N along the bay
(lidar 9.0 → 7.4 at u -101.5, v 291.5..293.3). Two brick stacks at the E corners (`M_Stack_SE/NE`).

### Backyard and brick wall

The CMU photos show a backyard with a brick wall. The lidar shows a continuous line of returns at z 7.8-7.9
(≈ 2.1 m above grade) along **u -97.6** (v 279..297) and along **v 296.8** (u -121.8..-96.1): the yard is the
3 m strip between the E face (u -100.6 / -102.1) and the wall at u -97.6, enclosed at its N end. Model the wall
in a `_DETAIL` collection or as a detail object, 0.3 m thick, top ≈ 7.85. **Keep it below 2.0 m above the DEM or
outside the verify collection**: verify counts model cells > 2.0 m above ground and lidar cells > 2.5 m, so a
2.1 m wall can create model-only cells.

### Roof

Dark membrane with the glass skylight (`M_Skylight`, no lidar returns inside the curb = glazing), the three
stacks, and scattered small vents. The crowns are green standing-seam metal with dark-brown soffits and fascia.

## Materials

`MAT_BrickRed` (red-orange brick, all walls, parapets, stacks), `MAT_RoofMembraneDark`, `MAT_MetalRoofGreen`
(crowns and entrance canopy), `MAT_Soffit` (dark brown), `MAT_GlassSkylight`. Facade pass: a stone material for
the base (e.g. `MAT_StoneBase`), `MAT_Glass` for the windows, dark-brown window frames.

## Uncertainties

- W wall lines and the recess depth are inferred from the eaves (1.00 m overhang), not measured directly.
- Floor heights and window sizes are from one street-level photo (±0.3 m).
- The ends of the crown returns (vertical cap vs short hip).
- The number and spacing of the S and N windows: check Street View from the S drive / Fifth Ave and the N drive.

## Files

- `src/massing.py` (re-runnable, saves the .blend), `src/iou_cells.py` (lidar-only / model-only cell dump),
  `src/xsec.py`, `src/ugrid.py`, `src/hgrid.py`, `src/zgrid.py`, `src/roofplane.py`, `src/topimg.py`
  (analysis helpers, plain Python + numpy / PIL).
- `renders/lidar_top.png`, `renders/lidar_west.png`, `renders/lidar_low.png` (lidar max-z in G with the OSM
  outline), `renders/massing_sw.png`, `renders/massing_ne.png`, `renders/massing_front.png` (Workbench).

## Facades (`src/facades.py`, re-runnable: re-execs massing.py, rebuilds every other child collection, verifies, saves)

Collections: `NEVILLE_APARTMENTS_FACADE_W/_S/_N/_E` (brick skins, porch, rear stair), `_ROOFS` (porch canopy, stack
caps and flues), `_YARD` (backyard wall), `_SIGNS` (`SIGN_1..3`), `_TRIM_DETAIL` (frames, mullions, came lines,
sills, AC units, rails, standing seams, skylight bars, vents, downspouts; all `cm_collide = 0`). 4831 tris, 38 objects,
14 materials (new: `MAT_StoneBase`, `MAT_GlassLeaded`; shared: `MAT_Glass`, `MAT_DarkBronze`, `MAT_Concrete`,
`MAT_RailSteel`, `MAT_WhiteMetal`, `MAT_WhitePanel`, `MAT_SignPanel`).

**Method** (as fifth_neville): a brick skin 0.12 m proud of every massing wall with recessed openings (glass 0.02
proud, 0.10 reveal), a rough stone base 0.15 proud to z 6.20 with a water-table cap, a dark-brown frieze board
(13.10..13.40) under the crown soffit, dark-brown metal copings on the N / S parapets and a gravel-stop fascia on the
E roof edge. The massing stays the shadow / collider source.

**Evidence and calibration.** Street View Mar 2025, pano `EbdhVLvO_g6yHY3lnnhOlg` (~u -136.8, v 295.0) heading 84
faces the W front square-on. Treated as a pinhole (f 440 px on a 1536x695 view, centre x 698, pitch +5 deg) and
calibrated on the NW bay width and the soffit (13.40), it gives eye 7.49 m, and then the stone-base top at 6.20 and
the planting bed at 5.38 (DEM 5.3). That is an independent check, so the W-front lines are good to about 0.1 m.
Pano `ltHmjlYLEZs3min7rpCFKA` (~u -131.8, v 275.6, heading 60) shows the S face, and `mPDk5WP5qou1meuMakLaOw`
(~u -139.1, v 304.6, heading 120) shows the N face. Reference only, nothing saved or traced.

| Element | Where (grid G) | z | Source |
|---|---|---|---|
| NW bay windows: 4 lights, leaded art glass (pale field, dark diamond came lines), double-hung | v 290.32..293.67 (3.35 wide) | upper 10.41..11.99, lower 7.55..9.06 | W pano |
| S-section upper: single 0.75 / double 1.18 / 4-light 3.60 | centres v 287.83 / 286.35 / 282.62 | 10.61..11.98 (single, double), 10.41..11.99 | W pano |
| S-section lower 4-light | under the upper one (v 282.62, 3.60) | 7.55..9.06 | W pano (left end hidden by the pier), S pano |
| Door: dark-brown leaf with a glass strip, glazed transom | v 286.40, 1.00 wide | 6.35..8.60, transom to 9.05 | W pano |
| Porch: concrete landing, two brick piers with stone caps at the canopy front | piers v 287.70..288.25 and 285.00..285.55, front u -126.87 | landing 6.35, pier caps 9.37..9.47 | W pano |
| Canopy: green standing seam, front slope and S hip, left end against the bay | v 283.73..289.18, 1.30 deep | fascia 9.47, eave 9.62, top 10.35 at the wall | W pano |
| Stair: 5 risers of 0.186 between the piers, two picket rails and a centre handrail (black steel) | u -128.07..-126.87 | 5.42 -> 6.35 | W pano, DEM |
| Signs | v 281.75 / 281.75 / 283.10 on the S-section W face | 6.92..7.17 / 6.58..6.76 / 6.82..7.06 | W pano |
| S and N faces: one double (1.35) + nine singles (0.85) per floor | S: -124.20 (double), -122.00, -118.80, -117.20, then -114.40 .. -103.00 every 2.3; N: -125.90 (double), -123.40, then as S | as the W front | S / N panos (first four on each face measured, the rest evenly spaced) |
| Window AC units (CMU Housing: AC in bedrooms) | S 5, N 3 | in the lower sash | panos (approximate) |
| E face: singles at v 281.85, 285.60, 289.60 (E bay) on both floors, 293.60 upper only | | | **assumed** (not visible from any street) |
| Rear steel stair in the nook N of the E bay, half-landing door in the bay's N face | u -101.96..-100.96, landing v 291.52..292.12, foot v 294.32 | landing 7.95, 11 risers of 0.194 to grade 5.82 | lidar rail 9.0 -> 7.4 at u -101.5, v 291.5..293.3 (slope ~0.9 fits) |
| Backyard brick wall, 0.30 thick, concrete cap | u -97.60 (v 279.40..296.95) + N return v 296.80 (u -101.98..-97.75) | top min(7.85, local DEM min + 1.95) | lidar line, CMU Housing |
| Downspouts (green metal) | SW corner, u -122.8 (S); NW corner, u -122.8 (N); both E corners | | S pano (S face), mirrored on the N |
| Roof: standing seams 0.45 apart on the crowns (kept 1.05 m clear of hips and valleys), skylight frame bars, concrete stack caps with clay flues, 5 small vents | | | Google 3D, Street View |

**Lidar check** (`hero.mjs verify --accept-iou`, same waiver): `iou_lidar_tolerant` 0.938, `roof_residual_median_abs`
0.043, p95 0.224 (0.222 after massing; the +0.002 is the seams 3 cm proud of the crown), `cells_model_only_beyond_1m` 0,
model_max_z 15.07. A roof hatch I first added without evidence raised p95 to 0.236, so it was removed.

**Comparison renders** (`renders/facade_west|south|north|porch|east.png`, EEVEE, eye 1.6 m above the DEM at each pano
spot, lens 10.3 mm on 1536x695 = the Street View field of view). The W front matches the pano in window positions and
sizes, the porch layout, the stone base and the crown proportions. The S and N views match the double + single under
the crown returns and the run of singles. The E view shows the free-standing ~2 m yard wall (the DEM is level across it,
5.8 inside and 5.7-5.8 outside for v 283-297, dropping only at the S end; corrected after review), which fits the tall
brick wall seen at the end of the N driveway.

**Not modelled / open:** the crown-return ends stay vertical, because the lidar top band runs to u -119.4 with nothing
east of it at eave height. The wooden privacy fence along the S parking lot, the N walk's low wall with a black railing
(lidar line v 296.8, u -121.8..-102.4) and the planting beds are site work for a landscape spec. E-face windows and the
rear-door arrangement are assumptions. The FDC sign is the only legible wording.

**Gotcha:** `render_view.py --out` with a relative path saves under `C:\blender\reference\...` (Blender resolves it
against the drive root). Pass an absolute path.
