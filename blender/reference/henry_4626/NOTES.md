# 4626 Henry St. (`henry_4626`, OSM way/543159707): massing notes for the facade pass

CMU-owned four-family house (1915). It stands on the S side of Henry St with its street front facing N. On the street
it reads as a **red-brick house of two full storeys under a bracketed cream cornice**. Above the cornice is a dark
front roof slope with **one small gabled dormer**, and behind that a flat roof over the rear half. A **full-width
front porch** has Tuscan columns on brick piers and a flat roof. Two chimneys rise on the E side wall, a black
**fire escape** is on the E wall toward the rear, and a lower **rear ell** has a shed roof that falls to the E.

Neighbours: the W wall is a party wall against the taller flat-roofed block way/543159704 (h 11.5; the cream /
light-roofed building Google numbers 4622/4624). On the E side there is a concrete side drive (~4-5 m) with bushes
and a tree, then 4628 Henry (teal siding). INI is further S/SW. The footprint, ~6.9 × 14.1 m plus a 2.45 m porch, is
wider than the OSM outline (5.77 × 13.56). The model follows the lidar.

Script: `src/massing.py` is re-runnable. It rebuilds `HENRY_4626_MASSING`, runs the lidar check and saves.
Helpers, which all read `ref.json` or `src/_pts.npy`:
- `src/prof.py` writes `_pts.npy` and prints a 1 m height map plus the neighbours in G.
- `src/map.py u0 u1 v0 v1 [cell] [p50|max|min]` prints a height map in dm.
- `src/edges.py` prints wall extents per strip.
- `src/prof2.py` prints v-profiles per u band, the lstsq roof planes, the dormer points and the chimney points.
- `src/iou_cells.py` classifies every lidar-only verify cell.

## Frame

- World: X east, Y north, Z = NAVD88 − 272.
- Grid G: origin O = (−186.85, 138.495), the OSM SW corner, rotated TH = 5.31°. That is the OSM S-wall bearing, and
  the lidar wall lines are straight in G. u = dx·cos + dy·sin (+u = E, toward the side drive / 4628), v = −dx·sin + dy·cos
  (+v = N, toward Henry St). `G(u, v)` in massing.py converts to world.
- Heights: h = Z − 4.92 (the median bare earth). Grade around the walls is Z 4.73–5.44 (DEM ring), and `Z_BASE` = 4.43.
- Elevations: **N = Henry St front** (wall v 12.25), **E = side drive** (u 6.85), **W = party wall** (u −0.05,
  hidden by the taller neighbour above h ~7.8 at the rear and fully N of v 4), **S = rear ell / back yard** (v −1.85).

## Objects (`HENRY_4626_MASSING`, 144 tris, all closed)

| Object | Extent in G | Heights h (Z = 4.92 + h) | Material |
|---|---|---|---|
| `M_Main` | u −0.05..6.85, v 4.70..12.25 | flat 9.46–9.58 to the kink at v 6.13, back rise to the ridge at v 7.77 / h 10.01, front slope to h 7.84 at the wall | `MAT_BrickRed` walls, `MAT_RoofShingle` front slope, `MAT_RoofMembraneDark` rise + flat |
| `M_MainRear` | u −0.05..5.70, v 2.20..4.70 | flat roof 9.41–9.53 | brick / membrane |
| `M_SECorner` | u 5.70..6.85, v 2.20..4.70 | lower roof rising N, 8.21 → 9.06 | brick / membrane |
| `M_Cornice` | u −0.05..6.85, v 12.10..12.88 | 7.20..7.70 | `MAT_TrimWhite` (box placeholder for the bracketed cornice) |
| `M_Dormer` | u 2.40..4.20, v 7.90..11.80 | side eaves 9.58, ridge u 3.30 / h 9.93 (ridge along v) | `MAT_TrimWhite` cheeks / face, `MAT_RoofShingle` roof |
| `M_RearEll` | u −0.05..2.50, v −1.85..2.20 | shed 9.20 (W) → 8.10 (u 2.5) | brick / membrane |
| `M_RearEllE` | u 2.50..5.30, v −1.85..−0.20 | shed 8.10 → 6.91 (E) | brick / membrane |
| `M_RearDeck` | u 2.50..5.30, v −0.20..2.20 | flat 7.05 | brick / membrane (see uncertainties) |
| `M_PorchRoof` | u −0.05..6.85, v 12.25..14.70 | top 4.32 (wall) → 3.88 (front), 0.30 m slab | `MAT_TrimWhite` edges, membrane top |
| `M_Chimney_S` | u 5.85..6.85, v 4.68..6.08 | top 10.60 | `MAT_BrickRed` |
| `M_Chimney_N` | u 6.15..6.85, v 8.85..10.10 | top 10.65 | `MAT_BrickRed` |

