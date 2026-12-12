# Holy Spirit Byzantine Catholic Church: independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model, and I changed nothing in it. The .blend was never saved:
every probe and render ran from scripts in Blender `-b` with no `save_mainfile`. Scripts, all in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, bounding-box coplanar scan and lidar-only
  classification. It is adapted from the beeler_5111 review (frame TH 35.2°, no origin offset). Output: `audit.txt`,
  `lidar_only.json`.
- `probe.py`: exact coplanar test, material slots, mosaic normals, degenerate faces and walkable tops at every
  entrance. Output: `probe.txt`.
  - The coplanar test takes each triangle centroid, measures its distance to the other face's plane, and checks it
    falls inside that triangle.
  - Note: a first version compared n·p about the world origin. Because `|p|` is about 300 m, it reported
    false hits 2–4 cm apart. This is fixed.
- `probe2.py`: plane dumps at the nave window, the transept corners, the tray cornice and the rectory rim.
- `multi.py`: renders (WORKBENCH, REF hidden except the terrain):
  - `top` and 8 obliques, `obl000`–`obl315`;
  - Street View spots on Fifth Ave and the corner: `sv_s_front`, `sv_s_mid`, `sv_dev`, `sv_corner`, `sv_clyde`;
  - entrances: `w_entry`, `s_entry`, `s_ramp`, `domes`, `n_entry`, `rect_front`;
  - the lot and east side: `n_lot`, `n_lot_e`, `e_side`.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `holy_spirit_byzantine`).

Frame: NOTES.md frame, TH 35.2° CCW from east, `x = u cosTH − v sinTH`, `y = u sinTH + v cosTH`. `u` runs along the
nave (W mosaic front → E end) and `v` along the transept (Fifth Ave S → north lot). The rectory has its own frame,
27.5°, written (p, q) as in `massing.py` `pq_to_uv`.

Evidence:
- `hero.mjs verify` and `hero.mjs stats`, both re-run. They are identical to the facade pass.
- Raw lidar `src/_pts.npy`: rectory edge sections in its own frame (below).
- Google imagery, viewed only (nothing saved or traced):
  - Street View, Fifth Ave in front of the S transept, heading 325 (pano 2026). It shows the whole S side, the domes,
    the ramp and the rectory.
  - Street View at the Fifth / Clyde corner, heading 50. It shows the mosaic front.
  - The Maps place photo of the mosaic front.
  - Maps satellite top-down.
  - The north lot has no Street View, so the north side is still checked against the lidar only.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | `iou_lidar_tolerant` 0.9746, roof median 0.106 m, p95 0.196 m, 0 model-only cells. Every target is met. Ridge 17.01 (point median 16.95); the crossing, nave and transept plans follow the lidar edges (OSM is ~1 m off, correctly ignored). Apex crosses 19.3 / 19.6 / 19.5 match lidar tops. The 27 lidar-only cells are all outside the outline: 8 low shrub cells on the S lawn (u 218–222, v 181.5–184, 3.0–3.8 m), 7 multi-return + 7 sparse "solid" cells N of the N transept (u 216–224, v 218.6–221, 1–4 pts per cell = tree crowns over the lot edge), 1 at the N porch steps (u 211.2, v 214.4, 2.7 m), 5 DSM-only. None is church structure. |
