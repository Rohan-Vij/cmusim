# 1020 Devonshire Road: independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. `verify` and `stats` were run straight through `hero.py`
into `renders/review/verify_review.json` and `stats_review.json`, so the builder's `hero/verify.json` (which carries the
IoU waiver) was not overwritten. Scripts in `renders/review/` (adapted from the 1026 Devonshire review):
- `rv_audit.py` writes `audit.txt`. It covers object bounds in grid G and bottoms against the DEM, materials,
  `cm_collide`, UVs, massing closure, buried / high-sill glass, clipped coplanar overlaps across objects, a normals
  heuristic, and a 0.25 m top-down ray grid over the whole house that looks for roof holes.
- `probe.py -- u0 u1 v0 v1 z0 z1 [name]` dumps the faces inside a grid-G box.
- `multi.py` makes WORKBENCH renders:
  - `top` and 8 obliques `obl000` … `obl315`;
  - eye level `e ne n nw w sw s se porch garage frenchdoor`;
  - close-ups `roof_e canopy eave_jn chim_w chim_ridge wing_gable waddition dormers_w dormer_n under_canopy`;
  - Street View matches `sv_front sv_ne sv_ne278`.

  Contact sheets are `sheet_obl.png`, `sheet_eye.png` and `sheet_close.png`.

Every render run and the Chrome session held a `render-lock.mjs` slot (owner `devonshire_1020`), and all were released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: rotated +0.9° about
(125, 180), +u E (street front), +v N (toward 1016). The model is `DEVONSHIRE_1020` in `blender/devonshire_1020.blend`,
built by `src/massing.py` + `src/facades.py`: 48 mesh objects, 4,878 tris, 8 materials, 1 sign.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run. The results are identical to the facade pass. Without `--accept-iou`
  the gate reports the IoU miss.
- `rv_audit.py`, `probe.py` and the renders above.
- The raw lidar returns in `src/_pts.npy` over the two front dormers (see defects 1-2).
- Google Street View, Sep 2023 (looked at only, nothing saved or traced):
  - pano `fTR7OptvncF3b8640nxy4g` (40.4465888,−79.9438131), heading 270 at 75° FOV, plus zooms at 20-30° FOV on the
    porch / garage (268°), the wing dormer / link / hip dormer (272°, pitched up 16°) and the main front (290°);
  - pano `BFR7Jaqn-nftC1xxLv6EtQ`, heading 245.
- One Google Maps 3D oblique from the NW (heading 135). Trees cover most of the back. It shows the main N face with
  the flat-topped N dormer, the ridge chimney, the W stack, the dark near-flat W-addition roof and the paved terrace.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.06 m and p95 0.171 m (only 6 DSM cells), bias +0.037, `cells_model_only_beyond_1m` 0. The raw-point check in NOTES.md (1,790 returns, median 0.059 m) is the stronger evidence, and it holds. On the head-on pano the window bays sit at 0.33 / 0.72 of the front width, against 0.30 / 0.72 in the model. The front width, the storey heights and the garage / porch / main block proportions all scale correctly. |
