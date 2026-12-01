# Hamburg Hall (former U.S. Bureau of Mines Main Building): massing hand-off notes

Massing collection: `HAMBURG_HALL > HAMBURG_HALL_MASSING` in `blender/hamburg_hall.blend` (32 objects, about 1,300 tris).
Frame: X = east, Y = north, Z = NAVD88 − 272.0 m, 1 unit = 1 m. Built in place. Every wall prism's bottom sits 1 m below
the lowest DEM cell under it (plus a 1.5 m buffer), so walls already run below grade.

Regenerate everything with:

    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/massing.py   # build + save
    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/verify.py    # lidar check (read-only)

Helpers in `src/`:
- `lidar_probe.py`: point stats and profiles in the grid frame.
- `dsm_map.py`: coloured DSM PNG.
- `vents.py`: re-extracts rooftop ventilators into `vents.json`. `massing.py` reads that file.

## 0. Facts (published)

- **Building:** the Main Building of the U.S. Bureau of Mines Pittsburgh Experiment Station, 4800 Forbes Ave.
  It was built 1915–17 and dedicated 29 Sept 1919.
- **Architect:** Henry Hornbostel (Palmer & Hornbostel). Style: Beaux-Arts / Italian Renaissance. NRHP-listed 1974 (ref 74001741).
- **History:** CMU bought the complex from the Bureau of Mines in the 1980s and renamed the building Hamburg Hall. It is now the headquarters of Heinz College.
- **Original plan:** laboratories in the wings between the front and rear, and a 250-seat auditorium at the rear. That auditorium is the semicircular
  **Teresa Heinz Rotunda**, a large lecture hall. The rotunda name comes from the Google Maps label.
- **2014 renovation (CMU Piper):** Phase 2 added a new 150-seat auditorium "tucked into the surface parking area between
  Smith and Hamburg halls" and renovated the rotunda. This is the terrace-roofed block `M_Auditorium` (see §5).
- Sources:
  - https://en.wikipedia.org/wiki/Main_Building,_U.S._Bureau_of_Mines
  - https://www.cmu.edu/piper/news/archives/2014/november/necessary-investment.html
  - https://abovebellefonte.blogspot.com/2011/07/us-bureau-of-mineshamburg-hall.html
  - Google Maps 3D obliques (8 headings plus top-down, Dec 2026 survey). No imagery was saved.
  - USGS 3DEP 2024 lidar (ref.json).
- The NRHP nomination PDF is not digitized, so no published storey count or material spec was found. Materials below are from imagery.

## 1. Plan organisation

There is one plan grid. Every wall runs at **2.07° CCW from east** (parallel to Forbes Ave), or perpendicular to it.
Grid frame G: `x = u·cos2.07° − v·sin2.07°`, `y = u·sin2.07° + v·cos2.07°`. `massing.py` is written in G; the corners below are world XY.

The plan is a **U / "H" open to the south**:

- **Central bar** (`M_CentralBar`): about 62 × 18 m, parallel to Forbes. Its north face is the Forbes front.
- **West and east wings** (`M_WestWing`, `M_EastWing`):
  - Each is 14.1 m wide, runs N–S and is 64–65 m long.
  - Each projects about 9.5 m **north** of the central bar toward Forbes, and about 37 m south of it.
  - The east wing is about 0.5 m further north and 0.6 m shorter at the south.
- **Links** (`M_LinkWest`, `M_LinkEast`): low 14.5 m-deep blocks joining each wing to the bar.
  - West link: 5.1 m long. East link: 6.0 m long.
  - They are lower than the bar (wing height), and their walls are set back about 1.6 m from the bar's faces on both sides.
- **Rotunda** (`M_Rotunda`): a half-cylinder centred on the bar's south wall, projecting into the south courtyard.
- **Auditorium** (`M_Auditorium`, 2014–16): a terrace-roofed block filling the courtyard between the west wing, the rotunda and
  Smith Hall. Smith Hall is a separate building, south.

Wall corners (world XY, ground level):

