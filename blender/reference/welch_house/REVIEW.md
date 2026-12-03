# Welch House: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model and changed nothing in it. The .blend was never saved: every
probe and render ran from scripts in Blender `-b` with no `save_mainfile`. The scripts are `renders/review/audit.py`
(object audit, buried-glass check, coplanar scan, lidar-only classification, adapted from the Henderson House review;
output in `renders/review/audit.txt` and `renders/review/lidar_only.json`) and `renders/review/multi.py` (renders).
Every render and both Chrome sessions held a `render-lock.mjs` slot (owner `welch_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+29.0°):
`u = x cos + y sin` (along the bar, ENE), `v = −x sin + y cos` (larger v = NNW, Skibo Drive). Model: `WELCH_HOUSE` in
`blender/welch_house.blend` (23 mesh objects, 5,842 tris, 7 materials, `SIGN_1`), built by `src/massing.py` +
`src/facades.py`.

Evidence used:
- `hero.mjs verify welch_house` and `hero.mjs stats welch_house` (re-run; identical to the facade pass).
- `renders/review/audit.py`: bounds of all 23 objects in grid G with their bottoms against the DEM; massing closure
  (9 volumes, 0 non-manifold edges, all positive volume); vertical `*Glass*` faces whose bottom is > 0.15 m under the
  DEM 0.6 m outside them (none); a cross-object coplanar scan; verify's masks re-run to sort each lidar-only cell.
- Raw lidar (`src/_pts.npy`): `src/dsmcheck.py` re-run, and `src/zgrid.py` / `src/demgrid.py` max, min, p50 and DSM
  grids over the NW corner (u 208–232, v −624…−602).
- WORKBENCH renders in `renders/review/` (REF hidden except terrain): `top`, 8 obliques `obl000`…`obl315` (70 m out,
  70 m up; the number is the world heading the camera looks toward), and eye-level `n_front` (the facade pass's N pano
  spot), `n_entr`, `ne`, `nw`, `yard`, `w_gable`, `sw`, `s_face`, `chim`, `se`, `e_gable`.
- Google Maps, Dec 2026, viewed only, nothing saved or traced:
  - satellite top-down over the NW corner (75 m);
  - Street View Sep 2022 from the N pano (40.441268, −79.9396044) at headings 151 (fov 90 and 50, square-on to the N
    face and the entrance), 195 (fov 60) and 225 (fov 75), the last two looking along the N face to the W end.
  - No new view of the S face or the E gable (none exists, as the facade pass found).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | `dsmcheck.py` re-run: the median raw point sits +0.001 m over the model roof planes (p10 −0.02, p90 +0.02, 241 slope cells). Ridge 39.74, `model_max_z` 40.15 vs DSM 40.14. Walls come from wall-face histograms. Tolerant IoU 0.776 misses the gate, but all 166 lidar-only cells are trees, shrubs, or the part of the mechanical enclosure that isn't modelled (defect 1). |
| Massing | 4 | The gabled bar, the S chimney breast with two stacks and the eave notch, and the three S-slope stacks all match the lidar and top-down. The mechanical enclosure is modelled at less than half its real length (defect 1). |
| N elevation | 5 | Street View (heading 151): 12 window columns per row (pair / narrow / triplet / oval / triplet / narrow / pair), 3 rows, and the oval over the entrance all line up with `n_front.png`. On the entrance plane I measured the water table at ≈ 27.67 (model 27.56–27.72), the fanlight top at ≈ 31.28 (31.25), the lintel at ≈ 29.0–29.45 (28.95–29.45) and the surround's top at ≈ 32.7 (32.80). Buff brick over a rubble fieldstone base, two downspouts. |
| S elevation | 3 | Not visible in any imagery (tree belt, no Street View). It mirrors the N columns around the lidar-confirmed chimney breast, which is plausible but unconfirmed. |
| E / W ends | 3 | W gable: the fire escape and the window column match the lidar (sparse returns off the gable) and the facade pass's Street View. The E gable's two columns are assumed (nothing shows it). |
| Entrances | 4 | Position, door / sidelight / fanlight / lintel heights, lamps, green rails and the `WELCH HOUSE` lintel are right. Three things differ: the outer surround is a pointed arch, not a round one; the doors are multi-pane; there is one step too few (defects 2, 3). |
| Roofs | 5 | Grey shingle gable on the points (both slopes ±0.02 m), dark gutters, the chimney notch in the S eave, ridge cap. The three S-slope stacks are at the lidar positions. |
| Ground contact | 5 | BURIED list is empty. Skins go 0.6–2.5 m below the DEM. Fire-escape posts go 0.13–0.16 m into grade. The S face has no basement row where grade is 26.7–27.0, which is right. |
| Model quality (web) | 5 | 5,842 / 60k tris; 7 materials; glass naming ok (`MAT_GlassDark`, double-sided); opaque materials back-face culled; SHADOW 126 / 3,000, COLLIDER 4,367 / 16,000; massing closed; every detail object has `cm_collide = 0`. `SIGN_1` (12 tris, text `WELCH HOUSE`) sits 0.015 m proud of the lintel, facing +v. The few coplanar overlaps are between faces of the same material (defect 5). |

## Lidar metrics

`hero.mjs verify welch_house` (re-run 2026-12-03, unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.171 m | ≤ 0.15 ✘ (DSM max-of-cell bias, below) |
| roof_residual_p95_abs | 0.321 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.166 m | |
| iou_lidar (raw) | 0.6061 | |
| iou_lidar_tolerant | **0.7759** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.767 | |
| cells lidar-only > 1 m | 166 | see below |
| cells model-only > 1 m | 3 | target 0 ✘ (the S half of the mechanical enclosure, real) |
| model_max_z / dsm_max | 40.15 / 40.14 | |

**Roof median 0.171 is the DSM's max-of-cell bias.** On 241 slope cells, DSM − model is +0.26 m, which equals the raw
max − model (+0.26). The raw *median* − model is +0.001. The planes are on the points, so don't lift the roof.

**The 3 model-only cells** (world 488–490, −436; u 215.4–218.1, v −617.9…−619.4) are the S part of the mechanical
enclosure. Raw points there reach 28.0–28.2 (p50 28.1) over a DEM of 25.9–26.3, which is 2.0–2.3 m, just under verify's
2.5 m lidar threshold. The structure is real (Street View, heading 225), so keep it.

My classification of the 166 lidar-only cells (all in the 6 m ring, none inside OSM, no neighbour building;
`renders/review/lidar_only.json`):

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 111 | tree crowns: the S belt between Welch and Henderson, the crowns W of the W gable and off the SE corner |
| solid > 4 m | 33 | 27 smooth crown tops in the same S belt and W crowns (32.7–39.1, 5.2–12 m over grade); 6 the **red-leaved maple E of the entrance** (u 239.9–244.4, v −609…−612.4, top 30.2–30.5; Street View heading 151 shows it there) |
| low (< 4 m) | 18 | **6 the unmodelled E part of the mechanical enclosure** (u 221.5–227.4, v −610.6…−613.1, flat 28.1–28.2, see defect 1); 6 the maple's lower crown; 2 a hedge at u 251, v −609…−610; 3 shrubs off the E gable (u 259–263); 1 a S-belt crown edge |
| DSM only | 4 | interpolation under crowns |

None of these cells is Welch House itself. The waiver reason in NOTES.md is fair once it is updated. Suggested reason: "166
lidar-only cells: 111 multi-return tree cells and 27 smooth crown tops (the S tree belt, crowns W of the W gable and
off the SE corner), 12 the red maple E of the entrance, 5 hedges/shrubs, 4 DSM-only, and 6 the E part of the mechanical
enclosure (src/iou_cells.py, renders/review/audit.py); 3 model-only cells are the low mechanical enclosure, 2.0–2.3 m
over grade, under the 2.5 m lidar threshold." Re-count after fixing defect 1, which should absorb the 6 enclosure
cells.

## Prioritized defects

No HIGH defects. Nothing is buried, floating or mis-scaled, the house massing is on the points, and every budget passes.

### MEDIUM

**1. The mechanical enclosure is less than half its real length: it also runs E along the N face to u ≈ 231.**
- **Where:** `F_MechYard_skin` (`WELCH_HOUSE_FACADE_W`) and `F_MechYard_detail` (`WELCH_HOUSE_TRIM_DETAIL`), built in
  `src/facades.py` lines 697–719 as one box `YU0, YU1, YV0, YV1 = 215.0, 220.0, -619.9, -610.8`, top 28.00. Renders
  `nw.png`, `yard.png`, `obl180.png`.
- **Evidence:**
  - Street View from the N pano: at heading 151 (fov 90) the louvred enclosure's NE corner is about 39° W of
    square-on; at heading 195 it stands beside the small red shrub W of the entrance, in front of the N face's
    W bays; at heading 225 it runs from there W past the NW corner of the house. Intersecting those bearings with its N
    face (v −610.8) puts its E end at **u ≈ 231–232** and its W end at u ≈ 216.
  - Lidar: p50 of the raw returns is 27.7–28.1, max 27.9–28.3, over **u 221–231, v −615…−610.4**. That is the same
    flat top and spread (min 27.0–27.9 inside, an open-topped louvred enclosure) as the modelled part at u 215–220. The
    DSM is 27.8–28.2 over the same cells. DEM 25.5–25.6.
  - Satellite top-down: the square louvred yard with round fan units sits N of the house's W end, beside Skibo Drive.
- **Fix:** in `facades.py`, make the enclosure an L:
  - Keep the W leg (u 215.0–220.0, v −619.9…−610.8).
  - Add an E leg **u 220.0–231.0, v −616.64 (the N brick skin face) … −610.8**, with the same plinth (to 26.75), the
    cast-stone cap (26.75–26.83), louvred panels to 28.00, a near-flush grille top and two or three more fan rims.
  - Give it louvre slats on its N face (v −610.8) and its E face (u 231.0). Its S side is against the wall, so it
    gets no slats there.
  - Run the plinth from `gzG − 0.4` as now. Merge it into `F_MechYard_skin` so it still collides.
  - The three N-face basement windows behind it (u ≈ 224.2, 226.3, 228.9, head 27.40) end up inside the box. Drop
    them, or leave them; they can't be seen.
  - The W-end downspout (u 229.83) will end on the enclosure top, which is fine.
  - Then re-run verify. The 6 "low" cells should become matched, and model-only stays at the 3 S-leg cells.

### LOW

**2. Entrance surround and doors: pointed arch, multi-pane doors.**
- **Where:** cast-stone surround in `F_N_skin` (outer r 2.15, spring 30.65, top 32.80, at u 238.96); doors and
  sidelights in `F_N_detail` (`MAT_DoorGreen`, z 26.62–28.90). Render `n_entr.png`.
- **Evidence:** Street View heading 151, fov 50. The outer surround rises to a **point** at about 32.7, so the top
  height is right. The inner fanlight is round-arched (top ≈ 31.28) with curved tracery. The green doors and
  sidelights are divided into small panes (about 3 × 5 per leaf), not two large lights.
- **Fix (optional):**
  - Make the outer surround a two-centred (pointed) arch: the same spring (30.65), half-width (2.15) and top (32.80),
    with arc centres at ±(2.15 − r) for r ≈ 2.7.
  - Add muntin bars (0.03 m, `MAT_DoorGreen`, detail) to the doors and sidelights.
  - Keep the fanlight round. Its five radial bars are an acceptable simplification.

**3. Entrance stoop: Street View shows one more step.**
- **Where:** cast-stone stoop and steps in `F_N_detail` (stoop top 26.62, 2.2 m deep, two steps to the walk at 26.3).
- **Evidence:** Street View heading 151 shows the door landing plus 3 steps (4 risers) down to the walk, with green
  rails both sides. The model has the landing plus 2 steps.
- **Fix:** if the door threshold stays at 26.62, re-divide the drop to the walk into 3 risers of about 0.11 m, or
  extend the stair one tread N and let its last riser stand at grade. This is cosmetic. Keep the rails on the new
  stair edges.

**4. Missing plaque beside the door.**
- **Where:** N wall, E of the door at about u 241.6, z 28.05–28.45, 0.95 m wide. A smaller plaque W of the door is at
  about u 236.3, z 28.05–28.30, 0.45 m wide.
- **Evidence:** Street View heading 151, fov 50. The E plaque is maroon, reads "Welch House" with a small second line
  (unreadable) and a red CMU logo. The W plaque is unreadable.
- **Fix (optional):** add `SIGN_2` as a box panel (≤ 48 tris, `cm_collide = 0`, 0.02 m proud of the brick skin, in
  `WELCH_HOUSE_SIGN_DETAIL`) with `text = "Welch House"`. Use `MAT_DarkBronze` so the model stays at 7 materials, and
  set the maroon colour in `data/signs.json` at integration if wanted. Model the W plaque only as a note
  (`text = "(plaque, unreadable)"`), or not at all.

**5. Coplanar same-material faces (shimmer only).** From `audit.txt`:
- Water-table caps at z 27.72 overlap at all four corners: `F_N_detail` / `F_E_detail` / `F_S_detail` / `F_W_detail`,
  all `MAT_CastStone`.
- Frieze-band top faces at z 36.40 overlap at the NE and SW corners: `F_N_skin` / `F_E_skin` and `F_S_skin` /
  `F_W_skin`, `MAT_BuffBrick`.
- `M_Chimney`'s top (39.10) shares a plane with `F_Chimney_skin`'s saddle face (39.10). Both are `MAT_BuffBrick`.
- The downspout faces at u 248.04 overlap the downspout head in `F_Roof_detail` (`MAT_DarkBronze`).

Some of the cross-skin lines may be false positives of the world-axis bounding-box test on a 29° grid.
**Fix:** stop the E/W caps and frieze bands 5 mm short of the N/S ones. Lift the chimney skin's saddle face 5 mm, or end
`M_Chimney` 5 mm under it.

**6. S face and E gable layouts are assumed.**
- **Where:** `F_S_skin` / `F_S_detail` (v −626.91…−626.65) and `F_E_skin` / `F_E_detail` (u 256.6–256.9).
- **Evidence:** No imagery shows them: the S face is behind the tree belt and the E gable is hidden behind Hamerschlag House's
  corner.
- **Fix:** none required. Say so in the manifest `note`.

**7. The enclosure top is a solid slab.** The real enclosure is open-topped, with condensers inside: lidar min
27.0–27.9 under a 28.0–28.3 max, and fans in the top-down. The near-flush grille top with fan rims is an acceptable
stand-in that collides. Optional: no change.

**8. Site items (landscape / integration, not this hero):**
- The second flight of steps from the walk (≈ 26.3) down to Skibo Drive (25.5), with its green rails.
- The flower beds N of the N face.
- The dumpsters W of the enclosure.
- The red maple E of the entrance (u 239–245, v −609…−613, top 30.5).
- The S tree belt against the eave and the chimney (crowns 36–39 at v −627.5…−633, one at u 239–243 against the
  chimney).

## Notes for the export lane

- Fix order: defect 1 first (it changes the collider and lidar cells), then the optional 2–5 in `facades.py`. Re-run
  `facades.py` (it re-execs the massing and saves), then `verify --accept-iou "<reason>"` with the reason re-counted
  after the fix, then `stats`, `export` and `pack`. Then re-run `renders/review/audit.py`: BURIED must stay empty and
  massing must stay closed.
- Leave the roof on the points. The 0.171 median is the DSM's max-of-cell bias.
- Budgets have plenty of room (5.8k / 60k tris, collider 4.4k / 16k, 7 materials).
- Integration (task note): after `build_buildings.py`, run
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero welch_house --fix`, then
  `uv run python build_landscape.py` in `pipeline/`. Re-run the check to 0 unresolved and commit the tree fix with the
  hero. Expect clashes from the S belt (especially the crown at the chimney) and possibly the maple 4 m off the N wall.
- Manifest `sources`: the two CMU links in NOTES.md. `viewpoints`: the N pano spot (u 236.6, v −604.9, heading
  square-on to the N face) is the best eye-level view.

## Fixes after review

Export lane, 2026-12-03. All changes are in `src/facades.py` (re-runnable; it re-execs `massing.py`, rebuilds the
facade collections, box-UVs every mesh at 1 unit = 1 m, runs the lidar check and saves). The massing is unchanged.
Check renders (WORKBENCH, `multi.py` views, under the `welch_house` render lock) are in `renders/fix/`
(`nw`, `yard`, `n_entr`, `n_front`, `obl180`, `w_gable`). The re-run audit is `renders/review/audit_after_fix.txt`;
the reviewer's cell list is kept as `renders/review/lidar_only_review.json` (the re-run rewrote `lidar_only.json`).

| # | Defect | Done |
|---|---|---|
| 1 (medium) | Enclosure less than half its length | Fixed. `F_MechYard_skin` is now an L: W leg u 215.0–220.0 × v −619.9…−610.8, E leg u 220.0–231.0 × v −616.70 (behind the N brick skin) … −610.8, with a short S stub (u 220.0–221.10) closing the gap to the NW corner. Same brick plinth (to 26.75), cast-stone cap (26.75–26.83), louvred panels and grille top at 28.00; 3 more fan rims (u 223.2 / 226.0 / 228.8, v −613.75). Louvre slats (`F_MechYard_detail`) on every exposed face, including the E leg's N and E faces. Still one object in `FACADE_W`, so it collides. The N-face basement windows behind it (u 224.2 / 226.3 / 228.9) are dropped, and the W downspout (u 229.83) now starts on the enclosure top. |
| 2 (low) | Round entrance surround, two-light doors | Fixed. The outer surround is a two-centred pointed arch (half-width 2.15, arc radius 2.70, apex kept at 32.80, so it springs at 30.16); its brick spandrels are fans from the rectangle's top corners. The fanlight stays round. 0.03 m muntins on the doors (3 × 5 panes per leaf) and sidelights (1 × 5), replacing the single mid rails. |
| 3 (low) | One step too few | Fixed. Landing plus 3 steps (0.33 m treads, 4 risers of 0.075 m from the 26.62 sill to the 26.32 DEM walk); the green rails follow the new stair edge. |
| 4 (low) | No plaque sign | Fixed. `SIGN_2`, a 10-tri box panel 0.95 × 0.40 m at u 241.6, z 28.05–28.45, 0.02 m proud of the brick, `MAT_DarkBronze`, `cm_collide = 0`, in `WELCH_HOUSE_SIGN_DETAIL`, `text = "Welch House"`. Still 7 materials. The unreadable W plaque is not modelled. A maroon style can go in `data/signs.json` at integration. |
| 5 (low) | Coplanar faces | Checked exactly in grid G (face-rectangle overlap per plane): the water-table caps at 27.72 and the frieze/pilaster faces at 36.40 only touch along edges (the E/W caps already stopped 5 mm short), so those audit lines are world-AABB false positives on the 29° grid. Two real overlaps fixed: the chimney skin's saddle face is now at 39.105 (5 mm over `M_Chimney`), and the chimney's water-table cap top is at 27.725 (it overlapped the S caps 0.09 m each side). Downspouts are now 0.08 m wide, inside the 0.10 m heads. After the fix the exact check finds 0 overlaps at 26.83, 27.72, 28.00, 36.40 and 39.10. |
| 6 (low) | S face / E gable assumed | No change; stated in the manifest `note`. |
| 7 (low) | Solid enclosure top | No change (the near-flush grille with fan rims stays as the colliding stand-in); stated in the manifest `note`. |

After the fixes (`hero.mjs verify welch_house --accept-iou "<reason>"`, `ok: true`):

| Metric | Before | After |
|---|---|---|
| iou_lidar_tolerant | 0.7759 | 0.7883 (waived) |
| roof_residual_median_abs / p95 | 0.171 / 0.321 | 0.171 / 0.321 (unchanged; DSM max-of-cell bias) |
| cells lidar-only > 1 m | 166 | 160 |
| cells model-only > 1 m | 3 | 6 (the enclosure's S leg and 3 cells of the new E leg: real, 2.0–2.5 m over grade, under the 2.5 m lidar threshold) |
| model_max_z / dsm_max | 40.15 / 40.14 | 40.15 / 40.14 |

Re-count of the 160 lidar-only cells (`audit.py` re-run): 111 multi-return tree cells, 33 solid > 4 m (27 crown tops in
the S belt and W crowns, 6 the red maple), 12 low < 4 m (6 the maple's lower crown, 2 the N hedge, 3 shrubs off the E
gable, 1 S-belt crown edge), 4 DSM-only. The 6 enclosure cells are gone, as predicted. Waiver reason (in
`hero/verify.json` and the manifest `metrics.iouWaiver`): "160 lidar-only cells, none of them Welch House: 111
multi-return tree cells and 27 smooth crown tops (the S tree belt between Welch and Henderson, crowns W of the W gable
and off the SE corner), 12 the red maple E of the entrance, 5 hedges/shrubs (N hedge, E-gable shrubs), 1 S-belt crown
edge, 4 DSM-only under crowns (renders/review/audit.py, audit_after_fix.txt). 6 model-only cells are the real low
mechanical enclosure (L, 2.0-2.5 m over grade, under the 2.5 m lidar threshold; Street View + lidar p50 27.7-28.1).
Roof median 0.171 is the DSM max-of-cell bias: raw-point median - model = +0.001 m."

Audit after the fix: BURIED list empty, all 9 massing volumes closed (0 non-manifold edges), 24 objects, every detail
object `cm_collide = 0`.

Budgets (`hero.mjs stats`, `ok: true`): 6,088 tris in Blender, 7 materials, glass naming ok, signs `SIGN_1` and
`SIGN_2`; `SHADOW_WELCH_HOUSE` 126 / 3,000; `COLLIDER_WELCH_HOUSE` 4,535 / 16,000 (no collapse decimation).
Pack (`hero.mjs pack welch_house --glass-id`, `hero/pack.json` `ok: true`): `public/models/welch_house.glb`
206.6 kB, 7 meshes / 7 primitives, 6,066 tris, 7 materials, glass id 1 primitive (209 punched, 0 open).

Manifest `data/heroes/welch_house.json`: `hideProcedural` empty (no other OSM way is part of the house; Scobell,
Henderson and Hamerschlag House are separate buildings), `lighting.floorHeight` 3.0, three eye-level viewpoints
(`skibo-north-front` = the N pano spot, `northwest-enclosure-fire-escape`, `northeast-corner`), the two CMU sources.

**Left for the integrate step (task note):** after `build_buildings.py`, run
`uv run --project pipeline python pipeline/tree_hero_clash.py --hero welch_house --fix`, then
`uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved and commit `public/data/trees.json` with
the hero. This lane did not run it because it writes shared files.
