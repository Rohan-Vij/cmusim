# 1026 Devonshire Road: independent fidelity review

Reviewer pass 3, 2026-12-10. I did not build this model and changed nothing in it: every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`, and `verify` / `stats` were run straight through `hero.py`
into `renders/review/verify_review.json` and `stats_review.json` so the builder's `hero/verify.json` (which carries the
IoU waiver) was not overwritten. Scripts in `renders/review/` (adapted from the 1019 Devonshire review):
- `rv_audit.py` writes `audit.txt`: object bounds in grid G and bottoms against the DEM, materials, `cm_collide`, UVs,
  massing closure (non-manifold edges, signed volume), buried / high-sill glass, polygon-clipped coplanar overlaps across
  objects, a normals heuristic, and a 0.25 m top-down ray grid over the whole house looking for roof holes.
- `probe.py -- u0 u1 v0 v1 z0 z1 [name]`: dumps faces inside a grid-G box.
- `multi.py`: WORKBENCH renders: `top`, 8 obliques `obl000` … `obl315` (named by the world heading the camera looks
  toward), eye level `e ne n nw w sw s se door backdoor`, close-ups `roof_e chim_s chim_n wallgable rear_roof canopy`,
  and the three Street View matches `sv_front sv_ne sv_se`. Contact sheets `sheet_obl.png`, `sheet_eye.png`,
  `sheet_close.png` (`sheet.py`).

Every render run and the Chrome session held a `render-lock.mjs` slot (owner `devonshire_1026`); all were released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: rotated +1.1° about
(124, 160), +u E (street front), +v N (toward 1020). Model `DEVONSHIRE_1026` in `blender/devonshire_1026.blend`, built by
`src/massing.py` + `src/facades.py`: 43 mesh objects, 2,841 tris, 7 materials, 1 sign.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run: identical to the facade pass.
- `rv_audit.py`, `probe.py` and the renders above.
- Google Street View, Sep 2023, the builder's three panos (looked at only, nothing saved or traced): front head-on
  (40.4464105,−79.9438038, heading 270), NE (40.4465888,−79.9438131, heading 235), SE (40.4463232,−79.9437989,
  heading 300, plus a zoom on the S gable).
- Google satellite top-down at ~45 m and one 3D oblique from the W: the main roof and the back yard are under canopy;
  only the rear wing's roof shows in the top-down.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.13 m, p95 0.47 m, bias −0.12 (18 cells); `cells_model_only_beyond_1m` 0; model max z 18.46 (flue tiles) against lidar chimney tops 18.1–18.47. The rear wing's visible roof in the satellite top-down measures ≈ 7.4 × 6.4 m against the model's 7.0 × 7.0 m (u 117.15–124.10, v 161.25–168.30). Front width (11.05 m) and storey heights scale correctly against the head-on Street View. |
| Massing | 4 | Side-gabled main block, the brick cross gable over the S half of the front, the front wall gable, two exterior end chimneys, the asymmetric rear wing and the one-storey N wing all agree with the three Street View panos and the lidar planes. All 16 massing volumes are closed (0 non-manifold edges, positive volumes). One point off: the S chimney stack reads wider than the real one (defect 4), and the rear wing and back canopy are lidar-only (never seen). |
| E front (Devonshire Rd) | 5 | Matches the head-on pano opening for opening: shuttered 1/1 window with the blind rowlock arch in the cross gable, window box above it; the brick-below / white-siding-above split on the N part at the hood level; panelled door with glazed top, white pilaster surround and the small black-shingled gabled hood; coach lantern; "1026" down the N pilaster (`SIGN_1`); the small square window beside the cross gable; the wall gable with its window box; downspouts at both corners; stoop. |
| N side / N wing | 4 | NE pano: octagonal window E of the N stack at the 2nd-floor level, the stack rising through the N wing roof, the N wing's white siding with its gable end to the N, the E window without shutters and the N window. The ground window at u 125.05 is assumed. |
| S side | 3 | The 2nd-floor window E of the chimney and the downspout at the SE corner match the SE pano. The ground floor is behind a shrub (assumed). The stack is too chunky with two flues where the pano shows one pot, and a small attic opening by the stack is missing (defect 4). |
| W / back | 3 | Never seen in any imagery; plausible and consistent with the lidar (rear wing walls inset 0.25 m from the eaves, back door under the L canopy with a step, windows on a sensible module). The rear-wing W gable shows a dark band under the rake (defect 3). |
| Roofs | 4 | Shingle everywhere, rake slabs to the lidar verges, white rake boards and fascia, K-style gutters, eave returns at the broken front eave. The 0.25 m top-down ray grid over the house finds **0 holes** (first hits: shingle 2,646, concrete 62, white 35, brick 19). One point off for the chimney-cap z-fighting (defect 1) and the rear rake underside (defect 3). |
| Ground contact | 5 | Every skin and massing base is 0.55–0.88 m into the DEM; no buried glass or door. Front door sill 9.55 on a stoop at 9.52 with one step to the grade (DEM 9.08–9.13). Back door sill 9.24 with a concrete step (DEM ≈ 9.05). All `HIGHSILL` hits are 2nd-floor windows or the attic octagon, as intended. |
| Model quality (web) | 4 | `hero.py stats` passes every check: 2,841 of 60k tris; glass naming ok (`MAT_Glass` the only non-culled material); SHADOW 208 of 3,000 (16 massing objects); COLLIDER 1,722 of 16,000 (168 relief parts dropped); trim/sign objects have `cm_collide = 0`; every mesh has UVs; no degenerate faces; 7 shared materials (≤ 8 meshes after pack); `SIGN_1` has `text`. The audit's 19 "inward" faces are all heuristic artefacts at the block boundaries (each checked: the normals face out). One point off for the coplanar overlaps in defects 1, 2 and 5. |

## Lidar metrics

`hero.py verify devonshire_1026`, re-run 2026-12-10, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.13 m (18 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✔ |
| roof_residual_p95_abs | 0.467 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.119 m | |
| iou_lidar (raw) | 0.3277 | |
| iou_lidar_tolerant | **0.4451** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.7398 | (OSM is ~1 m too far N and its rear wing 1.3 m too far W: NOTES.md) |
| cells lidar-only > 1 m | 293 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 18.46 / 29.26 (tree crowns) | |

**The IoU waiver is fair.** All three Street View panos show the big street tree over the front lawn and front slope and
the trees behind the house, and the satellite top-down shows canopy over the whole main roof and back yard. The verify
samples (134–136, 156–160) are the street tree, (124, 150) is the driveway / S neighbour way/544174653, (127–131,
171–174) is 1020's garage (the NE pano shows it starting right N of the N wing), and (110–120, 155–172) are the back-yard
trees. The worst roof cells (118–123, 163–165) are on the rear wing's ridge and N slope with residuals of 0.1–0.5 m,
consistent with the point-level check in NOTES.md. With only 18 DSM cells usable, `src/ptcheck.py` (median |r| 0.05 m
on 1,403 raw returns) is the stronger roof evidence, and I accept it. The 15 "other" lidar-only cells W of the rear wing
are under canopy in every view, so nothing confirms or rules out a small structure there; leaving them unmodelled is
the right call.

`hideProcedural`: none needed beyond the hero's own way.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. Both chimney caps z-fight with the chimney tops.**
- **Where:** `F_Roofs` concrete cap slabs, S: u 126.72–128.43, v 154.22–155.28, z 18.24–18.30, top face (n +z, 1.81 m²)
  at z 18.30 = `M_Chimney_S` brick top (u 126.75–128.40, v 154.25–155.25, z 18.30, 1.65 m²). N: the same at z 18.15
  (`M_Chimney_N`, 1.38 m²). The audit lists both (`COPLANAR M_Chimney_S MAT_Brick / F_Roofs MAT_Concrete`).
- **Effect:** the brick and concrete tops flicker from every elevated view (obliques, flying / web-swing cameras), and the
  shadow/collider massing top cuts through the cap.
- **Fix:** in `facades.py`, put each cap on top of the stack instead of around it: S cap z 18.30–18.36, N cap 18.15–18.21,
  and raise the flue tiles by 0.06 (S tops to 18.52; still within the lidar's 18.47 + one return spread). Or keep the
  cap where it is and give it a top 0.01 m higher than the massing (18.31 / 18.16). No verify change beyond `model_max_z`.

### LOW

**2. Brick slivers show at the feet of the front wall gable's rakes.**
- **Where:** the front plane u 131.75–131.85 at v ≈ 162.75–162.95 and 164.15–164.35, z 14.27–14.49 (`wallgable.png`:
  two small red triangles inside the white rake boards, just above the broken eave). `M_Main_Walls` rises to z 14.49
  with a brick front face at u 131.75, 0.22 m above the eave (14.27), and the siding skin's gable triangle and the rake
  boards leave that wedge uncovered. The audit also lists `M_Main_Walls MAT_Brick / M_WallGable MAT_SidingWhite`
  coplanar at u 131.75 (0.45 m²), which is the same wedge.
- **Fix:** in `facades.py`, carry the wall-gable siding skin (and its frieze) up to z 14.55 over the full v 162.75–164.35
  so it covers the wall top, or have the rake boards come down to z 14.20 at their feet. Alternatively lower
  `M_Main_Walls` top to 14.27 between v 162.75 and 164.35 in `massing.py` (no lidar change: it is under the roof).

**3. The rear wing's W gable shows a dark band under the rake.**
- **Where:** `M_Rear_Roof` W end face u 117.15, v 161.25–168.30, z 11.63–15.06 is `MAT_Brick`, and its 0.25 m overhang
  underside (u 117.15–117.40) is `MAT_RoofShingle`. The white rake boards in `F_Roof_detail` (u 117.12–117.15) only
  cover the top 0.20 m of the end face, so below them a brick strip (up to ~0.2 m near the ridge) and the dark shingle
  soffit read as a black line along the whole rake in the `w`, `nw` and `rear_roof` views.
- **Fix:** in `massing.py`, assign `MAT_TrimWhite` (or `MAT_SidingWhite`, as on `M_Wing_Roof` and the main roof gable
  ends) to `M_Rear_Roof`'s W gable end face, and in `facades.py` add a white soffit board under the W verge
  (u 117.15–117.30), as on the main rakes. Do the same for the E end at u 124.10, where it meets the main W slope
  (`M_Rear_Roof_Tie`).

**4. S chimney: stack too wide, two flues instead of one, attic opening missing (some uncertainty).**
- **Where:** `M_Chimney_S` u 126.75–128.40 (1.65 m wide), v 154.25–155.25; flue tiles in `F_Roof_detail` at u 127.18–127.42
  and 127.73–127.97, z 18.30–18.46.
- **What Street View shows:** the SE pano (zoomed on the S gable) shows a slimmer stack, its visible S face roughly
  1.1–1.3 m wide (scaled against the 8.0 m gable wall and the 0.7 m side return), with a **single** flue pot. A small
  vertical opening (attic slit or louvre, ~0.15 × 0.5 m) sits at about z 15.3–16.4 right against the stack's E side.
  The lidar top cluster (u 126.8–128.35) includes edge returns from the ridge, so it does not pin the width to ±0.2 m.
- **Fix:** optional. Narrow `M_Chimney_S` to about u 126.95–128.20 (keep the centre 127.57 and the 0.7 m projection),
  keep one flue tile centred, and add a small dark slit window on `F_S_skin` just E of the stack at z ≈ 15.3–16.0 if
  a second look at the pano confirms it is on the gable wall. Re-run verify: the roof residual should not move.

**5. The back canopy's W fascia is coplanar with the canopy's end.**
- **Where:** `F_Entry_detail` white fascia face at u 122.50 (n −u, v 158.15–160.00, z 11.86–12.07, 0.39 m²) on
  `M_Canopy_W`'s shingle end face at u 122.50 (z 11.91–12.06). It flickers white / grey in the `canopy` and `backdoor`
  views. The S fascia is correctly 0.03 m proud (v 159.97).
- **Fix:** in `facades.py`, move the W fascia box out to u 122.47–122.50, as on the S leg. (`M_Canopy_S`'s W end at
  u 117.30 also touches `F_Rear_W_skin`'s face over 0.015 m²; negligible.)

**6. Record the assumed openings in the manifest note.**
- Everything on the W faces, the rear wing, the S ground floor, the N ground window at u 125.05, the N wing's W window
  and the canopy posts are assumed (NOTES.md "Facade uncertainties"). Put "rear (W) elevations, rear wing and back
  canopy never seen (trees, fence): openings assumed" in the manifest `note`.

## Things checked and found correct

- **Front layout against the head-on pano:** cross gable 46 % of the front, door v 160.40–161.40 just N of it, the
  shuttered ground windows at v 157.5 and 163.6, the window boxes on the cross gable and wall-gable windows, the brick
  arch, the siding line at ≈ z 12.0, the lantern N of the door, the downspouts at v 155.05 and 165.88.
- **NE and SE obliques:** the N wing set back from the front with its gable to the N, the N stack rising through the
  wing roof, the octagonal window E of the stack, the S 2nd-floor window E of the S stack, both stacks above the ridge
  by ≈ 0.7–0.8 m.
- **Massing overlaps:** the remaining coplanar pairs in the audit (main walls against the roof segments, chimneys and
  wing walls; `M_Main_Roof` / `M_CrossGable_Roof` undersides at z 14.27; the white joint caps between roof segments;
  `M_Wing_Walls` / `M_Wing_Roof` gable ends) are all inside the walls or behind the 0.10 m facade skins, so none is
  visible.
- **Roof closure:** 0 holes in the top-down ray grid; the roof-segment joint caps over the broken front eave render as
  white eave returns, as intended.
- **Proxies:** SHADOW from the 16 massing volumes (208 tris), COLLIDER render-minus-relief (1,722 tris), so trim,
  shutters and the sign never collide.

## Fixes after review

Fixes are scripted in `src/massing.py` and `src/facades.py` and re-run with `facades.py`. Backups of the pre-fix
scripts are `src/massing_prefix.py.bak` and `src/facades_prefix.py.bak`. The re-run audit is
`renders/fix/audit_after_fix.txt` and the after renders are `renders/fix/*.png`.

1. **Chimney caps z-fighting (medium): fixed.** Each concrete cap now sits on its stack (S z 18.30-18.36,
   N 18.15-18.21) with no bottom face. The flue tiles start on the cap top (+0.06). The audit no longer lists either
   cap pair.
2. **Brick slivers at the wall gable's rake feet (low): fixed.** The siding skin under the wall gable now runs up into
   the rake slab (top = rake top - 0.13 instead of - 0.21). A pixel probe also showed the main roof's vertical step at
   the wall plane z-fighting with the wall's brick just above the rake feet. To fix that, `M_Main_Walls` now stops at
   the roof slab's flat underside (z 14.27 instead of 14.48; it is closed by the slab), `M_WallGable`'s bottom is at
   14.27, and the step face is siding behind the wall gable and brick behind the cross gable. The brick / siding
   coplanar pair at u 131.75 is gone.
3. **Rear wing W rake dark band (low): fixed.** `M_Rear_Roof`'s gable ends and its undersides (eave soffits, W verge
   soffit) are now `MAT_SidingWhite`, like `M_Wing_Roof` and the main roof.
4. **S chimney (low, partly uncertain): partly done.** `M_Chimney_S` is narrowed to u 126.95-128.20 (same centre and
   projection) and has one centred flue. The attic slit is not added because no second look confirmed it.
5. **Back canopy W fascia coplanar (low): fixed.** It now sits at u 122.47-122.50, 0.03 m proud, like the S leg.
6. **Manifest note (low): done.** The note in `data/heroes/devonshire_1026.json` says the rear (W) elevations, the
   rear wing and the back canopy were never seen and that their openings are assumed.

After the fixes, `hero.mjs verify` (with the same IoU waiver) gives roof median 0.13 m, p95 0.467, tolerant IoU 0.4451
and 0 model-only cells, all unchanged. The top-down ray grid finds 0 roof holes and every massing volume is still
closed. `hero.mjs stats` passes with 2,827 tris, shadow proxy 208 and collider 1,719 (no collapse). The packed glb is
100.1 kB with 7 primitives and 2,817 tris, and pack.json is ok.