| Object | SW | SE | NE | NW |
|---|---|---|---|---|
| M_WestWing | (−54.2,−126.1) | (−40.1,−125.6) | (−42.4,−61.3) | (−56.5,−61.8) |
| M_EastWing | (32.9,−122.4) | (47.0,−121.9) | (44.7,−57.7) | (30.6,−58.2) |
| M_CentralBar | (−36.3,−88.5) | (25.6,−86.2) | (25.0,−68.1) | (−37.0,−70.4) |
| M_LinkWest | (−41.5,−86.8) | (−36.4,−86.6) | (−36.9,−71.9) | (−42.0,−72.1) |
| M_LinkEast | (25.6,−84.3) | (31.6,−84.1) | (31.0,−69.4) | (25.0,−69.6) |
| M_NorthEntrance | (−12.0,−69.8) | (0.0,−69.3) | (−0.1,−66.3) | (−12.1,−66.8) |

Rotunda centre: (−4.8,−87.7). Wall radius 11.0 m; cornice radius 11.55 m.

**Wall positions:**
- End walls and the bar's N/S walls come from vertical-wall lidar point clusters:
  - wing N ends: v −59.75 / −59.25
  - wing S ends: v −124.1 / −123.5
  - bar: N v −69.0, S v −87.1
- Wing side walls have no wall returns (trees and the deep eave block them). They assume the same **1.7 m eave overhang** measured at every
  end wall, and are accurate to about ±0.3 m.
- The OSM outline is about 1 m too big on every side; it traces near the eave line. Do not snap walls to OSM.

## 2. Levels and heights

| Z (local) | What |
|---|---|
| 3.5 – 3.7 | grade on the west side of the west wing |
| 4.0 – 4.2 | south courtyard, rotunda base, south ends of the wings, east side |
| 5.0 – 5.8 | Forbes forecourt in front of the central bar. Forbes sidewalk is about 3 (W) to 5.5 (E) |
| 6.40 / 7.20 | auditorium roof terrace: lower (south) deck / upper (north) deck |
| 6.98 → 7.46 | `M_WestCanopy` top (west side of the west wing, sloping N→S) |
| 14.9 / 15.58 / 15.78 | rotunda: wall top (cornice base) / flat roof / cornice-parapet rim |
| **16.2 – 16.3** | **eave edge (fascia bottom about 15.9)** of both wings and both links |
| 16.50 | flat top of the north entrance frontispiece |
| **19.09 / 19.19** | west / east wing ridge. Link ridges are 19.15 (lidar), 19.21 as built |
| **20.12** | **central bar eave edge** |
| **23.57** | central bar ridge (the highest point of the building; DSM max 23.67) |
| 17.8 – 23.3 | tops of the 15 roof ventilators |

**Roofs:**
- All roofs are **hipped**, with a pitch of about 0.32–0.33 rise/run (about 18°). Wings: k 0.325 / 0.33. Bar: k 0.319.
- The wing ridges run N–S, about 8.75 m in from each eave. The bar ridge runs E–W.
  - Wing ridge lines: W (−49.2,−68.7) → (−47.3,−118.9). E (37.9,−64.9) → (39.7,−115.0).
  - Bar ridge: (−27.5,−79.1) → (16.2,−77.6).
- **The links' ridges run E–W** and die into the wing roof and into the bar's hip ends. From the air these read as small
  cross-hips at the inner corners, which matches the top-down imagery.

**Storeys (imagery; floor levels are inferred, not surveyed):**
- **Central bar:**
  - North face: about 4 window rows between the forecourt (about 5.5) and the eave (20.1), so about 14.6 m of wall.
  - South courtyard face: 4 rows above a short base. Read it as a raised ground floor plus 3 floors, about 3.6 m each.
- **Wings:** grade about 4.0 to eave 16.3, so about 12.3 m. That is 3 window rows above a base / half-basement band.
  - The courtyard faces show 4 rows on the east wing (the lowest is the basement / ground band).
- **Rotunda:** two tiers of windows, wall height about 11 m above the courtyard.

## 3. Materials (from imagery)

- **MAT_BuffBrick**: all walls. Light cream / buff brick with stone or terra-cotta trim.
  - The facade looks almost uniform pale beige from the air, like Hornbostel's buff campus brick but lighter.
  - The wall base colour is (0.80, 0.72, 0.56).
