# Information Sciences Building (`information_sciences_building`, OSM way/154905396): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. The .blend was never saved: every check
ran headless (`blender -b`) from throwaway scripts in the session scratchpad, with no `save_mainfile`. The renders and the
Chrome session each held a `render-lock.mjs` slot (`information_sciences_building`), released afterwards.
Plan numbers use the NOTES.md frame (TH = 19.2°, origin world (−610, 264), u ENE toward Bellefield Ave, v NNW).
Model: `INFORMATION_SCIENCES_BUILDING` in `blender/information_sciences_building.blend` (54 mesh objects, 13,708 tris, 6 materials).

Evidence (copies in `renders/review/`):
- `hero.py verify` and `hero.py stats`, re-run into `verify.json` / `stats.json`. They match NOTES.
- `audit.json`: per-object bounds (u, v, z), materials, `cm_collide`, zero-area faces (none); every glass face ray-cast
  0.5 m backwards for an opaque face behind it; a same-facing coplanar scan between objects (face centres within 4 mm,
  |n·n′| > 0.999); the collider built in memory with `kit/proxies.build_all` and a horizontal hole probe (72 headings ×
  42 heights, collider vs visual): 0 holes.
- `walk.json`: a 0.1 m grid walk search on the in-memory collider + `REF_terrain` (step ≤ 0.36 m, body radius 0.3 m,
  1.75 m headroom, inside-solid and thin-wall tests) from the Bellefield sidewalk to each east door.
- Terrain checks of every door / glazing bottom against `REF_terrain` (in this file).
- Renders: WORKBENCH top-down, 8 obliques at 45° steps (110 m out, 75 m up), two 420 m obliques; EEVEE eye level at the
  Bellefield sidewalk head-on (`eye_E_head`), the EXIT/ramp foot, the landing at the doors, the SE and NE corners, and the N,
  W and S fronts.
- Google Maps 3D and Street View, viewed only and never saved: 3D obliques of the east front (look 251°), SE (295°) and NE
  (205°) plus top-down; Street View Nov 2024 from the 130 N Bellefield pano (east front head-on, looking up at the window
  floors, and SW toward the EXIT door) and from the 135 N Bellefield pano at the church (north face oblique).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.03, p95 0.15, bias −0.02 over 455 cells; 0 model-only cells; model max 45.15 vs DSM 45.92 (penthouse louvre). `iou_lidar_tolerant` 0.8644 misses the gate, but the lidar-only samples I converted to (u, v) are the NE sycamore (v ≈ 15.7), the SW trees (u ≈ −23, v ≈ −11), the east planter trees and the unsurveyed west strip (u −20.5, v 5). The waiver is justified; the count is now 163. |