| Massing | 4 | The cross plan, 20° gables at equal ridge height, the trays with three domes each, the hipped sacristies in the E re-entrant corners, the chimney and the attached rectory all match the satellite view and Street View. All 24 massing solids are closed with positive volume. **Deductions, both on the rectory** (defects 2 and 3): its roof edge is modelled as a vertical parapet where the real one is a sloped, overhanging mansard skirt. Its front is one straight line where the lidar shows a break. |
| West (mosaic) front | 2 | **Right:** geometry and proportions: three round arches, the centre one taller, rising from the canopy; flat canopy; landing; 9-riser stair between cheek walls; globe lamps; apex three-bar cross. **Wrong:** this is the building's signature view and it reads wrong. The gable is built as pale grey `MAT_Limestone`, but the place photo and the corner Street View show **buff brick** like the rest of the church (with pale trim only). The mosaics are one flat pale gold (0.86, 0.79, 0.64) that reads as blank stone panels, while the real triptych is a strongly coloured gold/blue/red field (defect 1). The real canopy carries small free-standing crosses on its top edge, not relief crosses on the fascia (defect 5). |
| South / Fifth Ave side (nave S + S transept) | 4 | Matches the Fifth Ave Street View closely: <br>• corner pilaster, blank west bay, 3 round-headed windows between pilasters and downpipes; <br>• the 3-arch-per-bay corbel frieze; <br>• the great 4-light window over the tray, two blind arches, three onion domes with crosses on the tray; <br>• the 8-riser stair with rails and the railed ramp to the E. <br>**Small deviations:** <br>• the brick reads darker and greyer than the real light yellow-buff (defect 6); <br>• the domes are egg-shaped, without the drum and neck pinch (defect 7); <br>• the ramp is an approximation of the real double run toward Fifth Ave (defect 13). |
| North side & N entrance | 3 | It mirrors the S side, which is plausible and consistent with the lidar (tray + 3 domes, cross top 19.5). The taller base on the 2.0 lot grade is correct. Nothing could be checked in imagery: no Street View, and trees hide it. Doors at lot grade under a 7.4 m blank stone block is a guess (NOTES says so). |
| East end & rectory | 3 | **East end:** the gable, chimney, sacristies and sacristy door read right. **Rectory:** the mass and height are right (flat roof 10.6). But: <br>• the edge is a vertical pale band flush with the brick, and it z-fights with the wall (defect 2); <br>• the window pattern is paired 1.0 × 1.5 sashes, where Street View shows tall single sashes in groups of 2–3; <br>• the front break is missing (defect 3); <br>• the base course on the sloping E side is a staircase of 3 m blocks (defect 8). |
| Roofs | 4 | Pitches, ridge rolls, the crossing valleys, the sacristy hips, gutters and rake coping are good. **Defects:** the chimney cap z-fights the chimney top (defect 4); the rectory edge (defect 2). |
| Ground contact | 5 | BURIED list empty (no glass below grade). Every skin goes 0.33–0.8 m below the DEM. Door sills sit on their landings: <br>• west 5.9 = `M_WestLanding` 5.9; <br>• south 5.9 = landing 5.9; <br>• north 2.095 stoop + door; <br>• rectory 4.6 landing; <br>• sacristy 4.535 stoop. |
| Entrances & street (walkability) | 4 | All five entrances from NOTES are present, at the right places and levels. **Risers:** <br>• west: 9 × 0.181 (tops 4.27 → 5.72, then landing 5.9); <br>• south: 8 × 0.183 (4.43 → 5.72 → 5.9); <br>• rectory: about 0.07 + 0.07; <br>• N stoop and sacristy stoop: 0.15. <br>**Ramps:** 1:12, so walkable. **Rails:** no rail or lip blocks a door. But all rails are `cm_collide = 0` (`RAIL_DETAIL`), so a player can walk off the ramp side or through the stair rails (defect 10). The N door level is unverified. |
| Model quality (web) | 4 | Budgets: <br>• 13,917 / 60k tris, 8 / 8 materials; <br>• SHADOW 1,560 / 3,000; COLLIDER 10,505 / 16,000. <br>Materials: glass is only `MAT_StainedGlass` (double-sided); no `None` slots or unassigned faces. Windows are knifed cleanly into the massing (glass on the wall plane, lead 4 cm proud; no glass over a wall). Real visible z-fights: the rectory rim band (defect 2) and the chimney cap (defect 4). The rest of the exact hits are same-material or inward back faces against a wall. 2 zero-area triangles in `M_Rectory` (defect 9). |
| Signs | n/a | There is no lettering on the building in any imagery. The parish notice board on the W lawn (place photo, Street View) is free-standing, so it belongs to landscape. No `SIGN_` panel is needed. |

## Lidar metrics

`hero.mjs verify holy_spirit_byzantine` (re-run; unchanged):

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.9746 | ≥ 0.97 ✔ |
| roof_residual_median_abs | 0.106 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.196 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.103 m | (DSM max-of-cell on the 20° slopes, NOTES) |
| cells_lidar_only_beyond_1m | 27 | all vegetation / DSM-only (see scorecard) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| model_max_z / dsm_max | 19.6 / 18.81 | thin crosses over the cell max |

**Rectory edge section.** Lidar in the rectory frame, p 203–212, z > 6, plotted against the distance from the
modelled S wall line q0 209.6. Negative distances are outside the wall.