- **MAT_CopperRoof**: every hipped roof is **green standing-seam metal**: patinated-copper colour, seams running down the slope.
  - Base colour (0.30, 0.55, 0.47). The seams show clearly in the top-down imagery.
  - Deep projecting eaves (1.7 m) with a fascia. The facade agent should add bracketed soffits / a cornice band under them.
- **MAT_Stone**:
  - the north entrance frontispiece and the rotunda cornice
  - the window surrounds and the belt course (facade pass)
- **MAT_RoofMembrane**: the rotunda's flat roof, light grey/white.
  - Top-down imagery shows radial seams or ribs, like a very low cone.
  - Lidar sees it as flat at 15.58, with a 0.2 m rim at r > 10 m.
- **MAT_Concrete**: the auditorium terrace decks (pavers, café tables and umbrellas, a long central planter, planters at the rotunda edge).
- **MAT_MetalPanel**: the roof ventilators. They are round "mushroom" ventilators, about 1–1.9 m tall.

## 4. Elevation by elevation

### 4.1 North / Forbes Ave (main front)

- **Central bar north wall**, heading 2°: (−37.0,−70.4) → (25.0,−68.1), 62 m. Eave 20.12.
- **Centre:** a large **round-arched entrance** inside the frontispiece `M_NorthEntrance`.
  - The frontispiece is 12 m wide and projects 2.7–3.0 m. It runs u −14.5…−2.5, so it is centred on x ≈ −6.
  - Flat top 16.5, which tucks under the main eave.
  - Imagery: the arch rises about 2 storeys, with a stone surround. The upper floors above it have a window group.
  - The facade agent should cut a deep arched portal here. Arch width about 5 m.
- **Wing north ends**, about 14.1 m wide:
  - West wing (−56.5,−61.8) → (−42.4,−61.3).
  - East wing (30.6,−58.2) → (44.7,−57.7).
  - Each is a hipped end over 3 storeys plus a base, and stands about 9.5–11 m in front of the bar.
- **Link north faces** sit about 1.6 m behind the bar face, at y ≈ −72 (W) and y ≈ −69.5 (E). They are mostly hidden by the bar's eave and by trees.
- **Forecourt:**
  - Trees at the NE inner corner, from about x 4–28, y −66…−56, top at about 15 m.
  - Shrubs and a long flower planter along the front, from about x −39…−16, y −67…−61.
  - These are left for landscaping and are not part of the building.

### 4.2 East (toward the Hillman / Gates side path)

- **East wing east wall**: (47.0,−121.9) → (44.7,−57.7), 64.3 m, heading 92°. Eave 16.3.
- Imagery: a regular rhythm of windows, about 16 bays (about 4.0 m module), 3 storeys plus a base.
- There are trees along this side, from x 49–53. They are vegetation.

### 4.3 South (courtyard, facing Smith Hall)

- **Wing south ends**, hipped:
  - West (−54.2,−126.1) → (−40.1,−125.6).
  - East (32.9,−122.4) → (47.0,−121.9).
  - The west wing's south end shows a large **arched ground-floor opening or window**.
- **Central bar south wall**: (−36.3,−88.5) → (25.6,−86.2). It has 4 window rows. The middle is covered by the rotunda.
- **Rotunda** (`M_Rotunda`, `M_Rotunda_Cornice`, `M_Rotunda_Roof`): a half-cylinder, R 11.0, centre (−4.8,−87.7).
  - Two tiers of tall windows. A stone cornice at 14.9–15.78, with a flat roof inside.
  - In plan the half-disc runs from x ≈ −15.8 to +6.2 and reaches y ≈ −99.
- **Auditorium terrace** (`M_Auditorium`, `M_Auditorium_UpperDeck`): fills x −38…−10, y −104…−89, between the west wing and the
  rotunda.
  - Lower deck 6.40 (south). Upper deck 7.20 (north strip, y −89…−96.8).
  - Its walls show only about 2.4–3.2 m above the courtyard; the hall itself is sunk below grade.
  - The NW corner (x −38…−36, y −91.6…−95.5) is cut out. Lidar shows about 5.8 there, probably an areaway or stair down.
- **East-wing courtyard face** (west wall of the east wing): (32.9,−122.4) → (30.6,−58.2). 4 window rows. A service yard lies in front.

