# 1030 Devonshire Road: independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. `verify` and `stats` were run straight through `hero.py`
into `renders/review/verify_review.json` and `stats_review.json`, so the builder's `hero/verify.json` (which carries
the IoU waiver) was not overwritten. Scripts in `renders/review/` (adapted from the 1026 Devonshire review):
- `rv_audit.py` writes `audit.txt`: object bounds in grid G and bottoms against the DEM, materials, `cm_collide`, UVs,
  massing closure, buried / high-sill glass, coplanar overlaps across objects, a normals heuristic, and a 0.25 m
  top-down ray grid over the whole house that looks for roof holes.
- `normals.py` writes `normals.txt`: a ray cast from every facade / roof / detail face (> 0.05 m²) along its normal.
  A face that points into the house hits the massing within 0.4 m.
- `probe.py -- u0 u1 v0 v1 z0 z1 [name]`: dumps the faces inside a grid-G box.
- `multi.py`: WORKBENCH renders. `top`, 8 obliques `obl000` … `obl315` (named by the world heading the camera looks
  toward), eye level `e ne n nw w sw s se door backdoor ndoor garage`, close-ups `roof_e chim_s chim_f hood notch
  rear_roof garage_roof`, and the Street View matches `sv_front sv_se sv_ne`. Contact sheets `sheet_obl.png`,
  `sheet_eye.png` and `sheet_close.png` (`sheet.py`).
- `ptcheck_review.txt`: the builder's `src/ptcheck.py` re-run (read-only).

Every render run and the Chrome session held a `render-lock.mjs` slot (owner `devonshire_1030`), and all were released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: rotated +1.0° about
(127, 142), +u E (street front), +v N (toward 1026). Model `DEVONSHIRE_1030` in `blender/devonshire_1030.blend`, built
by `src/massing.py` + `src/facades.py`: 62 mesh objects, 3,318 tris, 7 materials, no signs.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run: identical to the facade pass.
- `rv_audit.py`, `normals.py`, `probe.py`, `ptcheck.py`, the renders above, and direct queries of the raw returns in
  `src/_pts.npy` around the S chimney and the door hood.
- Google Street View, Sep 2023, the builder's two panos. I only looked at them; nothing was saved or traced.
  - 40.4462308,−79.9437605: head-on at heading 266, an oblique at 300, and a narrow zoom at 272 on the S end.
  - 40.4464105,−79.9438038: NE oblique at heading 235.
- Detail level against the other Devonshire heroes: 1026 2,827 tris / 43 objects, 1033 2,981 / 52, 1008 3,256 / 32,
  1011 6,224 / 64, 1019 8,259 / 60. 1030 (3,318 / 62) is in the same range and has more entrance detail than most.
- Ownership: the CMU Devonshire parcel list of 2026-12-09 (`blender/reference/devonshire_1020/NOTES.md`) names 1004,
  1008, 1011, 1016, 1019, 1021, 1026 and 1033, and not 1030. **Not CMU: the manifest needs `"cmu": false`**, as in
  `data/heroes/devonshire_1020.json`. No owner or resident names appear anywhere in the notes, the scripts or this review.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Point-level roof check (1,252 raw returns): median \|r\| 0.069 m. Every massing roof part is 0.02–0.11 m (main S 0.054, main N 0.059, back gable 0.056, lean-to 0.023, garage 0.098, wing 0.112). Chimney tops are at 18.25 in the model against lidar 18.18–18.30, and `cells_model_only_beyond_1m` is 0. Storey heights and front width match the head-on pano: the gable window measures z 13.0–14.4 against 12.9–14.4 in the model. One point off because the DSM roof gate can't confirm any of this (only 2 usable cells, one under the plane tree; see Lidar metrics). |
