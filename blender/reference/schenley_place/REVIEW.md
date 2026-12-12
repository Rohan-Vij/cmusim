# Schenley Place: independent fidelity review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. Renders and the Chrome session held a `render-lock.mjs` slot (owner `schenley_place`).

Frame from NOTES.md: grid G, rotated +43.8° CCW about the world origin. `x = u cos − v sin`, `y = u sin + v cos`.
u runs NE (Ruskin Ave → First Baptist Church); v runs NW (ISB → Bayard St).
Model: `SCHENLEY_PLACE` in `blender/schenley_place.blend`, 105 mesh objects, 16,458 tris, 8 materials, 3 signs.
4420 Bayard St is a private office building, not CMU: the manifest needs `"cmu": false`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below).
- Lidar grids made from `src/_pts.npy` (max z per 1 m G cell) over the base roof and the tower roof.
- Read-only probes in `renders/review/`:
  - `probe.py` → `probe.txt`: object inventory with (u, v, z) extents, materials and custom props.
  - `walk.py` → `walk.txt`: builds `COLLIDER_SCHENLEY_PLACE` in memory with `kit/proxies.py` and walks the approaches
    in 0.1 m steps. It checks risers ≤ 0.35 m and horizontal blocks at 0.4 / 1.0 / 1.7 m. It also scans the SW and NW
    faces with horizontal rays, and fires rays at DEM + 0.05 m against all four faces to find a floating base.
  - `coplanar.py` → `coplanar.txt`: coplanar overlapping faces between objects or materials (z-fight candidates).
  - `signray.py`: what sits in front of and behind the three `SIGN_` panels.
- Headless WORKBENCH renders in `renders/review/` (made by `multi.py`): `top`, `obl000…obl315`, eye-level
  `sv_bayard`, `sv_bayard_w`, `sv_bayard_e`, `entrance`, `entrance_obl`, `ruskin_n`, `ruskin`, `garage`, `ruskin_s`,
  `ne_church` and `se_isb`, and aerials `air_nw`, `air_sw`, `air_roof` and `air_ne`.
- Google imagery, viewed only (nothing saved or traced):
  - Google 3D obliques from the NW (heading 136), SW (46), NE (226) and SE (316), about 95 m up.
  - Street View on Bayard St across from the entrance (4199 Bigelow Blvd pano, Sep 2023).
  - Street View on the Bayard St sidewalk in front of the entrance (4401 Bayard St, Nov 2024).
  - Street View on Ruskin Ave (199 Ruskin Ave, Aug 2021) looking NE at the base end, the stair slot and the tower.
  - Street View on Ruskin Ave (167 Ruskin Ave, Aug 2021) looking at the garage end.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.03 m, p95 0.21 m, bias +0.03, 0 model-only cells. Model top 49.62 against a DSM max of 49.63. The four walls hold to ±0.15 m on the lidar edges. The IoU gate miss is street trees and the ISB (NOTES "Lidar check"). |
