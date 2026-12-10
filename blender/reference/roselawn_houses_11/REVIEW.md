# Roselawn Houses (11 Roselawn Terrace): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification (adapted
  from 10 Roselawn's review, grid angle 28.55°). Output in `audit.txt` and `lidar_only.json`.
- `contact_probe.py`: door sills against the porch deck, porch-detail feet, stair and stoop treads against the DEM.
  Output in `contact_probe.txt`.
- `multi.py`: WORKBENCH renders into `renders/review/rv/`: `top`, `obl000`–`obl315`, and eye-level / raised views
  `w_street`, `w_spor`, `w_npor`, `w_gap`, `w_porch_in`, `w_nstep`, `nw`, `n_end`, `ne`, `e_back`, `e_stoop`, `se`,
  `s_gap`, `sw`, `gable_nw`, `roof_w`. Contact sheets: `obl_sheet.png`, `eye_sheet.png`.
- `sv_extra.py`: two more pano-matched views (`rv/sv20`, `rv/sv85`) in the facade pass's `views.py` framing.
- A collider probe (scratch script, not kept in the repo): it builds `COLLIDER_ROSELAWN_HOUSES_11` with
  `kit/proxies.build_all`, ray-casts down through the porch step openings, then removes the proxies. The results are
  quoted under defect 1.

All renders and the one Chrome session held a `render-lock.mjs` slot (owner `roselawn_houses_11`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+28.55°): larger u =
ENE (away from the street, the back), larger v = NNW (Margaret Morrison St). The street front is W (−u). Model:
`ROSELAWN_HOUSES_11` in `blender/roselawn_houses_11.blend`, built by `src/massing.py` and `src/facades.py`. It has
24 mesh objects, 7,255 tris, 8 materials and 0 signs.

Evidence used:
- `hero.mjs verify` (re-run with the NOTES waiver) and `hero.mjs stats`. Both are identical to the facade pass.
- `audit.py`, `contact_probe.py` and the collider probe (above).
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - Satellite / 3D mesh top-down at ~55 m: the white deck and the four dark roof vents. Measured off the screenshot,
    three vents are on the back half at v ≈ −573.2, −579.2, −585.2 (u ≈ 403) and one is on the front half at
    v ≈ −579.3 (u ≈ 398.7). They match `M_Flue_1..4` to ~0.3 m. Small stacks show at the N-front and S-front corners.
  - The tilted 3D view would not frame Roselawn (it jumped to Forbes Ave), as in the facade pass and the 10 Roselawn
    review. So there are no 3D obliques of the faces.
  - Street View, Jul 2007, pano "6 Roselawn Terrace" (40.4420632, −79.938224):
    - heading 62, fov 90: the whole W front;
    - heading 40, fov 50: the N porch from the SW;
    - heading 20, fov 50: the N porch close;
    - heading 85, fov 50: the S porch (mostly behind a tree).
  - The E back, the S end and most of the N end are not visible in any imagery.
- Sign check: no lettering or house number was legible, so no `SIGN_` panel is expected.
- Style check against 10 Roselawn (`mm_house_27591588`, `audit_after_fix.txt`): the same 8 material names with the
  same colours and culling, the same builders (casings, sashes, lattice rails, pier-and-panel porch base, stoops), and
  the same 24-object layout, mirrored in u.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.10 m, p95 0.30 m, bias −0.08, over 127 cells. 0 model-only cells. The wall lines come from wall-face returns on all four sides (NOTES), and the flue positions match the top-down to ~0.3 m. The lidar-only cells are off the building (see Lidar metrics). |
