# Tepper Building (David A. Tepper Quadrangle): massing hand-off notes

Massing collection: `TEPPER > TEPPER_MASSING` in `blender/tepper.blend` (45 objects, 816 tris).
Frame: X = east, Y = north, Z = NAVD88 − 272.0 m, 1 unit = 1 m. Built in place. Every volume's
bottom sits 1 m below the lowest bare-earth DEM cell under it, so walls already run below grade.
The massing was regenerated from `massing_src/` (see the end of this file).

## 1. How the plan is organised

The building uses **two plan grids**. Every wall follows one of them:

| Grid | Wall directions (world, CCW from +X / east) | Used by |
|---|---|---|
| **A** ("Forbes grid") | 2.6° and 92.6° | Forbes wing (south bar), the north face of the north wing, the high block, all rooftop mech |
| **B** ("diagonal grid") | 62.5° and 152.5° | atrium/Forum, central tower, west podium and terraces, NW and SE faces of the north wing, the east end of the Forbes wing, the east porch |

Frame conversion (same as `geom.py`): for grid angle θ, `x = u·cosθ − v·sinθ`, `y = u·sinθ + v·cosθ`.

Plan parts: a **Forbes wing** (bar along Forbes Ave, about 107 m E–W), a **north wing** (parallelogram, about 62 m wide,
with its east face on grid B), and between them the **atrium / Forum** under a glass barrel vault. The vault runs along
62.5°. Its high NW side has the **central tower**, which steps down to the football field in **podium terraces**.
The main quad lawn is on the **east**. The football field (Central Catholic) is on the **west**, about 11 m lower than the quad.

## 2. Levels (from lidar roof and terrace elevations; the floor levels are inferred)

| Z (local) | What the lidar shows | Probable level |
|---|---|---|
| −3.5 … −1.5 | football-field grade, west and north | garage / lower level (130-car garage under the building) |
| 2.3 → 6.1 | Forbes Ave sidewalk, rising west → east | Level 1 entries on Forbes (Coulter Welcome Center at about 3.4) |
| 3.08 / 3.86 | field-side terrace decks (concrete, guardrail) | about L1 floor, outdoors |
| 8.8 – 9.3 | quad grade (east) | L2 entry from the quad (east porch) |
| **9.35** | roof of the projecting glass base on Forbes; west podium lower terrace | L2 terrace level |
| **14.2** | west podium upper terrace; east porch roof (14.14) | L3 |
| **18.6** | Forbes north roof terrace (green); Coulter pavilion green roof; north-wing roof court | L4 |
| **22.7** | north-wing court step | L5 |
| **27.30** | main roof membrane, Forbes and north wings (parapet top about 27.9–28.0) | roof |
| 28.7 / 29.5 – 30.4 | raised roof bands, mech screens, NE upper block (30.32), SE corner lantern (30.42), west stair tower (30.42) | rooftop |
| 30.1 → **32.40** crown | atrium glass barrel vault | |
| **32.82** | Forbes high block and central tower roofs (parapet about 33.4 – 34.0) | penthouse level |
| 34.38 | clerestory / raised strip on the central tower | top |

Floor-to-floor is about **4.5 m** (9.35 → 14.2 → 18.6 → 22.7 → 27.3). Published: "five stories". This fits L1 to L5
above the Forbes entry level. The Forbes elevation reads as a 2-storey glass base plus 4 brick storeys. The quad side
reads as 4–5 storeys because grade there is about 6.5 m higher.

## 3. Materials (identified from imagery and published facts)

- **MAT_Brick**: the main cladding. Custom 21-inch-long Roman brick by Belden Brick, fired in beehive kilns.
  Warm golden buff in a blend of light, medium and dark units. It references Hornbostel's 1904 buff brick.
  Long, thin coursing; the panels read as smooth stone from a distance. The base colour is (0.80, 0.66, 0.45).
- **MAT_Glass**: fritted glass curtain wall and punched windows. The atrium end walls are a Pilkington Planar
  structural glass wall with glass fins. The vault roof is glass on a light steel grid. The Coulter pavilion,
  the Forbes base and the SE corner "lantern" are mostly glass.
- **MAT_MetalPanel**: penthouse / mech enclosures, louvers and screens, roof-edge fascias (light grey).
- **MAT_RoofMembrane**: highly reflective white membrane, published as "highly reflective roof surfaces".
- **MAT_GreenRoof**: vegetated roofs on the Coulter pavilion, the Forbes north terrace and the north-wing court.
- **MAT_Concrete**: field-side terrace decks and retaining walls.

## 4. Elevation by elevation

Face coordinates are world XY of the face's bottom edge, listed as start → end with the outward-normal heading
(0 = north, 90 = east). Walls run from the object's bottom Z to its top Z.

### 4.1 Forbes Ave / south elevation (`M_ForbesWing`, `M_ForbesBase_South`, `M_CoulterPavilion`, `M_SECornerLantern`, `M_WestStairTower`)

- Main wall: `M_ForbesWing`, heading 177°.
  - West part (−51.9,−33.7) → (−16.0,−32.1), 36 m.
  - East part (−0.2,−31.4) → (38.3,−29.6), 38.6 m.
  - Top 27.30. Sidewalk is about 2.3 (W) to 6 (E), so the wall shows 21–25 m.
- **Glass base, west half**: `M_ForbesBase_South`, top 9.35. It projects about 2.5–5 m beyond the brick wall.
  The south face runs (−53.4,−36.0) → (−40,−36.8) → (−28,−37.8) → (−14.5,−38.6) and is slightly skewed (about −4°),
  so it gets deeper toward the east. Two storeys of glass storefront (L1 + L2). Its roof is a terrace with a glass
  guardrail. A flat entrance canopy sits at about L1+4 m next to the Coulter entrance.
- **Coulter Welcome Center pavilion**: `M_CoulterPavilion`, Z 0.2 → 18.65, green roof.
  - A glass volume with a V-shaped prow toward Forbes. Tip at about (−12.0,−37.2); facets at 149–225°.
  - It is cut into the brick wing from y = −23.3 to the facade, between x = −17.2 and −0.2.
  - Above it, the brick wing walls on both sides (x = −14.3…−17.2 skewed, and x = −0.2) and the recess back wall
    (y = −23.3, heading 180°) rise to 27.3. The facade agent should treat this recess as the full-height glass
    "welcome" bay that shows on the Forbes elevation.
- **Upper brick storeys**: 4 storeys (L3–L5 plus the roof storey), about 4.5 m each, with punched windows in horizontal
  groups of 2–4 units. Lidar cannot resolve the window module; from imagery, bays are about 1.5–1.8 m wide and windows
  are grouped 3–4 per structural bay of about 9 m. Vertical glass slots break the brick at corners and at the Coulter bay.
- **Parapet**: flat. Parapet top is about 27.9–28.0, so about 0.6 m above the membrane, and flush with the wall.
  There is no projecting cornice.
- **SE corner "lantern"**: `M_SECornerLantern`, a glass-clad box rising to 30.42.
  - South face (25.5,−30.2) → (38.3,−29.6). Diagonal SE face (38.3,−29.6) → (42.3,−22.0), heading 118°.
  - It reads as a fully glazed top-floor corner.
