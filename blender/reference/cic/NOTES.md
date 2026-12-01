# Collaborative Innovation Center (CIC): massing hand-off notes

OSM way/27591069, 4720 Forbes Ave. Massing collection: `CIC > CIC_MASSING` in `blender/cic.blend`
(68 objects, 996 tris). Frame: X = east, Y = north, Z = NAVD88 − 272.0 m, 1 unit = 1 m. Built in place.
`M_Base` bottom is at −15.94 (1 m below the lowest DEM cell under/around it), so walls already run below grade everywhere.

## 1. Published facts

| Item | Value | Source |
|---|---|---|
| Name | Robert Mehrabian Collaborative Innovation Center | cmu.edu/cdfd |
| Completed | 2005 (early); CMU + RIDC + J.J. Gumberg Co. | cmu.edu/cdfd, CMU Today 2006 |
| Design architect | dggp Architecture, Pittsburgh (lead Gary Gardner) | cmu.edu/cdfd, CMU news 2003 |
| Size | 136,000 sq ft tenant/research space ("four-story dry-lab research facility"), on top of a **238-car garage**; footprint about 30,000 sq ft (about 2,790 m²; lidar footprint 3,060 m²) | CMU news 2003, asumag.com |
| Plan | "three rectangular blocks of space around a central building core" | asumag.com |
| Facade | **terra cotta rainscreen**, beige baked-clay panels hung off the wall with an air gap, plus a lot of windows | cmu.edu/cdfd, CMU Today 2006 |
| Site | former surface lot at the campus edge with a 60 ft drop to the railroad cut on the west; a pile-driven retaining wall holds a "four-story cliff" | asumag.com, cmu.edu/cdfd |
| Other | LEED Gold; raised-floor underfloor air; 6,000-gal rainwater tank; structural Churches Engineering; CM PJ Dick | cmu.edu/cdfd |

Sources:
- https://www.cmu.edu/cdfd/buildings/cic/index.html
- https://www.cmu.edu/cmnews/extra/2003/030117_phollow.html
- https://www.asumag.com/mag/project-file-sharing-research
- https://www.cmu.edu/cmnews/extra/060629_cic.html

## 2. How the plan is organised

- The plan is an irregular quadrilateral. Its north wall faces Forbes (Forbes crosses the railroad cut on a bridge
  just north of the building) and its east wall faces Hamburg Hall. The west wall faces the railroad cut / Boundary St,
  and the south wall faces the lower service road.
- The north and east walls lie on a grid rotated about **2.6° CCW** from the frame.
- The **west wall is skewed 11.8°** (it follows the cut). The **south wall runs at −16.9°**, and the **SE diagonal at 16.6°**.
- Ground falls hard to the west. Grade is about +3.4 on the east (Hamburg side), about +2.7 at the NE corner on Forbes,
  about −10 at mid-north (a sloped walk/drive runs down along the north face, z −5 → −11), about −14.5 along the
  whole west face, and −3 … −6 on the south.
  - So the building shows about **17.5 m** (4 storeys) on the east and **35 m** (garage levels + 4 storeys + top) on the west.

## 3. Levels (raw lidar medians; floor levels inferred)

| Z | What the lidar shows |
|---|---|
| −14.5 | west grade (railroad cut side) |
| +3.4 | east grade, the probable L1 / main entry level on the Hamburg side |
| 5.2 – 5.4 | sparse returns of an east-side canopy/trellis (see 5) |
| **16.67** | roof of the 4-storey lower body: ledges/terraces 2.5–3.5 m wide on the E, W and NE-north sides, around a setback top floor |
| **19.82** | edge of a projecting white roof eave (0.5–1.0 m wide) on the E and W sides |
| **20.86** | main roof membrane (±0.1 m drainage dish) |
| **21.17** | parapet top, about 0.55 m wide (modelled as `M_Parapet`) |
| 22.95 | raised parapet/fascia frame at the NW corner: an L of the north leg plus the west leg |
| 22.7 – 24.8 | rooftop louvered screens and AHUs |
| **27.15** | rooftop penthouse (with fans; lidar max 29.1 is fan stacks / stair) |

Inferred floors on the east: L1 about 3.6, L2 about 7.9, L3 about 12.3, **L4 = top floor at 16.67** (setback storey),
roof 20.86. That is about 4.3 m floor-to-floor, which fits "four-story" and raised floors, and gives 4 office floors on
the east. Below L1 the garage (238 cars) fills the west half and drops toward the cut. It probably has 4–5 garage levels
at about 3.3 m (west grade −14.5 to L1 3.6 is 18 m). **Not verified from drawings**: take the floor heights from
imagery in the facade pass.

## 4. Objects (all in `CIC_MASSING`)

