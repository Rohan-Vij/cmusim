# 1004 Devonshire Road: independent fidelity review

Re-review, 2026-12-11 (after the facades relaunch). The first review (2026-12-10) found no high or medium defects and
7 low ones. This pass checks that the fixes landed and that nothing regressed. I did not build this model and changed
nothing in it: every probe and render ran read-only in Blender `-b` with no `save_mainfile`. I ran `verify` and `stats`
straight through `hero.py` into `renders/review2/verify_review.json` and `stats_review.json`, so the builder's
`hero/verify.json` and `hero/stats.json` were not overwritten.

Tools (all in `renders/review/`, reused from the first review):
- `rv_audit.py` → `renders/review2/audit_raw.txt`: bounds in grid G, bottoms against the DEM, materials, `cm_collide`,
  UVs, massing closure, buried / high-sill openings, coplanar overlaps across objects, a normals heuristic, and a
  0.25 m top-down ray grid for roof holes.
- `rv_checks.py` → `renders/review2/checks_raw.txt`: raw-point roof residuals per part on `src/_pts.npy`, true normals
  of the audit's "inward" skin faces, `SIGN_1`, and the awning's smooth shading.
- `multi.py` → `renders/review2/`: WORKBENCH `top` + 8 obliques `obl000`…`obl315`; eye-level `e ne n nw w sw s se door
  garage`; close-ups `gable_e entry chim valley garroof rear ngable`; and `sv_A`…`sv_E` from the builder's Street View
  cameras. Contact sheets `sheet_obl.png`, `sheet_eye.png`, `sheet_close.png`, `sheet_sv.png`.

The render run and the Chrome session each held a `render-lock.mjs` slot (owner `devonshire_1004`), and both were
released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: rotated +0.9° about
(122.5, 233), +u E (Devonshire Rd, the front), +v N (Fifth Ave). The model is `DEVONSHIRE_1004` in
`blender/devonshire_1004.blend`, built by `src/massing.py` and `src/facades.py`: 35 mesh objects, 4,205 tris,
7 materials, 1 sign.

Evidence used:
- `hero.py verify` / `hero.py stats`, re-run. Identical to the facade relaunch.
- The audit is byte-identical to the first review's `renders/review/audit_after_fix.txt`, so the blend is the fixed
  state the builder reported.
- Google Street View, looked at only (nothing saved or traced): C, Sep 2023, NE corner (40.4472394, −79.9438363,
  heading 240, 25° zoom). The first review's A, B, D and E measurements still apply: none of those faces changed except
  through the listed fixes.
