# Heinz Memorial Chapel: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model, and I changed nothing in it. The .blend was never saved: every
probe and render ran from scripts in Blender `-b` with no `save_mainfile`. Scripts, all in `renders/review/`:
- `audit.py`: object and material audit, massing closure, buried-glass check, cross-material coplanar scan, and walk
  profiles. It builds the kit's real `COLLIDER_` / `SHADOW_` proxies in memory (`kit.proxies.build_all`), ray-casts the
  approaches to both entrances on the collider, then removes the proxies. Output: `audit.txt`.
- `multi.py`: WORKBENCH renders (REF hidden except the terrain).
- Re-runs of the lane's own `src/iou_cells.py`, plus the raw points (`src/_uvz.npy`) above z 47 for the flèche.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `heinz_memorial_chapel`).

Frame: plan (u, v) from NOTES.md, TH = 43.26°. u runs NE along the nave, v runs NW, with no origin offset. The model is
`HEINZ_MEMORIAL_CHAPEL` in `blender/heinz_memorial_chapel.blend`: 82 mesh objects, 35,786 tris, 7 materials, and `SIGN_1`.
It is built by `src/massing.py` and `src/facades.py` (facades re-runs massing).

Evidence:
- `hero.mjs verify` and `hero.mjs stats`, both re-run. Both match the facade pass exactly.
- Renders in `renders/review/`:
  - `top`, and 8 obliques `obl000`–`obl315` (95 m out, 75 m up);
  - `west_lawn`, `west_porch` and `porch_close` (the main portal);
  - `south` and `south_obl`;
  - `north`, `north_acc` and `north_acc_close` (the accessible entrance);
  - `east` and `ne`.
- Google Maps 3D, viewed only and nothing saved: an oblique from the SW over the Cathedral lawn, looking NNE at the west
  front and the south transept with the parterre. Street View has no pano near the west portal; the one URL I tried
  snapped to a photosphere in Schenley Plaza.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Length:** lidar u -395.5..-351.3 = 44.2 m; published 146 ft = 44.5 m. **Transept:** v 382.6..399.4 = 16.8 m; published 55 ft = 16.8 m. **Ridges:** nave ridge 37.52, which is 30.2 m above grade, against "100 ft" (30.5 m). The transept ridge is 46.9 (coping returns 46.6). **Fit:** `cells_model_only_beyond_1m` = 0. `point_check` per point on the nave roof: median \|r\| 0.11. |
