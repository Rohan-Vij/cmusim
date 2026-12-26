# Newell-Simon Hall: massing hand-off notes

Massing collection: `NEWELL_SIMON > NEWELL_SIMON_MASSING` in `blender/newell_simon.blend` (25 objects, 572 tris).
Frame: X = east, Y = north, Z = NAVD88 − 272.0 m, 1 unit = 1 m. Built in place. Every ground-based volume's bottom sits
1 m below the lowest DEM cell under it (1.5 m buffer), so walls already run below grade.

Regenerate and check:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/newell_simon.blend --python blender/reference/newell_simon/src/massing.py   # build + save
    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/newell_simon.blend --python blender/reference/newell_simon/src/verify.py    # lidar check (read-only)

`src/lidar/` has the numpy helpers used to measure everything (plane fits, sections, a verify replica, tree test,
rooftop-stack extraction). See `src/lidar/README.txt`. `src/lidar/spec.py` mirrors the roof heights of `massing.py`.

## 0. Facts (published)

- Named for Allen Newell and Herbert A. Simon. It is in the NW part of campus, at 4804 Forbes Ave (OSM address). OSM gives `building:levels` 6.
- The building was built on top of two earlier buildings, Buildings C and D, which CMU acquired from the U.S. Bureau of Mines (Wikipedia).
  CMU bought the Bureau of Mines complex in 1985. Its Main Building (Building A) is now Hamburg Hall, which is the same style:
  buff brick under green standing-seam hipped roofs (see `blender/reference/hamburg_hall/NOTES.md`).
- CMU CDFD (Joe Greenaway project list) dates "Newell Simon Hall and Bridge to Wean Hall" to 2001. The renovation/addition and
  the enclosed bridge to Wean are one project.
- Tenants: the HCI Institute, the Robotics Institute, and the Quality of Life Technology Center.
- No published architect, height, floor area or material spec was found. Materials below come from imagery.
- Sources:
  - https://en.wikipedia.org/wiki/Newell_Simon_Hall
  - https://www.cmu.edu/cdfd/about/greenaway.html
  - https://en.wikipedia.com/wiki/Main_Building,_U.S._Bureau_of_Mines
  - Google Maps 3D obliques (headings 0/45/90/135/180/270 plus top-down, Dec 2026). No imagery was saved.
  - USGS 3DEP 2024 lidar (`ref.json`).

## 1. Plan

One plan grid. Every wall runs at **TH = −15.6°** (15.6° clockwise from east) or perpendicular to it.
Grid frame G: `x = u·cosTH − v·sinTH`, `y = u·sinTH + v·cosTH`. `massing.py` is written in G. World corners are given below.

The plan is a **ladder**:
- **North bar** (old Building C): runs E–W (along u), and its two ends project north as **hipped end pavilions**.
- **South bar** (old Building D): parallel to the north bar, about 3 m wider and 0.7 m taller.
- Between the bars, from west to east:
  - a flat-roofed **west infill** (red-brown roof, glass west wall)
  - a hipped N–S **cross wing**
  - a flat-roofed **east infill** with a glazed barrel skylight
- **Enclosed bridge to Wean Hall**: leaves the middle of the south face and runs 27 m south to Wean's north face.
- **Glass skybridge to the Gates Center**: leaves the east face of the north bar, south half.

| Object | Wall rectangle, world SW / SE / NE / NW | Top |
|---|---|---|
| `M_NorthBar` | (−42.4,−167.3) / (22.7,−185.5) / (27.3,−169.0) / (−37.8,−150.9) | eave 13.90, ridge 19.00 |
| `M_NorthPavilionW` | (−42.4,−167.3) / (−26.1,−171.9) / (−20.4,−151.6) / (−36.7,−147.0) | eave 13.90, ridge 18.95 (N–S) |
| `M_NorthPavilionE` | (6.4,−180.9) / (22.7,−185.5) / (28.3,−165.2) / (12.0,−160.7) | eave 13.90, ridge 18.95 (N–S) |
| `M_SouthBar` | (−44.4,−197.3) / (14.8,−213.8) / (20.2,−194.5) / (−39.0,−178.0) | eave 13.85, ridge 19.69 |
| `M_CrossWing` (between the bars) | (−25.9,−181.6) / (−12.4,−185.4) / (−9.9,−176.4) / (−23.4,−172.6) | ridge 18.97 (N–S) |
| `M_InfillWest` (+ `_Strip`) | (−38.3,−178.2) / (−28.4,−180.9) / (−25.9,−171.9) / (−35.8,−169.2) | 13.85 (strip 12.95) |
| `M_InfillEast` (+ `_Roof` slab) | (−12.4,−185.4) / (20.1,−194.5) / (22.7,−185.5) / (−9.9,−176.4) | 14.25 |
| `M_BridgeWean` | (−22.2,−231.2) / (−17.2,−232.5) / (−10.0,−206.9) / (−15.0,−205.5) | 8.95 → spring 12.70 → crown 13.45 |
| `M_SkybridgeGates` | (23.0,−184.2) / (36.6,−188.0) / (37.7,−183.9) / (24.1,−180.1) | 9.0 → 14.05 |