| Massing | 5 | The 7-storey tower and 3-storey Bayard base match Google 3D from all four sides. The C-shaped penthouse matches the lidar grid within a cell everywhere: legs 49.0, centre block 48.9 with the vent at 49.6, north band 47.8, the 49.0 screen line at v 659.4–660, the 49.3 exhaust units on the leg ends, and the ducts at 48.6. |
| NW facade (Bayard St) | 4 | Matches both Bayard panos well. Floors 2–3 have 4 windows per side, with three tall glazed strips in the centre. The ground floor has 4 wide 3-light windows per side, the recessed storefront and "SCHENLEY PLACE" on the band. The two pylons carry "4420" stacked vertically, as in the panos. Tower NW: 5 + 3 strips + 5. Minus one: the centre bay is a slightly proud pavilion with a raised parapet (lidar +0.4 m) and the model's parapet is level (defect 5), and the tower lacks its string course (defect 1). |
| SW facade (Ruskin Ave) | 3 | The tower module (9 columns), the base end with two wide windows per floor, the glazed stair slot at the junction and the two garage doors plus the service door are all right in kind and position. **Wrong:** the louvre at the S corner does not exist (defect 2). The string course is missing (defect 1). The stair slot is too narrow, the floor-1 windows too short, the garage bays too shallow, and the service door the wrong colour (defects 6–8). |
| SE / NE facades | 4 | SE: 12 columns, the same as the SE oblique (12–13). NE: 9 columns, consistent with the NE oblique. Both lack the string course (defect 1). The NE base/tower junction has a glazed stair slot in Google 3D that the model lacks (defect 6). |
| Roofs / rooftop | 4 | Penthouse, louvre slats, caps and the white tower deck are good. Minus one: the base roof shows about 14 round-top condensing units in two rows in Google 3D, against 6 boxes and a bar in the model (defect 9). The Bayard parapet is 30.35 all along, but the lidar shows 30.0 at the sides (defect 5). |
| Ground contact | 5 | `walk.py` horizontal rays at DEM + 0.05 m found **0 gaps** along all four faces. The walls run 0.3–1.0 m below grade everywhere: SW wall from 12.80 against DEM 13.5–16.0; SE wall from 12.70 against 13.3–13.8; NE wall from 13.70 against 14.25–16.4; Bayard wall from 15.50 against 16.0–16.3. No floating or buried door in any eye-level render. |
| Entrances & street | 4 | Collider walks all pass. Bayard St on the door axis and ±2.5 m off it: sidewalk 15.97 → apron → recess floor 16.35, max step 0.06 m. They stop at the storefront glass (v 676.90), never in a wall. Diagonal approaches from the NE and the W pass between the pylons (max step 0.12 m). The two garage doors (sills 13.64 / 13.72) and the service door (13.85) are flush with the Ruskin drive (max step ≤ 0.006 m) and stop the walker at the door leaf. Minus one: the garage bays are recessed about 1 m in reality, not 0.3 m (defect 8). |
| Model quality (web) | 4 | 16,458 / 60k tris. `SHADOW` 576 / 3000, `COLLIDER` 10,901 / 16k. 8 shared material names; `MAT_Glass` and `MAT_SpandrelGlass` are named correctly. No backface holes in any render. Minus one for coplanar faces: the window sill tops lie on the reveal floors (about 200 face pairs, brick against stone), plus a frame/jamb pair on the SW tower (defect 4). |
| Signage | 5 | `SIGN_1` "SCHENLEY PLACE" sits on the band over the recess (19.95–20.55). It is 3 cm proud and fills its wall opening (`signray.py`). `SIGN_2` / `SIGN_3` carry "4\n4\n2\n0" on the street faces of the pylons, matching the stacked digits in both Bayard panos. All are ≤ 12-tri boxes with `cm_collide = 0`. |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.8587 | gate ≥ 0.95 ✘, target ≥ 0.97 ✘ (street trees and the ISB; building-only 0.985 per NOTES `src/iou_audit.py`) |
| iou_lidar / iou_osm | 0.8189 / 0.8692 | |
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.21 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 352 | trees on Ruskin Ave / Bayard St / church gap, and the ISB (NOTES) |
| model_max_z / DSM max | 49.62 / 49.63 | ✔ |

Worst cells:
- (−665, 260) and (−669, 260): model 45.45 / 47.37 against lidar 47.3 / 48.6. These are edge cells of `M_PH_Unit2` /
  `M_PH_C` at u ≈ −303.
- (−677, 268), (−681, 265), (−678, 267), (−676, 269): the v 654.9 edge of the centre block.
- (−687, 277), (−685, 277), (−688, 273) …: the base-roof cells at u −305…−302, v 673–676, model 28.80 against lidar
  29.8–29.9. These are the gaps between `M_BaseUnit_*`, which the lidar sees as one continuous block (defect 9).

All are 1 m edge-sampling effects. None needs a massing change.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The tower lacks its light string course under the top-floor windows, on all four faces.**
- **Where:** tower faces `F_SE_Wall`, `F_SW_Tower_Wall`, `F_NE_Tower_Wall`, `F_NW_Tower_Wall`, between the floor-6 heads
  (40.20) and the floor-7 sills (42.25). `F_Bands` has only the floor-2 band (20.95–21.40), the base cornice and the tower
  cornice/frieze (44.50–45.45).
- **Evidence:**
  - All four Google 3D obliques show one light cast-stone band across each tower face directly under the
    top-floor windows. The SE oblique also shows a light panel under each top-floor window.
  - Both Bayard St panos show the band across the tower's NW face, interrupted by the three glazed strips.
- **Fix:** in `facades.py`:
  - Add `ring_band(rb, TOWER, True, 0.08, 41.85, 42.25, CAST)`, or merge it with the floor-7 sills so they read as one
    sill course.
  - On the NW tower face, break it at the three glazed strips (u −305.15 + {−2.90, 0, +2.90} ± 0.65), because the strips run
    continuously over floors 4–7.
  - Make sure the floor-7 sills (z 42.11–42.25) don't end up coplanar with the band top (see defect 4).