- **West end**: `M_WestStairTower`, Z −1.0 → 30.42, brick. It projects about 6 m west of the wing's west face.
  - Faces: south 177°, west 267° from (−58.6,−18.6) to (−58.2,−28.9), north 357°.
  - The wing's west face is heading 267°: (−53.2,−5.1) → (−52.6,−18.3) and (−52.2,−28.6) → (−51.9,−33.7).

### 4.2 East / quad elevation (`M_ForbesWing` east end, `M_Atrium`, `M_AtriumEastPorch`, `M_NorthWing`)

- **Forbes wing east end**: grid B diagonal, heading 118°, (38.3,−29.6) → (55.6,3.4), 37.3 m.
  It continues as a short end wall at heading 27°, (55.6,3.4) → (40.9,11.1). Brick, 5 storeys above the quad.
- **Atrium east glass wall**: `M_Atrium`, face heading 118°, (32.8,−4.5) → (45.7,20.3), then (45.7,20.3) → (53.7,35.6).
  - A full-height structural glass wall with glass fins. Eave at 30.1, under the vault edge.
  - Its lower 5 m sits behind the porch.
- **East porch**: `M_AtriumEastPorch`, Z 6.7 → 14.14, glass, heading 117°, (44.3,9.3) → (58.2,35.9), 30 m long, 3.8 m deep.
  - Main quad entrance at about L2 (grade about 9). Its flat roof (14.14) reads as a deep canopy / terrace.
- **North wing south face (east of the atrium)**: heading 177°, (53.8,35.7) → (67.3,36.3).
- **North wing east face**: grid B, heading 117°, (67.3,36.3) → (82.4,65.3), 32.6 m. Brick.
  The NE corner has a glazed corner on the upper floors (see `M_NorthWing_NEUpper`, roof 30.32).

### 4.3 North elevation (`M_NorthWing`, `M_NorthWing_Court`, `M_NorthWing_CourtStep`, `M_Penthouse_NorthWing`)

- **North face**: heading 357°. Segments (82.4,65.3) → (45.2,63.6), then the court notch, then (31.7,63.0) → (20.4,62.4).
  Top 27.3. Grade is about 0 (W) to 4 (center) to 9 (E), so the wall shows 6 storeys at the west and about 4 at the east.
- **Roof court**: a notch at x ≈ 31.7–45.4.
  - `M_NorthWing_Court`: green roof at 18.65, from the north face back to y ≈ 58.7–59.3.
  - `M_NorthWing_CourtStep`: about 4 m deeper, roof at 22.68.
  - So the north face drops to 18.65 over 13.5 m, and the facade agent should add terrace railings there.
- **Penthouse**: `M_Penthouse_NorthWing` (31.04, metal panel). It sits flush with the north face at x ≈ 45–54 and is
  14 m deep. On the north elevation it looks like a one-storey taller bay next to the court.
- **NE upper block**: `M_NorthWing_NEUpper` rises to 30.32 from x ≈ 68 to the NE corner. It is brick and glass and
  flush with the north and east faces.
- **NW corner**: grid-B face heading 297°, (20.4,62.4) → (10.3,42.9). This is the north wing's west face toward the field.

### 4.4 West elevation, toward the football field (`M_CentralTower`, `M_WestPodium_L2/L3`, `M_FieldTerrace_West/North`, `M_Atrium`)

- **Central tower NW face**: heading 297°, (10.3,42.9) → (0.6,24.3), 21 m. It is collinear with the north wing's
  NW face (both at grid-B v = 10.7). Brick. Z −2.2 → 32.82, so it is the tallest face, about 35 m above the field.
- **Podium**, stepping down from the atrium toward the field:
  - `M_WestPodium_L3`: roof 14.22, face heading 297°, (4.4,22.3) → (−8.8,−3.1).
  - `M_WestPodium_L2`: roof 9.35, face heading 298°, (0.6,24.3) → (−13.8,−3.3).
  - `M_FieldTerrace_West`: deck 3.86, about 6 m wide, outer face (−2.3,32.1) → (−18.4,1.2).
  - `M_FieldTerrace_North`: deck 3.08 along the Forbes wing's north side, x −45 … −17.5, outer face at y ≈ −0.1…1.2.
  - `M_FieldTerrace_Ramp`: a sloped concrete ramp continuing the deck west, x −52.5 … −45, top z 3.0 → 0.0
    (lidar profile). It needs a guardrail.
- **Atrium west glass wall**: `M_Atrium`, heading 297°, (9.7,19.5) → (2.5,5.7) → (−1.9,−2.8).
  This is the vault's NW eave wall at about 30.1. The glass shows above the L3 podium roof, between the central tower
  and the Forbes high block.
- **Forbes wing north side**:
  - Main north wall, heading 357°: (−38.9,−4.5) → (−53.2,−5.1), and (12.1,−2.2) → (−27.5,−4.0).
  - `M_ForbesWing_NorthTerrace`: green roof at 18.64, x −38.9 … −27.5. The north wall drops to L4 there.
  - `M_ForbesHighBlock` north face sits on top of the wing wall, (12.0,−2.5) → (−27.5,−4.3). It is set back about 0.3 m.

### 4.5 Central element(s)

- **Atrium / Forum vault**: `M_Atrium`, glass.
  - A shallow barrel vault whose axis runs along 62.5°.
  - Cross-section in grid B: `z = 32.40 − 0.0096·(v + 15.5)²`. The crown line is at v = −15.5 and z = 32.40.
    The NW eave is at v = 0.42 (z about 30.1) and the SE eave at v = −31.2 (z about 30.0). Span about 31.6 m, rise about 2.3 m.
  - The vault ends against the Forbes wing (SW) and the north wing (NE, along a skewed line from B(49.5,−11) to B(55.5,−28.5)).
  - Small objects at its NE end: `M_AtriumNE_VaultEnd` (31.74) and `M_AtriumNE_EaveStrip` (30.86) are the vault's
    end / eave pieces where it meets the north wing.
  - From imagery: a glass grid with ribs across the span, about 3 m bays along the axis. There is a metal fascia band on
    the SE eave (lidar strip at 29.9–31.0 along v −28…−31).
- **Central tower**: `M_CentralTower`, brick. Roof 32.82.
  - Grid-B rectangle u 21.8…47.55, v −10.8…10.72, with a notch at the north corner (u > 42.8, v > 5.96).
  - It stands at the NW side of the vault and rises one level above the wings.
  - `M_CentralTower_Clerestory` (34.38, metal / glass) is a raised strip along its SE edge, over the vault
    (u 24.9…38.1, v −10.8…−7.1).
- **Forbes high block**: `M_ForbesHighBlock`. Roof 32.82, from 27.3. Grid-A u −27.65…11.9, v −17.7…−3.0,
  with a notched SW corner. It is set back from Forbes by about 14 m.
  - From the street it reads as a light-coloured box (metal panel / louver) above the brick parapet: a mechanical
    penthouse or the top of a tall interior volume. Lidar shows its own rooftop units at 34.0–34.2.
    It is assigned MAT_Brick on its walls because of this uncertainty; it may be metal panel.

## 5. Rooftop elements