| Distance from q0 | Lidar z |
|---|---|
| −0.75 | 10.64 |
| −0.5 | 11.14 |
| −0.25 | 11.72 |
| 0 to +2.75 | 11.76–11.9 zmax, over a flat roof median of 10.63 |

The E edge shows the same pattern. This is a steep sloped skirt that overhangs the wall by about 0.7 m down to an eave
at about 10.6, which is the mansard in Street View. It is not a vertical parapet flush with the wall.

**Rectory front line.** The q_min of returns with z > 9, per 1 m of p:

| p | q_min |
|---|---|
| 207–209 | 209.0–209.5 |
| 210–213 | 210.7–212.0 |
| 199–206 | 210.3–213 (mixed with the link and trees) |

## Prioritized defects

### HIGH

**1. The mosaic (west) front reads as a grey stone wall with blank panels. It should be buff brick framing a
coloured mosaic triptych.**
- **Where:** `src/facades.py`, the WEST (MOSAIC) FRONT block.
  - `FACADE_W` piers (`pier()`), `arch_fill_to` spandrels, the sill strips and door-zone piers (all `LIME`).
  - The massing touch-up that recolours the `M_Nave` / `M_NaveRoof` west gable faces (u 185.8) to `MAT_Limestone`.
  - `MAT_Mosaic` colour (0.86, 0.79, 0.64), used for the three panels in `WINDOW_DETAIL` at u 185.72, v 195.0 / 199.6
    / 204.2, about 26 m² each.
  - World position: about (36.8, 270.2), facing the Fifth / Clyde corner.
- **Evidence:** the Maps place photo and the corner Street View (heading 50). Around and between the arches the
  wall is the same tan buff brick as the nave; only the coping, the arch outlines and the canopy are pale. The three
  mosaics are saturated multicolour (gold ground, blue and red figures) and dominate the front. Renders: `w_entry`,
  `sv_corner` and `obl045` show a pale grey wall with near-white panels.
- **Fix:**
  - Build the `SKIN` slab pieces (`pier`, `arch_fill_to`, the sill strips, the door-zone piers and lintel) in `BRICK`.
    Keep `LIME` for the archivolt rings, rake coping, canopy and cheek walls.
  - Drop the west-gable recolour of `M_Nave` / `M_NaveRoof` (or point it at `MAT_BuffBrick`).
  - Give `MAT_Mosaic` a deep gold that reads as mosaic at a distance, e.g. (0.80, 0.60, 0.26), roughness 0.35. A
    small metallic of about 0.2 would also help.
  - The material budget is 8 of 8, so don't add materials. Don't paint figures or lettering.
  - The verify numbers are unaffected.

### MEDIUM

**2. The rectory roof edge is a vertical pale parapet flush with the walls. In reality it is a sloped, overhanging
mansard skirt. The flush faces also z-fight in a 0.2 m band all round.**
- **Where:** `src/massing.py`: `M_RectoryRim_S/N/W/E`, which are boxes at z 10.4–11.75, `rim_w` 0.4 inward, in
  `MAT_Limestone`.
  - Their outer faces lie in the `M_Rectory` wall planes, and the walls rise to 10.6.
  - Brick and limestone are therefore coplanar over z 10.4–10.6 along about 60 m of perimeter. Examples: the S face at
    u 226.9–240.6, v 179.0–180.8, world about (85–93, 280–286), and the N and E faces (`audit.txt` COPLANAR 35/20/18).
- **Evidence:** the lidar edge section above (top 11.75 at the wall line, down to 10.64 about 0.75 m outside it).
  Street View from Fifth Ave shows a pale grey, steep, standing-seam mansard band with an eave overhang over both
  storeys. The satellite view shows a light perimeter band around a darker flat roof.
- **Fix:** replace each rim box with a sloped skirt solid, per side in the rectory frame:
  - top (inner) edge at 11.75, 0.1 m inside the wall line;
  - bottom (outer) edge at 10.55, 0.7 m outside the wall line;
  - a flat soffit back to the wall at 10.55;
  - a back face down to the 10.6 roof. Mitre the corners (four trapezoid prisms), or build one hollow frustum ring.
  - Material: reuse an existing one, because the budget is 8 of 8. `MAT_DomeSilver` (pale metal) matches the
    standing seam best; `MAT_RoofShingleGrey` is the second choice.
  - This removes the z-fight band and matches the lidar edge. Lidar-only cells may drop slightly, so re-run
    `verify`. The shadow proxy follows automatically.
  - In `facades.py`, keep the upper window heads (9.65 + 0.2 lintel) below the 10.55 eave. They already are.