World corners: main NW (−188.03, 150.69), NE (−181.16, 151.33), SE (−180.23, 141.32), SW (−187.10, 140.68).
Rear ell SW (−186.73, 136.65), SE (−181.40, 137.14). Porch front NW (−188.26, 153.13), NE (−181.39, 153.77).
Ridge from (−187.62, 146.22) to (−180.75, 146.86). Dormer face centre (−184.66, 150.55). Chimney centres:
S (−180.98, 144.44), N (−181.26, 148.54).

## Lidar measurements (USGS 3DEP 2024 QL1; `prof2.py` robust lstsq, median |res|)

- **Flat rear roof:** h = 9.370 + 0.0137u + 0.0193v (175 returns, 0.023), so ~9.45–9.55, near flat with a slight fall
  to the S / W.
- **Back rise** (v 6.1..7.8): h = 7.540 + 0.318v (71, 0.036; 17.6°). The low back slope of the front roof runs down
  onto the flat.
- **Front slope:** h = 13.771 − 0.0103u − 0.4843v (220, 0.032; 25.8°). Ridge at v 7.77 / h 10.01. It reaches the front
  wall at h 7.84.
- **Front wall:** 25 wall-face returns between the porch roof and the cornice (h 4.5–5.6) at v 12.07–12.39, median
  12.25. The roof / cornice edge is at v 12.85–12.90, so the **cornice projects ~0.63 m**. Its top reads 7.65–7.71.
- **E wall:** roof returns run to u 6.8–6.96. Wall-face returns (h 1.7–6.9) are at u 6.72–6.95. Wall at u 6.85, with
  no eave on the E side.
- **W party wall:** the neighbour's 11.5 m roof ends at u −0.1..+0.1 and this roof starts at −0.3..+0.3. Wall at u −0.05.
- **Main S wall** v 2.20: the flat roof ends at v 2.25.
- **SE corner** (u 5.70..6.85, v 2.20..4.70): a lower roof h = 7.458 + 0.340v (15 returns, 0.057). The fire escape's
  landings are the returns at u 7.0–7.4, v 2.1–4.4, h 4.8–6.0, just outside the E wall.
- **Rear ell:** shed h = 9.174 − 0.428u (87, 0.032; 23° falling E). The E part, v < −0.2, fits the same plane within
  0.1 m. Its E edge is at u 5.30 (5.14–5.46) and its S face at v −1.85 (roof returns stop at −1.71..−2.1). The notch
  u 2.5..5.3, v −0.2..2.2 is a flat at h 7.05 (h = 7.149 − 0.100v, 38 returns, 0.028).
- **Dormer:** crest returns at u 3.0–3.6, h 9.85–9.96, falling to 9.4–9.7 at u 2.3–2.5 / 4.0–4.2, from v 7.75 to 11.75.
  The slope reads 8.0 at v 11.88. This gives a gabled dormer 1.8 m wide with its ridge along v, face at v 11.80.
