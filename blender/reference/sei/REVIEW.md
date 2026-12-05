# Software Engineering Institute (`sei`, OSM way/44150733): independent fidelity review

Reviewer pass 3, 2026-12-04. I did not build this model and changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). The review
renders and the Chrome session each held a `render-lock.mjs` slot (`sei`), released afterwards.
Plan numbers are in grid G from NOTES.md (world rotated +5.70 deg, u east, v north; z = NAVD88 - 272); world (x, y)
is given where it matters for the sim. Model: `SEI` in `blender/sei.blend` (55 mesh objects, 12,542 tris,
16 materials), built by `src/massing.py` + `src/facades.py`.

**CMU status:** CMU (the SEI is CMU's FFRDC; the Dithridge Street Garage carries the CMU pylon). Default `cmu` is right.

Evidence used:
- `hero.mjs verify sei` and `hero.mjs stats sei`, re-run by me. The numbers match `hero/verify.json` and
  `hero/stats.json` exactly.
- The builder's `src/iou_cells.py regions`, re-run (337 lidar-only cells by its ring-only rule, 0 model-only), and my
  own raw-point queries on `ref.json` around the flagpole, the plaza and the east wing.
- A world-space audit of all 55 objects (`renders/review/_audit_objects.json`): G bounds, materials, `cm_collide`,
  `text`, tris, zero-area / smooth faces (none), non-manifold edges, lowest vertex against the DEM. A same-facing
  coplanar-overlap scan across objects and materials (`_audit_coplanar.json`, `_audit_coplanar_detail.json`), and a
  per-face dump of every glazing quad (`_faces.json`).
- WORKBENCH renders in `renders/review/`: `top`, 8 obliques `obl000`-`obl315` (camera looks toward that heading,
  95 m out, 75 m up), eye level `front`, `exedra`, `nw`, `west`, `passage`, `garsw`, `south`, `plaza`, `court`,
  `gare`, `flagview`, and `roof`. I also looked at the builder's `renders/facades/v1`-`v9`.
- Google imagery, viewed only and never saved:
  - satellite top-down at about 95-120 m;
  - 3D obliques from the N (heading 180), NE (225), W (90) and S (0), zoomed on each elevation;
  - Street View Dec 2024 on Fifth Ave in front of the NE corner (pano at 40.44685, -79.94967; headings 195 and 215,
    pitched up to the flag) and square-on to the Fifth Ave face (pano 40.44681, -79.95015, heading 174);
  - Street View Nov 2024, 252 S Dithridge St, square-on to the garage W face (heading 84) and toward the SW
    corner (heading 125).

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.03 m, p95 0.53, bias -0.02, **0 model-only cells**, model max 37.62 vs DSM 37.70. IoU 0.9412 misses the 0.95 gate; I re-ran the cell classification and every lidar-only cell is a tree, the neighbour way/543159676, street furniture or the plaza outside OSM (Lidar metrics). The waiver is justified. |
| Massing | 4 | Plan, NW chamfer, rounded NE corner, east wing, service court, bridge strip, garage deck halves and the stair / lift heads agree with the satellite and the 4 obliques. The drive-through arch under the S wing is real (W oblique). Off: an unmodelled ledge / frame on the wing's E face (defect 8). |
| N facade (Fifth Ave) | 4 | Matches the Dec 2024 pano square-on: 2 lights per bay, about 8 rows, wide pilasters every second line running down into the base, one slot window per bay just above the plinth, granite plinth. Off: the pilasters read dark / metallic (defect 2), the top two rows are a separate band (defect 5), plinth height (defect 6). |
| NE corner / Fifth Ave entrance | 4 | Faceted glass corner with blades rising past the roof, the precast exedra wall with the carved name, the broad steps, and the precast tower with its full-height glazed slot, mid balcony, top hood and doors at the top of the steps all match the pano at heading 195. |
| W facade + garage W (Dithridge) | 3 | SEI W face and arch passage are right, as is the garage's dark-panel curtain wall over a precast base with louvres over the lanes. **The garage has three lane openings, not two** (defect 1); the SW corner bay is wrong (defect 4); no granite plinth on the garage (defect 11). |
| E (court, plaza, garage E) / S | 4 | Court faces, E portal of the passage, glazed plaza entrance with surround and steps, pergola on the lidar beam lines, garage E dark screen, blank precast garage S face with the SE stair tower: consistent with the NE and S obliques. |
| Roofs | 3 | Penthouse, units, SW stair head, deck halves with the split wall, parapets, stall lines and light poles are there. The cooling-unit row is modelled as one box with 6 fans, but the satellite shows 6 separate N-S modules of 4 fans each (defect 7); green roof walkways / pipes unmodelled (defect 9). |
| Ground contact | 5 | Massing to z 6.86 (1.3-3.1 m under the DEM), skins buried, doors start at their landings (Fifth Ave 10.80, plaza 10.75), pergola columns 0.2 m into the DEM, pylon 0.15 m. Nothing floats; the passage floor is open to the terrain. |
| Model quality (web) | 4 | 12,542 / 60k tris, SHADOW 544 / 3,000, COLLIDER 8,050 / 16,000, `stats` ok, glass naming ok, no zero-area or smooth faces. **Lettering rule: compliant**: `SIGN_1..6` are 12-tri box panels with real `text`, `cm_collide = 0`, no modelled letters. Off: pilaster tops coplanar with the edge-band top (defect 10); 16 materials = 16 draws (defect 12). |

## Lidar metrics

`hero.mjs verify sei` (re-run 2026-12-04):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | <= 0.15, met |
| roof_residual_p95_abs | 0.53 m | <= 1.0, met |
| roof_bias_median | -0.02 m | |
| iou_lidar (raw) | 0.8652 | |
| iou_lidar_tolerant | 0.9412 | gate 0.95 **missed**, target 0.97 missed |
| iou_osm | 0.8352 | |
| cells lidar-only > 1 m | 273 | |
| cells model-only > 1 m | **0** | 0, met |
| model_max_z / dsm_max in footprint | 37.62 / 37.70 | |

Independent check of the IoU explanation (`iou_cells.py regions`, ring-only rule, 337 cells, so above the 273 the
facade pass leaves): 107 S of the garage (tree row, h p50 13.3), 92 NE plaza / exedra / flagpole / RAND gap, 85 E of
the garage (way/543159676 and Utica Way), 42 N of the Fifth Ave face (street trees, h p50 4.5), 8 W of the W faces,
3 in the service court. The 21 cells the script calls "inOSM" are 1 m outside the W wall line (h 2.6-5.3, street
furniture; one at world (-413, 121), h 14.8, a street-tree crown) and three at G(-343.1, 217.2), h 5.9-10.8, the
NE-corner blades just outside the ring. **No lidar-only cell is building that the model leaves out.** The worst roof
cells are a garage light pole / ramp at world (-387, 116) (lidar 29.55 vs 27.97), the split wall at world (-390, 103-105)
(+0.7 m) and penthouse-unit edges at world (-405, 151-152) and (-398, 162-163) (-0.7..-0.9 m): all half-cell edge or
thin-object effects. **The waiver text in NOTES.md is accurate; export should pass `--accept-iou` with it.**

## Flagpole check (for the main session's landscape flagpole object)

NOTES.md "Flagpole" is right; I re-measured it:
- Raw lidar: the two highest returns at world (-352.03, 193.82) z 28.28 and (-351.72, 193.96) z 28.27, mean
  **x -351.88, y 193.89**; flag returns trail E / NE of it (x -351.6..-350.3, z 21.2-26.8). DSM 1 m cells (-352, 194)
  25.6, (-351, 194) 24.1, a thin tall object. G(-330.9, 227.85), 0.5 m N of the Fifth Ave face line extended.
- Grade (bilinear DEM) **9.12**, so the pole is **about 19.2 m** tall above the sidewalk (top z 28.28).
- Street View Dec 2024 (heading 195, pitched up): a single tapered light-silver pole with a **US flag only** at the
  top; nothing else flies from it. The two slender posts behind it with blue brackets are the plaza pergola, not
  flagpoles. The base plinth is hidden behind pedestrians and the steps' end wall in the 2024 pano, so the builder's
  "knee-high square concrete plinth" is not contradicted but I could not confirm it.
- Nothing in the .blend models the pole or flag (correct). The nearest model geometry is the pergola column at
  G(-332.0, 225.8) and the end of the u -332 beam (z 15.35-15.85) at v 226.0: about 2.3 m from the pole axis, below
  the flag, so no clash.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The garage W face (S Dithridge St) has three lane openings; the model has two.**
- **Where:** `EXIT = (167.0 - 149.6, 167.0 - 146.0)` and `ENTR = (167.0 - 142.0, 167.0 - 137.8)` in `facades.py`
  (lines ~578-579), built into `F_SkinW` (`MAT_Void` openings), `D_Frames` (lintels, gate arms, louvre bars) and the
  louvre quads; `SIGN_6` "EXIT" over the N lane.
- **Evidence:** Street View Nov 2024, pano 252 S Dithridge (40.44595, -79.95044), heading 84, square-on: from N to S
  an **Exit** lane, an **Entrance** lane, the pylon, then a second **Entrance** lane, each with a louvre panel above
  and its word in raised letters on a light lintel band. Measured from the pano and anchored on the pylon (model
  143.3, pano about 143.6): lane centres about v 149.5, 145.6 and 141.5, each about 2.6 m wide, piers about 1.5 m
  (±1 m: pano position). The pylon stands in front of the pier between the middle and S lanes, right beside the S
  lane's N jamb.
- **Fix:** replace the two lanes with three: `EXIT` v 148.2-150.8, `ENTR1` v 144.3-146.9, `ENTR2` v 140.2-142.8
  (same lintel / gate arm / louvre recipe; keep the pylon at `PY_V = 143.30`, shift it to 143.4 if it clips the S
  jamb). Add lintel signs `SIGN_7` / `SIGN_8` with `text` "Entrance", and change `SIGN_6` to "Exit" (mixed case on
  the real lintels). About +150 tris.

**2. The curtain-wall pilasters are dark metallic silver; the real ones are light grey, close to the precast.**
- **Where:** `curtain()` in `facades.py` (lines ~470-474): every pilaster `e.box(sk, ..., SILVER)` on all
  curtain-wall faces (`F_SkinN/S/E/W`, 0.45 m and 0.30 m wide, z 14.9 / 17.3 to 32.35 or 30.45), and the NE blade
  frames (lines ~551-552). `MAT_MullionSilver` is (0.62, 0.64, 0.66), metallic 0.7.
- **Evidence:** Street View Dec 2024 square-on to the Fifth Ave face: the pilasters are matte light grey-buff, a
  shade cooler than the precast base, clearly lighter than the glass, and read the same on every bay. In the review
  renders (`front`, `west`, `nw`, `obl180`) they read dark grey and flip between light and dark from bay to bay with
  the view angle; at runtime the metallic 0.7 will do the same against the sky / environment.
- **Fix:** build the pilasters and blade frames with `MAT_Concrete` (or another light, low-metal shared material
  already in the model) and keep `MAT_MullionSilver` for the thin row / centre mullions in `D_Frames`. No tri
  change, and no new material.

### LOW

**3. Pergola posts carry blue brackets (optional).** Street View Dec 2024 (heading 195): the pergola posts by the
flagpole are slender light posts with blue-painted connection pieces at two heights. There is no shared blue steel
material, so leave `P_PergolaColumns` silver unless one is added. Noted mainly so nobody mistakes these posts for
extra flagpoles.

**4. Garage SW corner: a blue-glass bay and a narrower pier, not a 4.75 m solid pier.**
- **Where:** `s_pier = 167.0 - 137.30` (line ~581): `gW.piece(SKIN["W"], s_pier, gW.L, ...)` solid precast for
  v 132.55-137.3, full height to 30.38.
- **Evidence:** Street View Nov 2024, same pano, heading 125: above the S entrance the last curtain-wall bay before
  the corner is **blue reflective glass** (not dark panel) from the base top to the coping, and the solid precast
  return at the corner is narrow (about 2-2.5 m by the W oblique, where the solid strip is about 20 px of the 35 m
  face). Likely a glazed stair.
- **Fix:** move `s_pier` to about v 135.0 (167.0 - 135.0), and give the bay v 135.0-137.3 `MAT_GlassReflective` in
  place of `MAT_DarkPanel` (a separate `e.quad(GLZ["W"], ...)` over that span). Low confidence on the exact width.

**5. The top two curtain-wall rows are a distinct band.**
- **Where:** every glass face (`F_GlassN/S/E/W`, `D_Frames` rows), z about 27.9-31.5.
- **Evidence:** Street View Dec 2024 square-on: over the lower rows (2 wide lights per bay), a heavier transom about
  two rows below the top, and above it a band with narrower lights (about 4 per bay); it may also lean, as NOTES
  suspects.
- **Fix:** in `curtain()`, add a 0.15 m-tall transom at `zt - 2 * rh` and double the centre mullions above it
  (`lights * 2` from that row up). About +400 tris.

**6. Fifth Ave granite plinth looks too low.**
- **Where:** `plinth=e.gmax(0, e.L) + 1.2` on the Fifth Ave and chamfer faces (`facades.py` lines ~556, 560).
- **Evidence:** the square-on Dec 2024 pano gives the dark granite band about 0.3 of the base height, so about
  2.0-2.5 m above the sidewalk at mid-face; the model's band is 1.2 m above the W-end (highest) grade, so about
  1.6 m at mid-face. The band also has small square vents. Moderate confidence (pitched pano).
- **Fix:** `plinth=e.gmax(0, e.L) + 1.8` on those two faces (re-check that the slot windows at 12.5 stay clear of
  it at the E end).

**7. The cooling-unit row is six separate modules, not one box with six fans.**
- **Where:** `M_CoolingUnits` (u -382.8..-367.0, v 198.9..202.6, top 37.51) and its six fan shrouds in
  `R_RoofFittings`.
- **Evidence:** satellite top-down and the NE and W obliques: six light-grey modules side by side along u, each
  about 2 m wide and 4-5 m long along v with 4 fans in a column, small gaps between them.
- **Fix:** keep the massing box (lidar-verified), and in `facades.py` replace the 6 fans by 6 x 4 fan shrouds
  (or 6 x 2 if tris matter) with dark gaps between modules. About +300 tris.

**8. The east wing's E face has a projecting ledge / frame that is not modelled.**
- **Where:** E face of `M_EastWing` / `M_EastWingN` (u -334.2, v 201-215.5).
- **Evidence:** raw lidar: a dense run of returns at **z 28.5-28.7** from u -334.0 to -333.3 along v 202-215 (13
  points per 1 m cell), more at **z 16.5-19.7** at u -333.3..-333.5, and roof returns at 32.6 out to u -333.75. So
  something projects about 0.9 m E of the wall at about 28.6 (a hood like the N slot's) and a lighter element at
  17-19; the roof edge may also sit 0.4 m further E. None of the imagery shows this face square-on.
- **Fix:** add a 0.9 m-deep precast ledge / hood (`MAT_Concrete`) at z 28.3-28.65 along u -334.2..-333.3,
  v 201.0-215.6, and check the E-face slot (v 206.85-209.15) cap against it. Low confidence on its form.

**9. Green roof walkways / pipes are unmodelled.** Satellite: dark green strips about 0.8-1 m wide run from the raised
roof E of the penthouse SW across the main roof to the SW stair head (roughly G(-360, 204) -> (-366, 196) ->
(-383, 188) -> (-392, 176)). Optional: thin `MAT_MullionDark` strips 0.1 m proud of the roof, `cm_collide = 0`.

**10. Pilaster tops are coplanar with the edge-band top (z-fighting from above).**
- **Where:** pilaster boxes in `F_SkinN`, `F_SkinW`, `F_SkinE` (top 32.35, `MAT_MullionSilver`) against
  `M_EdgeBandWN` / `M_EdgeBandE` (top 32.35, `MAT_Concrete`): 4.6 m² of same-facing overlap in all, e.g. at
  G(-366.74, 222.29), (-380.88, 220.48), (-397.75, 183.06), (-343.8, 190.83). Also the S-face pilaster sides at
  G(-343.7..-344.0, 190.83) z 31.8-32.1 against `M_EdgeBandE`.
- **Fix:** `ptop = Z_BAND + 0.03` for the banded faces (or stop the pilasters 0.03 below it). Goes away if defect 2
  makes both `MAT_Concrete`, but fix it anyway.

**11. No granite plinth on the garage's Dithridge face.** The Nov 2024 pano shows the garage base as plain precast
down to the sidewalk and the planter beds; the model runs `MAT_Granite` up to z 11.60 there (`plinth=11.60` on
`gW`, line ~585, and the SW pier box line ~588). Fix: drop the plinth on `gW` (keep it on the SEI faces).

**12. 16 materials means 16 main-pass draws.** Above the ≤ 8 runtime aim in SKILL.md, though in line with other heroes
(cic 17, doherty_hall 20). Cheap merges with no visible loss: `MAT_SignDark` -> `MAT_DarkPanel` for the pylon body
(the sign panel keeps its own node, so its colour comes from `data/signs.json`), `MAT_LinePaint` gate arms /
stall lines are fine to keep. Optional.

**13. (integrate step, not a model change)** Sign styles for `SIGN_1..6` (and the new lintel signs from defect 1) go
into `data/signs.json` under `heroes.sei`, as NOTES.md lists. The lane must not edit it.

## Not defects (checked)

- The large coplanar hits between `M_GarageDeckE` and the garage parapets / `M_GarageWallNE` / `M_GarageStairSE` are
  same-material, same-plane faces behind the facade skins. `F_SkinS` Concrete vs MullionSilver at v 186.4 and
  `F_SkinE` at v 174.3 face into the massing (hidden). `D_Frames` vs `F_SkinN` at G(-338, 214.61) faces into the slot
  wall. None can be seen.
- The NE corner is **convex** in plan, as modelled: the builder's arc bulges NE of its chord, and the NE 3D oblique
  and the pano agree. The "exedra" is the curved precast wall with the name and the landing at its foot.
- Slot windows at z 12.5-14.6 sit just above the plinth, as in the pano. Bays: 2 lights per bay with every second
  pilaster running into the base, as modelled. Rows: about 8.
- The east wing / entrance tower: full-height glazed slot with a mid balcony and a hood at the top, glazed doors at
  the top of the steps, lamps either side: matches the pano at heading 195.
- Drive-through arch under the S wing: visible in the W 3D oblique under the curtain wall, where the model has it.
- The garage's W and E curtain walls with dark panels, its blank precast S face and the SE stair tower: as in the W,
  NE and S obliques.
- `SIGN_4` / `SIGN_5` back faces at u -399.05 sit on the pylon's W face (opposite-facing, hidden); `SIGN_1..3` are
  15 mm proud of the exedra wall and cover the 8 mm joints.
- `top.png` renders with S at the top (camera up vector), not a model issue.

## Open questions

- Exact lane widths and positions on Dithridge (defect 1): ±1 m from one pano.
- The SW-corner glazed bay's width, and whether the pier is 2 or 2.5 m (defect 4).
- What projects from the wing's E face at 28.6 and 17-19 (defect 8): no square-on imagery.
- The flagpole base: the builder's plinth description could not be confirmed in the Dec 2024 pano.

## Fixes after review (export pass, 2026-12-04)

All in `src/facades.py` (re-runnable; the pre-fix copy is `src/facades_prefix.py.bak`). Check renders:
`renders/export/` (garage_w, front, roof, wing_e).

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | Garage W face had two lanes | Three lanes from `LANES`: Exit v 148.2-150.8, Entrance v 144.3-146.9, Entrance v 140.2-142.8, each with the void opening, lintel, gate arm and louvre panel. Pylon centre moved to v 143.4 (between lanes 2 and 3). Lintel signs `SIGN_6` "Exit", `SIGN_7` / `SIGN_8` "Entrance". |
| 2 (medium) | Pilasters and NE blade frames metallic silver | Built with `MAT_Concrete` (matte light grey). `MAT_MullionSilver` stays on the thin mullions only. |
| 3 (low) | Garage SW corner | Solid pier now v 132.55-135.0; bay v 135.0-137.3 is `MAT_GlassReflective` curtain wall (low confidence on the width). |
| 4 (low) | Top two glass rows | 0.15 m transom at `zt - 2*rh` on every `MAT_GlassReflective` curtain wall, centre mullions doubled above it (4 lights per bay, 6 on the NW chamfer). |
| 5 (low) | Fifth Ave plinth too low | `gmax + 1.8` on the Fifth Ave face and the NW chamfer, capped at 12.38 so it stays under the slot-window sills (12.44). |
| 6 (low) | Cooling units | Six N-S modules with 2 x 2 fan shrouds each and dark gaps between modules on the top and the N / S faces; shrouds no longer collide. Lidar box unchanged. |
| 7 (low) | East wing E-face ledge | Precast ledge u -334.2..-333.3, v 201.0-215.6, z 28.30-28.65 (`F_SkinE`). It passes in front of the E slot, clear of its cap. |
| 8 (low) | Pilaster tops coplanar with the edge band | Pilaster tops at `Z_BAND + 0.03` on the banded faces (and both are `MAT_Concrete` now). |
| 9 (low) | Garage granite plinth on Dithridge | Removed from the garage W face and the SW pier; kept on the SEI faces and the garage E face. |
| 10 (low) | Green roof walkways | Not done (optional). The review's polyline crosses the penthouse footprint, so it can't be placed on one roof level without new imagery. |
| 11 (low) | 16 materials | Pylon body and `SIGN_5` now `MAT_DarkPanel`; `MAT_SignDark` is gone. 15 in Blender; the pack has 14 materials / 14 primitives. |
| 12 | Integrate notes | Sign styles (now SIGN_1..8) are in NOTES.md for `data/signs.json` `heroes.sei`; flagpole numbers unchanged (NOTES.md). Not edited by the lane. |

UVs: `box_uvs()` box-projects every mesh in `SEI` (1 unit = 1 m).

**Verify after fixes** (`hero.mjs verify sei --accept-iou ...`): `iou_lidar_tolerant` 0.9427 (gate waived, reason
as recommended above), `roof_residual_median_abs` 0.03, `p95` 0.53, `cells_model_only_beyond_1m` 0,
`cells_lidar_only_beyond_1m` 266. Target missed: IoU >= 0.97 (trees, neighbour, plaza; see the lidar check above).

**Stats / pack:** 14,864 triangles in Blender, 14,768 packed; `SHADOW_SEI` 544; `COLLIDER_SEI` 8,960 (stats budget
16k, not collapsed); glass naming OK; 8 signs. `public/models/sei.glb` 448.5 kB, 8 meshes, 14 primitives,
`pack.json` ok.
