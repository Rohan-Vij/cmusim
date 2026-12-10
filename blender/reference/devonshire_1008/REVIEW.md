# 1008 Devonshire Road: independent fidelity review

Reviewer pass 3, 2026-12-10. I did not build this model and changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. I ran `verify` and `stats` straight through `hero.py` into
`renders/review/verify_review.json` and `stats_review.json`, so the builder's `hero/verify.json` and `hero/stats.json`
were not overwritten. The scripts in `renders/review/` are adapted from the 1021 Devonshire review:
- `rv_audit.py` writes `audit.txt`. It checks object bounds in grid G and their bottoms against the DEM, materials,
  `cm_collide`, UVs, massing closure (non-manifold edges, signed volume), buried and high-sill glass/doors, coplanar
  overlaps across objects, and a normals heuristic. It also casts a 0.25 m top-down ray grid over the house to look
  for roof holes.
- `probe.py -- u0 u1 v0 v1 z0 z1 [name]` dumps the faces inside a grid-G box. `signchk.py` dumps `SIGN_1`.
- `multi.py` makes WORKBENCH renders:
  - `top` and 8 obliques `obl000` … `obl315` (named by the world heading the camera looks toward);
  - eye-level views `e ne n nw w sw s se door garage`;
  - close-ups `gable_e clere chim valley vest rear`;
  - `sv_front sv_ne sv_se` from the builder's cameras (`renders/_views.txt`, eye 2.5 m);
  - `pano_front` and `pano_ne`: true Street View matches. Same pano position, URL heading and pitch, and the
    screenshot's focal length (the `60y` in the URL is the vertical FOV, so f = 347.5 / tan 30° ≈ 602 px at
    1536 × 695). These line up with the screenshots to within a few pixels (see "Things checked").

  Contact sheets: `sheet_obl.png`, `sheet_eye.png`, `sheet_close.png`, `sheet_sv.png`.
- A raw-point roof check on `src/_pts.npy` (inline python, results below).

Every render run and both Chrome sessions held a `render-lock.mjs` slot (owner `devonshire_1008`), and every slot was
released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: rotated +0.9° about
(124, 215), +u E (toward Devonshire Rd, so the front faces +u), +v N (toward 1004). The model is `DEVONSHIRE_1008` in
`blender/devonshire_1008.blend`, built by `src/massing.py` and `src/facades.py`: 32 mesh objects, 3,210 tris,
7 materials, 1 sign.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run. Results identical to the facade pass.
- `rv_audit.py`, `probe.py`, the raw lidar points, and the renders above.
- Google Street View, Sep 2023 (looked at only; nothing saved or traced):
  - front head-on (40.4469499, −79.9438281, heading 268), full view plus a zoom on the facade;
  - from 1004 (40.447044, −79.9438304, heading 235), plus a 22° zoom on the ribbon window / garage / N wall
    (heading 246) and an upward zoom on the clerestory and the N wall's tall window (heading 250, pitch +22);
  - from 1016 (40.4468604, −79.9438264, heading 305): the conifer hides the S wall; only the E gable shows.
- Google Maps satellite top-down (roof outline, chimney position). Google 3D obliques were all tree canopy here,
  as the builder said.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Raw-point roof check over 955 returns (chimney excluded): median \|r\| **0.019 m**, p95 0.097 m, bias +0.008. That is better than the builder's 0.022. Per plane: S 0.010, N 0.009, shed −0.001. `cells_model_only_beyond_1m` = 0. Chimney: 12 returns at u 125.02–126.11, v 208.75–209.49, max z 17.49; the cap top is 17.50. In `pano_front` the gable apex, the chimney top (29 px under the apex against 33 px in the pano), the S and N edges, the vestibule edges and every front opening land within a few px of the screenshot. |