| Massing | 4 | A two-storey bar of 9.20 × 24.65 m with a hipped shingle skirt round a white membrane deck, two shed-roofed porches on the street side, two chimneys and four flues. The deck, vents and corner stacks match the top-down. The front gable over the S pair is in the 2007 pano, but it may be about 1 m too far S (defect 3). The tilted 3D could not be checked. |
| W front (street) | 3 | These match the panos (headings 62 / 40 / 20): the porch rhythm, paired glazed doors with a lamp beside each, X-lattice rails, cream wall round the entrances and in the gap, brick at the outer porch ends, the N pair's upper groups (twin, single, single, triple from N to S), trim colour, N chimney and gable. But the porches are too squat: the post-line beam is 1.74 m over the deck and hangs below the door heads, where the pano shows tall posts with the beam well above the doors (defects 1 and 2). |
| N end | 3 | `M_Breast_N` is measured from returns. The windows are assumed and the face is not visible in any imagery. The skin is buried 0.4 m. |
| E back | 3 | Assumed, as NOTES says: 4 back doors on the party walls, stoops and downspouts, mirrored from 10 Roselawn. Every stoop tread clears the DEM (0.19–0.61 m, `contact_probe.txt`). |
| S end | 3 | Not visible (it faces the hedge / pergola strip). One small upper window is a fair guess. |
| Roofs | 4 | Shingle skirt with fascia and gutter, white deck, chimney and flue caps with pots, a gable with verge boards and louvre. No mast: correct, since the lidar and the imagery show none. The gable's position along v is uncertain (defect 3). |
| Ground contact | 4 | BURIED is empty: no glass below grade. Every skin and porch base is buried 0.22–1.88 m. Every front and back tread is above the DEM (bottom treads 0.18–0.24 m over grade). The deck level is the open question (defect 2). |
| Model quality (web) | 3 | 7,255 / 60k tris. Glass naming ok (`MAT_Glass`, double-sided); opaque materials are back-face culled. SHADOW 150 / 3,000 and COLLIDER 4,288 / 16,000. The massing is closed (12 volumes, 0 non-manifold edges, positive volumes), and every detail object has `cm_collide = 0`. The 8 materials are exactly the pack's 8-mesh cap. But the collider has the porch beam 1.74 m over the deck across both step openings, so a standing player (`HEIGHT` 1.8 in `src/player/motor.ts`, no auto-crouch) cannot walk up onto either porch (defect 1). Sill tops are coplanar with the reveal bottoms (defect 5). |

## Lidar metrics

I re-ran `hero.mjs verify roselawn_houses_11 --accept-iou "<NOTES reason>"` on 2026-12-09. It is unchanged from the
facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.10 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.30 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.08 m | |
| iou_lidar (raw) | 0.5176 | |
| iou_lidar_tolerant | **0.6265** | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.7418 | |
| cells lidar-only > 1 m | 254 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 31.02 (flue pots) / 37.08 (tree crown) | |