- `M_ForbesWing_RoofStep` (28.72): a raised roof band down the middle of the west Forbes roof.
- `M_Penthouse_ForbesW` (31.96): a penthouse at x ≈ −47.6 … −43.4.
- `M_NorthWing_MechSpine` (29.57): a 3 m-wide mech/duct spine along the full north wing at y ≈ 44–49.6.
- `M_NorthWing_RoofStep_E` (28.82).
- `M_RoofMech_01…18`: rooftop units and screens, 28.5–30.4 on the wings and 34.0–34.2 on the high block.
  They were auto-extracted from the lidar as rectangles of at least 4 m² standing more than 0.8 m above the host roof.
  Treat them as louvered metal enclosures.
- Parapets are not modelled as separate geometry. Real parapets are about 0.6 m (wings) and about 0.6–1.2 m (32.8 roofs).

## 6. Verification (verify_against_lidar.py, final)

| Metric | Value |
|---|---|
| iou_lidar | 0.919 |
| iou_lidar_interior | 0.884 |
| interior_cells_lidar_only | 441 |
| interior_cells_model_only | 402 |
| roof_residual_median_abs | 0.12 m (meets the target) |
| roof_residual_p95_abs | 2.60 m |
| iou_osm | 0.879 |

I checked each gap against the raw REF_lidar points:

- **Lidar-only interior cells are DSM spread plus trees, not missing building.**
  - Across the six flagged blobs, almost no raw points with height above ground over 2.5 m lie outside the model:
    0–44 points more than 0.5 m outside and 0–13 more than 1.0 m outside, against about 800–10,000 per blob.
  - 309 of the 423 lidar-only cells are cells the model does cover. They drop out only because the model mask is eroded.
    The DSM outline is already about one cell too wide, so eroding both masks by one cell still leaves a one-cell ring
    at every model edge.
  - The remaining blobs larger than 8 cells are both trees: one at x 68–77, y 65–68 (points at z about 14, roughly
    5 m above grade) and one at x 46–54, y 64–66 (irregular points at z 6.5–9.5).
  - The one real missing structure was the ramp at the west end of the field-side deck. I added it as `M_FieldTerrace_Ramp`.
- **Model-only interior cells (the 369-cell band at x 19–50, y −1–35) are the atrium glass vault.**
  - The raw point density there is 4.0 points/m², against 21 points/m² on opaque roofs.
  - 1,396 of the 1,468 points there lie within 1.5 m of the modelled vault surface.
  - So the vault is at the right height, and the DSM drops through the glass.
  - The other small model-only blobs are vault glass or DEM/erosion artifacts. In two of them the model and DSM heights
    agree (19.0 vs 18.7 and 19.1 vs 18.0).
- p95 is driven by the same edge spread at internal height steps. I kept the walls where the points put them and did
  not inflate them to match the DSM.

## 7. Published facts and sources

- 315,000 sq ft; five stories; 600-seat Simmons Auditorium; David & Susan Coulter Welcome Center; multi-use HUB/Forum;
  a full-height atrium with sweeping stairs; a 7,200 sq ft fitness center; a 130-space garage under the building;
  reflective and vegetated green roofs; LEED Gold; address 4765 Forbes Ave. Source: CMU Campus Design & Facility
  Development, https://www.cmu.edu/cdfd/buildings/tepper-quad/index.html
- Executive and design architect Moore Ruble Yudell; associate Renaissance 3 Architects; engineer Buro Happold; four
  stories of fritted glass around the atrium; 82,000 sq ft of exterior glass. Source: CMU news and fact sheet,
  https://www.cmu.edu/tepper/the-intelligent-future/tepper-quad/assets/docs/tepper-quad-fact-sheet.pdf
- Cladding is 21-inch Roman brick by Belden Brick, beehive-kiln fired, a custom golden-buff blend of light, medium and
  dark units. Voided-slab floors cut overall building height by 10 ft. Masonry by Franco Associates. Source:
  https://masonrymagazine.com/blog/2022/02/11/tepper-quad-at-carnegie-mellon-university
- Pilkington Planar structural glass wall with glass fins; Belden facade brick. Source:
  https://archello.com/project/tepper-quad-project
- Elevations come from USGS 3DEP PA_17County_D24 (Apr–May 2024, QL1) point extremes, not the DSM.

## 8. Uncertain or not modelled

- Floor elevations (L1 about 4.8, then about 4.5 m spacing) are inferred from terrace elevations, not drawings.
- What the 32.8 blocks are made of and used for (penthouse vs. occupied top floor): see 4.5.
- The vault's exact curve and rib layout. The parabolic fit to the lidar crown and eaves is within about 0.1 m.
- The vault NE end line is fitted from sparse glass returns (±1 m).
- The Coulter prow shape and the skewed south face of the Forbes base are traced from points (±0.5 m).
- Not modelled: the full-height glass recess above the Coulter pavilion (the roof is continuous at 27.3, so it is a
  facade recess, probably less than 2 m deep); the entrance canopies on Forbes; parapets; the guardrails on the terraces; the garage entrance on the field side.

## 9. Regenerating

The source is in `blender/reference/tepper/massing_src/`:

- `geom.py` holds all measured lines and volumes.
- `build.py` rebuilds `TEPPER_MASSING`. Run it inside Blender with
  `exec(open(".../massing_src/build.py").read(), {"__name__": "__b__"})`.
- `mech.json` holds the auto-extracted rooftop boxes. They were extracted from a build without them, so if you change
  the main volumes, re-extract them before rebuilding.

## 10. Facade pass 1 (south + west)

Collection `TEPPER > TEPPER_FACADE_SOUTH_WEST`: 113 objects, **9,694 triangles** after modifiers (budget 70k).
Source: `facade_src/south_west.py`. Run it inside Blender with
`exec(open(".../facade_src/south_west.py").read(), {"__name__": "__fsw__"})`.
It is idempotent. The massing edits run once, guarded by the custom property `fsw_done` on each edited object.
The collection is cleared and rebuilt on every run. All positions are in that file as per-wall `(u, w, z)` numbers.

### How the walls are built
- Every wall is a `Wall(p0, p1)` frame on the lidar-true massing line.
  - u runs along p0 → p1. w points outward (to the right of p0 → p1). z is world Z.
  - Each wall object's `matrix_world` is that frame, so its mesh data is in wall-local coordinates.
- **Masonry and panel walls** get a skin 0.30 m thick (`D`).
  - Its outer face sits exactly on the old massing line, so plan and lidar fit are unchanged.
  - The massing face behind it was pushed in by 0.30 m (see "Massing objects changed" below).
  - Openings are true holes with 0.30 m reveals: brick jambs, head and sill.
  - Parapets: the skin rises to 27.90, with an inner face down to the 27.30 roof and a 0.07 m metal coping.
- **Windows** are one module per size, shared as linked mesh data (`FM_Win_<W>x<H>[_shade]`).
  - One object per window group, with an Array modifier (constant offset = unit width).
  - A module contains:
    - glass recessed 0.18 m
    - silver mullions at both edges, plus a head frame and a bottom frame
    - a cast-stone sill that projects 0.05 m
    - on south and west faces only: a sunshade blade over the head, 0.45 m deep
