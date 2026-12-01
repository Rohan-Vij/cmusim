# TCS Hall: massing hand-off notes

Massing collection: `TCS_HALL > TCS_HALL_MASSING` in `blender/tcs_hall.blend` (15 objects, 276 tris).
Frame: X = east, Y = north, Z = NAVD88 − 272.0 m, 1 unit = 1 m. Built in place. Volumes that start at
"ground" sit 1 m below the lowest bare-earth DEM cell under them, so the walls already run below grade.
Source: `src/massing.py` (re-runnable, see section 9). Every number here comes from the USGS 3DEP 2024 lidar
points in `ref.json`, unless it is marked as coming from imagery or publications.

## 1. Plan and grid

- **Grid A** is the world frame rotated **+2.4°** CCW: `x = u·cos − v·sin`, `y = u·sin + v·cos`.
  - The east face, all north faces, the west faces and the low north block are on grid A. They are straight to about ±0.1 m in the points.
  - The **Forbes (south) face is world-horizontal**, at y = −43.85.
  - The **SW face is a diagonal**. It runs about 10° off grid-v, toward the Forbes / parking-lot corner.
  - The **high roof canopy has its own slanted edges**: about 21° on the south edge and about 6° on the SE part of the east edge.
- The building is a single bar, about 34 m E–W by 61 m N–S, plus a low block on the north.
  - **Forbes Ave** is on the south. The sidewalk is at about 2.0 on the west half, then crosses the Forbes bridge over Junction Hollow.
  - **Junction Hollow** is on the east (the railway and the Schenley Tunnel portal). Grade drops from −3.5 to −9.8 at the SE corner.
  - **A surface parking lot** is on the west, at about 2.4–2.6 (the Zebina Way / Flossie Way lot).
  - **Filmore St / the service side** is on the north, at grade −2.2 to −3.8.

## 2. Levels

Measured roofs are lidar medians. The floor levels are inferred, not from drawings.

| Z (local) | Lidar | Meaning |
|---|---|---|
| −3.8 … −2.2 | north grade, Filmore St side | lower level: garage / services (published: "ground-floor parking garage") |
| 2.0 – 2.3 | Forbes sidewalk, west half | **L1**, the Forbes entry level (Center for Business Engagement, 2-storey lobby) |
| **6.45** (parapet 7.12) | roof of the low north block | about L2 floor; the low block is the garage/loading wing, 2 storeys above north grade |
| **10.00** | SW entrance canopy | about L3 floor; the canopy tops the 2-storey "collaboration porch" at the Forbes/plaza corner |
| **18.05** | roofs of the E and W module strips, plus the Forbes terrace in front of the canopy | **L5 floor** / L4 roof |
| **22.35** | west top-storey roof (parapet edge 22.85 on the west) | roof |
| **22.10** | north mech roof, inside the frame | roof |
| 21.00 | chiller well floor | roof well |
| 19.5 (mixed 18.0–21.6) | NW light well / opening in the north roof | uncertain |
| **23.22** | high "floating" roof canopy (south 2/3 of the roof) | top |
| **23.30** | roof frame band around the north mech roof (N and E sides) | top |
| 23.85 / 24.40 | two chillers in the well / one AHU-type box on the canopy | rooftop |

- Floor-to-floor is **about 3.95 m**. This is inferred from L1 at about 2.2 and L5 at 18.05: 15.85 / 4 = 3.96.
  The SW canopy at 10.0 and the window rows in imagery fit L1 2.2, L2 6.2, L3 10.1, L4 14.1, L5 18.05 (inferred).
- Published: Langan calls it a "6-story building". That count is the lower garage level plus L1–L5.
  CDFD says TCS's Pittsburgh office "occupies the 5th floor".
- Langan's "about 500 parking spaces" does not fit the visible garage. Treat it as unverified.

## 3. Materials (imagery and publications)

BCJ: "patterned brick, terracotta, and aluminum", drawing on Hornbostel's buff brick. OSM `building:colour` = #eecfaf.

- **MAT_Terracotta** (massing body colour, (0.78, 0.66, 0.48)): buff terracotta / brick panels in a **staggered checkerboard** with
  dark window units. This is BCJ's "series of modules across the facade". It is on most of L2–L4 on the E, W, S and N faces.
