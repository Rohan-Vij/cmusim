# 317-319 S. Craig St. (`craig_317_319`, OSM way/173058901): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model and I changed nothing in it. The .blend was never saved. Every
check ran from read-only scripts (Blender `-b`, no `save_mainfile`):
- `renders/review/audit.py`, adapted from the craig_407 review;
- `renders/review/multi.py`, the cameras (`--ctx` imports `public/models/craig_407.glb` for context);
- three small probes in the session scratchpad: door sills against the DEM, 407's north wall by raycast, and gable
  slope profiles from `src/_pts.npy`.

Every render burst and the Chrome session held a `render-lock.mjs` slot (`craig_317_319`), released afterwards.
Model: `CRAIG_317_319` in `blender/craig_317_319.blend` (57 mesh objects, 3,492 tris, 11 materials), built by
`src/massing.py` and `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. Copies are in `renders/review/verify.json` and `stats.json`.
  The numbers match NOTES (facade stage).
- `renders/review/audit.txt` covers:
  - world-space bounds in grid G, materials, `cm_collide` and `text`;
  - zero-area faces (none);
  - massing closure and signed volume (all 27 objects closed and positive);
  - buried glass (none);
  - a coplanar scan;
  - a classification of all 209 lidar-only cells (`lidar_only.json`).
- WORKBENCH renders in `renders/review/` (suffix `_ctx` = with craig_407 imported):
  - `top` and `obl_000`…`obl_315` (the heading is the view direction);
  - street level: `st_front` (the Sep 2026 front pano spot), `st_front_317`, `st_front_319`, `st_front_n`,
    `st_front_s`, `st_filmore` (the Filmore pano spot), `st_filmore_w`, `st_ne`, `st_rear`, `st_terrace`, `st_link`;
  - aerials: `air_nw`, `air_se`, `air_sw`;
  - close-ups: `cu_dormer`, `cu_gableW`, `cu_south`.
- Google imagery, viewed only and never saved:
  - Street View Sep 2026, front pano `tUg2MB…` (319 S Craig, heading 80) and `Z8_ZFH…` (404 S Craig, heading 50,
    from the SW).
  - Street View Nov 2024, Filmore St panos `zuVIAn…` (heading 185, the N wall) and `_fktzS…` (heading 215, the kitchen
    wing).
  - Google 3D: the top-down view, plus obliques from the S (heading 0), the W (heading 90) and the E (heading 270).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.126 m, p95 0.403, `cells_model_only_beyond_1m` 0. Walls sit on the lidar returns, and the S wall is exactly on craig_407's exported north wall (raycast: v = 0.00 at every u and z, 407 coping Z 13.82). The IoU gate is missed (0.6819). My classification agrees with NOTES: 106 cells are 407 ("Carnegie Mellon University" neighbour), 59 are low < 4 m (the 2024 patio tent and the Filmore St vehicle), 30 multi-return (tree), 12 solid (the tent at u 2.3–2.8, v 12–18, h 4.1, plus a single return on the utility pole in front of 319), and 2 DSM-only. Gable slopes deviate up to ~0.3–0.5 m from a single pitch (defect 1). |
| Massing | 4 | Two front-gabled houses with south cross gables (gambrel), the recessed link, the rear wings and units, and 8 chimneys all match the Google top-down and obliques. The chimney positions match the top-down exactly. The E-W gables are a single pitch where the lidar and the front pano show a knee (defect 1). `M_Chimney_S_rear` is a brick stack where the imagery suggests a thin metal flue (defect 6). |
| West front (S Craig St) | 4 | Matches the Sep 2026 pano well. 4 + 4 upper sashes within ~0.2 m of my pano measurements; black-slate gables with the hooded double window and apex slit; cream bracket cornice; Kohli's brown door, glazed shop door and display window under the lettered brown awning; 319's door and tall opening; the glazed link with the wrought-iron gate and the 6-riser stair. Missing: the kinked gable outline (defect 1) and the actual terrace walls (defect 3). |
| North (Filmore St) | 5 | The Nov 2024 pano matches window for window: the wide E ground window with its mullion, the middle window, the high W window under the breast, the stair-landing and E upper windows, the arched dormer window breaking the cornice, the 3-slot corbelled breast and its short stack (the stack's top in the pano is about 10.7, consistent with the lidar's 10.6), and the stone base with the glass-block window. |
| South (over 407) | 3 | The brick gambrel gable wall of 317's cross gable, its S chimney on the E rake and the coping over 407 are right. The wall is blank. Google 3D from the S shows **two windows** in it (defect 2). |
| East (rear) | 3 | The kitchen wing matches the Nov 2024 pano 215: tan tile on a brick base, the tall window, the boarded opening, the deck rail and the stainless duct. Its E face and all of 317's rear wing remain estimates (NOTES says so). Google 3D from the E shows a window in each black-slate rear gable; the model has none (defect 4). |
| Roofs | 4 | Grey slate, black-slate gable ends, the gambrel cross gables, cream bargeboards, the flat membrane wings with units and the chimney caps are right. Defects 1 and 6. |
| Ground contact | 4 | No buried glass. Rear doors: WingS door sill 6.25 against DEM 6.21, WingE door 6.10 against 6.10, rear-link door 6.25 against 6.06 (a 0.19 m step, plausible). The front doors sit on the terrace (Z 7.10–7.15), which is right. The terrace edge does not match Sep 2026 (defect 3). |
| Model quality | 4 | 3,492 tris (≤ 60k), SHADOW 360 / 3,000, COLLIDER 2,203 / 16,000, glass naming ok (`MAT_GlassDark`), no degenerate faces, massing closed with outward normals. Several coplanar different-material pairs will flicker at runtime (defect 5). |
| Signs | 5 | `SIGN_1` "KOHLI'S INDIAN IMPORTS & FOOD MART" is a 10-tri panel on the awning valance (v 1.5–8.0, Z 9.76–10.12), `cm_collide = 0`. The wording is confirmed on the Sep 2026 valance. No Lucca signage, which is correct (closed). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.126, `roof_residual_p95_abs` 0.403, `roof_bias_median` −0.126, `iou_lidar_tolerant` 0.6819,
`iou_lidar` 0.5738, `iou_osm` 0.8863, `cells_lidar_only_beyond_1m` 209, `cells_model_only_beyond_1m` 0,
`model_max_z` 22.21 (`M_Chimney_S_rear`, see defect 6), `dsm_max_in_footprint` 21.06.

Worst cells (world x, y → model z / DSM z):
- (−257, 19..20) and (−256, 18..22): 18.83–19.60 against 19.26–19.86. These are on the N house's gable slopes, where
  the model is 0.2–0.4 m low. This is the knee of defect 1.
- (−255, 12) and (−256, 10..12): the S house's N slope and the cross-gable valley, 0.13–0.3 m low. Same cause.

**The waiver is justified.** No cell is model-only, and every lidar-only cell lies outside the walls:
- the 407 roof;
- the Lucca patio tent, present in the 2024 lidar and Google 3D but gone in the Sep 2026 pano, which shows the bare
  terrace;
- a vehicle on Filmore St;
- way/173059419;
- the street tree and pole.

The `--accept-iou` reason in NOTES can go into the manifest as written.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The E-W (front / rear) gables are a single pitch. The real roof has a gambrel knee at about h 11.2, like the cross gables.**
- **Where:** massing.py `GABLE_S = [(1.85,8.00),(9.17,8.00),(9.17,8.30),(5.45,14.40),(1.85,8.30)]` and `GABLE_N`
  (ridge v 16.05). This gives `M_Gable_S` and `M_Gable_N`, and through them the front gable faces (`MAT_SlateDark`,
  u 4.45), the rear gable ends (u 18.65 / 18.45), the bargeboards in `F_Gables`, the bellcast flare and the windows
  in `F_Gables_detail`.
- **Evidence:**
  - **Pano** `tUg2MB…` (Sep 2026, frontal): both front gables have a clearly broken outline. The upper rake is
    shallower; at about h 11.3–11.5 small cream kneeler / ledge pieces return off the bargeboard; below that the rake
    is steeper down to the cornice ends. The 317 gable rake runs dx/dy ≈ 0.7 above the knee and ≈ 0.4 below it.
  - **Lidar** (`_pts.npy`, medians in 0.5 m bins down the N slopes, d = distance from the ridge): a two-segment fit
    beats the single pitch on all four sampled strips. Median |res| 0.096 against 0.121 (S house u 5–11), 0.096
    against 0.244 (N house u 14–17.5), 0.130 against 0.190 (S house u 14–17.5).
  - Fitted knees: d 1.8–2.3 m, h 10.95–11.85, the same height as the cross-gable knees (11.20 / 11.36).
  - Pattern: at d 1.75 the points are 11.8 against the model's 11.5; at d 3.25 they are 8.6–8.9 against 9.0.
- **Fix:** give both profiles a knee at d ≈ 2.15 m, h 11.25 (upper pitch ≈ 1.47, lower ≈ 1.9):
  - `GABLE_S = [(1.85,8.00),(9.17,8.00),(9.17,8.30),(7.60,11.25),(5.45,14.40),(3.30,11.25),(1.85,8.30)]`
  - `GABLE_N = [(12.40,8.00),(19.70,8.00),(19.70,8.36),(18.20,11.25),(16.05,14.40),(13.90,11.25),(12.40,8.36)]`

  Then follow the kink in the bargeboards (`F_Gables`) and add a small cream kneeler return at each knee on the front
  gables. Check that the gable windows (h 9.00–10.30 now; the pano reads about 9.2–10.7) and their hoods still fit
  inside the narrower upper triangle. Check the chimney footings on the N slopes (S_n1, S_n2, N_north, N_west). Re-run
  verify: the roof median should improve and the gable-slope worst cells should drop.

**2. 317's south cross-gable wall (above 407) is blank. Google 3D shows two windows.**
- **Where:** the brick gable end of `M_Cross_S` at v 0, u 4.45–18.65, h 8.0–13.78 (Z 13.8–19.6). The facade pass
  added only `F_S_coping` (TRIM_DETAIL) here: no skin, no openings.
- **Evidence:** Google 3D oblique from the S (heading 0, 39° tilt). Two dark windows sit in the brick gable, roughly
  symmetric about the ridge, at about u 8.4 and u 13.9, low in the gable (centres about h 9.0–9.8), each about
  0.8 × 1.2 m. They show from S Craig St south of 407 and from every southern aerial.
- **Fix:** add a `FACADE_S` skin on the visible part of the gable (above the 407 coping, Z ≥ 13.85) with two punched
  1-over-1 windows, u 8.0–8.8 and 13.5–14.3, sill h 8.6, head h 9.9, stone sill and lintel as on the front.
  Positions are ±0.5 m (3D mesh). Keep the skin 0.10 m proud only above Z 13.85, so nothing pokes into 407.

**3. The terrace edge does not match Sep 2026. 319's half has a ~1 m patio wall; 317's half is two-tier with a planter and an iron rail.**
- **Where:** `F_Terrace` (TERRACE, u 0.26–6.0, v 0–19.39), with a 0.35 m brick parapet and stone cap to h 1.55 along
  S Craig and the Filmore end. Visible in `renders/review/st_front.png` as one uniform wall.
- **Evidence:**
  - Panos `tUg2MB…` (heading 80) and `Z8_ZFH…` (heading 50), both Sep 2026.
  - **N of the stair (319):** a solid brick wall with a stone cap rises about 1 m above the terrace floor. Its top is
    about 1.5 × the stair height above the sidewalk, roughly h 2.3–2.4. This is the old patio enclosure wall, now
    without the tent. It hides the lower part of 319's door and opening.
  - **S of the stair (317):** a low brick planter (red flowers) runs along the sidewalk, about 0.6 m high. Behind it
    the terrace edge carries a black iron railing that slopes down toward the S end near the stair, and shrubs sit at
    Kohli's door level.
- **Fix:**
  - v 10.6–19.39: raise the street-side and Filmore-side parapet to h 2.35 (brick, stone cap).
  - v 0–8.6: an outer planter wall at u 0.30–0.70 to h ≈ 0.3 (about 0.6 m above the sidewalk), the terrace edge at
    u ≈ 1.2 with a black iron rail (`MAT_MullionDark`, 2 rails + posts, `cm_collide = 0` for the rail only).
  - Keep everything < 2 m above the DEM where the 2024 lidar had no tent (v < 10) so no model-only cells appear. The
    319 wall stands in the tent cells, which the lidar already covers.

### LOW

**4. The rear gables have no windows.**
- **Where:** the rear (E) `MAT_SlateDark` gable ends of `M_Gable_S` (u 18.65) and `M_Gable_N` (u 18.45); nothing in
  `FACADE_E` above h 8.3.
- **Evidence:** Google 3D from the E (heading 270) shows one lighter window in each rear black-slate gable, about
  centred, as on the front.
- **Fix:** mirror the front gable window (double, 1.9 m, with hood and casing) onto each rear gable, centred on the
  ridge line. Soft evidence: one window per gable is enough.

**5. Coplanar different-material faces (runtime flicker).**
- **Where** (from `audit.txt` COPLANAR):
  - **Dormer cheeks:** `M_Dormer_N` (MAT_Slate) and `F_N_skin` (MAT_BrickRed) share the plane u 11.95, h 9.3–9.6
    (1.45 × 0.25 m). The W cheek at u 9.95 is probably the same.
  - **Chimney-breast slots:** `F_N_detail` slots (MAT_SlateDark, facades.py `rect_w(... OFF + 0.125 ...)`) sit 5 mm
    in front of the breast face (`OFF + 0.12`), 3 × (0.12 × 1.4 m) at u 7.65 / 8.10 / 8.55, h 6.4–7.8. The comment
    says "recessed", but they are proud by 5 mm, which z-fights at distance.
  - **Window head soffits:** in `window()`, the lintel box's `D` face at `zt` is coplanar with the hole's head reveal
    (MAT_BrownStone against MAT_BrickRed, 10 hits on `F_W_skin`, 5 on `F_N_skin`, 5 on `F_WingS_skin`). Sill tops
    against reveal bottoms (`F_W_detail` / `F_WingS_detail`) are the same issue, facing up.
  - **N rear gable base:** `M_Gable_N` (SlateDark) against `F_En_skin` (BrickRed) at u 18.45, a 0.1 × 4.45 m band, plus
    `M_Gable_N` against `M_Cross_N` (0.05 × 3.65) and `M_Cross_N` against `F_En_skin` (0.2 × 1.05).
- **Fix:**
  - Drop `D` from the lintel box sides (`"FTLR"`) and `T` from the sill boxes where they sit on a reveal, or shift each
    by 5 mm.
  - Cut real recesses for the slots (a `hole` 0.05 deep with a dark back face), or set them at `OFF + 0.135`.
  - Push the dormer cheek skin 0.02 m outward, or give the dormer's massing cheeks `MAT_BrickRed`.
  - Stop `F_En_skin` at the gable base (Z 13.8) or set it 0.02 proud.

**6. `M_Chimney_S_rear` reads as a thin metal flue, not a 0.6 × 0.75 m brick stack.**
- **Where:** massing.py `CHIMNEYS` `("M_Chimney_S_rear", 17.95, 18.55, 4.95, 5.70, 16.40)`, with its cap in
  `F_Roofs`. It sets `model_max_z` 22.21, 1.15 m above `dsm_max_in_footprint` (21.06).
- **Evidence:**
  - Only 4 returns are above the ridge (16.46, 15.75, 15.63, 15.37), spread over 1.1 m in height. That is typical of
    a pipe, and the 1 m DSM misses it.
  - Google 3D from the E shows a thin light vertical element at the S house's rear apex, not a brick mass.
- **Fix:** make it a 0.3 × 0.3 m flue in `MAT_WhiteMetal` (or a 0.3 m 8-sided pipe) to h 16.40, on a short brick base
  to h 14.6. Keep it in the massing so the shadow proxy sees it.

**7. Nits.**
- The cornice crown is replaced over the chimney breast by a dark strip (u 7.0–9.2, h 8.1–8.35; `cu_dormer.png`). In
  the Filmore pano the cream cornice runs continuously over the breast. Run `cornice(Nw, su(9.20), su(7.00))` across the
  breast, 0.12 m further out, or give the breast top a cream cap.
- The gable windows are about 0.2–0.4 m low against the front pano (model 9.00–10.30, pano about 9.2–10.7). Revisit
  them together with defect 1.
- 319's ground-floor murals, the cream signboard under the awning and the terrace planters are still unmodelled, as
  NOTES lists. Fine.

## Notes for the export pass

- Fix defects 1–3 first. Defect 1 changes the massing (and so the shadow proxy): re-run `facades.py` (it re-execs the
  massing), then `hero.mjs verify` and expect the roof median to stay ≤ 0.13 and model-only cells to stay 0.
- Then `export` and `pack` with `--accept-iou` and the NOTES reason.
- The window positions in defects 2 and 4 come from the Google 3D mesh and are ±0.5 m.
- Integrate step: add the `data/signs.json` style NOTES suggests for `SIGN_1`: cream serif capitals, no background,
  on the valance.

## Fixes after review (export pass, 2026-12-09)

All fixes are in the re-runnable scripts (`src/massing.py`, `src/facades.py`; pre-fix copies kept as
`src/*_preexport.py.bak`). `facades.py` re-execs the massing, rebuilds every facade collection, box-maps UVs
(1 unit = 1 m) on every mesh, verifies and saves.

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | E-W gables single pitch | `GABLE_S` / `GABLE_N` now carry the knees at h 11.25 as proposed (S: v 3.30 / 7.60, N: v 13.90 / 18.20). The bargeboards in `F_Gables` follow the broken rake (two segments per side), and each front knee has a cream kneeler return (`F_Gables_detail`). The bellcast flare uses the lower pitch. Front gable windows re-fitted to h 9.20-10.55 with the hood to 10.95 (pano about 9.2-10.7). The N-slope chimneys still clear the new roof (S_n1 by 1.5 m, N_west's stack by 0.5 m) |
| 2 (medium) | Blank S cross-gable wall over 407 | New `CRAIG_317_319_FACADE_S` / `F_S_skin`: a brick skin 0.10 m proud of the gable end (v -0.30), following the gambrel outline from h 8.05 (above 407's coping, Z 13.82) to the apex. It carries two punched 1-over-1 windows at u 8.0-8.8 and 13.5-14.3, sill h 8.6, head 9.9, with stone sills and lintels. `F_S_coping` moved out onto the skin (w 0.13) and now starts at h 8.05 |
| 3 (medium) | Uniform terrace parapet | 319 (v 10.6-19.35): solid brick patio wall with a stone cap to h 2.35 along S Craig and the Filmore end. 317 (v 0-8.6): a low brick planter on the sidewalk line (u 0.30-0.70, stone cap to h 0.30) with a mulch bed behind it. The terrace edge is set back to u 1.20, with a black iron rail (8 posts, top and mid rails, `MAT_MullionDark`, in `F_Terrace_iron`, cm_collide 0). The stair's S side is closed now that the paving no longer hides it. No model-only cells |
| 4 (low) | Rear gables blank | The same hooded double window (1.9 m, casing, sill, hood) is centred on both rear black-slate gables (u 18.65 / 18.45) |
| 5 (low) | Coplanar faces | Lintel and sill boxes now start at the skin plane (w OFF), so they meet the reveals edge-on (in `window()` and the 319 ground-floor stones). Breast slots at OFF + 0.135. `M_Dormer_N` cheeks are `MAT_BrickRed`. `F_En_skin` stops at h 7.85 south of v 16.05 and at h 8.00 north of it. `CROSS_N`'s E eave is 8.00 (= the `M_Gable_N` foot). The Filmore NE corner piece stops at 8.00. Ridge caps run 6 cm past the gable faces, and the cross-ridge caps lose their buried N end. Chimney bottoms are at h 7.97 |
| 6 (low) | Brick stack at the rear apex | `M_Chimney_S_rear` is now a brick base to h 14.60, plus `M_Flue_S_rear`: a 0.3 x 0.3 m `MAT_WhiteMetal` flue to h 16.40 (in the massing, so the shadow proxy keeps it), with a rain-cap band |
| 7 (nits) | Cornice over the breast; gable windows low | The cream crown runs across the chimney breast, 0.12 m further out. Gable windows: see 1 |

**Coplanar check.** The audit's COPLANAR test compares axis-aligned bounding boxes. On this 5-degree grid that
over-reports faces that only touch (`renders/review/audit_after_fix.txt` still lists the lintel / reveal pairs).
A true polygon-overlap version of the same test (convex clipping in the face plane, overlap > 0.002 m², tolerance
5 mm) reports **0 different-material overlaps** after the fixes. The remaining same-material overlaps are buried
massing faces.

**Verify** (`hero/verify.json`, `--accept-iou`):

| Metric | Before | After |
|---|---|---|
| `roof_residual_median_abs` | 0.126 | **0.125** |
| `roof_residual_p95_abs` | 0.403 | 0.403 |
| `iou_lidar_tolerant` | 0.6819 | **0.7382** (the 319 patio wall now covers the 2024 tent cells) |
| `cells_lidar_only_beyond_1m` | 209 | 172 |
| `cells_model_only_beyond_1m` | 0 | **0** |
| `model_max_z` | 22.21 | 22.23 (flue top, Z 22.2) |

The model only grew, so the 172 lidar-only cells are a subset of the 209 the review classified as all outside the
walls. Waiver: "lidar-only cells are all outside the walls: 407 S Craig's roof (S party wall), the 2024 Lucca patio
tent removed by Sep 2026, a vehicle on Filmore St, way/173059419 across the rear passage, and the S Craig street tree
and pole; model-only cells 0".

**Budgets / pack:**
- `hero.mjs stats`: ok. 3,973 tris, 11 materials, glass naming ok, `SIGN_1` text ok.
- `SHADOW` 388, `COLLIDER` 2,564 (no collapse).
- `public/models/craig_317_319.glb`: 151.8 kB, 8 meshes / 11 primitives, 3,963 tris. `hero/pack.json` ok.

Check renders are in `renders/export/` (WORKBENCH, under the render lock).