**2. The louvre at the S corner of the Ruskin face does not exist.**
- **Where:**
  - The `LOUV` hole in `F_SW_Tower_Wall` and its `MAT_MetalPanelDark` panel in `F_SW_GarageDoors`, at u −325.45, v ≈ 631.6–633.8,
    z 14.30–16.10, world about (−673.0, 231.1). The SW scan hits it at v 632.0–633.5.
  - The 11 slats in `F_SW_GarageDetail`.
  - `LOUV` in `facades.py`, and the "Louvre (not a door)" row of the NOTES "Entrances" table, marked EST.
- **Evidence:** the 167 Ruskin Ave pano (Aug 2021) looks straight at the garage end. Between the SE garage bay and the S
  corner there is only plain brick with a small sign plate at about 1.5 m, and no louvre. The left edge of the same pano
  shows small low grilles NW of the service door, and nothing louvre-sized.
- **Fix:**
  - Drop `LOUV` (the hole, the panel and the slats) so the brick runs through.
  - Optionally add a ≤ 12-tri plaque box at v ≈ 633, z ≈ 14.9–15.4, 0.4 × 0.5 m, with `text` "(garage sign, illegible)".
  - Delete the louvre row from NOTES.

**3. `hero.mjs verify` fails the IoU gate. Export needs the waiver, and the manifest needs `cmu: false`.**
- **Where:** `node scripts/hero.mjs verify schenley_place` exits 2 (`iou_lidar_tolerant 0.8587`).
- **Fix:**
  - Run export/pack/manifest with `--accept-iou`. Suggested text: "352 lidar-only cells are street trees on Ruskin Ave /
    Bayard St, trees in the church gap and the ISB wall (src/iou_audit.py); building-only tolerant IoU 0.985, 0 model-only
    cells, roof median 0.03 m".
  - Make sure `data/heroes/schenley_place.json` has `"cmu": false`.

### LOW

**4. Coplanar faces (z-fight).**
- **Where (`coplanar.txt`):**
  - **Window sill tops on the reveal floors:** every `F_*_Sills` top face is coplanar with the reveal floor of its opening in
    the wall object. Counts: `F_SE_Sills` / `F_SE_Wall` 49, `F_NE_Tower_*` 49, `F_SW_Tower_*` 46, `F_NW_Base_*` 13,
    `F_NW_Tower_*` 9, and the base / notch / corner faces 1–6 each. Examples: (−667.47, 233.92, 17.30) and
    (−684.30, 242.83, 17.30). On the tower this is stone sill against brick reveal, so it flickers when seen from above.
  - **Frame on jamb:** `F_SW_Tower_Frames` lies on a jamb face of `F_SW_Tower_Wall` (normal −v) at (−680.22, 238.80, 22.50)
    and (−680.22, 238.80, 26.65): the SW column at v ≈ 642.7.
  - **Overlapping parapets:** `M_Base_ParapetCornerW` overlaps `M_Base_ParapetSW`, and `CornerE` overlaps `NE`, with
    coplanar tops and bottoms at (−701.87, 262.49) and (−673.25, 289.93), z 28.80 / 30.02. Same material, so this is not
    visible.
- **Fix:**
  - Lift the sill top faces 5 mm above the reveal floor, or don't emit the reveal-floor quad where a sill covers it.
  - Offset that frame face 5 mm into the opening.
  - Optionally trim the corner parapets to u −325.30 / −284.70 so they don't overlap the side parapets.

**5. The Bayard centre pavilion and its raised parapet are not modelled.**
- **Where:** `M_Base_ParapetNW` (u −323.5..−286.8, top **30.35** all along). The base cornice in `F_Bands` and the ledge
  over the strips (`F_NW_Base_Wall` proud verts at u −309.95 / −300.35, z 28.25–28.55).
- **Evidence:**
  - Lidar max z in the parapet rows (v 677–678): **30.0** over u −324..−312 and −299..−286, and **30.4** over
    u −311..−300.
  - The Nov 2024 pano shows the centre bay (the three strips) framed by vertical shadow lines, so it is slightly proud,
    and its parapet steps up above the side parapets.
- **Fix:**
  - Set the parapet top to 30.02 outside u −310.7..−299.6, and to 30.40 inside.
  - Optionally bring the centre bay wall 0.10–0.15 m proud of v 678.60 from grade to the parapet, with the cornice
    returning round it.
  - The entrance recess and pylons stay as they are.

**6. The stair slot on Ruskin is too narrow, and its twin on the NE face is missing.**
- **Where:**
  - `SLOT = (0.25, 2.35, 21.45, 31.20)` in `facades.py`: a 2.1 m slot on `F_SW_Tower_*` at v ≈ 661.2–663.3, world
    about (−693.4, 252.3).
  - The NE face at the same v, u −284.2, world about (−663.4, 281.3), has no slot.