| Object | Z | Material | Outline (world XY, CCW) |
|---|---|---|---|
| `M_Base` | −15.94 → 16.67 | MAT_TerraCotta / roof MAT_RoofMembrane | SW (−116.09,−141.70) → S wall → chamfer (−75.00,−154.15),(−74.02,−153.90) → SE diagonal → (−68.38,−135.00) → **SE notch** (−70.85,−134.55),(−69.25,−129.85) → (−65.72,−129.85) → E wall → (−67.57,−88.20) → step out (−66.17,−88.20) → (−66.63,−77.62) → **NE re-entrant** (−70.60,−77.62),(−70.60,−74.38) → N wall (projecting part) → (−90.20,−75.30) → step (−90.20,−76.39) → NW (−102.54,−76.94) → W wall |
| `M_TopFloor` | 16.67 → 20.86 | MAT_Glass | (−114.93,−142.05) → S → chamfer → SE diag → (−68.38,−135.00),(−70.85,−134.55),(−69.58,−130.82) → E (−71.93,−77.19) → N (−90.20,−78.07) → (−90.20,−76.39) → NW (−100.85,−76.87) → W kink (−108.66,−121.61) |
| `M_Eave` | 19.32 → 19.82 | MAT_MetalPanel | eave edge: like the top floor but E line x = −0.0445y − 74.71, W lines kinked at (−109.08,−120.68), NW (−101.59,−76.90). The 0.5 m thickness is assumed |
| `M_Parapet` | 19.32 → 21.17 | MAT_MetalPanel | ring 0.55 m inside the `M_TopFloor` outline |
| `M_ParapetNW_N`, `M_ParapetNW_W` | 19.32 → 22.95 | MAT_MetalPanel | north leg x −103.2 … −90.8, 1.0 m deep; west leg y −92 … −77.6, 0.8 m wide on the eave line |
| `M_Penthouse_*` (2) | 20.81 → 27.15 / 27.22 | MAT_MetalPanel | main: (−87.18,−123.92),(−80.19,−123.61),(−80.95,−106.63),(−87.95,−106.94), 7 × 17 m |
| `M_RoofMech_*` (60) | 20.81 → 21.8 … 26.0 | MAT_Louver | auto-extracted rectangles ≥ 2 m² (see 7); nested layers at about 23, 24.7 and 26 |

Lines and constants are in `src/geom.py`, fitted by `src/fit_edges.py` with median residual 0.05–0.08 m.
The SE corner is chamfered about 0.6 m because the lidar corner is clipped.

## 5. Elevations (from Google 3D obliques, 8 headings + top-down, Dec 2026)

- **North / Forbes**
  - Beige terra-cotta panels with punched windows in a regular grid: about 4 bays of single and paired windows per
    floor, plus a glazed vertical strip.
  - The top floor is a continuous glass band under a thick white eave.
  - At the **NE** the lower body projects 1.1 m north of the top floor east of x = −90.2, and there is a
    re-entrant corner at (−70.6,−77.6). Its 16.67 roof reads as a ledge.
  - The NW part (x < −90.2) is flush full height, with the raised white frame (`M_ParapetNW_*`) above.
  - Grade falls about 13 m along this face to the west, so the garage storeys show at the west end.
- **West / railroad cut (tallest face, about 35 m)**
  - A tall, mostly glazed grid with slender vertical fins/mullions and horizontal spandrel bands at each floor.
  - Garage levels at the bottom (open/louvered).
  - The top floor is set back about 1–3 m behind the 16.67 ledge, and the ledge widens to about 3 m around y ≈ −120,
    where the top-floor wall kinks.
- **South**
  - Terra cotta and windows with **horizontal sunshade blades at each floor**.
  - The top floor is flush with the face (no ledge), and the eave/parapet line continues.
  - The ground has a lower service road and parking with trees.
- **East / Hamburg plaza**
  - The lower body (4 storeys, terra cotta, banded windows) has its roof ledge at 16.67, 3.2–4 m deep. The top floor
    is set back with **ribbon glazing** under the projecting white eave (19.82, about 0.7 m).
  - The east wall steps out 1.4 m north of y = −88.2.
  - **SE notch** (x −70.9 … −65.7, y −135 … −129.9): an open recess the full height of the building. It may be a
    service court or stair; check it in Street View.
  - Sparse lidar returns at z 5.2–5.4 lie in three lines across x −67 … −64.5 at y ≈ −113, −118/−119 and −125/−126.
    They are probably a glass or steel **entrance canopy / trellis** on the east face (probably the CyLab entrance).
    This is not modelled; the facade pass should add it at about z 5.0–5.4, projecting about 2.5 m.
  - Small flat returns at z 5–6.5 sit around the NE corner on Forbes, x −69 … −65, y −77 … −68. They may be a
    canopy or planting; this is unconfirmed.
