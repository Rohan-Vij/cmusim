# 4914 Fifth Avenue: independent fidelity review

Reviewer pass 3, 2026-12-10. I did not build this model and changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. `verify` and `stats` were run straight through `hero.py` into
`renders/review/verify_review.json` and `stats_review.json`, so the builder's `hero/verify.json` was not overwritten.
The scripts in `renders/review/` are adapted from the 1026 Devonshire review:
- `rv_audit.py` writes `audit.txt`. It checks object bounds in grid G and bottoms against the DEM, materials,
  `cm_collide`, UVs, massing closure (non-manifold edges, signed volume), buried / high-sill glass, polygon-clipped
  coplanar overlaps across objects and a normals heuristic. It also casts a 0.25 m top-down ray grid over the house
  to look for roof holes.
- `probe.py -- u0 u1 v0 v1 z0 z1 [name]` dumps the faces inside a grid-G box.
- `multi.py` makes the WORKBENCH renders:
  - `top` and 8 obliques `obl000` … `obl315`, named by the world heading the camera looks toward;
  - eye-level views `w sw s se e ne n nw door porch`;
  - close-ups `chim_w shoulders chim_s dormer ngables nwwing valley_e eave_nw eave_n porch_top`;
  - the Street View matches `sv_nw sv_nw_wide sv_sw sv_sw_s`.
- `sheet.py` makes the contact sheets `sheet_obl.png`, `sheet_eye.png` and `sheet_close.png`.

Every render run and the Chrome session held a `render-lock.mjs` slot (owner `fifth_4914`), and all were released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are in grid G from NOTES.md, rotated +0.93° about
the origin, with +u E (away from Devonshire Rd) and +v N (toward Fifth Ave). The model is `FIFTH_4914` in
`blender/fifth_4914.blend`, built by `src/massing.py` + `src/facades.py`: 58 mesh objects, 2,349 tris, 7 materials and
1 sign.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run. Both match the facade pass exactly.
- `rv_audit.py`, `probe.py` and the renders above.
- Google Street View, Sep 2023, from the builder's two panos. I only looked at them; nothing was saved or traced.
  - 40.4472394,−79.9438363 at heading 118: the W gable from the Fifth / Devonshire corner, zoomed.
  - 40.447044,−79.9438304 at heading 60: the W gable's S half and the S face at a grazing angle, zoomed.
- Google satellite / 3D top-down at about 30 m. It shows the roofs:
  - the main side gable;
  - the through cross gable;
  - the narrow N wall gable W of it, about half the cross gable's width;
  - the E hip with a small **light-faced** dormer;
  - the S stack;
  - trees on the N, E and S sides.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Footprint, eaves, ridges and both stacks come from lidar plane fits (NOTES.md). The raw-point roof check gives median \|r\| 0.045 m over 2,020 returns. `cells_model_only_beyond_1m` is 0. `model_max_z` is 19.55 (pots) against lidar chimney returns up to 19.33. In the NW pano the W stack measures 2.27 m against 2.30 m from the lidar, and the gable proportions and window levels scale correctly. |
