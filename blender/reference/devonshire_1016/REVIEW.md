# 1016 Devonshire Road: independent fidelity review

Reviewer pass 3, 2026-12-10. I did not build this model and changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. I ran `verify` and `stats` straight through `hero.py` into
`renders/review/verify_review.json` and `stats_review.json`, so the builder's `hero/verify.json` and `hero/stats.json`
were not overwritten. The scripts in `renders/review/` are adapted from the 1021 Devonshire review:
- `rv_audit.py` writes `audit.txt`: object bounds in grid G and their bottoms against the DEM, materials,
  `cm_collide`, UVs, massing closure (non-manifold edges, signed volume), buried and high-sill glass/doors, coplanar
  overlaps across objects, a normals heuristic, and a 0.25 m top-down ray grid over the whole house for roof holes.
- `probe.py -- u0 u1 v0 v1 z0 z1 [name]` dumps the faces inside a grid-G box; `signchk.py` dumps `SIGN_1`;
  `raydorm.py` casts horizontal rays at the dormer's foot.
- `multi.py` makes WORKBENCH renders: `top` and 8 obliques `obl000` … `obl315` (named by the world heading the camera
  looks toward); eye-level `e ne n nw w sw s se door garage sidedoor`; close-ups `dormer chim back overhang valley
  ndoor`; and `sv_front sv_ne sv_se` from the builder's three fitted pano positions with the eye at 2.5 m. Contact
  sheets: `sheet_obl.png`, `sheet_eye.png`, `sheet_close.png`, `sheet_sv.png`.

The render run and the Chrome session each held a `render-lock.mjs` slot (owner `devonshire_1016`), and both slots
were released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: rotated +0.9° about
(125, 197), +u E (toward Devonshire Rd, the front), +v N (toward 1012). The model is `DEVONSHIRE_1016` in
`blender/devonshire_1016.blend`, built by `src/massing.py` and `src/facades.py`: 37 mesh objects, 5,183 tris,
7 materials, 1 sign.

Evidence used:
- `hero.py verify` / `stats`, re-run (identical to the facade pass), `rv_audit.py`, the raw lidar (`src/_pts.npy`)
  over the dormer, valley and chimney, and the renders above.
- Google Street View, Sep 2023, the builder's three panos (looked at only; nothing saved or traced):
  - `1wc_m4cRlclaZUnocZJ81w` (40.4467691, −79.943823), heading 270: the front head-on. With the camera at the
    builder's fitted (142.7, 195.5) and the URL's 70° taken as the vertical FOV (f ≈ 456 px on a 639 px viewport),
    the SE corner downspout, the siding S end, both wing windows and both garage doors land within 0.05–0.15 m of
    the model (table under "Things checked").
  - `iXpqAYIyeWvDyfsk4i16Nw` (40.4468604, −79.9438264), heading 237: the NE corner, quoins, the N wall and door.
  - `BFR7Jaqn-nftC1xxLv6EtQ` (40.4466785, −79.9438183), heading 300: the SE oblique, the overhang, the wing's S face,
    the side door, the dormer and the W chimney top.