- **MAT_DarkBrick** (0.16, 0.15, 0.15): the charcoal / dark-grey body behind the modules, the vertical recesses between modules,
  and the low north block.
- **MAT_Glass**: the set-back L5 storey (continuous dark glazing under the canopy overhang), the L1 storefront along Forbes and
  the west plaza, and the SE corner stack.
- **MAT_MetalPanel**: light aluminium on the canopy fascia, the roof frame / screen, the entrance canopy and rooftop units.
- **MAT_RoofMembrane**: white membrane on all roofs. The canopy roof in the top-down view has a thin brown seam pattern
  (expansion joints / paver strips). It does not need modelling.

## 4. Elevation by elevation

Coordinates are world XY of the face's bottom edge, start → end. Headings are outward normals (0 = N, 90 = E).

### 4.1 Forbes Ave / south (`M_Body_L1_L4`, `M_Top_Canopy`)
- **Main face**, heading 180: (−146.77, −43.85) → (−132.13, −43.85), 14.6 m. Brick / terracotta L1–L4 rise to 18.05.
  - The Forbes terrace at 18.05 sits in front of the canopy. It is 1.8 m deep at the west end and 7.2 m at the east, with a guardrail (not modelled).
  - The ground floor is storefront glass at sidewalk level.
- **SE corner stack**, from imagery: a full-height glazed stack at the SE corner with **projecting balcony slabs** on each floor
  and a dark-grey panel strip. The facade agent should model it on the south face u ≈ last 5 m and around the corner on the
  SE-notch face. The rest of the south face is the buff checkerboard.
- **SE notch**: the body steps back to x ≈ −132.4 between y −43.85 and −36.4, then out to the east face. The faces are
  (−132.13, −43.85) → (−132.43, −36.58), heading 92, and (−132.43, −36.58) → (−127.79, −36.38), heading 182.
  The notch is filled with large trees on the hollow slope.
- **Canopy** (`M_Top_Canopy`, roof 23.22) **overhangs the L5 storey**.
  - Its south edge is slanted, from (−147.73, −41.97) to (−132.63, −36.16), so the overhang is deepest at the SW.
  - From imagery, the fascia is a thin light-aluminium band about 0.8–1.0 m deep (23.22 down to about 22.3).
  - The L5 glass under it is set back. The lidar cannot see under the canopy. The facade pass should inset the L5 glass about
    1.5–3 m from the canopy edge on the S and SW (imagery), keeping the canopy outline as modelled.

### 4.2 SW diagonal and west plaza (`M_Body_L1_L4`, `M_Top_West`, `M_EntryCanopy_SW`)
- **SW diagonal L1–L4 face**, heading about 257: (−146.77, −43.85) → (−150.14, −29.16).
  The canopy edge above it is about 1 m further out: (−147.73, −41.97) → (−150.21, −31.47).
- **West top-storey strip** (`M_Top_West`, roof 22.35): it is the westernmost 7 m of the roof, from (−157.1, −29.45) to (−158.89, 13.06).
  - Its south face is (−157.10, −29.45) → (−150.31, −29.17), heading 182, and stands above the entrance canopy.
  - The roof is about 0.9 m lower than the main canopy. There is a parapet / fascia at 22.85 on its west edge.
- **Entrance canopy** (`M_EntryCanopy_SW`, slab 9.55–10.00): over the plaza at the SW corner, x −164.3 … −156.6, y −33 … −24.4.
  Imagery shows a flat cantilevered metal canopy with one slender column. Under it is the two-storey glass
  **"collaboration porch"** / main entry facing the plaza and Forbes. The ground under it is the Forbes plaza (about 2.3).
- **West module strip** (part of `M_Body_L1_L4`, roof 18.05): it projects about 4 m west of the top storey.
  - Its faces are (−163.13, −24.65) → (−161.75, −14.10), leaning out about 10°, then (−161.75, −14.10) → (−162.62, 6.65), heading 268.
  - South end y ≈ −24.6, north end y ≈ 6.7.
  - From imagery: L2–L4 is the buff checkerboard with a dark glazed L1 below. The roof at 18.05 is a plain roof, not a terrace.