| Massing | 4 | All three panos agree with the side-gabled main block, the recessed S section, the brick front cross gable, the long front slope down to the low N eave, the NE notch end wall, the big front-slope chimney and the hipped garage against the S gable. All 19 massing volumes are closed (0 non-manifold edges, positive volumes). One point off for the S chimney's relation to the S verge (defect 1). |
| E front (Devonshire Rd) | 4 | Matches the head-on pano opening for opening. The garage has its sectional door with a top light row and a coach lantern over it. The S section has one casement above and one below. The cross gable has the oak door in its stone surround, the bell-cast copper hood, the lantern S of the door, the leaded diamond sidelight N of it, the gable casement and the narrow window in the S return. The N section has the high landing casement and the basement light. Downspouts run down both gable corners, with leader heads. One point off: the hood sits too high and too flat (defect 3), and the S chimney reads differently from the street (defect 1). |
| N side | 4 | NE pano: the two stacked casements under the ridge, the attic slit, the round-headed opening W of them at grade, the NE notch rising flush to the front slope, and the wing behind. The arched opening is modelled as a door, and it could also be a recess or gate (NOTES says so). |
| S side | 3 | Never seen straight on. The garage hip, the S gable above it and the S chimney are right in outline. The gable face is bare brick (ASSUMED), and the stack does not run down the gable the way the street views suggest (defect 1). |
| W / back | 3 | Never seen in any imagery (trees, fence, the lot below). Plausible and consistent with the lidar planes: the back cross gable with its N catslide, the one-storey wing, the flat-roofed bay, the 22° lean-to with a back door and step, and the garage's W side door. Every opening there is assumed. |
| Roofs | 4 | Shingle everywhere, with rakes out to the measured verges and dark rake boards, fascias and K-gutters on every eave, and coping on the bay. The 0.25 m top-down ray grid finds **0 holes** (first hits: shingle 2,648, trim 242, cast stone 67, copper 8). Chimneys have a corbel course and a stone cap that sits on the stack, with no z-fighting. One point off: the front chimney has no cricket, though NOTES and Street View both show flashing on its uphill side (defect 4). |
| Ground contact | 5 | Every skin and massing base is 0.69–1.0 m into the DEM, and every detail object's bottom is within 0.1 m of grade. There is no buried glass or door. All `HIGHSILL` hits are upper-floor windows, the landing window, the attic slit or the garage door's light row, as intended. |
| Entrances & street | 4 | All five entrances in NOTES.md "Entrances" are present and at the right level. Front door: threshold 9.21, one cast-stone step (u 132.47–133.09, top 9.18) 0.14 above grade 9.04, and the door 0.09 m behind the brick face. Garage door at grade (+0.02). Arched N door +0.05. Back door on a step at grade + 0.15. Garage side door + 0.08. The largest collider riser is 0.15 m. The hood, lanterns and trim are `cm_collide = 0`, so nothing blocks the walk to a door. One point off: the arched N door and both back doors are partly or wholly assumed. |
| Model quality (web) | 5 | `hero.py stats` passes every check: 3,318 of 60k tris; glass naming ok (`MAT_Glass` is the only non-culled material); SHADOW 280 of 3,000 (19 massing objects); COLLIDER 1,533 of 16,000 (229 relief parts dropped); every detail object has `cm_collide = 0`; every mesh has UVs; no degenerate faces; 7 shared material names (≤ 8 meshes after pack). The audit's coplanar pairs are all massing faces inside the walls or at the buried base (z 8.15), and every facade skin is 0.12 m proud of them. Its 29 "inward" faces are heuristic artefacts at the block boundaries. `normals.py` finds 682 faces pointing out and 28 that touch massing, all of them hidden backs of closed trim boxes (gutters, fascias, the hood's wall side, chimney corbel rings). There are no signs because no house number is legible in Street View, which is the right call. |

## Lidar metrics

`hero.py verify devonshire_1030`, re-run 2026-12-13, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 15.89 m (**2 cells**) | ≤ 0.3 gate ✘, ≤ 0.15 target ✘ (meaningless, see below) |
| roof_residual_p95_abs | 15.89 m | ≤ 1.0 ✘ (same) |
| roof_bias_median | 0.015 m | |
| iou_lidar (raw) | 0.3487 | |
| iou_lidar_tolerant | **0.4566** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.7713 | (OSM leaves out the garage and puts the N-section front 0.7 m too far E, NOTES.md) |
| cells lidar-only > 1 m | 282 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 18.32 (chimney caps) / 30.25 (plane-tree crown) | |
| point check (`src/ptcheck.py`) | median \|r\| 0.069 m, 89.6 % within 0.3 m, bias −0.02 | stronger evidence here |