- Google Maps satellite top-down and 3D obliques from the W (heading 90) and the S (heading 0).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof fit: residual median 0.136 m (target ≤ 0.15 ✔), p95 0.467 m, 0 model-only cells; the builder's raw-point check gives median 0.030 m over 1,300 returns. The head-on pano places the SE corner, the siding S end (v 189.5), both wing windows and both garage doors within 0.05–0.15 m of the model. The satellite top-down agrees on the N–S extent (14.3 m against 14.25 m eave to eave) and on the S wing's W eave standing proud of the north block's. |
| Massing | 4 | These agree with the lidar planes, the top-down and the 3D obliques: the 35° hipped north block, the 18° hipped S wing set back from the front with its ridge dying into the north block's S slope, the S-facing gable dormer E of the wing ridge (3D from S), the exterior W chimney through the W eave, and a one-storey W back entry. All 8 massing volumes are closed (0 non-manifold, positive volumes). The 0.77 m garrison overhang over the recessed garage is confirmed by the SE pano. One point off: the back entry and the whole W side are under trees, and the dormer's SE foot floats 0.2 m above the roof (defect 3). |
| E front (Devonshire Rd) | 5 | Opening for opening with the head-on and NE panos: two symmetric shuttered 6/6 bays on both floors, raised brick quoins on both front corners, the white downspout at the SE corner, the white-siding upper storey of the wing over a white fascia band, two shuttered windows on it, the two dark 4-row panelled garage doors split by a brick pier, the brick return N of the N door, and the `1016` numerals on the lowest siding course near the N end (`SIGN_1`). |
| N wall (front door) | 4 | The NE pano confirms the white panelled door in the N wall under a pointed pediment on pilasters, the black lantern E of it, the stoop, a shuttered ground window E of the door, three shuttered upper windows and the NE quoins. The view is grazing, so window positions are ±0.3 m (as NOTES says). |
| S side (wing S face, north block S wall E of the wing) | 3 | The north block's S wall E of the wing matches the SE pano: the white storm door at the inside corner, the small 6-light window, the narrow 2nd-floor window, the lantern and the corner downspout. The wing's S face is brick below and siding above, flush, as modelled. But the pano shows the upper siding of the S face plain from the SE corner past its middle, where the model has an ASSUMED shuttered window (defect 2). |
| W / back | 3 | The 3D W oblique confirms the exterior chimney on the middle of the W wall and a light-coloured low element under the S wing's W eave. The window layout on the W walls, the back entry's door and step, and the wing W windows are not resolvable anywhere (trees). They are plausible but assumed. |
| Roofs | 4 | All shingle, boxed white eaves and K-gutters on every eave, gutter break at the chimney, chimney corbel and concrete cap, dormer with casing and rake trim. The 0.25 m top-down ray grid finds **0 holes** (first hits: shingle 2,179, white trim 156, concrete 44). Points off: the chimney flue tile stands 0.26 m above every lidar return (defect 5), the dormer foot slot (defect 3), and the roof vents/flue pipes (seen in the top-down and the SE pano) are not modelled (defect 6). |
| Ground contact | 5 | Every skin and massing base is 0.65–0.87 m into the DEM; no glass or door is buried. The N door sill is 9.52 on a concrete stoop with one step to the walk; the garage doors run from grade − 0.03 to 11.12; the side door and the back door have thresholds and steps. Every `HIGHSILL` hit is a 2nd-floor or dormer window, as intended. |
| Model quality (web) | 4 | `hero.py stats` passes every check: 5,183 of 60k tris; `MAT_Glass` is the only glass and the only non-culled material; SHADOW 108 of 3,000 tris (8 massing objects); COLLIDER 2,391 of 16,000 (392 relief parts dropped); detail and sign objects have `cm_collide = 0`; every mesh has UVs; no degenerate faces; 7 materials (≤ 8 meshes after pack). `SIGN_1` has `text` = `1016` and is a 10-tri box. The only coplanar pairs are massing bottoms at z 8.44, all buried. The 12 "inward" faces flagged by the audit are artefacts of its centre heuristic at the v 195.8 block boundary; I checked the wall frames (for example `F_S_NB_skin` faces −v and `F_Wing_N_skin` faces +v, both outward). One point off for the garage-door joint lines in `MAT_Glass` (defect 1). |

## Lidar metrics

