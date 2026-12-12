# Webster Hall Parking Garage (`webster_hall_garage`, OSM way/103686985): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). The Webster
Hall and Bellefield Towers glbs were only imported in memory for context. Every render batch and the Chrome session
held a `render-lock.mjs` slot (`webster_hall_garage`), released after each one.
Model: `WEBSTER_HALL_GARAGE` in `blender/webster_hall_garage.blend` (45 mesh objects, 12,980 tris, 20 materials), built
by `src/massing.py` + `src/facades.py`. Not CMU (`cmu:false`).

Evidence used:
- `hero.mjs verify --ref ref_masked.json` and `hero.mjs stats`, re-run by me. The numbers match NOTES exactly.
- `src/iou_cells.py`, re-run, to check the IoU waiver.
- An audit of all 45 objects: bounds, materials, `cm_collide`, `text`, zero-area faces (none), smooth faces (none),
  massing closure (all 31 `M_*` closed, positive volume), loose-part feet against the bilinear DEM, and a coplanar scan
  (a face centre within 4 mm of another object's face, |n·n′| > 0.999).
- The collider, built in memory with `kit/proxies.build_all`, probed with 0.1 m floor samples and knee/chest blocker
  rays along the lobby, Dithridge door and Bellefield drive approaches.
- The Webster Hall interface: Webster vertices inside the garage massing, coplanar faces against Webster, and horizontal
  gap rays at u 0..52 and z 12..22.
- WORKBENCH renders in `renders/review/` with `webster_hall.glb` and `bellefield_towers.glb` imported: `top`, 8 obliques
  (`obl_000`…`obl_315`; the number is the camera's view heading), `st_bell`, `st_lobby`, `st_dith`, `st_dith_door`,
  `st_dith_ne`, `alley`, `deck_eye`, `deck_eye_s`, `deck_eye_w`, `air_s`, `air_nw`.
- Street View, Nov 2024, viewed only and never saved: 130 N Bellefield Ave (headings 60 and 30), 125 N Dithridge St
  (heading 240) and 134 N Dithridge St (heading 250).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.04 m, bias −0.02, 0 model-only cells, model max 37.30 against DSM 37.76. The p95 miss (1.005 against 1.0) comes from parked cars: all 15 worst cells are on the roof deck, with the DSM 1.4–1.7 m above the deck. The IoU waiver is confirmed (below). |
| Massing | 4 | The L-plan block, penthouse with its sunken SW well, RTUs, sloping deck (20.26 low line → 21.65 at Dithridge), Dithridge stair head and the alley `M_PassageEnd` all match the lidar. The block/Towers 0.5–0.9 m slot is real. The north face and lower north wing cannot be verified from public views. |
| N Bellefield Ave (W) | 4 | Street View confirms it: three window rows over a transfer beam with three segmental arches on round columns, three open levels, the middle-bay vehicle entrance, the barrel canopy and lobby at the north bay, and the brick stair tower ending in an open brick frame. The tower brick is too dark (defect 3). |
| N Dithridge St (E) | 3 | Correct: the layout (cream stair tower with the blue plate, roll-up door under the cream board, two open levels above, open L1 bay north of the door). Wrong: the face reads as a light concrete grid capped by a solid 1.1 m parapet, where Street View shows dark steel spandrel beams, thin edges and a pipe rail at roof level (defect 2). |
| Other faces | 4 | The east face is plain white with two small windows and a brick bay, as in Google 3D. The yard side of the deck (u 44–52) has open levels. The north face is assumed. |
| Roofs | 4 | Rust-brown block roof, white copings, grey units, penthouse and frame. The roof-deck stall lines sit 2 cm above the deck everywhere (432 vertices checked, none at or below the deck). |
| Entrances & street | 4 | Lobby: the collider rises 12.63 → 12.66 → 12.80 → 12.93 (risers 0.03–0.13 m), and the player is blocked at the glass at 12.93, never at a riser. Rails are `cm_collide = 0`. Bellefield drive: on grade to the face. The Dithridge door is reachable, but terrain covers its bottom (defect 1). |
| Ground contact | 3 | Dithridge sill 0.15 m under the DEM (defect 1), and the first lobby tread is partly buried (defect 4). Every other low part sits on the DEM, and raised bottoms are deliberate (canopy, signs, rails, open-level panels). |
| Webster Hall junction | 5 | No crack anywhere along u 0..44: the deck and parapet run 0.17 m into Webster's rear-block wall at every height sampled (z 12–22). No coplanar faces with Webster except back-to-back internal ones (`M_PassageEnd` against the alley-roof fascia). The alley roof continues flush at 12.75. Webster's top window row sits on the parapet (`deck_eye_s`); one small sliver is noted in defect 6. |
| Model quality | 4 | 12,980 tris (≤ 60k), SHADOW 502/3000, COLLIDER 9,140/16,000, glass naming ok, no zero-area or smooth faces. Two small same-facing coplanar overlaps between different materials (defect 5). |
| Signs | 5 | `SIGN_1` "WEBSTER HALL • PARKING GARAGE •", `SIGN_2` "PERMIT PARKING ONLY" and `SIGN_3` "LEASES / ONLY" match Street View (Nov 2024). `SIGN_4`/`SIGN_5` are notes. The NOTES hand-off for dark letters on `SIGN_1`/`SIGN_2` is correct. |

## Lidar metrics (re-run, `--ref ref_masked.json`, no waiver)

`roof_residual_median_abs` 0.04, `roof_residual_p95_abs` 1.005, `roof_bias_median` −0.02, `iou_lidar_tolerant` 0.8968,
`iou_lidar` 0.8359, `iou_osm` 0.9255, `cells_lidar_only_beyond_1m` 256, `cells_model_only_beyond_1m` 0.

`iou_cells.py`:
- 256 lidar-only cells, 168 of them rough canopy.
- Only 13 lie within 2 m of the outline:
  - u ≈ 54 along Dithridge, the street-tree crowns above the deck front (p50 19–25.6);
  - 4 cells in the yard north of the north wing (15.2–20.2).
- Excluding the far cells, `iou_lidar_tolerant` is **0.9942**. **The waiver is justified**, but its numbers in NOTES are
  out of date (defect 7).

The mask itself is sound. The DSM shows a separate 22 m roof at u 24..51, v 18..48, with a ground-level light well at
v ≈ 39. Street View from 134 N Dithridge St shows it as a 3-storey red-brick Art Deco apartment block with a central stair
window, set back behind a lawn. It is not part of the garage.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The Dithridge roll-up door and apron are buried by the terrain.**
- **Where:** `F_Dithridge_door_levels_stair`. The door centre is at (−479.41, 285.14), sill 11.76. The apron top is 11.79
  from (−477.9, 285.75) to (−478.6, 285.48).
- **Evidence:** the bilinear DEM rises to 11.82–11.93 over the last 0.8 m before the face (11.93 at the door line). In
  `renders/review/st_dith_door.png`, terrain covers the back half of the apron and the bottom ~0.15 m of the door. The
  collider walk shows the floor going apron 11.79 → DEM 11.82…11.93 before the door blocks.
- **Fix:** in `facades.py`, take the door sill from the maximum DEM across the door width at the face, plus 0.02
  (≈ 11.95).
  - Lift the door panel bottom, jambs and coil box with it.
  - Make the apron a wedge from that sill at the face down to DEM + 0.02 at its front edge (≈ 11.69 at 1.7 m out),
    so no riser is over 0.05 m.

**2. The Dithridge face materials and top edge do not match Street View.**
- **Where:**
  - The slab edges and columns on the Dithridge face (u 52.3, v 5.3..17.45, `F_Dithridge_door_levels_stair`, `MAT_Concrete`).
  - The solid 1.1 m top parapet: `M_DeckPar_E`, (−483.20..−475.99, 276.70..293.84), z 19.50..22.73.
- **Evidence:** Street View (125 N Dithridge St, Nov 2024) shows:
  - the open levels framed by dark brown-grey steel spandrel beams and thin steel posts with pipe rails;
  - at roof level, a thin edge with a two-pipe rail and no solid parapet.

  The model reads as a pale concrete grid with a tall solid cap (`st_dith.png`). The lidar's 22.4–22.6 returns at the
  edge are the rail and the cars, which the rail also explains.
- **Fix:**
  - Give the Dithridge spandrels and columns a dark steel material (e.g. `MAT_SteelDark`, linear ≈ (0.09, 0.07, 0.06)).
  - Replace the Dithridge part of `M_DeckPar_E` with a 0.5 m dark spandrel beam plus a 2-pipe rail to deck + 1.07 m.
    Keep the rail collidable (put it in a non-`_DETAIL` collection with `cm_collide` 1) so the roof-deck edge still stops
    the player.
  - Keep the alley and yard parapets as they are.

### LOW

**3. The Bellefield brick stair tower is too dark.**
- **Where:**
  - `MAT_BrownBrick` (linear (0.20, 0.10, 0.07), chocolate) on `F_Bellefield_bays_brick_lobby` (v 35.75–42.8 and the 7 m
    NW return);
  - the east-face brick bay in `F_Block_faces_deck_sides`;
  - `M_PenthouseWellFrame`.
- **Evidence:** Street View 130 N Bellefield Ave (headings 30/60) shows a warm, medium tan-brown brick, much lighter than
  the model (`st_bell.png`).
- **Fix:** use a new shared-name material, e.g. `MAT_BrickTan` at linear ≈ (0.36, 0.22, 0.12). Do not change
  `MAT_BrownBrick` itself, because tcs_hall shares that name and colour.

**4. The first lobby tread is partly buried.**
- **Where:** `F_Bellefield_entrance_canopy_steps`. Tread 1 top is 12.66 at (−567.6, 277.4), and the DEM rises from 12.63
  to 12.69 under its back edge.
- **Fix:** start the flight at 12.70 and space the treads 12.70 / 12.815 / 12.93. Risers are then ≤ 0.12 m, and the
  first is 0.07 above the walk.

**5. Same-facing coplanar faces with different materials at the SE corner.**
- **Where:**
  - `F_Block_faces_deck_sides` against `F_Dithridge_door_levels_stair`: 0.9 m² at (−475.93, 276.75..276.80),
    z 14.7–15.0 (the yard-side skin meets the cream stair skin);
  - `F_Roof_copings_pads` against `F_Block_faces_deck_sides`: 0.45 m² at (−482.33, 281.16, 23.71) and (−482.99, 280.90,
    23.69) (the stair-box coping meets the roof-door wall).
- **Fix:** stop the yard-side skin 5 mm short of u 52.3, and inset the stair-box coping's side faces by 5 mm (or drop
  the overlapping strip).

The other same-facing overlaps are all between massing objects of the same material, inside Webster or on the
parapet/deck shared planes: `M_DeckPar_*`/`M_Deck_*`, `M_Stair_SE`/`M_Deck_E`, `M_BlockPar_*`/`M_Block`. They do not
show.

**6. A sliver of Webster Hall's window trim runs into the deck parapet.**
- **Where:** `M_DeckPar_S` around u 41.7–42.9, world (−485.8, 273.0). Webster's glass, limestone and white-panel vertices
  sit up to z 22.26 inside the parapet.
- **Fix:** none required. The parapet height is lidar-fitted, and the overlap is a few cm under the parapet top. If it
  shows in the app, trim the parapet top to 22.15 over u 41.5–43.

**7. The NOTES waiver text is out of date.** The export pass should use:
`--accept-iou "street trees on N Bellefield Ave / N Dithridge St and the sheds and tree in the yard north of the block fill verify's 6 m ring (243 of 256 lidar-only cells are more than 2 m outside the outline; the 13 near cells are Dithridge street-tree crowns and the north yard; 0 model-only cells); excluding them iou_lidar_tolerant ≈ 0.994"`.
The p95 target miss (1.005) should be recorded as parked cars on the roof deck.

**8. For the orchestrator, not a model defect: the garage stands on the AOI's north edge.**
- **The edge:** `pipeline/config.py` AOI max y = 280. The red-brick Art Deco apartment north of the deck and the 54 m tower
  north of the block are outside it, so no buildings stand there in `public/data/buildings.json`.
- **What shows in the sim:**
  - From Dithridge and from the roof deck, the deck's plain north face (v 17.45) and the block's east face front empty
    ground (`obl_225.png`, `st_dith.png`).
  - In reality the brick building stands 0.3–1 m from the deck.
- **Fix:** nothing in this lane. If the AOI grows north, the unmapped brick building (lidar roof 22.2, u 22.3..58,
  v 17.6..53) needs its own entry.

## Fixes after review (export pass)

All fixes are in `src/facades.py` (re-runnable; it re-execs `massing.py`). Renders: `renders/fixes/` (dith, door, lobby,
aer, vp_bf / vp_lob / vp_dd = the manifest viewpoints).

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | Dithridge door and apron buried | New `gzb` bilinear DEM. The sill is the highest bilinear DEM across the door (and 0.3 m either side) within 0.3 m of the face, + 0.03: **11.98** (was 11.76). Door curtain, ribs and jambs start at the sill. The head, coil box and both signs above stay where they were, so the curtain is 2.15 m tall instead of 2.35 m: lifting the head would have pushed the coil box into SIGN_2. The apron is now a wedge heightfield (11 × 5 nodes, 1.7 m deep): sill at the face, down to DEM + 0.03 at its front edge, and never under DEM + 0.03. Its biggest front riser is **0.03 m** |
| 2 (medium) | Dithridge face reads as a pale concrete grid with a solid parapet | `M_DeckPar_E` is removed after the massing re-exec; its south end was inside `M_Stair_SE` anyway. The Dithridge slab edges and posts use new `MAT_SteelDark` (0.09, 0.07, 0.06, metallic 0.5), and the posts are 0.24 m wide instead of 0.44 m. The roof edge is a 0.5 m steel spandrel beam (deck − 0.4 … deck + 0.1). On top of it is a two-pipe rail at deck + 0.55 / + 1.07 with posts every ~1.5 m, in `F_Dithridge_roof_rail` (`FACADE_E`, collidable). The collider kept it: its parts are 11.9 m long, which is over the RELIEF_MAX limit. The alley and yard parapets are unchanged |
| 3 (low) | Brick too dark | New `MAT_BrickTan` (0.36, 0.22, 0.12) on the Bellefield stair tower, the NW return, the east-face bay and `M_PenthouseWellFrame`. `MAT_BrownBrick` is no longer used here and is unchanged for tcs_hall |
| 4 (low) | First lobby tread buried | The bilinear DEM under the treads is higher than the review measured: up to 12.73 under the outer tread, with the walk at their foot 12.67. The outer tread is now max DEM under it + 0.03 = **12.77**, and the treads step evenly to the landing: 12.77 / 12.85 / 12.93. The risers are 0.10 / 0.08 / 0.08, and each tread is at least 0.04 m above the highest terrain under it. The handrails follow |
| 5 (low) | Coplanar overlaps at the SE corner | The yard-side cream skin (`F_DS`) now ends at u 52.3, so the Dithridge skin wraps the corner alone. The roof-deck door is 2.0 m tall and its lintel stops at the coping-lip bottom (23.45–23.50), so it no longer shares the coping's front plane. A point-probe at the four reported spots finds one face each, or none |
| 6 (low) | Webster window trim sliver in the parapet | Not changed, as the review allows: the parapet height is lidar-fitted |
| 7 (low) | Stale waiver text | Verify was re-run with the corrected `--accept-iou` text, and NOTES is updated. The p95 miss (1.005) is parked cars: all 15 worst cells are on the roof deck, with the DSM 1.4–1.7 m over the deck |
| 8 | Map north edge | Nothing changed in this lane; noted in the manifest `note` |

Verify (`--ref ref_masked.json`): `roof_residual_median_abs` 0.04, `roof_residual_p95_abs` 1.005, `roof_bias_median` −0.02,
`iou_lidar_tolerant` 0.8968 (waived), `iou_osm` 0.9255, `cells_model_only_beyond_1m` 0, ok.
Stats: 13,196 tris in Blender (13,136 packed), 21 materials (19 used in the glb), SHADOW 490, COLLIDER 9,277 (not collapsed).
Pack: 437.6 kB, 8 meshes, 19 primitives, ok.