| Massing | 4 | The S gable (28°), the N shed rising to a flush N wall (19.5°), the valley, the exterior S chimney and the projecting vestibule all match the lidar planes, the head-on and NE panos and the satellite top-down. All 7 massing volumes are closed (0 non-manifold edges, positive volumes). One point off: the vestibule roof is a lean-to with vertical side triangles, and the real roof is a hipped lean-to (defect 1). |
| E front (Devonshire Rd) | 4 | Matches the head-on pano opening for opening:<br>- the brick / board split just above the 2nd-floor heads, on the S bay and the middle strip;<br>- the 3-light picture window and the two 2-light upper windows;<br>- the louvred apex vent and the downspout down the valley line;<br>- on the N block: the ribbon window, the trapezoid clerestory under the shed edge, the round light, and the rust-red sectional garage door in a brick base;<br>- on the vestibule: the small window, the `1008` plaque (`SIGN_1`) and mailbox, two square sconces, the coral-red panelled door, the fascia band, the landing with its steps falling S, and black rails.<br>One point off: the vestibule roof shape (defect 1) and the ribbon window's narrow outer lights (defect 4). |
| N side | 3 | The flush wood-clad high wall, the brick base along the driveway, the dark N fascia, and a tall window high near the E end with a small window under it are all right. But both real windows are about twice as wide as modelled (defect 3). The W part of the wall is hidden by the hedge and trees, so the 1.25 m window at u 121.5 is assumed. |
| S side | 3 | Hidden by the conifer in every view, so assumed. The chimney position matches the lidar and the satellite top-down. The brick-to-14.85 / boards-above treatment carries the visible E-gable logic around. |
| W rear | 3 | Never seen, so assumed: a back door, windows, and a concrete stoop. Plausible, but the stoop has 0.50 m risers (defect 6). |
| Roofs | 4 | All three roofs are shingle, with dark fascias, rake boards, and a valley gutter. The 0.25 m top-down ray grid finds **0 holes**: first hits are shingle 1,832, concrete 115 (chimney cap, landing, stoop), dark trim 37. One point off for the missing vestibule hips (defect 1). The satellite shows two or three small plumbing vents on the N slope and the shed, which are not modelled (nit, not listed). |
| Ground contact | 3 | Door sills sit on their landings: front door 10.15 on the landing at 10.10, back door 10.15 on the stoop at 10.10. Every skin and massing base is 0.3–1.8 m into the DEM. But the garage door (7.70–9.40) stands where the 1 m DEM is at 8.1–8.9, so up to 1.2 m of it is under `REF_terrain` (the audit's `BURIED` hits). The real driveway cut is at about 7.7 (defect 2). This is a terrain problem, not a model error. The rear stoop's risers are too tall (defect 6). |
| Model quality (web) | 4 | `hero.py stats` passes every check:<br>- 3,210 of 60k tris; 7 materials (≤ 8 meshes after pack);<br>- `MAT_Glass` is the only glass and the only non-culled material;<br>- SHADOW 84 of 3,000 tris (the 7 massing objects); COLLIDER 1,028 of 16,000 (325 relief parts dropped);<br>- every detail object and `SIGN_1` has `cm_collide = 0`; every mesh has UVs; no faces are degenerate;<br>- `SIGN_1` has `text` = `1008` and is a 10-tri box.<br>The 9 "inward" faces in the audit are artefacts of its centre heuristic. I checked each one: for example, the `F_E_M_skin` glass normal is +u (outward), and the `M_Porch_Walls` W face and the `M_Chimney_S` N face are buried inside the main walls. One point off for six small coplanar sill / reveal pairs (defect 5). |

## Lidar metrics

`hero.py verify devonshire_1008`, re-run 2026-12-10, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.209 m (33 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✘ (explained below) |
| roof_residual_p95_abs | 0.357 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.209 m | |
| iou_lidar (raw) | 0.3547 | |
| iou_lidar_tolerant | **0.474** | ≥ 0.95 gate ✘ (needs `--accept-iou`), ≥ 0.97 target ✘ |
| iou_osm | 0.7097 | the OSM outline misses the vestibule and its S line is ~0.4 m N (NOTES.md "OSM vs measured") |
| cells lidar-only > 1 m | 172 | trees, shrubs, neighbour (see below) |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max_in_footprint | 17.67 / 19.76 | the max is the chimney flue tile; the DSM max is tree crown over the NW corner |

**The roof-median target miss is a DSM artefact, and I accept it.** The worst cells are the valley row (v 216–217:
model 15.55–15.57, DSM 15.90–15.92) and the cells next to the ridge. In every one the model is 0.25–0.37 m under the
DSM, which is the 1 m max-surface smear on 28° planes. Against the raw returns the planes are exact:
- median |r| 0.019 m, bias +0.008 over 955 returns;
- valley band (v 216.5–217.3, 79 returns): median +0.09 m, the gutter and the V;
- no return above the roof by more than the trees.

Raising the roof to chase the DSM would put it about 0.2 m over every real return.

**The IoU waiver is fair.** The lidar-only cells are all off the house:
- (114–124, 204–209): the big conifer SE and the trees S of the house;
- (117–131, 223–226): the hedge and the trees along 1004 and over the NW corner. Their returns at
  v 220.6–221.3 are at z 17–20.6, above the roof;
- the WQED-lot tree row;
- 9 cells of 1016 Devonshire.

`src/_audit.json` puts none of them inside the model or the OSM outline. Recommended waiver text for the export:
`--accept-iou "tree canopy (conifer SE, trees S and over the NW corner, WQED lot row), hedge and shrubs, 9 cells of
1016; 0 model-only cells, raw-point roof median 0.019 m"`.

`hideProcedural`: none needed beyond the hero's own way.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The vestibule roof is a lean-to with vertical wood triangles on its sides. The real roof is a hipped lean-to with a
level eave all round.**
- **Where:**
  - `M_Porch_Roof` (u 127.35–129.93, v 213.26–217.14): 13.40 at the wall, 12.67 at the front edge, with flat N and S
    ends.
  - `M_Porch_Walls` top slopes 13.17 → 12.41.
  - `F_P_S_skin` / `F_P_N_skin` carry a `MAT_WoodRedBrown` triangle from 12.22 up to 13.14. `F_P_S_detail` /
    `F_P_N_detail` have battens stepping up to 13.05.
- **Evidence:**
  - Head-on pano: the roof outline rises from the eave at both ends to a flat top against the wall that is about half
    the vestibule's width. The dark fascia band is the same height (about 0.5 m) on the front and on both sides.
  - NE pano: a shingled N hip facet over a level fascia.
  - Lidar, residuals against the lean-to plane:
    - within 0.4 m of the S / N edge: −0.19 / −0.25 m;
    - 0.4–0.8 m from the edge: −0.19 / −0.12 m;
    - 1.2–1.6 m from the edge, and the centre band: +0.01 to +0.03 m.

    The roof falls toward both side edges, which is a hip.
- **Fix:** in `massing.py`, make `M_Porch_Roof` a hipped lean-to:
  - Keep the measured front facet: 13.40 at u 127.35, 12.67 at u 129.93, 17°.
  - Hold the eave at 12.67 along the N and S edges too (v 213.26 / 217.14).
  - Run the hip lines from the front corners (129.93, 213.26 / 217.14, 12.67) to the wall at about
    (127.35, 214.3 / 216.1, 13.40). Keep the 0.25 m slab.
  - Make the `M_Porch_Walls` top level at about 12.41.
  - In `facades.py`, end the side skins' wood band at the soffit (12.22–12.42 on all three sides), and cut the side
    battens to that band.
  - Optional, from the pano: a dark wood header box over the door recess inside the fascia band.

  Re-run verify: the porch cells move by under 0.1 m on average, and the shadow / collider follow the massing.

**2. The terrain buries up to 1.2 m of the garage door (terrain / landscape, not a model error).**
- **Where:** the garage door in `F_E_N_skin` / `F_E_N_detail`, v 217.44–219.90, from 7.70 to 9.40. In front of it the
  1 m DEM is 8.91 / 8.60 / 8.20 at u 128 / 129 / 130 on v 217.5–218.5, and 8.10 / 7.81 / 7.73 on v 219.5–220.5. The
  real driveway is cut down to the door at about 7.7: the head-on pano shows the door's full height above the paving.
  The audit flags 8 `BURIED` door faces.
  - In `pano_front` and `sv_ne` the terrain covers the lower half of the door. The sim's `src/terrain.ts` draws the
    same lidar DEM and the pipeline has no terrain carving, so the same will happen in game.
- **Fix:** do not raise the door; it is right. This needs a terrain change outside this lane: a driveway cut / ramp to
  about 7.7 over roughly u 127.4–133, v 217.2–220.6, falling to the street driveway at 7.5. Hand it to the landscape
  / terrain owner. Until then, record "garage door partly under the 1 m DEM: the driveway cut is not in the terrain"
  in the manifest `note`.

**3. The N wall's two E windows are about half their real width.**
- **Where:** `F_N_skin` glass (v 220.53):
  - the tall window at u 125.70–126.35, z 12.80–15.30, with its transom at 14.05;
  - the small window at u 125.75–126.35, z 11.10–11.80.

  Both are 0.60–0.65 m wide. Their frames and sills are in `F_N_detail`.
- **Evidence:** `pano_ne` reproduces the 1004 pano's camera, so the two images can be compared directly. Relative to
  their height, the real windows appear about 2.4× wider than the rendered ones:
  - tall window: width / height 0.31 in the pano against 0.13 in the render;
  - small window: 0.75–0.9 against 0.32.

  That makes them roughly 1.3–1.5 m wide. The upward zoom shows the tall one as two lights side by side. Both sit
  close to the NE corner, with their E edges about 0.3–0.5 m in from it. Heights and sill levels agree with the model
  to about 0.2 m. The measurement is from a grazing angle (about 22° to the wall), so take another look at the pano
  before moving anything.
- **Fix:** in `facades.py`, widen both openings to about 1.3 m, u ≈ 125.7–127.0. Split the tall one into two lights
  with a vertical mullion and keep its transom. Move the frames and sills with the openings.

### LOW

**4. The ribbon window's narrow outer lights are too narrow.**
- **Where:** `F_E_N_skin` / `F_E_N_detail` ribbon window, v 217.32–219.90, with mullions at v 217.60 / 219.60, so the
  outer lights are 0.28 / 0.30 m.
- **Evidence:** the 1004 zoom pano shows narrow / wide / narrow lights in proportions of about 0.21 / 0.55 / 0.24 of
  the width.
- **Fix:** move the mullions to about v 217.86 and 219.28.

**5. Six sill tops are coplanar with the brick or board reveal bottoms (z-fighting).**
- **Where:** all are listed in `audit.txt` as `COPLANAR`:
  - `F_N_detail` / `F_N_skin` at z 13.48 (u 121.5), 12.80 and 11.10 (u 126.0);
  - `F_W_detail` / `F_W_skin` at z 13.48 and 10.85 (v 218.7);
  - `F_E_N_detail` / `F_E_N_skin` at z 10.85 (the ribbon window).

  Together they cover 0.43 m².
- **Fix:** in `facades.py`, put those sill tops 0.01 m above the reveal bottom, as on the other windows. Or drop the
  reveal bottoms by 0.01 m.

**6. The rear stoop has two 0.50 m risers.**
- **Where:** `F_Entry` at the back door. The stoop top is 10.10 (u 117.30–118.35, v 214.30–215.70), with one step at
  9.60 (u 117.0–117.3) and the yard at about 9.1 (DEM 9.11).
- **Fix:** give it about five 0.20 m risers, or three steps plus a stoop at 9.70 with the door sill dropped to match.
  This elevation is assumed anyway.

**7. The clerestory's S edge leans. The real edge is vertical.**
- **Where:** the parallelogram glass and frame in `F_E_N_skin` / `F_E_N_detail` at v 218.10–219.85. NOTES.md: "W edge
  leans 0.15 m N".
- **Evidence:** the upward NE zoom shows both side edges vertical, the top parallel to the shed, and the sill level:
  a right trapezoid.
- **Fix:** make the S edge vertical at v 218.10.

**8. The landing base is one plain concrete block.**
- **Where:** `F_Entry` landing walls under the 10.10 cap.
- **Evidence:** both panos show coursed grey-brown stone under a concrete cap.
- **Fix (optional):** give the base faces a shared stone material if another hero already defines one (that would be
  the 8th material, still within the 8-mesh pack budget). Otherwise leave it.

**9. Record the assumed elevations in the manifest note.**
- The S wall (behind the conifer), the whole W rear, and the W half of the N wall (behind the hedge) are assumed.
  Put these in the manifest `note`, together with the garage / terrain point from defect 2 and the IoU waiver reason.

## Things checked and found correct

- **Front against the head-on pano** (in `pano_front`, scale within 3%):
  - The picture window is 92 px wide in both. The 2-light upper windows sit at the same spots. The middle-strip
    window is directly under the valley-side boards.
  - The brick-to-board line is one course over the upper window heads. The apex vent is a small louvre.
  - The downspout runs from the valley to the vestibule roof.
  - The vestibule edges are within 0.1 m. The door is 2.3 m tall, recessed between brick piers.
  - The house number is to the right of the small window, with the mailbox under it. The sconces are square.
  - The landing is reached by steps from the S, with a top rail and a mid rail.
  - The ribbon window spans the N block from 0.4 m off the inner corner to 0.6 m off the N corner.
  - The clerestory runs v 218.05–219.86 under the shed edge.
  - The round light, and the garage head just under the board sill.
- **Chimney:** its position, width and height agree with the pano, the satellite top-down and the lidar (max return
  17.49 against the 17.50 cap). The flue tile above it, at 17.67, is a plausible small detail under the lidar density
  (about one expected return on its footprint), so I left it.
- **Material split:** on the N block, boards run from the garage head up to the roof. On the S block, brick runs to
  14.85 and boards above, including the gable triangles. The NE pano confirms the brick base and piers around the
  garage, and boards to grade on the N wall above the brick base.
- **Glass whitening:** some windows look white in the WORKBENCH renders (the S-bay upper window, the S and W windows).
  That is studio-light specular on `MAT_Glass`. All glass normals face out, and the runtime uses its own glass shader.
- **Massing overlaps:** the other coplanar pairs are hidden:
  - the main walls' bottom against the chimney's (buried, z 7.6);
  - the `M_North_Upper` S face against the shed's at v 216.88, z 15.3 (inside the gable roof);
  - the `M_Chimney_S` N face against `F_Roofs` (inside the wall);
  - the `M_Porch_Walls` sloped top 2–5 cm into the porch roof slab.
- **Roof closure:** the top-down ray grid finds 0 holes over the main block and the vestibule.
- **Proxies:** SHADOW comes from the 7 massing volumes (84 tris). COLLIDER is render-minus-relief (1,028 tris), so
  battens, frames, rails, sconces, gutters and the sign never collide.

## Fixes after review

Export pass, 2026-12-10. All changes are scripted in `src/massing.py` and `src/facades.py` (the pre-fix versions are
kept as `src/*_prereview.py.bak`, the .blend as `src/_pre_export.blend.bak`). `facades.py` re-runs `massing.py`,
rebuilds every facade collection, re-applies box UVs (1 unit = 1 m) to all 32 meshes and saves.

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | Vestibule lean-to with wood side triangles | `M_Porch_Roof` is now a hipped lean-to: the measured front facet (13.40 at u 127.35, 12.61 at the u 129.93 eave), a level eave on all three sides, hip lines from the front corners to the wall at v 214.30 / 216.10, a 0.25 m slab with a dark fascia and a level soffit at 12.36 (`zPH()` in massing.py). `M_Porch_Walls` has a level top at 12.35. In facades.py the wood fascia band runs level 12.22 → soffit on the front and both sides, and the side battens stop there. The `E_M` / `E_N` skins over the vestibule now run down to the soffit, so the brick shows above the hip facets; the downspout lands on the hip surface. Raw-point check on the vestibule (70 returns): median \|r\| 0.040 → 0.038 m, bias −0.020 → +0.009 m, **p95 0.323 → 0.140 m**. |
| 2 (medium) | Garage door buried by the terrain | Not a model change (the door stays at 7.70–9.40). Recorded in the manifest `note` as a known terrain issue for the landscape / terrain owner: a driveway cut to ~7.7 over about u 127.4–133, v 217.2–220.6, falling to ~7.5 at the street. |
| 3 (medium) | N wall E windows half width | Both widened to 1.30 m at u 125.70–127.00 (E edges 0.40 m in from the NE corner). The tall stair window is two lights with a centre mullion under its 14.05 transom; frames and sills move with them. Not re-checked against Street View in this pass (no new imagery session); the reviewer's matched-camera ratios (0.31 and 0.75–0.9 width/height) were taken as the measurement. |
| 4 (low) | Ribbon window outer lights | Mullions moved to v 217.86 / 219.28 (splits 0.209 / 0.760). |
| 5 (low) | Six coplanar sill / reveal pairs | Dark board-wall sills now start at the skin plane (w = off … off + 0.04), so their tops no longer lie on the reveal bottoms. Re-run audit (`renders/review/audit_after_fix.txt`): the six sill pairs and the porch-wall / roof pair are gone; the three remaining COPLANAR pairs are the hidden ones the review accepted. |
| 6 (low) | Rear stoop 0.50 m risers | Stoop at 10.10 plus four steps falling W: five 0.199 m risers to the yard at 9.10, 0.28 m treads. |
| 7 (low) | Clerestory S edge leans | Right trapezoid: the S edge is vertical at v 218.10 (the leaning jamb and the wood triangle are no longer built). |
| 8 (low, optional) | Stone landing base | Left as `MAT_Concrete`, to stay at 7 materials. |
| 9 (low) | Manifest note | Done: assumed elevations (S wall, W rear, W half of N wall), the garage / terrain point, the IoU waiver and the DSM roof-median explanation. |

Visual check (WORKBENCH, under the `devonshire_1008` render-lock slot, released): `renders/export/` `vest`, `pano_front`,
`pano_ne`, `clere`, `rear`, `ne`, `obl225`, `obl270`.

Re-verified with `hero.mjs verify devonshire_1008 --accept-iou "..."`: unchanged at the DSM-cell level (roof median
0.209, p95 0.357, IoU tolerant 0.474 waived, 0 model-only cells, gate ok). `hero.mjs stats`: 3,256 tris, 7 materials,
SHADOW 88, COLLIDER 1,051 (no collapse), signs ok. Packed with `--glass-id`: `public/models/devonshire_1008.glb`
95.1 kB, 7 meshes / 7 primitives, 3,246 tris, pack.json ok. Manifest `data/heroes/devonshire_1008.json` written with
3 viewpoints, sources and the note; `hideProcedural` is empty.