## 2. Roofs (all measured from the raw lidar points)

- **Every hipped slope is 0.50 (6:12, 26.6°).** Robust plane fits give 0.494–0.503 on 14 slopes, with a point MAD of about 0.02 m.
- **Eaves overhang the walls by 1.65 m** on every face where both were measured:
  - N main face: wall v −155.45, eave −153.80
  - N pavilions: −151.5 / −149.85
  - S face: −201.95 / −203.62
  - S-bar W end: u 10.25 / 8.65
  - E ends: 71.7 / 73.35
- Eave edge heights: **13.90** (north bar and pavilions) and **13.85** (south bar). The fascia is modelled 0.35 deep, 13.55–13.90.
- Ridges:
  - North bar: **19.00** at v −164.0 (lidar 18.95), from u 12.75 to 63.15.
  - Pavilions: their N–S ridges at u 12.65 / 63.25 meet the bar ridge at the same height. The pavilions therefore read as two hipped
    gables projecting north, with valleys into the bar's north slope.
  - South bar: **19.69** at v −191.94, from u 20.3 to 61.7.
  - Cross wing: **18.97** along u 29.6, running from the north-bar ridge into the south bar's north slope. Its roof
    is cut by the infill roofs at u 23.9 (z 16.1, a 3 m brick wall above the west infill) and u 37.9 (z 14.8).
- **Material**: green standing-seam metal (patinated-copper colour) on every hip and dormer. It is the same
  `MAT_CopperRoof` as Hamburg Hall, with seams running down the slope. The fascia and soffit should match Hamburg's.
- **West infill roof** (`MAT_RoofMembraneRed`): a red-brown flat roof at 13.85. In the obliques it looks very slightly curved.
  A lower strip at 12.95 runs along the cross wing's west wall (u 21.3–23.9).
- **East infill roof**: membrane at 14.25, with a gutter at about 13.3–13.6 along both bars.
  - The middle carries a **glazed barrel skylight** (dark glass on a light grid, visible in every oblique and the top-down).
    It runs about u 45–72, v −180 … −175 (world from about (−2.5,−184) to (23,−191)). The lidar shows gaps there (glass).
  - The facade pass should model it as a low glass vault on the 14.25 deck, not as an opaque solid.
  - At its west end (u 38–41, next to the cross wing) the DSM has 15.0–15.5 bumps: skylight frame or roof hatches. Not modelled.
- **Rooftop exhaust stacks** (`M_RoofStack_01…06`):
  - Silver round stacks about 2 m in diameter, auto-extracted from points more than 1 m above the roof planes.
  - Two on the north bar's south slope at world (−9.1,−173.8) and (−5.9,−174.7), tops 18.71 / 18.70.
  - Four on the south bar's north slope at (−12.2,−188.7), (−8.7,−189.6), (−5.1,−190.6) and (−1.6,−191.6), tops 18.80.
  - The imagery shows mushroom-capped metal ventilators. Model them as cylinders with a cap.
- `M_RoofVent_PavW` (17.87): a small box vent near the W pavilion's east hip, at world about (−23.5,−158.5), on the pavilion east slope near its valley; check before detailing.

## 3. Dormers, entrances and bridges