- **Chimneys:** S, 12 returns at u 5.94–6.93, v 4.76–5.99, h 10.52–10.63. N, 11 returns at u 6.23–6.80, v 8.93–10.02,
  h 10.48–10.69. Both are flush with the E wall. Four more returns at h 10.25–10.43 sit at v 7.47–7.89, u 6.5–6.7:
  either the E wall's parapet at the ridge or a small vent. They are not modelled (only 0.3 m above the ridge).
- **Porch roof:** h = 6.573 − 0.045u − 0.183v (104, 0.05). Front edge at v 14.70 (14.47–14.72), from u −0.07 to 6.77.

## Imagery survey (Street View Nov 2024 from Henry St; Google Maps 3D oblique / top-down; reference only)

- **N (Henry St) front:** red brick (`MAT_BrickRed`) with a bracketed cornice in cream/white at the eave. The upper
  floor has **three tall windows**, evenly spaced, with stone or painted lintels. The ground floor is behind the
  porch. The **entrance door** is a dark-red panelled door with a transom near the **W end** (u ≈ 1.0–1.5; estimate
  from the frame). There are **two tall windows** E of it. Above the cornice, the dark front slope carries the small
  **gabled dormer** (cream/white cheeks, one window) centred at u 3.3.
- **Porch:** full width, about 0.8–1.0 m above the sidewalk on brick piers / base. It has **four Tuscan columns**
  (white) on brick pedestals, a white entablature / fascia, a flat roof, and a dark lattice/rail panel between the
  piers. There is a short flight of steps to the walk in front of the door (W part), and planting beds with low
  shrubs in front.
- **E wall (side drive):** plain red brick with segmental-head windows on both floors. The two chimneys rise
  above the roof near mid-length. A **black steel fire escape** (landings + stair) is on the rear half (v ~2–5),
  reaching the upper floors. A downpipe and meters are at grade.
- **Roofs:** front slope dark grey (slate or asphalt; `MAT_RoofShingle`). Flat roofs black membrane
  (`MAT_RoofMembraneDark`, top-down imagery).
- **Rear:** hidden by trees in all views. The ell is presumably brick to match. The flat at h 7.05 could be an
  enclosed two-storey porch or an open deck.
- **Floor heights (estimate):** first floor ≈ +0.9 (porch level). The second floor is ≈ +4.3, at porch-roof height,
  with the cornice soffit ≈ 7.2. Attic / half storey under the front slope, lit by the dormer.

## Verify (`node scripts/hero.mjs verify henry_4626 --accept-iou "..."` → `hero/verify.json`, ok)

- `roof_residual_median_abs` **0.105** (target ≤ 0.15), `roof_residual_p95_abs` **0.173** (≤ 1.0),
  `roof_bias_median` −0.098 (from the 1 m max-surface DSM). 18 cells compared.
- `cells_model_only_beyond_1m` **0**. `model_max_z` 15.57 (chimney N). `dsm_max_in_footprint` 18.68 is tree canopy
  over the rear.
- `iou_lidar_tolerant` **0.395**, **waived**, with the reason recorded in verify.json. `src/iou_cells.py` labels
  all 247 lidar-only cells:
  - 68 are the abutting W neighbour way/543159704 (flat 11.5 / 7.8, point std ≤ 0.06).
  - 167 are tree canopy: the street tree over the front yard (v 14–20), the trees S/SW of the rear ell, and the tree
    over the E drive. Point std 0.5–6 m, or above the 10.65 m chimney tops.
  - 11 are front-yard shrubs E of the porch (h 2.6–5.3).
  - 1 is DSM-only.
  - The neighbour- and tree-masked tolerant IoU is **1.000**.
- `iou_osm` 0.734: the OSM outline is ~1 m too narrow on the E, too short at the rear, and has no porch.

## Not modelled in the massing (for the facade pass)

- The porch columns, piers, floor, rail and steps. The cornice brackets: `M_Cornice` is a plain box at the measured
  depth and top.