- **Curtain walls** where the massing face is already glass (base, Coulter, podium, recess, notch) get no inset.
  - The glass is the massing face itself.
  - Mullions (0.06 × 0.10 m), transoms, spandrel and frit bands, and fascias stand proud of it.

### Module sizes and levels
These were derived from Street View, Google 3D and the lidar.

| Item | Value |
|---|---|
| Floor levels, Forbes wing | L2 9.35, L3 13.84, L4 18.33, L5 22.81, roof 27.30 (floor-to-floor 4.49 = 17.95 / 4, matching the window rows in imagery), parapet 27.90 |
| Field side | L1 about 3.6 (deck 3.08 / 3.86), garage below |
| Punched windows, Forbes and west | 1.20 m units in groups of 1–10, opening 1.95 m tall, sill 0.45 m above floor |
| Windows, field side (north) | units of 0.9–1.2 m, no sunshades |
| Ribbon at L3 on the north face | 2.7 m tall; runs continuously across `N_Terrace` and `N_West` |
| Glass base on Forbes | mullions about 1.5 m. Vision glass from grade to 8.0, transom at 8.0, frit band 8.0–9.1, metal fascia and cap 9.1–9.5, glass rail 9.5–10.57, planted strip 1.5 m wide behind the rail |
| East block | panel / brick masonry 12.4 → 27.9 over a two-storey glass base (spandrels 8.8–9.7 and 11.9–12.4) |
| Coulter pavilion | mullions about 1.5 m, white datum band 6.45–7.15 (the same height as the entrance canopy), transoms at 9.35 / 11.6 / 13.84 / 16.1, white fascia 18.0–18.95 |
| West stair tower | glass bay stack at the SW corner (3.5 m on the south face, 2.0 m on the west face). Bays at z 1.2–6.4 (entry door), 7.2–12.8, 14.2–21.9 and 22.9–30.75, with white frame edges. The top storey (27.0–30.75) is glazed full width on all three faces. Full-height glass slots: west face u 0.4–1.8, north face u 3.6–5.0. Parapet 30.75 (lidar max 30.7–30.8) |

### Facade materials found in imagery that the massing notes missed
- The **left bay of the west block** (u 0–20.5 from the SW corner, about x −52 to −32) is clad in smooth light panels, not brick.
- The same is true of the **west 19 m of the east block** (x −0.2 to about 18.8). Both use `MAT_FacadePanel`.
- The cream Roman brick (`MAT_Brick`) is on:
  - the west block east of x ≈ −32 (with a perforated brick screen at u 20.7–22.2, L3)
  - the east block from x ≈ 18.8 to the SE glass box
  - all west and field faces
- **Loggias at L3, boolean-cut 2.4 m deep into `M_ForbesWing`:**
  - **West block**, u 4.5–18.6. It holds:
    - a glass box set 0.6 m back (u 4.5–13.2)
    - a white round column (r 0.3) at u 13.75
    - an open balcony with a glass rail
  - **East block**, u 19.4–31.5, glazed at the back, with a projecting brick fin at u 26.1–27.7.
- **SE glass box**:
  - It runs u 28.0 → corner and z 18.33 → 27.30, with mullions 1.6 m.
  - It sits under the 30.42 lantern. The lantern was not modelled here; it is rooftop work.
- The **canopy** is glass on a white steel frame, which is why the lidar shows only sparse returns.
  - It is at x −21 … −12.5, projects 2 m past the base face, and spans z 6.55–6.80.
  - It has a blank sign 0.85 m tall on its front edge and one round column.
- **Field decks**: cast-stone walls with garage vent slots, which have dark backs, z 0.6–1.8. There is a glass rail on each deck, plus a sloped rail on the ramp.
- **Podium L2/L3 NW faces** are glass curtain walls with fascias and terrace rails.

### Materials
Added:

| Material | Base colour | Roughness | Metallic | Notes |
|---|---|---|---|---|
| `MAT_CastStone` | (0.78, 0.74, 0.64) | 0.7 | | |
| `MAT_FacadePanel` | (0.82, 0.80, 0.74) | 0.5 | | |
| `MAT_MullionSilver` | (0.56, 0.58, 0.60) | 0.35 | 0.7 | |
| `MAT_SpandrelGlass` | (0.42, 0.55, 0.56) | | | |
| `MAT_GlassRail` | | | | alpha 0.3, blended, double-sided |
| `MAT_WhiteSteel` | (0.85, 0.85, 0.83) | | | |
| `MAT_Void` | (0.035, 0.035, 0.04) | | | |

Changed: **`MAT_Glass`** (shared by every glass object) is now dark blue-grey: (0.10, 0.14, 0.18), roughness 0.06, metallic 0.25, double-sided.

### Massing objects changed (names kept)
- **`M_ForbesWing`**:
  - The north face (12.11,−2.15)→(−27.5,−3.95) was split at x = −0.9 and x = −1.9. East of −0.9 it is not inset; −0.9 … −1.9 is a short transition inside the atrium.
  - Faces inset 0.30 m:
    - the west face south of the stair tower
    - both Forbes faces
    - the north face west of x −1.9
    - the west wall of the L4 terrace notch
    - the north face west part
    - the west face north of the stair tower
  - Material set to `MAT_Glass` on:
    - the Coulter recess faces (e5–e8)
    - the east side wall and back wall of the L4 terrace notch
  - Two loggia boolean cuts at L3, applied. The cut faces carry materials: glass at the back, metal soffit, concrete floor.
- Inset 0.30 m on their outward faces:
  - `M_WestStairTower`: S, W, N
  - `M_ForbesWing_NorthTerrace`: N
  - `M_FieldTerrace_North`: N
  - `M_FieldTerrace_West`: NW
- **`M_WestPodium_L2`, `M_WestPodium_L3`**: the NW face was set to `MAT_Glass`.
- To re-run the edits from scratch, regenerate the massing (`massing_src/build.py`) and then run the facade script.

### Verification
- **Lidar** (`verify_against_lidar.py`, whole TEPPER collection): tolerant IoU 0.982, roof residual median 0.08 m, p95 0.72 m, model-only cells beyond 1 m = 0. This is no regression.
  - A first canopy, 15 m wide and opaque, produced 7 model-only cells. It was narrowed to the lidar-supported extent and made glass.
- **Street View.** A Blender camera was placed at the pano position, 1.6 m above `REF_terrain`, and rendered at the same heading and pitch.
  - Google's `fov=80` in a 1536 × 639 window is about 132° horizontal.
  - Viewpoints compared:
    - 4763 Forbes, pano (−35.8, −52.3), heading 0: west block and base
    - 4818 Forbes, (15.0, −50.3), heading 355: east block
    - 4800 Forbes, (−5.2, −51.1), heading 10: Coulter and recess
    - 4720 Forbes, (−65.6, −53.6), heading 15: stair tower and west corner
    - S Neville St, (−87.4, −6.9), heading 95, eye at z −11.0: west face and stair tower from the field-level street
  - Window rows, base height and the tower bay levels line up within about one window head.
  - The field (north) faces have no Street View. They were checked against Google 3D views from the NW and N only, so their window layout is the least certain part of this pass.