| Massing | 4 | Hipped main block, two-storey link under a hipped cross roof, steep S-gabled garage wing, open porch canopy, near-flat W addition, exterior W stack and ridge chimney: all match the panos, the 3D oblique and the lidar planes. All 15 massing volumes are closed (0 non-manifold edges, positive volumes). One point off because two street-facing dormers have the wrong roof form (defects 1-2). |
| E front (Devonshire Rd) | 4 | Bays, rusticated quoin strips, plum shutters with shutter dogs, the link window and the oblique S-wall window, garage lantern, porch posts, door, `SIGN_1` "1020" and the downspout onto the canopy all match the pano. One point off for the gabled dormers (defects 1-2), the shallow porch canopy and its white cornice (defect 3), and the windows modelled as 1/1 where the real ones are casement pairs (defect 4). |
| N side | 3 | Seen only in the Google 3D oblique (trees). The flat-topped N dormer matches. The window layout (3 up, 2 down) is plausible but unconfirmed (±0.5 m). |
| S side | 3 | The main S-wall upstairs window over the porch is right (pano). The wing S gable openings are assumed. |
| W / back | 3 | Never seen clearly: trees, plus a fence on the terrace side. The model is plausible and consistent with the lidar: the stack with shoulders, the sunroom windows and French doors, and the dormer windows. Everything here is assumed. |
| Roofs | 4 | 0 holes in the 0.25 m top-down ray grid (first hits: shingle 2,627, membrane 306, metal 117, concrete 58, white 57, masonry 19). Dark gutters and white downspouts match the pano. One point off for the two dormer caps (defects 1-2). |
| Ground contact | 5 | Every skin and massing base is 0.54-0.97 m into the DEM. The trim bottoms are 0.03-0.10 m into it (one NW downspout vertex is +0.01). No glass or door is buried. All `HIGHSILL` hits are upper-floor or dormer windows, as intended. The garage door bottom (8.98) is at grade (DEM 9.01). |
| Entrances & street | 5 | Front door at (128.49, 177.50), sill 9.20, on a porch slab at 9.17 with a single 0.19 m riser along the E and S edges from the walk / driveway (8.97-8.98). The lattice posts (`cm_collide 0`) leave a 3.0 m opening (v 175.87-178.86) and nothing blocks the door. The double garage door sits at grade on the driveway. The W French doors (assumed) have a concrete step at 9.21 and a sill at 9.24. These match NOTES.md "Entrances" and the pano. |
| Model quality (web) | 4 | `hero.py stats` passes every check: 4,878 of 60k tris (in line with the other Devonshire heroes at 2.8k-6.7k); glass naming ok; SHADOW 220 of 3,000 from the 15 massing objects; COLLIDER 2,662 of 16,000 (266 relief parts dropped); all trim, detail and sign objects have `cm_collide = 0`; every mesh has UVs; no degenerate faces; `SIGN_1` has `text`. The material count is 8, which is exactly the 8-mesh budget, so no fix may add a material. One point off for the canopy / wing-eave interpenetration (defect 3). The remaining coplanar overlaps are all hidden. |

## Lidar metrics