- **Evidence:**
  - The 199 Ruskin Ave pano shows the slot about 1.7× the width of a tower window, roughly 2.8 m, with 3–4 pane
    columns, over floors 2–3 up to the base cornice.
  - The Google 3D NE oblique (heading 226) shows a matching glazed slot at the NE base/tower junction.
- **Fix:**
  - Widen the SW slot to about 2.8 m (v 660.6..663.4) with 3 pane columns.
  - Mirror it on `F_NE_Tower_Wall` (same v and z, glass 0.15 m back).
  - Mark the NE one EST in NOTES.

**7. The tower's floor-1 windows on Ruskin are too short.**
- **Where:** `tower_floor_win` floor 0 on `F_SW_Tower_*`, the 5 NW columns at v 645.65..658.65, z 17.30–19.40.
- **Evidence:** in the 199 Ruskin Ave pano the floor-1 windows are about 1.6× as tall as the floor-2 windows and a bit
  wider. Their heads come close to the floor-2 band, and each has 2 × 3 panes.
- **Fix:** on the SW face give floor 1 about sill 17.0, head 20.3, with one transom. Leave the hidden NE and SE faces
  alone unless imagery confirms them.

**8. The garage end has shallow bays, the wrong door colour and grey guards.**
- **Where:** `GAR` doors in `F_SW_GarageDoors` (leaf 0.30 m behind the wall, 3.0 × 2.6 m), `F_SW_Bollards`, and the service
  door `SVC` (v ≈ 642.4–643.4).
- **Evidence (167 Ruskin Ave, Aug 2021):**
  - The two garage openings are brick-lined bays about 1 m deep, with a downlight in each soffit and the brown roll-up
    door at the back. The jamb fronts carry yellow steel corner guards.
  - The service door is a light grey steel door with a vision lite and a glazed transom, not a dark brown door.
- **Fix:**
  - Set the garage leaves 0.9–1.0 m back, with brick jamb and soffit returns. The walk tests will still pass, because the
    bay floor is the drive grade.
  - Make the service door `MAT_MetalPanel` with a small `MAT_Glass` lite.
  - Yellow guards would be a 9th material, so leave them grey and note it.

**9. The base-roof plant is under-counted.**
- **Where:** `M_BaseUnit_S1..N3` (6 boxes, u −309.3..−301.8) and `M_BasePipe` (u −310.5..−288.3, v 670.3–670.9, 30.35).
- **Evidence:**
  - Google 3D (headings 136, 46 and 226) shows about 14 round-top condensing units in two rows along the Bayard half
    of the base roof.
  - The lidar has a 1.5 m-high row at v 670–671 over u −313..−290 (read in the model as the "pipe") and a 1.1 m block at
    v 672–676, u −310..−301.
- **Fix (optional, visual only):**
  - Replace the bar with 7 units about 1.2 × 1.2 m at a 3.2 m pitch along v 670.3–671.5, u −313..−291.
  - Keep the six units (or make them 8), with tops 29.9–30.3.
  - This moves the worst base-roof cells and nothing else.

**10. The brick may be too pale (optional).**
- **Where:** `MAT_BuffBrick` (0.78, 0.66, 0.50).
- **Evidence:** in all the panos and the obliques, Schenley Place's brick reads as a warmer, deeper tan/ochre than the
  cream Hornbostel buff, and clearly darker than the cast-stone base. The model's two materials read close in WORKBENCH.
- **Fix:** optionally darken to about (0.70, 0.55, 0.38). The runtime shares materials by name *and* colour, so this
  produces a separate instance and doesn't change other heroes.

## Notes for the export pass

- Re-run `hero.mjs verify` (with the waiver) and `stats` after the fixes. Defects 1, 2, 6 and 7 add or remove a few
  hundred tris at most.
- Re-run `renders/review/walk.py` after defect 8. The garage walks should then stop at the leaf about 1 m inside the wall.
- Manifest: `"cmu": false`. Two viewpoints, both from Street View positions:
  - Bayard St across from the entrance at world (−702.6, 292.0), heading ≈ 136: the whole Bayard front, the pylons and the
    tower behind.
  - Ruskin Ave at (−700.2, 236.0), heading ≈ 46: the base end, the stair slot, the tower module and the garage end.
- Sources: the CBRE listing "Schenley Place 4420 Bayard Street" and elmhurstgroup.com/schenley-place (OSM `website`).
- Landscape hand-off (NOTES) is unchanged: Bayard St planter walls and the round planters at the entrance walk, the
  Ruskin planted strip with river-rock mulch, and the garage drive with its gravel bed.