- **Roof**
  - White membrane with a perimeter parapet. A large **tan louvered screen enclosure** around the AHUs takes up the
    central and west roof.
  - The **penthouse** (27.15) has a bank of large exhaust fans on its west side.

Materials used: MAT_TerraCotta (0.80,0.71,0.56) beige rainscreen; MAT_Glass; MAT_MetalPanel (white eave,
parapets, penthouse); MAT_RoofMembrane; MAT_Louver (tan screens).

## 6. Verification (verify_against_lidar.py on the CIC collection)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | **0.06 m** | ≤ 0.15 |
| roof_residual_p95_abs | **0.24 m** | ≤ 1.0 |
| cells_model_only_beyond_1m | **0** | 0 |
| iou_lidar_tolerant | **0.952** | ≥ 0.97 (**not met**, see below) |
| iou_lidar / iou_osm | 0.884 / 0.974 | |
| cells_lidar_only_beyond_1m | 168 | |

**All 168 lidar-only cells are non-building.** I checked each cluster against the raw points. Every one has DSM ≤ 12.7,
while the lowest CIC roof is 16.67.

| Clusters | Cells | Where / height | Diagnosis |
|---|---|---|---|
| South | about 70 | y −151 … −159, 2–10 m above DEM, raw z std 1–3 m | trees, parked cars, service-road clutter |
| SE | 52 | x −70 … −63, y −150 … −137, z 3–12.7, std 4.1 | trees beside the SE diagonal |
| North (blobs 17–19) | 23 | flat, z −11 → −5, rising eastward | a sloped walk/drive down along the north face; the DEM there is too low |
| NE | 16 | z 5–6.5, 2.5–3.8 m above grade | canopy, planting or Forbes sidewalk furniture |
| East | 4 | x = −65, z 5.4 | the sparse east canopy (see 5) |
| West | 6 | no raw points | DSM interpolation smear on the west face |

Reaching 0.97 would mean modelling trees and ground, so I did not inflate the massing.

## 7. Regenerating

- `cd pipeline && uv run python ../blender/reference/cic/src/fit_edges.py` prints the edge-line fits.
  Constants are copied by hand into `geom.py`.
- `cd pipeline && uv run python ../blender/reference/cic/src/extract_roof.py` writes `src/roof_boxes.json`:
  - a 0.5 m max-z raster in the 2.57° grid, inside the top-floor outline inset 1.2 m
  - layers above 21.76 / 23.9 / 26.0
  - greedy maximal rectangles ≥ 2 m²
- `blender -b blender/cic.blend --python blender/reference/cic/src/massing.py` rebuilds `CIC_MASSING`
  (idempotent) and saves.
- `blender -b blender/cic.blend --python blender/reference/cic/src/verify.py` prints `VERIFY {...}`.

## 8. Uncertain / not modelled

- Floor levels and the number of garage levels are inferred, not taken from drawings (see 3).
- Eave thickness (0.5 m), and whether the 19.82 band is a projecting eave or a sloped fascia, are unresolved.
  The top-floor wall position under it is taken from the parapet outer edge (±0.5 m).
- The 16.67 band could be a walkable terrace or just a ledge / sunshade top; imagery suggests a ledge with
  a low edge.
- SE notch: its use and depth, and whether it is open to the sky at all levels. Lidar shows no returns inside.
- Rooftop screens are modelled as solid boxes. The real ones are open louvered enclosures about 3.8 m tall.
  Facade/roof pass: hollow them out.
- Not modelled: entrance canopies (E, NE), garage entrance(s) (probably the south or west service road),
  window/fin/sunshade detail, rooftop fans.

## 9. Facades (pass 2)

Script: `src/facades.py` (re-runnable, run after `massing.py`):
`blender -b blender/cic.blend --python blender/reference/cic/src/facades.py`. It rebuilds the `M_Base` mesh
from `geom.py` with per-face insets, clears and rebuilds the child collections of `CIC`, and saves.
Result: **18,182 triangles** for the whole `CIC` collection (massing 1,108), well under the 60k budget.