- **West face north of the strip**: u −158.2, from (−158.62, 6.81) to (−158.89, 13.06), dark brick / glass. From there the
  NW notch steps in to (−154.49, 13.24), and the north face starts at (−154.65, 17.14).

### 4.3 East / Junction Hollow (`M_Body_L1_L4` east face, `M_Top_Canopy`, `M_RoofFrame_E`)
- **East face**, heading 92: (−127.79, −36.38) → (−130.07, 18.17), 54.6 m. It is straight on grid A.
  - Grade runs from about −3.5 (north) to −9 (south, the hollow), so the face shows up to 27 m.
  - A shallow recess (about 1 m) sits at u −130.3 between y ≈ −2 and +4 (lidar v 4–10). It is a facade detail, not modelled.
- **From imagery**: the lower level and L1 are a dark base (glass / dark brick). L2–L4 are a long buff checkerboard band.
  The L5 glass is set back about 2.3 m (lidar: canopy edge at u −131.5 against the body at −129.2), and the
  canopy fascia runs above it.
- The **canopy east edge** is (−130.99, −15.0) → (−131.65, 0.79) → north to the frame at (−132.37, 18.07). South of y −15
  it angles in to (−132.63, −36.16), so the L4 roof at 18.05 forms a terrace about 2.5 → 4.8 m wide there.

### 4.4 North / Filmore St (`M_LowBlock_North`, `M_Body_L1_L4` north face, `M_RoofFrame_N`)
- **Low block** (`M_LowBlock_North`, roof 6.45, parapet about 0.65 m to 7.12): it runs from x −159.45 to −130.87.
  - Its north face is (−159.45, 26.45) → (−130.87, 27.64), heading 2.
  - From imagery it is two storeys of dark masonry / metal with a **garage door and loading / service doors** on the north face.
  - A pedestrian stair down to Filmore St is at the NW corner. The lidar shows a roughly 3 m wall / stair element at x −159, y 28–33 (not modelled).
- **Main north face**, heading 2: (−154.65, 17.14) → (−130.07, 18.17), rising from the low-block roof (6.45) to the frame (23.30).
  - From imagery: a buff checkerboard box on L3–L4, the L5 storey, and the light-grey roof screen / frame band on top.
- **NW notch**: x −159 … −154.5, y 13 … 17. Here the low block's roof (6.45) runs in to the body's west face.

## 5. Roof

- `M_Top_Canopy` (23.22): the high white roof plane over the south two-thirds. Its outline is section 4's lines plus the
  north edge (−151.53, −0.05) → (−131.65, 0.79).
- `M_Top_North` (22.10): the north mech roof, ringed by `M_RoofFrame_N` (23.30, 1.5–3.9 m wide on the north) and
  `M_RoofFrame_E` (23.30, 2 m wide on the east). The frame is the continuation of the canopy edge / mech screen. From the
  north it reads as one continuous light band at canopy height.
- `M_Roof_ChillerWell` (floor 21.00): x −148.1 … −139.0, y 0.1 … 8.1. It holds two air-cooled chillers,
  `M_RoofMech_Chiller1/2` (23.85, each about 3.5 × 4.5 m, fan grilles on top).
- `M_Roof_EastMech` (22.70): a raised pad / ductwork east of the well. `M_RoofFrame_Mid` (23.30): a screen / beam strip across
  the north roof at y ≈ 8–10.
- `M_Roof_NWLightwell` (19.5): an opening in the north roof, x −152 … −146.5, y 9.7 … 13.6. The lidar is mixed between 18.0
  and 21.6 (stair / skylight / terrace?). Treat it as uncertain.
- `M_RoofMech_AHU_S` (24.40): a unit about 5 × 4.5 m on the canopy / west-strip seam at x −151.5 … −146.5, y −17 … −12.5.
- Parapets are not modelled: 22.85 on the west strip and 7.12 on the low block.

## 6. Verification (verify_against_lidar.py, final)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | **0.04 m** | ≤ 0.15 ✔ |
| roof_residual_p95_abs | **0.33 m** | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | **0** | 0 ✔ |
| iou_lidar_tolerant | 0.860 (0.996 on building cells, see below) | ≥ 0.97 |
| iou_lidar / iou_osm | 0.791 / 0.927 | |

**The 371 lidar-only cells are not building.** I checked each one against the raw REF_lidar points:

| Type of lidar-only cell | Cells |
|---|---|
| Vegetation: point z standard deviation > 0.3 m in the cell. These are the big trees on the Junction Hollow slope along the whole east face and in the SE notch (crowns 12–14 m), and trees / hedges NW and W | 270 |
| Forbes Ave bridge deck and sidewalk over Junction Hollow. The DEM is the hollow floor at −3 … −10, so the deck at 2–3 reads as a "structure" | 40 |
| Low site objects < 4 m above DEM: the west lot edge, the NW stair / wall north of the low block, the hollow-side fence | 27 |
| DSM-only cells with no points (edge smear) | 24 |
| Remaining: sidewalk / bridge cells at y −45 … −49 and three tree cells | 10 |

- Counting only the remaining 10 cells as misses, the tolerant IoU is **0.996**.
- No cell with points at roof height (> 15 m) lies more than 1 m outside the model, except tree crowns at x −127 … −123 and the
  DSM edge smear at the SW canopy corner.
- The model's top surface matches the lidar max over the footprint: 24.40 against 24.43.
- The target of 0.97 cannot be reached without modelling trees and the bridge, so the massing was not inflated to chase it.

## 7. Sources

- Bohlin Cywinski Jackson project page (88,000 SF, 2020; patterned brick, terracotta, aluminum; urban plaza; two-storey
  collaboration porch; underground parking and services built into the hillside):
  https://www.bcj.com/projects/academic/carnegie-mellon-university-tcs-hall/
- BCJ design commentary (facade modules respond to the floor plan; Hornbostel buff brick reference):
  https://www.bcj.com/news/design-vault-highlights-tcs-hall-at-carnegie-mellon-university/
- CMU CDFD (90,000 sq ft, completed 2020, 4665 Forbes Ave, LEED Gold, ground-floor parking garage, two-storey lobby,
  courtyard and rain garden, TCS on the 5th floor): https://www.cmu.edu/cdfd/buildings/tcs/index.html
- SCS news 2018 (design reveal; site between 4615 Forbes and Junction Hollow; collaboration porch, drone highbay, robot yard):
  https://www.cs.cmu.edu/news/2018/architect-reveals-design-tcs-hall
- Langan ("6-story building", about 90,000 SF): https://www.langan.com/portfolio/carnegie-mellon-university-tcs-hall
- Imagery: Google Maps 3D obliques from headings 0, 45, 135, 180, 270, 315 and top-down, used for visual survey only and not saved.
- Elevations come from USGS 3DEP PA_17County_D24 (Apr–May 2024, QL1) points, not the DSM.

## 8. Uncertain or not modelled

- Floor levels other than 18.05 are inferred (section 2). The lower-level / garage floor height is unknown.
- The L5 setback under the canopy is hidden from the lidar. The massing puts the L5 walls on the canopy outline.
  The facade pass must cut the setback (imagery: about 2–3 m on S / E / SW, about 1 m W).
- The canopy's thickness and fascia depth come from imagery (about 1 m).
- Not modelled:
  - the NW light-well contents
  - the 1 m east-face recess
  - the parapets
  - the Forbes terrace guardrail
  - the SE balcony slabs
  - the entrance-canopy column
  - the NW stair / wall to Filmore St
- The checkerboard module size has not been measured yet; it needs Street View on Forbes and the west plaza. From the obliques,
  panels are about 1.2–1.6 m wide and one storey of window per panel row, staggered by one panel between rows.
  On the east face there are about 3 rows (L2–L4).

## 9. Regenerating

`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/tcs_hall.blend --python blender/reference/tcs_hall/src/massing.py`

- It clears and rebuilds `TCS_HALL_MASSING`, runs `verify_against_lidar.py` and prints `VERIFY {...}`, then saves the .blend.
- All measured lines are named constants at the top of `massing.py`: `U_*` / `V_*` are grid-A lines, `CAN_*` / `DIAG_*` are the slanted edges.
- Each object stores its `z_base` / `z_top` as custom properties.
- An optional `src/mech.json` (list of `[name, [x0, x1, y0, y1], top, base]`) adds more rooftop boxes.

## 10. Facades (pass 2: facades + roofs)