### 4.4 West (toward the Collaborative Innovation Center)

- **West wing west wall**: (−54.2,−126.1) → (−56.5,−61.8), heading 272°. Eave 16.25.
- **`M_WestCanopy`**: a flat slab on the west wall, about 9 m long (y −111…−102.5). It projects about 4.3 m from the wall, about 2.6 m
  beyond the eave. Top 6.98 → 7.46.
  - It reads as a side-entrance canopy or covered porch (about 3.5 m above grade).
  - Imagery could not confirm whether it is open or enclosed. The facade agent should check it at street level. Supports are not modelled.

## 5. Things deliberately left out, and uncertainties

- **Auditorium vs OSM:**
  - The auditorium terrace is modelled as part of Hamburg Hall (the 2014–16 Hamburg Hall renovation).
  - OSM maps it as a separate unnamed building, **way/1569847701** (bottom 3.26, top 8.07).
  - **Integrate must suppress that OSM way** (or drop `M_Auditorium*` from the export) so the two do not overlap.
- **Courtyard terrace SW, not built:**
  - A flat surface at 6.4–6.9 lies at x −37.2…−30.2, y −113.4…−105, west of Smith Hall and south of the auditorium.
  - It is only about 2.5–2.9 m above the DEM. Modelling it produced cells outside the lidar mask.
  - It probably is a raised planter / terrace or the auditorium's stair head. It is left to landscaping. These are 8 of the lidar-only cells.
- **Roof ventilators:**
  - 15 ventilators were extracted automatically (`vents.json`, cylinders r 0.35–0.9). They line the wing ridges and the bar's south slope.
  - Two sit on the west wing's south hip, symmetric about the ridge, at (−48.8,−125.4) and (−44.7,−125.3), height about 1.3 m. They may be
    chimneys; check them in imagery.
  - The square roof hatch or skylight on the bar's north slope (seen top-down near x ≈ −10) is not resolved separately.
- **Storey heights** are inferred from window rows in obliques, not measured. Window modules (about 4.0 m) are estimates from aerial counts.
- **Wing side-wall positions** rest on the 1.7 m overhang assumption (±0.3 m).
- **Dormers:** the top-down imagery shows none. The roofs are plain hips with ventilators.

## 6. Lidar check (final)

`src/verify.py`:

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | 0.074 m | ≤ 0.15 m |
| `roof_residual_p95_abs` | 0.244 m | ≤ 1.0 m |
| `cells_model_only_beyond_1m` | **0** | 0 |
| `iou_lidar_tolerant` (raw) | **0.946** | ≥ 0.97 |

Roof bias median: −0.057.

The raw `iou_lidar_tolerant` of 0.946 is below target. All **260 lidar-only cells** were checked against the raw points:

- **226 are tree crowns.** Returns penetrate more than 1.5 m below the top, or the 10–90 % z spread is over 1 m. The clusters are:
  - forecourt trees x 4…28, y −66…−56 (98 cells; z 8–15 continuous)
  - front shrubs and planter x −39…−16, y −67…−61
  - trees east of the east wing x 49…53
  - shrubs south of the west wing x −52…−47, y −133…−128
- **11 are Smith Hall's north eave**, a neighbour at y ≈ −104.5.
- **8 are the courtyard terrace** above (not built).
- **The rest are low shrubs** along Forbes.

Counting only the non-vegetation misses (≤ 34 cells of about 4,850), the tolerant IoU is about **0.993**.

## 7. Facades (pass 2)

Source: `src/facades.py` (run after `massing.py`; idempotent: rebuilds the `HAMBURG_HALL_FAC_*` collections and
guards its massing edits with the custom property `fac_done`). `src/views.py` renders the Street-View-matched check
views in one Blender session (hold the render lock around it).

    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/facades.py
    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/views.py -- <outdir>

Child collections of `HAMBURG_HALL`: `_FAC_NORTH` (37 obj), `_FAC_SOUTH` (28), `_FAC_WEST` (13), `_FAC_EAST` (13),
`_FAC_ROTUNDA` (20), `_FAC_ROOF` (1). **35,604 triangles** in total after modifiers, including 1,284 for the massing.
The budget is 60k.

