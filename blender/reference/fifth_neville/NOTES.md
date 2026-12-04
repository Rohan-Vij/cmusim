# Fifth Neville Apartments (`fifth_neville`, OSM way/545283450): massing notes

4705 Fifth Ave at N Neville St (the user calls it "5th and Neville"). **CMU housing**: OSM has
`operator=Carnegie Mellon University`, `amenity=student_accommodation`; CMU Housing Services bought it in Dec 2018 and
runs it as an upper-class apartment residence (163 residents, studios / 1BR / 2BR). Keep `cmu` at its default (true).
The 2-storey "Neville Apartments" at 617 N Neville St (way/545283419) is a separate building (Street View, Mar 2025:
its own hipped green-metal roofs, 4 m W of the deck and 13 m W of this block); it is not part of this hero.

Built c. 1950 (listing data: 136 units, 6 storeys). Red-brown brick apartment block, L-shaped: S bar along Fifth Ave,
E wing running N along the E side. A lower level ("Ground Floor" on CMU's plans, half below the Fifth Ave sidewalk)
plus floors 1-6, flat roof with a low brick parapet.

## Frame

Grid G is world rotated +5.70 deg CCW: `u = x cos + y sin`, `v = -x sin + y cos` (u east along Fifth Ave, v north up
N Neville St). `G(u, v)` in `src/massing.py` converts back. All OSM edges are axis-aligned in G. The OSM outline sits
~1.8 m N and ~1 m inside the lidar roof on every side; the massing uses the lidar.

## Massing (collection `FIFTH_NEVILLE_MASSING`, `src/massing.py`, 196 tris)

| Object | Extent (grid G) | z | Source |
|---|---|---|---|
| `M_Block` | L ring: S face v 261.40, W face u -97.50, E face u -59.30, S bar N (rear) face v 275.00, E wing W face u -72.85, E wing N face v 299.65 | 3.39 (DEM min - 1) -> 22.80 | roof edges (fit.py edge, p50 of per-1 m slices); wall returns (z 8-21) on the same lines to < 0.1 m, so the brick is flush with the parapet |
| `M_Parapet` | 0.35 m ring on the L outline | 22.70 -> 23.40 | edge strip returns 23.0-23.5 (p50 23.42) |
| `M_BalconyRoof` | u -69.38..-61.88, v 259.05..261.50 | 22.30 -> 22.66 | 147 returns p50 22.66 |
| `M_RoofBulkheadW` | u -85.50..-82.45, v 269.05..272.90 | -> 25.95 | brick shaft, hollow top in imagery (p95 26.0) |
| `M_Penthouse` | u -71.00..-65.60, v 269.05..273.60 | -> 28.30 | brick penthouse at the wing junction (p50 28.32) |
| `M_PenthouseHigh` | u -71.00..-69.30, v 269.05..273.60 | -> 29.35 | its W third (29.1-29.5) |
| `M_Chimney` | u -70.00..-68.50, v 272.30..273.60 | -> 30.45 | tall brick chimney (max 30.53), the tallest thing on the roof |
| `M_PenthouseStep` | u -65.60..-64.60, v 269.80..272.60 | -> 25.10 | low step E of the penthouse |
| `M_RoofBulkheadE` | u -70.00..-67.00, v 287.00..290.20 | -> 25.95 | brick shaft on the E wing (p95 26.05) |
| `M_ParkingDeck` | u -95.60..-76.50, v 280.40..303.10 | 3.08 -> 6.98 | deck slab p50 6.98 (979 of 1593 returns at 6.75-7.0) |
| `M_DeckParapet` | 0.30 m ring on the deck | 6.88 -> 8.00 | edge returns 7.75-8.5 |

Roof membrane 22.80 on both wings (p50 of 2311 / 2057 returns). Grade along Fifth Ave and in the rear ~4.5
(DEM 4.4-4.65 in the footprint, 5.0 N of the building, 5.5-5.75 on N Neville St, which rises to the N).

### Parking deck (uncertain ownership)

Not in OSM. A one-level deck with striped parking on its top (Maps 3D) fills the inside of the L: 5.4 m N of the
S bar across a driveway (lidar empty v 275.0-280.4), 3.6 m W of the E wing across a walk (empty u -76.5..-72.85),
its N edge against the neighbouring townhouse rears. Top is ~2.4 m above grade, and a ramp from N Neville St runs down
beside it (Street View) to a lower parking level under it. It is modelled because it is a real 2.4 m structure that
nothing else in the sim draws and its parapet cells sit inside the lidar check; it may belong to the property as a
whole rather than to this block. Facade pass: concrete / brick parapet walls on the S, W and E sides, the deck top
striped asphalt (cars not modelled), the driveway opening on its S side.

## Elevations (for the facade pass)

- Material: red-brown brick on every face (Street View Sep 2026, Maps 3D), a stone/concrete coping on the parapet.
  No visible base course change in the imagery; the lower level shows as a row of short windows at grade.
- Storeys: lower level + 6. Assumed floor levels (lidar can't see them; fits 6 x 2.75 m under the 22.8 roof with a
  raised first floor reached by steps from the sidewalk): lower level ~3.6, floor 1 ~6.0, then 8.75, 11.5, 14.25,
  17.0, 19.75; roof 22.8. Check against Street View window rows before cutting openings.
- Windows: punched single and paired double-hung windows, dark frames, regular bays; the CMU floor plans
  (sources) show the window positions per unit on every floor (S bar: about 12 openings per floor on the Fifth Ave
  face; W face about 5; E wing long faces about 10). Plain brick, no shutters.
- **S face (Fifth Ave)**: at its E end (u -69.4..-61.9) a full-height stack of open balconies, one per floor 1-6,
  concrete slabs with metal railings and a flat roof slab at 22.66 (`M_BalconyRoof`), projecting 2.35 m. Under it
  the **main entrance** (lobby 106 / fire command 117 on the plan): a porch with stairs down to the sidewalk and a
  ramp with metal rails running E, low concrete walls. A CMU banner on the light pole in front (not the building).
  The orange/blue sculpture "The Love of Two Oranges" stands in the planting bed in front of the S face (landscape).
- **W face (N Neville St)**: plain brick, punched windows; Neville St sidewalk 5.5-5.75.
- **E face**: plain brick facing the CDFD lawn; long E wing face.
- **Rear (S bar N face, E wing W and N faces)**: plain brick, punched windows; the driveway and deck behind.
- Roof: dark weathered membrane (`MAT_RoofMembrane`), brick bulkheads and the tall chimney (`MAT_BrickRed`), a few
  small vents (not modelled).

## Lidar check

`node scripts/hero.mjs verify fifth_neville --accept-iou "<reason>"`: roof median 0.02 m, p95 0.13 m,
`iou_lidar_tolerant` 0.9395, 72 lidar-only cells, **0 model-only cells**. The IoU misses the 0.95 gate and the 0.97
target only because of things that are not this building (src/iou_cells.py map, src/_lidar_only.json):
25 cells a separate flat neighbour roof N of the E wing (v 305-306, flat at z 7.5 / 10.3, 5.7 m off the N face) and
tree edges NE of it, 18 the tree crown over the walk N of the E wing (z 7-12.4), 20 street trees at the SE corner and
E of the E wing (scattered returns 7.9-15.9), 6 a small tree in the rear driveway (z 7.7-11.1), 3 DSM smear 1.1 m off
the S bar's N face with no raw returns. The waiver is recorded in `hero/verify.json`; the export pass must pass the
same `--accept-iou` reason again.

## Not modelled

Fifth Ave street trees, the SE-corner tree, the entrance stair / ramp walls (facade or landscape), cars on the deck,
the townhouse rears N of the deck, small roof vents.

## Sources

- https://www.cmu.edu/housing/our-communities/residences/fifth-neville.html (residence page, floor plans)
- https://www.cmu.edu/housing/our-communities/residences/floor-plans/fifth-neville/fifth-neville-lower-level.pdf
- https://www.cmu.edu/housing/our-communities/residences/floor-plans/fifth-neville/fifth-neville-floor-one.pdf
- https://www.cmu.edu/housing/our-communities/residences/floor-plans/fifth-neville/fifthneville-floor6.pdf
- CMU Housing news, Dec 2018: purchase of Fifth Neville Apartments (cmu.edu/housing/about-us/news/2018/fifth-neville.html, now 404)
- Google Maps 3D obliques (8 headings + top-down) and Street View Sep 2026 / Mar 2025, reference only.

## Scripts (`src/`)

`massing.py` (builds the massing, runs verify, saves), `fit.py` (grid / edge / hist in grid G over `_pts.npy`),
`zgrid.py` (DSM - DEM and DEM maps), `iou_cells.py` (lidar-only / model-only cell map; writes `_lidar_only.json`).

## Facades (`src/facades.py`, re-runnable)

`src/facades.py` re-runs `massing.py` (no verify / save), rebuilds every other child collection of `FIFTH_NEVILLE`,
adds box UVs (1 unit = 1 m), runs the lidar check and saves. Total **13,250 tris**, 6 materials (`MAT_BrickRed`,
`MAT_Concrete`, `MAT_RoofMembrane` from the massing, plus the shared `MAT_GlassDark`, `MAT_DarkBronze`,
`MAT_WhiteMetal`), 32 objects. SHADOW 196 tris, COLLIDER 8,705 tris, both ok.

Method: each of the six L walls gets a brick skin 0.15 m (`OFF`) proud of the massing wall, from below grade to the
parapet top (23.40), with punched openings. The glass sits 0.04 m proud of the massing wall, so the reveals are 0.11 m
deep. Skins run past the convex corners by OFF and stop short of the one concave corner (vertex 4). A cast-concrete
coping (23.40-23.47) caps the parapet and skin. The massing stays the shadow / collider source.

### Evidence (reference only, nothing saved or traced)

- Street View **Apr 2023** (leafless), Fifth Ave pano `8lXjmy-W85gvV_ldsyFmjg` (~u -79, v 249), heading 354:
  the whole S face square-on. This is the main source.
- Street View Sep 2026: `eUmnc_Meqz-LtE6PJkSD1w` (h 354), `dY3l15Y4uCdlrLsYoyhITw` (h 30 / 354, S face from the SW),
  `gWafobK1BLIHJZyQXl_SLQ` (h 20, balconies + entrance + ramp from the SE), `THHKGxIS1Z11zun1LHknXw` (h 300, the E face).
- Street View Mar 2025, N Neville St (`LKuu3POy`, `r4JxauseAGOc`): the **W face is hidden** behind the white Second
  Empire corner building (Seoul Mart) and 617 N Neville. The rear faces are not visible from any street either.

### Levels

A lower level half below the Fifth Ave walk (grade 4.5-4.7), then floors 1-6 at **6.05 + 2.75 k**. Windows: sill
floor + 1.10, head floor + 2.40 (the top-row head at 22.20 sits ~1.2 m under the parapet top, as in the square-on
pano). The lower-level windows run 4.95-5.70 (or grade + 0.15 to 5.70). Floor 1 is the entrance porch level.

### Elevations

| Face | Openings | Source |
|---|---|---|
| S (Fifth Ave) | 9 columns, W to E: single -95.20, single -93.00, single -90.75, double -87.25, double -83.35, single -80.60, double -77.65, double -73.75, single -70.80 (single 1.05 m, double 1.80 m wide). 6 rows plus a lower-level row. A small dark square vent (0.30 m, 22.42-22.72) above every top-row window. | Apr 2023 pano, top row scaled between the SW corner (u -97.50) and the W edge of the balcony stack (u -69.38) |
| S, balcony stack (u -69.38..-61.88) | Floors 2-6: an open balcony each (concrete slab, brick front and side upstands to floor + 0.80, light rail at floor + 1.07 with balusters, two white columns at u -65.55 and the E end), two glazed sliders per floor at u -67.20 / -63.90. Floor 1 is the **entrance porch**: a glazed door pair at u -66.90 (1.9 m), a solid dark-bronze sidelight leaf W of it at -68.45, a double window at -63.80, and a podium from grade to 6.05. | Apr 2023 + Sep 2026 SE panos |
| S, entrance | Stairs down S from the porch to the walk (u -69.25..-66.95, 8 risers of ~0.16 m) with handrails. A **ramp** at 1:12 from the porch's E edge runs E along the front (v 259.25..261.30, 17.3 m to u ≈ -44.6, past the SE corner), with a stepped concrete S curb wall and a galvanised top + mid rail. A low brick wall with a coping W of the stairs carries `SIGN_1`. | Sep 2026 panos (ramp and rails run past the SE corner) |
| E | 10 single columns, v 263.9 + 3.70 k, 6 rows plus a lower-level row | Sep 2026 pano from the SE (about 10 columns, lower-level row visible) |
| E wing N face | 3 singles (u -69.6 / -66.1 / -62.6), floors 1-6; a dark-bronze service door at u -66.1, at grade | **assumed** (not visible) |
| S bar N face (rear / driveway) | 7 singles, u -95.0 + 3.40 k; a service door at u -79.0, at grade | **assumed** |
| E wing W face (court) | 7 singles, v 277.6 + 3.35 k | **assumed** |
| W face | 2 singles, v 265.7 / 270.5 | Google 3D oblique from the W (review; low resolution) |

Windows: dark glass, dark-bronze frames (0.06 m) with sash mullions (2 panes on a single, 3 on a double), and a brick
rowlock sill 0.04 m proud. There are no light stone sills in the imagery.

### Signs

`SIGN_1` is a dark panel on the low brick wall by the entrance stairs. Its wording is not legible in any capture, so it
is a `(...)` note and nothing is drawn. The CMU banner in front is on a street-light pole, not on the building.

### Parking deck (ownership still uncertain)

The deck has a light concrete top (`MAT_Concrete`, as in Google 3D; 0.03 m over the slab inside the parapet) and white
stall stripes (3 cm over it):
2.7 m stalls 5.2 m deep along the W and E parapets with an ~8 m aisle between, plus stall end lines. A concrete
coping sits on the deck parapet. The lower-level opening is not modelled: its position is not visible in any capture.

### Roofs

Concrete copings on both bulkheads, the penthouse (both heights), the step and the chimney, plus a dark cap inside the
chimney top. The penthouse has a dark-bronze door on its E face and a louvre band on its S face (assumed). There is a
roof hatch and 5 small vent stacks. The membrane is the massing top.

### Collections

`FIFTH_NEVILLE_FACADE_S/E/N/W/COURT` (skins, balconies, entrance), `FIFTH_NEVILLE_DECK`, `FIFTH_NEVILLE_ROOFS`,
`FIFTH_NEVILLE_SIGNS`, and `FIFTH_NEVILLE_TRIM_DETAIL`. Every object in the last one has `cm_collide = 0`: window
frames, sills, mullions, vents' frames, balcony and ramp rails, deck stripes and small roof vents.

### Checks

- Renders: `renders/facades/sv_apr23_s.png`, `sv_gwaf_se.png`, `sv_thhk_e.png`, `sv_dy3l_sw.png` (WORKBENCH, eye
  1.6 m above grade at each pano). Each was compared with the matching Street View: the column rhythm,
  single/double pattern, rows, balcony stack, porch, stairs and ramp all match.
- Lidar (`hero.mjs verify --accept-iou`): `iou_lidar_tolerant` **0.9463** (was 0.9395 after massing), lidar-only
  cells 64 (was 72), model-only 0, roof median 0.02 m / p95 0.13 m, `model_max_z` 30.53 (chimney cap) vs DSM 30.47.
  No regression. **The waiver reason in `hero/verify.json` was updated** to the 64-cell count. The export pass has to
  pass that updated reason (copy it from `hero/verify.json` `iou_waiver`). The 0.97 target is still missed for the
  same non-building reasons.

### Open questions for review

- The W face, rear faces and E wing N face column counts and service doors are assumed (no street sees them). The CMU
  floor plans (Sources) would settle them.
- Where the parking deck's lower-level entry is, and whether the deck belongs to this property.
- Exact stair direction and ramp length: the imagery shows stairs from the walk to the porch and a long ramp E
  along the front past the SE corner. The 1:12 length is computed, not measured.

## Export pass (after review)

Review fixes are listed in REVIEW.md "Fixes after review". The ramp is now 20.88 m long at 1:12 (foot at u -41.0,
grade 4.31, closed N side and sloped S curb), balcony doors and the porch doors start 0.02 m above the slab, and the deck
top is concrete. Manifest: `data/heroes/fifth_neville.json` (cmu default true, hideProcedural none: 617 N Neville
way/545283419 and the CDFD building way/545283494 stay procedural).