**3. The rectory front and windows are simplified.**
- **Where:** `M_Rectory` S face (Fifth Ave), rectory frame q0 209.6, and the `FACADE_RECTORY` / `WINDOW_DETAIL`
  windows from `rect_window(fr_S …)`.
- **Evidence:**
  - Lidar: the front is not straight. The eave returns reach q 209.0–209.5 only over p 207–209 and stand at q
    210.7–212.0 over p 210–213, a set-back of about 1.5–2.5 m.
  - Street View: the front breaks, with a separate mansard section and a small sloped canopy at the re-entrant corner.
  - Street View: the windows are tall single sashes (about 0.9 × 1.7 m) in groups of 2–3 per storey. The upper row
    reads about 2 + 3 + 2. The model has 1.0 × 1.5 windows set in pairs.
- **Fix:**
  - Run `src/grid.py` over the rectory at 0.5 m in its own frame to confirm the recess. If it holds, step the S face
    back over that p range (one extra notch in the `M_Rectory` outline) and carry the mansard skirt (defect 2) round
    it.
  - Re-space the front windows as single sashes, 0.9 wide, sills 5.3 / 8.1, heads 7.0 / 9.8, grouped as in Street
    View.
  - Move the front door under the sloped canopy if the recess confirms it.
  - If the lidar is too noisy for this, leave the outline and only re-space the windows. Note it in the manifest.

### LOW

**4. The chimney cap top is coplanar with the chimney top.**
- **Where:** the `TRIM_DETAIL` cap is `plan_box(CHIMNEY ± 0.08, top − 0.2 .. top)` at 17.7. `M_Chimney` also tops out
  at 17.7. The overlap is u 226.8–228.4, v 197.9–200.8, world about (61.5, 296.6), limestone against brick (`probe.txt`,
  about 4.5 m²).
- **Fix:** raise the cap to `top − 0.18 .. top + 0.03` (17.52–17.73). This is lidar-neutral.

**5. The west canopy crosses are wrong.**
- **What:** the photo and Street View show small free-standing crosses (about 0.4–0.5 m) standing on the canopy's
  top front edge. The model has relief crosses on the fascia: `relief_cross(TD, fcan, …)`, five at v 197.5–201.7,
  u 184.0.
- **Fix:** replace them with five small crosses built with `three_bar_cross` or a plain-cross box pair, h about 0.45,
  standing on z 9.4 at u 184.15, in `CROSS_DETAIL`.

**6. The brick tone is too dark.**
- **What:** `MAT_BuffBrick` (0.70, 0.58, 0.42) renders khaki/tan. The Fifth Ave Street View shows a light
  yellow-buff, about (0.80, 0.69, 0.50).
- **Fix:** lighten the colour. The runtime shares materials by name *and* colour, so other heroes are not affected.

**7. The onion domes are egg-shaped.**
- **Where:** `M_Dome_S1..3` / `M_Dome_N1..3`, 16 sides.
- **What:** the profile goes straight from the 9.35 tray to a bulb. Street View shows a short drum and a pinched neck
  under each bulb.
- **Fix:** add a drum ring (r ≈ 0.55 × r_max, 0.2–0.3 m tall) and pinch the neck to about 0.45 × r_max above it.
  Keep the bulb maximum radius and the lidar tops (10.67 / 11.5 / 10.67, and N 10.67 / 11.47 / 10.69). The tris stay
  small.

**8. The rectory base course climbs the slope as a staircase.**
- **Where:** `water_table(FR_, fr_E, …)` with `step=3.0`.
- **What:** on the sloping E side (grade about 4.3 → 2.0) the 3 m segments step down as visible blocks (`sv_dev`,
  `e_side`).
- **Fix:** in `water_table`, use the grade at both segment ends, so each segment is a sloped `ext_wz` profile (a quad
  whose top follows the grade). Alternatively, use `step=1.0` on the rectory and sacristy sides.

**9. There are two zero-area triangles in `M_Rectory`.**
- **Where:** faces 110 and 134 at rectory E face, u 241.79, v 188.17, z 5.35 / 8.15. They are knife leftovers at the
  E window sills.