### Imagery used
- **Street View:**
  - 4800 Forbes, Nov 2024: the main front and a close-up of the portal and its signs
  - 4765 Forbes, Nov 2024: east wing north end
  - 4720 Forbes, Nov 2024: west wing north end
  - west sidewalk, Sep 2023: the west wall of the west wing
  - east path, Jun 2019: the east wall of the east wing
- **Google 3D obliques:** from the N, E, W and S.
- No imagery was saved. No published elevations were found.

### How it is built (same method as Tepper `facade_src`)
- **Wall frames.** Each wall is a `Wall(rect, side)` frame in the G grid: u runs along the face, w points outward, z is world Z.
- **Skin.** The skins are buff brick, D = 0.30 m thick. Their outer face sits exactly on the massing line.
  - The massing faces behind them were pushed in by D.
  - Openings are true holes with 0.30 m brick reveals and stone sills.
  - Arched holes have real spandrels and an intrados (12 segments).
- **Window units.** There is one shared mesh per size and type: `FAC_Win_<W>x<H>_<cols>x<rows>[_arch]`.
  - Each unit has dark glass (`MAT_Glass`) 0.20 m in from the face, dark green sash frames (`MAT_WindowFrameGreen`), a
    muntin grid and a stone sill nose.
  - Arched units add a fanlight with three radials.
  - Rows are Array modifiers, one object per evenly spaced run.
- **Eaves.** Rafter brackets (`FAC_Bracket_*`, 0.9 m spacing, dark green-grey `MAT_Soffit`) are arrayed under every
  eave. The roof solids' undersides were set to `MAT_Soffit`.
- **Trim.** A concrete base course (`MAT_BaseConcrete`) and green copper downspouts are added per face.

### Levels and bays (from imagery)

| Part | What was built |
|---|---|
| Central bar, Forbes (N) face | 4 window rows: basement 6.05–6.85, L1 7.90–10.90, L2 12.50–15.10, L3 16.60–18.60. **5 + 5 columns at a 4.5 m pitch** either side of the frontispiece (G u −35.4…−17.4 and 0.4…18.4), plus 2 L3 windows above the frontispiece (u −12.4 / −4.6). Window width 2.0 m (basement 1.6 m). Base course to 5.95. |
| Frontispiece (`FrontN`) | Stone. Skin 1.6 m deep, so it forms the **deep round-arched portal**: 4.8 m wide, springing at 11.5, crown 13.9, with a buff-brick barrel soffit as in Street View. Inside: an arched glazed entrance screen (4 × 3 lights plus fanlight) and a revolving-door drum (r 1.0). Outside: 6 stone steps from grade 5.52 to the landing at 6.52, two handrails, a stone archivolt, carved panels on both piers (lower and upper), a cornice (14.95–15.75) wrapping three sides, and an attic ornament to 17.1. |
| Central bar, courtyard (S) face | The same 4 rows (basement 5.4–6.4). 4 + 4 columns either side of the rotunda. The L3 row runs across the whole face (13 columns) above the rotunda. Base course to 5.0. |
| West wing, W and E faces | **13 two-storey round-arched laboratory windows** at a 4.95 m pitch: 3.0 m wide, sill 5.6, spring 10.5, crown 12.0. Above each arch, one square-headed window 12.9–15.1, 2.6 m wide (Street View, Sep 2023). The courtyard (E) face leaves out the 3 bays behind the west link. Base course to 5.25. |
| West wing S end | One large arched window (4.0 m wide, sill 5.6, crown 13.0) and 3 small attic windows at 13.65–15.1 (Google 3D, from the S). |
| East wing, E and W faces | 13 bays at a 4.95 m pitch, each with two large windows 2.4 m wide: lower 7.0–10.6, upper 12.3–15.1 (Street View, Jun 2019). The courtyard (W) face leaves out the bays behind the east link. Base course to 5.6. |
| Wing N ends (both) and E wing S end | 2 columns (±3.6 m off centre) × 2 rows, 2.4 m wide: lower 7.6–11.0 on the N ends (7.0–10.6 on the S end), upper 12.4–15.0. On the N ends the concrete base runs up to 7.0 (Forbes drops to the west). |
| Links | One tall arched window per exposed face, 2.6 m wide, crown 14.3 (Google 3D, from the N). |
| Rotunda | Curved skin on the massing's 32-facet circle, with **9 bays**. Each bay has a tall window 5.8–11.0 and an upper window 12.0–13.7, 1.9 m wide. There is a stone belt at 11.35–11.65, a frieze at 14.2–14.9 under the existing cornice, and a base course to 5.2. |
| Roof | One roof hatch (`FAC_Roof_Hatch`) on the bar's north slope at world (−10.0, −76.0) (the top-down "white square"). The 15 lidar ventilators are kept. Standing seams are **not** modelled (the material is flat green; a seam normal map or texture is a later job). |