| Massing (vs Google 3D) | 4 | The cruciform plan matches the 3D mesh from the SW: tall nave, crossing with its slate gable, SE transept facing the parterre, low aisles and the chancel apse. All massing solids are closed with positive volume (no `MASSBAD` lines). Two parts are uncertain. The aisle / ambulatory lean-to is one uniform convex solid. The sacristy annex N of the chancel comes from the lidar only. |
| West front | 4 | The open porch has three archivolt orders, colonnettes, a tympanum with five niches, a trumeau and two pairs of red doors. Above it: the porch gable with its finial, the 2-light west window under a hood, and the corner pinnacles at 34.2. Proportions come from a photo scaled to the lidar, and they agree with the 3D mesh. The stair in front of it is wrong (defect 2). |
| Sides (clerestory, aisles) | 3 | Bays sit between the lidar buttresses, and the parapet, cornice and string courses are present. **The window inventory runs high.** The model has 4 clerestory bays plus 4 deep TransLat arches at clerestory level, 9 aisle-level windows plus 2 west-end lancets, and 3 ambulatory windows. Pitt lists 23 Connick windows (chancel 5, aisles 5, clerestory 4, west gallery 3, and the transept windows). The model has about 32 glazed openings outside the sacristy, so NOTES' "within one or two" is optimistic (defect 4). |
| Transept ends | 4 | Each end has the containing arch (apex 36.3), two 2.8 m lancets from 8.6 to 31, a rosette, a gable with coping and finial to 49.4, and corner pinnacles at 42. The 3D mesh shows the two tall lancets filling the S gable above the parterre. The statue on the central pier reads as an arrow from any distance (defect 7). |
| East (apse, ambulatory, sacristy) | 3 | The 3-sided chancel, its diagonal buttresses and the ambulatory windows read well (`east.png`). The sacristy and its north door are inferences (see NOTES and defect 5). |
| Roofs | 4 | Slate slopes at the lidar pitches (59.9° nave, 2.0–2.3 transept), hipped nave ends, copper ridge rolls, and gutter walks at 30.0 and 37.7. The lean-to aisle roofs are slate, as in the 2015 photo. |
| Flèche | 3 | It **cannot be measured from lidar**. Every return above z 47 is the 2023-25 scaffold: the box spans u -376.5..-370.1 and v 386.8..396.6, and only 6 points stand above 80 (max **80.99** at u -371.3, v 393.2, which is 2.3 m off the flèche axis). The lidar therefore gives only a lower bound: the scaffold top at 81.0 is below the 85.3 tip. The tip comes from Pitt (256 ft above ground). The base at 42.2 meets the crossing roof. The stage heights come from one head-on 2015 photo. The profile is plausible and well detailed (lantern, gablets, pinnacles, crockets, collars, cross). The axis (-373.5, 390.9) is the ridge intersection, but the scaffold is centred at (-373.3, 391.7). Stage 1 (face at u -375.6) and the west gargoyles (to u -376.38) reach the scaffold's west face or pass it by 0.8 m (defect 6). |
| Ground contact | 3 | **Openings:** no glass is below grade (no `BURIED` lines). **Walls:** the water table follows the grade in 4 m pieces, and the massing walls go 1.0–2.2 m below grade. **West stair:** three of the five treads are below the lidar ground and the fourth is flush with it, so it z-fights with the terrain (defect 2). **North landing:** only 0.02–0.06 m above the ground (defect 8). |
| Entrances & street | 2 | **Both public entrances are present and at plausible levels, and both approaches are walkable on the real collider.** West: risers ≤ 0.14, the landing is at 7.85, and the player stops at the door face (u -394.2). North: the landing is level at 7.30, ≤ 0.06 m above the ground. **But:** <br>• the accessible north door has a 0.8 m stone water table running across its foot (defect 1); <br>• the main portal's stair is mostly buried, so from the lawn it reads as a single 0.12 m lip (defect 2). |
| Model quality | 4 | **Budgets:** 35,786 / 60k tris, SHADOW 842 / 3,000, COLLIDER 15,708 / 16,000 (tight). **Materials:** 7 named materials, no empty slots. Glass is `MAT_StainedGlass` (double-sided, near black), and the three `*_DETAIL` collections carry `cm_collide = 0`. **Faces:** no degenerate faces. Every cross-material coplanar pair is a hidden back face: window glass and tracery backs on the wall plane, flèche louvre backs, and door bottoms on the landings. None can be seen from outside. |
| Signs | 3 | `SIGN_1` has `text` "THE HEINZ MEMORIAL CHAPEL" on the N porch pier at eye level (8.55–9.35, landing 7.85). Drawn as one line on a 0.6 m usable width, the letters come out about 4 cm tall (defect 9). |

## Lidar metrics