Source: `src/facades.py`. Re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/tcs_hall.blend --python blender/reference/tcs_hall/src/facades.py`.
On each run it re-execs `massing.py` (fresh massing, no save), applies the massing edits below, clears and rebuilds
the facade collections, prints `TRIS` / `VERIFY` and saves. Do not run `massing.py` alone after this: it would
drop the edits. Re-run `facades.py`.

Child collections of `TCS_HALL`:

| Collection | Objects |
|---|---|
| `TCS_HALL_MASSING` | 16 (adds `M_Top_L5`) |
| `TCS_HALL_FACADE_SOUTH` | 7 |
| `TCS_HALL_FACADE_EAST` | 10 |
| `TCS_HALL_FACADE_WEST` | 19 |
| `TCS_HALL_FACADE_NORTH` | 9 |
| `TCS_HALL_ROOF` | 25 |
| `TCS_HALL_SIGNS` | 1 |

**9,594 triangles** after modifiers (budget 60k).

### What imagery changed against section 3
Sources: Street View, Nov 2024. Panos at 4648 Forbes (h 0 and h 20), 4650 Forbes on the bridge (h 320),
4621 Forbes (h 60) and 4634 Filmore St (h 180).
- **Forbes is not buff checkerboard.** West to east it has:
  - a dark-framed **glass box** (curtain wall, L2–L4) over a **recessed storefront** behind round concrete columns, with a dark soffit band;
  - a **grey stone-tile pier** carrying the "Carnegie Mellon University / TCS HALL" sign just above the soffit;
  - a glass stack at the SE corner.
- **East face**: **white / very light panels**, not buff. Narrow dark-framed windows (with dark head and sill panels)
  are staggered half a bay per floor (the "checkerboard"). Glass bays carry floor slabs and rails. A glazed base sits behind
  white piers. The set-back L5 glass sits under the white canopy.
- **North face**: **buff brick** with staggered punched windows, dark-brick piers at the NE and NW ends (with a full-height
  glass slot at the NW), and a corrugated light/dark **roof screen** under a white cap on the 23.30 frame. Low block:
  dark brick with an open garage (centre), a louvre (west), a long ribbon window over the garage, a 4-bay window (east)
  and a dark metal panel (NW).
- **West**: the module strip is a white-framed box with a regular grid of deep slot windows over dark glass L1.
  Dark-brick piers have glass slots. The top-storey west strip is a dark glass box with a dark fascia. The flat entrance canopy has one column.

### Levels and modules used
- Floors: L1 2.2, L2 6.2, L3 10.1, L4 14.1, L5 18.05 (section 2). Parapet / coping on the 18.05 roofs: **18.45**.
  Low-block parapet 7.12 (lidar). West top-storey fascia 22.85 (lidar). Canopy slab 22.30–23.22.
- Punched windows (east, notch, porch strip): 1.0 × 3.1 m openings, sill at floor + 0.35, 2.9 m bay, staggered half a bay
  per floor. Each window is glass 2.4 m tall with 0.35 m dark panels above and below.
  North: 1.45 × 3.1 m, bay 3.0. West strip: 0.85 × 3.0 m slots, regular grid at about 1.9 m.
- Curtain walls: dark mullions (0.07 × 0.15 m) at about 1.2–1.5 m, transoms at 8.4 / 12.3 / 16.3, dark spandrel bands ±0.25 m
  at the L3 / L4 floor lines, and a 0.15–0.18 m frame border.
- Recessed storefront: 2.0 m deep, 2.2–5.7. It runs along Forbes (u 0–14.2) and the south 10.5 m of the SW diagonal.
  Soffit band 5.7–6.45. Columns r 0.33 at Forbes u 1.6 / 7.2 / 13.2 and on the diagonal at u L−4.2.
- Forbes u (from the SW corner (−146.77, −43.85)): glass box 0–8.8, grey pier 8.8–12.3, glass stack 12.3–14.64.
- East face u (from (−127.79, −36.38)): glass bays at u 8.6–13.6 (imagery) and 34.4–40.4 (the lidar 1 m recess, y −2 … +4).

### Massing objects changed (names kept)
- `M_Body_L1_L4`: every side face moved in by D = 0.30. The skins' outer faces sit on the old lidar line.
  L1 (2.2–5.7) was boolean-cut 2.0 m deep for the recessed storefront. The side material is now dark brick (hidden).
- `M_LowBlock_North`: N, W and E faces moved in by 0.30.
- `M_Top_Canopy`: now the **canopy slab** 22.30–23.22 on the unchanged lidar outline, white metal fascia and soffit.
- **`M_Top_L5` (new)**: the set-back L5 glass storey, 18.05–22.29. It is the canopy ring inset by SW 2.0, S 2.5,
  SE 1.6 and E 1.0 m. The W and N edges are internal (0).
- `M_EntryCanopy_SW` sides are white metal. `M_Top_North` sides are light glass.

### Elements
- Signs: `SIGN_1` (text "Carnegie Mellon University / TCS HALL") is on the Forbes grey pier at z 6.75–7.55.
- Doors at sill grade: a pair on Forbes in the recess (u 4.1–5.9, at 2.2), on the SW diagonal (u 1.4–3.2), at the porch on the plaza
  (`W_Porch_S` u 2.6–4.4, `W_Porch_W` u 1.6–3.4, at 2.1). On the low block: the open garage (7 m × 3.9 m, at drive grade)
  with bollards, plus service doors on the W and E.
- Terraces: glass rails at 18.05 behind the parapet on Forbes, the SW diagonal, the SE notch and the whole east face.
  The SE-notch glass stack and the east glass bays have concrete floor slabs (0.6–0.8 m) with rails.
- Roof: corrugated screen on the north / NW / E frame faces, with a white cap 22.85–23.30. There are 6 fan decks on each chiller
  (one shared `FM_ChillerFan` mesh), an AHU louvre face, white canopy lip on the outer canopy edges, and L5 / north-L5 / west-box mullions.
- Reuse: punched windows are 20 Array objects on shared `FM_Win_*` module data. The fans are linked duplicates.

### Materials
| Material | Use |
|---|---|
| `MAT_Glass` | dark glass: punched windows, L1 storefronts, the west top box, low-block ribbons |
| `MAT_GlassLight` | blue-green curtain walls: the SW glass box, SE stack, slots, porch, L5 |
| `MAT_SpandrelGlass` | opaque dark spandrels |
| `MAT_GlassRail` | alpha 0.3 |
| `MAT_WhitePanel` | east / west-strip panels |
| `MAT_BuffBrick` | north face |
| `MAT_DarkBrick` | piers and the low block |
| `MAT_GreyTile` | Forbes pier |
| `MAT_MullionDark` | frames, soffit band |
| `MAT_DarkPanel` | window head and sill panels |
| `MAT_WhiteMetal` | canopy and screen cap |
| `MAT_ScreenLight` / `MAT_ScreenDark` | the roof screen |

Also: `MAT_Concrete`, `MAT_Louvre`, `MAT_Void`, `MAT_SignLetters`.

### Verification (after facades)
| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.04 | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.33 | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| iou_lidar_tolerant | 0.872 | ≥ 0.97 (massing 0.860, no regression; misses are trees / bridge, section 6) |

model_max_z is 24.40 against a DSM max of 24.43.

Street-level comparisons: WORKBENCH cameras at the pano positions, eye 1.6 m above the walking surface:
- Forbes (−137.1, −55.9, 4.0) h 0
- SW (−147.7, −55.5, 3.4) h 20
- bridge (−118, −50, 4.2) h 318
- Filmore (−149.5, 42.8, −0.9) h 180
- west Forbes (−169.2, −55.3, 3.5) h 60

All of them show the same element order and proportions as the panos. The panos use a wider FOV, so only the composition was compared.

### Uncertain / open
- The south glass bay on the east face (u 8.6–13.6) is placed from a single oblique pano. Its exact position is ±3 m.
- The colour of the window head and sill panels, and the exact window bay (2.9 m) and stagger phase per face, are estimates from the panos.
- North face: L2 windows are placed above the low-block roof. The pano could not see below about 13 m, so L2 is unverified.
- The low-block E face (Junction Hollow side) has no imagery. Its ribbon window and door are guesses.
- The NW light-well contents (19.5) are still unmodelled. The canopy fascia is modelled as a straight 0.92 m slab plus a 0.25 m lip.
  The pano shows a thin upturned edge.
- The recessed-storefront floor is the cut face at 2.2. The sidewalk-to-floor step is not modelled.
