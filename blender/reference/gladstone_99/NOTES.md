# 99 Gladstone Road (`gladstone_99`, OSM way/27643470): massing notes for the facade pass

CMU-owned house, built 1938. It is a compact **two-storey red-brick house** under a **low hipped roof** (asphalt shingles,
22°). An exterior brick chimney stands on the SW end and a second chimney sits on the ridge right of centre. A rear
(NW) wing under its own hip runs back from the W half. Gladstone Rd runs along the SE (street) front. The lot falls
away steeply behind the house: bare earth is Z 36.0 along the front wall and 33.0-34.5 along the back, so the rear is
a walk-out. A wooded slope runs down toward Tech House. The roof footprint is ~106 m² main + ~29 m² wing. The ridge is
~5.9 m above the front grade.

Script: `src/massing.py` (re-runnable; rebuilds `GLADSTONE_99_MASSING`, runs the lidar check, saves).
Helpers (all read `ref.json` or `src/_pts.npy`): `src/prof.py` (writes `_pts.npy`, world height map), `src/gmap.py`
(min/max/p50/n map in grid G, Z band), `src/demmap.py` (bare earth in G), `src/edges.py` (strip extents), `src/fit.py`
(main roof planes), `src/above.py` (returns above the roof: chimneys), `src/lidar_only.py` (classifies the verify
lidar-only cells), `src/rawcheck.py` (raw-return residual against the model roof).

## Frame

- World: X east, Y north, Z = NAVD88 − 272. **All heights in this file are absolute Z.**
- Grid G: origin O = (654.745, −379.095), the OSM S corner, rotated TH = 28.87°. That is the OSM street-wall bearing,
  and the lidar eave lines are straight in G to ±0.1 m. u = dx·cos + dy·sin (+u = NE, along the street);
  v = −dx·sin + dy·cos (+v = NW, away from the street). `G(u, v)` in massing.py converts to world.
- Elevations: **SE = street front, Gladstone Rd** (wall v −0.50). **SW end** (u −0.64) faces a wooded side yard and
  the bend of Gladstone Rd. **NE end** (u 14.60) faces a driveway/side yard. **NW = rear** (walk-out, wooded slope).
- Gladstone Rd runs ~8-10 m in front of the wall at Z 37.5-38, **above** the house: the front yard/patio slopes down
  to the house.

## Objects (`GLADSTONE_99_MASSING`, 116 tris, all closed)

| Object | Extent in G | Z | Material |
|---|---|---|---|
| `M_Main` | walls u −0.64..14.60, v −0.50..5.76 | base 32.57 → 40.47 | `MAT_BrickRed` |
| `M_RoofMain` | eave edges u −0.98..14.85, v −0.70..6.01; ridge v 2.60, u 2.92..11.82 | soffit 40.27, eave 40.47, ridge 41.85 | `MAT_RoofShingle` (top), `MAT_BrickRed` (soffit/fascia faces) |
| `M_Wing` | walls u −0.64..4.47, v 2.6 (buried)..8.10 | 32.57 → 40.47 | `MAT_BrickRed` |
| `M_RoofWing` | eave edges u −0.98..4.72, v 3.0 (buried under the main roof)..8.35; ridge u 1.94 from v 3.0 to 5.09 | soffit 40.30, eave 40.50, ridge 41.59 | `MAT_RoofShingle` |
| `M_PorchRoofNW` | u 0.45..4.05, v 8.05..9.60 (slab) | 37.95 → 38.25 | `MAT_RoofMembraneDark` |
| `M_RearPorch` | u 4.47..11.25, v 5.71..8.65 | base 32.38; roof z = 37.772 + 0.1535u + 0.0284v (38.6 SW → 39.7 NE) | `MAT_BrickRed`, `MAT_RoofMembraneDark` |
| `M_Chimney_SW` | u −1.12..−0.40, v 1.95..3.45 (exterior, on the SW wall) | 35.11 (ground) → 42.68 | `MAT_BrickRed` |
| `M_Chimney_C` | u 8.55..9.45, v 1.75..2.75 (on the ridge) | 41.21 → 42.72 | `MAT_BrickRed` |
| `M_Annex` | u 16.94..21.86, v 18.60..23.89 (OSM way/544174033) | 24.50 → 28.80 (flat) | `MAT_BrickRed`, `MAT_RoofMembraneDark` (top) |