- **North entrance** (centre of the north face, under the middle of the bar):
  - `M_DormerNorth`: a **lunette dormer**, a barrel vault along v.
    - Spans u 33.8–41.4, world (−10.4,−162.9) → (−3.1,−165.0) at the back and (−8.8,−157.0) → (−1.4,−159.1) at the eave.
    - Spring 15.6, crown 16.85.
    - The north end is a glazed half-round window with radial mullions and white trim.
  - Below the dormer, the bay is glazed full height. There is a curved entrance canopy `M_CanopyNorth` (top 8.6, lidar),
    projecting 3.15 m from the wall.
  - The doors are at the plaza level, about **4.0–4.3** (lidar on the plaza).
  - The plaza is a paved terrace with retaining walls. A ramp descends west from u 34 to u 27, z 4.0 → −0.6, toward the
    Newell Garden path. The terrace and ramp are landscape, **not modelled here**.
- **Bridge to Wean Hall**: `M_BridgeWean`, an enclosed one-storey pedestrian bridge.
  - Built with NSH in 2001; it ends at Wean's north wall.
  - Barrel roof, 5.2 m wide: crown 13.45 at u 43.4, edges 12.75.
  - Green metal roof in imagery, with glazed / arched sides.
  - **The underside (8.95) is assumed.** The lidar has no returns below the deck, and the ground is about −7 under it.
  - Where it meets the south bar, the vault continues up the roof as `M_DormerBridge`.
    - Spring 15.9, crown 17.55 (lidar), u 39.2–47.6.
    - It projects 0.7 m past the eave to v −204.3.
    - Its south end is a large glazed lunette (the same motif as the north dormer).
- **Skybridge to Gates**: `M_SkybridgeGates`.
  - Flat roof 14.05, underside about 9.0 (lidar points at 9.0–9.5), 4.2 m wide.
  - Runs from the NSH east wall (u 71.7) to u 85.8, world x ≈ 37, where Gates' lower roof (3.8) starts.
  - Glass sides with a white frame in imagery.
  - **Ownership:** it is outside both OSM outlines. It is modelled here so that it is not lost; the Gates lane should not model it twice.

## 4. Materials per elevation (imagery)

- **All bars, pavilions and the cross wing**: `MAT_BuffBrick`, a light cream / buff brick, the same as Hamburg Hall.
  - Punched windows in regular rows, mostly single or paired tall rectangular sashes.
  - There is a lighter (stone or cast-stone) base course on the lower storeys of the west and south faces.
  - Deep eaves with a soffit. See Hamburg's bracket / soffit treatment.
- **North face** (toward the Newell Garden and Hamburg / Smith):
  - Grade is about +1 to +4.
  - It shows about 3 window rows plus the roof. The pavilions are 3 bays wide.
  - The centre has the dormer, a full-height glazed entrance bay and the canopy.
- **South face** (toward Wean):
  - Grade falls to about −5 to −8 along a service road / lower yard, so this face shows about 5–6 window rows.
  - The bridge enters at the centre, at about bridge-floor level (≈ 9).
- **West face** (toward the Facilities Management building / CyLab):
  - Two hipped ends with brick walls. The south bar end sits about 6 m east of the north bar end.
  - Between them is the west infill: a **glass curtain wall** at u 11.0, world (−38.3,−178.2) → (−35.8,−169.2).
    - Set back between the brick ends, with a lower glazed base.
    - The red-brown roof edge shows above it.
  - Grade is about −5.
- **East face** (toward the Gates garage drive):
  - Brick hipped ends.
  - The skybridge leaves the north bar's south half at about 9–14.
  - The east infill's face is between the bars at u 71.7, under the roof slab that overhangs to the eave line.
- **Floor heights** are not determined.
  - The north plaza level is about 4.0 and the entrance canopy 8.6, which suggests a floor at about 4.0 with about 3.9–4.2 m spacing.
  - The bridge underside (assumed 8.95) would put a bridge floor at about 9.
  - The facade pass must read the window rows from Street View on the north (Newell Garden path) and south (Wean service road) faces.

## 5. Verification (verify_against_lidar.py, final)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | **0.8585** | ≥ 0.97 (the `hero.py verify` hard gate is 0.95) |
| roof_residual_median_abs | **0.160 m** | ≤ 0.15 (hard gate 0.3) |
| roof_residual_p95_abs | 0.30 m | ≤ 1.0 ✓ |
| cells_model_only_beyond_1m | **0** | 0 ✓ |
| roof_bias_median | −0.136 m | |
| iou_osm | 0.934 | |
| model_max_z / DSM max in footprint | 19.69 / 19.71 | |