## Fixes after review (export pass)

All changes are scripted in `src/facades.py`, which is re-runnable and re-execs `massing.py`. The previous script is kept as
`src/facades_preexport.py.bak`.

| # | Defect | Fix |
|---|---|---|
| 1 | No tower string course | `ring_band` 41.85-42.25, 0.08 proud, cast stone, on all four tower faces, broken by the three NW glazed strips (u -305.0 + {-2.90, 0, +2.90} +-0.65; the strips are centred on the tower face, not -305.15). It is the floor-7 sill course, so floor 7 has no separate sills and nothing sits on the band's top plane. |
| 2 | Invented louvre | Hole, panel and slats removed; the brick runs through. `SIGN_4` plate (0.5 x 0.5 m, 10 tris) at v ~633, z 14.9-15.4, text `(garage sign, illegible)`. Removed from the NOTES Entrances table. |
| 3 | IoU gate | `verify`, `export`, `pack` and `manifest` run with the waiver; manifest has `"cmu": false`. |
| 4 | Coplanar faces | Sills now start at the wall line (w 0), not 2 cm behind it, so their tops only meet the reveal floors along an edge. Corner parapets are trimmed to u -325.30 / -284.70. `renders/review/coplanar_after_fix.txt`: every sill/wall and parapet pair is gone. The remaining `F_SW_Tower_Frames` / `F_SW_Corner_Frames` vs wall rows are a probe artifact: the frame's side face is at v 677.64 and the jamb at v 677.70, 6 cm apart (checked by dumping the two faces). At world coordinates around 700 m, the probe's 1e-4 normal rounding shifts the plane offset by about that much, so it buckets them together. |
| 5 | Bayard centre bay | Parapet split into `M_Base_ParapetNW_W/C/E`: 30.02 / **30.40** over u -310.7..-299.6 / 30.02, with the coping lip stepping with it. The proud pavilion (0.10-0.15 m) is not modelled. |
| 6 | Stair slots | The Ruskin slot is widened to v 663.35..660.6 with 3 pane columns. The NE twin is added at the same v/z, glass 0.15 m back, and marked EST in NOTES. |
| 7 | Short Ruskin floor-1 windows | The 5 NW columns: sill 17.00, head 20.30, transoms 18.10 / 19.20 (2 x 3 panes). |
| 8 | Garage end | The bays are 0.95 m deep: the hole reveals run back to a notch in the new `M_TowerLow0` (ground..16.60), so the jambs, soffit and bay floor are brick. The leaves are 5 cm in front of the notch, with a soffit downlight in each. The service door is `MAT_MetalPanel` with a 0.2 x 0.7 m glass lite and a glazed transom to +2.75. The guards stay grey (a 9th material would break the budget). |
| 9 | Base-roof plant | Partly. The lidar contradicts "replace the bar with 7 units": the v 670.5-671.0 row is continuous at 30.0-30.4 from u -313 to -288.5 (`src/ascii_roof.py -316 -286 668 678.5 0.5 28.9`), with no 2 m gaps. So `M_BasePipe` stays one bar, lengthened from -310.5 to -313.0. The unit block shows a 4th column at u -300.6..-299.6, so there are now 2 rows x 4 units. A 7-unit row was tried first and moved the worst base-roof cells the wrong way. |
| 10 | Pale brick | `MAT_BuffBrick` set to (0.70, 0.55, 0.38). |

**After the fixes:**
- **Verify** (`--accept-iou`): roof median 0.03 m, p95 0.21 m, bias +0.03, `cells_model_only_beyond_1m` 0, model top 49.62 against a lidar max of 49.63, iou_lidar_tolerant 0.8587 (352 lidar-only cells, all trees and the ISB as before).
- **Stats:** 16,306 triangles, 8 materials, shadow 668, collider 11,144 (not collapsed), 4 signs.
- **Pack:** 526.2 kB, 8 primitives, 16,260 triangles, ok.

**Walk** (`renders/review/walk_after_fix.txt`):
- Main entrance as before: max step 0.06 m on the axis and 0.12 m on the diagonals, stops at the storefront.
- Both garage walks now enter the bay on the drive grade and stop at the leaf at u -324.9, about 0.9 m inside the wall line.
- Service door stops at the leaf. BASEGAPS 0.

**Check renders** (WORKBENCH, under the render lock): `renders/review/fix_garage.png`, `fix_tower_w.png`, `fix_ne_slot.png`,
`fix_bayard_roof.png`.