World corners of the main walls: S (654.43, −379.84), E (667.77, −372.48), N (664.75, −367.00), W (651.40, −374.36).
Wing NW corners: (650.27, −372.31) and (654.75, −369.84). Ridge: from (656.05, −375.41) to (663.84, −371.11).
Chimney centres: SW (652.78, −377.10), centre (661.54, −372.78). Annex centre (661.47, −351.12). Front wall centre
(661.12, −376.15).

## Lidar measurements (USGS 3DEP 2024 QL1)

**The site is under heavy canopy.** Crowns at Z 44-50 cover the NE third of the house, the whole back and the annex,
and they fill the DSM. Every number below comes from raw returns between or under the crowns.

- **Main roof planes** (`fit.py`, lstsq, |res| < 0.15 iterated):
  - SE (street) slope: Z = 40.759 + 0.0026u + 0.4137v (456 returns, median |res| 0.017).
  - NW slope: Z = 42.954 − 0.0043u − 0.4130v (396 returns, median |res| 0.023).
  - SW hip: Z = 40.830 + 0.3536u + 0.0156v (173 returns, median |res| 0.019).
  - Ridge: v 2.60, Z 41.85, level along u. Eaves are Z 40.47 on the SE and NW.
- **NE hip** (under canopy): 6 roof returns at u 13.2..14.4 (Z 41.22 → 40.72) fit slope 0.456, with the eave edge at
  u 14.85. The NE hip is steeper than the SW one (0.354). The NE ridge end is at u 11.82.
- **Roof edges** (plane-member extents): SE v −0.70 (min v −0.76..−0.53 per strip), NW v 6.01, SW u −0.98.
- **Walls** (wall-face returns below the eave):
  - SE: v −0.50 (48 returns, v −0.61..−0.26).
  - SW: u −0.64 (returns −0.68..−0.61).
  - NE: u 14.60 (4 returns at u 14.58-14.70, Z 35.5-37.7, under canopy).
  - NW: no wall returns, so the wall is set one 0.25 m overhang inside the eave, at 5.76.
  - Overhangs are therefore ~0.20 (SE), 0.34 (SW) and 0.25 (NE, NW). The OSM outline is ~0.5 m off to the NE/NW and
    1.3 m too deep at the back.
- **Wing roof** (`fit.py` variant, returns above the main back slope):
  - SW slope: Z = 40.960 + 0.3765u − 0.0205v (47 returns, median 0.017). It is coplanar with the main SW hip, so the
    wing's SW wall is flush with the main SW wall.
  - NE slope: Z = 42.444 − 0.382u − 0.022v (58 returns, median 0.017; edge u 4.72).
  - NW hip: Z = 43.310 − 0.334v (53 returns, median 0.022; edge v 8.35).
  - Ridge: u 1.94, Z 41.59.
- **Flat roof NW of the wing**: Z 38.2 flat (28 returns, median |res| 0.04) over u 0.69..3.90, v 8.53..9.49. It is
  ~4.4 m above the rear grade (33.5-34): a porch roof or deck over the walk-out rear.
- **Rear porch/addition** in the NE re-entrant corner: a plane rising toward NE, Z 38.8 → 39.7 (75 returns, median
  0.06), u 5.49..11.05, v 6.21..8.57, under 44-46 canopy. OSM's back wall (v 7.04) includes it.
- **Chimneys** (`above.py`):
  - SW: 31 returns at u −1.07..−0.31, v 1.92..3.52, top p50 42.62 / p90 42.71. Exterior, on the SW end wall, centred
    under the hip apex.
  - Centre: 20 returns at u 8.60..9.37, v 1.80..2.72, top 42.5-42.79.
  - Returns at u 11.5..12.7, v 2..3, Z 42.4-43.0 sit under a 43.5-43.9 crown. Street View shows no third chimney
    there, only a thin metal vent stack on the roof right of centre (not modelled).
- **Grade** (`demmap.py`): front 35.8-36.1 for u 0..8, dropping to 34.1 at the NE corner. SW end 35.6-35.8. Back
  33.0-34.5. NE end 33.1-34.0. The house base is 32.57, which is 0.3 below the lowest ring cell.

## Imagery survey (reference only)