`hero.py verify devonshire_1020`, re-run 2026-12-13, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.06 m (6 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✔ |
| roof_residual_p95_abs | 0.171 m | ≤ 1.0 ✔ |
| roof_bias_median | +0.037 m | |
| iou_lidar (raw) | 0.4648 | |
| iou_lidar_tolerant | **0.5845** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.655 | (OSM is ~0.5 m off and undersized; see NOTES.md) |
| cells lidar-only > 1 m | 177 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 19.88 (W flue) / 20.34 | |

**The IoU waiver is fair.** The panos show the big front-lawn tree, the spruce S of the wing and the trees behind the
house, and the 3D oblique shows canopy over most of the back yard. The verify samples line up with those trees and
neighbours:
- (115-117, 173-185) are the W terrace trees;
- (118-127, 167-169) are the crowns over the 1026 side;
- (130, 171) is the crown over the wing's SE corner;
- (120-128, 189-193) are the 1016 outline and its trees.

`src/audit.py` accounts for all 185 lidar-only cells and leaves none unexplained. With so few DSM cells, the raw-point
check is the real roof evidence, and I accept it.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The garage-wing E dormer is flat-topped, not gabled.**
- **Where:** `M_Wing_DormerE` (face u 128.20, back u 125.90, cheeks v 172.85 / 174.75 at z 14.15, ridge along u at
  v 173.80, z 14.60) and the white rake boards / pediment in `F_Dormer_WingE_detail` (u 128.20-128.28, z 13.08-14.63).
- **Evidence:**
  - The pano zoom (272°, pitched up) clearly shows a box dormer with a flat top and a thin dark-brown cap / fascia. It
    has light-painted lap-siding cheeks and a pair of tall sashes. There is no triangle and no white rake.
  - The raw returns agree. 39 returns over u 126.6-128.4 read 14.38-14.55 across v 173.4-174.7, roughly level, and fall
    off only at the edges (14.17 at v 173.0, 14.26 at v 174.73). A gable with the modelled ridge would read about 14.3 at
    v 174.5, but the measured value there is 14.53.
- **Effect:** the most visible dormer from the street reads as a Colonial pedimented dormer instead of the
  French-Provincial flat box.
- **Fix:** in `massing.py`, give `M_Wing_DormerE` a flat top at z 14.50 over v 172.85-174.75 (keep the face and the
  buried back). In `facades.py`, replace the rake boards with a 0.10 m dark cap / fascia band (`MAT_RoofMembraneDark`,
  as the gutters read; do not add a material) that overhangs the face and cheeks by 0.08 m. The window head can then
  rise to ≈ 14.25. Re-run verify: the residuals at (127-128, 173-175) should go down.

**2. The main-block E hip dormer is flat-topped, not gabled.**
- **Where:** `M_Main_DormerE` (face u 130.60, back u 128.60, cheeks v 182.00 / 183.70 at z 16.60, ridge v 182.85 at
  z 17.05) and the pediment in `F_Dormer_HipE_detail` (u 130.60-130.67, z 15.83-17.08).
- **Evidence:**
  - The pano (272° pitched up, and 245° from the NE pano) shows the same flat box as defect 1, with a dark flared cap
    and lap-siding cheeks.
  - The returns over u 129.3-130.4, v 182.5-183.5 read 16.93-17.11, level. The modelled gable would put them at
    16.81-16.89 near the cheeks.
- **Fix:** in `massing.py`, give `M_Main_DormerE` a flat top at z 17.00 over v 182.00-183.70. In `facades.py`, give it
  the same dark cap band as defect 1 (0.10 m, overhang 0.08) and drop the white pediment. Keep the small window. The
  pano shows a two-leaf casement with a transom bar, so the 4-light reading is acceptable.

### LOW

**3. The porch canopy is too shallow, has a white cornice where the real one is dark, and cuts the wing eave.**
- **Where:**
  - `M_Porch_Roof`: top 12.42 at the wall (u 128.45) to 11.90 at u 130.95, with a 0.28 m white fascia. The flare is
    only at u 130.53-130.95.
  - The wing E eave fascia / gutter in `F_Roof_detail` (fascia bottom 12.32) along v 175.55-178.0, where the canopy
    top crosses it (`eave_jn.png`). This is the known artefact in NOTES.md.
  - The door casing in `F_Front_detail` around (128.49, 177.45).
- **Evidence:** the pano zoom (268° / 290°) shows the following:
  - The canopy is a pronounced concave bell-cast hood in light standing-seam metal. Nearly flat at the front edge, it
    sweeps up steeply to meet the link wall just under the upstairs window sill (`F_Front_skin` glass at z 12.85). That
    puts it clearly **above** the wing eave, and the wing eave and gutter stop at the canopy's S edge.
  - The fascia has a dark plum/brown cornice band over a white frieze carrying raised "1020" numerals.
  - The door has a wide plum/burgundy casing.
  - The small window S of the door is a narrow two-light casement, not a 4-light window.
- **Fix:**
  - **Canopy profile:** in `massing.py`, re-profile `M_Porch_Roof`'s top as a concave curve through (130.95, 11.90),
    (130.5, 11.95), (129.0, 12.36) and (128.45, ≈ 12.75), with 6-8 segments. That keeps the lidar points (12.36 → 11.88
    over u 129.0-130.5) and stays 0.10 m under the link sill. Bend the standing seams to follow it.
  - **Wing eave:** end the wing E eave overhang, fascia and gutter at v 175.55 (the canopy's S edge). This also removes
    the interpenetration.
  - **Colours:** in `facades.py`, add a 0.08 m `MAT_ShutterPlum` cornice strip on top of the fascia beam (E face and
    both ends) and make the door casing `MAT_ShutterPlum`.
  - **Optional:** make the S window under the porch a narrow 2-light (≈ 0.45 × 0.9 m).
  - Re-run verify; the porch cells are not in the 6 compared cells, so the metrics should not move.

**4. The front windows are casement pairs, not 1/1 double-hung.**
- **Where:** the four E-front windows in `F_E_skin` / `F_E_detail` at v 181.45 / 184.65 (ground 9.80-11.25, upper
  12.75-14.15), and the link window at v 177.80.
- **Evidence:** the 290° pano zoom shows each opening split by a central vertical mullion, with no horizontal meeting
  rail. These are French-style casement pairs, which fits the house's style. The link window and the S-wall window look
  like single tall casements.
- **Fix:** in `facades.py`, swap the horizontal meeting rail for a central vertical mullion on the four E windows. Using
  the same casement detail for the assumed N / W / S windows keeps the house consistent. This is triangle-neutral.

**5. The garage door panel layout is wrong.**
- **Where:** `F_Front_detail` garage door, v 170.60-175.40, head 11.25 (a 4 × 8 grid of near-square raised panels).
- **Evidence:** the 268° pano zoom shows 4 sections × 4 long raised panels.
- **Fix:** in `facades.py`, use 4 columns of panels per row (each ≈ 1.1 m wide). This has fewer triangles.

**6. A downspout is missing at the porch's S edge, and the one at the wing's SE corner is unconfirmed.**
- **Where:** `F_Front_detail` downspouts. The pano shows a white downspout from the wing E gutter down to grade at the
  canopy's S edge (u ≈ 128.55, v ≈ 175.5), right beside the S lattice post. The modelled one at the wing SE corner
  (v ≈ 170.3) is marked ASSUMED in NOTES.md, and the pano does not show it (that corner is behind the spruce).
- **Fix:** add a 0.08 m white downspout at (128.55, 175.45) from the gutter to grade. Keep or drop the SE-corner one.
  This pairs naturally with ending the wing gutter at v 175.55 (defect 3).

**7. Manifest content.**
- When `hero.mjs manifest` writes `data/heroes/devonshire_1020.json`, set `"cmu": false`. 1020 is not on the CMU
  parcel list of 2026-12-09, and public records show private owners.
- Never record owners' or residents' names anywhere in the manifest or the notes.
- Put "rear (W) elevations, W addition, N ground floor and wing S gable openings assumed (trees, fence)" in the `note`.
- Carry the IoU waiver reason from `hero/verify.json` into `metrics.iouWaiver`.

## Things checked and found correct

- **Front layout against the head-on pano:**
  - the main block's two bays and their heights under the frieze;
  - quoin strips of equal stacked blocks;
  - plum shutters with iron shutter dogs;
  - the narrow link window and the oblique S-wall window;
  - the garage lantern centred over the door;
  - the house number "1020" (legible on the frieze) as `SIGN_1` centred over the door;
  - the downspout from the link eave onto the canopy;
  - the ridge chimney with its cap. The antenna is rightly left out.
- **Wing gable:** the lidar holds the ridge at 16.2 to v 170.0. The pano's sloped left edge is perspective plus the
  16° pitch, not a hip. The S gable is right.
- **Massing overlaps:** `M_Wing_Walls` runs to v 179.2 under `M_Link_Walls`, and its E face is coplanar at u 128.45
  over 11.15 m². That face is covered by `F_Front_skin` (0.10 m proud) and by recessed glass at +0.03, so nothing shows.
  The `M_Main_Roof` / `M_Link_Roof` soffits are coplanar at z 14.57 (both `MAT_TrimWhite`), almost entirely inside the
  walls. The other pairs are bottoms at 8.21 underground.
- **Normals:** the 32 "inward" faces in the audit are all artefacts of the heuristic. Massing volumes are positive. The
  flagged skin faces at u 128.55 / v 179.05 / u 121.35 point away from the house; the heuristic used the porch and
  W-addition centres for them. The renders show no back-face holes.
- **Porch ceiling:** it is `MAT_TrimWhite` (probe). It reads dark in `under_canopy.png` only because of WORKBENCH
  lighting.
- **Proxies:** SHADOW comes from the 15 massing volumes (220 tris, the open canopy included). COLLIDER is
  render-minus-relief (2,662 tris), so the lattice posts, shutters, trim and sign never collide.

## Fixes after review (export pass, 2026-12-13)

All fixes are scripted: `src/massing.py` and `src/facades.py` (facades.py re-execs massing.py, rebuilds every facade
collection, box-projects the UVs at 1 unit = 1 m on all 49 meshes, runs the lidar check and saves). The pre-fix
facades.py is kept as `src/facades_preexport.py.bak`.

1. **Wing E dormer (medium): fixed.** `M_Wing_DormerE` is now a flat-topped box (top z 14.50 over v 172.85-174.75,
   face u 128.20, back buried in the wing slope). The white rake boards are gone. A 0.10 m `MAT_RoofMembraneDark` cap
   overhangs the face and both cheeks by 0.08 m (z 14.42-14.52). The window pair's heads rise to 14.25.
2. **E hip dormer (medium): fixed.** `M_Main_DormerE` is now a flat-topped box (top z 17.00 over v 182.00-183.70), with
   the same dark cap (z 16.92-17.02, 0.08 m overhang). The white pediment is gone; the small 4-light window is kept.
3. **Porch canopy (low): fixed.** `M_Porch_Roof` is now a concave hood in 8 segments,
   z = 11.90 + 0.85 (1 - t)^2.4 with t = (u - 128.45) / 2.5. It passes 12.75 at the wall (0.10 m under the link sill
   block), 12.36 at u 129.0, 11.91 at u 130.5 (raw 11.88-11.95) and 11.90 at the E edge. The standing seams follow it. The wing roof is
   split at v 175.55 (`M_Wing_Roof` / `M_Wing_RoofN`): N of the canopy's S edge the E eave ends flush with the wall line
   under the hood, so the overhang, fascia and gutter stop at v 175.55 and the interpenetration is gone. A 0.08 m
   `MAT_ShutterPlum` cornice runs on top of the E fascia beam and along the hood's S end. The door casing is
   `MAT_ShutterPlum`. The window S of the door is now a narrow 2-light (0.45 x 0.90 m).
4. **Front windows (low): fixed.** `window()` takes `kind`: the four E windows (and, for consistency, the assumed N / W /
   S and W-addition windows) are casement pairs with a central vertical mullion and no meeting rail. The narrow link
   window and the S-wall window are single tall casements. The dormer windows are unchanged.
5. **Garage door (low): fixed.** 4 sections x 4 long raised panels (about 1.1 m each).
6. **Downspout (low): fixed.** A 0.08 m white downspout runs from the wing E gutter to grade at v 175.45, at the porch's
   S edge. The assumed SE-corner one is kept.
7. **Manifest (low): done.** `data/heroes/devonshire_1020.json` has `"cmu": false`, no owner or resident names, the
   assumed openings in `note`, three eye-level viewpoints, and the IoU waiver carried into `metrics.iouWaiver`.

Checked after the fixes (renders in `renders/export/`, taken inside the render lock): the head-on Street View match,
the canopy / wing-eave junction (clean, no interpenetration), the porch and garage close-ups, the E roof.

- **Verify** (`hero.mjs verify --accept-iou`, same waiver): roof median 0.06 m, p95 0.171 m, tolerant IoU 0.5845
  (waived), 0 model-only cells, gate ok.
- **Stats:** 4,910 tris, 8 materials, shadow 236 tris (16 massing volumes), collider 2,704 tris (no collapse).
- **Pack** (`--glass-id`): 150.2 kB, 8 meshes / 8 primitives, 4,900 tris, ok.