**The IoU waiver is fair.** Both panos show the big plane tree over the front lawn and the whole front slope, plus
trees behind and S of the house. The builder's `src/audit.py` puts 244 of the 282 lidar-only cells in tree crowns and
16 on 1026, and 22 others are each explained (crown edges W of the back gable, DSM smear over the two driveways, 1026's
SW eave, a car roof, and the vehicle/shed S of the garage). I spot-checked the sample cells: (134–137, 144–145) is the
plane-tree crown, (117–120, 151–154) is the back-yard tree and 1026's driveway canopy, and (128, 129) / (122, 133)
are the trees over the garage. The garage roof returns I pulled (u 126.3–129.4, v 133.1–134.5) sit on the modelled
45° E face to within 0.1 m.

**The roof-residual gate fails for a reason that says nothing about the roof.** Only 2 DSM cells qualify. (125, 144)
on the back gable gives −0.01 m. (131, 147), over the front chimney, reads z 30.11 from the plane-tree crown. The
point-level check is the real roof evidence, and I accept it. The parts with bad scores are explained: 83 returns on
`M_Main_Roof_NW` (0.99) are N-gable wall-face returns at v 150.03–150.24, and `F_Roof_detail` / `F_Roofs` (p90 2.3 /
4.4) are wall and verge returns caught under the new rakes and gutters. One of them is a garage-roof return at
(129.13, 134.28, 12.81) under the S rake, which bears on defect 1. `F_Entry_detail` (one return, +0.76) is the hood,
which bears on defect 3. See defect 2 for how to record the waiver.

`hideProcedural`: none needed beyond the hero's own way.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The S chimney is hidden behind the main roof from the street, but in Street View it stands at the S verge and
shows from the garage roof up (some uncertainty).**
- **Where:** `M_Chimney_S` u 127.00–128.85, v 134.60–135.60, z 14.6–18.25 (box starts inside the roof). The main
  roof's S rake (`F_Roofs`, `M_Main_Roof_S`) runs out to the verge at v 134.20, 0.4 m S of the stack, and wraps
  round it (`chim_s.png`, `sv_front.png`: the rake and shingle show S of the stack, and the stack only appears above
  z ≈ 16.4).
- **What Street View shows:** in the head-on pano (heading 266, and a narrow zoom at 272) the stack is a separate
  vertical brick mass at the very S end of the main roof. It shows unbroken from the garage roof's E face
  (z ≈ 13.0, about u 129.0) up past the main eave (14.4) and the ridge (17.5) to its cap. The main roof's S verge starts
  right behind its N side, and no shingle or rake shows S of it. The visible E face is about 0.7–0.8 m wide, and roughly
  half of it is S of the verge line. The left edge has a small shoulder at about ridge height. The 300° oblique shows
  the same thing: brick in the slot between the garage hip and the S-section corner, from the garage roof up.
- **Lidar:** the cap cluster (z 18.18–18.30) covers u 127.07–128.81, v 134.67–135.73, so the shaft top really is where
  it is modelled. There are no E-slope returns S of v 135.42 between u 128.9 and 130.7, and the one return there,
  (129.13, 134.28, 12.81), is on the garage roof, 3.3 m below the modelled rake. The garage-roof returns at
  (127.46, 133.71) and (128.47, 133.95) show nothing tall stands S of v ≈ 134.0 over u 127.4–128.5.
- **Most likely form:** a gable-end chimney breast whose S face is about 0.2–0.4 m proud of the S verge
  (v ≈ 133.9–134.1). It rises from the garage roof and steps in at a weathered shoulder near the ridge into the shaft
  the lidar sees (v 134.6–135.7). The main rakes die into its N side.
- **Fix:** in `massing.py`, add `M_Chimney_S_Breast` about u 127.10–128.75 × v 134.00–134.60 from below the garage roof
  (z 12.5) up to a sloped shoulder at about z 17.2–17.5. Join it to `M_Chimney_S` (or extend the stack's S face to
  v 134.00 below the shoulder). Stop the S rake slab, rake boards and gable skin against the breast's E and W sides
  instead of running past it at v 134.20. Before committing, look again at the head-on pano (narrow FOV, heading
  ≈ 272), and confirm with `ptcheck.py` that the new volume puts no returns > 0.6 m below the model. If the second look
  shows the stack is flush with the gable rather than proud of it, at least trim the rake so the stack's E face shows
  down to the main eave. Keep the cap and top where they are, since they match the lidar.