### For the next agents, at the corners
- **SE corner, (38.35, −29.64), with the east agent.**
  - The south face ends there as follows, with z ranges:
    - the SE glass box, 18.33–27.30 (glass flush at w = 0)
    - brick, 12.4–18.33
    - a glass base, 3–12.4, set back 0.15 m
  - Because e9 was inset, the massing vertex moved about 0.35 m NE along the diagonal face. Three small `FSW_Corner_SE_*` filler quads close the notch on the diagonal's line.
  - If you inset the diagonal face, delete or adjust those fillers. Wrap the glass box and lantern around the diagonal.
- **Coulter recess (−0.2 … −17.2, y −23.3 … −32).** It is glass with mullions plus a fascia 26.9–27.9. The roof above is not touched.
- **North face at x −1.9 (atrium / podium junction).** My `N_Mid` skin stops at x −1.9, where the atrium west glass wall meets the wing. The massing north face east of −0.9 is not inset.
- **The central tower NW face, the atrium west glass and all rooftop objects are untouched**, including the lantern, the high block (32.82) and the stair-tower roof surface. The tower parapet is mine.
- The north wing's NW face and the north elevation are untouched. The `N_*` walls here are the **Forbes wing's** field-facing north side only (x −53 … −1.9).

## 11. Facade pass 2 (north + east)

Collection `TEPPER > TEPPER_FACADE_NORTH_EAST`: 75 objects, **9,810 triangles** after modifiers (budget 70k).
Source: `facade_src/north_east.py`. Run it inside Blender, after `south_west.py`, with
`exec(open(".../facade_src/north_east.py").read(), {"__name__": "__fne__"})`.
It executes the helper half of `south_west.py` (everything above `# Wall definitions`) instead of copying it, so
`Wall`, `skin`, `cw`, `fascia`, `rail`, `inset_prism`, `cutter_box` and `bool_apply` behave exactly as in pass 1.
Objects are named `FNE_<wall>_<part>`.

It is re-runnable with changed numbers. Before editing a massing object it stores a pristine copy as a fake-user mesh
`FNE_orig_<object>`, and on every later run it restores that copy and re-applies the edits (flag `fne_done`).
When the massing is regenerated (no `fne_done`), the snapshot is replaced.
`south_west.py` now skips its three `FSW_Corner_SE_*` fillers when `M_ForbesWing["fne_done"]` is set, because this pass
insets and skins the diagonal itself. The full pipeline is: `massing_src/build.py`, then `south_west.py`, then `north_east.py`.

### What was modelled (u measured from the wall's p0, as in the script)
| Wall | Line | Content |
|---|---|---|
| `E_ForbesDiag` | (38.35,−29.64) → (55.56,3.43), 118° | SE corner stack u 0–4.5: glass base 5.5–12.6 with the corner entrance, brick L3, a projecting L4 glass bay (0.8 m, white frame), flush L5 glass to the parapet. Brick u 4.5–37.3 from the soffit at 13.4 to the parapet. L5 groups of 5/7/6, L4 groups of 3/5, L3 groups of 6/5/3/5 (1.5 m units). A cantilevered L4 glass bay u 23–33 projects 1.0 m (lidar roof 22.0). Ground: **arcade** 2.0 m deep, z 9.0–13.4, with dark round columns about 6.5 m apart, a storefront with door pairs at the back, and a cast-stone plinth below 9.0 where the grade falls toward Forbes |
| `E_ForbesEnd` | (55.56,3.43) → (40.93,11.05), 27°, over the café | L4/L5 group u 6.8–12.8; L3 three pairs; the arcade continues round the corner to the porch (u 12.7), with a column at u 8.1 |
| `E_Porch` | `M_AtriumEastPorch` east face | Mullions every 1.5 m with a transom at 12.1; four door pairs at u 10.6–19.6; white fascia 13.55–14.5 |
| `N_SouthE` | north wing south face, east of the atrium | Brick; one window column (2 × 1.4 m) at u 8.3 on L2–L5; the skin over the porch starts at 13.9 |
| `N_East` | (67.34,36.34) → (82.39,65.25), quad face | L4/L5: pair at u 0.2, 4 × 1.52 at u 9.6. Double-height L2+L3 glazing u 0.15–6.4 with doors. L3 group u 11–16.9; L2 storefront with a door. **NE glass box** u 20.0–32.6: soffit 22.5, glass to 27.3, mullions continue on the `M_NorthWing_NEUpper` glass to 30.32, coping to 30.72. Under the box at L4: glazed u 20–29, one white round column at u 29.5, and an open corner terrace from u 29 round the corner (massing cut 1.6 m deep, glass rail). L3/L2 groups u 24.7–30.7 under the box |
| `N_NorthE` | (82.39,65.25) → (45.16,63.56) | NE box continued on the north face to u 14.3 (L4 glazed, L5 + top storey). **Exit stair**: a brick landing block u 4.1–9.4 projecting 3.15 m, landing at 14.2, parapet to 15.3 (lidar), 28 risers down west to quad grade at u 19.4, solid brick cheek wall. Two punched window columns (2 × 0.8 m) at x ≈ 61.4 and 55 on L2–L5. **Stair-tower slot** u 31.3–36.5: glazing from grade 3.2 with a door pair, a metal band with a sloped canopy at 14.0–15.5, and glazing to 27.3. The skin under the penthouse (u 28.4–37.3) stops at 27.3 with no coping |
| `N_Court` | `M_NorthWing_Court` north face | Three ribbon rows (8 × 1.48 m) on L1–L3; two ribbed overhead **loading-dock doors** at grade (u 1.6–5.2 and 7.0–10.6, 2.9 m tall); a 1.1 m brick parapet to 19.75 (lidar 19.7–19.8) |
| `N_CourtE/W`, `N_CourtStep`, `N_CourtBack` | roof court | Brick side walls above the court. The step's north face and the notch back wall are glass curtain walls with fascias and a glass rail on the 22.68 step |
| `N_NorthW` | (31.73,62.95) → (20.42,62.44) | Window groups on L1–L5; an **L3 glass bay** wrapping the NW corner (1.0 m projection, roof 17.1 from lidar), u 5.6 → corner |
| `N_WestFace` | (20.42,62.44) → (10.25,42.91) | Groups of 4/4/3 on L1–L5; the NW bay continues to u 7.6; a cast-stone base course |
| `NEU_W/S` | `M_NorthWing_NEUpper` inner sides | Mullions on the glass above the roof (27.3 → 30.32) and the coping |

### Modules and levels
- Floor lines are the same as pass 1: L2 9.35, L3 13.84, L4 18.33, L5 22.81, roof 27.30, parapet 27.90 + 0.07 coping (lidar 27.95–28.05 on every face here).
- **Forbes wing quad windows** (`FM_EWin_<W>x2.00`): sill FL+0.75, 2.0 m tall. Each unit has a vision light and a 0.42 m white solid panel on its right, a silver frame, a projecting head ledge and a cast-stone sill. That is the alternating glass / white-panel rhythm in the photos.
- **North wing windows** (`FM_NWin_<W>x2.75`): sill FL+0.10, 2.75 m tall, with a top light 0.5 m below the head. Street View and photo 05 put the sills at about floor level and the heads at about FL+2.8. L1/L2 variants are 2.3–2.6 m tall.
- The brick soffit over the quad arcade is at 13.4. The arcade floor is at 9.0 (quad grade 9.0–9.3).