`hero.mjs verify heinz_memorial_chapel` (re-run; unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.191 m over **1** cell | ≤ 0.15 ✘ (not meaningful: only the flat sacristy link is comparable) |
| iou_lidar (raw) | 0.737 | |
| iou_lidar_tolerant | **0.847** | ≥ 0.95 gate ✘ (needs the waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.898 | the porch and steps stand outside the OSM outline, which leaves out the porch |
| cells lidar-only > 1 m | 161 | explained below |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 85.3 / 79.8 | flèche tip (Pitt) above the scaffold-top cell |

**Roof residual.** Only one flat cell is comparable; the other roofs are 60° slopes that verify does not compare.
`src/point_check.py` takes its place, measuring per raw point (nave median \|r\| 0.109, transept 0.24, sacristy 0.17).
That is a fair substitute, and it explains the `roof_residual_median_abs` miss.

**Lidar-only cells.** I re-ran `src/iou_cells.py` (massing only: 169 cells, tolerant IoU 0.838) and classified every
cell by position:

| class | cells | evidence |
|---|---|---|
| N of the sacristy (v > 405.5) | 71 | tree crown, 9–18 m above ground, point spread up to 13 m |
| E of the apse (u > -351.3) | 55 | rounded dome (4 m at the edges, 9.6 m in the middle) 3–6 m past the ambulatory. The building's 44.2 m length already matches the published 146 ft, so this is not chapel. |
| NW of the west end (u < -384, v > 399.25) | 28 | 3–4 m planting |
| N transept face (u -379..-369, v 399.3..401.8) | 15 | scaffold access tower (decks at 48 / 50) |
| other | **0** | |

**The NOTES waiver reason is accurate**, and the export should use it as written.

## Prioritized defects

### HIGH

**1. The water table runs across the accessible north doorway: a 0.8 m stone ledge in front of the door.**
- **Where:** `HEINZ_MEMORIAL_CHAPEL_FACADE_N`, from `src/facades.py` line ~427:
  `for fr in (SAC_N, SAC_W, SAC_E): water_table(B["FACADE_N"], fr, 0.0, fr.L)`.
  - On the sacristy N face (v 406.4), the band covers s 0..7.6, which is u -362.4..-370.0.
  - Its two 3.8 m pieces are centred at u -364.3 and -368.1. They stand 0.16 m proud (v 406.40..406.56), from
    z 6.89 to **8.10** at the wall and 7.96 at the outer edge.
  - The oak door leaves (`MAT_DoorOak`, s 2.8..4.8 = u -365.2..-367.2, v 406.40..406.47) start at the landing, 7.30.
    The bottom **0.8 m of both leaves is behind the stone band**.
  - In `north_acc_close.png` the doors appear to start on a sill above a step. On the collider, horizontal rays at
    z 7.45 / 7.7 / 8.0 toward the door hit v 406.56 (the band face), not the door.
- **Effect:**
  - The accessible entrance has a knee-high stone lip, the opposite of what it is.
  - The landing in front of the door, at 7.30, ends against the band rather than at a threshold.
- **Fix:** in `facades.py`, break the sacristy-N water table at the door surround, the way the west end is broken at
  the porch: `water_table(B["FACADE_N"], SAC_N, 0.0, 2.45)` and `water_table(B["FACADE_N"], SAC_N, 5.15, SAC_N.L)`.
  The surround `ring(... 3.8, 1.0, 1.35 ...)` spans s 2.45..5.15 down to `Z_ACC`. Re-run `facades.py`, then re-run
  `renders/review/audit.py`. The `HORIZ north_to_door` hits at z 7.45–8.0 should move to v ≈ 406.47, the door face.

**2. The main west stair is sunk into the lidar ground: three treads are buried, and the fourth z-fights with the
terrain.**
- **Where:** `HEINZ_MEMORIAL_CHAPEL_FACADE_W`, from the `facades.py` "landing inside the porch ... five risers" block.
  `G_WALK = grade(u -400.5) = 7.14`, `rise = 0.142`, and the treads are 0.38 m deep, so the stair ends at w 2.52
  (u -398.02).
- **Collider vs bilinear DEM along the axis v 390.95** (`audit.txt` `WALK west_axis`):

  | u | tread top | DEM |
  |---|---|---|
  | -397.8 | 7.286 | 7.50 |
  | -397.4 | 7.427 | 7.60 |
  | -397.0 | 7.568 | 7.68 |
  | -396.6 | 7.709 | 7.72 (flush) |
  | -396.2 | 7.85 (apron) | 7.73 |

- **Effect:** `porch_close.png` and `west_porch.png` show the terrain swallowing the stair. Only the apron edge shows,
  as a ~0.12 m lip, and the terrain streaks through tread 4. From the lawn, the main entrance does not read as having
  steps.
- **What the lidar shows:** the ground is level at 7.14–7.17 out to u -399.4. It then climbs 0.55 m over
  u -399.4..-396.6 (7.17, 7.23, 7.30, 7.40, 7.50, 7.60, 7.68, 7.72 at 0.4 m spacing) and is flat at 7.70–7.73 up to the
  porch. That 2.8 m climb is where the real steps are. The threshold is at 7.71.
- **Fix:**
  - Set the porch landing and apron to about **7.75**: `Z_LAND = 7.75`, which matches the lidar threshold of 7.71
    and the flat apron. Extend the apron box out to w 1.1 (u -396.6).
  - Then build **4 risers of ~0.145 m with ~0.7 m treads** from w 1.1 to w 3.9, so the foot is at u -399.4 on grade
    7.17. Each tread top then sits 0.0–0.1 m above the DEM at its outer edge and none is buried.
  - Keep the full 9.1 m width.
  - Update the NOTES "Entrances" row (sill 7.75, stair foot at world `W(-399.4, 390.95)` ≈ (-558.9, 11.0)) and the
    landscape hand-off point.
  - Re-run `audit.py`. In `WALK west_axis`, every collider top must be ≥ the DEM, and every step must be ≤ 0.15.

### MEDIUM

**3. The collider is within 292 triangles of its budget (15,708 / 16,000).**
- **Where:** `COLLIDER_HEINZ_MEMORIAL_CHAPEL` (render-minus-relief, upper part decimated).
- **Effect:** the fixes for defects 1 and 2 change `FACADE_W` / `FACADE_N`. Fix 2 adds about 10 faces and fix 1 adds
  one more water-table piece, either of which can tip the collider over budget. `kit.proxies` would then start boxing
  small parts above the walk zone, which is harmless, or collapse-decimate, which is not.
- **Fix:** after the fixes, run `hero.mjs stats` and confirm the collider is still ok with `boxedObjects` 0. If it is
  over, move the `FACADE_W` porch-gable coping and the west-window buttresses' upper set-offs into `TRIM_DETAIL`. They
  are above the walk zone and do not need exact collision.

**4. The window inventory has not been checked against photos of the north and south sides.**
- **Where:**
  - `facades.py`, the "TransLat blocks" loop: 4 upper arches (17.2–26.6, two orders) and 3 lower windows.
  - The aisle loop: u -391.6, -386.0 and -360.6 each side.
- **Detail:** NOTES says the counts match Pitt's 23 windows "within one or two". I count about 32 glazed openings
  outside the sacristy:

  | opening | count |
  |---|---|
  | clerestory bays | 4 |
  | chancel / gallery chamfers | 4 |
  | chancel E | 1 |
  | west window | 1 |
  | TransLat upper | 4 |
  | TransLat lower | 3 |
  | aisle windows | 6 |
  | aisle-end lancets | 2 |
  | ambulatory | 3 |
  | transept lancets | 4 |

  Pitt's "clerestory 4" either means 4 in total, in which case the 4 TransLat upper arches are extra or blind, or 4 a
  side, in which case the model matches. The trees hide the N and S sides in every view the facade pass had.
- **Fix:** when a pre-2023 photo of the long sides is available (Commons has several from the Cathedral of Learning),
  confirm whether the TransLat upper arches are glazed. If they are blind, replace their glass with limestone (keep the
  orders), which also saves triangles. No change is needed without the evidence. Record the decision in NOTES.

**5. The accessible entrance location is still an inference.**
- **Where:** the sacristy N face, door at world (-545.2, 45.0).
- **Detail:** Pitt says only "north side, level walk from Fifth Ave, automatic door". The facade pass chose the one
  north face at grade with no window above. I could not confirm it either: the 3D mesh is scaffolded and shaded on the
  north side, and Street View has no usable pano.
- **Fix:** leave it, but keep the uncertainty in the manifest notes, and confirm it on site or in leaf-off Street View
  at integrate. If the door turns out to be on the N transept face or the N aisle, move the door, landing and push-plate
  post with it. Also check the south transept base on the parterre side for a garden door: it is hidden by the hedges
  in every view.

### LOW

**6. Flèche axis vs the scaffold envelope.**
- **Where:** `M_FlecheBase` (u -375.42..-371.18) and the `FLECHE_DETAIL` gargoyles (to u -376.38).
- **Detail:** the scaffold returns span u -376.5..-370.1 at z 47–56, but only -375.6..-370.1 above 56. The stage-1 west
  face at u -375.6 is at the scaffold face, and the west gargoyles stand 0.8 m past it. The scaffold centre, about
  (-373.3, 391.7), is 0.8 m NW of the modelled axis (-373.5, 390.9), which is the ridge intersection.
- **Fix:** none required, because the ridge intersection is the right architectural anchor. Optionally shorten the
  stage-1 gargoyles from 1.0 to 0.6 m so the whole flèche fits inside the observed envelope.

**7. Transept pier statues read as arrows.**
- **Where:** `TRIM_DETAIL`, on each transept face at s = L/2.
- **Detail:** the figure is a 0.2–0.24 m frustum (14.9–16.9) under a 0.9 m triangular canopy. Seen from the lawn
  (`south.png`, `north.png`), it reads as an up-arrow sign between the lancets.
- **Fix:** widen the figure to r 0.3 and add the 0.3 m corbel below it. Alternatively, make the canopy a 3-sided gabled
  hood that is wider than it is tall, so it reads as a niche.

**8. The north landing nearly coincides with the terrain.**
- **Where:** `FACADE_N` landing, s 2.4..5.2, w 0..1.8, top 7.30.
- **Detail:** the DEM under it is 7.24–7.28, so the top is only 0.02–0.06 m above, and it will flicker with the terrain
  at a distance.
- **Fix:** make the top `max(grade) + 0.08` over the landing (≈ 7.36) and keep the outer riser under 0.1.

**9. The `SIGN_1` wording is one line, so the letters are tiny.**
- **Where:** `SIGN_1` on the N porch pier.
- **Fix:** set `text` to `"THE HEINZ\nMEMORIAL CHAPEL"`, which roughly doubles the letter size. At integrate, add a
  bronze-plaque style in `data/signs.json` (light raised letters on dark).

## Verdict

The massing and scale are excellent and well documented, and the published dimensions, the lidar and the photos agree.
The facades are rich and convincing at street level and from the air. The lidar waiver is justified cell by cell.
**Fix defects 1 and 2 before export**: they are the two entrances, and both are visibly wrong close up. Then re-check
the collider budget (defect 3). Defects 4 and 5 need evidence, not modelling.

## Fixes after review (export pass)

All fixes are in `src/facades.py` (pre-fix copy: `src/facades_preexport.py.bak`); the ground probes are in `src/fix/`.
`renders/review/audit.py` was re-run on the fixed model: `renders/review/audit_after_fix.txt`. Check renders:
`renders/export_check/` (west_porch, north_acc_close, south).

| # | defect | what was done | check |
|---|---|---|---|
| 1 | water table across the north door | the sacristy-N water table is now two pieces, s 0..2.45 and 5.15..L, so it stops at the door surround | HORIZ north_to_door_off hits the door at v 406.47 at every height (7.45-9.0); the leaves reach the landing |
| 2 | west stair sunk into the lidar | Z_LAND stays 7.85 (the lidar apron peaks at 7.82 across the central 6 m, so 7.75 would have been buried). The level apron runs to w 1.9, then 4 treads of 0.52 m and 5 risers of 0.137 m to the foot at w 3.98 (u -399.48, grade 7.16) | WALK west_axis/off/edge: every collider top is above the DEM (tread margins +0.05/+0.08/+0.10/+0.07 at their highest ground), every step is 0.137 m. The render shows four visible risers |
| 3 | collider headroom | re-checked after the fixes | `hero.mjs stats`: collider 15,716 / 16,000, boxedObjects 0, not collapsed; pack 15,639 |
| 4 | window inventory | no change, because no evidence was found. Recorded in NOTES (Uncertainties) with the count and what would change it | |
| 5 | north entrance location | kept, and the uncertainty is carried in NOTES and the manifest note | |
| 6 | flèche gargoyles past the scaffold | the stage-1 gargoyles are shortened from 1.0 to 0.6 m (the axis is kept) | |
| 7 | transept statue reads as an arrow | now a corbel, a wider figure (r 0.3) with a head, two niche shafts and a deep gabled hood (±0.72 m, 0.85 m deep) | south.png: reads as a canopied niche |
| 8 | north landing flush with the terrain | the top is max(grade)+0.075 = 7.36 at the wall, falling 2 % to 7.32 at the edge (ground 7.24-7.26) | outer riser 0.06-0.09 |
| 9 | SIGN_1 one line | text is now `THE HEINZ\nMEMORIAL CHAPEL`. The signs.json bronze style is left for integrate (shared file) | |

`hero.mjs verify` after the fixes, with the waiver from NOTES: iou_lidar_tolerant 0.8471, cells_model_only_beyond_1m 0,
roof_residual_median_abs 0.191 over 1 cell, model_max_z 85.3. Unchanged.