- The fire escape (E wall, v ~2–5, u 6.85–7.4), downpipes, meters.
- The E-wall parapet / vent blip at the ridge.
- Trees and shrubs (landscape).

## Uncertainties

- The door position and window counts come from one Street View frame partly hidden by the front tree. Check the
  bays before modelling them.
- `M_SECorner` (lower roof 8.2–9.1 at the SE corner of the main block) rests on 15 returns. It could be a roof-access
  / stair housing at the top of the fire escape. It is kept because the returns are a clean plane inside the wall
  line.
- `M_RearDeck` (flat 7.05) could be an open rear porch. The returns show a flat surface at 7.05, so something
  roofs it at that height. Whether the floors below are enclosed is unknown.
- The front slope's material (slate vs asphalt shingle) is unclear at Street View resolution.

## Facades (src/facades.py)

Re-runnable: re-execs massing.py, recolours the dormer cheeks, rebuilds `HENRY_4626_FACADE_N / E / S / DORMER`,
`_PORCH`, `_ROOFS`, `_TRIM_DETAIL`, `_FIREESCAPE_DETAIL` (both cm_collide 0) and `_SIGN_DETAIL`, adds box UVs, runs
the lidar check and saves. Brick skins sit proud of the massing faces (front 0.10 m, E 0.06, rear 0.05) with the
openings recessed to the glass at 0.01 m, so the massing stays the shadow / collider source and the lidar fit is
unchanged. `src/_pre_facades.blend.bak` is the .blend before this pass.

**Evidence** (Street View Nov 2024, reference only, nothing saved):
- pano `DBfMFdrAXkvGN0kowlfNSg` (G u 0.23 / v 22.8, in front of the W end), heading 160: the front nearly head-on;
  the street tree hides the middle bay. `src/svfit.py` fits the camera (xy +-0.25 m, heading, focal) on the
  party-wall line, the cornice top (lidar 7.70), the porch roof edge (lidar 3.88) and the porch columns, then maps the
  pixel readings in `src/sv_front.json` to the front planes. Roughly +-0.15 m across, +-0.2 m up.
- pano `-NSu1lFE6f9-vtjBwWTVTQ` (G u 10.3 / v 22.8, E of the drive), headings 205-225: the NE corner, the whole
  porch, the upper windows' slate hoods, the bracketed cornice, the E wall and the fire escape. `src/sv_east.py`:
  the E wall is seen nearly edge-on, so E-wall positions along v are only +-0.5 m (the ground window near the
  front is better).
- `src/svcal.py` is the shared pinhole helper. Google's fov parameter does not match the viewport focal; the fit
  scales it (x1.18 in the head-on view).

**Front (N, Henry St).** Bays line up on three axes, u 1.48 / 3.52 / 5.61, 2.05 m apart.
- Second floor: three 1-over-1 sashes 0.82 m wide, h 4.85-6.45, white frames, stone sills, and **dark slate-grey
  cornice hoods** (`MAT_RoofShingle`).
- Ground floor (porch floor h 0.70): two tall sashes 0.85 m wide at u 3.45 / 5.60, h 1.45-3.30, with flat slate
  lintels. The **entrance is the W bay**: a dark-red double door (u 0.70-2.06) with tall glass panels, a transom
  (h 2.98-3.28) and a dark painted surround u 0.45-2.31 to h 3.48.
- `SIGN_1`: the small dark plaque just E of the door surround (h ~2.1). Its digits are not legible, so the text is a
  `(...)` note and is not drawn.
- Cornice: the massing box (h 7.20-7.70, out to v 12.88) plus a cream frieze board (6.95-7.20), four scroll
  brackets (at the corners and between the windows, u 0.07 / 2.50 / 4.56 / 6.76), modillions, a crown moulding
  and a short return on the E side.