| Massing | 4 | The pieces match the top-down and both panos: side-gabled main block, lower hipped E section, through cross gable, N wall gable, one-storey NW wing, N porch, the W end chimney with its shoulders, and the S stack. All 23 massing volumes are closed (0 non-manifold edges, positive volumes). One point off: the N wall gable is built as a gablet set back behind a continuous main eave (defect 1). |
| W gable (Devonshire Rd) | 4 | The chimney breast with its two sloped metal weatherings matches, as do the two 2nd-floor casements beside the stack at the right level, the small louvre on the stack's N side, the white flood light near the SW corner, the corner downpipe and the "4914" lawn plaque. One point off: the assumed ground window S of the chimney is not there. The SW pano shows plain brick (defect 2). |
| S face (garden / entry) | 4 | These all match the SW pano: the big multi-light ground window, the 2nd-floor casement above its E end, the small casement over the door, the round-headed door in its light stone surround with the lantern on its W side, the tall S stack at the W edge of the cross gable, and the gutter with the downpipe at the SW corner. The cross gable's ground floor and the E section's S wall are hidden by trees and assumed. |
| N face / NW wing | 3 | No imagery: the hedge and trees hide it, and Google 3D shows only crowns. The layout is plausible: W-gabled NW wing, porch with steps down to the Fifth Ave grade, N door, windows on the gable axes. The wall gable / eave junction is wrong in form (defect 1), and the NW wing's E gable over the porch is raw massing (defect 5). |
| E end / E section | 3 | No imagery. The hip and the dormer position match the top-down and lidar. The dormer face is a blank dark panel where the top-down shows a light face (defect 3). The windows are assumed. |
| Roofs | 4 | Slate everywhere, with dark fascias, rakes and gutters, and capped stacks with a corbel band. The 0.25 m top-down ray grid finds **0 holes**. First hits: slate 3,138, concrete 104, trim 96, brick 1. One point off for defect 1. |
| Ground contact | 5 | Every skin and massing base is 0.33–1.41 m into the DEM, with no buried glass or door. The S door threshold is 8.45, on a stone sill and a concrete step to the 8.03 grade. The N door threshold is 8.30, on the porch floor with 4 steps down to the 7.4 grade. All `HIGHSILL` hits are 2nd-floor or attic windows, the N hall light or the door-leaf lights, as intended. The plaque sits 0.05 m above grade on a buried base. |
| Model quality (web) | 4 | `hero.py stats` passes every check: 2,349 of 60k tris; `MAT_Glass` is the only glass and the only non-culled material; SHADOW is 286 of 3,000 (23 massing objects); COLLIDER is 1,614 of 16,000 (78 relief parts dropped). Trim and sign objects have `cm_collide = 0`, every mesh has UVs, there are no degenerate faces, all 7 materials are shared names, and `SIGN_1` has `text`. The 10 "inward" faces in the audit are heuristic artefacts at block joins or buried faces. I checked each one. One point off for two small coplanar slivers (defect 4). |

## Lidar metrics