Why two targets are missed (checked against the raw points; scripts in `src/lidar/`):

- **IoU: the 630 lidar-only cells are a ring of trees and landscape around the building, not missing building.**
  `treeness.py` sorts them by the raw-point z spread inside each cell (p90 − p10):
  - **387** are trees, with a spread above 1.5 m. The obliques show trees close to the walls on every side
    (the Newell Garden north, the Wean service road south, the CyLab / FMS side west, the Gates drive east).
  - **75** have fewer than 4 points.
  - **168** are planar. They are:
    - the north entrance plaza and ramp (landscape, DSM 4.0–4.8 over a DEM that drops to −3.6)
    - low canopy cells south of the east end (hag 5–7, spread 0.6–1.3, trees in the top-down)
    - the SW lower yard (−8, walls / steps)
    - the edge of the Facilities Management building (x ≈ −51, a neighbour)
  - No eave or wall of NSH is missing. Model coverage reaches every roof edge, and there are **0 model-only cells**.
  - Reaching 0.95 would need tree masking in the verify tool, or a review waiver like Hamburg Hall's (0.944).
- **Roof median: 0.16 is the DSM's max-of-cell bias on the 6:12 slopes, not a geometry error.**
  - Flat cells fit to 0.03 m: the infills have a median |r| of 0.03–0.05, and the dormers 0.03–0.06.
  - Every pitched part has the same −0.18 … −0.23 bias: north bar −0.19, pavilions −0.18 / −0.20, south bar −0.20, cross wing −0.23.
  - A 1 m max-surface cell on a 0.5 slope sits about 0.25 m above its centre value.
  - The planes themselves fit the raw points to about 0.02 m MAD.
  - I kept the roofs where the points put them, as on Tepper, and did not raise them to match the DSM.
  - Lifting every hip by about 0.1 m would pass 0.15 but would move the roofs off the points.

## 6. Uncertain or not modelled

- Underside of the Wean bridge (8.95 assumed). Its supports or columns are not modelled. Its far end is cut at Wean's
  north face (v −228.6, the last lidar return).
- The skybridge's end at Gates (u 85.8) and whether the Gates lane also models it.
- Floor levels and window rows (§4).
- The north plaza, ramp and retaining walls, the SW lower yard and the south service area are landscape, not modelled here.
- The west-infill roof may be a very shallow vault. The lidar is flat within 0.1 m at 13.85.
- The east-infill skylight is glass, so the lidar shows only its frame. The extent above is from imagery (±1 m).
- Parapets, gutters, downspouts, soffit brackets and ridge caps are not modelled.


## 7. Facades (pass 2)

Source: `src/facades.py`, run after `massing.py`. It is idempotent: it rebuilds the facade collections and guards its
massing edits with the custom properties `fac_done` / `fac_mat_done`. `src/views.py` renders the check views in one
Blender session (hold the render lock around it).

    blender -b blender/newell_simon.blend --python blender/reference/newell_simon/src/facades.py
    blender -b blender/newell_simon.blend --python blender/reference/newell_simon/src/views.py -- <outdir>

Child collections of `NEWELL_SIMON`:

| Collection | Objects | Triangles |
|---|---|---|
| `_FACADE_SOUTH` | 49 | 8,910 |
| `_FACADE_NORTH` | 35 | 4,826 |
| `_FACADE_WEST` | 34 | 6,296 |
| `_FACADE_EAST` | 26 | 5,454 |
| `_ROOFS` | 10 | 838 |
| `_BRIDGE_DETAIL` | 3 | 340 |
| `_MASSING` (unchanged count) | 25 | 572 |

**27,236 triangles** in total, against the 60k budget. `hero.mjs stats` passes: shadow 572, collider 7,085 / 8,000,
glass naming ok. There are 182 mesh objects. Window rows are Array modifiers on shared meshes (`FAC_Win_<W>x<H>_<c>x<r>`).