- **Porch:** four white columns (octagonal, r 0.125) at u 6.47 / 4.38 / 2.28 / 0.20 on brick pedestals to h
  1.38 with stone caps, wall pilasters at both ends, and an entablature beam with a bracket over each column and
  dentils, following the massing roof slab (which falls 0.3 m to the E). Concrete floor at h 0.70 and a brick skirt
  between the pedestals. Dark slatted rails in the two E bays and along the E side. In the W bay, 4 concrete
  risers (0.207 m) go down from the door to the walk, ending at v 15.39.

**E wall (side drive):**
- The brick skin follows the roof line (SE corner, flat, back rise, front slope), with a 0.14 m parapet and a stone
  coping. The NE view shows the brick rising above the roof as a stepped side wall.
- Openings, NE view (v +-0.5 m):
  - ground-floor sash at v 9.5;
  - second-floor sash at v 3.4, on the fire-escape landing;
  - attic sash at v 5.05, on the top landing;
  - a tall painted / boarded opening at grade, v 3.05-3.95;
  - an electric meter with conduit at v 4.5, and a gas meter at v 5.1.
- White downpipe at the NE corner, black one at the rear corner.
- **Fire escape** (black, `MAT_MetalDark`, cm_collide 0), u 6.94-7.70:
  - lower landing v 2.05-4.40 at h 4.62 (lidar returns u 7.0-7.4, h 4.8-6.0 = its deck and rail);
  - a 12-tread stair rising N over it to a top landing at v 4.40-5.65, h 7.25;
  - rails and wall brackets, and a drop ladder to h 2.30 at the S end.
  - The NE views show a high landing with a stair falling S to a lower one. The exact landing heights are not
    measured.

**Rear (hidden by trees in every view): an assumption.**
- Ell S face: two sash bays per floor.
- Ell E face and the rear-deck block's E face: one sash per floor each.
- Dark coping on the main block's exposed S edge, on the SE corner and on the deck. A gutter and a downpipe on the
  ell's low E eave.
- Two small roof items on the flat rear roof: a plumbing vent and a low box.

**Dormer:** grey cladding on the cheeks (`MAT_RoofShingle`), white face with one sash (h 8.45-9.30), raking
boards and a pediment base band.

**Chimneys:** corbelled top course, concrete cap and flue tile.

**Materials (8, the pack budget):**
- From the massing: `MAT_BrickRed`, `MAT_RoofShingle`, `MAT_RoofMembraneDark`, `MAT_TrimWhite`.
- Added in this pass: `MAT_GlassDark`, `MAT_TrimDark` (doors, surround, copings), `MAT_Concrete` (sills, porch floor,
  steps, caps, meters) and `MAT_MetalDark` (fire escape, rail slats, conduit).
- Approximations to stay within 8: the window hoods reuse `MAT_RoofShingle` (same slate grey), and the door surround
  (dark teal-grey in reality) is `MAT_TrimDark`.

**Stats / verify:**
- 3320 triangles, 8 materials, 27 objects. SHADOW 144 tris, COLLIDER 1996 tris; stats ok.
- `hero.mjs verify --accept-iou` (same waiver), ok:
  - roof median 0.105, p95 0.173, bias -0.098 (unchanged);
  - 0 model-only cells;
  - tolerant IoU 0.4069 (up from 0.3946): the porch and fire escape now cover 5 of the 247 lidar-only cells, and the
    242 left are a subset of the cells classified above.

**Renders** (`renders/fac_front_dbf.png`, `fac_ne.png`, `fac_head.png`, `fac_drive.png`): EEVEE, eye 1.6 m above
the DEM, at the two pano spots, head-on from the street, and from the drive. They match the panos for the bay rhythm,
the W-end entrance, the hooded upper windows, the bracketed cornice, the dormer, the porch (columns on pedestals,
rails, steps) and the E wall with its fire escape.

**Open questions:**
- Rear openings are assumed.
- The fire-escape landing heights are estimated.
- The E-wall openings are placed only to +-0.5 m along v.
- The house-number plaque's text is unreadable.
- `data/signs.json` (a shared file, not edited here) needs nothing, because SIGN_1 is a note.