Google Maps 3D obliques and top-down: the house is a dark hipped roof almost entirely hidden by trees, and the 3D
mesh is a blob. Street View from Gladstone Rd (Jul 2011 and May 2012; there is no newer pano on this dead-end
stretch) is the main source:

- **SE front (street):** two storeys of red-brown running-bond brick. Windows are white 1-over-1 double-hung sashes
  with plain white frames and brick sills.
  - Ground floor, left to right: one window near the SW end, a white downspout, then the **front door** under a small
    **gabled hood** (dark shingles, white pediment with the house number **"99"**). The door sits about 45-55% along
    the front (u ≈ 7.5-8.5; confirm), with a black iron rail and planters. Then a wider (double) window, a second
    downspout, and a window near the NE corner.
  - Upper floor: one window at the SW corner and one above the downspout left of the door. The NE half of the upper
    floor shows plain brick in the 2011 pano, with a conduit/light bracket. Count again in the facade pass.
  - A paved brick patio/driveway fills the front. The patio has a round concrete step left of the door. At the NE end
    the grade falls and a **rock-faced stone foundation** (~1 m) shows, with concrete steps going down beside the
    NE corner.
- **Eaves:** a shallow white/aluminium boxed eave with a gutter all round. The roof is a brown-grey asphalt shingle
  hip.
- **SW end** (from the road bend): the hip with the exterior chimney rising through its apex. There are windows on
  both floors, and a lower brick part to the left (the wing).
- **Rear / NE end / annex:** not visible from any public pano.

## Annex way/544174033 (hide it in the manifest: `hero.mjs manifest gladstone_99 --hide way/544174033`)

The workflow notes call it a porch/chimney/annex on the same parcel. **It is not attached:** it sits ~12 m NW of the
rear wall, 8-10 m down the slope (bare earth 25.2-27.3). It is under continuous 44-46 canopy and is invisible in
Google 3D and Street View. Inside its outline no lidar return falls below Z 28.85, while the 1.5 m ring around it has
shrub returns at 26.2-28. Something opaque at ~28.8 fits that. The returns at 29-33.7 inside it are branches.
Modelled as a plain flat-roofed brick outbuilding (shed or garage) with top Z 28.80, 1.3-3.6 m above the sloping
grade. **Low confidence**: the facade pass should keep it plain. The procedural building it replaces was 21 m tall
from canopy returns.

## Verify (`node scripts/hero.mjs verify gladstone_99 --accept-iou "..."` → `hero/verify.json`, ok)

- `roof_residual_median_abs` **0.168** (target ≤ 0.15, gate 0.3), `roof_residual_p95_abs` **0.232**,
  `roof_bias_median` −0.168. Only 23 DSM cells are compared (canopy). The DSM is a max surface over 1 m cells centred
  on the sample point. On these 0.41 slopes a cell's max sits ~0.2 m above its centre, and the worst cells confirm
  this: centred max of the raw returns = DSM, while the raw median within 0.35 m equals the model. Against the raw
  roof returns (`rawcheck.py`, 1451 returns, canopy and chimneys excluded): **median |res| 0.026 m, p95 0.082, bias
  +0.005** (main 0.027, wing 0.022). The target miss is DSM bias, not model error.
- `cells_model_only_beyond_1m` **0**. `model_max_z` 42.72 (centre chimney).
- `iou_lidar_tolerant` **0.409**, **waived**. `lidar_only.py` reproduces the verify masks exactly (283 cells):
  - 272 are canopy (p90−p10 > 1.5 m or > 9.5 m above grade).
  - 7 have no returns (DSM fill).
  - 3 are a low crown 2-3 m SW of the SW wall (u −2..−3.5, v 0.5..3.5, Z 40.2-41). Street View shows only foliage
    beside the SW corner.
  - 1 is under 4 m (shrub).
- `iou_osm` 0.735: the OSM outline is shifted and too deep, and the annex adds model area outside it.

## Not modelled (for the facade pass)

- The front door hood, stoop step, iron rail and the round concrete step. The front patio paving. The NE concrete
  steps down beside the stone foundation.
- Eave soffits, fascia and gutters, and downspouts. The massing roof solid already overhangs the walls by the
  measured amounts (0.20-0.34 m) with a 0.20 m soffit slab, so trim goes under that soffit.
