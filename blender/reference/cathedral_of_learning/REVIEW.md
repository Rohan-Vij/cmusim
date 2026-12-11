# Cathedral of Learning (`cathedral_of_learning`, OSM way/30678664): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. The .blend was never saved: every check
ran headless (`blender -b`) from throwaway scripts in the session scratchpad, with no `save_mainfile`. Every render and the
Chrome session held a `render-lock.mjs` slot (`cathedral_of_learning`), released afterwards.
Plan numbers use the NOTES.md frame (TH = 43.5°, u NE from Bigelow to the east end, v NW from Forbes to Fifth).
Model: `CATHEDRAL_OF_LEARNING` in `blender/cathedral_of_learning.blend` (267 mesh objects, 22,750 tris, 6 materials).

Evidence used (copies in `renders/review/`):
- `hero.py verify` and `hero.py stats`, re-run by me into scratch JSON without the waiver (`verify_nowaiver.json`). The numbers
  match NOTES.
- A world-space audit of all 267 objects (`audit.json`): bounds, materials, `cm_collide`, zero-area faces (none). It also measured:
  - the distance from every glass face back to the surface behind it;
  - a same-facing coplanar scan (a face centre within 4 mm of another object's face, |n·n′| > 0.999);
  - a buried-face scan.
- The collider, built in memory with `kit/proxies.build_all` (`collider.json`):
  - a hole probe: 72 headings × 52 heights of horizontal rays toward the tower axis, compared with the visual model;
  - a 0.1 m heightfield with headroom (collider + `REF_terrain`) round each entrance, and a walk search (steps ≤ 0.35 m,
    0.2 m clearance) from the sidewalk to each door.
- The lidar points (`src/_uvz.npy`), binned at 1 m over the crown (max and 75th percentile per cell), plus profiles from `src/prof.py`.
- Renders:
  - WORKBENCH: top-down and 8 obliques at 45° steps, 330 m out and 200 m up; four 520 m obliques matching the Google 3D views (`g_*.png`).
  - EEVEE: eye level at the Fifth, Forbes, Bigelow (terrace and stair) and east doors, the north and east base fronts, the
    crown from the S, E and SE, the mid-shaft, and the east and west wing ends.
- Google Maps 3D, viewed only and never saved: obliques from the NW, NE, SE and SW, 520 m out, plus a closer NW oblique of
  the Fifth face, the arm and the base.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.04, p95 0.40, bias −0.02, 1399 cells, 0 model-only cells, model max 165.0. The IoU gate is missed (`iou_lidar_tolerant` 0.8782), but the waiver is justified. The lidar-only samples I checked (12) lie 1–4 m outside the walls with spreads of 3–10 m: the Fifth Ave and east-lawn trees. The one real miss is the crown ring (defect 3): worst cell (−641, −73), model 159.4 vs lidar 163.39. |
| Massing / silhouette | 4 | Google 3D agrees from all four sides: the cross plan; the Forbes and Fifth arms at 67 m with gables; the Bigelow wing to 101 m over a 44 m low wing; the east wing at 52 m; the cut-back corners at 120.9 and the 128.8 terrace; the upper shaft with flanks to 151; and a crowned top. The broad Fifth/Forbes faces and the narrow E/W faces read correctly. Off: the crown's outline (defect 3). |
| Tower facades | 3 | The full-height piers on the lidar line, the pinnacles at every setback, the arm-end great windows and the upper great bays all read well from mid-distance (`shaft_mid`, `crown`). But every window is a pane 2 cm over the recess plane, which z-fights at the distances the tower is seen from (defect 1). The bays read as a punched office grid rather than continuous dark Gothic strips (defect 4). |
| Base (Commons Room block) | 3 | The buttress rhythm, three window tiers with hood moulds, parapets, the pavilions and the raised Bigelow terrace are all present. But the windows are flat panes with no reveals, mullions or tracery (defect 5). The wall behind the Bigelow terrace is modelled twice, with misaligned overlapping windows (defect 2). |
| Crown | 3 | Four octagonal turrets with a stepped lantern, mid-side bays at 158.2 and lots of pinnacles. The lidar instead shows a continuous ring at 163–164 m joining the turrets, 4–5 m above the model's lantern edge, so the model's top has notches between the corners. The turrets end in fat 6 m pyramids ("hats") instead of clusters of slim pinnacles (defect 3). |
| Entrances & street | 4 | All four doors are present and at the right level: Fifth sill 8.10 (DEM 8.10), Forbes 4.72 (DEM 4.72), Bigelow 8.10 (terrace), east 8.12 (DEM 8.07). Collider walk search: Fifth 11.6 m from the sidewalk to the door, flat, max step 0.004. Forbes 11.5 m, max 0.005. East 9.5 m, max 0.005. The Bigelow stair is reached from both stair feet and from the Bigelow sidewalk at (−702, −110): it climbs 4.45 → 8.10 over 21 risers of at most 0.175 m and arrives at the doorway reveal, with nothing blocking. Deducted because the east doorway and the westward last flights of the Bigelow stair are inferred (NOTES). |
| Roofs & ground contact | 4 | Flat roofs and parapets fit the lidar profiles: deck parapet 26.4 (lidar 26.0–26.7), arms 67–68.2 (lidar 67–68.2), Bigelow wing parapet 102.8 (lidar 102.8–103.0). Massing bottoms are at 3.0, below grade everywhere (4.3–8.2). Buttresses run below grade and no door floats or is buried. |
| Model quality | 2 | Budgets are fine: 22,750 tris (≤ 60k), 6 materials, SHADOW 614 / 3000, COLLIDER 8,674 / 16,000, glass naming ok, no zero-area faces. But: 1,811 of the 1,823 glass faces sit 2–3 cm in front of an opaque face, which z-fights in the WebGL depth buffer from about 150 m out (defect 1); the doubled west wall (defect 2); and 23 collider probe rays pass through the crown (defect 6). The LOD1 shell will exceed `SHELL_BUDGET` (16k), so its thin parts get dropped, which is acceptable. |
| Signs | n/a | No `SIGN_` panels. The facades carry no legible lettering, and Pitt's ground signs belong to the landscape layer. Correct. |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.04, `roof_residual_p95_abs` 0.40, `roof_bias_median` −0.02, `iou_lidar_tolerant` 0.8782, `iou_lidar`
0.8202, `iou_osm` 0.9054, `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 840, `gate_missed` [iou], `targets_missed`
[iou]. The waiver text in NOTES ("874" lidar-only cells) must be updated to the post-facade count **840**. If defect 3 is fixed,
re-run verify: the crown cells will match better.

## Prioritized defects

### HIGH

**1. Window glass is laid 2 cm over opaque faces, so the whole tower z-fights at campus distances (LOD0 and the LOD1 shell).**
- **Where:**
  - All `F_*_Windows*`, `F_*_Glass`, `F_*GreatWindow*`, `F_Crown_Lights_*` in `CATHEDRAL_OF_LEARNING_WINDOW_DETAIL`.
  - In `src/facades.py`: `glass_pane(..., -d + 0.02)` / `-D + 0.02` / `-D + 0.03` on the tower recess plane (lines 533, 535,
    597, 627, 647); `glass_pane(gm, la, lb, za, zsp, head, 0.02)` on the base walls (line 759); and the portals (844, 859, 905).
- **Evidence:**
  - Audit: 1,811 of the 1,823 glass faces have an opaque face 0.02 m (1,799) or 0.03 m (12) behind them. That face is
    `MAT_LimestoneDark` on the tower and `MAT_Limestone` on the base.
  - The app renders with `THREE.WebGLRenderer` (no logarithmic or reversed depth) and a camera with near 0.1, far 4000
    (`src/main.ts:153`). The depth step is about d²/(near·2²⁴): 0.15 m at 500 m and 0.6 m at 1 km.
  - The tower is mostly seen from 300–1500 m. The LOD1 shell (`src/heroes/proxies.ts`) reuses the same geometry, so it has
    the same overlap.
  - The 520 m WORKBENCH obliques (`g_nw.png`, zoom `zfight_nw_zoom.png`) already show panes breaking up into random dark specks.
- **Fix:** never lay a pane over a face.
  - **Tower:** build each recess bay as non-overlapping coplanar tiles: a glass quad per storey plus spandrel quads between
    them, instead of one recess quad with panes over it. That costs about +2 tris per window (~+4k).
  - **Base, portals and great windows:** cut the openings with `skin()` holes (reveal 0.3–0.4 m) and put the glass at the
    back of the reveal. The same tiling works for the arm-end and upper great bays.
  - Re-check with a 500 m and a 1 km WORKBENCH oblique.

**2. The wall behind the Bigelow terrace is modelled twice: two coplanar walls with two misaligned window and buttress sets.**
- **Where:**
  - `M_BaseW_Mid` (u −562.1..−556.9, v 375..412.3) lies entirely inside `M_Base`'s plan. Its west face and `M_Base`'s west
    face are the same plane, u −562.1.
  - `base_edge()` runs on both (`BASE` list, line 689), which produces:
    - `F_M_Base_Wall_10` + `F_M_Base_Windows_10` (grade from the DEM);
    - `F_M_BaseW_Mid_Wall_3` + `F_M_BaseW_Mid_Windows_3` (`GRADE_MIN` 8.1).
  - Centre world (−677.4, −102.8), z 9–21, right beside the Bigelow doorway (−678.3, −101.8).
  - The same happens at the NW wing's north face, v 425.0, u −562.1..−556.9: `M_Base` vs `M_BaseW_N`, `F_M_Base_Wall_9` /
    `F_M_Base_Windows_9` vs `F_M_BaseW_N_Wall_2`, 95 m².
- **Evidence:**
  - The coplanar scan finds same-facing overlaps of `M_Base`/`M_BaseW_Mid` (1,220 m²) and of the two window sets (37.9 m² of
    coplanar glass).
  - `renders/review/terr_wall.png`, from the terrace at eye level, shows a tall pointed window overlapped by a second,
    offset window, plus sliver lights and doubled buttress lines.
  - This is the view every visitor climbing the Bigelow stair gets.
- **Fix:**
  - Drop `M_BaseW_Mid` from the massing and the `BASE` list.
  - Give `M_Base`'s west edge `GRADE_MIN` 8.1 between v 375 and 412.3 (behind `M_Terr_W`).
  - Alternatively, make `base_edge()` skip any edge segment coplanar with an edge already emitted by an earlier `BASE` volume.
  - Do the same for the `M_BaseW_N` / `M_Base` north face at v 425.0.
  - Re-run the coplanar scan: 0 same-facing overlaps should remain on visible walls.

### MEDIUM

**3. Crown: the model has notches between the turrets where the lidar shows a continuous 163–164 m ring, and the turret spirelets are fat "hats".**
- **Where:**
  - `M_Lantern` (159.4), `M_LanternTop` (161.2), `M_Turret_SW/SE/NW/NE` (161.7) and the turret spirelets / pinnacles in
    `CATHEDRAL_OF_LEARNING_ROOFS`.
  - Crown centre world (−645.0, −70.6), z 158–165.
- **Evidence:** lidar 75th percentile per 1 m cell (`src/_uvz.npy`):
  - Two lines at **163–164** along u ≈ −522..−521 and u ≈ −512..−511 for v 389–396, joining the turret pairs.
  - Two lines at **163–164** along v ≈ 386.5–388 and v ≈ 397–398.5 for u −520..−514.
  - Turret bodies 162–163. Inside the ring, 159–161 next to it and a 162–163 hump in the middle (u −519..−514). The
    N/S mid-side bays are at 156–158.
  - The model has the 159.4 lantern edge (and 158.2) where the ring is. verify's worst cell (−641, −73) is model 159.4 vs
    lidar 163.39.
  - In `crown.png`, `crown_diag.png` and every far oblique, the top reads as four separate spikes with gaps. Google 3D shows a
    block-like crown edged with pinnacles.
  - Each turret ends in a 2.7 m octagonal pyramid over its full 6 m width, much heavier than the slim pinnacle clusters.
- **Fix:**
  - Add a screen/parapet wall 0.6–0.8 m thick on the four ring lines between the turret centres, topped at 163.5, with
    small pinnacles on top.
  - Raise the turret bodies to about 162.5.
  - Replace each fat spirelet with a cluster of 4–8 slim pinnacles (base ≤ 1 m) rising to 164.5–165.
  - Keep the lantern and spire in the middle (the 162–163 hump).
  - Then re-run verify: about 30 crown cells should drop out of the worst list.

**4. The tower bays read as a punched office grid, not continuous dark Gothic strips.**
- **Where:** every tower face in `tower_edge()`. Each storey has one 2.3 m pane with a full-width spandrel of recess stone
  between storeys (`FL0` 25.4, `FH` 3.62, `WIN_LO`/`WIN_HI` 0.75/3.05).
- **Evidence:**
  - `shaft_mid.png` and `east_end.png`: light horizontal spandrel bands every storey give a uniform grid.
  - In the Google 3D NW/SE obliques, the shaft is pale piers with dark, continuous vertical strips between them. The spandrels
    are dark and short, and the strips read unbroken from the base to the setbacks.
- **Fix (do it together with defect 1's tiling):**
  - Make the windows taller (sill +0.45, head +3.35).
  - Give the spandrel tiles a darker stone (≈ 0.30, 0.29, 0.27, or a new `MAT_LimestoneSpandrel` if the material count
    allows; 6 of 8 are used).
  - Optionally add one thin vertical mullion per pane. It drops out of the shell automatically.

**5. Base windows are flat panes on the wall face: no reveals, mullions or tracery on the most-seen floors.**
- **Where:**
  - All `F_M_*_Windows_*` from `base_edge()` (line 759: `glass_pane(..., 0.02)`, i.e. *in front of* the wall face).
  - The tall pointed pairs (from max(grade + 5, 11) to parapet − 4.2) and the square-headed ground lights.
- **Evidence:**
  - `eye_fifth.png`, `base_n_mid.png`, `eye_east.png`, `eye_forbes.png`: at eye level the windows read as dark decals.
  - The tall pointed lights have no stone mullion or transom, unlike the portal great windows, which do.
  - NOTES says the lower floors and the Fifth/Forbes fronts deserve the most detail.
- **Fix:**
  - Cut the base windows with `skin()` holes, 0.3 m reveals, glass at the back. This also clears defect 1 on the base.
  - Add one stone mullion plus one transom to each tall pointed light, and a central mullion to each ground-storey pair.
  - About +3–4k tris, well inside 60k.

### LOW

**6. The collider has holes at the crown.**
- 23 of the horizontal probe rays, all at z 154–163, pass the collider within 1.5 m of where the visual model has a surface
  (`collider.json`, e.g. z 160 at headings 40/50/115/135°). The turrets and pinnacles are lost in the "upper decimated" step:
  `trisAfterRelief` 18,306 > 16,000, so everything above the walk zone was collapsed to 6,886 tris.
- Web-swing anchors or fliers could pass through the crown.
- **Fix:** after defect 3, re-check. If holes remain, add a simple box per turret and for the ring wall in the collider, or
  mark the pinnacles `cm_collide = 0` so the budget goes to the solid crown.

**7. The east wing end and the west low-wing end have only the generic window grid.**
- `M_Wing_E`'s east face (u −492.1, 21.35 → 52, gable 53.8) and `M_WingLow_W`'s west face (u −551.5, gable 45.9):
  `east_end.png`, `west_end.png`.
- The Google 3D NE oblique suggests a pointed-arch recessed panel under the east gable, like the arm ends. That mesh's
  resolution is too low to be sure.
- **Fix:** confirm with a published photo. If it is confirmed, reuse `great_bay()` as on the arm ends.

**8. Inferred parts (from NOTES), unconfirmed here:**
- The east doorway (−624.7, −51.3), the westward last flights of the Bigelow stair, and the low annex strips `M_Annex_S/N`.
- Google 3D shows a low light block beside the NE corner, consistent with `M_Annex_N`.
- No change is needed unless a photo contradicts them.

### Not defects / accepted

- **hideProcedural must stay `[]`.** I checked `pipeline/build_buildings.py` (lines 306–364) and the current
  `public/data/buildings.json`:
  - the 11 `building:part` ways 841117936–841117946 (946 is the 15.5 m base part) are emitted as `parts` of `way/30678664`
    itself, so the hero already replaces them;
  - listing them in `hideProcedural` would only drop them from the hero's own `parts`, which the minimap and the load
    fallback use;
  - no other OSM building intersects the model's plan (shapely overlap against every part in `buildings.json`); Stephen
    Foster Memorial and the Log Cabin stay procedural.
  - The workflow brief asked to list them, but listing them here would do harm.
- The manifest needs `"cmu": false` (University of Pittsburgh).
- The IoU waiver is justified (see the Scale row). Update the count to 840.
- The "buried" faces the audit reports on `M_Upper`, `M_UpperFlank_*`, `M_Crown`, the great-window glass and the
  turrets are glass or tracery directly in front of a face. They are scan artefacts, not visible defects. The coplanar
  bottoms of `M_Entry_N/S` and `M_Base` at z 3.0 are below grade.
- The Fifth and Forbes portal recesses are walkable to the closed bronze doors at grade, and the lanterns and trumeau do not
  block the approach.

## Fixes after review (export pass, 2026-12-11)

All fixes are scripted: `src/massing.py` and `src/facades.py` (the pre-fix copies are `src/*_preexport.py.bak`).
Re-run `facades.py`, which re-execs the massing. Renders of the fixed model are in `renders/export/`.

**1 (high), glass laid over faces: fixed.** No pane is drawn over a face any more.
- Every opening on a massing wall goes into a registry (`reg_hole`). A final pass (`tile_massing`) rebuilds each wall
  that has openings as coplanar tiles that don't overlap: stone up to the opening, the glass (or bronze door) with its
  pointed head clipped per column, then stone above.
- 1,780 openings were registered and each was placed exactly once, on 22 massing objects. The tiles stay in the massing
  objects, so the shadow and collider weld them into one plane.
- Tower: the shaft faces' tiles rise to 128.8 under the cross, where the cross's coplanar edges carry no wall. The
  upper shaft's tiles rise to 158.2 through the crown block.
- Base: the windows are tiles in the lidar wall plane.
- The window over each Fifth and Forbes portal sits at the back of a real 0.3 m `skin()` reveal. The door leaves and
  tympana at the back of the portal recesses are tiles of the cut-back pavilion wall. The Bigelow and east doorways
  are tiles of the M_Base wall.
- Audit (every glass face ray-cast 0.2 m back): 2 of 3,901 glass faces hit something, against 1,811 of 1,823
  before. The two are the Fifth portal tympanum, 0.20 m in front of M_Base's buried Fifth wall inside the pavilion.
  That is a 3.5 m opening inside a recess, so it is left.
- The 520 m WORKBENCH oblique (`renders/export/g_nw_520.png`) and the 1 km oblique (`g_se_1km.png`) show clean
  window strips with no speckle.

**2 (high), Bigelow terrace wall built twice: fixed.**
- `M_BaseW_Mid` is removed. M_Base's west face (u −562.1) is now the wall behind the terrace. Its bays take grade 8.1
  wherever the point 1 m out lies in `M_Terr_W`.
- M_Base's ring now stops at v 412.3 on the west, so the NW wing's north face (v 425) belongs to `M_BaseW_N` alone.
- Same-facing coplanar scan (face centres within 3 mm, |n·n′| > 0.999, bottoms excluded): 14 hits remain, against
  1,220 m² of walls and 37.9 m² of glass before. All are stone on stone with the same normal and material, so they
  can't flicker visibly. They are parapet tops at the projecting bays, a pier shared by `Wing_W` and `WingLow_W`,
  and buttress caps at the east projection.
- While fixing this I also fixed:
  - **Base parapets:** the end caps at convex corners lay in the next edge's front plane. `parapet_box` now runs one
    edge to the corner without a cap, and the other starts 0.4 m in.
  - **Bigelow threshold:** its top was coplanar with the terrace top. A threshold step is now only built where the
    ground is lower than the sill.
  - **Door-surround spandrels:** they overlapped the head block; now they stop at the crown.

**3 (medium), crown silhouette: fixed.**
- Four 1.05–1.45 m screen walls from 158.2 to 163.5 now run on the lidar ring lines between the turret bands. The lidar
  (z > 162.6) puts them at W u −522.5..−521.5, E −511.5..−510.5, S v 386.5..387.5 and N 397.5..398.5. Each wall also
  covers the lantern's edge, and slim pinnacles to 164.3 run along its top.
- The turret bodies are raised to 162.4 (massing). Each fat octagonal spirelet is replaced by a band and cap
  (162.4–163.0) carrying nine slim pinnacles: one central to 165.0, four diagonal to 164.5 and four axial to 164.0.
- The lower lantern-step pinnacles, now inside the ring walls, are removed. The central lantern and spire are kept.
- `renders/export/crown.png` shows a block top edged with pinnacles, with no notches between the corners.
- Verify: worst cell (−641, −73) is still 159.4 against 163.39. Its centre is u −515.2, v 388.3, 0.25 m inside the
  south wall line, where the lidar has only 2 returns above 162.6. I left it rather than fatten the wall off its line.

**4 (medium), office-grid tower: fixed.**
- The windows are taller: sill +0.45, head +3.35, with a 0.72 m spandrel per 3.62 m storey. Each strip is 0.15 m in
  from its piers.
- The top light of every strip has a pointed head whose crown is at the head line. This now includes single-light
  runs, which replace the separate crown lights.
- `MAT_LimestoneDark` (recess and spandrel stone) is darkened from 0.47/0.45/0.41 to 0.33/0.31/0.28. The shaft now
  reads as pale piers over continuous dark strips (`g_nw_520.png`, `shaft_mid.png`).
- No per-pane mullion was added.

**5 (medium), flat base windows: fixed.**
- Every base light now has a stone surround 0.16 m wide and 0.18 m proud: a sill, two jambs, and either a lintel or an
  arched head band with its soffit. The glass reads as set back in a reveal.
- Each tall pointed light has a stone mullion to above the springing and a transom at 55 % height. Each ground light
  wider than 0.9 m has a mullion.
- The pieces are 2 cm apart, so the collider drops jambs, sills, lintels and mullions as facade relief.
- The arched head band leaves off its upper outer face. It faces up and away from the street and is never seen from
  the ground, and leaving it off keeps about 2k triangles out of the collider.
- The window over each portal has a real 0.3 m reveal with its three-light tracery set in it.
- `renders/export/eye_fifth_base.png` is an eye-level view of the Fifth front.

**6 (low), collider holes at the crown: fixed by construction.**
- The collider is now exact: 14,055 tris after relief and `smallObjects: relief-dropped`, so no part is decimated.
  Before, 18,306 tris were collapsed to 8,674.
- Glass tiles weld into their wall planes and dissolve, so they no longer add separate panels.

**7 (low), east and west wing ends: not changed.** No published photo confirms a great bay under the east gable,
and the review asked for confirmation first.

**8 (low), inferred parts: not changed.** The east doorway, the westward Bigelow flights and the annex strips stay
as they are, and the manifest note lists them.

**Budgets and metrics after the fixes:**
- `hero.mjs stats`: ok. 46,834 tris (≤ 60k), 6 materials, SHADOW 2,544 (≤ 3k), COLLIDER 14,055 (≤ 16k, not
  collapsed), glass naming ok.
- Pack (`--glass-id`): ok. 1,138.9 kB, 6 primitives, 630 open and 8,398 punched glass tris.
- Verify (waived): roof median 0.04, p95 0.40, bias −0.02, tolerant IoU 0.8792, 833 lidar-only cells (trees),
  0 model-only cells, model max 165.0. The waiver text uses the new count, 833.
- Manifest: `"cmu": false`, `hideProcedural: []` (the part ways 841117936–946 are parts of way/30678664 in
  `buildings.json`), `lighting.floorHeight` 3.62, viewpoints `fifth-ave`, `forbes-ave` and `bigelow-stair`.