- **Fix:** run `bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)` after `remove_doubles` in `knife_panes`.

**10. The rails do not collide.**
- **What:** `RAIL_DETAIL` is `cm_collide = 0`, so the ramp rails and the stair rails at the S entrance are
  walk-through. A player can step off the ramp's open side, which is up to about 1.4 m above the lawn near the top of
  run 1.
- **Fix (optional):** leave the rails visual only, but add a thin invisible-to-render collider curb along the ramp's
  outer edges. Alternatively, move the ramp rail posts' top rail into a colliding collection. It must never cross the
  ramp or stair path itself.

**11. The north side and north entrance are unverified.**
- **What:** this is lidar only. The model has doors at lot grade (2.095) under a 7.4 m blank stone block, and the N
  nave side mirrors the S side.
- **Fix:** none now. Say so in the manifest `note`. The low lidar returns at u 209–213, v 213–216.5 (z 3.4–5.6),
  probably a stair or wall, go to landscape.

**12. The nave walls sit on the lidar roof edge.**
- **What:** NOTES suggested setting the long walls 0.2–0.3 m inside the roof edge to give an eave. The facade pass
  kept them flush and implies the overhang with the 0.12 m frieze band and the 0.2 m gutter. This reads correctly
  at street level.
- **Fix:** none required.

**13. The ramp layout is approximate.**
- **What:** satellite and Street View show the railed ramp leaving the S landing's east side and running as a
  double (switch-back) ramp toward Fifth Ave. The model has run 1 east along the front (u 219.2 → 224.9) and run 2
  south at u 224.9–226.4 to v 168.7. The footprint is close.
- **Fix:** optional. Turn run 1 into a second parallel southward run beside run 2, so there are two 1:12 runs side by
  side, joined by a landing at the far end. Otherwise leave it as is.

**14. Site items for landscape and integration, not this hero.**
- **Landscape:**
  - the wooden three-bar cross on the S lawn (Street View);
  - the parish notice board on the W lawn by the steps;
  - the brick corner plaza and its lower flight;
  - the shrub beds along the S nave and porch (the lidar-only cells);
  - the walk from the S stair foot (xy 72.5, 272.1) and the ramp foot (xy 87.1, 267.9) to the sidewalk;
  - the path from the N doors to the lot.
- **Integration:**
  - The rectory is not in OSM and no procedural building covers it, which `public/data/buildings.json` confirms. So
    nothing needs hiding and the manifest has `hideProcedural: []`.
  - Run `tree_hero_clash.py --hero holy_spirit_byzantine`. The lot-edge trees N of the N transept (u 216–224, v
    218–221) stand close to the N porch and sacristy.

## Notes for the export lane

- **Fix order:**
  1. Defect 1 (`facades.py` west front materials and `MAT_Mosaic` colour).
  2. Defect 2 (`massing.py` rectory mansard skirt).
  3. Defect 3: check the recess with `grid.py` first, then the windows.
  4. Defects 4–9.
  `facades.py` re-runs `massing.py` in-process, so one run of `facades.py` saves everything.
- **Checks after the fixes:**
  - `renders/review/probe.py`: no `NONESLOT` / `NONEFACE`, no `DEGEN`, and no EXACT_COPLANAR line for the
    chimney.
  - `renders/review/audit.py`: BURIED stays empty, and the `M_Rectory` / `M_RectoryRim_*` COPLANAR lines are gone.
  - `hero.mjs verify`: all targets should still hold. The skirt adds about 0.7 m of eave the lidar already sees.
  - `stats` (still 8 materials), `export`, `pack`.
- **Manifest:**
  - name "Holy Spirit Byzantine Catholic Church", `cmu: false`, `hideProcedural: []`;
  - sources: fatherpitt.com/?p=12571, catholicliturgicalarts.blogspot.com (mosaic, Rudolph Rohn), gcatholic.org
    church 17311, USGS 3DEP lidar, OSM. Google imagery is reference only.
  - viewpoints:
    - Fifth Ave in front of the S transept, about u 216, v 160, heading 325 world;
    - the Fifth / Clyde corner on the mosaic front, about u 166, v 196, heading 50 world.
  - note: N side and N entrance from lidar only; rectory included because it is physically attached and absent from
    OSM.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted in `src/massing.py` and `src/facades.py` (pre-fix copies: `src/*_preexport.py.bak`); re-run