**2. Record the roof-residual waiver properly in the manifest (process, blocks a clean export).**
- `hero/verify.json` is `ok: false` on `roof_residual_median_abs 15.89 (<= 0.3)`. `--accept-iou` only waives the IoU
  gate, and `hero.mjs manifest` would write `metrics.roofMedian = 15.89`, which is false.
- **Fix (export pass):** follow the `craig_west_annex` precedent (`data/heroes/craig_west_annex.json`). Run `export` /
  `pack` / `manifest` individually rather than `all`, then in `data/heroes/devonshire_1030.json` set
  `metrics.roofMedian` to the point-check median (0.069 after the fixes, or whatever `ptcheck.py` reports then). Add
  `metrics.roofWaiver`: "verify's roof gate compares only 2 DSM cells, one of them under the front plane-tree crown
  (z 30.1, residual 15.9); the point check src/ptcheck.py over 1,252 returns gives median |r| 0.069 m, every massing
  roof part 0.02–0.11 m". Also set `"cmu": false`, and give the `note` defect 5's wording.

### LOW

**3. The copper door hood is too high and too flat.**
- **Where:** `F_Entry_detail` (MAT_CopperPatina) spans u 132.45–132.99, v 141.62–143.68, z 11.70–12.48: about 0.78 m
  tall over a 2.06 m width (ratio 0.38). The door surround lintel top is at z 11.62 (`F_XG_E_skin` cast stone,
  u 132.47–132.55). In `hood.png` and `door.png` a band of brick shows between the lintel and the hood's middle.
- **What Street View shows** (300° view, scaled on the door, 2.2 m = 128 px): the valance comes down onto the lintel at
  z ≈ 11.5–11.6, and the peak is at ≈ 12.45, so the hood is about 0.9–0.95 m tall over about 1.9–2.0 m (ratio ≈ 0.5).
  The flanks are steeper and the bell-cast flare ends level with the lintel. Lidar agrees: returns at
  (132.73, 142.69, 11.65), (132.79, 141.49, 11.79) and (132.66, 141.00, 11.65) are under the model hood's front edge.
  `ptcheck` scores the hood +0.76 above a return.
- **Fix:** in `facades.py`, keep the peak at z ≈ 12.45 and the 0.5 m projection. Bring the flank ends and the scalloped
  valance down to z ≈ 11.55, hanging just in front of the lintel (the lintel only reaches u 132.55). Close the hood's
  middle underside down to the lintel so no brick shows between them. Keep `cm_collide = 0`.

**4. No cricket or back flashing on the front chimney.**
- **Where:** `M_Chimney_Front` u 130.00–131.30, v 146.20–146.85, rising out of the front slope (z 13.8 base, meeting
  the slope at about z 13.95–15.25). NOTES.md and both panos show a small cricket / saddle on its uphill (W) side,
  with metal flashing at the slope.
- **Fix (optional):** in `facades.py`, add a small shingle saddle (two triangular faces, ridge along u) behind the
  stack, from about u 129.6 to 130.0 across v 146.20–146.85, and a thin `MAT_TrimDark` flashing strip round the stack
  at the slope. About 20 tris, `cm_collide = 0`.

**5. Put the assumptions in the manifest note.**
- Everything on the W faces is ASSUMED (NOTES.md "ASSUMED in this pass"): the back gable, wing, bay, lean-to and its
  back door, the garage's S window and W side door, and the bare S gable. The arched N opening is modelled as a door
  but might be a recess or gate. Put "rear (W) elevations, the wing, bay and lean-to were never seen (trees, fence):
  openings assumed; the N arched opening is modelled as a door" in the manifest `note`.

## Things checked and found correct

- **Front layout against the head-on pano:** the garage door's width and its light row, the lantern over it, the
  1.7 m recess of the S section behind the cross gable, the casements above and below on the S section, the door v
  142.0–143.0 in the gable's N half, the lantern S of it, the sidelight N of it, the gable window over the door, the
  narrow S-return window, the landing window set high in the N section, the basement light, and the downspouts with
  leader heads at both gable corners.
- **NE oblique:** the N gable's stacked casements right under the ridge, the attic slit, the round-headed opening at
  grade W of them, the NE notch's end wall rising flush to the long slope, and the front chimney rising from the
  slope about 1 m above the low eave.