### Materials
- Added `MAT_DarkBronze` (0.11, 0.095, 0.08), roughness 0.4, metallic 0.6, for the arcade columns.
- Everything else reuses the pass 1 materials. The NE terrace column is `MAT_WhiteSteel`, like pass 1's loggia column.

### Massing objects changed (names kept)
- **`M_ForbesWing`**:
  - The quad diagonal (edge from (38.51,−29.33)) and the NE end wall were inset 0.30 m. This moved the SE corner vertex and the vertex at (40.93,11.05), which is now about 0.3 m along the atrium-facing edge.
  - Two boolean cuts make the quad arcade (z 9.0–13.4, 2.0 m deep): diagonal u 4.5 → corner, and the end wall up to the porch. The cut faces are glass at the back, cast-stone soffit, concrete floor and brick ends.
- **`M_NorthWing`**:
  - Faces inset 0.30 m:
    - the south face east of the atrium
    - the east face
    - the north face east part
    - both court side walls
    - the north face west part
    - the NW face
  - The notch back wall (45.52,55.77)→(32.08,55.16) was set to `MAT_Glass`.
  - Two boolean cuts make the open L4 terrace at the NE corner: z 18.33–22.5, 1.6 m deep, east face u 29 → corner and north face u 0–6.
- **`M_NorthWing_Court`**: north face inset 0.30 m.
- **`M_NorthWing_CourtStep`**: north face set to `MAT_Glass`.
- **`M_NorthWing_NEUpper`**: all four side faces set to `MAT_Glass`. It is the top storey of the NE glass box.
- **`M_AtriumEastPorch`**: unchanged.

### Verification
- **Lidar** (whole TEPPER collection): tolerant IoU **0.9895** (was 0.982), median 0.08 m, p95 0.71 m (was 0.72), model-only cells beyond 1 m = 0.
- **Street View**, Nov 2017 (late construction, facade complete), pano `31_5MBz1EcB5U1UcU_C2bg` at local (115.0, 32.6).
  - No newer Street View exists on the quad. The 2007 panos there show the old parking lot.
  - The camera was 3.7 m above grade: a vehicle mount, so the parapet lines up there.
  - At heading 290 (vfov 40, pitch +8), these line up within about 10 px on a 1536 px frame:
    - the north wing east-face window groups
    - the double-height corner glazing
    - the storefront
    - the NE box edges and soffit
    - the window rows
  - Window positions were taken from rays intersected with the wall line.
  - At heading 252, the end-wall windows and arcade columns match after a consistent yaw offset of about 1.3°.
- **Sasaki photo 01** (frontal, from the quad lawn; standpoint solved from the corners at about (97.4, −3.5), heading 302): the window groups, the L4 bay and the arcade on the Forbes face agree in proportion.
- **Sasaki photo 05** (from the grove; standpoint solved at about (97.6, 41.0), heading 275): the north wing east face matches in u, and the window rows agree within about 2% of the parapet-to-grade height. This photo fixed the single column at u 29.5.
- **Google 3D obliques** from N (70,110) and NW (−15,125) were used for the north side. They show the stair-slot band height, the punched window columns, the court ribbons, the loading doors and the NW bay.
- There is no ground-level imagery of the north side.

### Uncertain / open
- **The east porch** is kept as an enclosed glass vestibule, which is what the massing says. In the 2017 Street View its roof reads as a thin canopy (fascia about 0.6 m) with the atrium glass visible behind. It may be an open, deep canopy. If so, the porch massing should be cut down to a roof slab and the doors should move to the atrium glass (pass 3).
- **North stair**: the landscape's `n_facade_stair` (x 43.5–60) meets this pass's exit stair foot at x ≈ 63. The DSM shows an unexplained surface at z ≈ 7.7 (y 66–67) and z ≈ 12.5 (y 65) over x 48–57, probably an overhang or bridge. It was not modelled.
- The court ribbon windows may sit about 1 m higher than modelled (Google 3D only).
- The window units on the Forbes quad face and the NW face are counted from photos at moderate resolution (±1 unit).
- The SE corner stack follows the frontal photo 01 (L4 bay, L5 flush glass). Sasaki 09, taken from Forbes, suggests the corner stack's glass bands sit at slightly different levels.

### Hand-off to pass 3 (atrium / vault / tower / rooftops)
- **Atrium east glass** over the porch, (40.93,11.05) → (53.77,35.73), is untouched.
  - The porch fascia cap stops 0.6 m behind the porch face, at the porch roof 14.14.
  - My skins end at the atrium line: `E_ForbesEnd` at u 16.5, and `N_SouthE` at u 0 above 13.9.
  - The inset moved both massing vertices about 0.3 m along the atrium-side edges. Check for a slit there when you skin the atrium glass.
- **Central tower NW face** (10.25,42.91) → (0.56,24.29) is untouched and not inset.
  - My `N_WestFace` skin ends exactly at (10.25,42.91), with its outer face on the shared line.
  - The north wing face behind it is inset 0.3 m. If you inset the tower face too, nothing needs a filler.
- **`M_Penthouse_NorthWing`**: its north face is flush with my north skin and its west face with the court east wall, at w = 0, brick, not inset.
  - My skins stop at 27.3 under it with no coping.
  - Continue the stair-slot glazing (u 31.3–36.5 on `N_NorthE`, x 51.1 → 45.9) up the penthouse face. Lidar puts its top at 31.9, not the massing's 31.04.
  - Add its parapet.
- **`M_NorthWing_NEUpper`** (the NE glass box top) is done here: glass, mullions and coping to 30.72.
- **`M_SECornerLantern`** above the parapet is untouched. The corner glass below it, on both faces, now reaches 27.97.
- Rooftop mech, `M_NorthWing_MechSpine`, `M_NorthWing_RoofStep_E`, `M_AtriumNE_*` and the vault are untouched.

## 12. Pass 3 (core + roofs)

Collection `TEPPER > TEPPER_CORE_ROOFS`: 165 objects, **13,650 triangles** after modifiers (budget 70k). All of TEPPER: 34,107.
Source: `facade_src/core_roofs.py`. Run it inside Blender after `south_west.py` and `north_east.py` with
`exec(open(".../facade_src/core_roofs.py").read(), {"__name__": "__fcr__"})`.
It executes the helper half of `south_west.py` like pass 2, reuses pass 2's window modules (`FM_NWin_*`), and is
re-runnable: edited massing meshes are snapshotted as fake-user meshes `FCR_orig_<object>` and restored on every run
(flag `fcr_done`). Objects are named `FCR_<part>_<suffix>`. Full pipeline: `massing_src/build.py`, `south_west.py`,
`north_east.py`, `core_roofs.py`.

### Answers to the hand-off questions
1. **East porch: an enclosed glass box, not an open canopy.** The massing is kept. Pilkington's project page
   describes a 51 ft Planar fin wall "above the entrance" and, under it, a separate lower glass wall of point-supported
   13 ft 4 in panels on steel plate blades. The interior photo (Glass Magazine, Pilkington) shows the lower glass zone
   projecting out under a white soffit, with the doors in its outer face. The frontal exterior photo (educationsnapshots
   gallery, image 13) shows the thin white roof slab over a glazed, enclosed ground storey. The lidar sees a dense
   opaque roof at 14.14. Pass 2's door pairs on the porch face are therefore in the right place.