`hero.py verify devonshire_1016`, re-run 2026-12-10, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.136 m (35 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✔ |
| roof_residual_p95_abs | 0.467 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.136 m | |
| iou_lidar (raw) | 0.3139 | |
| iou_lidar_tolerant | **0.4036** | ≥ 0.95 gate ✘ (needs `--accept-iou`), ≥ 0.97 target ✘ |
| iou_osm | 0.7654 | (the OSM north block is drawn 1.9 m too far N; NOTES.md) |
| cells lidar-only > 1 m | 266 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max_in_footprint | 18.27 / 25.25 | the DSM max is tree crown |

**The IoU waiver is fair.** The lidar-only samples are at (114–126, 186–188), which is the canopy W/SW of the wing and
the strip toward 1020; (129, 184), the shrub/fence between the houses; and (133–135, 207–209), the big front tree NE.
The head-on and SE panos show the shrubs and the front trees, and the satellite top-down shows canopy over the whole W
yard. `src/audit.py` classifies all 266 cells as trees (160) or within 2.5 m of 1020 / 1012 (106). The 3D view from the
S also confirms that the "low dome" at the wing's SE corner is not a roof. The worst roof cells, (125, 197) +0.74 m and
(125, 198) +0.47 m, sit on the dormer's W cheek and the valley: the raw returns there (u 124.5–125.3, v 196.5–197.3)
are only 0.15–0.20 m above the wing's E slope, so this is mostly the 1 m max-surface smear across the dormer cheek.

Recommended waiver text for the export: `--accept-iou "tree canopy over the W and SW yard, front-lawn and street trees,
shrubs and fence toward 1020; 0 model-only cells, raw-point roof median 0.03 m"`.

`hideProcedural`: none needed. 1020's OSM outline (way/544174662) ends at y ≈ 187.3, 1.9 m S of the hero's S eave,
and 1012's (way/544174649) starts at y ≈ 209.7, 6 m N of the N eave.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The garage-door section joints are `MAT_Glass`, so they will light up at night.**
- **Where:** `F_Wing_GE_detail`. `garage_door()` in `src/facades.py` (line ~401) draws the three section joints per door
  as `W.db.box(..., GLASS, "F")` strips 0.02 m tall over u 127.39–127.41, v 190.40–192.72 and 193.24–195.56,
  z ≈ 9.9 / 10.4 / 10.9. The audit lists `MAT_Glass` on `F_Wing_GE_detail`.
- **Why it matters:** `src/render/archLighting.ts` treats every material with `cmKind = glass` whose name does not
  match `/spandrel|rail|fin|balustrade/` as open glazing with lit interiors, and pack's `--glass-id` classifies glazing
  by material too. Six thin warm-lit stripes across two closed garage doors would read wrong from the street at night.
- **Fix:** draw the joints in `DARK` (`MAT_MullionDark`) as a 5 mm recessed groove (or simply drop them; the panel
  rows already show the sections). This changes no other material and no triangle budget.

**2. The ASSUMED upper window on the wing's S face is not there.**
- **Where:** `F_Wing_S_skin` glass + sash and `F_Wing_S_detail` shutters at u 124.30, z 12.70–14.00, v 189.47
  (`facade_wing()`, `window(w, S2(124.30), 0.82, *UPS, siding=True)`).
- **Evidence:** in the SE pano (heading 300, zoomed), the upper storey of the S face is visible from the SE corner
  across well past the middle of the face, between the eave and the shrub tops. It is plain lap siding with no
  window, shutters or casing. A window at z 12.70–14.00 would show at least its upper half above the shrub.
- **Fix:** remove that upper S window (and its shutters and casing). Keep the ground-floor S window at u 124.30 as
  ASSUMED: it is behind the shrub in every view. Update NOTES.md's "S and W faces" line.

### LOW

**3. The dormer's SE foot floats 0.03–0.19 m above the roof.**
- **Where:** `M_Dormer` has its bottom at z 14.95. At the front plane (v 196.05) the wing's E slope is at
  z = 57.307 − 0.3346 u, which is only 14.76–14.95 for u 126.6–127.15, and the north block's S slope is at 14.76. So
  under the dormer's front face and E cheek there is a small triangular slot. In it you see the dormer's white bottom
  face and the north slope behind it. `raydorm.py`: rays at u 127.05–127.12, z 14.85–14.92 pass under the dormer's
  front and hit `M_North_Roof` at v 196.18–196.28.
- **Fix:** in `massing.py`, set the `M_Dormer` bottom from 14.95 to **14.70**, below both roofs at the front (the
  wing's closing plane is 14.72 there). Everything below is inside the roof solids, so verify is unchanged.

**4. N wall window/door positions are grazing-view estimates (no change unless re-measured).** In the NE pano the
proportions of window, lantern, door and window along the N wall agree with the model to about ±0.3 m, but the
view is too oblique to tighten them. Keep as is and say so in the manifest note.

**5. The chimney's flue tile stands 0.26 m above every lidar return.**
- **Where:** `M_Chimney_W` top 18.05; `F_Roofs` concrete cap 18.05–18.11; `F_Roof_detail` flue tile 18.11–18.27.
  The 11 returns over the stack top are 17.59–18.01 (median 17.91). Two more at 20.14–20.15 are overhanging crown.
  A 0.24 m flue over the middle of an 11-return stack top would be expected to catch a return.
- **Fix:** either drop the flue tile, or lower the brick top to 17.95 so the cap top lands at 18.01 (the max return)
  and move the corbel (−0.40/−0.28 below `z1`) with it. `model_max_z` drops to ≤ 18.17. Nothing else in verify
  changes.

**6. Small roof items are missing.** The satellite top-down shows two round vents/caps at the north block's ridge
(about (123.8, 199.6) and (126.0, 200.0), ±0.5 m from the orthophoto) and one on the S wing's ridge line (about
(124.2, 192.2)).
The SE pano shows a thin flue pipe on the wing roof. These are optional: add 8-sided 0.15–0.25 m caps in
`MAT_TrimWhite` / `MAT_MullionDark` to `F_Roof_detail` (`cm_collide = 0`), or note them as omitted.

**7. The back entry's flat roof is `MAT_RoofShingle`.** `M_BackEntry` top face (z 12.12). Shingles do not go on a
flat roof. A flat-roof membrane is more likely, but it is unseen. Changing it to `MAT_RoofMembraneDark` (the shared
name) adds an 8th material and an 8th mesh after pack, which is still in budget. Optional: leave it as is if the
pack's mesh count matters more.

**8. Record the assumed elevations in the manifest note.** Nothing on the W side was seen in imagery that resolves
openings: the north block's W windows, the wing's W windows, the back entry's W window, door and step, and the NW/SW
downspouts. Put "W side (north block W wall, wing W face, back entry) hidden by trees: openings assumed; wing S
ground window assumed" in the manifest `note`, with the IoU waiver reason.

## Things checked and found correct

- **The front against the head-on pano** (f ≈ 456 px, camera (142.7, 195.5)):

  | Feature | Pano | Model |
  |---|---|---|
  | SE corner downspout | v ≈ 195.8 | 195.80 |
  | north block S bay (ground) | v ≈ 198.15 | 198.07 |
  | north block N bay (ground) | v ≈ 201.05 | 200.88 |
  | siding S end (u 128.12) | v ≈ 189.6 | 189.50 |
  | wing S window | v ≈ 191.4 | 191.33 |
  | S garage door (u 127.35) | v ≈ 190.25–192.67 | 190.40–192.72 |
  | N garage door | v ≈ 193.28–195.57 | 193.24–195.56 |

- **The overhang:** the SE pano shows the white-sided upper storey projecting over a recessed brick garage face with a
  white fascia band at the floor line, and the brick and siding of the S face flush. That matches `GAR_U` = 127.35 and
  `Z_FLOOR2` = 11.40.
- **The side of the north block facing the driveway:** storm door at the inside corner, a small 6-light window, a narrow
  upper window, the lantern, the SE corner downspout and the quoins on that face.
- **The quoins:** raised, alternating long/short, up both front corners and around the NE corner onto the N wall.
- **The door:** on the N wall, white panelled, under a pointed pediment on pilasters, lantern to the E, stoop with
  steps; the walk from the street runs along the N side to it.
- **The dormer:** a white gable dormer with one S-facing window, E of the wing's ridge, in the valley (3D from S and SE
  pano). The raw returns over it (16.4–16.75 at u 125.8–126.4) agree with the modelled cheek/ridge to about 0.05 m.