My own classification of the 254 lidar-only cells (`audit.py`, using verify's masks). All of them are in the 6 m
ring, and none is inside the footprint:

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 219 | Tree crowns: the big trees over the N end and NW corner, and along the E back. |
| solid > 4 m | 12 | Every one is a crown edge. 5 are the big SE tree (u 408.7–411.7, v −590…−593, z 33.5–36.3, 11–13.6 m over grade). 4 are N/NE of the N eave (u 402–409, v −560…−564, z 24.7–33.1, mixed heights in `ref.points`, with bare ground under them). 2 are single returns at u ≈ 412.5, v ≈ −577 (27.4 / 29.6), between this row and Spirit House at u 418. 1 is at u 402.1, v −560.3 (28.9). |
| DSM only | 10 | interpolation under crowns |
| high > 14 m | 8 | crown tops |
| low < 4 m | 5 | Shrubs in front of the porches (u 390.4–392, v −579.6 / −587…−588) and at the N end, plus 1 cell of the 24.5–25 strip S of the S eave (u 392, v −593.5). |

None of these is structure of this row. **The waiver reason is fair**, but its numbers are stale (defect 6).

## Prioritized defects

### HIGH

**1. The porch post-line beam is 1.74 m over the deck and collides, so a player cannot walk up onto either porch.
It also makes the porches look squat.**
- **Where:** `F_Porches` (`ROSELAWN_HOUSES_11_PORCHES`). The beam is
  `gbox(pc_, POST_U[0], POST_U[1], v0+0.01, v1-0.01, z_beam, …)` with `z_beam = porch_under(POST_U[0]) − 0.22`,
  at u 393.32–393.58 along both porches (v −590.59…−580.11 and −578.44…−568.11). It is the green band in renders
  `rv/w_spor.png`, `rv/w_street.png`, `rv/sv20.png` and `rv/w_porch_in.png`.
- **Numbers:** the porch-roof top at the post line is 25.31. `PORCH_T` = 0.35 puts the underside at 24.96, and the
  0.22 beam puts its bottom at **24.74**. That is 1.74 m over the deck at `FF` = 23.00 and 1.91 m over the top tread
  at 22.83. The door heads, at 25.05, are 0.3 m *above* the beam bottom. (10 Roselawn's beam is at 1.88 m.)
- **Collider probe:** rays down through both step openings (vc −585.35 and −573.28) at u 393.45 hit 25.33 / 24.98 /
  **24.74** / 23.00. So the beam (10.5 m long, above `RELIEF_MAX` 8 m) is in `COLLIDER_ROSELAWN_HOUSES_11`. The
  player is 1.8 m tall and `motor.ts` never crouches on its own, so the walk up the front steps stops at the beam.
- **Pano evidence:** heading 20 (N porch close) shows tall posts with the beam well above the door heads. The ratio
  of post height (deck to beam) to door height is about 1.3 in the pano and 1.0 in the same-framed model render
  `rv/sv20.png`. The model's porch is about 0.5 m too short in the clear.
- **Fix** (in `src/massing.py` / `src/facades.py`; the lidar porch-roof top plane `PORCH_PLANE` stays):
  - Thin the porch roof to `PORCH_T` = 0.20, which is still enough for a fascia and rafters.
  - Make the beam 0.15 deep. The beam bottom is then ≈ 24.96, giving ≥ 1.95 m over FF 23.0.
  - Then do defect 2 (lower the deck), which brings the clear height to ≥ 2.2 m.
  - Done means: re-run the collider probe and check the beam bottom − top tread ≥ 2.0 m; re-render `w_spor`,
    `w_npor`, `sv20`.
  - If only the slab is thinned, also check that no door head (FF + 2.05) sits above the beam bottom at the wall
    (porch underside at u 397 = 26.07 − `PORCH_T`).

### MEDIUM

**2. The first floor / porch deck at FF 23.00 is inherited from 10 Roselawn, not measured. The pano suggests it is
about 0.3–0.6 m lower.**
- **Where:** `FF = 23.00` in `src/facades.py` (line 51). It sets the porch decks, door sills at 23.02, back pads at
  22.98, and the window rows `GR` 23.85–25.20 and `KIT`. NOTES only says "about 22.9-23.0, as at 10 Roselawn".
- **Evidence:**
  - `contact_probe.txt`: the N porch flight has **8 risers** (top 23.00 down to 21.65 at u 391.43), and the S porch
    has 5.
  - The massing NOTES say "Street View shows 3-4 concrete steps to each porch".
  - The heading-20 pano shows about 4 risers from the walk landing up to the N porch deck, plus a separate flight up
    from the street.
  - The heading-20 pano's porch proportions (defect 1) also point to a lower deck.
  - The back grade (22.2–22.3 behind houses 1–2, 21.6 behind houses 3–4) allows a lower floor. The back doors would
    sit about at grade at the S end.
- **Fix:**
  - Re-measure the deck height against the heading-20 and heading-40 panos. For example, render `sv20` / `sv40` at
    FF 22.6 and compare the riser counts and the door-head-to-beam gap.
  - If they agree, drop FF to ~22.6 and move `GR` / `KIT` and the door rows down by the same amount. The belt
    (25.75), the upper row and the porch roof stay where the lidar puts them.
  - `fit_flight` and the stoop logic then recompute the risers from the DEM: expect about 3 at the S porch and
    5–6 at the N porch.
  - If the pano can't settle it, at least do defect 1's slab/beam fix and note the FF uncertainty in the manifest.

### LOW

**3. The front gable may sit about 1 m too far S.**
- **Where:** `F_Roof_gable_caps` / `F_Roof_detail`. The gable is centred at v −585.35 (`GABLE_V`), half-width 1.95,
  on the W eave at u 395.77.
- **Evidence:** in pano heading 62, scaled to the model's `sv62` framing by the eave span, the raised gable's centre
  is ~40 px left (N) of the model's: roughly v −584.2 ± 1. The pano is low-resolution and half hidden by a tree.
- **Fix (optional):** compare `sv62` with the pano again. If it holds, move `GABLE_V` N by ≈ 1 m, so the gable is
  centred over the pair of upper singles (keep them centred under it).

**4. The S porch base may be a lattice skirt, not brick panels.**
- **Where:** `F_Porches` base panels (the `MAT_Soffit` recess between the 0.45 m piers), u 393.25–397.0, below 22.9.
- **Evidence:** pano heading 85 shows a lattice-like skirt under the S porch rail. Heading 20 shows a brick pier
  under the N porch's end post.
- **Fix:** none needed. Lattice would be a 9th material, which breaks the 8-mesh cap. The dark recess reads well
  enough.

**5. Sill tops are coplanar with the reveal bottoms (possible distant flicker).**
- **Where:** `audit.txt` COPLANAR, up-facing, at z 23.85 (ground) and 26.25 (upper). There are 12 green/stucco pairs
  and 2 green/brick pairs in `F_W_skin`, 8 + 8 in `F_E_skin`, and 2 + 2 in `F_N_skin` and `F_S_skin`. 10 Roselawn
  has the same pattern.
- **Fix:** lift the sill top 5 mm above the opening bottom in `casing()`, or start the skin's reveal bottom face at
  the sill's back edge. The other COPLANAR rows are bounding-box false positives:
  - the W/E belt boards, 9 m apart;
  - the porch S/N slabs;
  - stack bottoms inside the roof volume, since every stack ends at a wall (`M_Chimney_N` at v −566.80,
    `M_Chimney_S` at −591.45).

**6. The IoU waiver reason quotes stale numbers.**
- **Where:** `hero/verify.json` `iou_waiver`. It says "259 lidar-only cells … reproduces verify's 0.618", but verify
  now gives 254 cells and 0.6265.
- **Fix:** when re-running verify after the fixes, pass the same reason with the current figures. My
  classification above can be used: 219 multi-return crowns, 12 crown edges, 10 DSM-only, 8 crown tops, 5 shrubs /
  strip.

**7. The E back, the N-end windows and the S end are assumed.**
- **Fix:** none; say so in the manifest `note`, along with the colours being from the 2007 imagery (pre-Quad3
  renovation).

**8. No sign, and the materials are at the pack cap.**
- No lettering was legible, so no `SIGN_` is needed. Any addition must reuse one of the 8 materials.

**9. Site items (landscape, not this hero):**
- the hedge / pergola strip S of the S end (z 24.5–25);
- the front shrubs;
- the walk landing and the flight up from the street in front of the N porch;
- at integration, `tree_hero_clash.py --hero roselawn_houses_11`: the big crowns over the N end / NW corner, the
  SE corner (u 406–412, v −588…−593) and the E back all overhang the skirt.

## Notes for the export lane

- **Verify gate:** `hero.mjs verify roselawn_houses_11 --accept-iou "<reason>"`. Refresh the reason's numbers
  (defect 6). Changing `PORCH_T` leaves the porch-roof top (the lidar surface) as it is, so the roof residuals
  should not move.
- **Fix order:**
  1. Defect 1 (slab/beam), then defect 2 (FF, with the pano check), both in `massing.py` / `facades.py`.
  2. Optionally defects 3 and 5.
  3. Re-run `facades.py`, which re-execs the massing.
  4. `verify --accept-iou …`, `stats`, `export`, `pack`.
  5. Re-run `renders/review/audit.py` (BURIED must stay empty) and `contact_probe.py` (no TREAD with rel < 0).
  6. Re-render `w_spor w_npor w_porch_in` with `multi.py` and `sv20` with `sv_extra.py`, inside the render lock.
- **Integration check:** the deterministic collision walk in the acceptance list should include walking up the N
  porch steps (from grid u 390, v −573.3, heading +u) and onto the deck. The player must reach u ≥ 394.
- **Budgets:** plenty of room (7.3k / 60k tris, collider 4.3k / 16k). Do not add a 9th material.
- **Manifest:** name `Roselawn Houses (11 Roselawn Terrace)`, `sources` = the three published links in NOTES.md. The
  `note` should say the E back, the S end and the N-end windows are assumed, and the colours are from the 2007
  imagery.

## Fixes after review (export pass, 2026-12-09)

All fixes are in the re-runnable scripts (`src/massing.py`, `src/facades.py`); `facades.py` was re-run headless
(it re-execs the massing), then `hero.mjs verify --accept-iou`, `stats`, `export`, `pack --glass-id` and `manifest`.

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 (high) | Porch post-line beam 1.74 m over the deck, in the collider | `PORCH_T` 0.35 → 0.20 (the lidar `PORCH_PLANE` top is unchanged), beam 0.22 → 0.15 deep. Beam bottom now 24.957. `facades.py` asserts beam − FF ≥ 2.2 and beam > door head. | `renders/review/collider_probe.py` (kept, read-only): rays at u 393.45 through both step openings hit 25.33 / 25.13 / **24.96** / 22.60. Clear height 2.357 m over the deck, 2.497 (S) / 2.550 (N) over the top tread. Horizontal rays at 1.0 m and 1.75 m over the floor from u 389.5 to 396.5 along both step centre lines hit nothing: a 1.8 m player walks up onto both porches. `COLLIDER_PROBE_OK True`. |
| 2 (medium) | FF 23.00 copied from 10 Roselawn | `FF` = 22.60; `GR` and `KIT` are now FF-relative (23.45–24.80, 23.85–24.80), doors, sills, decks, rails and back pads follow FF. The belt (25.75), the upper row and the porch roof stay. | `fit_flight` now gives **3 risers (0.139) at the S porch and 5 (0.193) at the N porch** (was 5 and 8), in line with the 3–4 seen in the 2007 pano plus a raised walk landing at the N porch. Back stoops: S house pad with one 0.20 riser, then 3 / 5 / 5 risers. Door heads at 24.65, 0.31 m under the beam; post height deck→beam 2.36 m = 1.15 × the door. No new Chrome pano session was run; the lidar has no ground returns under the porch roofs, so the level is an estimate (± 0.2 m), recorded in the manifest note. |
| 3 (low) | Front gable maybe 1 m too far S | Not changed: the evidence is ±1 m from a low-resolution, half-hidden pano, and moving it would also move the centred gable pair of upper singles. Recorded in the manifest note. | |
| 4 (low) | S porch base lattice | None (9th material would break the 8-mesh cap), as the review advised. | |
| 5 (low) | Sill tops coplanar with reveal bottoms | `casing()` sill box now runs za − 0.05 … za + 0.01 (1 cm proud of the reveal bottom; 5 mm was inside `audit.py`'s 5 mm tolerance). | `audit_after_fix.txt`: every sill COPLANAR row is gone; what remains are the bounding-box false positives listed in the review (belt boards 9 m apart, porch slabs, stack bottoms in the roof volume, the N belt vs the breast corbel at 25.65 in different w planes, a post base edge). BURIED is still empty. |
| 6 (low) | Stale waiver numbers | Verify re-run with the current figures: 254 cells = 219 multi-return crowns + 12 crown edges + 10 DSM-only + 8 crown tops + 5 shrubs/strip. | `hero/verify.json` `ok: true`, `gate_missed: []`. |
| 7 (low) | E back, S end, N-end windows assumed; 2007 colours | Stated in the manifest `note`. | |
| 9 (low) | Site items | Left to landscape / integrate; listed in the manifest `note`. | |

Box-projected UVs (1 unit = 1 m) are rebuilt on every mesh by `facades.py` (`UVS 24`).

**Re-run results:**
- verify: roof median 0.10 m, p95 0.30 m, bias −0.08, 127 cells; iou_lidar_tolerant 0.6265 (waived), iou_osm 0.7418,
  0 model-only cells. Unchanged, as expected (only the porch-roof underside and the ground-floor details moved).
- `audit_after_fix.txt` (review's `audit.py`; the review-time outputs are kept as `audit_review.txt`,
  `contact_probe_review.txt`, `lidar_only_review.json`): 24 objects, 8 materials, massing closed, BURIED empty,
  lidar-only classes unchanged.
- `contact_probe_after_fix.txt`: every tread is above the DEM (front bottom treads rel 0.18 / 0.23, back 0.19–0.23).
- stats: 7,125 tris, 8 materials, glass naming ok, SHADOW 150 / 3,000, COLLIDER 4,160 / 16,000 (not collapsed).
- pack: `public/models/roselawn_houses_11.glb` 237.9 kB, 8 meshes / 8 primitives, 7,125 tris, glass ids 760 open /
  4,968 punched, `ok: true`.
- Renders (inside `render-lock.mjs`): `renders/fix/w_spor`, `w_npor`, `w_porch_in`, `w_nstep`, `w_street` (review
  `multi.py`) and `sv20` (`sv_extra.py`). The beam now sits clearly above the door heads and the porches read taller.

**For integrate:** include the N porch walk in the collision check (from grid u 390, v −573.3, i.e. local
(616.6, −317.2), heading +u = compass 61°, the player should reach u ≥ 394, local ≈ (620.1, −315.3)), then run
`tree_hero_clash.py --hero roselawn_houses_11` and `build_landscape.py`.