### Signs (Street View, 4800 Forbes, Nov 2024)

| Object | Where | `text` |
|---|---|---|
| `SIGN_1` | left pier of the portal, bronze letters | HAMBURG HALL |
| `SIGN_2` | right pier, bronze letters | HAMBURG HALL |
| `SIGN_3` | right pier, dark panel | "Hamburg Hall". Only the first line is legible; the smaller line under it is not. |
| `SIGN_4` | left pier, maroon plaque | wording illegible (probably a historic plaque) |

### Massing changes
- **`M_WestCanopy` was deleted.**
  - The Sep 2023 Street View, taken from the sidewalk at that exact spot (x −60, y −110, looking N and S along the wall),
    shows **no canopy**: only the arched windows and a loading / parking lane.
  - The lidar slab was 3.5 m above the lane, 4.3 × 9 m, top sloping from 6.98 to 7.46. That matches a parked box truck in
    the 2024 flight.
  - This accounts for the small lidar regression below.
- **`M_NorthEntrance`** is now `MAT_Stone`, and its north face was set back 1.6 m (behind the portal skin).
- **Insets.**
  - All wing faces, the bar's N and S faces and the links' N and S faces were inset 0.30 m.
  - The rotunda arc was inset 0.30 m (r 11.0 → 10.7).
  - The roofs, roof heights and plan outline are unchanged.

### Lidar check after facades (`src/verify.py`)

| Metric | Before | After | Target |
|---|---|---|---|
| `roof_residual_median_abs` | 0.074 m | 0.074 m | ≤ 0.15 m |
| `roof_residual_p95_abs` | 0.244 m | 0.244 m | ≤ 1.0 m |
| `cells_model_only_beyond_1m` | 0 | 0 | 0 |
| `iou_lidar_tolerant` (raw) | 0.946 | 0.942 | ≥ 0.97 |
| `cells_lidar_only_beyond_1m` | 260 | 280 | |

The +20 lidar-only cells are exactly the deleted truck slab. Otherwise nothing changed: the brackets, cornices and steps
stay inside the eave line or below 2 m. `iou_osm` is 0.896 and `model_max_z` is 23.57.

### Street-level comparison (renders from `src/views.py`, WORKBENCH)
- **`sv_forbes_front` and `sv_forbes_portal`:**
  - Matches: the portal proportions, the brick-lined arch, glazed screen and revolving door, the steps, the plaques, and the
    window grid with 4 rows and a basement band.
  - Still missing: the lamp posts and red banners (landscape) and the forecourt planting.
- **`sv_west_wall`:** matches the Sep 2023 pano closely: the arched lab windows, square windows above them, eave brackets and a downspout.
- **`sv_east_wing`:** two rows of big windows under a bracketed eave, matching the 2019 pano.
- **`sv_ww_north_end`:** 2 × 2 windows over a tall concrete base. The camera framing is a few metres off the pano, so read
  this one as qualitative only.
- **`air_north` and `air_south`:** these match the Google 3D obliques for every face: bay counts, the link arches, the
  rotunda tiers and the west wing south-end arch.

### Open items
- **No basement windows on the wings.** They are hidden by planting in every pano.
- **The courtyard entrances** (doors into the rotunda and the auditorium areaway) are not visible in any available imagery, so none were built.
- **Window-head detail.** Flat brick heads were assumed. Any stone lintels or keystones are not resolved at this imagery resolution.
- **The roof seams and the gutters** were not modelled.