2. **The surface over the north stair is a raised landing with a guard wall, not a canopy or bridge.**
   - Raw points: a flat surface at **z 6.6** over x 46.5–52.6, y 63.5–66.7, in front of the stair-tower slot.
     A line at **7.7** (6.6 + 1.1) along y 66.7–67.2 is its guard-wall top. That line continues east, rising to 10.5
     at x 58.5–60: the guard wall of a flight that climbs east along the facade to quad grade (9.4).
   - The ground north and west of the landing is at 3.5–4.5, so the landing is about 3 m up. Because it is
     classified non-ground, it shows in the class-1 cloud.
   - The "12.5" DSM cells at y 65 are wall returns within 0.5 m of the facade, not a structure.
   - Modelled: `FCR_N_StairLanding`, a cast-stone block to 6.6 with guard walls to 7.7, and a door pair in the slot
     at 6.6 (`FCR_N_SlotDoor_Door`). Pass 2's slot door at 3.2 is now hidden behind the landing.
   - The flight itself is landscape. `data/landscape/tepper_quad.json` `n_facade_stair` runs straight from x 43.5 to
     60 and passes under the landing. It should become two parts: the flight from about x 52.6 (6.6) up east to x 58.5
     (9.4), and a descent from the landing to the ground on the west. That descent is not resolved: west of x 46.5 the
     ground is 3.5–4 and it is steep.
3. **Stair-slot glazing continued up the north penthouse face.** `FCR_PentN_N_Skin` carries it from 27.3 to 31.35,
   x 51.1 → 45.9, with the same 1.3 m mullions and a transom at 29.2. Above it is a brick parapet to **31.9**, as the
   lidar shows (the roof stays at 31.04; lidar 31.0–31.1). All four penthouse faces were inset 0.3 and skinned in
   brick. Imagery from the north shows the penthouse top as buff brick, not metal panel.
4. **Lidar details from the massing review:**
   - **(45–48, 37), DSM 31.4–31.8 vs model 27.3: the vault itself.** The glass barrel vault runs about 3.7 m further
     NE than the massing's skewed end line B(49.5,−11)→B(55.5,−28.5). Raw points show the vault surface continuing to
     y ≈ 38.4 (x 33) and 39.0 (x 52), along the same parabola. The end line is now grid-A **v = 36.8**, from
     P_D (32.11, 38.30) to P_E (55.67, 39.37). P_E may be about 0.3 m too far north.
     `M_AtriumNE_VaultEnd` and `M_AtriumNE_EaveStrip` were stand-in patches of the vault and were collapsed to 27.32.
     Two mechanical plenums against the new NE gable (lidar 29.5 / 30.4) extend `M_RoofMech_10/08` south to the vault
     (`FCR_NE_Plenums`).
   - **(33, 56), DSM 27.6 vs model 22.7: real.** The court notch's west wall is **diagonal**. Its parapet (lidar
     28.0) runs from (34.4, 55.3) to (30.3, 62.8), not along x ≈ 32. The step (22.7) is correct: it spans y 55.5–58.7.
     Modelled as `FCR_Court_Wedge`, a roof wedge 18.6–27.3 between the old wall line and the diagonal, with brick
     parapets to 28.0.
     Not fixed: north of y 60.2 the diagonal passes *west* of the old wall line, so the real court is up to 1.4 m
     wider there than the model. Pass 2's `N_CourtW` skin still stands in that triangle.
5. **The two 32.8 m blocks:**
   - **Forbes high block: a mechanical penthouse.** Google 3D from Forbes shows a blank light metal-panel wall with
     doors and louvres at roof level. The roof has two rows of PV modules (lidar ribs 34.0 / 33.5, grid A v −11 and
     −14) and mechanical units. Its north face continues the field elevation in buff brick, with one small vertical
     window. Modelled with metal-panel skins (seams every 1.2 m, louvres, doors) on S/E/W and a brick skin on N.
     Parapet 33.6 (lidar 33.5–33.7). The massing walls are now `MAT_MetalPanel`.
   - **Central tower: occupied, not a penthouse.** Google labels the block Simmons Auditorium (600 seats), which fits
     its blank upper walls. The NW and SW faces are brick, with windows on L1–L5. The NW face has a glazed slot at
     u 9.6–14.4 and a small top-storey window. The roof-level storey toward the north-wing roof (NE face and notch) is
     light metal panel, with a service door pair and a louvre (Google 3D, headings 200/225). Parapet 33.6. On the roof:
     the clerestory monitor (34.38, metal), two tilted dark panels (lidar ribs at u_B 38 / 41.5, 34.0), units and
     hatches.