`facades.py` (it re-runs the massing in-process) to rebuild. Check renders: `renders/export/` (review `multi.py` views,
render lock held).

- **West (mosaic) front (high): fixed.** The skin slab (piers, spandrels, sill strips, door-zone piers and lintel) is
  `MAT_BuffBrick`; the archivolt rings, rake coping, canopy and cheek walls stay limestone. The limestone recolour of the
  M_Nave / M_NaveRoof west gable faces is gone. `MAT_Mosaic` is now deep gold (0.80, 0.60, 0.26), roughness 0.35,
  metallic 0.2. Still 8 materials; no figures or lettering faked.
- **Rectory roof edge (medium): fixed.** The four rim boxes are replaced by `M_RectorySkirt_1..6`, one closed solid per
  wall, mitred at every corner (outer and re-entrant): foot 0.45 m outside the wall at 10.55, flat soffit, top 11.75 from
  0.1 to 0.35 m inside the wall line, inner face down into the 10.6 roof. `MAT_DomeSilver` (pale metal). No coplanar
  brick / stone band any more.
- **Rectory front (medium): fixed, and a bigger error found.** Lidar sections at 0.25-0.5 m in the world frame
  (`src/grid.py`-style grids and x / y sections) show the rectory's edges are straight along world x / y, not along the
  27.5 deg min-area frame of pass 1 (edge histograms are sharp at 0 deg and ramped at 27.5 deg). The pass-1 rectangle was
  rotated by 27.5 deg about the true block. The rectory is rebuilt as an L: walls x 78.4..92.2, y 285.9..295.2 plus the
  west bay's front wing to y 281.5 (x 78.4..87.8); the east bay is set back 4.4 m. A sloped canopy (9.05 -> 8.5, one
  corner post) fills the re-entrant corner, as the lidar shows (z 8.4-8.9 at x 88.3..90, y 282.5..285.4), and the front
  door (floor 4.57, two risers) is under it in the set-back bay. Windows are single 0.9 m sashes, sills 5.3 / 8.1,
  heads 7.0 / 9.8; the west bay front has an upper row of 2 + 3 + 2 and a ground row of 2 + 2 + 2. A brick chimney
  (lidar spike 12.3-13.6) sits on the east bay at x 90.2..91.0, y 292.6..294.2, top 13.4. `M_RectoryLink` (flat 9.3)
  fills the gap the lidar shows between the south sacristy's east wall and the rectory.
- **Chimney cap (low): fixed.** 17.52..17.73, proud of the stack top. The rectory chimney cap is done the same way.
- **West canopy crosses (low): fixed.** Five small free-standing three-bar crosses (h 0.45) stand on the canopy's front
  edge at z 9.4 (`CROSS_DETAIL`), replacing the relief crosses.
- **Brick tone (low): fixed.** `MAT_BuffBrick` is now (0.80, 0.69, 0.50).
- **Onion domes (low): fixed.** New lathe profile: a drum at 0.55 r_max, a neck pinched to 0.45 r_max, the bulb's widest
  point still r_max, and the lidar tops unchanged.
- **Stepped base course (low): fixed.** `water_table` builds sloped segments of 1.5 m or less, and the top of each follows
  the grade at both ends.
- **Degenerate triangles (low): fixed.** `knife_panes` runs `dissolve_degenerate` after `remove_doubles`.
- **Rails do not collide (low): fixed.** The rails moved from `RAIL_DETAIL` to `HOLY_SPIRIT_BYZANTINE_RAILS`, which is not
  a detail collection, so the collider keeps them. They stand off every surface, so relief stripping leaves them alone.
  No rail crosses the stair or ramp path.
- **North side lidar-only, ramp layout approximate, site items (low): no geometry change.** All three are stated in the
  manifest note. The site items are handed to landscape and integrate: the lawn cross, the notice board, the corner plaza
  and its lower flight, the shrub beds, the walks, the N path, and the tree clashes.

After the fixes:
- `hero.mjs verify`: ok, every target met. IoU (tolerant) 0.9736, roof median 0.106 m, p95 0.196 m, 0 model-only
  cells, 28 lidar-only cells.
- `hero.mjs stats`: ok. 15,839 tris, 8 materials, SHADOW 2,300 / 3k, COLLIDER 11,327 / 16k, not collapsed.
- `pack --glass-id`: ok. 513.2 kB, 8 meshes / 8 primitives.