### Imagery used (none saved)
- **Street View, Sep 2023, Hamerschlag Dr, 346** (pano at local (−31.9, −213.5), heading 30–40): the south face close up.
  This was the key source for the storeys, the base and the window types.
- **Street View, Sep 2023**, under the FMS loading-dock canopy at (−62, −204), heading 115: the south face along Hamerschlag Dr.
- **Photosphere, Sep 2016** ("Field Robotics Center", placed at (18.3, −219.4)), heading 330: the south face east of the
  Wean bridge, and the bridge truss and its column.
- **Google 3D obliques**, close range: from the Newell Garden (N), the SW, the W and the Gates side (E).
- The campus photospheres around the north plaza are mislocated or face walls, so the north face is read from the obliques only.
- No published photos or drawings of the exterior were found.

### What the facades are
- **Six storeys** at about 3.67 m: floors −8.50, −4.83, −1.17, 2.50, 6.17, 9.83.
  - Six window rows are equally spaced in perspective on the Sep 2023 pano: 4 in the base and 2 in the brick.
  - The Wean bridge top meets the eave, and its floor reads at about 9.8 (the top floor).
  - The north plaza (4.0–4.3) is between floors. It enters a double-height glazed bay.
  - This matches OSM `building:levels` 6. The levels are ±0.5 m: they are inferred, not measured.
- **Base (`MAT_SplitFaceBlock`)**: rock-faced block, light grey-beige, from the ground to 6.05.
  - Smooth cast-stone bands (`MAT_CastStone`) run at every sill line and every head line.
  - A heavier band at 5.75–6.05 marks the change to brick.
  - Each bay has **paired narrow windows**, 0.75 × 1.50 m each with a 0.50 m gap, a transom and green frames, at floor + 0.95.
- **Upper two storeys (`MAT_BuffBrick`)**: one four-light window per bay, 1.70 m wide, with green frames (`MAT_WindowFrameGreen`).
  - Lower row 7.00–9.30, upper row 10.70–12.60, just under the soffit.
  - The window units sit in 0.30 m reveals with cast-stone sills.
  - The north obliques suggest the top row may have segmental heads. Street View shows square heads on the south, so square heads were used everywhere.
- **Eaves**: rafter brackets at 0.9 m (`MAT_Soffit`, as on Hamburg Hall) are visible in Street View. The roof undersides are `MAT_Soffit`.
- **Trim**: green copper downspouts at corners and either side of the bridge. Two louvred grilles sit low in the south base either side of the bridge.
- Windows whose sill is not 0.25 m above the local DEM are dropped automatically. This is why the high north grade removes the lowest rows.

| Face | Bays |
|---|---|
| South bar, S face | 11 bays at a 5.0 m pitch: 6 west of the Wean bridge (G u 13.05–38.05) and 5 east of it (48.6–68.6). No windows behind the bridge (u 40.8–46.0). 104 windows. |
| Pavilion N faces | 3 bays at a 4.6 m pitch, centred on u 12.65 / 63.25. |
| Pavilion inner side faces | One brick window per storey. |
| North bar N face (between the pavilions) | 3 + 3 bays at a 4.2 m pitch (u 23.4–31.8, 43.65–52.05). The 2.50 storey only appears away from the entrance terrace. |
| North entrance bay | **Full-height glazed bay** u 35.0–40.2, z 4.20 (plaza) to 13.05, under the lunette dormer. White frame, 4 × 6 lights, double doors at the plaza, a threshold slab. It sits below the existing canopy at 8.6. |
| Hipped ends (N bar W/E, S bar W/E) | Two pairs of windows: columns at ±3.5 / ±6.0 m off the face centre, with base pairs under every column. On the N-bar east end, the column behind the Gates skybridge has no brick windows. |
| West notch | One column on the north bar's south face (u 4.2–11.0). |
| Infill end walls | The west (u 11.0) and east (u 71.7) infill faces are **glass curtain walls**. The massing polygons were set to `MAT_Glass`, with a white mullion grid (6 and 5 bays, transoms every 1.83 m) and a white head. |