`hero.py verify fifth_4914`, re-run 2026-12-10, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.185 m (9 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✘ |
| roof_residual_p95_abs | 0.301 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.185 m | |
| iou_lidar (raw) | 0.4667 | |
| iou_lidar_tolerant | **0.5714** | ≥ 0.95 gate ✘ (needs waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.7512 | (the real house runs 0.7 m further S, and the NW wing 2 m past the OSM N edge: NOTES.md) |
| cells lidar-only > 1 m | 180 | vegetation, see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max_in_footprint | 19.55 / 19.12 | |

**The roof target miss is explained.** Only 9 DSM cells pass the flat-ish filter on these 47–49° slopes, and all 9
are on the main ridge at v ≈ 237 (worst cells: model 18.02–18.17 against DSM 18.21–18.32). There the 1 m
max-surface DSM records the ridge and smears it down the slope. Over 2,020 raw returns, the raw-point check in
`src/audit.py` gives median |r| 0.045 m, bias +0.001, and per-object medians within 0.05 m on every roof. That is the
stronger evidence, and I accept it.

**The IoU waiver is fair.** Both panos show the big weeping tree and the other trees on the S lawn, the arborvitae
hedge and trees along Fifth Ave, and trees along the E property line. The top-down shows canopy over the N and E
edges and the S lawn. The verify samples match these zones:
- (149, 231) and (151, 235): W-lawn shrubs;
- (156–169, 243–247): the Fifth Ave hedge and trees;
- (172, 229): the S-lawn tree;
- (174–181, 239–245): the shrub mass N of the E section and the E tree row.

The builder's classification of all 182 lidar-only cells as crowns / shrubs (`src/_audit.json`) agrees with
everything I saw. Use the NOTES.md waiver text unchanged.

`hideProcedural`: none needed beyond the hero's own way.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The N wall gable reads as a recessed gablet: the main N eave runs unbroken across its base.**
- **Where:** the `M_Main_Roof` N eave slab (fascia face at v 238.45, z 13.10–13.30; slate top rising to z 13.83 at the
  wall v 238.00) runs the full length u 159.70–170.60. That includes u 164.41–167.55, in front of the wall gable. The
  gable's brick (`F_N_Main_skin` at v 238.10, up to z 16.37; `M_NGable_Roof` front cap at v 238.00, z 13.10–16.57)
  therefore starts only on top of that slate band, about 0.7 m above the soffit. The `M_NGable_RakeW/E` slabs
  (v 238.00–238.40) stop at the eave slab. The N gutter in `F_Roof_detail` stops at u 164.41, so the fascia runs on
  bare for 3 m. See `eave_n.png`, `ngables.png`, `obl180.png` and `eave_nw.png`.
- **Why it is wrong:** NOTES.md and the massing comments call this a wall gable flush with the main N wall, with its
  ridge returns reaching v 238.46. In a Tudor wall gable the brick rises unbroken from the ground through the eave line
  to the rakes, and the main eave stops at either side. As modelled it looks like a small dormer sitting behind the
  eave. That is the most visible fault on the Fifth Ave side.
- **Fix (in `src/massing.py`):** split `M_Main_Roof`'s gable prism along u into three parts:
  - u 159.70–164.41 and u 167.55–170.60 keep the current section, with the fascia at v 238.45;
  - u 164.41–167.55 gets its N edge at the wall: section eave `e1 = 238.00`, z = main N plane (13.83), with
    `MAT_TrimDark` end faces at the cuts.

  Carry `M_NGable_RakeW/E` down to the eave line (z 13.30 at u 164.41) so the rake boards frame the full gable. In
  `src/facades.py` nothing more is needed. The `F_N_Main_skin` gable part already runs up to `ng_top − FD`, so it then
  shows continuously from the 2nd-floor window to the rakes. Optionally stop the N gutter at u 164.41 and restart it at
  u 167.55 on the short eave between the wall gable and the cross gable.

  Lidar: no change worth noting. The removed area (3.1 × 0.45 m) lies under the wall gable's own rakes, and its
  returns are on the NGable plane.

**2. The W gable has an assumed ground-floor window S of the chimney where the SW pano shows plain brick.**
- **Where:** `facade_w()` puts `window(w, S(231.20), 1.10, *GRW)` at u 159.67, v 230.65–231.75, z 8.85–10.25. That is
  a hole in `F_W_skin` plus a frame and sill in `F_W_detail`.
- **What Street View shows:** in the SW pano (40.447044,−79.9438304, heading 60, zoomed), the wall between the S
  chimney shoulder and the SW corner downpipe is plain brick from the 2nd-floor window down to the shrub tops at about
  z 8.5. Below the 2nd-floor casement there is only the S shoulder's sloped weathering. The ground window N of the
  chimney is hidden by the arborvitae in both panos, so leave that one as assumed.
- **Fix:** in `src/facades.py` `facade_w()`, delete the `window(w, S(231.20), ...)` line. The skin then closes over
  that area.

### LOW

**3. The E hip dormer is a blank dark box.**
- **Where:** `M_Dormer_E`. Its face at u 178.25, v 233.05–234.30, z 14.15–15.72 is `MAT_TrimDark` with no opening
  (`dormer.png`, `e.png`). The Google top-down shows a light face here, as NOTES.md also says.
- **Fix:** in `src/facades.py`, add a small casement on the dormer face: glass at u 178.28, v 233.25–234.10,
  z 14.55–15.45, in a `MAT_WindowFrameGreen` frame, with a `MAT_TrimDark` surround (all `cm_collide = 0`, in
  `FIFTH_4914_TRIM_DETAIL`). Keep the massing face as the backing.

**4. Two small coplanar slivers at the N porch.**
- **Where:**
  - (a) the `F_Entry` porch floor's N face and the `F_NW_N_skin` brick, both at v 241.20 facing +v, overlap over
    u 160.05–160.10, z ≈ 8.0–8.6 (0.056 m², concrete against brick);
  - (b) the `F_Entry` NE post's S face (u 162.60–162.76, v 241.10) and the `F_Entry_detail` N beam's S face at
    v 241.10, z 9.97–10.15 (0.029 m²).
- **Fix:** in `src/facades.py`, end the porch floor's N face at v 241.18 (or start the floor at u 160.12). Shift the
  NE post to v 241.12–241.28, or start the N beam at v 241.08.

**5. The NW wing's E gable over the porch is raw massing.**
- **Where:** the `M_NWWing_Roof` E end cap at u 160.00, v 237.90–241.30, z 10.10–12.15 (`porch_top.png`). The brick
  triangle sits flush with the slate's end, with no verge board or overhang. Only the W end has rake slabs. It is the
  only gable in the model without rake trim.
- **Fix:** in `src/massing.py`, add the E rake pair, as on the W end. In the `gable_roof("M_NWWing_Roof", ...)` call,
  keep `wall1 = 160.00` but pass `rake1 = 160.15` instead of `NW_END_U[1]`. It then builds `M_NWWing_Roof_Rake1S/N`
  over u 160.00–160.15. Alternatively, add a `MAT_TrimDark` verge board in `src/facades.py`. This has no lidar effect:
  the porch returns are there.

**6. Record the assumed elevations in the manifest note.**
- The following were never seen (hedge and trees), and their openings are assumed:
  - the whole N face, the NW wing and the N porch;
  - the E end and the E section's S wall;
  - the cross gable's S ground floor;
  - the W ground window N of the chimney.
- No half-timbering is modelled; it is unverified on the N gables. Put this in the `note` of
  `data/heroes/fifth_4914.json`.

## Things checked and found correct

- **W gable against the NW pano:**
  - the stack's width and centring on the ridge, with both shoulders;
  - the two 2nd-floor casements beside the stack at one level, the N one wider;
  - the louvre on the stack's N face;
  - the NW wing's lower W gable to the N, with its attic light;
  - the plaque in the lawn: red-brown with light "4914".
- **S face against the SW pano:**
  - window rhythm: the big ground window, the 2nd-floor casement over its E end, the small casement above the door;
  - the round-headed door with its stone surround and the lantern;
  - the tall narrow S stack rising past the main ridge;
  - the downpipe and the flood light at the SW corner.
- **Roof plan against the top-down:** the cross gable's position and width, the N wall gable at about half that
  width W of it, the E hip and the dormer's position, and both stacks.
- **Massing overlaps:** the audit's remaining coplanar pairs are wall bottoms at z 7.04 (buried), a 0.009 m²
  cross-wall / cross-roof touch inside the S skin, and the two porch slivers in defect 4.
- **Roof closure:** 0 holes in the top-down ray grid over all five roof zones (main, E, cross, NW wing, porch).
- **Proxies:**
  - SHADOW comes from the 23 massing volumes (286 tris).
  - COLLIDER is render-minus-relief (1,614 tris), so trim, frames, gutters and the plaque never collide.
  - The chimney shoulders and the ENTRY floor / steps / post do collide, as intended.

## Fixes after review (export pass, 2026-12-10)

Backups of the reviewed state: `src/massing_prereview.py.bak`, `src/facades_prereview.py.bak`, `src/_pre_export.blend.bak`.
Rebuilt with `src/facades.py` (which re-runs `src/massing.py`); check renders in `renders/fixes/`.

1. **N wall gable (medium): fixed.** In `src/massing.py`, `M_Main_Roof` is now three prisms along u. `M_Main_Roof`
   (u 159.70–164.41) and `M_Main_Roof_E` (u 169.15–170.60) keep the full section. `M_Main_Roof_NG` (u 164.41–169.15) stops
   at the wall line, v 237.98, z 13.85, so it sits just inside the gable's brick end cap at 238.00. Its fascia face runs
   down to the gable roof's bottom (13.10), so no slit opens under it. The cut ends are `MAT_TrimDark` and the outer gable
   ends stay brick (`prism()` takes a second cap material now). The gable's rakes already ran down to z 13.30 at u 164.41
   and are now uncovered.
   I also fixed a related problem that the review did not list. `M_NGable_Roof` used to end in a vertical cut at u 167.85,
   which left a brick face about 3 m tall facing E above the main and cross roofs (`renders/fixes/valley_ne.png` before
   the change). Its E slope now runs on to the valley with the cross wing's W slope, at u 169.15, z 14.59, computed from
   the two fitted planes. NOTES puts the measured valley at about 168.9. Its rake E runs to the valley as well. A new
   skin, `F_N_NGvalley_skin`, covers the gable face E of the cross wing's W wall; its foot is buried in the cross roof.
   `renders/fixes/ngables.png`, `obl180.png` and `valley_n/ne/nw.png` show the gable rising from the wall, with an
   unbroken brick face up to the rakes.
2. **W ground window S of the chimney (medium): fixed.** Removed from `facade_w()`; the brick there is plain now
   (`renders/fixes/sv_sw.png`). The window N of the chimney is still there and still ASSUMED.
3. **Blank E dormer (low): fixed.** `F_Dormer_E_window` (`TRIM_DETAIL`, `cm_collide = 0`) is a 2-leaf casement:
   - glass at u 178.28, v 233.25–234.10, z 14.55–15.45;
   - a green frame with a mullion, and a dark sill board.

   A `MAT_TrimDark` surround would not show on the trim-coloured dormer face, so I left it out
   (`renders/fixes/dormer.png`).
4. **N porch slivers (low): fixed.**
   - (a) The porch floor now starts at u 160.12, clear of the NW wing's N skin corner at u 160.10.
   - (b) The N beam now starts at v 241.08, 2 cm S of the post's face; the E beam butts it.

   Both pairs are gone from the audit (`renders/fixes/audit_after_fix.txt`).
5. **NW wing E gable (low): fixed.** `gable_roof("M_NWWing_Roof", ...)` now gets `rake1 = 160.15`, which builds
   `M_NWWing_Roof_Rake1S/N` over u 160.00–160.15 (`renders/fixes/porch_top.png`).
6. **Manifest note (low): done.** The note in `data/heroes/fifth_4914.json` lists every assumed elevation, the dormer
   casement and the unmodelled half-timbering.

**Audit after the fixes** (`renders/review/rv_audit.py` → `renders/fixes/audit_after_fix.txt`):
- 0 roof holes.
- The new coplanar pairs are all massing internals, and none can be seen from outside:
  - the `M_Main_Roof_NG` end caps against `M_NGable_Roof`'s end faces at u 164.41 / 169.15; both sit back to back with
    the neighbouring roof prism or are buried in the cross roof;
  - the NW E rake caps against the `M_NPorch` W face at u 160.00, both inside the NW wing roof.
- The rest are the buried wall bottoms the review already listed.

**Lidar check after the fixes** (`hero.mjs verify --accept-iou` with the NOTES.md waiver text, unchanged):
- `iou_lidar_tolerant` 0.5714 (waived).
- `roof_residual_median_abs` 0.185, p95 0.301. This is the ridge smear the review accepted.
- `cells_model_only_beyond_1m` 0; `model_max_z` 19.55.
- `targets_missed`: IoU and the roof median, both explained above and in the review.

**Budgets** (`hero.mjs stats`):
- 2,401 triangles, 7 materials, glass naming ok, `SIGN_1` text "4914";
- `SHADOW_FIFTH_4914` 340 tris (27 massing objects);
- `COLLIDER_FIFTH_4914` 1,669 tris, render-minus-relief, with no collapse.

**Export and pack:**
- `public/models/fifth_4914.glb`: 91 kB, 7 meshes / 7 primitives, 2,393 tris, 7 materials, proxies 1,669 / 340.
- Glass ids: 2 primitives, 722 punched triangles.
- `hero/pack.json` reports `"ok": true`.