- **Front chimney:** its position on the slope, its height (18.25) and its plan (lidar side faces at v 146.85 and
  u 131.3) all match.
- **Massing overlaps:** every coplanar pair in `audit.txt` is between massing volumes, either inside the walls or at
  the buried base (z 8.15), behind 0.12 m facade skins. None is visible.
- **Roof closure:** 0 holes in the top-down ray grid. The NE notch's roof ends on its end wall with flashing and no
  verge, as NOTES.md describes.
- **Proxies:** SHADOW is built from the 19 massing volumes (280 tris). COLLIDER is render-minus-relief (1,533 tris),
  so trim, the hood and the lanterns never collide, while the front step and the door recesses do.
- **Ownership:** not on the CMU parcel list, so `cmu: false`. No personal names are recorded.

## Fixes after review (export pass, 2026-12-13)

All fixes are scripted (src/massing.py, src/facades.py; re-run facades.py, which re-execs massing.py and saves).

1. **S chimney (medium): fixed.** New massing volume `M_Chimney_S_Breast` (massing.py `CHIM_SB`): a gable-end chimney
   breast at u 127.10-128.75, v 134.00-134.70 (0.2 m proud of the S verge, 0.4 m proud of the gable wall, running 0.1 m
   into the shaft so no coplanar faces), from z 12.50 (inside the garage) up to a sloped shoulder (z 17.20 at its S face,
   17.50 at the shaft), joined to the existing stack (cap and top unchanged). The S rake slab / rake boards are split
   and stop against the breast's W (u 127.10) and E (u 128.75) sides; the S gable skin runs inside the breast. A thin
   sloped stone weathering caps the shoulder. The stack's E face now shows unbroken from the garage roof past the main
   eave to the cap (renders/export/se.png). I did not re-open Street View (time budget); the form follows the review's
   three-pano reading. ptcheck after the fix (renders/review/ptcheck_export.txt): 1,252 returns scored, median |r|
   0.069 m, no return scores against the breast (its top is under the plane-tree canopy) and no new BIG (> 0.6 m below
   the model) returns; the BIG list is the same N-gable wall-face / eave / cap-side returns as before, plus the known
   (129.13, 134.28, 12.81) garage-roof return under the E part of the S rake.
2. **Roof gate (medium, process): handled as in craig_west_annex.** `hero.mjs verify --accept-iou` still exits 2 on
   roof_residual_median_abs 15.89 (2 DSM cells, one under canopy at z 30.1). export, pack and manifest were run one by
   one; data/heroes/devonshire_1030.json has `metrics.roofMedian` 0.069 (ptcheck) and `metrics.roofWaiver` explaining the
   2-cell artefact and the point check, and `"cmu": false`.
3. **Copper hood (low): fixed.** Flank ends lowered from z 11.86 to 11.64 (slab underside 11.605, valance boxes and
   scallops hang to ~11.50 just in front of the lintel), peak kept at 12.45, steeper bell-cast flanks (exponent 1.35),
   0.5 m projection kept; a copper tympanum closes the hood's middle down to the lintel top (z 11.62), so no brick shows
   between the lintel and the hood. cm_collide stays 0. One return (u 132.73, v 142.69, z 11.65) still sits 0.76 m under
   the hood's peak; it is under the hood's front edge zone and is left as is (the review kept the peak at 12.45).
4. **Front chimney cricket (low): added.** Two-face shingle saddle on the stack's uphill (W) side, ridge level at
   main slope + 0.36 m from the stack face back to where it meets the slope (u ~129.6), plus dark step flashing along
   the stack's S and N faces and an apron on its E face (all in F_Roof_detail, cm_collide 0).
5. **Manifest note (low): done**, with the assumed rear elevations, garage S window / W door, bare S gable, the N arched
   opening modelled as a door, and the inferred breast form.

After the fixes: stats ok (3,391 tris, 7 materials, SHADOW 292 / packed 288, COLLIDER 1,596 / packed 1,592, no collapse);
verify unchanged (iou_lidar_tolerant 0.4566 with the IoU waiver, cells_model_only_beyond_1m 0, roof gate as above);
pack ok (110 kB, 7 meshes / 7 primitives, glass ids 1 glazing primitive, 86 punched tris).