### Roofs, dormers, bridges
- **East-infill skylight.**
  - The raw lidar section across the "14.25 deck" is a **very low vault**: 13.9 at v −179.5 / −175.0, rising to 14.30 at v −177.3.
    These are returns off the glass and its grid.
  - The massing slab `M_InfillEast_Roof` was lowered to its spring line **13.95** (massing edit).
  - `FAC_Roof_SkylightVault` is a glass vault from 13.95 to 14.30 (`MAT_SkylightVaultGlass`), over G u 41–73 and v −179.45…−174.75.
    It has white ribs every 1.5 m and low curbs.
  - This edit is what brought the roof median under target.
- **Lunettes.** White arched trim, a spring transom, 3 radials and 2 mullions on the glazed ends of `M_DormerNorth` (north) and
  `M_DormerBridge` (south).
- **Exhaust ventilators.** Mushroom caps: a 1.25 m disc and a soffit-coloured throat, on all six lidar stacks. Their tops are unchanged.
- **Wean bridge.** A dark teal steel Warren truss (top and bottom chords, 9 verticals, 8 diagonals) on both glass sides.
  It has one steel bent: two round columns and a cap beam at v −216, as in the 2016 photosphere. The bridge massing is unchanged
  (underside 8.95 is still assumed; the facade reading puts its floor nearer 9.8).
- **Gates skybridge.** White fascia, sill beam and mullions every 1.5 m on both glass sides.
- **Signs.** None were found on the building in any of the imagery used, so there are no `SIGN_<n>` objects. A sign at the
  north entrance would not be legible in the obliques.

### Massing changes
- The bar and pavilion prisms were inset by 0.30 m on every skinned face (`M_NorthBar` N/S/W/E, `M_NorthPavilionW` N/S/W/E, `M_NorthPavilionE` N/W/E,
  `M_SouthBar` S/W/E). The skins' outer faces stay on the lidar line.
- The infill end polygons became glass. The roof undersides became soffit.
- `M_InfillEast_Roof` top 14.25 → 13.95 (skylight spring, from the raw lidar).

### Lidar check after facades (`src/verify.py`)

| Metric | Massing | Facades | Target |
|---|---|---|---|
| `roof_residual_median_abs` | 0.160 | **0.149** ✓ | ≤ 0.15 |
| `roof_residual_p95_abs` | 0.30 | 0.297 | ≤ 1.0 |
| `cells_model_only_beyond_1m` | 0 | 0 | 0 |
| `iou_lidar_tolerant` | 0.8585 | 0.859 | ≥ 0.97 (hard gate 0.95) |
| `cells_lidar_only_beyond_1m` | 630 | 628 | |
| `model_max_z` | 19.69 | 19.69 | DSM 19.71 |

The IoU miss is unchanged: it is the tree and landscape ring described in §5. It still needs tree masking or a waiver.

### Street-level comparison (`src/views.py`, WORKBENCH, eye 1.6 m above the DEM)
- **`sv_hamerschlag_mid`** (Sep 2023 pano):
  - Matches: two brick storeys of single four-light windows under a bracketed eave, over four banded block storeys of
    paired windows. The bay rhythm and the Wean truss bridge crossing above are right.
  - The DEM puts the wall foot about 3 m below the lowest row (a planted slope in the photo).
- **`sv_hamerschlag_west`** (Sep 2023): the south face receding along the drive, with the same banding.
- **`sv_bridge_se`** (2016 photosphere):
  - Matches: the truss bridge with its column, the SE corner and the skybridge.
  - The photosphere's stated position is approximate, so the framing is only qualitative.
- **`air_north`, `air_sw`, `air_east`** match the Google 3D obliques:
  - the lunette dormer over the glazed entrance bay
  - the west glass infill under the red roof
  - the east curtain wall under the barrel skylight, with the skybridge beside it
  - the stacks with caps

### Open items
- **Floor levels** are inferred (±0.5 m). A measured section, or a photo with a known scale on the north face, would settle them.
- **North face below the brick.** It is hidden by trees in every view. The base windows there are inferred from the south face.
- **The north plaza terrace, ramp and retaining walls** are landscape and are not modelled. The north entrance glazing starts at the plaza level, 4.20.
- **The stair / tower element** where the Wean bridge meets the south face (stone-clad in the 2016 photosphere) is not modelled separately.
- **Not modelled:** roof seams, ridge caps, gutters, and the skylight-frame bumps at u 38–41 (15.0–15.5).