### What was modelled
| Part | Content |
|---|---|
| `M_Atrium` (massing, rebuilt) | The plan polygon `VPOLY` is P_A…P_H in the script. The top is a parabola `z = 32.40 − 0.0096 (v + 15.5)²` built as **10 planar facets** across the span (`VK`, about 3.2 m bays). Side faces are tagged: glass on the fin wall, the west glass and the faces against the tower; metal panel on the NE gable, the SW gable, the faces against the high block, the SE upstands over the Forbes and north-wing roofs, and the NW side beyond the tower's E corner. The SW gable stays on grid-A v −6.0: lidar puts the edge at −5.9…−6.1 |
| Vault glazing | White cross-span caps every **3.0 m** along the axis (`FCR_Vault_Caps`), matching the top-down imagery. Silver longitudinal caps on the 9 facet joints. Opaque metal end bands 1.8 m wide at both gables (the light bands in the top-down imagery) |
| Vault structure (under the glass) | **10 arched trusses every 6.0 m** (u_B 3…57): a wide white bottom chord 0.45 × 0.40 at 1.15 m below the glass, a top chord, and a V web at half-bay nodes. The interior photos (educationsnapshots 19/20/26, Glass Magazine) show solid white arches with V struts. Also purlins under the joints and plan X-bracing between the arches. All of it is kept 0.45 m inside the glazing outline |
| Gables | NE (over the north wing) and SW (over the Forbes roof): metal with standing seams every 0.8 m, a curved eyebrow fascia following the vault edge, and base flashing |
| SE eave | Gutter/fascia along V_SE. From u_B 26 to the NE end it is 1.3 m wide (lidar 30.2–30.4 out to v −32.5); SW of u_B 26 it is 0.35 m. A raised eave deck at **28.7**, 4.6 m wide, runs along the vault on the Forbes roof (lidar band at 28.7). NW eave fascia over the west glass |
| East fin wall (over the porch) | Pilkington Planar, **9 × 7 units** (about 3.09 × 2.17 m; published as 10 ft × 7 ft 5 in units on a 51 ft wall), z 14.45–29.62. Silicone joints, 48 point fittings, glass fins 0.6 m deep inside, base flashing on the porch roof, and the roof-level white steel truss the fins hang from. Three white balcony fronts inside (L3–L5) |
| Atrium west glass | 14.22–29.55 above the L3 podium. Mullions every 1.52 m, transoms, spandrel bands at L4/L5/roof |
| Tower | Inset 0.3 on all six faces. Skins as in "Answers" above. The SE and SW faces above the vault follow the glass line (`skin_over_vault`) |
| High block | Inset 0.3 on all six faces. Skins, louvres, doors, PV rows on racks, roof units |
| Penthouses | North wing: brick, slot, parapet 31.9, door pair to the roof, roof vent. Forbes west: metal, louvres on N/S, door, the round exhaust fan from the top-down imagery, parapet 32.45 (lidar 32.2–32.5) |
| SE lantern | Mullions every 1.6 m (matching pass 1's glass box), transom 29.55, spandrel band, coping to 30.80 (lidar 30.7–30.9) |
| West stair tower | East face above the wing roof (inset 0.3): brick with a glazed door pair. The glazed top storey is carried round the S and N returns past the wing face (pass 1 stopped at the wing line) |
| Mechanical | Every `M_RoofMech_*`: louvre bands and a cap. `M_NorthWing_MechSpine`, `M_ForbesWing_RoofStep`, `M_NorthWing_RoofStep_E`: duct flanges every 2 m, a top seam and a concrete curb |
| Terraces | North court: planter along the north parapet (lidar 19.6) and a paver strip at the foot of the step. Forbes north terrace: three planters (lidar 19.3–19.5) and a vent (21.6). Coulter roof: three planters and a glass guardrail along the prow 0.8 m inside the fascia (lidar ring 19.6–19.8) |

### Massing objects changed (names kept)
- `M_Atrium`: mesh rebuilt as described above. Its NE end moved about 3.7 m, so the vault now overlaps the north-wing
  roof between the old and new end lines.
- `M_AtriumNE_VaultEnd`, `M_AtriumNE_EaveStrip`: tops lowered to 27.32, so they are effectively removed.
- `M_CentralTower`, `M_ForbesHighBlock`, `M_Penthouse_NorthWing`, `M_Penthouse_ForbesW`: all side faces inset 0.30.
  The high block's side faces are now `MAT_MetalPanel`.
- `M_WestStairTower`: east face inset 0.30.
- `M_CentralTower_Clerestory`, `M_SECornerLantern`, `M_AtriumEastPorch` and the mechanical boxes are unchanged
  (detail added on top).

### Verification
- **Lidar** (whole TEPPER): tolerant IoU **0.9911** (was 0.9895), roof median 0.08 m, **p95 0.63 m** (was 0.71),
  model-only cells beyond 1 m = **0**.
- **Google 3D vs Blender cameras at matching positions and headings.** These line up:
  - **225°**, from NE above the north wing: the vault NE gable and eyebrow, the plenums, the tower's metal NE face
    with a door and louvre, the mech spine
  - **300°**, from the quad: the fin-wall grid, the gutter over the fin wall, the porch slab
  - **117°**, from the field: the tower NW windows, slot and top window, the west glass bands, the high block's brick
    north face and slot
  - **0°**, from Forbes: the high block's metal south face with louvres and doors, the PV rows, the SW gable band
  - **195°**, from the north: the penthouse slot to the top, the landing
  - **Top-down**: the vault's cross caps, the two dark panels on the tower roof, the end bands, the eave deck
- **Photos**: educationsnapshots 13 (frontal fin wall and porch), 19/20/21/26 (arch trusses and the eave truss), and
  Glass Magazine / Pilkington (fin wall, lower glass wall).

### Uncertain / open
- The vault's real profile is slightly flatter on the SE side than the parabola (lidar 0.2 m higher at v −25…−30).
  The arch count (10 at 6 m) is read from interior photos, not counted end to end.
- The NE end line may be about 0.3 m too far north at its east end. The end bands' width (1.8 m) comes from imagery.
- Tower SW-face windows (L3–L5 groups) are a guess: no clear imagery. The NE face is called metal panel from Google 3D
  shading only.
- The SE upstands of the vault over the Forbes and north-wing roofs are modelled as metal. They may be glass
  clerestories.
- North court: the court triangle north of y 60.2 still needs widening (see answer 4). The landscape stair needs
  splitting (see answer 2).
- Roof walkway pads (the brown squares in the imagery) are not modelled.

## 13. Pass 4 (fixes after the review) and export

Source: `facade_src/fixes.py`, collection `TEPPER > TEPPER_FIXES`. Full pipeline:
`massing_src/build.py` → `south_west.py` → `north_east.py` → `core_roofs.py` → `fixes.py`
(`exec(open(".../facade_src/fixes.py").read(), {"__name__": "__fix__"})`). Defect-by-defect list: REVIEW.md,
"Fixes after review".

- `fixes.py` rebuilds `TEPPER_FIXES` on every run. It edits two massing meshes (`M_NorthWing`: court widening;
  `M_NorthWing_MechSpine`: trimmed to x 18.3) through fake-user snapshots `FIX_orig_<object>`. A geometry hash tells
  whether the mesh still carries this pass's edits (restore and re-apply) or was regenerated by an earlier pass
  (take a new snapshot). It also splits/deletes facade faces inside the widened court and nudges four facade objects
  (custom property `fix_nudged`), so after re-running an earlier pass always re-run `fixes.py`.
- It writes box-projected UVs (1 unit = 1 m) on every mesh in TEPPER, so run it last.
- **West end (S Neville St):** `FIX_West_RetainingWall` and `FIX_West_PlazaDeck`. The web terrain is patched to
  match (`data/terrain_patches.json`, applied by `pipeline/build_terrain.py`): street and yard nodes to −11.7, plaza
  nodes behind the wall to the plaza grade. Each one-cell terrain step is hidden inside a wall at least 1 m thick, so
  keep the wall solids (x −69.3 → −67.95, y −16.05 → −14.95, x −63 → −61.95) if the geometry changes. `REF_terrain`
  in the blend is the unpatched DEM, so it still shows the smeared slope through the yard in Blender.
- Materials added: `MAT_GlassVault` (pale aqua, vault / fin wall / atrium west glass, set in `core_roofs.py`),
  `MAT_Louvre` (dark grey louvres). `FCR_Vault_Structure` and `FCR_Atrium_Balconies_Slabs` are hide_render: they sit
  behind opaque glass and are not exported.

### Export to the web app
1. In Blender: `MODEL_COLLECTION = "TEPPER"`, `OUT_GLB = ".../public/models/tepper.raw.glb"`, then exec
   `blender/scripts/export_glb.py` (skips hide_render objects; world placement, Y-up).
2. `npx gltf-transform optimize public/models/tepper.raw.glb public/models/tepper.glb --compress meshopt
   --simplify false --texture-compress false --palette false --instance false --prune-attributes false`.
   The three extra flags matter: `palette` would merge every material into one palette material (the app finds
   glass by material name), `instance` would emit EXT_mesh_gpu_instancing for the window arrays, and pruning
   attributes would drop the UVs (no textures reference them yet). Delete the raw file (it is git-ignored).
3. `data/overrides.json` → `"way/583510520": {"model": "models/tepper.glb"}`, then
   `cd pipeline && uv run python build_buildings.py`.