- The metal vent stack on the SE slope.
- The flat surface at Z 35.0 (u 1.2..3.7, v 10.6..11.7, 1.6-2.4 m above grade, low-spread): a parked car roof or a low
  deck behind the wing. Not modelled.
- Trees (landscape).

## Uncertainties

- **Rear porch/addition** (`M_RearPorch`) and **NW flat roof** (`M_PorchRoofNW`): the roofs are measured, but what is
  under them is not visible. The rear porch is modelled enclosed (OSM includes it in the footprint) with a roof
  rising toward the NE, which is unusual. It may be an open porch or deck at first-floor level (Z ~36) over a
  walk-out basement. The NW flat roof is modelled as a slab only. The facade pass can add posts.
- Ground-floor level: the front door is about one step above the patio (Z ~36.0), so the first floor is at ~36.2 and
  the second at ~38.8. The eave at 40.47 is only ~4.5 m above the front grade, so storeys are low (~2.6 m). The rear
  walk-out basement floor is ~33.5.
- The NE hip slope (0.456) rests on 6 sub-canopy returns.
- Window counts come from two 2011/2012 panos at ~15 m. The upper floor's NE half and the whole rear are unknown.

## Sources

- USGS 3DEP PA_17County_D24 lidar (2024, QL1), via `ref.json`.
- Google Street View, Gladstone Rd, Jul 2011 / May 2012; Google Maps 3D / top-down (reference only, not saved).
- Workflow notes: CMU-owned, 1938, two storeys, brick, ~124 m².

## Facades (`src/facades.py`, re-runnable)

`facades.py` re-runs `massing.py` (without verify or save), rebuilds every child collection of `GLADSTONE_99` except
the massing, adds box UVs (1 unit = 1 m), runs the lidar check and saves the file. Each wall gets a brick skin 0.06 m
proud of its massing face. Openings are recessed back to the glass plane (w 0.015). Below Z 36.20 a rock-faced stone
foundation sits 0.09 m proud. The massing eave slabs' soffit and fascia faces (slot 0 of `M_RoofMain` / `M_RoofWing`)
are recoloured `MAT_TrimWhite`, because Street View shows a boxed white aluminium eave.

**Collections:** `FACADE_SE`, `FACADE_NE`, `FACADE_NW`, `FACADE_SW`, `FACADE_ANNEX`, `ENTRY` (stoop, steps, round
step), `ROOFS` (door hood, chimney caps, porch posts), `TRIM_DETAIL` (sashes, sills, gutters, downspouts, rails, meter,
lamp, conduit, vents; `cm_collide = 0`), `SIGN_DETAIL` (`SIGN_1` = "99" on the hood pediment).
**8 materials:** `MAT_BrickRed`, `MAT_RoofShingle`, `MAT_RoofMembraneDark`, `MAT_TrimWhite`, `MAT_Glass`,
`MAT_Concrete`, `MAT_RailSteel`, `MAT_Fieldstone` (shared value with boss_house).
**2,316 tris** (collider 1,626, shadow 116).

### Evidence (reference only, nothing saved)

- **SV Jul 2011, pano UBfbk9Em3T1StNiq7bPbIg, heading 331.** The SE front head-on. Fitted on the two front corners
  (u -0.64 / 14.60; the pano GPS was 1.0 m off in u) and vertically on the soffit (40.27) plus the patio at the SW
  ground window (35.85). All front positions come from this fit to about ±0.1 m.
- **SV Jul 2011, pano jae62VTt0rKYTL3WhFDkkg, headings 20 / 340 (road bend).** The front from the SW, the exterior
  SW chimney with a clay flue pot, and the fenced SW side yard.
- **SV Jun 2019, pano bsTXse0evSxzZJjZS41uTA, headings 292 / 322 (NE).** This is newer than the 2011 / 2012 panos
  NOTES had. It shows the NE end and the front from the NE:
  - a white **corner window** at the front NE corner (a wide pane on the front, a narrow one turning onto the NE wall);
  - two upper windows and a ground-floor pair on the NE wall, and a downspout;
  - stone foundation on the whole NE end, with a white basement door and a lamp near the front;
  - a vent stack and two box vents on the SE slope;
  - the shingled gabled hood with a white pediment marked "99" on two white brackets;
  - a concrete front walk and a black iron fence (the fence is landscape and is not modelled).

### What is modelled (Z absolute, u / v in grid G)