| Massing / silhouette | 4 | Plan (37.3 × 23.6 m on the box faces), the two-storey recessed base, the band, the heavy slab, the cantilevered box floors, the CORE-line top floor and the penthouse all agree with Google 3D from E, NE and SE. The OSM `building:levels=6` undercount is correctly ignored. |
| Window-box floors | 2 | Fin positions and pair rhythm follow the lidar, and the 7 / 11 slots per face match Street View. But the boxes are staggered in a checkerboard, while every floor of the real building repeats the same columns (defect 2). The box fronts are glass, while the real fronts are solid precast (defect 2). The top floor is a continuous glass ribbon instead of the same panel/window rhythm (defect 3). The fins are flat slabs, not wedges (defect 7). |
| Band & base | 3 | The heavy slab, solid band spandrel, clerestory ribbon cut by pilasters, base ribbons and the raked north piers all match Street View. The east piers are wrong: the two beside the doors are raked in the model but are vertical columns in reality, and the real raked pier at the SE corner is missing (defect 6). |
| Entrances & street | 3 | All three east openings exist at plausible levels. The collider walk reaches the main doors from the sidewalk: 38 m via the ramp, max step 0.011 m, no blocking lip, and the landing is 14.05 at the sill. The EXIT door is reached flat at 11.99. But the real approach is a straight central stair in front of the doors with the ramp beside it. The model has no stair, and its ramp fills the door axis and hides the doors from the sidewalk (defect 4). The "EXIT" opening is a vehicle roll-up door, not a pedestrian door (defect 5). The garage door sill is 0.2–0.35 m below grade (defect 8). |
| Roofs & ground contact | 4 | Roof membrane 39.50, coping 39.72, penthouse 41.8/44.65/45.15 and rooftop units all sit on the lidar. Base, piers, exit and service blocks run below grade. Every base window sill is ≥ 0.92 m above `REF_terrain`. The main door sill is on the 14.05 landing. Small coping corner stubs (defect 9). |
| Model quality | 3 | Budgets are fine: 13,708 tris (≤ 60k), 6 materials, SHADOW 180 / 3k, COLLIDER 11,786 / 16k (not collapsed), glass naming ok, 0 zero-area faces, 0 collider holes. But 286 of 446 glass faces (786 m²) are laid 3–5 cm in front of an opaque massing face, so they z-fight in WebGL at campus distances (defect 1). The coplanar scan finds only same-material, same-normal concrete overlaps (fin bottoms on `M_Slab` 4.8 m² per long face, ledge vs `M_Top` 0.16 m²), which are invisible. |
| Signs | 4 | `SIGN_1` "EXIT" and `SIGN_2` "ENTER" are plain ≤ 12-tri panels with `text`, both seen in Street View. The red clearance plate under ENTER isn't legible, so it is rightly not modelled. The monument sign on the lawn belongs to the landscape pass. |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.15, `roof_bias_median` −0.02, `iou_lidar_tolerant` 0.8644,
`iou_lidar` 0.7496, `iou_osm` 0.938, `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 163, `gate_missed` [iou],
`targets_missed` [iou]. Worst roof cells are ≤ 0.7 m: (−597, 261) model 40.45 vs 39.6 (a vent cap), (−612, 270) 39.5 vs 40.18.
The waiver text in NOTES is right; it must use 163 (or the post-fix count).

## Prioritized defects

### HIGH

**1. Recessed glazing is laid 3–5 cm over the opaque massing walls, so it z-fights at campus distances.**
- **Where:**
  - `F_{E,N,W,S}_Glass`: the recessed pair-slot windows and the top-floor ribbon are at w = 0.04 over `M_Boxes` / `M_Top`
    (CORE line). In `src/facades.py` these are `glazing(gl, fr, F, a0, a1, 0.04, …)` in the box loop and in the top-floor
    loop.
  - `F_{E,N,W,S}_BaseGlass`: the base ribbons and storefront are at `wg = base_w + 0.03` over `M_Base`. The clerestory ribbon
    is at `wrib + 0.04` over `M_BandRibbon`.
  - `F_E_MainDoors` is at `wg + 0.02`, 0.052 m over `M_Base` (u 16.25, v −0.1..2.7).
- **Evidence:**
  - `audit.json` `glass_behind`: 286 of 446 glass faces have a same-facing opaque face 0.03 m (60), 0.04 m (224) or
    0.05 m (2) behind. That is 786 m² on every face, e.g. F_N_Glass at (u 15.2, v 10.9, z 25.5).
  - Only the box-front glass (0.9 m in front of CORE) is clear.
  - The app's camera is near 0.1 / far 4000 with a standard depth buffer (`src/main.ts:153`). The depth step is about
    d²/(0.1·2²⁴): 2.4 cm at 200 m and 5.4 cm at 300 m. So these panes break into speckle from about 200–250 m, which
    covers the whole view from Pitt's upper campus and Bigelow Blvd, and the LOD1 shell reuses the same geometry.
  - The same defect was high on the Cathedral of Learning review.
- **Fix:** never lay a pane over a face.
  - Either cut the openings out of the massing walls: rebuild `M_Boxes`, `M_Top`, `M_Base` and `M_BandRibbon` side faces
    as coplanar tiles (wall up to the opening, the glass quad in the wall plane, wall above). The registry/tiling approach
    from `cathedral_of_learning/src/facades.py` works here.
  - Or keep the massing and push every recessed pane ≥ 0.25 m back into a real reveal, with the opaque wall face removed
    behind it.
  - Re-run the backwards ray-cast: 0 glass faces should have an opaque face < 0.2 m behind.

**2. The window boxes are staggered in a checkerboard; the real ones stack in the same columns on every floor and have solid precast fronts.**
- **Where:**
  - All `F_*_Boxes`, `F_*_Glass` and `F_*_Frames` on floors 4–7.
  - `src/facades.py`: `boxed = (fl % 2 == 0) == pair_slot` boxes the pair slots on floors 4/6 and the wide and corner slots
    on floors 5/7 (72 boxes).
  - Each box is a 0.95 m sill, a 0.40 m head and a 1.65 m glass front 0.3 m inside the box face.
- **Evidence:**
  - Street View Nov 2024, 130 N Bellefield pano looking up at the east face (yaw ≈ 262°, pitch −38°): all five rows above
    the heavy slab repeat the same sequence at the same x positions. The sequence is corner box, recessed framed window,
    projecting box, recessed window, and so on, so a box sits over a box on every floor.
  - The NE pano (north face, oblique) reads as continuous vertical stacks of projecting boxes between the angled fins.
  - Google 3D, east front (look 251°): light box faces in slots 0, 2, 4, 6 (the corners and the wide slots) on every
    row, and dark recessed glazing in the pair slots 1, 3, 5.
  - The projecting boxes have light solid concrete fronts almost a full storey high, with only narrow glazed slits at their
    cheeks. The real glazing is the full-height framed windows in the recessed slots, each with a sill ledge.
  - The model gives the opposite read: glass in front of every box (`eye_E_head`, `eye_N`, `obl_*`).
- **Fix:**
  - Box the same slots on every floor: the wide and corner slots, i.e. `boxed = not pair_slot` for every floor. Confirm the
    phase on the Google 3D east oblique.
  - Make each box front a solid precast panel (MAT_Concrete) from the floor line to about 0.15 m under the next floor's
    ledge, with a narrow glazed slit (≈ 0.15–0.25 m) at one or both cheeks set back ≥ 0.25 m.
  - In the pair slots, put full-height recessed glazing (floor + 0.3 to head − 0.25) with a light sill ledge. Respect
    defect 1: no pane over a face.
  - Keep the corner wraps as boxes on every floor. Expect about the same triangle count.

### MEDIUM

**3. The top floor is a continuous glass ribbon; the real top floor repeats the panel/window rhythm.**
- **Where:** `F_*_Glass` and `F_*_Frames` at `TOPWIN` 36.90–38.90 on the CORE line, all slots, all four faces.
- **Evidence:**
  - In Street View (as in defect 2) the top row under the roof edge shows the same light panels and framed windows, in the
    same columns, as the four rows below. It reads as a fifth row, flush with the CORE line per the lidar (the 36.3 ring is
    the top of the 4th box row).
  - The fins rise past it as teeth.
- **Fix:** on 36.3–39.5, put solid light panels (≈ 0.10 m proud of CORE) in the box columns and framed windows in the pair
  slots, matching the floors below. Keep the fins to 38.6 and the coping.

**4. East approach: the central stair to the doors is missing, and the switchback ramp sits where the stair is.**
- **Where:**
  - `F_E_Ramp` / `F_E_RampRails`. Run 1 foot at v −2.6, u 23.1–24.7; run 2 at u 21.25–22.85; the middle wall at u 22.85–23.1;
    the rear wall at u 21.0–21.25, v −1.0..9.9, top 15.1.
  - Together they fill u 21–25 across the door axis (doors at u 16.25, v −0.1..2.7).
- **Evidence:**
  - Street View, 130 N Bellefield (yaw 255° and 215°): a straight concrete flight rises west from the sidewalk directly to
    the glazed doors. It has cheek walls and handrails, and at least 7 risers are visible above the cheek top. It sits
    between the EXIT block (south) and the ramp.
  - The ramp's entry is just north of the stair's north cheek wall, and its walls rise toward the north (the ENTER garage).
  - In the model the 15.1 m rear wall hides the doors from the sidewalk (`eye_E_head`, `eye_E_entrance`). A visitor can
    only reach the door through a 38 m switchback that starts south of the door.
- **Fix:**
  - Add a straight stair on the door axis, about v −1.0..1.6 (2.4–2.6 m wide, centred on the doors), from the sidewalk
    (DEM 12.0–12.2 at u ≈ 25) up west to the 14.05 landing at u ≈ 21. That is 11–12 risers ≤ 0.17 m with 0.30 m treads,
    precast cheek walls 1.0 m over the nosing line, and bronze rails both sides plus a centre rail. Collider risers must
    stay ≤ 0.35 m.
  - Re-plan the ramp so it starts just north of the stair cheek (v ≈ 1.9) and rises north. It can turn at v 8.3–9.9 and
    finish on the north terrace (14.05, u 19.35–21.25, v 3–9.9), which already links to the landing. Keep it ≤ 1:10 where
    the length allows.
  - Remove the walls that now cross the stair and the door axis (rear wall v −1.0..1.6, top platform south guard). Keep the
    EXIT block where it is.
  - Re-run the walk test from the sidewalk via the stair and via the ramp. The approach must reach the sill and stop at
    the glass.

**5. The "EXIT" opening is a vehicle roll-up door, not a pedestrian door.**
- **Where:** `F_E_ExitDoor`: a 1.0 × 2.15 m bronze leaf at u 22.2, v −5.0..−4.0, sill 11.96, with `SIGN_1` above.
- **Evidence:** Street View, 130 N Bellefield (yaw 215°): directly under the EXIT plate is a grey roll-up garage door,
  about 3 m wide and 2.4 m high, flush with the sidewalk. It is the garage exit, paired with the ENTER door north of the ramp.
- **Fix:** replace the leaf with a roll-up door built like `F_E_GarageDoor` (slats in `DOOR_DETAIL`, one collider panel in
  `ENTRANCE`) across v ≈ −5.9..−2.9 on the u 22.2 face, sill at the sidewalk (≈ 11.95). Add jambs and a head in the exit
  block, and centre `SIGN_1` above it.

**6. East base piers: the two beside the doors should be vertical; the real raked pier is at the SE corner.**
- **Where:**
  - `F_E_Base`: the raked piers at `PIER_V` v −2.975 and 3.4. Each foot is u 16.2–17.05 at 14.05, leaning out to
    u 17.3–18.15 at 20.5.
  - Each continues as a pilaster in front of the band. There is no pier at the SE corner.
- **Evidence:**
  - Street View head-on (yaw 255°/262°): the two columns either side of the entrance are vertical square piers. They run
    from the landing straight up through the band and the clerestory ribbon to the heavy slab.
  - A third vertical pier stands further north.
  - The only raked pier on this front is a large diagonal one at the south end. It rises from the top of the EXIT block to
    the band's SE corner (also seen in the 215° view and the SE 3D oblique).
  - The north-face raked piers are right and should stay.
- **Fix:**
  - On E, build the `PIER_V` piers as vertical boxes (0.8 × 0.85 m, in front of the base wall, 14.05 → 23.32).
  - Add a raked pier at the SE corner: foot on the exit block / plinth near u 18.6–19.4, v ≈ −8.5; head under the band
    soffit at the corner (u ≈ 17.4–17.9, v ≈ −10.5).
  - Check the NE corner from the church-side pano before adding a mirror one.

### LOW

**7. The fins are flat 0.30 m slabs; the real fins are wedges (pointed in plan).**
- **Where:** `F_*_Fins` (`fin.box(sf ± 0.15, −0.02 … wout + 0.4)`), 23.3–38.6.
- **Evidence:** in Street View the roof teeth and the fins read as angled, pointed blades. The SE and NE 3D obliques show a
  sawtooth edge.
- **Fix:** build each fin as a `hexa` that tapers from 0.30 m at the wall to about 0.05 m at the tip (same tips, same
  tops). It costs almost no triangles.

**8. The garage door bottom is buried 0.2–0.35 m.**
- **Where:**
  - `F_E_GarageDoorPanel` / `F_E_GarageDoor`: sill `z_gd` 12.79, from `dem_at(20.0, 11.65)`.
  - `REF_terrain` at the face (u 19.2–19.5, v 10.4–12.5) is 13.00–13.14.
- **Fix:** take the sill from the terrain at the door face (≈ 13.05), or note a driveway regrade for the landscape pass.

**9. The roof coping has 0.25 m stubs at the four corners.**
- **Where:** in `F_*_Boxes`, each face's coping runs s −0.30..L, w −0.25..0.05, so it overshoots the next face's coping
  line. For example, at the SE corner `F_E_Boxes` reaches v −10.75 while the S coping face is at v −10.5 (u 16.95–17.25,
  z 39.2–39.72). The next coping then stops at CORE.
- **Fix:** run each coping s −0.05..L + 0.25 (or mitre it) so the corners close without a stub.

**10. Unverified parts (from NOTES), unchanged here:**
- The west-side DSM strip at 17.2–18.9 (u ≈ −20, v −3..10; 5 lidar-only cells). It has no street access and I couldn't
  see it in Street View or the 3D views I took.
- The W and S raked-pier positions, which are assumed to repeat the north rhythm.
- The main door: Street View suggests a narrower glazed pair (≈ 2 m plus sidelights) rather than four 0.7 m leaves.
- None of these needs a change unless a photo contradicts the model.

### Not defects / accepted

- The manifest needs `"cmu": false` (University of Pittsburgh), as NOTES says.
- The IoU waiver is justified: trees and the west strip (see the Scale row). Use the current lidar-only count.
- The coplanar overlaps the scan reports are concrete on concrete with the same normal: fin bottoms on `M_Slab`, the
  36.25–36.3 strip of the ledge on `M_Top`, and the corner side-glass frames (0.22 m²). They can't flicker visibly.
- Collider:
  - 11,786 tris, built exactly ("relief-dropped", no collapse), and the hole probe found 0 holes.
  - The main door glass collides, so the walk stops at the door.
  - The ramp and terrace surfaces are continuous with no lip.

## Fixes after review (export pass)

All in `src/facades.py` (re-runnable; the pre-fix script is kept as `src/facades_preexport.py.bak`). Audit:
`src/_audit.py` (read-only) writes `renders/review/audit_after_fix.json`. Check renders are in `renders/fix/`.

| # | Defect | Fix |
|---|---|---|
| 1 (high) | Glass 3-5 cm in front of opaque massing (286 faces, 786 m²) | The window-wall massing moved back behind the glazing: `M_Top` / `M_Boxes` 0.30 behind CORE, `M_Base` 0.35 behind the base wall, `M_BandRibbon` 0.30 behind the clerestory glass, `M_Plinth_E` now runs under the door glass, `M_Exit_E` 0.5 behind its face. The visible wall planes are facade geometry: box columns and top-floor panels built back to the inset massing, and the base walls tiled around their window and door holes with full-depth reveals (`tile_wall`). The massing is still closed, so it is still the shadow proxy (180 tris). The backwards ray-cast now finds **0 of 244 glass faces** with an opaque face within 0.2 m behind them. On the pre-fix model the same check reproduces the review's 786 m². |
| 2 (high) | Checkerboard boxes with glass fronts | Boxes now stack in the same columns on every floor: the wide slots between fin pairs and the corner slots. Each box is a solid precast front a full storey high, with a 5 cm joint between stacked boxes and 0.20 m glazed slits at the fin cheeks, set 0.35 m back. The pair slots carry full-height framed glazing on the CORE line (2 lights) with a 0.20 m sill ledge and a slab-edge head. The corner boxes wrap the corners on every floor. 80 boxes in all. |
| 3 (medium) | Top-floor glass ribbon | The top floor repeats the rhythm: solid panels 0.10 proud of CORE in the box columns, framed windows in the pair slots, the fin teeth kept to 38.6. |
| 4 (medium) | No central stair; the ramp hides the doors | The stair is on the door axis at v -1.0..1.6: 12 risers of 0.1625 with 0.30 treads, from the sidewalk (12.10) at u 24.3 to the 14.05 landing at u 21.0. It has an apron to the sidewalk, cheek walls (a solid end beside the landing on the south) and bronze rails on both sides plus a centre rail on posts. The ramp now starts just north of the stair (v 1.85, 12.20) and rises north along the street to a turn at v 8.3-9.9 (13.18). It then comes back south to a top platform beside the landing (v 1.85-3.0). The walls that crossed the door axis are gone. The ramp slope is about 1:6.7: the 1.85 m rise has only about 12 m of run between the stair and the garage drive, so 1:10 is not possible on this plan. Walks over the collidable meshes and REF_terrain (BFS, step ≤ 0.36, 1.7 m headroom): via the stair, 11.4 m, max step 0.163, reaches the door glass at 14.05. Via the ramp with the stair blocked, 20.8 m, max step 0.085. |
| 5 (medium) | EXIT is a pedestrian door | It is now a roll-up door 3.0 × 2.4 m across v -5.9..-2.9 on the u 22.2 face. The sill is at the sidewalk (11.98). It has slats in `DOOR_DETAIL`, a collider panel `F_E_ExitDoorPanel`, and jambs and a head in `F_E_ExitBlock`. `SIGN_1` "EXIT" is centred above it. Walk from the sidewalk: 5.6 m. |
| 6 (medium) | East piers raked; no SE raked pier | The `PIER_V` piers on E are vertical 0.8 × 0.85 boxes from the landing (14.05) to the slab (23.32). There is a new raked pier `F_E_SEPier` from the plinth at u 18.6-19.4, v -8.9..-8.1 up to the band soffit at the SE corner (u 17.1-17.9, v -10.95..-10.15). The north and other raked piers are unchanged. The NE corner was not checked, so it has no mirror pier. |
| 7 (low) | Flat fins | Each fin is now a wedge prism: 0.30 thick through the box layer, tapering to 0.05 at the tip 0.4 m beyond the box faces. Same tips and tops. |
| 8 (low) | Garage door buried | The sill is at 13.05 (terrain at the door face). The door and collider panel are 0.20-0.25 m inside the jambs, and the block face behind them is 0.45 back. |
| 9 (low) | Coping corner stubs | Each coping runs s 0.35..L+0.15 at w -0.35..0.15, so the four corners close exactly. |
| 10 (low) | Main door | The doors are a glazed pair with sidelights (opening v -1.1..1.7, 2.8 m) and a transom. They are on the axis of the bay between the two vertical piers, so the stair the review asked for (v -1.0..1.6) lands on them. That puts one glazed panel either side (v -2.35..-1.45 and 2.05..2.8). The high strip over the doors moved with them. The west DSM strip is still unmodelled. |

**After the fixes:**
- Size: 11,620 visual tris (11,596 packed), 5 visual primitives, 6 materials (sign panels are separate nodes).
- Shadow proxy: 180 tris, from the massing.
- Collider: 10,198 tris, relief-dropped, not collapsed.
- `hero.mjs verify`: roof median 0.03, p95 0.15, bias -0.02, 0 model-only cells. `iou_lidar_tolerant` is 0.8605, with 168 lidar-only cells; it was 0.8644 with 163. The 5 extra cells are where the old 15.1 m ramp rear wall stood across the planter-tree crowns. It passes with the tree waiver.
- Pack: ok, 392.9 kB.