- Google Maps satellite / 3D top-down for the roof fixtures.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Raw-point roof check over 990 returns: median \|r\| **0.029 m**, p95 0.143, bias +0.009. Per part: S roof 0.027 (p95 0.065), N wing 0.030, entry 0.069, garage shed 0.019, chimney 0.050 (bias −0.050, was −0.11 before fix 7). The 24 chimney returns top out at 16.92 against the cap at 16.93. `cells_model_only_beyond_1m` = 0. |
| Massing | 5 | The S block's E-W gable, the N wing's cross gable dying into the S block's N slope, the steep entry gable with low eaves, the garage projection under its E-falling shed, and the W exterior chimney all match pano C and the top-down. All 9 massing volumes are closed (0 non-manifold edges, positive volumes). |
| E front (Devonshire Rd) | 5 | Against the C zoom: the oval plaque, small window, mailbox, quoins, arched door and dome awning; the stoop with its black rail; the white panelled garage door with the siding starting over its head; the shuttered 3-light window above; the shed; the S block's N-wall window over the shed (now 0.76 m, z 12.62–13.85, the same height band as the N wing E window, as in the photo). The awning is smooth-shaded (144 of 249 faces in `F_E_P_detail`, the dome only). The plaque is now light (`MAT_TrimWhite`). Only nit: the N wing's E upper window may be 3-light (defect 1). |
| N side (Fifth Ave) | 4 | White lap siding, the centred shuttered attic window, the apex vent and cornice returns, the shuttered 3-light E window, and now a 3-light W window as pano C shows. Still assumed: that W window sits mostly behind the arborvitae, so its exact width and position are not measured. |
| S side | 4 | Two shuttered upper windows, the lattice trellis (now 0.01 m off the wall), plain wall below, the SE downspout. The fence and shrubs hide the lower W half. |
| W rear | 3 | Never seen, so assumed: windows on both floors of the S block gable, a half-glazed back door with a 4-riser stoop, N wing windows, and the chimney with corbel and cap. Plausible and consistent with the house type. |
| Roofs | 5 | All shingle with white fascias, K-gutters, rake boards and boxed cornice returns. The skylight (0.75 m, centred (122.62, 232.72), just N of the valley on the N wing's E slope), the small vent at (122.2, 233.6), and the box vent on the S slope just under the ridge (u 122.0–122.6, v 229.5–230.0) all match the top-down, where the light-blue square and the white box sit in the same places. The top-down ray grid finds **0 holes** (first hits: shingle 1,749, white trim 125, painted masonry 90, dark 20, glass 6). |
| Ground contact | 5 | The front door sill and stoop top are both 8.90. The garage door runs from the apron at 6.50 with no burial. 0 `BURIED` openings. Every skin and massing base is 0.3–2.5 m into the DEM, and the detail objects that reach the ground (downspouts, garage door) sit 0.0–0.25 m into it, none floating. |
| Model quality (web) | 5 | `hero.py stats` passes every check: 4,205 of 60k tris; 7 materials (≤ 8 meshes after pack); `MAT_Glass` is the only glass and the only non-culled material; SHADOW 120 / 3,000 (the 9 massing objects); COLLIDER 2,390 / 16,000 (298 relief parts dropped). Every detail object and `SIGN_1` has `cm_collide = 0`, and every mesh has UVs. `SIGN_1` has `text` = `1004` and is a 10-tri box. The three coplanar pairs from the first review (two trellises, the chimney / N wing closing face) are gone. The remaining coplanar pairs are all hidden: the massing wall bottoms at z 6.06, and `M_Garage_Body` against `M_Garage_Roof` at v 237.5 (behind `F_N_skin`) and at u 125.1 (inside the N wing). The audit's 14 "inward" faces are buried massing faces or heuristic artefacts. The visible ones (`F_N_P_skin`, `F_N_SB_skin`, `F_E_NW_skin`) have true normals +v / +u, outward. |

## Lidar metrics

`hero.py verify devonshire_1004`, re-run 2026-12-11 without the waiver (so `ok` is false on the IoU gate alone):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.147 m (29 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✔ |
| roof_residual_p95_abs | 0.333 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.147 m | DSM max-per-cell smear on 28° planes; raw-point bias is +0.009 |
| iou_lidar (raw) | 0.293 | |
| iou_lidar_tolerant | **0.401** | ≥ 0.95 gate ✘ (needs `--accept-iou`), ≥ 0.97 target ✘ |
| iou_osm | 0.774 | the OSM S edge is 1.7 m short; the stoop, awning and eaves stand outside it |
| cells lidar-only > 1 m | 249 | trees, hedge, shrubs, neighbour |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max_in_footprint | 16.93 / 22.13 | the max is the chimney cap; the DSM max is tree crown |

**The IoU waiver is fair**, as in the first review: `src/_audit.json` classes the lidar-only cells as tree (277),
shrub (4), neighbour 1012 (15) and **other 0**. The builder's `hero/verify.json` already carries the waiver below and
is `ok`. Use the same text at export:
`--accept-iou "tree canopy (front-lawn/street trees E, W-yard trees), arborvitae and hedge on the N bank, shrubs,
15 cells of 1012; 0 model-only cells, raw-point roof median 0.030 m"`.

`hideProcedural`: none needed. No other OSM way in `ref.json` overlaps the model's plan. 1020 and 1030 Devonshire are
private and are not touched.

## First-review defects: status

| # | Defect (2026-12-10) | Status | Evidence |
|---|---|---|---|
| 1 | S block N-wall window over the shed too small | fixed | `F_N_SB_detail` u 125.62–126.38, z 12.62–13.85; matches pano C |
| 2 | Roof fixtures: missing skylight and S-slope box vent, misplaced vent | fixed | `F_Roof_detail` (glass + trim); matches the top-down |
| 3 | Second N ground window too narrow | fixed (still assumed) | 3-light with shutters, shown in `sv_D` / `ngable` |
| 4 | Plaque dark with light lettering | fixed in the model; the lettering style is left for integrate | `SIGN_1` is `MAT_TrimWhite` |
| 5 | Three coplanar pairs | fixed | no longer in the audit |
| 6 | Awning flat-shaded | fixed | 144 smooth faces on the dome, valance flat |
| 7 | Chimney cap 0.07–0.12 m high | fixed | cap 16.93 against returns ≤ 16.92 |
| 8 | Record assumptions in the manifest | open, export step | see defect 2 below |

## Prioritized defects

### HIGH

None.

### MEDIUM

None.

### LOW

**1. The N wing's E upper window may be 3-light rather than 2-light (nit).**
- **Where:** `F_E_NW_skin` glass / `F_E_NW_detail` frame on the N wing's E wall above the shed, u 125.22,
  v 235.05–236.35, z 12.68–13.80 (2-light with shutters).
- **Evidence:** in pano C (heading 240, 25° zoom) the window shows a shutter and then three narrow lights, the right
  one partly behind the spruce. Its glass is about 2.4× as wide as the S block's N-wall window beside it; in the
  matching `sv_C` render it is 2.0×. The first review's calibration gave 1.35 m overall against 1.30 m modelled, and
  the foliage makes this uncertain.
- **Fix (optional):** in `facades.py`, split the glass into three lights. If you widen it, widen by no more than about
  0.2 m (v ≈ 234.95–236.45), keeping the shutters clear of the N corner board at v 237.7 and the S block's N eave.

**2. Record the assumptions and the waiver in the manifest (export step).**
- **Where:** `data/heroes/devonshire_1004.json` `note` (written by `hero.mjs manifest`).
- **What:** the whole W side (windows, half-glazed back door and its stoop, chimney corbel) and the W ground window on
  the N face are assumed; the IoU waiver reason; the DSM roof bias (−0.147 m) is the max-per-cell smear, while the
  raw-point bias is +0.009 m.

**3. The plaque needs dark lettering on its light field (integrate step, shared file).**
- **Where:** `SIGN_1` (v 230.45–230.75, z 10.39–10.61, `text` = `1004`).
- **What:** with the runtime's default light lettering, the numbers will barely show on the cream `MAT_TrimWhite`
  panel. Lanes may not edit `data/signs.json`, so the integrate step should add a style for this hero's `SIGN_1` with
  dark lettering.

## Things checked and found correct

- **Pano C (Sep 2023), left to right:** the entry with plaque, small window and mailbox, the quoined arched door under
  the black dome awning, the stoop with the black rail; the inner corner; the S block's N wall with its 2-light window
  over the shed; the garage projection with the white sectional door, siding above its head, and the shuttered 3-light
  window; the shed roof; the N wing's E wall; the N face with two shuttered ground windows. Every element is present in
  `sv_C`, in the same order and at matching relative heights.
- **Top-down:** the skylight sits just N of the valley on the N wing's E slope, and the white box sits on the S slope
  just under the ridge. Both match the model's top view.
- **Normals, closure and holes:** see the scorecard. Every large visible face faces out, 0 non-manifold massing edges,
  and 0 roof holes.
- **Chimney close-up (`chim`):** the white triangle N of the chimney is the S block's W gable rising above the
  N wing's W slope. That is correct geometry (the N wing eave is at 14.13, the S block's rake reaches 16.42), not a
  stray face.
- **Proxies:** SHADOW is the 9 massing volumes (120 tris). COLLIDER is render-minus-relief (2,390 tris), so frames,
  shutters, rails, trellises, gutters, the awning and the sign never collide.

## Fixes after review (export pass, 2026-12-11)

| # | Review-2 item | Outcome | Where |
|---|---|---|---|
| 1 | N wing E upper window may be 3-light | fixed: 3 lights, widened 1.30 → 1.40 m (v 235.00–236.40), shutters end at v 236.84, clear of the N corner board at 237.7 | `facades.py` line 546 (`window(... 1.40 ..., lights=3 ...)`) |
| 2 | Record assumptions and the waiver | done: the manifest note lists the assumed W side, the W ground window on the N face and the S ground floor; it also gives the IoU waiver and the DSM vs raw-point roof bias | `data/heroes/devonshire_1004.json` |
| 3 | Dark lettering for `SIGN_1` | left for integrate (`data/signs.json` is shared); flagged in the manifest note | — |

- The waiver label is corrected. The S neighbour whose 15 lidar cells fall in the tolerance ring is OSM way/544174649, which is the
  hero **1008** Devonshire, not "1012" as NOTES.md and audit.py call it. The even-numbered houses here are 1004, 1008, 1016.
- After the facades rebuild, `rv_audit.py` (`renders/review/audit_after_export_fix.txt`) differs from `audit_after_fix.txt` only at that
  window: `F_E_NW_detail` 148 → 154 tris, glass 1.46 → 1.57 m². There are no new coplanar pairs and still 0 roof holes.
- `hero.mjs verify` with `--accept-iou`: ok. Roof median 0.147, p95 0.333, `iou_lidar_tolerant` 0.4014 (waived), 0
  model-only cells, model_max_z 16.93.
- `hero.mjs stats`: ok. 4,211 tris, 7 materials, SHADOW 120, COLLIDER 2,392 (render-minus-relief, no collapse).
- `export` + `pack --glass-id`: `public/models/devonshire_1004.glb`, 132 kB, 7 meshes / 7 primitives, 4,201 visual
  tris, glass id 34 punched / 0 open, pack.json ok.
- Backup before the rebuild: `src/_pre_fix3light.blend.bak`.