- **SE front.** Window heads are at 37.65 on the ground floor. Upper windows sit high, just under the soffit.
  - Upper floor: a short wide pair at u 0.50 (1.62 wide, Z 39.05-40.02) and a taller single at u 5.91 (38.12-39.42,
    maybe a stair landing). The NE half is plain brick.
  - Ground floor: a tall pair at u 1.95 (36.00-37.65); the **door** at u 8.37, 0.90 wide (sill 36.15, 2.0 m, white leaf
    with a glazed top); a short pair at u 10.65 (36.71-37.65); the corner window's front leg at u 13.42-14.50
    (36.25-37.65).
  - Downspout at u 3.85. Meter at u 11.5 with a conduit up to a lamp bracket at u 10.35 under the eave. White wall
    vent at u 12.3. Glass-block basement window at u 13.0-13.9 (34.62-35.10) in the stone.
  - Stone foundation from u 10.05 to the NE corner, top at 36.20.
- **Entry.**
  - Concrete landing u 7.52-9.22, 1.45 m deep, top 36.15.
  - Seven 0.17 m risers going down NE along the wall to u 11.3 (Z 34.96), following the falling walk.
  - Black iron rails on the landing's SW end and down the NE steps.
  - Gabled hood: eave 38.27, apex 38.77, 0.80 m deep, shingled, with a white pediment, cornice and brackets.
    `SIGN_1` = "99" is on the pediment.
  - Round concrete half-disc step at u 5.74 (r 1.05, top 36.57).
- **NE end.**
  - Corner-window return at v -0.38..0.12.
  - Ground-floor pair at v 2.85 (36.25-37.65).
  - Upper windows at v 0.35 and 3.90 (39.05-40.02).
  - White basement door at v 0.60 at grade (~33.6), with a lamp above.
  - Downspouts at v 1.6 (SV) and at the back corner (assumed).
  - Stone from grade to 36.20 along the whole wall.
- **Roof.**
  - White gutters on every eave edge.
  - Concrete caps on both chimneys, and a clay flue pot on the SW chimney (0.22 m; `model_max_z` is now 42.92).
  - A vent stack at u 5.8, v 1.9, and box vents at u 10.6 / 12.5 near the ridge (positions ±0.5 m).
- **Annex** (way/544174033): kept plain, with only a white metal coping round the flat roof. Nothing about it is
  visible.

### ASSUMED (no view; the review should treat these as placeholders)

- **SW end:** windows on both floors at v 0.75, 4.65 and 7.00 (wing). The chimney sits between them.
- **Rear main block NE of the porch:** a window per floor at u 13.0, a walk-out basement door at u 12.3, and stone
  below 36.20.
- **Rear porch / addition (`M_RearPorch`):** treated as a glazed sun porch at ground-floor level over a walk-out
  basement.
  - Three window pairs on the NW face and one on the NE face (36.55-38.10).
  - A basement door at u 9.0 and a basement window at u 6.4.
  - White fascia along its roof edges, and a downspout.
  - Above its roof, the main rear wall and the wing's NE face are plain brick.
- **Wing NW face:** a walk-out door at u 2.25 under the flat porch roof, and a window per floor above it. Two white
  posts (0.14 m) carry the flat porch roof (`M_PorchRoofNW`) down to the slope.

### Lidar (`hero.mjs verify --accept-iou`, ok)

| Metric | Value | Change from massing |
|---|---|---|
| `iou_lidar_tolerant` | 0.4208 | was 0.4092 |
| `roof_residual_median_abs` | 0.168 | unchanged |
| `roof_residual_p95_abs` | 0.232 | unchanged |
| `cells_model_only_beyond_1m` | 0 | unchanged |
| `model_max_z` | 42.92 | flue pot added |

There is no regression. The skins and stoop add a little footprint where the lidar sees canopy.

### Renders

Renders are in `renders/facades/` (Workbench, eye 1.6 m over `REF_terrain` at the pano spots):

- `front.png` / `front_wide.png`: 2011 head-on view.
- `sw.png`: 2011 road bend.
- `ne.png` / `ne2.png`: 2019 NE view.
- `rear.png`: rear from above.

Window counts and positions, the door, hood, stone line, meter and steps match the panos. The long thin dark diagonals
in the front renders are Workbench shadows of the rails and conduit, not geometry.