| Collection | Contents |
|---|---|
| `CIC_FACADE_E` | Hamburg side. Ground-floor glass arcade 1.6 m deep behind 0.6 m terra-cotta columns (every 2 bays), soffit 7.4. 11 punched paired windows per floor on F2–F4 (3.6 m pitch, 2.4 × 2.05, low transom, grey metal surround, 0.3 reveal). Darker terra-cotta course at each floor. SE diagonal and notch are punched, with louvred garage vents below F1. Steel trellis canopy (3 beams at y −125.5 / −118.5 / −113, z 5.0–5.4, lidar) over double doors at grade 3.63. |
| `CIC_FACADE_N` | Forbes side. East part: 3 paired windows per floor plus a full-height glazed stair strip at the x = −90.2 step. NW block: a single and a paired window column (Street View), louvred vents on the exposed garage levels. NE re-entrant corner: glass entrance wall 0.7 m back with doors at grade 2.81, plus a flat white canopy at z 6.0 (lidar returns z 5–6.5). |
| `CIC_FACADE_W` | First 12.4 m south of the NW corner: terra cotta with punched windows. Rest: ribbon wall. Glass line 0.85 behind the wall line; terra-cotta piers every ~7.5 m; white floor-line ledges (0.85 deep) at F1–F4; white spandrel band (`MAT_SpandrelGlass`) 0.95 tall under light blue-green vision glass (`MAT_GlassLight`); mullions every ~1.25 m (one shared mesh + Array). Garage −14.5 … 3.5: concrete base, horizontal slat screen (0.10 slats at 0.30) with one dark opening per bay per garage level, plus guard rails. |
| `CIC_FACADE_S` | Same ribbon/garage system as the west, plus a sunshade blade at head height on each floor. Corner piers. |
| `CIC_TOPFLOOR` | Set-back glass top floor: white mullions every ~1.5 m (shared mesh + Array), a 0.75 spandrel sill band, and a white head band under the eave. NW block top storey is terra cotta with the same single + pair windows (it rises flush to the raised NW frame). |
| `CIC_ROOF` | Two exhaust fans on the penthouse at (−82.0, −111.8) and (−81.7, −118.7), r 1.0, top 29.2 (lidar clusters). Horizontal louvre blades (0.10 at 0.35) on every face of the larger rooftop screen boxes (plan area 12 m² or more, 1.5 m or more tall; 520 blades). |

**Levels used** (Street View 2023–2025 plus the lidar):
- garage levels −14.5 / −10.9 / −7.3 / −3.7 / −0.1, behind the screen on W, S and the exposed N
- F1 3.5 (east grade storey), F2 7.4, F3 10.5, F4 13.6
- lower-body roof 16.67, top floor 16.67–20.86

The west face shows 5 glazed bands above the slat screen (F1–F4 plus top) and the east shows ground + 3 rows, which
supports this. The exact slab heights are not measured: perspective from the Neville St pano suggests the screen top
may be nearer 0 m than 3.5 m.

**Massing edit:** `M_Base` is now 3 stacked prisms:
- garage band (ZG → 3.5)
- ground band (3.5 → 7.4)
- upper band (7.4 → 16.67)

Per-face insets:
- terra-cotta faces: 0.30
- ribbon faces: 0.95 (dark `MAT_Void` face behind the glass and slats)
- east arcade faces: 1.70 in the ground and garage bands
- NE entrance faces: 0.70

Every outer facade surface stays at the lidar wall line (w = 0). Only the two canopies project, and both have lidar
returns.

**Street-level comparisons** (render_view.py WORKBENCH, `--hide-ref`, eye at the Street View pano position):
- **N:** Forbes bridge at (−85.7, −54.65, 4.3), heading 190. Window columns, stair strip and NW block now match.
- **E:** plaza at (−59.87, −109.81, 5.2), heading 255. Arcade, columns and paired windows match.
- **W:** S Neville St lot at (−141.33, −120.85, −14.6), heading 80. Slat screen with openings, ribbon bands, piers and the terra-cotta north end match.
- **S:** Hamerschlag Dr at (−127.13, −187.63, −13.4), heading 20. Ribbon bands over the screen match.

Not modelled:
- the two-storey projecting glass bay in the middle of the west face (seen in Street View; lidar does not show it beyond the line)

**Lidar check after facades (whole CIC collection):**

| Metric | Value | Massing pass |
|---|---|---|
| roof_residual_median_abs | 0.06 | 0.06 |
| roof_residual_p95_abs | 0.24 | 0.24 |
| cells_model_only_beyond_1m | 0 | 0 |
| iou_lidar_tolerant | 0.9542 | 0.9516 |
| cells_lidar_only_beyond_1m | 159 | 168 |

The canopies filled 9 of the lidar-only cells. Nothing regressed.

**Signage:** none was legible in the imagery used, so no `SIGN_<n>` panels were placed. I did not want to invent
wording. A later pass should add them from a close photo, for example the building name at the NE Forbes entrance
or tenant signs on the east arcade.

**Open items:**
- floor slab heights (see above)
- whether the east arcade columns are round (they look square-ish in 2023 Street View)
- the rooftop screens are still solid cores with louvre blades on their faces, not open enclosures
- no terrace railings were seen on the 16.67 ledges, so none were modelled