- **The W chimney:** a single exterior stack on the middle of the W wall rising through the eave (3D from W and top-
  down), with returns over u 120.86–121.42, v 198.68–200.10 inside the modelled 120.75–121.40 × 198.60–200.18.
- **The wing's NW junction:** the 0.85 m strip where the wing's W eave stands proud of the north block. From above, it
  is covered by the wing's W slope (the closing face below it faces down/N and is only seen from under the eave). The
  `F_Wing_N_skin` (v 195.95) closes the wall above the back entry roof. There is no see-through hole.
- **Shadows:** the diagonal light streaks on the wing roof and the siding in the shadowed WORKBENCH renders are
  stencil-shadow artefacts of open facade meshes; the runtime casts from `SHADOW_DEVONSHIRE_1016` (the closed
  massing).
- **Proxies:** SHADOW from the 8 massing volumes (108 tris). COLLIDER is render-minus-relief (2,391 tris), so sashes,
  shutters, quoins, the lantern and the sign never collide.

## Fixes after review (export pass, 2026-12-10)

All fixes are scripted in `src/massing.py` and `src/facades.py` (backups `src/*_preexport.py.bak`). `facades.py`
was re-run headless, and it re-runs `massing.py` and saves.

| Defect | Fix |
|---|---|
| Garage-door joints in `MAT_Glass` (medium) | `garage_door()` draws the three section joints in `MAT_MullionDark`. No glass is left on the garage doors, so nothing lights up there at night. |
| Assumed upper window on the wing S face (medium) | Removed, together with its shutters, casing and sill. The upper siding runs plain with unbroken lap lines. The ground-floor S window stays ASSUMED. NOTES.md is updated. |
| Dormer SE foot floats (low) | `M_Dormer` bottom goes from z 14.95 to 14.70 (`Z_DORM_BOT`). `renders/review/raydorm.py` now hits the dormer front (v 196.05) on every ray at u 126.4–127.12, z 14.78–15.0, so there is no slot. |
| Chimney flue 0.26 m above the lidar (low) | `CHIM` z1 goes from 18.05 to 17.95, and the flue tile is dropped. The cap top is 18.01, the highest return. `model_max_z` goes from 18.27 to 18.01. |
| Missing roof vents (low) | Three dark 8-sided stacks with caps (r 0.12 m, top 0.30 m above the roof) are added to `F_Roof_detail` (`cm_collide` = 0) at (123.8, 199.6), (126.0, 200.0) and (124.2, 192.2). Roof z comes from the modelled planes: 16.36, 16.76 and 15.41. The wing flue pipe is omitted because no view fixes its position. |
| Shingle on the flat back-entry roof (low) | The top of `M_BackEntry` is now `MAT_RoofMembraneDark` (0.17/0.17/0.18, rough 0.85, the alumni_hall value). This gives 8 materials and 8 meshes after pack. |
| N-wall positions from a grazing view (low) | No geometry change. The uncertainty (±0.3 m) is stated in the manifest note. |
| W side unseen (low) | No geometry change. The manifest note lists the assumed openings, and the IoU waiver uses the recommended reason. |

**Verify after fixes** (`hero.mjs verify --accept-iou "tree canopy over the W and SW yard, front-lawn and street
trees, shrubs and fence toward 1020; 0 model-only cells, raw-point roof median 0.03 m"`, ok):

| Metric | Value |
|---|---|
| cells_compared | 35 |
| roof_residual_median_abs | 0.129 (was 0.136) |
| p95 | 0.467 |
| cells_model_only_beyond_1m | 0 |
| iou_lidar_tolerant | 0.4036 (waived) |
| iou_osm | 0.7654 |
| model_max_z | 18.01 |

**Stats**: 5,133 triangles and 8 materials. Glass naming is ok. SHADOW is 108 tris and COLLIDER is 2,387 tris
(render-minus-relief, not collapsed).

**Export and pack** (`--glass-id`): `public/models/devonshire_1016.glb` is 154.5 kB, with 8 meshes, 8 primitives and
5,123 tris. Glass id: 1 glazing primitive, 66 punched triangles. `pack.json` is ok.
